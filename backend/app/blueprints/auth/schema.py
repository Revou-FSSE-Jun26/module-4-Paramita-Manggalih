"""Marshmallow schemas for the auth Blueprint."""

from marshmallow import Schema, ValidationError, fields, validate


def _validate_non_blank(value: str) -> None:
    """Reject names containing only whitespace without changing user input."""
    if not value.strip():
        raise ValidationError("Field must contain at least one non-whitespace character.")


class RegisterSchema(Schema):
    """Validate registration input; password hashing belongs to the auth service."""

    name = fields.String(
        required=True,
        validate=[
            validate.Length(min=1, max=120),
            _validate_non_blank,
        ],
    )
    email = fields.String(
        required=True,
        validate=[
            validate.Length(max=255),
            validate.Email(),
        ],
    )
    password = fields.String(
        required=True,
        load_only=True,
        validate=validate.Length(min=1),
    )


class LoginSchema(Schema):
    """Validate login credentials without exposing the password on dump."""

    email = fields.String(
        required=True,
        validate=[
            validate.Length(max=255),
            validate.Email(),
        ],
    )
    password = fields.String(
        required=True,
        load_only=True,
        validate=validate.Length(min=1),
    )
