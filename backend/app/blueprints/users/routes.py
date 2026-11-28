"""HTTP routes for the users feature."""

from flask import Blueprint
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.blueprints.users.schema import UserSchema
from app.blueprints.users.service import get_user_by_id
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