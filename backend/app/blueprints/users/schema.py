"""Marshmallow schemas for the users Blueprint."""

from marshmallow import RAISE, Schema, ValidationError, fields, validate, validates_schema


class UserSchema(Schema):
    """Public User representation.

    Credential fields are deliberately excluded.
    All fields are read-only in this response schema.
    """

    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    email = fields.Email(dump_only=True)
    avatar_url = fields.String(
        allow_none=True,
        dump_only=True,
    )
    created_at = fields.DateTime(
        format="iso",
        dump_only=True,
    )


def _validate_profile_name_non_blank(value: str) -> None:
    """Reject profile names containing only whitespace."""
    if not value.strip():
        raise ValidationError("Field must contain at least one non-whitespace character.")


class ProfileUpdateSchema(Schema):
    """Validate the allowlisted fields accepted by a profile PATCH request.

    Unknown fields (including password and password_hash) are rejected.
    The schema only validates input; persistence belongs to the service layer.
    """

    class Meta:
        unknown = RAISE

    name = fields.String(
        required=False,
        validate=[
            validate.Length(min=1, max=120),
            _validate_profile_name_non_blank,
        ],
    )
    email = fields.String(
        required=False,
        validate=[
            validate.Length(min=1, max=255),
            validate.Email(),
        ],
    )

    @validates_schema
    def validate_at_least_one_profile_field(self, data, **kwargs):
        if not data:
            raise ValidationError("At least one of name or email must be provided.")