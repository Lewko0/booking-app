from flask import Blueprint, g, jsonify

from ..container import services
from ..security import login_required
from . import json_body

bp = Blueprint("auth", __name__)


@bp.post("/auth/register")
def register():
    d = json_body()
    return jsonify(services().auth.register(d.get("email"), d.get("name"), d.get("password"))), 201


@bp.post("/auth/login")
def login():
    d = json_body()
    return jsonify(services().auth.login(d.get("email"), d.get("password")))


@bp.get("/auth/me")
@login_required
def me():
    return jsonify(g.user)
