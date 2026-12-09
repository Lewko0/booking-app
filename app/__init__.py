"""Фабрика приложения: собирает конфигурацию, БД, обработчики ошибок и маршруты."""
import os

from flask import Flask, send_from_directory

from . import db
from .config import BASE_DIR, Config
from .controllers import auth, bookings, health, rooms
from .errors import register_error_handlers
from .logging_setup import register_request_logging, setup_logging


def create_app(overrides=None):
    static_dir = os.path.join(BASE_DIR, "static")
    app = Flask(__name__, static_folder=static_dir, static_url_path="/static")
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)

    setup_logging(app)
    db.init_app(app)
    register_error_handlers(app)
    register_request_logging(app)

    for module in (auth, rooms, bookings, health):
        app.register_blueprint(module.bp, url_prefix="/api")

    @app.get("/")
    def index():
        return send_from_directory(static_dir, "index.html")

    app.logger.info("Приложение инициализировано, БД: %s", app.config["DB_PATH"])
    return app
