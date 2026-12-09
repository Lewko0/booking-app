"""Общие фикстуры: каждое приложение работает с собственной временной БД."""
import datetime as dt

import pytest

from app import create_app
from app.security import hash_password
from app import db as database


@pytest.fixture()
def app(tmp_path):
    path = str(tmp_path / "test.db")
    app = create_app({"DB_PATH": path, "TESTING": True, "LOG_LEVEL": "CRITICAL"})
    conn = database.connect(path)
    for email, name, role in (("admin@t.io", "Админ", "admin"), ("u1@t.io", "Пользователь Один", "employee"),
                              ("u2@t.io", "Пользователь Два", "employee")):
        conn.execute("INSERT INTO users (email, name, password_hash, role) VALUES (?,?,?,?)",
                     (email, name, hash_password("secret1"), role))
    for name, cap, floor, eq in (("Альфа", 4, 1, "TV,Whiteboard"), ("Бета", 10, 2, "Projector,Whiteboard"),
                                 ("Омега", 20, 3, "Projector,Video conferencing")):
        conn.execute("INSERT INTO rooms (name, capacity, floor, equipment) VALUES (?,?,?,?)", (name, cap, floor, eq))
    conn.close()
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": "secret1"})
    assert r.status_code == 200, r.get_json()
    return {"Authorization": "Bearer " + r.get_json()["token"]}


@pytest.fixture()
def admin(client):
    return login(client, "admin@t.io")


@pytest.fixture()
def user1(client):
    return login(client, "u1@t.io")


@pytest.fixture()
def user2(client):
    return login(client, "u2@t.io")


@pytest.fixture()
def day():
    """Дата в будущем, чтобы проверка «не в прошлом» не мешала сценариям."""
    return (dt.date.today() + dt.timedelta(days=3)).isoformat()


def slot(day, start, end, room_id=1, title="Встреча", **extra):
    return {"room_id": room_id, "title": title, "start": f"{day}T{start}", "end": f"{day}T{end}", **extra}
