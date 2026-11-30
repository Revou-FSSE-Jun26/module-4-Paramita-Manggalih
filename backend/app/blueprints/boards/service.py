"""Database services for the boards feature.

This module contains ORM operations only. It does not depend on Flask request
objects, perform HTTP authorization decisions, or commit transactions. The
calling route/request layer owns commit and rollback.
"""

from collections.abc import Mapping
from typing import Any

from sqlalchemy.orm import selectinload, with_loader_criteria

from app.extensions import db
from app.models import Board, BoardMembership, Card, Column, User


_BOARD_FIELDS = {"name", "description"}


def _validate_board_payload(payload: Mapping[str, Any]) -> None:
    """Reject non-mapping payloads and fields outside the Board allowlist."""
    if not isinstance(payload, Mapping):
        raise TypeError("board payload must be a mapping")

    unknown_fields = set(payload) - _BOARD_FIELDS
    if unknown_fields:
        names = ", ".join(sorted(str(field) for field in unknown_fields))
        raise ValueError(f"unsupported board field(s): {names}")


def create_board(board_data: Mapping[str, Any], creator_id: int) -> Board:
    """Create a Board and make its creator the initial administrator.

    The caller is expected to provide data validated by BoardCreateSchema.
    The Board and its administrator membership are flushed together so the
    generated Board ID is available, but this function does not commit.
    """
    _validate_board_payload(board_data)
    if "name" not in board_data:
        raise ValueError("name is required")

    board = Board(
        name=board_data["name"],
        description=board_data.get("description"),
        created_by=creator_id,
    )
    board.memberships.append(
        BoardMembership(user_id=creator_id, role="administrator")
    )

    db.session.add(board)
    db.session.flush()
    return board


def list_boards_for_user(user_id: int) -> list[Board]:
    """Return Boards for which the user has a membership.

    Membership is the access boundary; created_by alone does not grant access.
    Results use a stable newest-first order.
    """
    return (
        db.session.query(Board)
        .join(BoardMembership, BoardMembership.board_id == Board.id)
        .filter(BoardMembership.user_id == user_id)
        .order_by(Board.created_at.desc(), Board.id.desc())
        .all()
    )


def get_board_by_id(board_id: int) -> Board | None:
    """Return a Board with its Columns and active Cards eagerly loaded.

    Soft-deleted Cards are excluded from the nested Board detail collection.
    A missing Board returns None.
    """
    return (
        db.session.query(Board)
        .options(
            selectinload(Board.columns).selectinload(Column.cards),
            with_loader_criteria(
                Card,
                Card.deleted_at.is_(None),
                include_aliases=True,
            ),
        )
        .filter(Board.id == board_id)
        .one_or_none()
    )


def get_board_membership(
    board_id: int,
    user_id: int,
) -> BoardMembership | None:
    """Return the user's membership for a Board, or None if not a member.

    The route layer uses the returned role to make authorization decisions.
    This function deliberately does not decide whether an operation is allowed.
    """
    return (
        db.session.query(BoardMembership)
        .filter(
            BoardMembership.board_id == board_id,
            BoardMembership.user_id == user_id,
        )
        .one_or_none()
    )


def require_board_access(
    board_id: int,
    user_id: int,
    *,
    require_admin: bool = False,
) -> tuple[BoardMembership | None, str | None]:
    """Return (membership, error_message) for the given board and user.

    Encapsulates the two-step authorization check used by GET detail, PATCH,
    and DELETE board endpoints.  The route layer must translate the error
    message into an HTTP response; this function never raises or returns HTTP
    objects.

    Cases:
    - Board does not exist → (None, "Board not found")
    - User is not a member → (None, "Forbidden")
    - require_admin and user is not an administrator → (None, "Forbidden")
    - Otherwise → (membership, None)
    """
    board = db.session.get(Board, board_id)
    if board is None:
        return None, "Board not found"

    membership = get_board_membership(board_id, user_id)
    if membership is None:
        return None, "Forbidden"

    if require_admin and membership.role != "administrator":
        return None, "Forbidden"

    return membership, None


def update_board(
    board_id: int,
    update_data: Mapping[str, Any],
) -> Board | None:
    """Apply validated name/description changes to a Board without committing.

    Returns None if the Board does not exist. The caller is responsible for
    validating request data, authorizing the administrator, and committing.
    """
    _validate_board_payload(update_data)
    if not update_data:
        raise ValueError("at least one board field is required")

    board = db.session.get(Board, board_id)
    if board is None:
        return None

    for field in _BOARD_FIELDS:
        if field in update_data:
            setattr(board, field, update_data[field])

    return board


def delete_board(board_id: int) -> bool:
    """Schedule a permanent Board deletion and return whether it was found.

    Database foreign-key cascades permanently remove memberships, Columns,
    Cards, and their dependent records according to the model constraints.
    The caller owns the transaction and must commit or roll back.
    """
    board = db.session.get(Board, board_id)
    if board is None:
        return False

    db.session.delete(board)
    return True

def get_user_by_email(email: str) -> User | None:
    """Find a registered user by email."""
    return (
        db.session.query(User)
        .filter(User.email == email)
        .one_or_none()
    )


def create_board_membership(
    board_id: int,
    user_id: int,
    role: str = "member",
) -> BoardMembership | None:
    """Create a membership unless the user is already a member."""
    existing = get_board_membership(board_id, user_id)
    if existing is not None:
        return None

    membership = BoardMembership(
        board_id=board_id,
        user_id=user_id,
        role=role,
    )
    db.session.add(membership)
    db.session.flush()
    return membership


def update_board_membership_role(
    board_id: int,
    user_id: int,
    role: str,
) -> BoardMembership | None:
    """Update a member's role without committing."""
    membership = get_board_membership(board_id, user_id)
    if membership is None:
        return None

    membership.role = role
    return membership


def delete_board_membership(board_id: int, user_id: int) -> bool:
    """Delete a membership without committing."""
    membership = get_board_membership(board_id, user_id)
    if membership is None:
        return False

    db.session.delete(membership)
    return True
