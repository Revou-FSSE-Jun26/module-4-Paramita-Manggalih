"""Marshmallow schemas for the cards Blueprint."""

from marshmallow import (
    RAISE,
    Schema,
    ValidationError,
    fields,
    validate,
)


def _validate_title_non_blank(value: str) -> None:
    """Reject titles containing only whitespace."""
    if not value.strip():
        raise ValidationError(
            "Field must contain at least one non-whitespace character."
        )


_CARD_TITLE_VALIDATORS = [
    validate.Length(min=1, max=500),
    _validate_title_non_blank,
]


class CardSchema(Schema):
    """Validate Card create/update payloads and serialize public Card fields."""

    class Meta:
        unknown = RAISE

    # Client-editable fields.
    title = fields.String(
        required=True,
        validate=_CARD_TITLE_VALIDATORS,
    )
    description = fields.String(
        required=False,
        allow_none=True,
    )
    due_date = fields.DateTime(
        format="iso",
        required=False,
        allow_none=True,
    )
    label_color = fields.String(
        required=False,
        allow_none=True,
        validate=validate.Length(max=50),
    )

    # Server/database-managed fields.
    id = fields.UUID(dump_only=True)
    column_id = fields.UUID(dump_only=True)
    order = fields.Float(dump_only=True)
    created_by = fields.Integer(dump_only=True, allow_none=True)
    created_at = fields.DateTime(format="iso", dump_only=True)
    updated_at = fields.DateTime(format="iso", dump_only=True)
    deleted_at = fields.DateTime(
        format="iso",
        dump_only=True,
        allow_none=True,
    )
    completed_at = fields.DateTime(
        format="iso",
        dump_only=True,
        allow_none=True,
    )


class CardPositionSchema(Schema):
    """Validate PATCH /api/cards/<id>/position."""

    class Meta:
        unknown = RAISE

    column_id = fields.UUID(required=True)
    order = fields.Float(
        required=True,
        validate=validate.Range(min=0, min_inclusive=False),
    )


class AssigneeSchema(Schema):
    """Validate POST /api/cards/<id>/assignees."""

    class Meta:
        unknown = RAISE

    user_id = fields.Integer(
        required=True,
        validate=validate.Range(min=1),
    )
