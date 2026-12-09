"""Конфигурация приложения. Значения можно переопределить переменными окружения."""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    DB_PATH = os.environ.get("BOOKING_DB", os.path.join(BASE_DIR, "booking.db"))
    SECRET_KEY = os.environ.get("BOOKING_SECRET", "dev-secret-change-me-in-production-0123456789")
    JWT_HOURS = int(os.environ.get("BOOKING_JWT_HOURS", "8"))
    # Бизнес-правила бронирования
    WORK_START_HOUR = 8     # офис открыт с 08:00
    WORK_END_HOUR = 22      # и до 22:00
    MIN_DURATION_MIN = 15
    MAX_DURATION_MIN = 8 * 60
    LOG_LEVEL = os.environ.get("BOOKING_LOG_LEVEL", "INFO")
