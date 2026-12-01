"""Tests for Column schemas and database services."""

import pytest
from sqlalchemy import event
from marshmallow import ValidationError

from app import create_app
from app.extensions import db
from app.models import User, Column
from app.blueprints.columns.schema import (
    ColumnCreateSchema,
    ColumnUpdateSchema,
    ColumnSchema,
    ReorderSchema,
)
from app.blueprints.columns.service import (
    create_column,
    get_column_by_id,
    require_column_access,
    update_column,
)
from app.blueprints.boards.service import create_board


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revo-task-column-schema-service-test-secret-key",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():
        if db.engine.dialect.name == "sqlite":
            @event.listens_for(db.engine, "connect")
            def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


def make_user(email):
    user = User(
        name="Column Test User",
        email=email,
        password_hash="test-hash",
    )
    db.session.add(user)
    db.session.flush()
    return user


def make_board(user):
    return create_board(
        {"name": "Column Test Board"},
        creator_id=user.id,
    )


def test_column_create_schema_accepts_valid_payload(app):
    with app.app_context():
        result = ColumnCreateSchema().load({"name": "To Do"})
        assert result == {"name": "To Do", "is_done": False}


def test_column_create_schema_rejects_blank_name(app):
    with app.app_context():
        with pytest.raises(ValidationError):
            ColumnCreateSchema().load({"name": "   "})


def test_column_create_schema_rejects_unknown_fields(app):
    with app.app_context():
        with pytest.raises(ValidationError):
            ColumnCreateSchema().load(
                {"name": "To Do", "board_id": 999}
            )


def test_column_update_schema_requires_at_least_one_field(app):
    with app.app_context():
        with pytest.raises(ValidationError):
            ColumnUpdateSchema().load({})


def test_reorder_schema_accepts_unique_uuids(app):
    with app.app_context():
        from uuid import uuid4

        first_id = uuid4()
        second_id = uuid4()

        result = ReorderSchema().load({
            "ordered_ids": [str(first_id), str(second_id)]
        })

        assert result["ordered_ids"] == [first_id, second_id]


def test_reorder_schema_rejects_duplicate_uuids(app):
    with app.app_context():
        from uuid import uuid4

        column_id = uuid4()

        with pytest.raises(ValidationError):
            ReorderSchema().load({
                "ordered_ids": [str(column_id), str(column_id)]
            })


def test_create_column_assigns_float_order_and_board_id(app):
    with app.app_context():
        user = make_user("column-create@example.com")
        board = make_board(user)

        first, error = create_column(
            board.id,
            {"name": "To Do"},
            user.id,
        )
        second, second_error = create_column(
            board.id,
            {"name": "In Progress"},
            user.id,
        )

        assert error is None
        assert second_error is None
        assert first.board_id == board.id
        assert second.board_id == board.id
        assert first.order == 1.0
        assert second.order == 2.0
        assert isinstance(first.order, float)
        assert first.is_done is False


def test_create_column_rejects_non_member(app):
    with app.app_context():
        owner = make_user("column-owner@example.com")
        outsider = make_user("column-outsider@example.com")
        board = make_board(owner)

        column, error = create_column(
            board.id,
            {"name": "Unauthorized"},
            outsider.id,
        )

        assert column is None
        assert error == "Forbidden"


def test_create_column_returns_board_not_found(app):
    with app.app_context():
        user = make_user("column-missing-board@example.com")

        column, error = create_column(
            999999,
            {"name": "Orphan"},
            user.id,
        )

        assert column is None
        assert error == "Board not found"


def test_get_column_by_id_returns_created_column(app):
    with app.app_context():
        user = make_user("column-get@example.com")
        board = make_board(user)
        column, error = create_column(
            board.id,
            {"name": "To Do"},
            user.id,
        )

        assert error is None
        assert get_column_by_id(column.id).id == column.id


def test_require_column_access_checks_board_membership(app):
    with app.app_context():
        owner = make_user("column-access-owner@example.com")
        outsider = make_user("column-access-outsider@example.com")
        board = make_board(owner)
        column, error = create_column(
            board.id,
            {"name": "To Do"},
            owner.id,
        )

        assert error is None

        allowed_column, allowed_error = require_column_access(
            column.id,
            owner.id,
        )
        denied_column, denied_error = require_column_access(
            column.id,
            outsider.id,
        )

        assert allowed_column.id == column.id
        assert allowed_error is None
        assert denied_column is None
        assert denied_error == "Forbidden"


def test_update_column_changes_name(app):
    with app.app_context():
        user = make_user("column-update-name@example.com")
        board = make_board(user)
        column, error = create_column(
            board.id,
            {"name": "To Do"},
            user.id,
        )

        updated, update_error = update_column(
            column.id,
            {"name": "Backlog"},
            user.id,
        )

        assert error is None
        assert update_error is None
        assert updated.name == "Backlog"


def test_update_column_changes_is_done(app):
    with app.app_context():
        user = make_user("column-update-done@example.com")
        board = make_board(user)
        column, error = create_column(
            board.id,
            {"name": "Done"},
            user.id,
        )

        updated, update_error = update_column(
            column.id,
            {"is_done": True},
            user.id,
        )

        assert error is None
        assert update_error is None
        assert updated.is_done is True


def test_update_column_rejects_non_member(app):
    with app.app_context():
        owner = make_user("column-update-owner@example.com")
        outsider = make_user("column-update-outsider@example.com")
        board = make_board(owner)
        column, error = create_column(
            board.id,
            {"name": "To Do"},
            owner.id,
        )

        updated, update_error = update_column(
            column.id,
            {"name": "Changed"},
            outsider.id,
        )

        assert error is None
        assert updated is None
        assert update_error == "Forbidden"


def test_update_column_rejects_empty_payload(app):
    with app.app_context():
        user = make_user("column-empty-update@example.com")
        board = make_board(user)
        column, error = create_column(
            board.id,
            {"name": "To Do"},
            user.id,
        )

        with pytest.raises(ValueError):
            update_column(column.id, {}, user.id)


def test_column_schema_serializes_public_fields(app):
    with app.app_context():
        user = make_user("column-serialize@example.com")
        board = make_board(user)
        column, error = create_column(
            board.id,
            {"name": "To Do"},
            user.id,
        )

        result = ColumnSchema().dump(column)

        assert error is None
        assert result["board_id"] == board.id
        assert result["name"] == "To Do"
        assert result["order"] == 1.0
        assert result["is_done"] is False
        assert "id" in result
        assert "created_at" in result
