"""Репозиторий переговорных комнат."""
import sqlite3


def row_to_room(row):
    d = dict(row)
    d["equipment"] = [e for e in d["equipment"].split(",") if e]
    d["is_active"] = bool(d["is_active"])
    return d


class RoomRepository:
    def __init__(self, db):
        self.db = db

    def get(self, room_id):
        row = self.db.execute("SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()
        return row_to_room(row) if row else None

    def list(self, only_active=True):
        sql = "SELECT * FROM rooms" + (" WHERE is_active = 1" if only_active else "") + " ORDER BY floor, name"
        return [row_to_room(r) for r in self.db.execute(sql)]

    def create(self, name, capacity, floor, equipment):
        try:
            cur = self.db.execute(
                "INSERT INTO rooms (name, capacity, floor, equipment) VALUES (?, ?, ?, ?)",
                (name, capacity, floor, ",".join(equipment)))
        except sqlite3.IntegrityError:
            return None
        return cur.lastrowid

    def update(self, room_id, name, capacity, floor, equipment, is_active):
        try:
            self.db.execute(
                "UPDATE rooms SET name=?, capacity=?, floor=?, equipment=?, is_active=? WHERE id=?",
                (name, capacity, floor, ",".join(equipment), int(is_active), room_id))
        except sqlite3.IntegrityError:
            return False
        return True
