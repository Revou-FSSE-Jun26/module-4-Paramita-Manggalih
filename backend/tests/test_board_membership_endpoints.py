"""Integration tests for Board membership endpoints (T043)."""

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import event

from app import create_app
from app.extensions import db
from app.models import Board, BoardMembership, User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-membership-test-secret-key-at-least-32-bytes",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    })

    with application.app_context():
        if db.engine.dialect.name == "sqlite":
            @event.listens_for(db.engine, "connect")
            def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def create_user(email):
    user = User(
        name="Membership Test User",
        email=email,
        password_hash="test-hash",
    )
    db.session.add(user)
    db.session.commit()
    return user


def create_board_with_admin(admin_id):
    board = Board(name="Membership Test Board", created_by=admin_id)
    board.memberships.append(
        BoardMembership(user_id=admin_id, role="administrator")
    )
    db.session.add(board)
    db.session.commit()
    return board


def auth_headers(app, user_id):
    with app.app_context():
        token = create_access_token(identity=user_id)
    return {"Authorization": f"Bearer {token}"}


def setup_board(app):
    with app.app_context():
        admin = create_user("admin-membership@example.com")
        member = create_user("member-membership@example.com")
        board = create_board_with_admin(admin.id)

        admin_id = admin.id
        member_id = member.id
        board_id = board.id

    return admin_id, member_id, board_id


def test_invite_member_returns_201(client, app):
    admin_id, member_id, board_id = setup_board(app)

    response = client.post(
        f"/api/boards/{board_id}/members",
        json={"email": "member-membership@example.com"},
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 201
    data = response.get_json()["data"]
    assert data["user_id"] == member_id
    assert data["role"] == "member"
    assert "joined_at" in data

    with app.app_context():
        membership = db.session.query(BoardMembership).filter_by(
            board_id=board_id,
            user_id=member_id,
        ).one()
        assert membership.role == "member"


def test_invite_member_returns_404_for_unknown_email(client, app):
    admin_id, _, board_id = setup_board(app)

    response = client.post(
        f"/api/boards/{board_id}/members",
        json={"email": "unknown@example.com"},
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


def test_invite_member_returns_409_for_existing_member(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.post(
        f"/api/boards/{board_id}/members",
        json={"email": "member-membership@example.com"},
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 409


def test_member_cannot_invite_another_member(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.post(
        f"/api/boards/{board_id}/members",
        json={"email": "admin-membership@example.com"},
        headers=auth_headers(app, member_id),
    )

    assert response.status_code == 403


def test_update_member_role_returns_200(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.patch(
        f"/api/boards/{board_id}/members/{member_id}",
        json={"role": "administrator"},
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 200
    assert response.get_json()["data"] == {
        "user_id": member_id,
        "role": "administrator",
    }

    with app.app_context():
        membership = db.session.query(BoardMembership).filter_by(
            board_id=board_id,
            user_id=member_id,
        ).one()
        assert membership.role == "administrator"


def test_update_member_role_rejects_invalid_role(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.patch(
        f"/api/boards/{board_id}/members/{member_id}",
        json={"role": "owner"},
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 422


def test_member_cannot_update_another_member_role(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.patch(
        f"/api/boards/{board_id}/members/{admin_id}",
        json={"role": "member"},
        headers=auth_headers(app, member_id),
    )

    assert response.status_code == 403


def test_remove_member_returns_200(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.delete(
        f"/api/boards/{board_id}/members/{member_id}",
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Member removed"}
    }

    with app.app_context():
        membership = db.session.query(BoardMembership).filter_by(
            board_id=board_id,
            user_id=member_id,
        ).one_or_none()
        assert membership is None

    # Removed member must no longer be able to access the board.
    access_response = client.get(
        f"/api/boards/{board_id}",
        headers=auth_headers(app, member_id),
    )

    assert access_response.status_code == 403


def test_member_cannot_remove_another_member(client, app):
    admin_id, member_id, board_id = setup_board(app)

    with app.app_context():
        db.session.add(
            BoardMembership(
                board_id=board_id,
                user_id=member_id,
                role="member",
            )
        )
        db.session.commit()

    response = client.delete(
        f"/api/boards/{board_id}/members/{admin_id}",
        headers=auth_headers(app, member_id),
    )

    assert response.status_code == 403


def test_remove_member_returns_404_when_membership_missing(client, app):
    admin_id, _, board_id = setup_board(app)

    response = client.delete(
        f"/api/boards/{board_id}/members/999999",
        headers=auth_headers(app, admin_id),
    )

    assert response.status_code == 404
