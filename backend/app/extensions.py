"""Shared Flask extension instances for the RevoTask application."""

from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy


# Password hashing using bcrypt. Initialize through the application factory.
bcrypt = Bcrypt()

# SQLAlchemy ORM and database session management.
db = SQLAlchemy()

# Database schema migrations using Alembic.
migrate = Migrate()

# JWT access token creation and verification.
jwt = JWTManager()

@jwt.user_identity_loader
def _jwt_identity_to_string(identity: object) -> str:
    # Convert integer database IDs to RFC-compliant string JWT subjects.
    return str(identity)
