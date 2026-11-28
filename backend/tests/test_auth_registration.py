"""Integration tests for POST /api/auth/register."""

import pytest

from app import create_app
from app.extensions import bcrypt, db
from app.models import User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-registration-test-secret-key-32-bytes-minimum",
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


def valid_payload():
    return {
        "name": "Test Registration User",
        "email": "register@example.com",
        "password": "correct horse battery staple",
    }


def test_register_valid_user_returns_201_and_public_fields_only(client, app):
    payload = valid_payload()
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 201
    body = response.get_json()
    assert set(body) == {"data"}
    assert set(body["data"]) == {"id", "name", "email"}
    assert body["data"]["name"] == payload["name"]
    assert body["data"]["email"] == payload["email"]
    assert "password" not in str(body).lower()
    assert "password_hash" not in str(body).lower()

    with app.app_context():
        user = db.session.get(User, body["data"]["id"])
        assert user is not None
        assert user.password_hash != payload["password"]
        assert bcrypt.check_password_hash(user.password_hash, payload["password"])


def test_register_stores_a_bcrypt_hash_not_plaintext(client, app):
    payload = valid_payload()
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201

    with app.app_context():
        user = User.query.filter_by(email=payload["email"]).one()
        assert user.password_hash.startswith(("$2a$", "$2b$", "$2y$"))
        assert user.password_hash != payload["password"]
        assert bcrypt.check_password_hash(user.password_hash, payload["password"])


def test_register_duplicate_email_returns_409_without_creating_second_user(client, app):
    payload = valid_payload()
    first = client.post("/api/auth/register", json=payload)
    second = client.post("/api/auth/register", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.get_json() == {"error": "Email already registered"}

    with app.app_context():
        assert User.query.filter_by(email=payload["email"]).count() == 1


@pytest.mark.parametrize("missing_field", ["name", "email", "password"])
def test_register_missing_required_field_returns_422(client, missing_field):
    payload = valid_payload()
    payload.pop(missing_field)

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    assert response.get_json().get("error", "").startswith("Validation failed:")


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "   "),
        ("email", "not-an-email"),
        ("password", ""),
    ],
)
def test_register_invalid_field_returns_422(client, field, value):
    payload = valid_payload()
    payload[field] = value

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    assert response.get_json().get("error", "").startswith("Validation failed:")


@pytest.mark.parametrize("body", [None, [], "not-an-object"])
def test_register_non_object_json_body_returns_422(client, body):
    response = client.post("/api/auth/register", json=body)

    assert response.status_code == 422
    assert response.get_json() == {"error": "Request body must be a JSON object"}


def test_register_unexpected_fields_returns_422(client):
    payload = valid_payload()
    payload["password_hash"] = "must-not-be-accepted"

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422

    with client.application.app_context():
        assert User.query.filter_by(email=payload["email"]).first() is None

def test_register_supports_passwords_longer_than_bcrypt_native_limit(client, app):
    payload = valid_payload()
    payload["email"] = "long-password@example.com"
    payload["password"] = "long-passphrase-" * 10  # More than bcrypt's 72-byte native limit.

    assert app.config["BCRYPT_HANDLE_LONG_PASSWORDS"] is True

    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    assert set(response.get_json()["data"]) == {"id", "name", "email"}

    with app.app_context():
        user = User.query.filter_by(email=payload["email"]).one()
        assert user.password_hash != payload["password"]
        assert bcrypt.check_password_hash(user.password_hash, payload["password"])


def test_app_factory_forces_bcrypt_long_password_mode():
    """Do not allow config overrides to disable long-password handling."""
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "JWT_SECRET_KEY": "revotask-bcrypt-config-test-secret-key-32-bytes",
            "FRONTEND_URL": "http://localhost:3000",
            "BCRYPT_HANDLE_LONG_PASSWORDS": False,
        }
    )

    assert application.config["BCRYPT_HANDLE_LONG_PASSWORDS"] is True
