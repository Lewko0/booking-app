"""Сервис бронирований — ядро бизнес-логики.

Здесь живут правила: валидация времени, рабочие часы, вместимость, права доступа
и главный алгоритм — атомарная проверка пересечения интервалов.
"""
import datetime as dt

from ..errors import ConflictError, ForbiddenError, NotFoundError, ValidationError

FMT = "%Y-%m-%dT%H:%M"


def parse_dt(value, field):
    """Разбирает 'YYYY-MM-DDTHH:MM' и возвращает нормализованную строку."""
    try:
        return dt.datetime.fromisoformat(str(value)).strftime(FMT)
    except (TypeError, ValueError):
        raise ValidationError("Некорректная дата/время, ожидается YYYY-MM-DDTHH:MM", field=field)


def intervals_overlap(a_start, a_end, b_start, b_end):
    """Полуоткрытые интервалы [start, end): 10:00–11:00 и 11:00–12:00 НЕ пересекаются."""
    return a_start < b_end and a_end > b_start


class BookingService:
    def __init__(self, bookings, rooms, config, logger, now=None):
        self.bookings = bookings
        self.rooms = rooms
        self.cfg = config
        self.log = logger
        self.now = now or dt.datetime.now

    # --- валидация --------------------------------------------------------
    def _validate(self, room_id, title, attendees, start, end):
        room = self.rooms.get(room_id) if isinstance(room_id, int) else None
        if room is None or not room["is_active"]:
            raise NotFoundError("Комната не найдена или недоступна", field="room_id")
        title = (title or "").strip()
        if not 1 <= len(title) <= 100:
            raise ValidationError("Название встречи: от 1 до 100 символов", field="title")
        try:
            attendees = int(attendees if attendees is not None else 1)
        except (TypeError, ValueError):
            raise ValidationError("Число участников должно быть числом", field="attendees")
        if attendees < 1:
            raise ValidationError("Участников должно быть не меньше 1", field="attendees")
        if attendees > room["capacity"]:
            raise ValidationError(f"Вместимость комнаты — {room['capacity']} чел.", field="attendees")

        start, end = parse_dt(start, "start"), parse_dt(end, "end")
        s, e = dt.datetime.strptime(start, FMT), dt.datetime.strptime(end, FMT)
        if e <= s:
            raise ValidationError("Окончание должно быть позже начала", field="end")
        minutes = (e - s).total_seconds() / 60
        if minutes < self.cfg["MIN_DURATION_MIN"]:
            raise ValidationError(f"Минимальная длительность — {self.cfg['MIN_DURATION_MIN']} мин", field="end")
        if minutes > self.cfg["MAX_DURATION_MIN"]:
            raise ValidationError("Максимальная длительность — 8 часов", field="end")
        if s.date() != e.date():
            raise ValidationError("Встреча должна укладываться в один день", field="end")
        open_t = s.replace(hour=self.cfg["WORK_START_HOUR"], minute=0)
        close_t = s.replace(hour=self.cfg["WORK_END_HOUR"], minute=0)
        if s < open_t or e > close_t:
            raise ValidationError(
                f"Бронирование возможно с {self.cfg['WORK_START_HOUR']:02d}:00 до {self.cfg['WORK_END_HOUR']:02d}:00",
                field="start")
        if s < self.now().replace(second=0, microsecond=0):
            raise ValidationError("Нельзя бронировать время в прошлом", field="start")
        return title, attendees, start, end

    @staticmethod
    def _conflict_error(conflict):
        return ConflictError(
            f"Время занято: «{conflict['title']}» ({conflict['start_time'][11:]}–{conflict['end_time'][11:]})",
            field="start",
            details={"booking_id": conflict["id"], "start": conflict["start_time"], "end": conflict["end_time"]})

    def _get_owned(self, booking_id, user):
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise NotFoundError("Бронь не найдена")
        if user["role"] != "admin" and booking["user_id"] != user["id"]:
            raise ForbiddenError("Можно изменять только свои брони")
        return booking

    # --- сценарии ---------------------------------------------------------
    def create(self, user, data):
        room_id = data.get("room_id")
        title, attendees, start, end = self._validate(
            room_id, data.get("title"), data.get("attendees"), data.get("start"), data.get("end"))
        self.bookings.begin()
        try:
            conflict = self.bookings.find_conflict(room_id, start, end)
            if conflict:
                raise self._conflict_error(conflict)
            booking_id = self.bookings.insert(room_id, user["id"], title, attendees, start, end)
            self.bookings.commit()
        except Exception:
            self.bookings.rollback()
            raise
        self.log.info("Создана бронь id=%s room=%s %s–%s user=%s", booking_id, room_id, start, end[11:], user["id"])
        return self.bookings.get(booking_id)

    def update(self, user, booking_id, data):
        current = self._get_owned(booking_id, user)
        if current["status"] != "active":
            raise ConflictError("Отменённую бронь изменить нельзя")
        room_id = data.get("room_id", current["room_id"])
        title, attendees, start, end = self._validate(
            room_id, data.get("title", current["title"]), data.get("attendees", current["attendees"]),
            data.get("start", current["start_time"]), data.get("end", current["end_time"]))
        self.bookings.begin()
        try:
            conflict = self.bookings.find_conflict(room_id, start, end, exclude_id=booking_id)
            if conflict:
                raise self._conflict_error(conflict)
            self.bookings.update(booking_id, room_id, title, attendees, start, end)
            self.bookings.commit()
        except Exception:
            self.bookings.rollback()
            raise
        self.log.info("Изменена бронь id=%s user=%s", booking_id, user["id"])
        return self.bookings.get(booking_id)

    def cancel(self, user, booking_id):
        current = self._get_owned(booking_id, user)
        if current["status"] == "cancelled":
            raise ConflictError("Бронь уже отменена")
        self.bookings.set_status(booking_id, "cancelled")
        self.log.info("Отменена бронь id=%s user=%s", booking_id, user["id"])
        return self.bookings.get(booking_id)

    def list_for(self, user, all_users=False):
        if all_users:
            if user["role"] != "admin":
                raise ForbiddenError("Список всех броней доступен администратору")
            return self.bookings.list_all()
        return self.bookings.list_by_user(user["id"])
