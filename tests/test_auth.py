from conftest import login


def test_register_and_me(client):
    r = client.post("/api/auth/register", json={"email": "New@T.io", "name": "Новый", "password": "abcdef"})
    assert r.status_code == 201
    body = r.get_json()
    assert body["user"]["email"] == "new@t.io" and body["user"]["role"] == "employee"
    me = client.get("/api/auth/me", headers={"Authorization": "Bearer " + body["token"]})
    assert me.status_code == 200 and me.get_json()["name"] == "Новый"


def test_register_duplicate_email(client):
    r = client.post("/api/auth/register", json={"email": "u1@t.io", "name": "Дубль", "password": "abcdef"})
    assert r.status_code == 409


def test_register_validation(client):
    assert client.post("/api/auth/register", json={"email": "bad", "name": "Имя", "password": "abcdef"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "a@b.io", "name": "Имя", "password": "123"}).status_code == 422


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"email": "u1@t.io", "password": "wrong"})
    assert r.status_code == 401


def test_protected_requires_token(client):
    assert client.get("/api/rooms").status_code == 401
    assert client.get("/api/rooms", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_login_helper_works(client):
    assert "Authorization" in login(client, "admin@t.io")
