"""Tests for profile update schema and service (T037)."""

import pytest
from marshmallow import ValidationError

from app import create_app
from app.blueprints.users.schema import ProfileUpdateSchema
from app.blueprints.users.service import (
    DuplicateProfileEmailError,
    InvalidProfileUpdateError,
    update_user_profile,
)
from app.extensions import db
from app.models import User


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-profile-update-test-secret-key-32-bytes",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FRONTEND_URL": "http://localhost:3000",
        "BCRYPT_LOG_ROUNDS": 4,
    }
    application = create_app(config)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


def _make_user(name: str, email: str, password_hash: str = "test-hash") -> User:
    user = User(name=name, email=email, password_hash=password_hash)
    db.session.add(user)
    db.session.commit()
    return user


def test_profile_update_schema_accepts_name_and_email():
    payload = ProfileUpdateSchema().load({
        "name": "Updated Name",
        "email": "updated@example.com",
    })
    assert payload == {"name": "Updated Name", "email": "updated@example.com"}


def test_profile_update_schema_accepts_partial_updates():
    assert ProfileUpdateSchema().load({"name": "Updated Name"}) == {
        "name": "Updated Name"
    }
    assert ProfileUpdateSchema().load({"email": "updated@example.com"}) == {
        "email": "updated@example.com"
    }


@pytest.mark.parametrize("credential_field", ["password", "password_hash"])
def test_profile_update_schema_rejects_credential_fields(credential_field):
    with pytest.raises(ValidationError):
        ProfileUpdateSchema().load({credential_field: "must-not-be-accepted"})


def test_profile_update_schema_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        ProfileUpdateSchema().load({"name": "Updated Name", "is_admin": True})


def test_profile_update_schema_rejects_empty_payload():
    with pytest.raises(ValidationError):
        ProfileUpdateSchema().load({})


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "   "},
        {"name": "n" * 121},
        {"email": "not-an-email"},
        {"email": "a" * 246 + "@example.com"},
    ],
)
def test_profile_update_schema_rejects_invalid_values(payload):
    with pytest.raises(ValidationError):
        ProfileUpdateSchema().load(payload)


def test_update_user_profile_changes_only_allowlisted_fields(app):
    with app.app_context():
        user = _make_user("Original Name", "original@example.com", "preserve-this-hash")
        updated = update_user_profile(user, {
            "name": "New Name",
            "email": "new@example.com",
        })
        reloaded = db.session.get(User, user.id)

        assert updated.id == user.id
        assert reloaded.name == "New Name"
        assert reloaded.email == "new@example.com"
        assert reloaded.password_hash == "preserve-this-hash"


def test_update_user_profile_allows_existing_own_email(app):
    with app.app_context():
        user = _make_user("Original Name", "same@example.com")
        updated = update_user_profile(user, {"email": "same@example.com"})
        assert updated.email == "same@example.com"


def test_update_user_profile_rejects_duplicate_email_without_mutation(app):
    with app.app_context():
        first = _make_user("First User", "first@example.com")
        _make_user("Second User", "second@example.com")

        with pytest.raises(DuplicateProfileEmailError):
            update_user_profile(first, {"email": "second@example.com"})

        db.session.refresh(first)
        assert first.email == "first@example.com"


def test_update_user_profile_rejects_credential_fields_even_if_schema_is_bypassed(app):
    with app.app_context():
        user = _make_user("Original Name", "original@example.com", "unchanged-hash")

        with pytest.raises(InvalidProfileUpdateError):
            update_user_profile(user, {"password_hash": "attacker-value"})

        db.session.refresh(user)
        assert user.password_hash == "unchanged-hash"


def test_update_user_profile_rejects_empty_payload(app):
    with app.app_context():
        user = _make_user("Original Name", "original@example.com")
        with pytest.raises(InvalidProfileUpdateError):
            update_user_profile(user, {})
        db.session.refresh(user)
        assert user.name == "Original Name"