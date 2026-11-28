import pytest

from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import (
    Board,
    BoardMembership,
    Card,
    CardAssignment,
    Column,
    User,
)


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-assignment-test-secret-key-at-least-32-bytes"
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


def create_assignment_context():
    """Create a board, its member, a column, and a card."""

    user = User(
        name="Assigned User",
        email="assigned@example.com",
        password_hash="test-hash",
    )

    board = Board(name="Assignment Board")

    db.session.add_all([user, board])
    db.session.flush()

    membership = BoardMembership(
        board_id=board.id,
        user_id=user.id,
        role="member",
    )

    column = Column(
        board_id=board.id,
        name="In Progress",
        order=1.0,
    )

    db.session.add_all([membership, column])
    db.session.flush()

    card = Card(
        column_id=column.id,
        title="Assigned Task",
        order=1.0,
    )

    db.session.add(card)
    db.session.commit()

    return user, board, column, card


def test_assignment_table_and_integer_primary_key():
    assert CardAssignment.__tablename__ == "card_assignments"

    table = CardAssignment.__table__

    assert table.c.id.primary_key is True
    assert table.c.id.nullable is False
    assert table.c.id.autoincrement is True


def test_assignment_card_and_user_foreign_keys():
    table = CardAssignment.__table__

    card_column = table.c.card_id
    user_column = table.c.user_id

    assert card_column.nullable is False
    assert user_column.nullable is False

    from sqlalchemy.dialects import postgresql

    assert isinstance(card_column.type, postgresql.UUID)
    assert card_column.type.as_uuid is True

    card_fk = next(iter(card_column.foreign_keys))
    user_fk = next(iter(user_column.foreign_keys))

    assert card_fk.target_fullname == "cards.id"
    assert card_fk.ondelete == "CASCADE"

    assert user_fk.target_fullname == "users.id"
    assert user_fk.ondelete == "CASCADE"


def test_assignment_timestamp_has_default():
    column = CardAssignment.__table__.c.assigned_at

    assert column.nullable is False
    assert column.default is not None
    assert column.default.is_callable is True


def test_assignment_unique_constraint_metadata():
    from sqlalchemy import UniqueConstraint

    constraints = [
        constraint
        for constraint in CardAssignment.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    matching = [
        constraint
        for constraint in constraints
        if {column.name for column in constraint.columns}
        == {"card_id", "user_id"}
    ]

    assert len(matching) == 1
    assert matching[0].name == "uq_card_assignments_card_user"


def test_assignment_relationships():
    from app.models import Card, User

    assert CardAssignment.card.property.mapper.class_ is Card
    assert CardAssignment.user.property.mapper.class_ is User

    assert Card.assignments.property.mapper.class_ is CardAssignment
    assert User.card_assignments.property.mapper.class_ is CardAssignment


def test_board_member_can_be_assigned_to_card(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        assignment = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(assignment)
        db.session.commit()

        saved = db.session.get(CardAssignment, assignment.id)

        assert saved is not None
        assert saved.card_id == card.id
        assert saved.user_id == user.id
        assert saved.assigned_at is not None

        assert saved.card.title == "Assigned Task"
        assert saved.user.email == "assigned@example.com"

        assert saved in card.assignments
        assert saved in user.card_assignments


def test_board_administrator_can_be_assigned_to_card(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        membership = db.session.query(BoardMembership).filter_by(
            board_id=board.id,
            user_id=user.id,
        ).one()

        membership.role = "administrator"
        db.session.commit()

        assignment = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(assignment)
        db.session.commit()

        assert assignment.id is not None


def test_non_member_cannot_be_assigned_to_card(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        outsider = User(
            name="Outside User",
            email="outside@example.com",
            password_hash="test-hash",
        )

        db.session.add(outsider)
        db.session.commit()

        assignment = CardAssignment(
            card_id=card.id,
            user_id=outsider.id,
        )

        db.session.add(assignment)

        with pytest.raises(ValueError, match="must be a member"):
            db.session.commit()

        db.session.rollback()

        count = db.session.query(CardAssignment).filter_by(
            card_id=card.id,
            user_id=outsider.id,
        ).count()

        assert count == 0


def test_membership_on_another_board_does_not_authorize_assignment(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        # Remove the user's membership on the card's actual board.
        original_membership = db.session.query(
            BoardMembership
        ).filter_by(
            board_id=board.id,
            user_id=user.id,
        ).one()

        db.session.delete(original_membership)

        # The user belongs only to a different board.
        other_board = Board(name="Different Board")
        db.session.add(other_board)
        db.session.flush()

        other_membership = BoardMembership(
            board_id=other_board.id,
            user_id=user.id,
            role="member",
        )

        db.session.add(other_membership)
        db.session.commit()

        original_membership_count = db.session.query(
            BoardMembership
        ).filter_by(
            board_id=board.id,
            user_id=user.id,
        ).count()

        other_membership_count = db.session.query(
            BoardMembership
        ).filter_by(
            board_id=other_board.id,
            user_id=user.id,
        ).count()

        assert original_membership_count == 0
        assert other_membership_count == 1

        assignment = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(assignment)

        with pytest.raises(ValueError, match="must be a member"):
            db.session.commit()

        db.session.rollback()

        count = db.session.query(CardAssignment).filter_by(
            card_id=card.id,
            user_id=user.id,
        ).count()

        assert count == 0

def test_duplicate_assignment_is_rejected(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        first = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(first)
        db.session.commit()

        second = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(second)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

        count = db.session.query(CardAssignment).filter_by(
            card_id=card.id,
            user_id=user.id,
        ).count()

        assert count == 1


def test_deleting_card_cascades_to_assignments(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        assignment = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(assignment)
        db.session.commit()

        card_id = card.id
        assignment_id = assignment.id

        db.session.execute(
            db.delete(Card).where(Card.id == card_id)
        )
        db.session.commit()

        assert db.session.get(Card, card_id) is None
        assert db.session.get(CardAssignment, assignment_id) is None


def test_deleting_user_cascades_to_assignments(app):
    with app.app_context():
        user, board, column, card = create_assignment_context()

        assignment = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        db.session.add(assignment)
        db.session.commit()

        user_id = user.id
        assignment_id = assignment.id

        db.session.execute(
            db.delete(User).where(User.id == user_id)
        )
        db.session.commit()

        assert db.session.get(User, user_id) is None
        assert db.session.get(CardAssignment, assignment_id) is None