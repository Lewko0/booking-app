from flask import Blueprint, g, jsonify, request

from ..container import services
from ..errors import ValidationError
from ..security import admin_required, login_required
from . import json_body

bp = Blueprint("rooms", __name__)


@bp.get("/rooms")
@login_required
def list_rooms():
    try:
        min_cap = int(request.args["capacity"]) if request.args.get("capacity") else None
    except ValueError:
        raise ValidationError("capacity должен быть числом", field="capacity")
    equipment = [e for e in request.args.get("equipment", "").split(",") if e]
    include_inactive = request.args.get("all") == "1" and g.user["role"] == "admin"  # отключённые комнаты видит только админ
    rooms = services().rooms.list(min_cap, equipment, request.args.get("start"), request.args.get("end"), include_inactive)
    return jsonify(rooms)


@bp.get("/rooms/<int:room_id>")
@login_required
def get_room(room_id):
    return jsonify(services().rooms.get(room_id))


@bp.post("/rooms")
@admin_required
def create_room():
    return jsonify(services().rooms.create(json_body())), 201


@bp.put("/rooms/<int:room_id>")
@admin_required
def update_room(room_id):
    return jsonify(services().rooms.update(room_id, json_body()))


@bp.get("/schedule")
@login_required
def schedule():
    return jsonify(services().rooms.schedule(request.args.get("date")))
