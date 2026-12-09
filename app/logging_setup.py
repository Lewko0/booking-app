"""Логирование в консоль сервера: старт, каждый HTTP-запрос и бизнес-события."""
import logging
import sys
import time
from flask import g, request


def setup_logging(app):
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S"))
    app.logger.handlers = [handler]
    app.logger.setLevel(app.config.get("LOG_LEVEL", "INFO"))
    app.logger.propagate = False
    logging.getLogger("werkzeug").setLevel(logging.ERROR)  # свои логи запросов ниже


def register_request_logging(app):
    @app.before_request
    def _start():
        g.t0 = time.perf_counter()

    @app.after_request
    def _log(resp):
        if request.path.startswith("/api"):
            ms = (time.perf_counter() - g.get("t0", time.perf_counter())) * 1000
            uid = g.get("user", {}).get("id") if g.get("user") else "-"
            level = logging.WARNING if resp.status_code >= 400 else logging.INFO
            app.logger.log(level, "%-6s %-28s -> %d  %5.1f ms  user=%s",
                           request.method, request.full_path.rstrip("?"), resp.status_code, ms, uid)
        return resp
