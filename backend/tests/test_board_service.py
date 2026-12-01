"""Tests for the Board database service layer."""

from datetime import datetime

import pytest
from sqlalchemy import event

from app import create_app
from app.extensions import db
from app.models import Board, BoardMembership, Card, Column, User
from app.blueprints.boards.service import (
    create_board,
    create_board_membership,
    delete_board,
    delete_board_membership,
    get_board_by_id,
    get_board_membership,
    list_boards_for_user,
    require_board_access,
    update_board,
    update_board_membership_role,
)


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revo-task-board-service-test-secret-key-at-least-32-bytes",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():
        # Enable SQLite foreign keys so Board/Column cascade behavior is tested.
        if db.engine.dialect.name == "sqlite":
            @event.listens_for(db.engine, "connect")
            def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

            with db.engine.connect() as connection:
                enabled = connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one()
                assert enabled == 1

        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


def make_user(email="board-service@example.com"):
    return User(
        name="Board Service User",
        email=email,
        password_hash="test-hash",
    )


def test_create_board_adds_creator_as_initial_administrator(app):
    with app.app_context():
        user = make_user()
        db.session.add(user)
        db.session.flush()

        board = create_board(
            {"name": "Sprint Board", "description": "Iteration work"},
            user.id,
        )

        assert board.id is not None
        assert board.name == "Sprint Board"
        assert board.description == "Iteration work"
        assert board.created_by == user.id
        assert len(board.memberships) == 1
        assert board.memberships[0].user_id == user.id
        assert board.memberships[0].role == "administrator"

        db.session.commit()


def test_create_board_defaults_description_to_none(app):
    with app.app_context():
        user = make_user()
        db.session.add(user)
        db.session.flush()

        board = create_board({"name": "No Description"}, user.id)

        assert board.description is None
        assert board.created_by == user.id
        db.session.commit()


def test_create_board_rejects_unknown_fields(app):
    with app.app_context():
        user = make_user()
        db.session.add(user)
        db.session.flush()

        with pytest.raises(ValueError, match="unsupported board field"):
            create_board(
                {"name": "Invalid", "created_by": 999},
                user.id,
            )

        assert db.session.query(Board).count() == 0


def test_create_board_does_not_commit_transaction(app):
    with app.app_context():
        user = make_user()
        db.session.add(user)
        db.session.commit()
        user_id = user.id

        board = create_board({"name": "Rollback Board"}, user_id)
        board_id = board.id
        db.session.rollback()

        assert db.session.get(Board, board_id) is None
        assert db.session.query(BoardMembership).filter_by(board_id=board_id).count() == 0


def test_list_boards_for_user_returns_only_memberships_without_duplicates(app):
    with app.app_context():
        first_user = make_user("first@example.com")
        second_user = make_user("second@example.com")
        third_user = make_user("third@example.com")
        db.session.add_all([first_user, second_user, third_user])
        db.session.flush()

        first_board = create_board({"name": "First Board"}, first_user.id)
        shared_board = create_board({"name": "Shared Board"}, second_user.id)
        other_board = create_board({"name": "Other Board"}, third_user.id)
        shared_board.memberships.append(
            BoardMembership(user_id=first_user.id, role="member")
        )
        shared_board.memberships.append(
            BoardMembership(user_id=third_user.id, role="member")
        )
        db.session.commit()

        results = list_boards_for_user(first_user.id)
        result_ids = [board.id for board in results]

        assert set(result_ids) == {first_board.id, shared_board.id}
        assert len(result_ids) == 2
        assert other_board.id not in result_ids


def test_list_boards_for_user_returns_empty_list_when_user_has_no_memberships(app):
    with app.app_context():
        user = make_user()
        db.session.add(user)
        db.session.commit()

        assert list_boards_for_user(user.id) == []


def test_get_board_by_id_loads_columns_and_only_active_cards(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Detail Board", creator=user)
        column = Column(name="To Do", order=1.0, board=board)
        active_card = Card(title="Active Card", order=1.0, column=column)
        deleted_card = Card(
            title="Deleted Card",
            order=2.0,
            deleted_at=datetime(2026, 1, 1, 0, 0, 0),
            column=column,
        )
        db.session.add_all([user, board, column, active_card, deleted_card])
        db.session.commit()
        board_id = board.id
        active_card_id = active_card.id

        saved_board = get_board_by_id(board_id)

        assert saved_board is not None
        assert len(saved_board.columns) == 1
        assert saved_board.columns[0].name == "To Do"
        assert [card.id for card in saved_board.columns[0].cards] == [active_card_id]
        assert all(card.deleted_at is None for card in saved_board.columns[0].cards)


def test_get_board_by_id_returns_none_for_missing_board(app):
    with app.app_context():
        assert get_board_by_id(999999) is None


def test_get_board_membership_returns_matching_membership(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Membership Board", creator=user)
        membership = BoardMembership(user=user, board=board, role="administrator")
        db.session.add_all([user, board, membership])
        db.session.commit()

        saved = get_board_membership(board.id, user.id)

        assert saved is not None
        assert saved.board_id == board.id
        assert saved.user_id == user.id
        assert saved.role == "administrator"


def test_get_board_membership_returns_none_for_non_member(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Private Board")
        db.session.add_all([user, board])
        db.session.commit()

        assert get_board_membership(board.id, user.id) is None


def test_update_board_changes_name_and_description_including_null(app):
    with app.app_context():
        board = Board(name="Before", description="Old description")
        db.session.add(board)
        db.session.commit()
        board_id = board.id

        updated = update_board(
            board_id,
            {"name": "After", "description": None},
        )

        assert updated is not None
        assert updated.name == "After"
        assert updated.description is None
        db.session.commit()

        saved = db.session.get(Board, board_id)
        assert saved.name == "After"
        assert saved.description is None


def test_update_board_returns_none_for_missing_board(app):
    with app.app_context():
        assert update_board(999999, {"name": "Missing"}) is None


def test_update_board_rejects_unknown_fields(app):
    with app.app_context():
        board = Board(name="Protected")
        db.session.add(board)
        db.session.commit()
        board_id = board.id

        with pytest.raises(ValueError, match="unsupported board field"):
            update_board(board_id, {"created_by": 123})

        saved = db.session.get(Board, board_id)
        assert saved.name == "Protected"


def test_update_board_does_not_commit_transaction(app):
    with app.app_context():
        board = Board(name="Original")
        db.session.add(board)
        db.session.commit()
        board_id = board.id

        update_board(board_id, {"name": "Uncommitted"})
        db.session.rollback()

        saved = db.session.get(Board, board_id)
        assert saved.name == "Original"


def test_delete_board_permanently_cascades_memberships_columns_and_cards(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Delete Board", creator=user)
        membership = BoardMembership(user=user, board=board, role="administrator")
        column = Column(name="To Do", order=1.0, board=board)
        card = Card(title="Delete Card", order=1.0, column=column, created_by=None)
        db.session.add_all([user, board, membership, column, card])
        db.session.commit()

        board_id = board.id
        membership_id = membership.id
        column_id = column.id
        card_id = card.id

        assert delete_board(board_id) is True
        db.session.commit()

        assert db.session.get(Board, board_id) is None
        assert db.session.get(BoardMembership, membership_id) is None
        assert db.session.get(Column, column_id) is None
        assert db.session.get(Card, card_id) is None


def test_delete_board_returns_false_for_missing_board(app):
    with app.app_context():
        assert delete_board(999999) is False

# Board Membership service tests


def test_create_board_membership_adds_member(app):
    with app.app_context():
        admin = make_user("admin-membership@example.com")
        member = make_user("new-member@example.com")
        board = Board(name="Membership Service Board")
        db.session.add_all([admin, member, board])
        db.session.flush()

        membership = create_board_membership(board.id, member.id)

        assert membership is not None
        assert membership.board_id == board.id
        assert membership.user_id == member.id
        assert membership.role == "member"
        assert membership.joined_at is not None


def test_create_board_membership_rejects_duplicate(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Duplicate Membership Board")
        db.session.add_all([user, board])
        db.session.flush()

        first = create_board_membership(board.id, user.id)
        second = create_board_membership(board.id, user.id)

        assert first is not None
        assert second is None
        assert db.session.query(BoardMembership).filter_by(
            board_id=board.id,
            user_id=user.id,
        ).count() == 1


def test_create_board_membership_does_not_commit(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Membership Rollback Board")
        db.session.add_all([user, board])
        db.session.commit()

        board_id = board.id
        user_id = user.id

        membership = create_board_membership(board_id, user_id)
        assert membership is not None

        db.session.rollback()

        assert get_board_membership(board_id, user_id) is None


def test_update_board_membership_role_changes_role(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Role Update Board")
        db.session.add_all([user, board])
        db.session.flush()

        create_board_membership(board.id, user.id, role="member")
        db.session.commit()

        updated = update_board_membership_role(
            board.id,
            user.id,
            "administrator",
        )

        assert updated is not None
        assert updated.role == "administrator"


def test_update_board_membership_role_returns_none_when_missing(app):
    with app.app_context():
        assert update_board_membership_role(
            999999,
            999999,
            "administrator",
        ) is None


def test_delete_board_membership_removes_membership(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Membership Delete Board")
        db.session.add_all([user, board])
        db.session.flush()

        create_board_membership(board.id, user.id)
        db.session.commit()

        board_id = board.id
        user_id = user.id

        assert delete_board_membership(board_id, user_id) is True
        db.session.commit()

        assert get_board_membership(board_id, user_id) is None


def test_delete_board_membership_returns_false_when_missing(app):
    with app.app_context():
        assert delete_board_membership(999999, 999999) is False


def test_require_board_access_allows_board_member(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Member Access Board")
        db.session.add_all([user, board])
        db.session.flush()

        create_board_membership(board.id, user.id, role="member")

        membership, error = require_board_access(board.id, user.id)

        assert error is None
        assert membership is not None
        assert membership.role == "member"


def test_require_board_access_rejects_member_for_admin_action(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Admin Access Board")
        db.session.add_all([user, board])
        db.session.flush()

        create_board_membership(board.id, user.id, role="member")

        membership, error = require_board_access(
            board.id,
            user.id,
            require_admin=True,
        )

        assert membership is None
        assert error == "Forbidden"


def test_require_board_access_allows_administrator_for_admin_action(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Administrator Access Board")
        db.session.add_all([user, board])
        db.session.flush()

        create_board_membership(board.id, user.id, role="administrator")

        membership, error = require_board_access(
            board.id,
            user.id,
            require_admin=True,
        )

        assert error is None
        assert membership is not None
        assert membership.role == "administrator"


def test_require_board_access_rejects_non_member(app):
    with app.app_context():
        user = make_user()
        board = Board(name="Private Access Board")
        db.session.add_all([user, board])
        db.session.flush()

        membership, error = require_board_access(board.id, user.id)

        assert membership is None
        assert error == "Forbidden"


def test_require_board_access_returns_not_found_for_missing_board(app):
    with app.app_context():
        membership, error = require_board_access(999999, 999999)

        assert membership is None
        assert error == "Board not found"
