"""SQLAlchemy models for the RevoTask application."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import CheckConstraint, UniqueConstraint, event, select
from sqlalchemy.dialects import postgresql

from app.extensions import db


def _utcnow_naive() -> datetime:
    """Return current UTC time without tzinfo for DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


ALLOWED_NOTIFICATION_EVENT_TYPES = frozenset(
    {"card_assigned", "comment_added"}
)


class User(db.Model):
    """Application user account.

    Passwords must be hashed by the authentication service before
    being assigned to password_hash. Plaintext passwords are never
    stored as model attributes or database columns.
    """

    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    name = db.Column(
        db.String(120),
        nullable=False,
    )

    email = db.Column(
        db.String(255),
        nullable=False,
        unique=True,
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False,
    )

    avatar_url = db.Column(
        db.String(500),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    created_boards = db.relationship(
        "Board",
        back_populates="creator",
    )
    created_cards = db.relationship(
        "Card",
        back_populates="creator",
        passive_deletes=True,
    )
    card_assignments = db.relationship(
        "CardAssignment",
        back_populates="user",
        cascade="all, delete",
        passive_deletes=True,
    )
    comments = db.relationship(
        "Comment",
        back_populates="user",
        cascade="all, delete",
        passive_deletes=True,
    )
    received_notifications = db.relationship(
        "Notification",
        foreign_keys="Notification.recipient_id",
        back_populates="recipient",
        cascade="all, delete",
        passive_deletes=True,
    )
    acted_notifications = db.relationship(
        "Notification",
        foreign_keys="Notification.actor_id",
        back_populates="actor",
        passive_deletes=True,
    )
    board_memberships = db.relationship(
        "BoardMembership",
        back_populates="user",
        cascade="all, delete",
        passive_deletes=True,
    )
    def __repr__(self) -> str:
        """Return a representation without credentials or password hash."""
        return f"<User id={self.id!r} email={self.email!r}>"

class Board(db.Model):
    """Kanban board created and managed by application users."""

    __tablename__ = "boards"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    name = db.Column(
        db.String(255),
        nullable=False,
    )

    description = db.Column(
        db.Text,
        nullable=True,
    )

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    creator = db.relationship(
        "User",
        back_populates="created_boards",
    )
    memberships = db.relationship(
        "BoardMembership",
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    columns = db.relationship(
        "Column",
        back_populates="board",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        """Return a safe representation without user credentials."""
        return f"<Board id={self.id!r} name={self.name!r}>"

class BoardMembership(db.Model):
    """Association model connecting users with boards."""

    __tablename__ = "board_memberships"

    __table_args__ = (
        UniqueConstraint(
            "board_id",
            "user_id",
            name="uq_board_memberships_board_user",
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    board_id = db.Column(
        db.Integer,
        db.ForeignKey("boards.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    role = db.Column(
        db.Enum(
            "member",
            "administrator",
            name="board_membership_role",
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
        ),
        nullable=False,
    )

    joined_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    board = db.relationship(
        "Board",
        back_populates="memberships",
    )

    user = db.relationship(
        "User",
        back_populates="board_memberships",
    )

    def __repr__(self) -> str:
        """Return a safe representation of board membership."""
        return (
            f"<BoardMembership id={self.id!r} "
            f"board_id={self.board_id!r} "
            f"user_id={self.user_id!r} role={self.role!r}>"
        )

class Column(db.Model):
    """Kanban workflow column belonging to a board."""

    __tablename__ = "columns"

    id = db.Column(
        postgresql.UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    board_id = db.Column(
        db.Integer,
        db.ForeignKey("boards.id", ondelete="CASCADE"),
        nullable=False,
    )

    name = db.Column(
        db.String(255),
        nullable=False,
    )

    order = db.Column(
        db.Float,
        nullable=False,
    )

    is_done = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    board = db.relationship(
        "Board",
        back_populates="columns",
    )
    cards = db.relationship(
        "Card",
        back_populates="column",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        """Return a safe representation of the board column."""
        return (
            f"<Column id={self.id!r} "
            f"name={self.name!r} board_id={self.board_id!r}>"
        )

class Card(db.Model):
    """Task card belonging to a Kanban column."""

    __tablename__ = "cards"

    id = db.Column(
        postgresql.UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    column_id = db.Column(
        postgresql.UUID(as_uuid=True),
        db.ForeignKey("columns.id", ondelete="CASCADE"),
        nullable=False,
    )

    title = db.Column(
        db.String(500),
        nullable=False,
    )

    description = db.Column(
        db.Text,
        nullable=True,
    )

    order = db.Column(
        db.Float,
        nullable=False,
    )

    due_date = db.Column(
        db.DateTime,
        nullable=True,
    )

    label_color = db.Column(
        db.String(50),
        nullable=True,
    )

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
        onupdate=_utcnow_naive,
    )

    deleted_at = db.Column(
        db.DateTime,
        nullable=True,
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True,
    )

    column = db.relationship(
        "Column",
        back_populates="cards",
    )

    creator = db.relationship(
        "User",
        back_populates="created_cards",
    )
    assignments = db.relationship(
        "CardAssignment",
        back_populates="card",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    comments = db.relationship(
        "Comment",
        back_populates="card",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    notifications = db.relationship(
        "Notification",
        back_populates="card",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        """Return a safe representation of a task card."""
        return (
            f"<Card id={self.id!r} "
            f"title={self.title!r} column_id={self.column_id!r}>"
        )

class Comment(db.Model):
    """Comment written by a user on a task card."""

    __tablename__ = "comments"

    __table_args__ = (
        CheckConstraint(
            "length(trim(body)) > 0",
            name="ck_comments_body_not_empty",
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    card_id = db.Column(
        postgresql.UUID(as_uuid=True),
        db.ForeignKey("cards.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    body = db.Column(
        db.Text,
        nullable=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
        onupdate=_utcnow_naive,
    )

    card = db.relationship(
        "Card",
        back_populates="comments",
    )

    user = db.relationship(
        "User",
        back_populates="comments",
    )

    def __repr__(self) -> str:
        """Return a safe representation without exposing comment body."""
        return (
            f"<Comment id={self.id!r} "
            f"card_id={self.card_id!r} user_id={self.user_id!r}>"
        )


@event.listens_for(Comment, "before_insert")
@event.listens_for(Comment, "before_update")
def _validate_comment_body(mapper, connection, target):
    """Reject missing or whitespace-only comment bodies."""

    if target.body is None or not target.body.strip():
        raise ValueError("Comment body must not be empty.")

class Notification(db.Model):
    """Notification addressed to a recipient about an application event."""

    __tablename__ = "notifications"

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('card_assigned', 'comment_added')",
            name="ck_notifications_event_type_allowed",
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    recipient_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    actor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    card_id = db.Column(
        postgresql.UUID(as_uuid=True),
        db.ForeignKey("cards.id", ondelete="SET NULL"),
        nullable=True,
    )

    event_type = db.Column(
        db.String(50),
        nullable=False,
    )

    is_read = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    recipient = db.relationship(
        "User",
        foreign_keys=[recipient_id],
        back_populates="received_notifications",
    )

    actor = db.relationship(
        "User",
        foreign_keys=[actor_id],
        back_populates="acted_notifications",
    )

    card = db.relationship(
        "Card",
        back_populates="notifications",
    )

    def __repr__(self) -> str:
        """Return a safe representation of a notification."""
        return (
            f"<Notification id={self.id!r} "
            f"recipient_id={self.recipient_id!r} "
            f"event_type={self.event_type!r}>"
        )


@event.listens_for(Notification, "before_insert")
@event.listens_for(Notification, "before_update")
def _validate_notification_event_type(mapper, connection, target):
    """Allow only notification event types approved for the MVP."""

    if target.event_type not in ALLOWED_NOTIFICATION_EVENT_TYPES:
        raise ValueError(
            "Notification event_type must be card_assigned or comment_added."
        )

class CardAssignment(db.Model):
    """Association between a task card and its assigned user."""

    __tablename__ = "card_assignments"

    __table_args__ = (
        UniqueConstraint(
            "card_id",
            "user_id",
            name="uq_card_assignments_card_user",
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    card_id = db.Column(
        postgresql.UUID(as_uuid=True),
        db.ForeignKey("cards.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    assigned_at = db.Column(
        db.DateTime,
        nullable=False,
        default=_utcnow_naive,
    )

    card = db.relationship(
        "Card",
        back_populates="assignments",
    )

    user = db.relationship(
        "User",
        back_populates="card_assignments",
    )

    def __repr__(self) -> str:
        """Return a safe representation of a card assignment."""
        return (
            f"<CardAssignment id={self.id!r} "
            f"card_id={self.card_id!r} user_id={self.user_id!r}>"
        )


@event.listens_for(CardAssignment, "before_insert")
def _validate_card_assignment_membership(mapper, connection, target):
    """Reject assignments to users outside the card's board."""

    statement = (
        select(BoardMembership.id)
        .select_from(Card)
        .join(Column, Card.column_id == Column.id)
        .join(BoardMembership, BoardMembership.board_id == Column.board_id)
        .where(
            Card.id == target.card_id,
            BoardMembership.user_id == target.user_id,
        )
        .limit(1)
    )

    membership_id = connection.execute(
        statement
    ).scalar_one_or_none()

    if membership_id is None:
        raise ValueError(
            "Assigned user must be a member of the card's board."
        )