from flask import Blueprint, g, jsonify, request

from ..container import services
from ..security import login_required
from . import json_body

bp = Blueprint("bookings", __name__)


@bp.get("/bookings")
@login_required
def list_bookings():
    return jsonify(services().bookings.list_for(g.user, request.args.get("all") == "1"))


@bp.post("/bookings")
@login_required
def create_booking():
    return jsonify(services().bookings.create(g.user, json_body())), 201


@bp.put("/bookings/<int:booking_id>")
@login_required
def update_booking(booking_id):
    return jsonify(services().bookings.update(g.user, booking_id, json_body()))


@bp.delete("/bookings/<int:booking_id>")
@login_required
def cancel_booking(booking_id):
    return jsonify(services().bookings.cancel(g.user, booking_id))
