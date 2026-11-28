from datetime import datetime
from uuid import UUID

import pytest
from sqlalchemy import Boolean, Float, String, event
from sqlalchemy.dialects import postgresql

from app import create_app
from app.extensions import db
from app.models import Board, Column


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-column-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():

        # Enable SQLite foreign keys for real CASCADE behavior.
        if db.engine.dialect.name == "sqlite":

            @event.listens_for(db.engine, "connect")
            def _enable_sqlite_foreign_keys(
                dbapi_connection,
                connection_record,
            ):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

            with db.engine.connect() as connection:
                enabled = connection.exec_driver_sql(
                    "PRAGMA foreign_keys"
                ).scalar_one()

                assert enabled == 1

        db.create_all()

        yield application

        db.session.remove()
        db.drop_all()


def test_column_table_name_and_uuid_primary_key():
    assert Column.__tablename__ == "columns"

    column = Column.__table__.c.id

    assert column.primary_key is True
    assert column.nullable is False
    assert isinstance(column.type, postgresql.UUID)
    assert column.type.as_uuid is True
    assert column.default is not None
    assert column.default.is_callable is True


def test_column_board_foreign_key():
    column = Column.__table__.c.board_id

    assert column.nullable is False

    foreign_key = next(iter(column.foreign_keys))

    assert foreign_key.target_fullname == "boards.id"
    assert foreign_key.ondelete == "CASCADE"


def test_column_name_and_order_fields():
    table = Column.__table__

    assert isinstance(table.c.name.type, String)
    assert table.c.name.type.length == 255
    assert table.c.name.nullable is False

    assert isinstance(table.c.order.type, Float)
    assert table.c.order.nullable is False


def test_column_is_done_default_and_created_at():
    table = Column.__table__

    assert isinstance(table.c.is_done.type, Boolean)
    assert table.c.is_done.nullable is False
    assert table.c.is_done.default is not None
    assert table.c.is_done.default.arg is False

    assert table.c.created_at.nullable is False
    assert table.c.created_at.default is not None


def test_column_relationship_with_board():
    assert Column.board.property.mapper.class_ is Board
    assert Board.columns.property.mapper.class_ is Column


def test_column_can_be_persisted_with_generated_uuid(app):
    with app.app_context():
        board = Board(name="Column Test Board")

        db.session.add(board)
        db.session.flush()

        column = Column(
            board=board,
            name="To Do",
            order=1.0,
        )

        db.session.add(column)
        db.session.commit()

        saved = db.session.get(Column, column.id)

        assert saved is not None
        assert isinstance(saved.id, UUID)
        assert saved.board_id == board.id
        assert saved.name == "To Do"
        assert saved.order == 1.0
        assert saved.is_done is False
        assert isinstance(saved.created_at, datetime)
        assert saved.board.name == "Column Test Board"
        assert saved in board.columns


def test_column_can_be_marked_as_done(app):
    with app.app_context():
        board = Board(name="Completed Board")

        db.session.add(board)
        db.session.flush()

        column = Column(
            board=board,
            name="Completed",
            order=2.0,
            is_done=True,
        )

        db.session.add(column)
        db.session.commit()

        saved = db.session.get(Column, column.id)

        assert saved.is_done is True


def test_deleting_board_cascades_to_columns(app):
    with app.app_context():
        board = Board(name="Board To Delete")

        db.session.add(board)
        db.session.flush()

        column = Column(
            board_id=board.id,
            name="Column To Delete",
            order=1.0,
        )

        db.session.add(column)
        db.session.commit()

        board_id = board.id
        column_id = column.id

        # Execute a direct SQLAlchemy DELETE so the database-level
        # ON DELETE CASCADE is tested, not only ORM relationship cascade.
        db.session.execute(
            db.delete(Board).where(Board.id == board_id)
        )
        db.session.commit()

        assert db.session.get(Board, board_id) is None
        assert db.session.get(Column, column_id) is None


def test_column_rejects_missing_board(app):
    with app.app_context():
        column = Column(
            board_id=9999,
            name="Orphan Column",
            order=1.0,
        )

        db.session.add(column)

        with pytest.raises(Exception):
            db.session.commit()

        db.session.rollback()