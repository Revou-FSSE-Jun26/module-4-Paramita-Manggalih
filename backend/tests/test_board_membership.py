import pytest

from sqlalchemy import Enum as SAEnum, UniqueConstraint, event
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import Board, BoardMembership, User


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-membership-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():

        # SQLite disables foreign-key enforcement by default.
        # Enable it so ON DELETE CASCADE and SET NULL are tested
        # against real database behavior.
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


def create_user(email="member@example.com"):
    return User(
        name="Membership User",
        email=email,
        password_hash="test-hash",
    )


def create_board(name="Membership Board"):
    return Board(name=name)


def test_membership_table_name_and_primary_key():
    assert BoardMembership.__tablename__ == "board_memberships"

    table = BoardMembership.__table__

    assert table.c.id.primary_key is True
    assert table.c.id.nullable is False
    assert table.c.id.autoincrement is True


def test_board_and_user_foreign_keys():
    table = BoardMembership.__table__

    board_column = table.c.board_id
    user_column = table.c.user_id

    assert board_column.nullable is False
    assert user_column.nullable is False

    board_fk = next(iter(board_column.foreign_keys))
    user_fk = next(iter(user_column.foreign_keys))

    assert board_fk.target_fullname == "boards.id"
    assert board_fk.ondelete == "CASCADE"

    assert user_fk.target_fullname == "users.id"
    assert user_fk.ondelete == "CASCADE"


def test_role_enum_contains_approved_values():
    column = BoardMembership.__table__.c.role

    assert isinstance(column.type, SAEnum)
    assert column.type.enums == ["member", "administrator"]
    assert column.type.validate_strings is True
    assert column.type.native_enum is False
    assert column.type.create_constraint is True
    assert column.nullable is False


def test_joined_at_has_required_default():
    column = BoardMembership.__table__.c.joined_at

    assert column.nullable is False
    assert column.default is not None


def test_unique_constraint_metadata():
    constraints = [
        constraint
        for constraint in BoardMembership.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    matching = [
        constraint
        for constraint in constraints
        if {column.name for column in constraint.columns}
        == {"board_id", "user_id"}
    ]

    assert len(matching) == 1
    assert matching[0].name == "uq_board_memberships_board_user"


def test_relationships_connect_board_and_user():
    assert BoardMembership.board.property.mapper.class_ is Board
    assert BoardMembership.user.property.mapper.class_ is User

    assert Board.memberships.property.mapper.class_ is BoardMembership
    assert User.board_memberships.property.mapper.class_ is BoardMembership


@pytest.mark.parametrize("role", ["member", "administrator"])
def test_membership_can_be_persisted_with_valid_role(app, role):
    with app.app_context():
        user = create_user()
        board = create_board()

        db.session.add_all([user, board])
        db.session.flush()

        membership = BoardMembership(
            board=board,
            user=user,
            role=role,
        )

        db.session.add(membership)
        db.session.commit()

        saved = db.session.get(BoardMembership, membership.id)

        assert saved is not None
        assert saved.board_id == board.id
        assert saved.user_id == user.id
        assert saved.role == role
        assert saved.joined_at is not None

        assert saved in board.memberships
        assert saved in user.board_memberships


def test_duplicate_board_user_membership_is_rejected(app):
    with app.app_context():
        user = create_user()
        board = create_board()

        db.session.add_all([user, board])
        db.session.flush()

        first = BoardMembership(
            board_id=board.id,
            user_id=user.id,
            role="member",
        )

        second = BoardMembership(
            board_id=board.id,
            user_id=user.id,
            role="administrator",
        )

        db.session.add(first)
        db.session.commit()

        db.session.add(second)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

        count = db.session.query(BoardMembership).filter_by(
            board_id=board.id,
            user_id=user.id,
        ).count()

        assert count == 1


def test_deleting_board_removes_its_memberships(app):
    with app.app_context():
        user = create_user()
        board = create_board()

        db.session.add_all([user, board])
        db.session.flush()

        membership = BoardMembership(
            board_id=board.id,
            user_id=user.id,
            role="member",
        )

        db.session.add(membership)
        db.session.commit()

        board_id = board.id

        db.session.delete(board)
        db.session.commit()

        assert db.session.get(Board, board_id) is None

        remaining = db.session.query(BoardMembership).filter_by(
            board_id=board_id
        ).count()

        assert remaining == 0


def test_deleting_user_removes_memberships(app):
    with app.app_context():
        user = create_user()

        board = Board(
            name="Creator Board",
            creator=user,
        )

        db.session.add_all([user, board])
        db.session.flush()

        membership = BoardMembership(
            board_id=board.id,
            user_id=user.id,
            role="administrator",
        )

        db.session.add(membership)
        db.session.commit()

        user_id = user.id
        board_id = board.id

        db.session.delete(user)
        db.session.commit()

        assert db.session.get(User, user_id) is None

        saved_board = db.session.get(Board, board_id)

        assert saved_board is not None
        assert saved_board.created_by is None

        remaining = db.session.query(BoardMembership).filter_by(
            user_id=user_id
        ).count()

        assert remaining == 0