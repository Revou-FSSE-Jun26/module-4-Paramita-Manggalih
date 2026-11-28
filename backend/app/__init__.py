"""RevoTask Flask application factory."""

from importlib import import_module, util
from pathlib import Path
from urllib.parse import urlsplit

from flask import Blueprint, Flask, jsonify
from flask_cors import CORS

from app.config import Config
from app.extensions import bcrypt, db, jwt, migrate
from app.error_handlers import register_error_handlers
from app.models import Board as _Board, BoardMembership as _BoardMembership, Card as _Card, CardAssignment as _CardAssignment, Comment as _Comment, Column as _Column, Notification as _Notification, User as _User  # noqa: F401


FEATURE_BLUEPRINTS = (
    "auth",
    "boards",
    "columns",
    "cards",
    "comments",
    "notifications",
    "analytics",
    "users",
)


def _validate_app_config(app: Flask) -> None:
    """Validate required application settings before initializing extensions."""

    required = (
        "SQLALCHEMY_DATABASE_URI",
        "JWT_SECRET_KEY",
        "FRONTEND_URL",
    )

    missing = [
        key
        for key in required
        if not str(app.config.get(key) or "").strip()
    ]

    if missing:
        raise RuntimeError(
            "Missing required environment configuration: "
            + ", ".join(missing)
        )

    environment = str(
        app.config.get("FLASK_ENV", "development")
    ).strip().lower()

    if environment not in {"development", "production"}:
        raise ValueError(
            "FLASK_ENV must be 'development' or 'production'."
        )

    app.config["FLASK_ENV"] = environment
    app.config["DEBUG"] = environment == "development"

    try:
        expires = int(app.config["JWT_ACCESS_TOKEN_EXPIRES"])
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "JWT_ACCESS_TOKEN_EXPIRES must be a positive integer."
        ) from exc

    if expires <= 0:
        raise ValueError(
            "JWT_ACCESS_TOKEN_EXPIRES must be greater than zero."
        )

    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = expires

    frontend_origin = str(
        app.config["FRONTEND_URL"]
    ).strip().rstrip("/")

    parsed_origin = urlsplit(frontend_origin)

    if (
        parsed_origin.scheme not in {"http", "https"}
        or not parsed_origin.netloc
        or parsed_origin.path not in {"", "/"}
        or parsed_origin.query
        or parsed_origin.fragment
        or parsed_origin.username
        or parsed_origin.password
    ):
        raise ValueError(
            "FRONTEND_URL must contain only a valid HTTP(S) origin."
        )

    app.config["FRONTEND_URL"] = frontend_origin
    app.config["CORS_ORIGINS"] = [frontend_origin]
    app.config["CORS_ALLOW_HEADERS"] = [
        "Authorization",
        "Content-Type",
    ]
    app.config["CORS_METHODS"] = [
        "GET",
        "POST",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ]
    app.config["CORS_SUPPORTS_CREDENTIALS"] = False
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


def _register_feature_blueprints(app: Flask) -> tuple[str, ...]:
    """Register all eight feature Blueprints once T010 creates them."""

    blueprint_root = Path(__file__).resolve().parent / "blueprints"

    # During the initial application setup, T010 has not created the
    # feature Blueprint packages yet. Do not create placeholder Blueprints.
    if not blueprint_root.exists():
        app.logger.info(
            "Feature Blueprints are not available yet; complete T010."
        )
        return ()

    modules = {}

    for name in FEATURE_BLUEPRINTS:
        module_name = f"app.blueprints.{name}.routes"

        try:
            module_spec = util.find_spec(module_name)
        except (ModuleNotFoundError, ValueError):
            module_spec = None

        if module_spec is None:
            raise RuntimeError(
                f"Missing Blueprint route module: {module_name}"
            )

        modules[name] = module_name

    registered = []

    for name, module_name in modules.items():
        routes_module = import_module(module_name)
        blueprint = getattr(routes_module, "bp", None)

        if not isinstance(blueprint, Blueprint):
            raise RuntimeError(
                f"{module_name} must export a Flask Blueprint named 'bp'."
            )

        app.register_blueprint(blueprint)
        registered.append(name)

    if len(registered) != 8:
        raise RuntimeError(
            "RevoTask must register exactly eight feature Blueprints."
        )

    return tuple(registered)


def create_app(config_overrides: dict | None = None) -> Flask:
    """Create and configure the RevoTask Flask application."""

    app = Flask(__name__)

    # Load settings from backend/app/config.py.
    app.config.from_object(Config)

    # Allow isolated test configuration without real database credentials.
    if config_overrides:
        app.config.update(config_overrides)

    # Keep password preprocessing consistent for registration and future login.
    # This must be set before bcrypt.init_app(app), and must not change after
    # password hashes have been created.
    app.config["BCRYPT_HANDLE_LONG_PASSWORDS"] = True

    _validate_app_config(app)

    # Initialize shared extensions.
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    bcrypt.init_app(app)
    register_error_handlers(app)

    # CORS is restricted to the configured frontend origin.
    # Flask API authentication uses Bearer JWT, not browser cookies.
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["CORS_ORIGINS"],
                "allow_headers": app.config["CORS_ALLOW_HEADERS"],
                "methods": app.config["CORS_METHODS"],
                "supports_credentials": False,
            }
        },
    )

    # Health endpoint is registered directly, not through a Blueprint.
    @app.get("/api/health")
    def health():
        return jsonify({
            "data": {
                "status": "ok"
            }
        }), 200

    registered_blueprints = _register_feature_blueprints(app)

    app.extensions["revotask_registered_blueprints"] = (
        registered_blueprints
    )

    return app