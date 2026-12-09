"""Контроллеры (слой представления API): разбирают HTTP и делегируют сервисам."""
from flask import request

from ..errors import ValidationError


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Тело запроса должно быть JSON-объектом")
    return data
