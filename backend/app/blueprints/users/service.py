"""Business services for the users feature."""

from app.extensions import db
from app.models import User


from collections.abc import Mapping
from sqlalchemy.exc import IntegrityError
def get_user_by_id(user_id: object) -> User | None:
    """Return a user by numeric primary key, or None for an unknown identity."""
    if isinstance(user_id, bool):
        return None

    if isinstance(user_id, int):
        normalized_id = user_id
    elif isinstance(user_id, str) and user_id.isdecimal():
        normalized_id = int(user_id)
    else:
        return None

    if normalized_id <= 0:
        return None

    return db.session.get(User, normalized_id)
class DuplicateProfileEmailError(Exception):
    """Raised when a profile update uses an email owned by another user."""


class InvalidProfileUpdateError(ValueError):
    """Raised when the service receives fields outside the profile allowlist."""


_PROFILE_UPDATE_FIELDS = frozenset({"name", "email"})


def update_user_profile(user: User, profile_data: Mapping[str, str]) -> User:
    """Update only a user's name and/or email and return the persisted user.

    The caller must pass data already validated by ProfileUpdateSchema.
    Credential fields are not accepted even if a caller bypasses the schema.
    A duplicate email is reported as DuplicateProfileEmailError. Database
    integrity races are handled with a rollback and a duplicate re-check.
    """
    if not isinstance(profile_data, Mapping) or not profile_data:
        raise InvalidProfileUpdateError("At least one of name or email must be provided.")

    unexpected_fields = set(profile_data) - _PROFILE_UPDATE_FIELDS
    if unexpected_fields:
        field_names = ", ".join(sorted(str(field) for field in unexpected_fields))
        raise InvalidProfileUpdateError(
            f"Unsupported profile field(s): {field_names}"
        )

    requested_email = profile_data.get("email")
    if requested_email is not None:
        existing_user = User.query.filter(
            User.email == requested_email,
            User.id != user.id,
        ).first()
        if existing_user is not None:
            raise DuplicateProfileEmailError("Email already registered")

    for field_name, value in profile_data.items():
        setattr(user, field_name, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if requested_email is not None:
            existing_user = User.query.filter_by(email=requested_email).first()
            if existing_user is not None and existing_user.id != user.id:
                raise DuplicateProfileEmailError("Email already registered") from None
        raise

    return user