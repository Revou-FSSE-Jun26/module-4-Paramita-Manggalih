from datetime import datetime, timezone
from uuid import UUID

import pytest

from sqlalchemy import DateTime, Float, String, Text, event
from sqlalchemy.dialects import postgresql

from app import create_app
from app.extensions import db
from app.models import Board, Card, Column, User


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-card-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():

        # SQLite foreign keys must be enabled to test CASCADE
        # and SET NULL behavior at database level.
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


def test_card_table_name_and_uuid_primary_key():
    assert Card.__tablename__ == "cards"

    column = Card.__table__.c.id

    assert column.primary_key is True
    assert column.nullable is False
    assert isinstance(column.type, postgresql.UUID)
    assert column.type.as_uuid is True
    assert column.default is not None
    assert column.default.is_callable is True


def test_card_column_uuid_foreign_key():
    column = Card.__table__.c.column_id

    assert column.nullable is False
    assert isinstance(column.type, postgresql.UUID)
    assert column.type.as_uuid is True

    foreign_key = next(iter(column.foreign_keys))

    assert foreign_key.target_fullname == "columns.id"
    assert foreign_key.ondelete == "CASCADE"


def test_card_title_description_and_order_fields():
    table = Card.__table__

    assert isinstance(table.c.title.type, String)
    assert table.c.title.type.length == 500
    assert table.c.title.nullable is False

    assert isinstance(table.c.description.type, Text)
    assert table.c.description.nullable is True

    assert isinstance(table.c.order.type, Float)
    assert table.c.order.nullable is False


def test_card_optional_due_date_label_and_creator():
    table = Card.__table__

    assert isinstance(table.c.due_date.type, DateTime)
    assert table.c.due_date.nullable is True

    assert isinstance(table.c.label_color.type, String)
    assert table.c.label_color.type.length == 50
    assert table.c.label_color.nullable is True

    creator_column = table.c.created_by

    assert creator_column.nullable is True

    creator_fk = next(iter(creator_column.foreign_keys))

    assert creator_fk.target_fullname == "users.id"
    assert creator_fk.ondelete == "SET NULL"


def test_card_timestamp_columns_and_defaults():
    table = Card.__table__

    assert table.c.created_at.nullable is False
    assert table.c.created_at.default is not None
    assert table.c.created_at.default.is_callable is True

    assert table.c.updated_at.nullable is False
    assert table.c.updated_at.default is not None
    assert table.c.updated_at.default.is_callable is True
    assert table.c.updated_at.onupdate is not None
    assert table.c.updated_at.onupdate.is_callable is True

    assert table.c.deleted_at.nullable is True
    assert table.c.deleted_at.default is None

    assert table.c.completed_at.nullable is True
    assert table.c.completed_at.type.timezone is True
    assert table.c.completed_at.default is None


def test_card_relationships_connect_column_and_user():
    assert Card.column.property.mapper.class_ is Column
    assert Card.creator.property.mapper.class_ is User

    assert Column.cards.property.mapper.class_ is Card
    assert User.created_cards.property.mapper.class_ is Card


def test_card_can_be_persisted_with_generated_uuid(app):
    with app.app_context():
        user = User(
            name="Card Creator",
            email="card-creator@example.com",
            password_hash="test-hash",
        )

        board = Board(name="Card Test Board")

        db.session.add_all([user, board])
        db.session.flush()

        column = Column(
            board=board,
            name="To Do",
            order=1.0,
        )

        db.session.add(column)
        db.session.flush()

        card = Card(
            column=column,
            creator=user,
            title="Implement Card model",
            description="Build SQLAlchemy Card entity",
            order=1.0,
            label_color="blue",
        )

        db.session.add(card)
        db.session.commit()

        saved = db.session.get(Card, card.id)

        assert saved is not None
        assert isinstance(saved.id, UUID)
        assert saved.column_id == column.id
        assert saved.created_by == user.id
        assert saved.title == "Implement Card model"
        assert saved.description == "Build SQLAlchemy Card entity"
        assert saved.order == 1.0
        assert saved.label_color == "blue"
        assert saved.deleted_at is None
        assert saved.completed_at is None
        assert saved.created_at is not None
        assert saved.updated_at is not None

        assert saved.column.name == "To Do"
        assert saved.creator.email == "card-creator@example.com"
        assert saved in column.cards
        assert saved in user.created_cards


def test_card_soft_delete_keeps_record(app):
    with app.app_context():
        board = Board(name="Soft Delete Board")

        db.session.add(board)
        db.session.flush()

        column = Column(
            board=board,
            name="To Do",
            order=1.0,
        )

        db.session.add(column)
        db.session.flush()

        card = Card(
            column=column,
            title="Card to archive",
            order=1.0,
        )

        db.session.add(card)
        db.session.commit()

        card_id = card.id
        card.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)

        db.session.commit()

        saved = db.session.get(Card, card_id)

        assert saved is not None
        assert saved.deleted_at is not None


def test_deleting_column_cascades_to_cards(app):
    with app.app_context():
        board = Board(name="Cascade Board")

        db.session.add(board)
        db.session.flush()

        column = Column(
            board=board,
            name="To Do",
            order=1.0,
        )

        db.session.add(column)
        db.session.flush()

        card = Card(
            column=column,
            title="Card to cascade",
            order=1.0,
        )

        db.session.add(card)
        db.session.commit()

        column_id = column.id
        card_id = card.id

        db.session.execute(
            db.delete(Column).where(Column.id == column_id)
        )

        db.session.commit()

        assert db.session.get(Column, column_id) is None
        assert db.session.get(Card, card_id) is None


def test_deleting_creator_sets_created_by_to_null(app):
    with app.app_context():
        user = User(
            name="Temporary Creator",
            email="temporary-creator@example.com",
            password_hash="test-hash",
        )

        board = Board(name="Creator Deletion Board")

        db.session.add_all([user, board])
        db.session.flush()

        column = Column(
            board=board,
            name="To Do",
            order=1.0,
        )

        db.session.add(column)
        db.session.flush()

        card = Card(
            column=column,
            creator=user,
            title="Preserve this card",
            order=1.0,
        )

        db.session.add(card)
        db.session.commit()

        user_id = user.id
        card_id = card.id

        db.session.execute(
            db.delete(User).where(User.id == user_id)
        )

        db.session.commit()

        saved_card = db.session.get(Card, card_id)

        assert db.session.get(User, user_id) is None
        assert saved_card is not None
        assert saved_card.created_by is None
        assert saved_card.creator is None


def test_card_updated_at_changes_on_update(app):
    with app.app_context():
        board = Board(name="Update Timestamp Board")

        db.session.add(board)
        db.session.flush()

        column = Column(
            board=board,
            name="To Do",
            order=1.0,
        )

        db.session.add(column)
        db.session.flush()

        card = Card(
            column=column,
            title="Original title",
            order=1.0,
        )

        db.session.add(card)
        db.session.commit()

        original_updated_at = card.updated_at

        card.title = "Updated title"
        db.session.commit()

        saved = db.session.get(Card, card.id)

        assert saved.title == "Updated title"
        assert saved.updated_at >= original_updated_at