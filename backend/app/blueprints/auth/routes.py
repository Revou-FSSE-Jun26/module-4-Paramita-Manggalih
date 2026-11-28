"""HTTP routes for the auth feature."""

from flask import Blueprint, request

from app.blueprints.auth.schema import RegisterSchema
from app.blueprints.auth.service import DuplicateEmailError, register_user
from app.responses import error_response, success_response


bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    """Register a user and return a credential-free public representation."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = RegisterSchema().load(payload)

    try:
        public_user = register_user(validated_data)
    except DuplicateEmailError:
        return error_response("Email already registered", 409)

    return success_response(public_user, status_code=201)
