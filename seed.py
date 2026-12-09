"""Демо-данные: python seed.py [--reset]. Создаёт пользователей, комнаты и несколько броней."""
import datetime as dt
import os
import sys

from app import db
from app.config import Config
from app.security import hash_password

PATH = Config.DB_PATH

if "--reset" in sys.argv and os.path.exists(PATH):
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(PATH + suffix):
            os.remove(PATH + suffix)

db.init_schema(PATH)
conn = db.connect(PATH)

if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
    print("БД уже содержит данные. Для пересоздания: python seed.py --reset")
    sys.exit(0)

users = [
    ("admin@office.local", "Администратор", "admin123", "admin"),
    ("anna@office.local", "Анна Лугинец", "user123", "employee"),
    ("ivan@office.local", "Иван Петров", "user123", "employee"),
]
for email, name, pwd, role in users:
    conn.execute("INSERT INTO users (email, name, password_hash, role) VALUES (?,?,?,?)",
                 (email, name, hash_password(pwd), role))

rooms = [
    ("Альфа", 4, 1, "TV,Whiteboard"),
    ("Бета", 6, 1, "Projector,Whiteboard"),
    ("Гамма", 10, 2, "Projector,Video conferencing,Whiteboard"),
    ("Дельта", 12, 2, "Projector,Video conferencing,Phone"),
    ("Омега", 20, 3, "Projector,Video conferencing,Microphones"),
    ("Кубик", 2, 3, "Phone"),
]
for name, cap, floor, eq in rooms:
    conn.execute("INSERT INTO rooms (name, capacity, floor, equipment) VALUES (?,?,?,?)", (name, cap, floor, eq))

today = dt.date.today()
tomorrow = today + dt.timedelta(days=1)
demo = [  # (room, user, title, attendees, day, start, end)
    (1, 2, "Планёрка команды", 4, today, "10:00", "11:00"),
    (2, 3, "Ревью дизайна", 5, today, "11:30", "13:00"),
    (3, 2, "Созвон с клиентом", 8, today, "14:00", "15:30"),
    (5, 3, "Общий митап", 18, today, "16:00", "18:00"),
    (1, 3, "1:1 с руководителем", 2, tomorrow, "09:00", "09:30"),
    (4, 2, "Демо спринта", 10, tomorrow, "15:00", "16:00"),
]
for room, user, title, n, day, s, e in demo:
    conn.execute(
        "INSERT INTO bookings (room_id, user_id, title, attendees, start_time, end_time) VALUES (?,?,?,?,?,?)",
        (room, user, title, n, f"{day}T{s}", f"{day}T{e}"))

print("Готово. Вход: admin@office.local / admin123, anna@office.local / user123, ivan@office.local / user123")
