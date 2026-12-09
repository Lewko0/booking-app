"""Репозиторий пользователей: только SQL, без бизнес-логики."""
import sqlite3


class UserRepository:
    def __init__(self, db):
        self.db = db

    def get(self, user_id):
        return self.db.execute("SELECT id, email, name, role FROM users WHERE id = ?", (user_id,)).fetchone()

    def get_by_email(self, email):
        return self.db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    def create(self, email, name, password_hash, role="employee"):
        """Возвращает id или None, если email уже занят."""
        try:
            cur = self.db.execute(
                "INSERT INTO users (email, name, password_hash, role) VALUES (?, ?, ?, ?)",
                (email, name, password_hash, role))
        except sqlite3.IntegrityError:
            return None
        return cur.lastrowid
