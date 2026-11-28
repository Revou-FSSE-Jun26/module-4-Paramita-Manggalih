"""Unit tests for auth request schemas."""

import pytest
from marshmallow import ValidationError

from app.blueprints.auth.schema import RegisterSchema


@pytest.fixture
def register_schema():
    return RegisterSchema()


def valid_payload():
    return {
        "name": "Paramita Manggalih",
        "email": "paramita@example.com",
        "password": "correct horse battery staple",
    }


def test_register_schema_accepts_valid_payload(register_schema):
    loaded = register_schema.load(valid_payload())

    assert loaded == valid_payload()


@pytest.mark.parametrize("missing_field", ["name", "email", "password"])
def test_register_schema_rejects_missing_required_fields(register_schema, missing_field):
    payload = valid_payload()
    payload.pop(missing_field)

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert missing_field in error.value.messages


def test_register_schema_rejects_invalid_email(register_schema):
    payload = valid_payload()
    payload["email"] = "not-an-email"

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "email" in error.value.messages


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_register_schema_rejects_blank_name(register_schema, name):
    payload = valid_payload()
    payload["name"] = name

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "name" in error.value.messages


def test_register_schema_rejects_name_longer_than_user_column(register_schema):
    payload = valid_payload()
    payload["name"] = "N" * 121

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "name" in error.value.messages


def test_register_schema_rejects_email_longer_than_user_column(register_schema):
    payload = valid_payload()
    payload["email"] = ("a" * 245) + "@example.com"

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "email" in error.value.messages


def test_register_schema_rejects_empty_password(register_schema):
    payload = valid_payload()
    payload["password"] = ""

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "password" in error.value.messages


def test_register_schema_rejects_null_required_fields(register_schema):
    payload = valid_payload()
    payload["password"] = None

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "password" in error.value.messages


def test_register_schema_does_not_dump_plaintext_password(register_schema):
    dumped = register_schema.dump(valid_payload())

    assert dumped == {
        "name": "Paramita Manggalih",
        "email": "paramita@example.com",
    }
    assert "password" not in dumped
    assert "password_hash" not in dumped


def test_register_schema_rejects_unexpected_fields(register_schema):
    payload = valid_payload()
    payload["display_name"] = payload.pop("name")

    with pytest.raises(ValidationError) as error:
        register_schema.load(payload)

    assert "display_name" in error.value.messages
    assert "name" in error.value.messages