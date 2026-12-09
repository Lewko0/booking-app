from conftest import slot


def names(resp):
    return [r["name"] for r in resp.get_json()]


def test_list_rooms(client, user1):
    r = client.get("/api/rooms", headers=user1)
    assert r.status_code == 200 and names(r) == ["Альфа", "Бета", "Омега"]


def test_filter_by_capacity(client, user1):
    assert names(client.get("/api/rooms?capacity=10", headers=user1)) == ["Бета", "Омега"]


def test_filter_by_equipment(client, user1):
    assert names(client.get("/api/rooms?equipment=projector", headers=user1)) == ["Бета", "Омега"]
    assert names(client.get("/api/rooms?equipment=Projector,Video conferencing", headers=user1)) == ["Омега"]


def test_filter_by_free_window(client, user1, day):
    client.post("/api/bookings", json=slot(day, "10:00", "11:00", room_id=2), headers=user1)
    free = client.get(f"/api/rooms?start={day}T10:30&end={day}T11:30", headers=user1)
    assert names(free) == ["Альфа", "Омега"]


def test_admin_creates_room(client, admin):
    r = client.post("/api/rooms", json={"name": "Новая", "capacity": 8, "floor": 2, "equipment": ["TV"]}, headers=admin)
    assert r.status_code == 201 and r.get_json()["equipment"] == ["TV"]
    dup = client.post("/api/rooms", json={"name": "Новая", "capacity": 8}, headers=admin)
    assert dup.status_code == 409


def test_employee_cannot_manage_rooms(client, user1):
    assert client.post("/api/rooms", json={"name": "Хак", "capacity": 5}, headers=user1).status_code == 403


def test_admin_deactivates_room(client, admin, user1):
    r = client.put("/api/rooms/1", json={"name": "Альфа", "capacity": 4, "is_active": False}, headers=admin)
    assert r.status_code == 200
    assert "Альфа" not in names(client.get("/api/rooms", headers=user1))


def test_schedule_returns_bookings(client, user1, day):
    client.post("/api/bookings", json=slot(day, "09:00", "10:00"), headers=user1)
    rooms = client.get(f"/api/schedule?date={day}", headers=user1).get_json()
    assert len(rooms[0]["bookings"]) == 1 and rooms[1]["bookings"] == []


def test_admin_sees_inactive_rooms_only_with_flag(client, admin, user1):
    client.put("/api/rooms/1", json={"name": "Альфа", "capacity": 4, "is_active": False}, headers=admin)
    assert "Альфа" in names(client.get("/api/rooms?all=1", headers=admin))
    assert "Альфа" not in names(client.get("/api/rooms?all=1", headers=user1))   # сотруднику флаг не помогает
