import pytest

from sqlalchemy import CheckConstraint, DateTime, Integer, Text, event
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import Board, Card, Column, Comment, User


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-comment-test-secret-key-at-least-32-bytes"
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


def create_comment_context():
    user = User(
        name="Comment User",
        email="comment@example.com",
        password_hash="hashed-password",
    )
    db.session.add(user)
    db.session.flush()

    board = Board(
        name="Comment Board",
        created_by=user.id,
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
        title="Comment Test Card",
        order=1.0,
        created_by=user.id,
    )
    db.session.add(card)
    db.session.flush()

    return user, board, column, card


def test_comment_table_and_integer_primary_key():
    assert Comment.__tablename__ == "comments"

    column = Comment.__table__.c.id

    assert isinstance(column.type, Integer)
    assert column.primary_key is True
    assert column.autoincrement is True


def test_comment_card_and_user_foreign_keys():
    card_fk = next(iter(Comment.__table__.c.card_id.foreign_keys))
    user_fk = next(iter(Comment.__table__.c.user_id.foreign_keys))

    assert card_fk.target_fullname == "cards.id"
    assert isinstance(card_fk.column.type, postgresql.UUID)
    assert card_fk.ondelete == "CASCADE"
    assert Comment.__table__.c.card_id.nullable is False

    assert user_fk.target_fullname == "users.id"
    assert user_fk.ondelete == "CASCADE"
    assert Comment.__table__.c.user_id.nullable is False


def test_comment_body_is_required_text():
    column = Comment.__table__.c.body

    assert isinstance(column.type, Text)
    assert column.nullable is False


def test_comment_has_database_non_empty_constraint():
    constraints = [
        constraint
        for constraint in Comment.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert len(constraints) == 1
    assert constraints[0].name == "ck_comments_body_not_empty"
    assert "trim" in str(constraints[0].sqltext).lower()


def test_comment_timestamps_have_defaults_and_update_default():
    table = Comment.__table__

    assert isinstance(table.c.created_at.type, DateTime)
    assert table.c.created_at.nullable is False
    assert table.c.created_at.default.is_callable is True

    assert isinstance(table.c.updated_at.type, DateTime)
    assert table.c.updated_at.nullable is False
    assert table.c.updated_at.default.is_callable is True
    assert table.c.updated_at.onupdate.is_callable is True


def test_comment_relationships_connect_card_and_user():
    assert Comment.card.property.mapper.class_ is Card
    assert Comment.user.property.mapper.class_ is User

    assert Card.comments.property.mapper.class_ is Comment
    assert User.comments.property.mapper.class_ is Comment


def test_comment_can_be_persisted(app):
    with app.app_context():
        user, board, column, card = create_comment_context()

        comment = Comment(
            card_id=card.id,
            user_id=user.id,
            body="This is a valid comment.",
        )

        db.session.add(comment)
        db.session.commit()

        saved = db.session.get(Comment, comment.id)

        assert saved is not None
        assert saved.body == "This is a valid comment."
        assert saved.card_id == card.id
        assert saved.user_id == user.id
        assert saved.created_at is not None
        assert saved.updated_at is not None


def test_comment_relationships_work_in_both_directions(app):
    with app.app_context():
        user, board, column, card = create_comment_context()

        comment = Comment(
            card=card,
            user=user,
            body="Relationship test.",
        )

        db.session.add(comment)
        db.session.commit()

        assert comment.card is card
        assert comment.user is user
        assert comment in card.comments
        assert comment in user.comments


@pytest.mark.parametrize(
    "invalid_body",
    ["", "   ", "\t\n", None],
)
def test_comment_rejects_empty_or_missing_body(app, invalid_body):
    with app.app_context():
        user, board, column, card = create_comment_context()

        comment = Comment(
            card_id=card.id,
            user_id=user.id,
            body=invalid_body,
        )

        db.session.add(comment)

        with pytest.raises(ValueError, match="must not be empty"):
            db.session.commit()

        db.session.rollback()

        count = db.session.query(Comment).count()
        assert count == 0


def test_comment_updated_at_changes_on_update(app):
    with app.app_context():
        user, board, column, card = create_comment_context()

        comment = Comment(
            card_id=card.id,
            user_id=user.id,
            body="Original comment.",
        )

        db.session.add(comment)
        db.session.commit()

        previous_updated_at = comment.updated_at

        comment.body = "Edited comment."
        db.session.commit()

        assert comment.updated_at is not None
        assert comment.updated_at >= previous_updated_at
        assert comment.body == "Edited comment."


def test_deleting_card_cascades_to_comments(app):
    with app.app_context():
        user, board, column, card = create_comment_context()

        comment = Comment(
            card_id=card.id,
            user_id=user.id,
            body="Will be deleted with card.",
        )

        db.session.add(comment)
        db.session.commit()

        comment_id = comment.id

        db.session.delete(card)
        db.session.commit()

        assert db.session.get(Comment, comment_id) is None


def test_deleting_user_cascades_to_comments(app):
    with app.app_context():
        user, board, column, card = create_comment_context()

        comment = Comment(
            card_id=card.id,
            user_id=user.id,
            body="Will be deleted with user.",
        )

        db.session.add(comment)
        db.session.commit()

        comment_id = comment.id

        db.session.delete(user)
        db.session.commit()

        assert db.session.get(Comment, comment_id) is None


def test_comment_repr_does_not_expose_body():
    comment = Comment(
        id=1,
        body="Private comment text",
    )

    representation = repr(comment)

    assert "Comment" in representation
    assert "Private comment text" not in representation

