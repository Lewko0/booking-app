"""Единая модель ошибок: сервисный слой бросает AppError, контроллеры не знают про HTTP-детали."""
from flask import jsonify


class AppError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message, field=None, details=None):
        super().__init__(message)
        self.message = message
        self.field = field
        self.details = details


class ValidationError(AppError):
    status = 422
    code = "validation_error"


class UnauthorizedError(AppError):
    status = 401
    code = "unauthorized"


class ForbiddenError(AppError):
    status = 403
    code = "forbidden"


class NotFoundError(AppError):
    status = 404
    code = "not_found"


class ConflictError(AppError):
    status = 409
    code = "conflict"


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        body = {"error": {"code": err.code, "message": err.message}}
        if err.field:
            body["error"]["field"] = err.field
        if err.details:
            body["error"]["details"] = err.details
        return jsonify(body), err.status

    @app.errorhandler(404)
    def handle_404(_):
        return jsonify({"error": {"code": "not_found", "message": "Ресурс не найден"}}), 404

    @app.errorhandler(405)
    def handle_405(_):
        return jsonify({"error": {"code": "method_not_allowed", "message": "Метод не разрешён"}}), 405

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Необработанная ошибка: %s", err)
        return jsonify({"error": {"code": "internal_error", "message": "Внутренняя ошибка сервера"}}), 500
