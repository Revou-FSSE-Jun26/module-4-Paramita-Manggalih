from datetime import datetime
from uuid import UUID, uuid4

import pytest
from marshmallow import ValidationError

from app.blueprints.cards.schema import (
    AssigneeSchema,
    CardPositionSchema,
    CardSchema,
)


def test_card_schema_loads_valid_create_payload():
    payload = {
        "title": "Fix login bug",
        "description": "Optional description",
        "due_date": "2026-12-01T00:00:00",
        "label_color": "#FF5733",
    }

    result = CardSchema().load(payload)

    assert result["title"] == "Fix login bug"
    assert result["description"] == "Optional description"
    assert result["due_date"] == datetime(2026, 12, 1)
    assert result["label_color"] == "#FF5733"


def test_card_schema_accepts_title_only():
    result = CardSchema().load({"title": "Simple task"})

    assert result == {"title": "Simple task"}


@pytest.mark.parametrize(
    "title",
    [
        "",
        "   ",
        "\t\n",
        "x" * 501,
    ],
)
def test_card_schema_rejects_invalid_title(title):
    with pytest.raises(ValidationError):
        CardSchema().load({"title": title})


def test_card_schema_rejects_missing_title():
    with pytest.raises(ValidationError) as exc_info:
        CardSchema().load({"description": "No title"})

    assert "title" in exc_info.value.messages


def test_card_schema_rejects_unknown_fields():
    with pytest.raises(ValidationError) as exc_info:
        CardSchema().load({
            "title": "Task",
            "unexpected": "value",
        })

    assert "unexpected" in exc_info.value.messages


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "Task", "completed_at": "2026-12-01T00:00:00"},
        {"title": "Task", "column_id": str(uuid4())},
        {"title": "Task", "order": 1.0},
        {"title": "Task", "created_by": 1},
    ],
)
def test_card_schema_rejects_server_managed_fields(payload):
    with pytest.raises(ValidationError):
        CardSchema().load(payload)


def test_card_schema_accepts_nullable_optional_fields():
    result = CardSchema().load({
        "title": "Task",
        "description": None,
        "due_date": None,
        "label_color": None,
    })

    assert result["description"] is None
    assert result["due_date"] is None
    assert result["label_color"] is None


def test_card_schema_rejects_label_color_longer_than_50_characters():
    with pytest.raises(ValidationError) as exc_info:
        CardSchema().load({
            "title": "Task",
            "label_color": "x" * 51,
        })

    assert "label_color" in exc_info.value.messages


def test_card_schema_dumps_public_card_fields():
    card_id = uuid4()
    column_id = uuid4()
    created_at = datetime(2026, 12, 1, 10, 30)

    card = {
        "id": card_id,
        "column_id": column_id,
        "title": "Fix login bug",
        "description": None,
        "order": 1.5,
        "due_date": None,
        "label_color": None,
        "created_by": 7,
        "created_at": created_at,
        "updated_at": created_at,
        "deleted_at": None,
        "completed_at": None,
    }

    result = CardSchema().dump(card)

    assert result["id"] == str(card_id)
    assert result["column_id"] == str(column_id)
    assert result["title"] == "Fix login bug"
    assert result["order"] == 1.5
    assert result["created_by"] == 7
    assert result["deleted_at"] is None
    assert result["completed_at"] is None


def test_card_position_schema_accepts_valid_payload():
    column_id = uuid4()

    result = CardPositionSchema().load({
        "column_id": str(column_id),
        "order": 1.5,
    })

    assert result["column_id"] == column_id
    assert result["order"] == 1.5
    assert isinstance(result["column_id"], UUID)
    assert isinstance(result["order"], float)


@pytest.mark.parametrize(
    "column_id",
    [
        "not-a-uuid",
        "",
        "123",
    ],
)
def test_card_position_schema_rejects_invalid_column_uuid(column_id):
    with pytest.raises(ValidationError) as exc_info:
        CardPositionSchema().load({
            "column_id": column_id,
            "order": 1.5,
        })

    assert "column_id" in exc_info.value.messages


@pytest.mark.parametrize("order", [0, -1, 0.0, -0.5])
def test_card_position_schema_rejects_non_positive_order(order):
    with pytest.raises(ValidationError) as exc_info:
        CardPositionSchema().load({
            "column_id": str(uuid4()),
            "order": order,
        })

    assert "order" in exc_info.value.messages


def test_card_position_schema_requires_both_fields():
    with pytest.raises(ValidationError) as exc_info:
        CardPositionSchema().load({})

    assert "column_id" in exc_info.value.messages
    assert "order" in exc_info.value.messages


def test_card_position_schema_rejects_unknown_fields():
    with pytest.raises(ValidationError) as exc_info:
        CardPositionSchema().load({
            "column_id": str(uuid4()),
            "order": 1.5,
            "title": "Not allowed",
        })

    assert "title" in exc_info.value.messages


def test_assignee_schema_accepts_positive_user_id():
    result = AssigneeSchema().load({"user_id": 2})

    assert result == {"user_id": 2}


@pytest.mark.parametrize("user_id", [0, -1])
def test_assignee_schema_rejects_non_positive_user_id(user_id):
    with pytest.raises(ValidationError):
        AssigneeSchema().load({"user_id": user_id})


def test_assignee_schema_requires_user_id():
    with pytest.raises(ValidationError) as exc_info:
        AssigneeSchema().load({})

    assert "user_id" in exc_info.value.messages


def test_assignee_schema_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        AssigneeSchema().load({
            "user_id": 2,
            "role": "administrator",
        })
