"""Сервис аутентификации: регистрация и вход."""
import re

from ..errors import ConflictError, UnauthorizedError, ValidationError
from ..security import create_token, hash_password, verify_password

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthService:
    def __init__(self, users, logger):
        self.users = users
        self.log = logger

    def register(self, email, name, password):
        email = (email or "").strip().lower()
        name = (name or "").strip()
        if not _EMAIL_RE.match(email):
            raise ValidationError("Некорректный email", field="email")
        if not 2 <= len(name) <= 60:
            raise ValidationError("Имя должно содержать от 2 до 60 символов", field="name")
        if len(password or "") < 6:
            raise ValidationError("Пароль должен быть не короче 6 символов", field="password")
        user_id = self.users.create(email, name, hash_password(password))
        if user_id is None:
            raise ConflictError("Пользователь с таким email уже существует", field="email")
        self.log.info("Зарегистрирован пользователь id=%s email=%s", user_id, email)
        return self._with_token(dict(self.users.get(user_id)))

    def login(self, email, password):
        row = self.users.get_by_email((email or "").strip().lower())
        if row is None or not verify_password(password or "", row["password_hash"]):
            self.log.warning("Неудачная попытка входа email=%s", email)
            raise UnauthorizedError("Неверный email или пароль")
        user = {k: row[k] for k in ("id", "email", "name", "role")}
        self.log.info("Вход выполнен user=%s role=%s", user["id"], user["role"])
        return self._with_token(user)

    @staticmethod
    def _with_token(user):
        return {"token": create_token(user), "user": user}
