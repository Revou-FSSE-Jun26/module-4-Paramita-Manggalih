import pytest

from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID

from app.models import (
    Card,
    CardAssignment,
    Column as BoardColumn,
    Comment,
    Notification,
)


UUID_COLUMN_CASES = [
    pytest.param(
        BoardColumn.__table__.c.id,
        None,
        None,
        False,
        True,
        id="column-id",
    ),
    pytest.param(
        Card.__table__.c.id,
        None,
        None,
        False,
        True,
        id="card-id",
    ),
    pytest.param(
        Card.__table__.c.column_id,
        "columns.id",
        "CASCADE",
        False,
        False,
        id="card-column-id",
    ),
    pytest.param(
        CardAssignment.__table__.c.card_id,
        "cards.id",
        "CASCADE",
        False,
        False,
        id="card-assignment-card-id",
    ),
    pytest.param(
        Comment.__table__.c.card_id,
        "cards.id",
        "CASCADE",
        False,
        False,
        id="comment-card-id",
    ),
    pytest.param(
        Notification.__table__.c.card_id,
        "cards.id",
        "SET NULL",
        True,
        False,
        id="notification-card-id",
    ),
]


@pytest.mark.parametrize(
    "column, expected_target, expected_ondelete, expected_nullable, expected_primary_key",
    UUID_COLUMN_CASES,
)
def test_uuid_columns_match_design(
    column,
    expected_target,
    expected_ondelete,
    expected_nullable,
    expected_primary_key,
):
    # All UUID fields must use PostgreSQL native UUID with as_uuid=True.
    assert isinstance(column.type, PostgreSQLUUID)
    assert column.type.as_uuid is True

    # Primary key and nullability must match the design.
    assert column.primary_key is expected_primary_key
    assert column.nullable is expected_nullable

    foreign_keys = list(column.foreign_keys)

    if expected_target is None:
        assert foreign_keys == []
    else:
        assert len(foreign_keys) == 1

        foreign_key = foreign_keys[0]

        assert foreign_key.target_fullname == expected_target
        assert foreign_key.ondelete == expected_ondelete

        # Referenced UUID column must also use native PostgreSQL UUID.
        referenced_type = foreign_key.column.type

        assert isinstance(referenced_type, PostgreSQLUUID)
        assert referenced_type.as_uuid is True