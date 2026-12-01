"""Database services for the Columns feature.

This module contains ORM operations only. It does not depend on Flask request
objects or commit transactions. The calling route/request layer owns commit
and rollback.
"""

from collections.abc import Mapping
from datetime import datetime, timezone
from math import isfinite
from typing import Any
from uuid import UUID

from app.extensions import db
from app.models import Board, Card, Column
from app.blueprints.boards.service import require_board_access


_COLUMN_FIELDS = {"name", "is_done"}


def _validate_column_payload(payload: Mapping[str, Any]) -> None:
    """Reject invalid payloads and fields outside the Column allowlist."""
    if not isinstance(payload, Mapping):
        raise TypeError("column payload must be a mapping")

    unknown_fields = set(payload) - _COLUMN_FIELDS
    if unknown_fields:
        names = ", ".join(
            sorted(str(field) for field in unknown_fields)
        )
        raise ValueError(f"unsupported column field(s): {names}")

    if "name" in payload:
        name = payload["name"]
        if not isinstance(name, str):
            raise TypeError("column name must be a string")
        if not name.strip():
            raise ValueError("column name must not be blank")
        if len(name) > 255:
            raise ValueError("column name must not exceed 255 characters")

    if "is_done" in payload and type(payload["is_done"]) is not bool:
        raise TypeError("is_done must be a boolean")


def get_column_by_id(column_id: UUID) -> Column | None:
    """Return a Column by UUID, or None when it does not exist."""
    return db.session.get(Column, column_id)


def require_column_access(
    column_id: UUID,
    user_id: int,
) -> tuple[Column | None, str | None]:
    """Return (Column, None) when the user belongs to its Board.

    A missing Column returns 'Column not found'. Board membership is checked
    using the shared Board authorization service.
    """
    column = get_column_by_id(column_id)
    if column is None:
        return None, "Column not found"

    _, error = require_board_access(column.board_id, user_id)
    if error is not None:
        return None, error

    return column, None


def create_column(
    board_id: int,
    column_data: Mapping[str, Any],
    user_id: int,
) -> tuple[Column | None, str | None]:
    """Create a Column at the end of a Board's Column list.

    The user must be a member of the target Board. The new order is stored as
    a Float and starts at 1.0, increasing by 1.0 for each appended Column.
    This function flushes but does not commit.
    """
    _, access_error = require_board_access(board_id, user_id)
    if access_error is not None:
        return None, access_error

    _validate_column_payload(column_data)

    if "name" not in column_data:
        raise ValueError("name is required")

    last_order = (
        db.session.query(db.func.max(Column.order))
        .filter(Column.board_id == board_id)
        .scalar()
    )

    next_order = 1.0 if last_order is None else float(last_order) + 1.0

    if not isfinite(next_order) or next_order <= 0:
        raise ValueError("unable to calculate a valid Column order")

    column = Column(
        board_id=board_id,
        name=column_data["name"].strip(),
        order=float(next_order),
        is_done=column_data.get("is_done", False),
    )

    db.session.add(column)
    db.session.flush()

    return column, None


def update_column(
    column_id: UUID,
    update_data: Mapping[str, Any],
    user_id: int,
) -> tuple[Column | None, str | None]:
    """Apply validated Column changes after checking Board membership.

    When is_done changes from False to True, active Cards in the Column
    receive the current UTC completion timestamp. Changing it back to False
    does not erase existing Card completion timestamps.

    This function does not commit.
    """
    column, access_error = require_column_access(column_id, user_id)
    if access_error is not None:
        return None, access_error

    _validate_column_payload(update_data)

    if not update_data:
        raise ValueError("at least one column field is required")

    if "name" in update_data:
        column.name = update_data["name"].strip()

    if "is_done" in update_data:
        was_done = column.is_done
        will_be_done = update_data["is_done"]

        column.is_done = will_be_done

        if not was_done and will_be_done:
            completed_at = datetime.now(timezone.utc).replace(tzinfo=None)

            db.session.query(Card).filter(
                Card.column_id == column.id,
                Card.deleted_at.is_(None),
            ).update(
                {Card.completed_at: completed_at},
                synchronize_session="fetch",
            )

    db.session.flush()
    return column, None


def delete_column(
    column_id: UUID,
    user_id: int,
) -> tuple[Column | None, str | None]:
    """Delete a Column according to Board membership and Card occupancy.

    Board Administrators may delete populated Columns. Other Board members
    may delete only Columns with no Card records, including soft-deleted Cards.

    The ORM/database cascade permanently removes Cards, assignments, and
    comments. Notifications are preserved through their ON DELETE SET NULL
    foreign key. The caller owns the transaction and must commit or roll back.
    """
    column = get_column_by_id(column_id)
    if column is None:
        return None, "Column not found"

    membership, access_error = require_board_access(
        column.board_id,
        user_id,
    )
    if access_error is not None:
        return None, access_error

    card_count = (
        db.session.query(Card.id)
        .filter(Card.column_id == column.id)
        .count()
    )

    if membership.role != "administrator" and card_count > 0:
        return None, "Column is not empty"

    db.session.delete(column)

    return column, None


def reorder_columns(
    board_id: int,
    ordered_ids: list[UUID],
    user_id: int,
) -> tuple[bool, str | None]:
    # Full-list reorder. Caller owns transaction commit/rollback.
    _, access_error = require_board_access(board_id, user_id)
    if access_error is not None:
        return False, access_error

    if not isinstance(ordered_ids, list):
        return False, "Invalid column IDs"
    try:
        submitted_ids = set(ordered_ids)
    except TypeError:
        return False, "Invalid column IDs"
    if len(submitted_ids) != len(ordered_ids):
        return False, "Invalid column IDs"

    columns = db.session.query(Column).filter(
        Column.board_id == board_id
    ).all()
    by_id = {column.id: column for column in columns}
    if len(ordered_ids) != len(columns) or submitted_ids != set(by_id):
        return False, "Invalid column IDs"

    for index, column_id in enumerate(ordered_ids, start=1):
        by_id[column_id].order = float(index)

    db.session.flush()
    return True, None
