"""HTTP endpoints for Column creation, update, and deletion."""

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from marshmallow import ValidationError

from app.blueprints.boards.service import require_board_access
from app.blueprints.columns.schema import (
    ColumnCreateSchema,
    ColumnSchema,
    ColumnUpdateSchema,
    ReorderSchema,
)
from app.blueprints.columns.service import (
    create_column,
    get_column_by_id,
    update_column,
    delete_column,
    reorder_columns,
)
from app.extensions import db
from app.responses import error_response, success_response
from sqlalchemy.exc import SQLAlchemyError


bp = Blueprint("columns", __name__, url_prefix="/api")


def _current_user_id() -> int | None:
    """Convert the validated JWT subject to the integer User primary key."""
    identity = get_jwt_identity()
    try:
        return int(identity)
    except (TypeError, ValueError):
        return None


def _invalid_identity_response():
    return error_response("Invalid token identity", 401)


def _board_access_response(error: str | None):
    """Translate Board service authorization errors into HTTP responses."""
    if error == "Board not found":
        return error_response("Board not found", 404)
    if error == "Forbidden":
        return error_response("Forbidden", 403)
    return None


@bp.post("/boards/<int:board_id>/columns")
@jwt_required()
def create_column_endpoint(board_id: int):
    """Create a Column on a Board accessible to the authenticated user."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = ColumnCreateSchema().load(payload)

    column, service_error = create_column(
        board_id,
        validated_data,
        user_id,
    )

    if service_error:
        return _board_access_response(service_error)

    if column is None:
        return error_response("Unable to create Column", 500)

    db.session.commit()

    public_column = ColumnSchema().dump(column)
    return success_response(public_column, status_code=201)


@bp.patch("/columns/<uuid:column_id>")
@jwt_required()
def update_column_endpoint(column_id):
    """Rename a Column or update its completion-column status."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 422)

    validated_data = ColumnUpdateSchema().load(payload)

    column, service_error = update_column(
        column_id,
        validated_data,
        user_id,
    )

    if service_error == "Column not found":
        return error_response("Column not found", 404)
    if service_error == "Board not found":
        return error_response("Board not found", 404)
    if service_error == "Forbidden":
        return error_response("Forbidden", 403)

    if column is None:
        return error_response("Unable to update Column", 500)

    db.session.commit()

    public_column = ColumnSchema(
        only=("id", "name", "is_done")
    ).dump(column)

    return success_response(public_column)


@bp.delete("/columns/<uuid:column_id>")
@jwt_required()
def delete_column_endpoint(column_id):
    """Delete a Column using Board-role and Card-occupancy rules."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    column, service_error = delete_column(column_id, user_id)

    if service_error == "Column not found":
        return error_response("Column not found", 404)

    if service_error == "Board not found":
        return error_response("Board not found", 404)

    if service_error in ("Forbidden", "Column is not empty"):
        return error_response("Forbidden", 403)

    if column is None:
        return error_response("Unable to delete Column", 500)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return error_response("Unable to delete Column", 500)

    return success_response({"message": "Column deleted"})


# T051: Column reorder endpoint.
@bp.patch("/boards/<int:board_id>/columns/reorder")
@jwt_required()
def reorder_columns_endpoint(board_id: int):
    """Reorder every Column on a Board using the full-list contract."""
    user_id = _current_user_id()
    if user_id is None:
        return _invalid_identity_response()

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Invalid column IDs", 422)

    try:
        validated_data = ReorderSchema().load(payload)
    except ValidationError:
        return error_response("Invalid column IDs", 422)

    try:
        success, service_error = reorder_columns(
            board_id,
            validated_data["ordered_ids"],
            user_id,
        )

        if service_error == "Board not found":
            return error_response("Board not found", 404)

        if service_error == "Forbidden":
            return error_response("Forbidden", 403)

        if service_error == "Invalid column IDs":
            return error_response("Invalid column IDs", 422)

        if not success:
            db.session.rollback()
            return error_response("Unable to reorder Columns", 500)

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        return error_response("Unable to reorder Columns", 500)

    return success_response({"message": "Columns reordered"})
