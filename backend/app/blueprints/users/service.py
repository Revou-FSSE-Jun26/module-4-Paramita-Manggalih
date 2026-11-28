"""Business services for the users feature."""

from app.extensions import db
from app.models import User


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