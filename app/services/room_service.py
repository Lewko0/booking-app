"""Сервис переговорных комнат: каталог, фильтры, управление (админ)."""
from ..errors import ConflictError, NotFoundError, ValidationError
from .booking_service import parse_dt


def _clean_equipment(value):
    if value is None:
        return []
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, list):
        raise ValidationError("Оборудование должно быть списком", field="equipment")
    return [str(x).strip() for x in value if str(x).strip()]


def _validate_room(data):
    name = (data.get("name") or "").strip()
    if not 2 <= len(name) <= 60:
        raise ValidationError("Название комнаты: от 2 до 60 символов", field="name")
    try:
        capacity = int(data.get("capacity"))
        floor = int(data.get("floor", 1))
    except (TypeError, ValueError):
        raise ValidationError("Вместимость и этаж должны быть числами", field="capacity")
    if not 1 <= capacity <= 500:
        raise ValidationError("Вместимость: от 1 до 500", field="capacity")
    return name, capacity, floor, _clean_equipment(data.get("equipment"))


class RoomService:
    def __init__(self, rooms, bookings, logger):
        self.rooms = rooms
        self.bookings = bookings
        self.log = logger

    def list(self, min_capacity=None, equipment=None, start=None, end=None, include_inactive=False):
        rooms = self.rooms.list(only_active=not include_inactive)
        if min_capacity:
            rooms = [r for r in rooms if r["capacity"] >= min_capacity]
        if equipment:
            need = {e.strip().lower() for e in equipment if e.strip()}
            rooms = [r for r in rooms if need <= {e.lower() for e in r["equipment"]}]
        if start and end:
            s, e = parse_dt(start, "start"), parse_dt(end, "end")
            rooms = [r for r in rooms if self.bookings.find_conflict(r["id"], s, e) is None]
        return rooms

    def get(self, room_id):
        room = self.rooms.get(room_id)
        if room is None:
            raise NotFoundError("Комната не найдена")
        return room

    def create(self, data):
        name, capacity, floor, equipment = _validate_room(data)
        room_id = self.rooms.create(name, capacity, floor, equipment)
        if room_id is None:
            raise ConflictError("Комната с таким названием уже существует", field="name")
        self.log.info("Создана комната id=%s name=%s", room_id, name)
        return self.rooms.get(room_id)

    def update(self, room_id, data):
        self.get(room_id)
        name, capacity, floor, equipment = _validate_room(data)
        if not self.rooms.update(room_id, name, capacity, floor, equipment, bool(data.get("is_active", True))):
            raise ConflictError("Комната с таким названием уже существует", field="name")
        self.log.info("Обновлена комната id=%s", room_id)
        return self.rooms.get(room_id)

    def schedule(self, day):
        """Расписание всех активных комнат на день: комнаты + их активные брони."""
        day = day or ""
        parse_dt(day + "T00:00", "date")
        by_room = {}
        for b in self.bookings.list_for_day(day):
            by_room.setdefault(b["room_id"], []).append(b)
        return [dict(r, bookings=by_room.get(r["id"], [])) for r in self.rooms.list()]
