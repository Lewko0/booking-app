import threading

from conftest import slot


def test_create_booking(client, user1, day):
    r = client.post("/api/bookings", json=slot(day, "10:00", "11:00", attendees=3), headers=user1)
    assert r.status_code == 201
    b = r.get_json()
    assert b["status"] == "active" and b["room_name"] == "Альфа" and b["attendees"] == 3


def test_overlap_is_rejected(client, user1, user2, day):
    assert client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1).status_code == 201
    r = client.post("/api/bookings", json=slot(day, "10:30", "11:30"), headers=user2)
    assert r.status_code == 409
    err = r.get_json()["error"]
    assert err["code"] == "conflict" and err["details"]["start"].endswith("10:00")


def test_adjacent_slots_are_allowed(client, user1, day):
    assert client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1).status_code == 201
    assert client.post("/api/bookings", json=slot(day, "11:00", "12:00"), headers=user1).status_code == 201
    assert client.post("/api/bookings", json=slot(day, "09:00", "10:00"), headers=user1).status_code == 201


def test_other_room_same_time_is_allowed(client, user1, day):
    assert client.post("/api/bookings", json=slot(day, "10:00", "11:00", room_id=1), headers=user1).status_code == 201
    assert client.post("/api/bookings", json=slot(day, "10:00", "11:00", room_id=2), headers=user1).status_code == 201


def test_validation_rules(client, user1, day):
    def post(**kw):
        return client.post("/api/bookings", json=slot(day, "10:00", "11:00", **kw), headers=user1)
    assert post(title="  ").status_code == 422                                   # пустое название
    assert post(attendees=5).status_code == 422                                  # больше вместимости (4)
    assert post(room_id=999).status_code == 404                                  # нет комнаты
    bad = client.post("/api/bookings", json=slot(day, "11:00", "10:00"), headers=user1)
    assert bad.status_code == 422 and bad.get_json()["error"]["field"] == "end"  # конец раньше начала
    assert client.post("/api/bookings", json=slot(day, "10:00", "10:05"), headers=user1).status_code == 422   # < 15 мин
    assert client.post("/api/bookings", json=slot(day, "08:00", "17:00"), headers=user1).status_code == 422   # > 8 ч
    assert client.post("/api/bookings", json=slot(day, "06:00", "07:00"), headers=user1).status_code == 422   # до открытия
    assert client.post("/api/bookings", json=slot(day, "21:30", "22:30"), headers=user1).status_code == 422   # после закрытия
    assert client.post("/api/bookings", json={"room_id": 1, "title": "x", "start": "вчера", "end": "завтра"},
                       headers=user1).status_code == 422


def test_booking_in_past_is_rejected(client, user1):
    r = client.post("/api/bookings", json=slot("2020-01-06", "10:00", "11:00"), headers=user1)
    assert r.status_code == 422 and "прошлом" in r.get_json()["error"]["message"]


def test_requires_auth(client, day):
    assert client.post("/api/bookings", json=slot(day, "10:00", "11:00")).status_code == 401


def test_cancel_frees_slot(client, user1, user2, day):
    b = client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1).get_json()
    r = client.delete(f"/api/bookings/{b['id']}", headers=user1)
    assert r.status_code == 200 and r.get_json()["status"] == "cancelled"
    assert client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user2).status_code == 201
    assert client.delete(f"/api/bookings/{b['id']}", headers=user1).status_code == 409   # повторная отмена


def test_cannot_cancel_foreign_booking(client, user1, user2, admin, day):
    b = client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1).get_json()
    assert client.delete(f"/api/bookings/{b['id']}", headers=user2).status_code == 403
    assert client.delete(f"/api/bookings/{b['id']}", headers=admin).status_code == 200   # админ может


def test_update_booking(client, user1, day):
    b = client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1).get_json()
    r = client.put(f"/api/bookings/{b['id']}", json={"start": f"{day}T10:30", "end": f"{day}T11:30"}, headers=user1)
    assert r.status_code == 200 and r.get_json()["start_time"].endswith("10:30")        # сдвиг на себя же не конфликт


def test_update_into_conflict(client, user1, day):
    client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1)
    b2 = client.post("/api/bookings", json=slot(day, "12:00", "13:00"), headers=user1).get_json()
    r = client.put(f"/api/bookings/{b2['id']}", json={"start": f"{day}T10:30", "end": f"{day}T11:30"}, headers=user1)
    assert r.status_code == 409


def test_update_foreign_booking_forbidden(client, user1, user2, day):
    b = client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1).get_json()
    assert client.put(f"/api/bookings/{b['id']}", json={"title": "Взлом"}, headers=user2).status_code == 403


def test_list_own_and_all(client, user1, user2, admin, day):
    client.post("/api/bookings", json=slot(day, "10:00", "11:00"), headers=user1)
    client.post("/api/bookings", json=slot(day, "12:00", "13:00"), headers=user2)
    assert len(client.get("/api/bookings", headers=user1).get_json()) == 1
    assert client.get("/api/bookings?all=1", headers=user1).status_code == 403
    assert len(client.get("/api/bookings?all=1", headers=admin).get_json()) == 2


def test_parallel_requests_only_one_wins(app, user1, user2, day):
    """Гонка: 8 потоков бронируют один и тот же слот — успешной должна быть ровно одна бронь."""
    tokens = []
    c = app.test_client()
    for email in ("u1@t.io", "u2@t.io"):
        tokens.append(c.post("/api/auth/login", json={"email": email, "password": "secret1"}).get_json()["token"])
    statuses = []

    def worker(i):
        cl = app.test_client()
        r = cl.post("/api/bookings", json=slot(day, "15:00", "16:00", room_id=3),
                    headers={"Authorization": "Bearer " + tokens[i % 2]})
        statuses.append(r.status_code)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(statuses) == [201] + [409] * 7
