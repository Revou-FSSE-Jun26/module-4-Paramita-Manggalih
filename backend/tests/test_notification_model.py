import pytest

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, event
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import (
    ALLOWED_NOTIFICATION_EVENT_TYPES,
    Board,
    Card,
    Column,
    Notification,
    User,
)


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-notification-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():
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


def create_notification_context():
    recipient = User(
        name="Notification Recipient",
        email="recipient@example.com",
        password_hash="hashed-recipient-password",
    )

    actor = User(
        name="Notification Actor",
        email="actor@example.com",
        password_hash="hashed-actor-password",
    )

    db.session.add_all([recipient, actor])
    db.session.flush()

    board = Board(
        name="Notification Board",
        created_by=actor.id,
    )
    db.session.add(board)
    db.session.flush()

    column = Column(
        board_id=board.id,
        name="To Do",
        order=1.0,
    )
    db.session.add(column)
    db.session.flush()

    card = Card(
        column_id=column.id,
        title="Notification Context Card",
        order=1.0,
        created_by=actor.id,
    )
    db.session.add(card)
    db.session.flush()

    return recipient, actor, board, column, card


def create_notification(recipient, actor, card, event_type="card_assigned"):
    notification = Notification(
        recipient_id=recipient.id,
        actor_id=actor.id if actor else None,
        card_id=card.id if card else None,
        event_type=event_type,
    )

    db.session.add(notification)
    db.session.commit()

    return notification


def test_notification_table_and_integer_primary_key():
    assert Notification.__tablename__ == "notifications"

    column = Notification.__table__.c.id

    assert isinstance(column.type, Integer)
    assert column.primary_key is True
    assert column.autoincrement is True


def test_notification_recipient_foreign_key_is_required():
    column = Notification.__table__.c.recipient_id
    foreign_key = next(iter(column.foreign_keys))

    assert isinstance(column.type, Integer)
    assert column.nullable is False
    assert foreign_key.target_fullname == "users.id"
    assert foreign_key.ondelete == "CASCADE"


def test_notification_actor_foreign_key_is_nullable():
    column = Notification.__table__.c.actor_id
    foreign_key = next(iter(column.foreign_keys))

    assert isinstance(column.type, Integer)
    assert column.nullable is True
    assert foreign_key.target_fullname == "users.id"
    assert foreign_key.ondelete == "SET NULL"


def test_notification_card_foreign_key_is_nullable_uuid():
    column = Notification.__table__.c.card_id
    foreign_key = next(iter(column.foreign_keys))

    assert isinstance(column.type, postgresql.UUID)
    assert column.nullable is True
    assert foreign_key.target_fullname == "cards.id"
    assert foreign_key.ondelete == "SET NULL"


def test_notification_event_type_column_and_allowed_values():
    column = Notification.__table__.c.event_type

    assert isinstance(column.type, String)
    assert column.type.length == 50
    assert column.nullable is False

    assert ALLOWED_NOTIFICATION_EVENT_TYPES == frozenset(
        {"card_assigned", "comment_added"}
    )


def test_notification_database_event_type_constraint():
    constraints = [
        constraint
        for constraint in Notification.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert len(constraints) == 1
    assert constraints[0].name == "ck_notifications_event_type_allowed"

    expression = str(constraints[0].sqltext)

    assert "card_assigned" in expression
    assert "comment_added" in expression


def test_notification_read_status_defaults_to_false():
    column = Notification.__table__.c.is_read

    assert isinstance(column.type, Boolean)
    assert column.nullable is False
    assert column.default.arg is False


def test_notification_created_at_has_utc_default():
    column = Notification.__table__.c.created_at

    assert isinstance(column.type, DateTime)
    assert column.nullable is False
    assert column.default.is_callable is True


def test_notification_relationships_use_explicit_user_foreign_keys():
    assert Notification.recipient.property.mapper.class_ is User
    assert Notification.actor.property.mapper.class_ is User
    assert Notification.card.property.mapper.class_ is Card

    assert User.received_notifications.property.mapper.class_ is Notification
    assert User.acted_notifications.property.mapper.class_ is Notification
    assert Card.notifications.property.mapper.class_ is Notification

    recipient_fk = Notification.recipient.property._user_defined_foreign_keys
    actor_fk = Notification.actor.property._user_defined_foreign_keys

    assert Notification.__table__.c.recipient_id in recipient_fk
    assert Notification.__table__.c.actor_id in actor_fk


def test_notification_can_be_persisted_with_recipient_actor_and_card(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = create_notification(
            recipient,
            actor,
            card,
            "card_assigned",
        )

        saved = db.session.get(Notification, notification.id)

        assert saved is not None
        assert saved.recipient_id == recipient.id
        assert saved.actor_id == actor.id
        assert saved.card_id == card.id
        assert saved.event_type == "card_assigned"
        assert saved.is_read is False
        assert saved.created_at is not None


def test_notification_can_have_nullable_actor_and_card(app):
    with app.app_context():
        recipient = User(
            name="Recipient Only",
            email="recipient-only@example.com",
            password_hash="hashed-password",
        )
        db.session.add(recipient)
        db.session.flush()

        notification = Notification(
            recipient_id=recipient.id,
            actor_id=None,
            card_id=None,
            event_type="comment_added",
        )

        db.session.add(notification)
        db.session.commit()

        saved = db.session.get(Notification, notification.id)

        assert saved is not None
        assert saved.recipient_id == recipient.id
        assert saved.actor_id is None
        assert saved.card_id is None
        assert saved.is_read is False


def test_notification_relationships_resolve_recipient_actor_and_card(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = Notification(
            recipient=recipient,
            actor=actor,
            card=card,
            event_type="comment_added",
        )

        db.session.add(notification)
        db.session.commit()

        assert notification.recipient is recipient
        assert notification.actor is actor
        assert notification.card is card

        assert notification in recipient.received_notifications
        assert notification in actor.acted_notifications
        assert notification in card.notifications


@pytest.mark.parametrize(
    "invalid_event_type",
    ["", "card_created", "comment_deleted", "unknown", None],
)
def test_notification_rejects_unapproved_event_type(app, invalid_event_type):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = Notification(
            recipient_id=recipient.id,
            actor_id=actor.id,
            card_id=card.id,
            event_type=invalid_event_type,
        )

        db.session.add(notification)

        with pytest.raises(ValueError, match="card_assigned or comment_added"):
            db.session.commit()

        db.session.rollback()

        assert db.session.query(Notification).count() == 0


def test_notification_rejects_unapproved_event_type_on_update(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = create_notification(
            recipient,
            actor,
            card,
            "card_assigned",
        )

        notification.event_type = "card_created"

        with pytest.raises(ValueError, match="card_assigned or comment_added"):
            db.session.commit()

        db.session.rollback()

        saved = db.session.get(Notification, notification.id)
        assert saved.event_type == "card_assigned"


def test_database_rejects_unapproved_event_type_outside_orm_events(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        with pytest.raises(IntegrityError):
            db.session.execute(
                Notification.__table__.insert().values(
                    recipient_id=recipient.id,
                    actor_id=actor.id,
                    card_id=card.id,
                    event_type="card_created",
                )
            )
            db.session.commit()

        db.session.rollback()

        assert db.session.query(Notification).count() == 0


def test_deleting_recipient_cascades_to_notifications(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = create_notification(
            recipient,
            actor,
            card,
        )
        notification_id = notification.id

        db.session.query(User).filter_by(
            id=recipient.id
        ).delete(synchronize_session=False)

        db.session.commit()

        assert db.session.get(Notification, notification_id) is None


def test_deleting_actor_sets_actor_id_to_null(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = create_notification(
            recipient,
            actor,
            card,
        )
        notification_id = notification.id

        db.session.query(User).filter_by(
            id=actor.id
        ).delete(synchronize_session=False)

        db.session.commit()

        saved = db.session.get(Notification, notification_id)

        assert saved is not None
        assert saved.recipient_id == recipient.id
        assert saved.actor_id is None


def test_deleting_card_sets_card_id_to_null(app):
    with app.app_context():
        recipient, actor, board, column, card = create_notification_context()

        notification = create_notification(
            recipient,
            actor,
            card,
        )
        notification_id = notification.id

        db.session.query(Card).filter_by(
            id=card.id
        ).delete(synchronize_session=False)

        db.session.commit()

        saved = db.session.get(Notification, notification_id)

        assert saved is not None
        assert saved.recipient_id == recipient.id
        assert saved.card_id is None


def test_notification_repr_does_not_expose_unneeded_data():
    notification = Notification(
        id=1,
        recipient_id=10,
        event_type="comment_added",
    )

    representation = repr(notification)

    assert "Notification" in representation
    assert "recipient_id=10" in representation
    assert "comment_added" in representation

