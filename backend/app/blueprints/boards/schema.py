"""Marshmallow schemas for the boards Blueprint."""

from marshmallow import RAISE, Schema, ValidationError, fields, validate, validates_schema


def _validate_board_name_non_blank(value: str) -> None:
    """Reject board names containing only whitespace."""
    if not value.strip():
        raise ValidationError("Field must contain at least one non-whitespace character.")


_BOARD_NAME_VALIDATORS = [
    validate.Length(min=1, max=255),
    _validate_board_name_non_blank,
]


class _BoardRequestSchema(Schema):
    """Shared allowlist and validation for Board create/update payloads."""

    class Meta:
        unknown = RAISE

    name = fields.String(required=False, validate=_BOARD_NAME_VALIDATORS)
    description = fields.String(required=False, allow_none=True)

    @validates_schema
    def validate_at_least_one_field(self, data, **kwargs):
        if not data:
            raise ValidationError("At least one of name or description must be provided.")


class BoardCreateSchema(_BoardRequestSchema):
    """Validate POST /api/boards request data."""

    name = fields.String(required=True, validate=_BOARD_NAME_VALIDATORS)


class BoardUpdateSchema(_BoardRequestSchema):
    """Validate PATCH /api/boards/<id> request data."""


class BoardCardSchema(Schema):
    """Public Card fields included in a nested Board detail response."""

    id = fields.UUID(dump_only=True)
    column_id = fields.UUID(dump_only=True)
    title = fields.String(dump_only=True)
    description = fields.String(allow_none=True, dump_only=True)
    order = fields.Float(dump_only=True)
    due_date = fields.DateTime(format="iso", allow_none=True, dump_only=True)
    label_color = fields.String(allow_none=True, dump_only=True)
    created_by = fields.Integer(allow_none=True, dump_only=True)
    created_at = fields.DateTime(format="iso", dump_only=True)
    updated_at = fields.DateTime(format="iso", dump_only=True)
    deleted_at = fields.DateTime(format="iso", allow_none=True, dump_only=True)
    completed_at = fields.DateTime(format="iso", allow_none=True, dump_only=True)


class BoardColumnSchema(Schema):
    """Column fields and active Cards included in a nested Board response."""

    id = fields.UUID(dump_only=True)
    name = fields.String(dump_only=True)
    order = fields.Float(dump_only=True)
    is_done = fields.Boolean(dump_only=True)
    cards = fields.Method("serialize_active_cards", dump_only=True)

    @staticmethod
    def _order_key(item):
        return (item.order, str(item.id))

    def serialize_active_cards(self, column):
        active_cards = [card for card in column.cards if card.deleted_at is None]
        active_cards.sort(key=self._order_key)
        return BoardCardSchema(many=True).dump(active_cards)


class BoardSchema(Schema):
    """Serialize a Board using the public nested detail response contract.

    Input validation is intentionally separated into BoardCreateSchema and
    BoardUpdateSchema so dump-only fields cannot be accepted from clients.
    """

    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)
    description = fields.String(allow_none=True, dump_only=True)
    columns = fields.Method("serialize_columns", dump_only=True)

    @staticmethod
    def _order_key(item):
        return (item.order, str(item.id))

    def serialize_columns(self, board):
        columns = sorted(list(board.columns), key=self._order_key)
        return BoardColumnSchema(many=True).dump(columns)


class InviteMemberSchema(Schema):
    """Validate POST /api/boards/<id>/members."""

    class Meta:
        unknown = RAISE

    email = fields.Email(required=True)


class UpdateMemberRoleSchema(Schema):
    """Validate PATCH /api/boards/<id>/members/<user_id>."""

    class Meta:
        unknown = RAISE

    role = fields.String(
        required=True,
        validate=validate.OneOf(["member", "administrator"]),
    )


class MemberSchema(Schema):
    """Serialize public Board membership fields."""

    user_id = fields.Integer(dump_only=True)
    role = fields.String(dump_only=True)
    joined_at = fields.DateTime(format="iso", dump_only=True)
