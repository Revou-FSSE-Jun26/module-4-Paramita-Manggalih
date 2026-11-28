"""Business services for the cards feature.

This module contains database operations only. HTTP handling,
authorization, and transaction commit remain the responsibility
of the route/request layer.
"""

from datetime import datetime, timezone

from app.extensions import db
from app.models import Card


def _utcnow_naive() -> datetime:
    """Return the current UTC time as a timezone-naive datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def active_cards_query():
    """Return a reusable query containing active Cards only."""
    return db.session.query(Card).filter(
        Card.deleted_at.is_(None)
    )


def get_active_card(card_id):
    """Return one active Card by ID, or None if it is missing/deleted."""
    return (
        active_cards_query()
        .filter(Card.id == card_id)
        .one_or_none()
    )


def soft_delete_card(card_id, *, deleted_at=None):
    """Soft-delete an active Card while keeping related records.

    The caller owns the transaction and must commit or roll it back.
    Returns the updated Card, or None when it is missing/already deleted.
    """
    card = get_active_card(card_id)

    if card is None:
        return None

    timestamp = deleted_at if deleted_at is not None else _utcnow_naive()

    if not isinstance(timestamp, datetime):
        raise TypeError("deleted_at must be a datetime instance")

    if timestamp.tzinfo is not None:
        timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)

    card.deleted_at = timestamp

    return card