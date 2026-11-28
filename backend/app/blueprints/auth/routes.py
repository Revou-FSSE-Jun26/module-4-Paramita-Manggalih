"""HTTP routes for the auth feature."""

from flask import Blueprint, request

from app.blueprints.auth.schema import LoginSchema, RegisterSchema
from app.blueprints.auth.service import (
    DuplicateEmailError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)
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

@bp.post("/login")
def login():
    """Verify credentials and return a JWT access token."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = LoginSchema().load(payload)

    try:
        token_data = authenticate_user(validated_data)
    except InvalidCredentialsError:
        return error_response("Invalid credentials", 401)

    return success_response(
        token_data,
        status_code=200,
        allow_access_token=True,
    )
