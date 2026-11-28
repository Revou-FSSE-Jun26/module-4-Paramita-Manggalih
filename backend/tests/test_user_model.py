from datetime import datetime

import pytest
from sqlalchemy import Integer, String
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import User
from app.blueprints.users.schema import UserSchema


@pytest.fixture
def app():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": (
            "revo-task-user-model-test-secret-key-at-least-32-bytes"
        ),
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    }

    application = create_app(config)

    with application.app_context():
        db.create_all()

        yield application

        db.session.remove()
        db.drop_all()


def test_user_table_name_and_primary_key():
    assert User.__tablename__ == "users"

    table = User.__table__

    assert isinstance(table.c.id.type, Integer)
    assert table.c.id.primary_key is True
    assert table.c.id.nullable is False
    assert table.c.id.autoincrement is True


def test_user_required_columns_and_lengths():
    table = User.__table__

    assert isinstance(table.c.name.type, String)
    assert table.c.name.type.length == 120
    assert table.c.name.nullable is False

    assert isinstance(table.c.email.type, String)
    assert table.c.email.type.length == 255
    assert table.c.email.nullable is False
    assert table.c.email.unique is True

    assert isinstance(table.c.password_hash.type, String)
    assert table.c.password_hash.type.length == 255
    assert table.c.password_hash.nullable is False


def test_user_avatar_and_created_at_columns():
    table = User.__table__

    assert table.c.avatar_url.nullable is True
    assert table.c.avatar_url.type.length == 500

    assert table.c.created_at.nullable is False
    assert table.c.created_at.default is not None


def test_user_can_be_persisted(app):
    with app.app_context():
        user = User(
            name="RevoTask User",
            email="user@example.com",
            password_hash="test-hash-not-a-plaintext-password",
        )

        db.session.add(user)
        db.session.commit()

        saved = db.session.get(User, user.id)

        assert saved is not None
        assert saved.id is not None
        assert saved.name == "RevoTask User"
        assert saved.email == "user@example.com"
        assert saved.password_hash == (
            "test-hash-not-a-plaintext-password"
        )
        assert isinstance(saved.created_at, datetime)


def test_email_unique_constraint_is_enforced(app):
    with app.app_context():
        first = User(
            name="First User",
            email="duplicate@example.com",
            password_hash="hash-one",
        )

        second = User(
            name="Second User",
            email="duplicate@example.com",
            password_hash="hash-two",
        )

        db.session.add(first)
        db.session.commit()

        db.session.add(second)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

        count = db.session.query(User).filter_by(
            email="duplicate@example.com"
        ).count()

        assert count == 1


def test_user_has_no_plaintext_password_column_or_attribute():
    table = User.__table__

    assert "password" not in table.columns
    assert "password_hash" in table.columns
    assert not hasattr(User, "password")


def test_user_schema_does_not_expose_credentials(app):
    with app.app_context():
        user = User(
            id=1,
            name="RevoTask User",
            email="user@example.com",
            password_hash="sensitive-password-hash",
            avatar_url=None,
        )

        payload = UserSchema().dump(user)

        assert set(payload.keys()) == {
            "id",
            "name",
            "email",
            "avatar_url",
            "created_at",
        }

        assert "password" not in payload
        assert "password_hash" not in payload
        assert "sensitive-password-hash" not in repr(payload)
        assert payload["email"] == "user@example.com"


def test_user_repr_does_not_expose_password_hash():
    user = User(
        id=1,
        name="RevoTask User",
        email="user@example.com",
        password_hash="sensitive-password-hash",
    )

    representation = repr(user)

    assert "user@example.com" in representation
    assert "sensitive-password-hash" not in representation