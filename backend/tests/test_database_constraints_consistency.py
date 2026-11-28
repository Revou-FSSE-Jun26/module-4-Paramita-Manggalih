import pytest

from sqlalchemy import Float, UniqueConstraint

from app.models import (
    User,
    Board,
    BoardMembership,
    Column as BoardColumn,
    Card,
    CardAssignment,
    Comment,
    Notification,
)


# Nullable specification follows design.md §4.3.
# ActivityLog is excluded because it is optional for the MVP.

MODEL_NULLABILITY_CASES = [
    pytest.param(
        User,
        {
            "id": False,
            "name": False,
            "email": False,
            "password_hash": False,
            "avatar_url": True,
            "created_at": False,
        },
        id="users",
    ),
    pytest.param(
        Board,
        {
            "id": False,
            "name": False,
            "description": True,
            "created_by": True,
            "created_at": False,
        },
        id="boards",
    ),
    pytest.param(
        BoardMembership,
        {
            "id": False,
            "board_id": False,
            "user_id": False,
            "role": False,
            "joined_at": False,
        },
        id="board-memberships",
    ),
    pytest.param(
        BoardColumn,
        {
            "id": False,
            "board_id": False,
            "name": False,
            "order": False,
            "is_done": False,
            "created_at": False,
        },
        id="columns",
    ),
    pytest.param(
        Card,
        {
            "id": False,
            "column_id": False,
            "title": False,
            "description": True,
            "order": False,
            "due_date": True,
            "label_color": True,
            "created_by": True,
            "created_at": False,
            "updated_at": False,
            "deleted_at": True,
            "completed_at": True,
        },
        id="cards",
    ),
    pytest.param(
        CardAssignment,
        {
            "id": False,
            "card_id": False,
            "user_id": False,
            "assigned_at": False,
        },
        id="card-assignments",
    ),
    pytest.param(
        Comment,
        {
            "id": False,
            "card_id": False,
            "user_id": False,
            "body": False,
            "created_at": False,
            "updated_at": False,
        },
        id="comments",
    ),
    pytest.param(
        Notification,
        {
            "id": False,
            "recipient_id": False,
            "actor_id": True,
            "card_id": True,
            "event_type": False,
            "is_read": False,
            "created_at": False,
        },
        id="notifications",
    ),
]


@pytest.mark.parametrize(
    "model, expected_nullability",
    MODEL_NULLABILITY_CASES,
)
def test_model_columns_match_design_nullability(
    model,
    expected_nullability,
):
    table = model.__table__

    actual_columns = set(table.columns.keys())
    expected_columns = set(expected_nullability.keys())

    assert actual_columns == expected_columns

    for column_name, expected_nullable in expected_nullability.items():
        column = table.c[column_name]

        assert column.nullable is expected_nullable, (
            f"{table.name}.{column_name}: "
            f"expected nullable={expected_nullable}, "
            f"got nullable={column.nullable}"
        )


def _unique_column_sets(model):
    return {
        frozenset(column.name for column in constraint.columns)
        for constraint in model.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }


def test_user_email_has_unique_constraint():
    email_column = User.__table__.c.email

    assert email_column.unique is True
    assert frozenset({"email"}) in _unique_column_sets(User)


def test_board_membership_has_unique_board_user_pair():
    expected_pair = frozenset({"board_id", "user_id"})

    assert (
        expected_pair
        in _unique_column_sets(BoardMembership)
    )


def test_card_assignment_has_unique_card_user_pair():
    expected_pair = frozenset({"card_id", "user_id"})

    assert (
        expected_pair
        in _unique_column_sets(CardAssignment)
    )


@pytest.mark.parametrize(
    "model",
    [
        pytest.param(BoardColumn, id="column-order"),
        pytest.param(Card, id="card-order"),
    ],
)
def test_column_and_card_order_use_required_float(model):
    order_column = model.__table__.c.order

    assert isinstance(order_column.type, Float)
    assert order_column.nullable is False