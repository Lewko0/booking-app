"""Ручная сборка зависимостей (Dependency Injection): соединение → репозитории → сервисы."""
from types import SimpleNamespace

from flask import current_app, g

from .db import get_db
from .repositories.bookings import BookingRepository
from .repositories.rooms import RoomRepository
from .repositories.users import UserRepository
from .services.auth_service import AuthService
from .services.booking_service import BookingService
from .services.room_service import RoomService


def services():
    if "services" not in g:
        db, log = get_db(), current_app.logger
        users, rooms, bookings = UserRepository(db), RoomRepository(db), BookingRepository(db)
        g.services = SimpleNamespace(
            auth=AuthService(users, log),
            rooms=RoomService(rooms, bookings, log),
            bookings=BookingService(bookings, rooms, current_app.config, log),
        )
    return g.services
