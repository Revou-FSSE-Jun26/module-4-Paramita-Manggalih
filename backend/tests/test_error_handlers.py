from datetime import timedelta

import pytest
from flask import abort, jsonify
from flask_jwt_extended import create_access_token, jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.responses import success_response


@pytest.fixture
def app():
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-error-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(test_config)

    @application.post("/__test__/validation")
    def trigger_validation_error():
        raise ValidationError({
            "email": ["Not a valid email address."],
            "name": ["Missing data for required field."],
        })

    @application.get("/__test__/not-found")
    def trigger_not_found():
        abort(404)

    @application.get("/__test__/forbidden")
    def trigger_forbidden():
        abort(403)

    @application.get("/__test__/unauthorized")
    def trigger_unauthorized():
        abort(401)

    @application.post("/__test__/conflict")
    def trigger_database_conflict():
        raise IntegrityError(
            "INSERT INTO users",
            {},
            RuntimeError("private database detail"),
        )

    @application.get("/__test__/unexpected")
    def trigger_unexpected_error():
        raise RuntimeError("private application detail")

    @application.get("/__test__/jwt-protected")
    @jwt_required()
    def protected_endpoint():
        return success_response({"status": "authenticated"})

    return application


@pytest.fixture
def client(app):
    return app.test_client()


def test_validation_error_returns_422(client):
    response = client.post("/__test__/validation")

    assert response.status_code == 422
    body = response.get_json()

    assert set(body.keys()) == {"error"}
    assert "Validation failed" in body["error"]
    assert "email" in body["error"]
    assert "Not a valid email address" in body["error"]


def test_not_found_returns_404(client):
    response = client.get("/resource-that-does-not-exist")

    assert response.status_code == 404
    assert response.get_json() == {
        "error": "Resource not found"
    }


def test_http_forbidden_returns_403(client):
    response = client.get("/__test__/forbidden")

    assert response.status_code == 403
    assert response.get_json() == {
        "error": "Forbidden"
    }


def test_http_unauthorized_returns_401(client):
    response = client.get("/__test__/unauthorized")

    assert response.status_code == 401
    assert response.get_json() == {
        "error": "Missing or invalid token"
    }


def test_integrity_error_returns_409_without_database_details(client):
    response = client.post("/__test__/conflict")

    assert response.status_code == 409
    body = response.get_json()

    assert body == {
        "error": "Resource conflict"
    }

    assert "private database detail" not in response.get_data(as_text=True)
    assert "INSERT INTO users" not in response.get_data(as_text=True)


def test_unexpected_error_returns_safe_500(client):
    response = client.get("/__test__/unexpected")

    assert response.status_code == 500
    assert response.get_json() == {
        "error": "Internal server error"
    }

    assert "private application detail" not in response.get_data(
        as_text=True
    )


def test_missing_jwt_returns_401(client):
    response = client.get("/__test__/jwt-protected")

    assert response.status_code == 401
    assert response.get_json() == {
        "error": "Missing or invalid token"
    }


def test_invalid_jwt_returns_401(client):
    response = client.get(
        "/__test__/jwt-protected",
        headers={
            "Authorization": "Bearer not-a-valid-jwt",
        },
    )

    assert response.status_code == 401
    assert response.get_json() == {
        "error": "Missing or invalid token"
    }


def test_expired_jwt_returns_401(app, client):
    with app.app_context():
        expired_token = create_access_token(
            identity="test-user",
            expires_delta=timedelta(seconds=-1),
        )

    response = client.get(
        "/__test__/jwt-protected",
        headers={
            "Authorization": f"Bearer {expired_token}",
        },
    )

    assert response.status_code == 401
    assert response.get_json() == {
        "error": "Token has expired"
    }