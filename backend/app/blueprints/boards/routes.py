"""HTTP endpoints for Board CRUD operations."""

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.blueprints.boards.schema import (
    BoardCreateSchema,
    BoardSchema,
    BoardUpdateSchema,
    InviteMemberSchema,
    UpdateMemberRoleSchema,
    MemberSchema,
)
from app.blueprints.boards.service import (
    create_board,
    delete_board,
    get_board_by_id,
    list_boards_for_user,
    require_board_access,
    update_board,
    get_user_by_email,
    create_board_membership,
    update_board_membership_role,
    delete_board_membership,
)
from app.extensions import db
from app.responses import error_response, success_response


bp = Blueprint("boards", __name__, url_prefix="/api/boards")


def _current_user_id() -> int | None:
    """Convert the validated JWT subject to the integer User primary key."""
    identity = get_jwt_identity()
    try:
        return int(identity)
    except (TypeError, ValueError):
        return None


def _invalid_identity_response():
    return error_response("Invalid token identity", 401)


@bp.post("")
@jwt_required()
def create_board_endpoint():
    """Create a Board; the service also creates the creator's administrator membership."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = BoardCreateSchema().load(payload)
    board = create_board(validated_data, creator_id=user_id)
    db.session.commit()

    public_board = BoardSchema(
        only=("id", "name", "description")
    ).dump(board)
    return success_response(public_board, status_code=201)


@bp.get("")
@jwt_required()
def list_boards_endpoint():
    """List only Boards for which the authenticated user has a membership."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    boards = list_boards_for_user(user_id)
    public_boards = BoardSchema(
        only=("id", "name"),
        many=True,
    ).dump(boards)
    return success_response(public_boards)


@bp.get("/<int:board_id>")
@jwt_required()
def get_board_endpoint(board_id: int):
    """Return one Board with nested Columns and active Cards.

    Only board members may read board details (AC-03.6).
    Non-members receive 403.
    """
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    _membership, err = require_board_access(board_id, user_id)
    if err == "Board not found":
        return error_response("Board not found", 404)
    if err == "Forbidden":
        return error_response("Forbidden", 403)

    board = get_board_by_id(board_id)
    if board is None:
        return error_response("Board not found", 404)

    return success_response(BoardSchema().dump(board))


@bp.patch("/<int:board_id>")
@jwt_required()
def update_board_endpoint(board_id: int):
    """Update the allowlisted Board fields.

    Only board administrators may update a board (design §7.4).
    Members and non-members receive 403.
    """
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    _membership, err = require_board_access(board_id, user_id, require_admin=True)
    if err == "Board not found":
        return error_response("Board not found", 404)
    if err == "Forbidden":
        return error_response("Forbidden", 403)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = BoardUpdateSchema().load(payload)
    board = update_board(board_id, validated_data)
    if board is None:
        return error_response("Board not found", 404)

    db.session.commit()
    return success_response(
        BoardSchema(only=("id", "name")).dump(board)
    )


@bp.delete("/<int:board_id>")
@jwt_required()
def delete_board_endpoint(board_id: int):
    """Delete a Board permanently.

    Only board administrators may delete a board (AC-03.5 / design §7.4).
    Members and non-members receive 403.
    """
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    _membership, err = require_board_access(board_id, user_id, require_admin=True)
    if err == "Board not found":
        return error_response("Board not found", 404)
    if err == "Forbidden":
        return error_response("Forbidden", 403)

    deleted = delete_board(board_id)
    if not deleted:
        return error_response("Board not found", 404)

    db.session.commit()
    return success_response({"message": "Board deleted"})


@bp.post("/<int:board_id>/members")
@jwt_required()
def invite_board_member_endpoint(board_id: int):
    """Invite an existing registered user to a Board."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    _membership, err = require_board_access(
        board_id, user_id, require_admin=True
    )
    if err == "Board not found":
        return error_response("Board not found", 404)
    if err == "Forbidden":
        return error_response("Forbidden", 403)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = InviteMemberSchema().load(payload)
    invited_user = get_user_by_email(validated_data["email"])

    if invited_user is None:
        return error_response("User not found", 404)

    membership = create_board_membership(
        board_id=board_id,
        user_id=invited_user.id,
        role="member",
    )
    if membership is None:
        return error_response("User is already a board member", 409)

    db.session.commit()
    return success_response(MemberSchema().dump(membership), status_code=201)


@bp.patch("/<int:board_id>/members/<int:member_user_id>")
@jwt_required()
def update_board_member_endpoint(board_id: int, member_user_id: int):
    """Change a Board member's role. Administrators only."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    _membership, err = require_board_access(
        board_id, user_id, require_admin=True
    )
    if err == "Board not found":
        return error_response("Board not found", 404)
    if err == "Forbidden":
        return error_response("Forbidden", 403)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = UpdateMemberRoleSchema().load(payload)
    membership = update_board_membership_role(
        board_id=board_id,
        user_id=member_user_id,
        role=validated_data["role"],
    )
    if membership is None:
        return error_response("Member not found", 404)

    db.session.commit()
    return success_response({
        "user_id": membership.user_id,
        "role": membership.role,
    })


@bp.delete("/<int:board_id>/members/<int:member_user_id>")
@jwt_required()
def remove_board_member_endpoint(board_id: int, member_user_id: int):
    """Remove a member from a Board. Administrators only."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    _membership, err = require_board_access(
        board_id, user_id, require_admin=True
    )
    if err == "Board not found":
        return error_response("Board not found", 404)
    if err == "Forbidden":
        return error_response("Forbidden", 403)

    deleted = delete_board_membership(board_id, member_user_id)
    if not deleted:
        return error_response("Member not found", 404)

    db.session.commit()
    return success_response({"message": "Member removed"})
