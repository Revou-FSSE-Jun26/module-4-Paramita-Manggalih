"""Tests for the Flask-JWT-Extended protected-endpoint pattern."""

from datetime import timedelta

import pytest
from flask import jsonify
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from app import create_app


@pytest.fixture
def app():
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "JWT_SECRET_KEY": "revotask-jwt-protection-test-secret-key-32-bytes",
            "JWT_ACCESS_TOKEN_EXPIRES": 3600,
            "FRONTEND_URL": "http://localhost:3000",
        }
    )

    # Test-only endpoint: proves the required guard pattern without adding
    # an undocumented production endpoint to the API contract.
    @application.get("/_test/protected")
    @jwt_required()
    def protected_probe():
        return jsonify({"data": {"user_id": get_jwt_identity()}}), 200

    return application


@pytest.fixture
def client(app):
    return app.test_client()


def test_protected_endpoint_rejects_missing_token(client):
    response = client.get("/_test/protected")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Missing or invalid token"}


def test_protected_endpoint_rejects_invalid_token(client):
    response = client.get(
        "/_test/protected",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )

    assert response.status_code == 401
    assert response.get_json() == {"error": "Missing or invalid token"}


def test_protected_endpoint_rejects_expired_token(client, app):
    with app.app_context():
        token = create_access_token(
            identity=101,
            expires_delta=timedelta(seconds=-1),
        )

    response = client.get(
        "/_test/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.get_json() == {"error": "Token has expired"}


def test_protected_endpoint_reads_identity_from_validated_token(client, app):
    user_id = 101
    with app.app_context():
        token = create_access_token(identity=user_id)

    response = client.get(
        "/_test/protected",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.get_json() == {"data": {"user_id": str(user_id)}}
