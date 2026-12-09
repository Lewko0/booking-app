"""Точка входа: python run.py  (порт 8000, т.к. 5000 на macOS занят AirPlay)."""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.logger.info("Сервер запущен: http://127.0.0.1:%d", port)
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
