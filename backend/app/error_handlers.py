"""Centralized API exception and JWT error handling."""

from collections.abc import Mapping
from typing import Any

from flask import Flask
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from app.extensions import db, jwt
from app.responses import error_response


def _flatten_validation_messages(
    messages: Any,
    prefix: str = "",
) -> list[str]:
    """Convert nested Marshmallow errors into safe readable messages."""

    result = []

    if isinstance(messages, Mapping):
        for key, value in messages.items():
            next_prefix = (
                f"{prefix}.{key}" if prefix else str(key)
            )
            result.extend(
                _flatten_validation_messages(value, next_prefix)
            )

    elif isinstance(messages, (list, tuple)):
        for item in messages:
            result.extend(
                _flatten_validation_messages(item, prefix)
            )

    else:
        message = str(messages).strip()

        if message:
            if prefix:
                result.append(f"{prefix}: {message}")
            else:
                result.append(message)

    return result


def _format_validation_error(error: ValidationError) -> str:
    """Create a stable validation message without returning submitted values."""

    details = _flatten_validation_messages(error.messages)

    if not details:
        return "Validation failed"

    # Limit the response size if a request has many invalid fields.
    details = details[:10]

    return "Validation failed: " + "; ".join(details)


def register_error_handlers(app: Flask) -> None:
    """Register common HTTP, database, validation, and JWT handlers."""

    @app.errorhandler(ValidationError)
    def handle_validation_error(error: ValidationError):
        return error_response(
            _format_validation_error(error),
            422,
        )

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(error: IntegrityError):
        # Clear the failed SQLAlchemy transaction before another query.
        db.session.rollback()

        # Do not expose SQL statements, constraint names, or database details.
        app.logger.warning(
            "Database integrity conflict handled as HTTP 409."
        )

        return error_response(
            "Resource conflict",
            409,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        status_code = error.code or 500

        safe_messages = {
            400: "Bad request",
            401: "Missing or invalid token",
            403: "Forbidden",
            404: "Resource not found",
        }

        message = safe_messages.get(
            status_code,
            error.name or "HTTP error",
        )

        return error_response(message, status_code)

    @app.errorhandler(Exception)
    def handle_unexpected_exception(error: Exception):
        # The exception is recorded in server logs, never returned to clients.
        app.logger.exception(
            "Unhandled application exception: %s",
            type(error).__name__,
        )

        return error_response(
            "Internal server error",
            500,
        )

    # Flask-JWT-Extended callbacks use the same API error envelope.
    @jwt.unauthorized_loader
    def handle_missing_token(reason: str):
        return error_response(
            "Missing or invalid token",
            401,
        )

    @jwt.invalid_token_loader
    def handle_invalid_token(reason: str):
        return error_response(
            "Missing or invalid token",
            401,
        )

    @jwt.expired_token_loader
    def handle_expired_token(jwt_header: dict, jwt_payload: dict):
        return error_response(
            "Token has expired",
            401,
        )

    @jwt.revoked_token_loader
    def handle_revoked_token(jwt_header: dict, jwt_payload: dict):
        return error_response(
            "Token has been revoked",
            401,
        )

    @jwt.needs_fresh_token_loader
    def handle_fresh_token_required(jwt_header: dict, jwt_payload: dict):
        return error_response(
            "Fresh token required",
            401,
        )

    @jwt.token_verification_failed_loader
    def handle_token_verification_failed(
        jwt_header: dict,
        jwt_payload: dict,
    ):
        return error_response(
            "Token verification failed",
            401,
        )