"""HTTP routes for the users feature."""

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.blueprints.users.schema import ProfileUpdateSchema, UserSchema
from app.blueprints.users.service import (
    DuplicateProfileEmailError,
    InvalidProfileUpdateError,
    get_user_by_id,
    update_user_profile,
)
from app.responses import error_response, success_response


bp = Blueprint("users", __name__, url_prefix="/api/users")


@bp.get("/me")
@jwt_required()
def get_current_user():
    """Return the authenticated user's public profile."""
    user = get_user_by_id(get_jwt_identity())
    if user is None:
        return error_response("User not found", 404)

    # Keep this endpoint contract limited to public profile fields.
    public_profile = UserSchema(
        only=("id", "name", "email", "avatar_url")
    ).dump(user)
    return success_response(public_profile)

@bp.patch("/me")
@jwt_required()
def update_current_user():
    """Update the authenticated user's allowlisted profile fields."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    # Marshmallow validation errors use the application's standard 422 handler,
    # consistent with the auth Blueprint's request schema handling.
    validated_data = ProfileUpdateSchema().load(payload)

    user = get_user_by_id(get_jwt_identity())
    if user is None:
        return error_response("User not found", 404)

    try:
        updated_user = update_user_profile(user, validated_data)
    except DuplicateProfileEmailError:
        return error_response("Email already registered", 409)
    except InvalidProfileUpdateError:
        return error_response("Invalid profile update", 422)

    public_profile = UserSchema(
        only=("id", "name", "email", "avatar_url")
    ).dump(updated_user)
    return success_response(public_profile)
