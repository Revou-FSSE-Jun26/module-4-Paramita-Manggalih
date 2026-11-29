"""Integration tests for PATCH /api/users/me (T038)."""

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
        "JWT_SECRET_KEY": "revotask-user-profile-patch-test-secret-key-32-bytes",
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


def create_profile_user(app, *, name="Profile Test User", email="profile@example.com"):
    with app.app_context():
        user = User(
            name=name,
            email=email,
            password_hash="profile-patch-test-hash-must-not-leak",
        )
        db.session.add(user)
        db.session.commit()
        return user.id


def make_token(app, identity):
    with app.app_context():
        return create_access_token(identity=identity)


def patch_profile(client, token, payload):
    return client.patch(
        "/api/users/me",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )


def test_patch_profile_rejects_missing_token(client):
    response = client.patch("/api/users/me", json={"name": "Updated Name"})
    assert response.status_code == 401


def test_patch_profile_rejects_invalid_token(client):
    response = client.patch(
        "/api/users/me",
        json={"name": "Updated Name"},
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401


def test_patch_profile_returns_404_when_user_does_not_exist(client, app):
    token = make_token(app, 999999)
    response = patch_profile(client, token, {"name": "Updated Name"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


def test_patch_profile_updates_name_only(client, app):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(client, token, {"name": "Updated Name"})

    assert response.status_code == 200
    assert response.get_json()["data"] == {
        "id": user_id,
        "name": "Updated Name",
        "email": "profile@example.com",
        "avatar_url": None,
    }


def test_patch_profile_updates_email_only(client, app):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(client, token, {"email": "updated@example.com"})

    assert response.status_code == 200
    assert response.get_json()["data"]["name"] == "Profile Test User"
    assert response.get_json()["data"]["email"] == "updated@example.com"


def test_patch_profile_updates_both_allowlisted_fields(client, app):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(
        client,
        token,
        {"name": "Updated Name", "email": "updated@example.com"},
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["name"] == "Updated Name"
    assert response.get_json()["data"]["email"] == "updated@example.com"


def test_patch_profile_allows_existing_own_email(client, app):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(client, token, {"email": "profile@example.com"})

    assert response.status_code == 200
    assert response.get_json()["data"]["email"] == "profile@example.com"


def test_patch_profile_rejects_duplicate_email_without_mutation(client, app):
    user_id = create_profile_user(app, name="First", email="first@example.com")
    create_profile_user(app, name="Second", email="second@example.com")
    token = make_token(app, user_id)

    response = patch_profile(client, token, {"email": "second@example.com"})

    assert response.status_code == 409
    assert response.get_json() == {"error": "Email already registered"}
    with app.app_context():
        user = db.session.get(User, user_id)
        assert user.email == "first@example.com"
        assert user.name == "First"


@pytest.mark.parametrize(
    "payload",
    [
        {"password": "new-password"},
        {"password_hash": "attacker-value"},
        {"is_admin": True},
        {},
    ],
)
def test_patch_profile_rejects_disallowed_or_empty_payload(client, app, payload):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(client, token, payload)

    assert response.status_code == 422
    with app.app_context():
        user = db.session.get(User, user_id)
        assert user.name == "Profile Test User"
        assert user.email == "profile@example.com"
        assert user.password_hash == "profile-patch-test-hash-must-not-leak"


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "   "},
        {"name": "N" * 121},
        {"email": "not-an-email"},
        {"email": "a" * 246 + "@example.com"},
    ],
)
def test_patch_profile_rejects_invalid_field_values(client, app, payload):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(client, token, payload)

    assert response.status_code == 422


@pytest.mark.parametrize("json_body", [[], "not-an-object", None])
def test_patch_profile_rejects_non_object_json_body(client, app, json_body):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = client.patch(
        "/api/users/me",
        json=json_body,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_patch_profile_response_never_exposes_credentials(client, app):
    user_id = create_profile_user(app)
    token = make_token(app, user_id)

    response = patch_profile(client, token, {"name": "Safe Name"})

    assert response.status_code == 200
    body = response.get_json()
    assert set(body) == {"data"}
    assert set(body["data"]) == {"id", "name", "email", "avatar_url"}
    assert "password" not in repr(body).lower()
    assert "password_hash" not in repr(body).lower()
    assert "profile-patch-test-hash-must-not-leak" not in repr(body)