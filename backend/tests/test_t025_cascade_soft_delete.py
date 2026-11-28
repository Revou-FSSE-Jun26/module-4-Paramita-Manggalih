from datetime import datetime

import pytest
from sqlalchemy import delete, event

from app import create_app
from app.extensions import db
from app.models import (
    Board,
    BoardMembership,
    Card,
    CardAssignment,
    Column as BoardColumn,
    Comment,
    Notification,
    User,
)
from app.blueprints.cards.service import (
    active_cards_query,
    soft_delete_card,
)


@pytest.fixture
def app():
    """Create an isolated SQLite application for T025 cascade tests."""
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-t025-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():
        # Enable SQLite FK behavior before creating test tables.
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


def create_card_graph():
    """Create a connected Board, Card and related-record graph."""
    user = User(
        name="T025 Test User",
        email="t025-user@example.com",
        password_hash="test-hash",
    )

    db.session.add(user)
    db.session.flush()

    board = Board(
        name="T025 Test Board",
        created_by=user.id,
    )

    db.session.add(board)
    db.session.flush()

    membership = BoardMembership(
        board_id=board.id,
        user_id=user.id,
        role="administrator",
    )

    column = BoardColumn(
        board_id=board.id,
        name="T025 To Do",
        order=1.0,
    )

    db.session.add_all([membership, column])
    db.session.flush()

    card = Card(
        column_id=column.id,
        title="T025 Test Card",
        order=1.0,
        created_by=user.id,
    )

    db.session.add(card)
    db.session.flush()

    assignment = CardAssignment(
        card_id=card.id,
        user_id=user.id,
    )

    comment = Comment(
        card_id=card.id,
        user_id=user.id,
        body="T025 test comment",
    )

    notification = Notification(
        recipient_id=user.id,
        actor_id=user.id,
        card_id=card.id,
        event_type="comment_added",
    )

    db.session.add_all([
        assignment,
        comment,
        notification,
    ])

    db.session.commit()

    return {
        "user_id": user.id,
        "board_id": board.id,
        "membership_id": membership.id,
        "column_id": column.id,
        "card_id": card.id,
        "assignment_id": assignment.id,
        "comment_id": comment.id,
        "notification_id": notification.id,
    }


def test_user_card_assignment_relationship_has_delete_cascade():
    relationship = User.__mapper__.relationships["card_assignments"]

    assert "delete" in relationship.cascade
    assert relationship.passive_deletes is True


def test_soft_delete_sets_timestamp_and_keeps_related_records(app):
    with app.app_context():
        ids = create_card_graph()

        timestamp = datetime(2026, 11, 28, 7, 0, 0)

        deleted = soft_delete_card(
            ids["card_id"],
            deleted_at=timestamp,
        )

        assert deleted is not None
        assert deleted.id == ids["card_id"]
        assert deleted.deleted_at == timestamp

        db.session.commit()
        db.session.expire_all()

        saved_card = db.session.get(Card, ids["card_id"])

        assert saved_card is not None
        assert saved_card.deleted_at == timestamp

        active_card = (
            active_cards_query()
            .filter(Card.id == ids["card_id"])
            .one_or_none()
        )

        assert active_card is None

        assert db.session.get(
            CardAssignment,
            ids["assignment_id"],
        ) is not None

        assert db.session.get(
            Comment,
            ids["comment_id"],
        ) is not None

        notification = db.session.get(
            Notification,
            ids["notification_id"],
        )

        assert notification is not None
        assert notification.card_id == ids["card_id"]

        # Repeated soft-delete is idempotent.
        assert soft_delete_card(ids["card_id"]) is None


def test_column_hard_delete_cascades_card_children_and_preserves_notification(app):
    with app.app_context():
        ids = create_card_graph()

        db.session.execute(
            delete(BoardColumn).where(
                BoardColumn.id == ids["column_id"]
            )
        )

        db.session.commit()
        db.session.expire_all()

        assert db.session.get(
            BoardColumn,
            ids["column_id"],
        ) is None

        assert db.session.get(Card, ids["card_id"]) is None

        assert db.session.get(
            CardAssignment,
            ids["assignment_id"],
        ) is None

        assert db.session.get(
            Comment,
            ids["comment_id"],
        ) is None

        notification = db.session.get(
            Notification,
            ids["notification_id"],
        )

        assert notification is not None
        assert notification.card_id is None

        assert db.session.get(Board, ids["board_id"]) is not None


def test_board_hard_delete_cascades_entire_descendant_graph(app):
    with app.app_context():
        ids = create_card_graph()

        db.session.execute(
            delete(Board).where(
                Board.id == ids["board_id"]
            )
        )

        db.session.commit()
        db.session.expire_all()

        assert db.session.get(Board, ids["board_id"]) is None

        assert db.session.get(
            BoardMembership,
            ids["membership_id"],
        ) is None

        assert db.session.get(
            BoardColumn,
            ids["column_id"],
        ) is None

        assert db.session.get(Card, ids["card_id"]) is None

        assert db.session.get(
            CardAssignment,
            ids["assignment_id"],
        ) is None

        assert db.session.get(
            Comment,
            ids["comment_id"],
        ) is None

        notification = db.session.get(
            Notification,
            ids["notification_id"],
        )

        assert notification is not None
        assert notification.card_id is None


def test_board_cascade_rollback_preserves_consistent_graph(app):
    with app.app_context():
        ids = create_card_graph()

        db.session.execute(
            delete(Board).where(
                Board.id == ids["board_id"]
            )
        )

        db.session.rollback()
        db.session.expire_all()

        assert db.session.get(Board, ids["board_id"]) is not None

        assert db.session.get(
            BoardColumn,
            ids["column_id"],
        ) is not None

        assert db.session.get(Card, ids["card_id"]) is not None

        assert db.session.get(
            CardAssignment,
            ids["assignment_id"],
        ) is not None

        assert db.session.get(
            Comment,
            ids["comment_id"],
        ) is not None

        notification = db.session.get(
            Notification,
            ids["notification_id"],
        )

        assert notification is not None
        assert notification.card_id == ids["card_id"]


def test_orm_user_delete_removes_loaded_card_assignments(app):
    with app.app_context():
        ids = create_card_graph()

        user = db.session.get(User, ids["user_id"])

        # Load the relationship to exercise ORM delete cascade.
        assert len(user.card_assignments) == 1

        db.session.delete(user)
        db.session.commit()
        db.session.expire_all()

        assert db.session.get(User, ids["user_id"]) is None

        assert db.session.get(
            CardAssignment,
            ids["assignment_id"],
        ) is None

        # Board and Card survive user deletion.
        board = db.session.get(Board, ids["board_id"])
        card = db.session.get(Card, ids["card_id"])

        assert board is not None
        assert card is not None

        # Creator references use ON DELETE SET NULL.
        assert board.created_by is None
        assert card.created_by is None

        # The recipient notification is deleted with the user.
        assert db.session.get(
            Notification,
            ids["notification_id"],
        ) is None