"""Integration tests for POST /api/auth/login."""

import time

import pytest
from flask_jwt_extended import decode_token

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-login-test-secret-key-32-bytes-minimum",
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


def valid_credentials():
    return {
        "email": "login@example.com",
        "password": "correct horse battery staple",
    }


def create_user(client, email="login@example.com", password="correct horse battery staple"):
    response = client.post(
        "/api/auth/register",
        json={"name": "Login Test User", "email": email, "password": password},
    )
    assert response.status_code == 201
    return response.get_json()["data"]["id"]


def test_login_valid_credentials_returns_200_and_access_token(client, app):
    user_id = create_user(client)
    response = client.post("/api/auth/login", json=valid_credentials())

    assert response.status_code == 200
    body = response.get_json()
    assert set(body) == {"data"}
    assert set(body["data"]) == {"access_token"}
    token = body["data"]["access_token"]
    assert isinstance(token, str) and token

    with app.app_context():
        claims = decode_token(token)
        assert isinstance(claims["sub"], str)
        assert claims["sub"] == str(user_id)
        assert claims["exp"] > int(time.time())


def test_login_unknown_email_returns_generic_401(client):
    response = client.post("/api/auth/login", json=valid_credentials())

    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid credentials"}


def test_login_wrong_password_returns_generic_401(client):
    create_user(client)
    payload = valid_credentials()
    payload["password"] = "incorrect password"

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid credentials"}


@pytest.mark.parametrize("missing_field", ["email", "password"])
def test_login_missing_required_field_returns_422(client, missing_field):
    payload = valid_credentials()
    payload.pop(missing_field)

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 422
    assert response.get_json().get("error", "").startswith("Validation failed:")


def test_login_invalid_email_returns_422(client):
    payload = valid_credentials()
    payload["email"] = "not-an-email"

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 422
    assert response.get_json().get("error", "").startswith("Validation failed:")


def test_login_empty_password_returns_422(client):
    payload = valid_credentials()
    payload["password"] = ""

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 422
    assert response.get_json().get("error", "").startswith("Validation failed:")


@pytest.mark.parametrize("body", [None, [], "not-an-object"])
def test_login_non_object_json_body_returns_422(client, body):
    response = client.post("/api/auth/login", json=body)

    assert response.status_code == 422
    assert response.get_json() == {"error": "Request body must be a JSON object"}


def test_login_rejects_unexpected_fields(client):
    payload = valid_credentials()
    payload["password_hash"] = "must-not-be-accepted"

    response = client.post("/api/auth/login", json=payload)

    assert response.status_code == 422


def test_login_verifies_password_longer_than_72_bytes(client, app):
    long_password = "long-passphrase-" * 10
    create_user(
        client,
        email="long-login@example.com",
        password=long_password,
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "long-login@example.com", "password": long_password},
    )

    assert response.status_code == 200
    assert isinstance(response.get_json()["data"]["access_token"], str)
    assert app.config["BCRYPT_HANDLE_LONG_PASSWORDS"] is True
