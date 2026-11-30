"""Unit tests for Board create/update and nested response schemas (T040)."""

from datetime import datetime

import pytest
from marshmallow import ValidationError

from app import create_app
from app.blueprints.boards.schema import BoardCreateSchema, BoardSchema, BoardUpdateSchema
from app.extensions import db
from app.models import Board, Card, Column, User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revo-task-board-schema-test-secret-key-at-least-32-bytes",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FRONTEND_URL": "http://localhost:3000",
    })

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


def test_board_create_schema_accepts_name_and_description():
    payload = BoardCreateSchema().load({
        "name": "Sprint Board",
        "description": "Planning board",
    })

    assert payload == {
        "name": "Sprint Board",
        "description": "Planning board",
    }


def test_board_create_schema_allows_omitted_description():
    assert BoardCreateSchema().load({"name": "Sprint Board"}) == {
        "name": "Sprint Board"
    }


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": ""},
        {"name": "   "},
        {"name": "B" * 256},
    ],
)
def test_board_create_schema_rejects_missing_or_invalid_name(payload):
    with pytest.raises(ValidationError):
        BoardCreateSchema().load(payload)


def test_board_create_schema_allows_null_description():
    assert BoardCreateSchema().load({
        "name": "Sprint Board",
        "description": None,
    }) == {"name": "Sprint Board", "description": None}


def test_board_create_schema_rejects_unknown_or_internal_fields():
    with pytest.raises(ValidationError):
        BoardCreateSchema().load({"name": "Sprint", "created_by": 10})

    with pytest.raises(ValidationError):
        BoardCreateSchema().load({"name": "Sprint", "columns": []})


def test_board_update_schema_accepts_name_only():
    assert BoardUpdateSchema().load({"name": "Updated Board"}) == {
        "name": "Updated Board"
    }


def test_board_update_schema_accepts_description_only_and_null():
    assert BoardUpdateSchema().load({"description": "Updated description"}) == {
        "description": "Updated description"
    }
    assert BoardUpdateSchema().load({"description": None}) == {
        "description": None
    }


def test_board_update_schema_rejects_empty_payload():
    with pytest.raises(ValidationError):
        BoardUpdateSchema().load({})


@pytest.mark.parametrize("name", ["", "   ", "B" * 256])
def test_board_update_schema_rejects_invalid_name(name):
    with pytest.raises(ValidationError):
        BoardUpdateSchema().load({"name": name})


def test_board_update_schema_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        BoardUpdateSchema().load({"name": "Updated", "is_admin": True})


def test_board_schema_serializes_nested_columns_and_only_active_cards(app):
    with app.app_context():
        user = User(
            name="Board Schema User",
            email="board-schema@example.com",
            password_hash="test-hash-that-is-not-returned",
        )
        db.session.add(user)
        db.session.flush()

        board = Board(
            name="Nested Board",
            description="Board detail",
            creator=user,
        )
        db.session.add(board)
        db.session.flush()

        later_column = Column(
            board=board,
            name="In Progress",
            order=2.0,
            is_done=False,
        )
        first_column = Column(
            board=board,
            name="To Do",
            order=1.0,
            is_done=False,
        )
        db.session.add_all([later_column, first_column])
        db.session.flush()

        later_card = Card(
            column=first_column,
            title="Second active card",
            description=None,
            order=2.0,
        )
        first_card = Card(
            column=first_column,
            title="First active card",
            description="Card description",
            order=1.0,
        )
        deleted_card = Card(
            column=first_column,
            title="Soft deleted card",
            order=0.5,
            deleted_at=datetime(2026, 1, 1, 0, 0, 0),
        )
        db.session.add_all([later_card, first_card, deleted_card])
        db.session.commit()

        payload = BoardSchema().dump(board)

        assert payload["id"] == board.id
        assert payload["name"] == "Nested Board"
        assert payload["description"] == "Board detail"
        assert [column["name"] for column in payload["columns"]] == [
            "To Do",
            "In Progress",
        ]

        first_column_payload = payload["columns"][0]
        assert first_column_payload["id"] == str(first_column.id)
        assert first_column_payload["order"] == 1.0
        assert first_column_payload["is_done"] is False
        assert [card["title"] for card in first_column_payload["cards"]] == [
            "First active card",
            "Second active card",
        ]
        assert all(card["deleted_at"] is None for card in first_column_payload["cards"])
        assert all(card["title"] != "Soft deleted card" for card in first_column_payload["cards"])


def test_board_schema_serializes_expected_card_fields_without_credentials(app):
    with app.app_context():
        user = User(
            name="Board Schema User",
            email="board-card-schema@example.com",
            password_hash="secret-password-hash",
        )
        board = Board(name="Board", creator=user)
        column = Column(board=board, name="To Do", order=1.0, is_done=True)
        card = Card(column=column, title="Visible card", order=1.0)
        db.session.add_all([user, board, column, card])
        db.session.commit()

        payload = BoardSchema().dump(board)
        card_payload = payload["columns"][0]["cards"][0]

        assert set(card_payload) == {
            "id",
            "column_id",
            "title",
            "description",
            "order",
            "due_date",
            "label_color",
            "created_by",
            "created_at",
            "updated_at",
            "deleted_at",
            "completed_at",
        }
        assert card_payload["id"] == str(card.id)
        assert card_payload["column_id"] == str(column.id)
        assert card_payload["deleted_at"] is None
        assert "password" not in repr(payload).lower()
        assert "password_hash" not in repr(payload).lower()
        assert "secret-password-hash" not in repr(payload)