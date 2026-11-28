"""Integration tests for GET /api/users/me."""

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-user-profile-test-secret-key-32-bytes",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FRONTEND_URL": "http://localhost:3000",
        "BCRYPT_LOG_ROUNDS": 4,
    })

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def create_profile_user(app, *, avatar_url=None):
    with app.app_context():
        user = User(
            name="Profile Test User",
            email="profile@example.com",
            password_hash="test-hash-that-must-never-be-returned",
            avatar_url=avatar_url,
        )
        db.session.add(user)
        db.session.commit()
        return user.id


def make_token(app, identity):
    with app.app_context():
        return create_access_token(identity=identity)


def test_profile_rejects_missing_token(client):
    response = client.get("/api/users/me")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Missing or invalid token"}


def test_profile_rejects_invalid_token(client):
    response = client.get(
        "/api/users/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )

    assert response.status_code == 401
    assert response.get_json() == {"error": "Missing or invalid token"}


def test_profile_returns_404_when_user_does_not_exist(client, app):
    token = make_token(app, 999999)
    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


def test_profile_returns_404_for_non_numeric_user_identity(client, app):
    token = make_token(app, "not-a-database-id")
    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


def test_profile_returns_only_public_fields_for_authenticated_user(client, app):
    user_id = create_profile_user(app, avatar_url="https://example.com/avatar.png")
    token = make_token(app, user_id)

    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert set(body) == {"data"}
    assert body["data"] == {
        "id": user_id,
        "name": "Profile Test User",
        "email": "profile@example.com",
        "avatar_url": "https://example.com/avatar.png",
    }
    assert "password" not in repr(body).lower()
    assert "password_hash" not in repr(body).lower()
    assert "test-hash-that-must-never-be-returned" not in repr(body)