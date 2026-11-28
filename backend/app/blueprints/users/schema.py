"""Marshmallow schemas for the users Blueprint."""

from marshmallow import Schema, fields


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


class ProfileUpdateSchema(Schema):
    """Profile update input schema; implemented in its designated task."""

    pass