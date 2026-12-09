"""Хеширование паролей (PBKDF2), JWT-токены и декораторы доступа."""
import datetime as dt
import functools
import hashlib
import hmac
import os

import jwt
from flask import current_app, g, request

from .db import get_db
from .errors import ForbiddenError, UnauthorizedError

_ITERATIONS = 200_000


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, iters, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, AttributeError):
        return False


def create_token(user):
    hours = current_app.config["JWT_HOURS"]
    payload = {"sub": str(user["id"]), "role": user["role"],
               "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=hours)}
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def _current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise UnauthorizedError("Требуется авторизация")
    try:
        payload = jwt.decode(header[7:], current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.PyJWTError:
        raise UnauthorizedError("Токен недействителен или истёк")
    row = get_db().execute("SELECT id, email, name, role FROM users WHERE id = ?", (int(payload["sub"]),)).fetchone()
    if row is None:
        raise UnauthorizedError("Пользователь не найден")
    return dict(row)


def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        g.user = _current_user()
        return fn(*a, **kw)
    return wrapper


def admin_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        g.user = _current_user()
        if g.user["role"] != "admin":
            raise ForbiddenError("Нужны права администратора")
        return fn(*a, **kw)
    return wrapper
