"""Marshmallow schemas for the Columns Blueprint."""

from marshmallow import (
    RAISE,
    Schema,
    ValidationError,
    fields,
    validate,
    validates_schema,
)


class StrictBoolean(fields.Boolean):
    """Accept only native JSON Boolean values."""

    def _deserialize(self, value, attr, data, **kwargs):
        if type(value) is not bool:
            raise ValidationError("Field must be a JSON Boolean.")
        return value


def _validate_column_name_non_blank(value: str) -> None:
    """Reject names containing only whitespace."""
    if not value.strip():
        raise ValidationError(
            "Field must contain at least one non-whitespace character."
        )


_COLUMN_NAME_VALIDATORS = [
    validate.Length(min=1, max=255),
    _validate_column_name_non_blank,
]


class _ColumnRequestSchema(Schema):
    """Shared validation for Column create and update payloads."""

    class Meta:
        unknown = RAISE

    name = fields.String(
        required=False,
        validate=_COLUMN_NAME_VALIDATORS,
    )
    is_done = StrictBoolean(required=False)

    @validates_schema
    def validate_at_least_one_field(self, data, **kwargs):
        if not data:
            raise ValidationError(
                "At least one of name or is_done must be provided."
            )


class ColumnCreateSchema(_ColumnRequestSchema):
    """Validate POST /api/boards/<id>/columns."""

    name = fields.String(
        required=True,
        validate=_COLUMN_NAME_VALIDATORS,
    )
    is_done = StrictBoolean(load_default=False)


class ColumnUpdateSchema(_ColumnRequestSchema):
    """Validate PATCH /api/columns/<id>."""


class ColumnSchema(Schema):
    """Serialize public Column fields."""

    id = fields.UUID(dump_only=True)
    board_id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    order = fields.Float(dump_only=True)
    is_done = fields.Boolean(dump_only=True)
    created_at = fields.DateTime(format="iso", dump_only=True)


class ReorderSchema(Schema):
    """Validate the ordered UUID list used by the Column reorder API."""

    class Meta:
        unknown = RAISE

    ordered_ids = fields.List(
        fields.UUID(),
        required=True,
        validate=validate.Length(min=1),
    )

    @validates_schema
    def validate_unique_ids(self, data, **kwargs):
        ordered_ids = data.get("ordered_ids", [])
        if len(ordered_ids) != len(set(ordered_ids)):
            raise ValidationError(
                {"ordered_ids": ["Column IDs must be unique."]}
            )
