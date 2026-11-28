"""Business services for authentication; independent of Flask request handling."""

from collections.abc import Mapping

from sqlalchemy.exc import IntegrityError

from flask_jwt_extended import create_access_token

from app.extensions import bcrypt, db
from app.models import User


class DuplicateEmailError(Exception):
    """Raised when a registration email is already associated with an account."""


def register_user(registration_data: Mapping[str, str]) -> dict[str, int | str]:
    """Create a user with a bcrypt password hash and return public fields only.

    The caller must pass data already validated by RegisterSchema. No Flask
    request/response objects are used in this service layer.
    """
    name = registration_data["name"]
    email = registration_data["email"]
    password = registration_data["password"]

    existing_user = User.query.filter_by(email=email).first()
    if existing_user is not None:
        raise DuplicateEmailError("Email already registered")

    password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    user = User(
        name=name,
        email=email,
        password_hash=password_hash,
    )
    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        # Handle the race where another request registers the same email
        # between the initial lookup and the database INSERT.
        db.session.rollback()
        existing_user = User.query.filter_by(email=email).first()
        if existing_user is not None:
            raise DuplicateEmailError("Email already registered") from None
        raise

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
    }

class InvalidCredentialsError(Exception):
    """Raised when an email/password pair cannot be authenticated."""


def authenticate_user(credentials: Mapping[str, str]) -> dict[str, str]:
    """Verify a user's credentials and return a short-lived access token.

    The caller must pass credentials already validated by LoginSchema.
    A single error is used for unknown email addresses and incorrect passwords
    to avoid disclosing whether an account exists.
    """
    email = credentials["email"]
    password = credentials["password"]

    user = User.query.filter_by(email=email).first()
    if user is None or not bcrypt.check_password_hash(user.password_hash, password):
        raise InvalidCredentialsError("Invalid credentials")

    access_token = create_access_token(identity=user.id)
    return {"access_token": access_token}
