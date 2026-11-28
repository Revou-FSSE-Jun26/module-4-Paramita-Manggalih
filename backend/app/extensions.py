"""Shared Flask extension instances for the RevoTask application."""

from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy


# SQLAlchemy ORM and database session management.
db = SQLAlchemy()

# Database schema migrations using Alembic.
migrate = Migrate()

# JWT access token creation and verification.
jwt = JWTManager()