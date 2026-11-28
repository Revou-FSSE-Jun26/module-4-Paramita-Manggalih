import pytest
from flask import Flask

from app.responses import error_response, success_response


@pytest.fixture
def app():
    application = Flask(__name__)
    application.config["TESTING"] = True
    return application


def test_success_response_uses_data_envelope(app):
    with app.app_context():
        response, status = success_response({
            "id": "example",
            "name": "RevoTask",
        })

    assert status == 200
    assert response.status_code == 200
    assert response.get_json() == {
        "data": {
            "id": "example",
            "name": "RevoTask",
        }
    }


def test_success_response_supports_creation_status(app):
    with app.app_context():
        response, status = success_response(
            {"id": "new-resource"},
            status_code=201,
        )

    assert status == 201
    assert response.status_code == 201
    assert response.get_json() == {
        "data": {"id": "new-resource"}
    }


def test_success_response_supports_collections(app):
    with app.app_context():
        response, status = success_response([
            {"id": "one"},
            {"id": "two"},
        ])

    assert status == 200
    assert response.get_json() == {
        "data": [
            {"id": "one"},
            {"id": "two"},
        ]
    }


def test_error_response_uses_error_envelope(app):
    with app.app_context():
        response, status = error_response(
            "Board not found",
            404,
        )

    assert status == 404
    assert response.status_code == 404
    assert response.get_json() == {
        "error": "Board not found"
    }


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 403, 404, 409, 422, 500],
)
def test_error_response_supports_design_error_statuses(
    app,
    status_code,
):
    with app.app_context():
        response, status = error_response(
            "Request could not be completed",
            status_code,
        )

    assert status == status_code
    assert response.status_code == status_code
    assert set(response.get_json().keys()) == {"error"}


@pytest.mark.parametrize(
    "payload",
    [
        {"password": "secret-value"},
        {"password_hash": "hashed-value"},
        {"hashed_password": "hashed-value"},
        {"user": {"password": "secret-value"}},
        {"user": {"password_hash": "hashed-value"}},
        [{"user": {"password": "secret-value"}}],
    ],
)
def test_success_response_rejects_sensitive_password_fields(
    app,
    payload,
):
    with app.app_context():
        with pytest.raises(ValueError, match="Sensitive field"):
            success_response(payload)


@pytest.mark.parametrize(
    "payload",
    [
        {"access_token": "jwt-value"},
        {"refresh_token": "refresh-value"},
        {"token": "jwt-value"},
        {"user": {"access_token": "jwt-value"}},
    ],
)
def test_success_response_rejects_tokens_by_default(
    app,
    payload,
):
    with app.app_context():
        with pytest.raises(ValueError, match="Token field"):
            success_response(payload)


def test_login_can_explicitly_return_access_token(app):
    with app.app_context():
        response, status = success_response(
            {
                "access_token": "verified-login-token",
                "user": {
                    "id": "user-123",
                    "name": "RevoTask User",
                },
            },
            allow_access_token=True,
        )

    assert status == 200
    assert response.get_json()["data"]["access_token"] == (
        "verified-login-token"
    )


def test_login_token_permission_does_not_allow_password(
    app,
):
    with app.app_context():
        with pytest.raises(ValueError, match="Sensitive field"):
            success_response(
                {
                    "access_token": "verified-login-token",
                    "password_hash": "must-not-leak",
                },
                allow_access_token=True,
            )


@pytest.mark.parametrize("status_code", [100, 204, 302, 400, 500])
def test_success_response_rejects_invalid_status(app, status_code):
    with app.app_context():
        with pytest.raises(ValueError, match="200 or 201"):
            success_response(
                {"status": "ok"},
                status_code=status_code,
            )


@pytest.mark.parametrize("status_code", [200, 302, 399, 600])
def test_error_response_rejects_invalid_status(app, status_code):
    with app.app_context():
        with pytest.raises(ValueError, match="between 400 and 599"):
            error_response(
                "Invalid operation",
                status_code=status_code,
            )


def test_error_response_rejects_empty_message(app):
    with app.app_context():
        with pytest.raises(ValueError, match="non-empty"):
            error_response("   ")


def test_error_response_rejects_exception_object(app):
    with app.app_context():
        with pytest.raises(ValueError, match="non-empty"):
            error_response(RuntimeError("internal database detail"))