"""Репозиторий бронирований. Содержит SQL-проверку пересечения интервалов и управление транзакцией."""

_SELECT = """
SELECT b.id, b.room_id, b.user_id, b.title, b.attendees, b.start_time, b.end_time, b.status, b.created_at,
       r.name AS room_name, u.name AS user_name
FROM bookings b
JOIN rooms r ON r.id = b.room_id
JOIN users u ON u.id = b.user_id
"""


class BookingRepository:
    def __init__(self, db):
        self.db = db

    # --- транзакции -------------------------------------------------------
    def begin(self):
        # IMMEDIATE сразу берёт блокировку записи: проверка пересечения и вставка
        # выполняются атомарно, две параллельные брони одного слота невозможны.
        self.db.execute("BEGIN IMMEDIATE")

    def commit(self):
        self.db.execute("COMMIT")

    def rollback(self):
        if self.db.in_transaction:
            self.db.execute("ROLLBACK")

    # --- чтение -----------------------------------------------------------
    def get(self, booking_id):
        row = self.db.execute(_SELECT + " WHERE b.id = ?", (booking_id,)).fetchone()
        return dict(row) if row else None

    def find_conflict(self, room_id, start, end, exclude_id=None):
        """Активная бронь комнаты, пересекающаяся с [start, end). Касание границ не конфликт."""
        sql = _SELECT + """ WHERE b.room_id = ? AND b.status = 'active'
                            AND b.start_time < ? AND b.end_time > ?"""
        params = [room_id, end, start]
        if exclude_id is not None:
            sql += " AND b.id <> ?"
            params.append(exclude_id)
        row = self.db.execute(sql + " LIMIT 1", params).fetchone()
        return dict(row) if row else None

    def list_by_user(self, user_id):
        rows = self.db.execute(_SELECT + " WHERE b.user_id = ? ORDER BY b.start_time DESC", (user_id,))
        return [dict(r) for r in rows]

    def list_all(self):
        return [dict(r) for r in self.db.execute(_SELECT + " ORDER BY b.start_time DESC")]

    def list_for_day(self, day):
        rows = self.db.execute(
            _SELECT + " WHERE b.status = 'active' AND b.start_time >= ? AND b.start_time < ? ORDER BY b.start_time",
            (day + "T00:00", day + "T24:00"))
        return [dict(r) for r in rows]

    # --- запись -----------------------------------------------------------
    def insert(self, room_id, user_id, title, attendees, start, end):
        cur = self.db.execute(
            "INSERT INTO bookings (room_id, user_id, title, attendees, start_time, end_time) VALUES (?,?,?,?,?,?)",
            (room_id, user_id, title, attendees, start, end))
        return cur.lastrowid

    def update(self, booking_id, room_id, title, attendees, start, end):
        self.db.execute(
            "UPDATE bookings SET room_id=?, title=?, attendees=?, start_time=?, end_time=? WHERE id=?",
            (room_id, title, attendees, start, end, booking_id))

    def set_status(self, booking_id, status):
        self.db.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
