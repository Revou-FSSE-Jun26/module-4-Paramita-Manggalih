import pytest
from sqlalchemy import Integer, String, Text

from app import create_app
from app.extensions import db
from app.models import Board, User


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-board-model-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():
        db.create_all()

        yield application

        db.session.remove()
        db.drop_all()


def test_board_table_name_and_primary_key():
    assert Board.__tablename__ == "boards"

    table = Board.__table__

    assert isinstance(table.c.id.type, Integer)
    assert table.c.id.primary_key is True
    assert table.c.id.nullable is False
    assert table.c.id.autoincrement is True


def test_board_name_and_description_columns():
    table = Board.__table__

    assert isinstance(table.c.name.type, String)
    assert table.c.name.type.length == 255
    assert table.c.name.nullable is False

    assert isinstance(table.c.description.type, Text)
    assert table.c.description.nullable is True


def test_board_creator_foreign_key():
    column = Board.__table__.c.created_by

    assert isinstance(column.type, Integer)
    assert column.nullable is True

    foreign_keys = list(column.foreign_keys)

    assert len(foreign_keys) == 1

    foreign_key = foreign_keys[0]

    assert foreign_key.target_fullname == "users.id"
    assert foreign_key.ondelete == "SET NULL"


def test_board_created_at_default():
    column = Board.__table__.c.created_at

    assert column.nullable is False
    assert column.default is not None


def test_board_creator_relationship():
    assert Board.creator.property.mapper.class_ is User
    assert User.created_boards.property.mapper.class_ is Board


def test_board_can_be_persisted_with_creator(app):
    with app.app_context():
        user = User(
            name="Board Creator",
            email="creator@example.com",
            password_hash="test-hash",
        )

        db.session.add(user)
        db.session.flush()

        board = Board(
            name="RevoTask Development",
            description="Board for development tasks",
            creator=user,
        )

        db.session.add(board)
        db.session.commit()

        saved = db.session.get(Board, board.id)

        assert saved is not None
        assert saved.name == "RevoTask Development"
        assert saved.description == "Board for development tasks"
        assert saved.created_by == user.id
        assert saved.creator.email == "creator@example.com"
        assert saved in user.created_boards
        assert saved.created_at is not None


def test_board_can_exist_without_creator(app):
    with app.app_context():
        board = Board(
            name="Unassigned Board",
            description=None,
            created_by=None,
        )

        db.session.add(board)
        db.session.commit()

        saved = db.session.get(Board, board.id)

        assert saved is not None
        assert saved.created_by is None
        assert saved.description is None


def test_board_repr_does_not_expose_credentials():
    board = Board(
        id=1,
        name="Safe Board",
        created_by=None,
    )

    representation = repr(board)

    assert "Safe Board" in representation
    assert "password" not in representation.lower()