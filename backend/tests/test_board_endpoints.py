"""Integration tests for the five Board CRUD endpoints (T042)."""

from datetime import datetime, timezone

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import event

from app import create_app
from app.extensions import db
from app.models import Board, BoardMembership, Card, Column, User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-board-endpoints-test-secret-key-32-bytes-minimum",
        "JWT_ACCESS_TOKEN_EXPIRES": 3600,
        "FLASK_ENV": "development",
        "FRONTEND_URL": "http://localhost:3000",
    })

    with application.app_context():
        if db.engine.dialect.name == "sqlite":
            @event.listens_for(db.engine, "connect")
            def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

            with db.engine.connect() as connection:
                assert connection.exec_driver_sql(
                    "PRAGMA foreign_keys"
                ).scalar_one() == 1

        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def create_user(email="board-user@example.com"):
    user = User(
        name="Board Endpoint User",
        email=email,
        password_hash="test-hash",
    )
    db.session.add(user)
    db.session.commit()
    return user


def auth_headers(app, user_id):
    with app.app_context():
        token = create_access_token(identity=user_id)
    return {"Authorization": f"Bearer {token}"}


def create_member_board(user_id, *, name="Existing Board", role="member"):
    board = Board(name=name, created_by=user_id)
    board.memberships.append(
        BoardMembership(user_id=user_id, role=role)
    )
    db.session.add(board)
    db.session.commit()
    return board


def test_create_board_returns_201_and_creator_is_initial_administrator(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.post(
        "/api/boards",
        json={"name": "Sprint Board"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 201
    body = response.get_json()
    assert set(body) == {"data"}
    assert body["data"]["name"] == "Sprint Board"
    assert body["data"]["description"] is None
    assert isinstance(body["data"]["id"], int)

    with app.app_context():
        board = db.session.get(Board, body["data"]["id"])
        assert board is not None
        assert board.created_by == user_id
        assert len(board.memberships) == 1
        assert board.memberships[0].user_id == user_id
        assert board.memberships[0].role == "administrator"


def test_create_board_returns_optional_description(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.post(
        "/api/boards",
        json={"name": "Planning", "description": "Quarterly work"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["description"] == "Quarterly work"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": "   "},
        {"name": "x" * 256},
        {"name": "Valid", "created_by": 999},
    ],
)
def test_create_board_rejects_invalid_or_unknown_fields(client, app, payload):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.post(
        "/api/boards",
        json=payload,
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert "error" in response.get_json()


def test_create_board_rejects_non_object_json(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.post(
        "/api/boards",
        json=[{"name": "Not an object"}],
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert response.get_json() == {
        "error": "Request body must be a JSON object"
    }


def test_list_boards_returns_only_user_memberships(client, app):
    with app.app_context():
        user = create_user("list-user@example.com")
        other_user = create_user("other-user@example.com")
        visible_board = create_member_board(user.id, name="Visible Board")
        create_member_board(other_user.id, name="Private Board")
        user_id = user.id
        visible_id = visible_board.id

    response = client.get(
        "/api/boards",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data == [{"id": visible_id, "name": "Visible Board"}]


def test_list_boards_returns_empty_array_when_user_has_no_memberships(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.get(
        "/api/boards",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {"data": []}


def test_get_board_returns_nested_columns_and_only_active_cards(client, app):
    with app.app_context():
        user = create_user()
        board = create_member_board(user.id, name="Detail Board")
        column = Column(
            board_id=board.id,
            name="To Do",
            order=1.0,
            is_done=False,
        )
        db.session.add(column)
        db.session.flush()
        active_card = Card(
            column_id=column.id,
            title="Active task",
            order=1.0,
            created_by=user.id,
        )
        deleted_card = Card(
            column_id=column.id,
            title="Deleted task",
            order=2.0,
            created_by=user.id,
            deleted_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.session.add_all([active_card, deleted_card])
        db.session.commit()
        board_id = board.id
        user_id = user.id

    response = client.get(
        f"/api/boards/{board_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["id"] == board_id
    assert data["name"] == "Detail Board"
    assert len(data["columns"]) == 1
    assert data["columns"][0]["name"] == "To Do"
    assert [card["title"] for card in data["columns"][0]["cards"]] == [
        "Active task"
    ]


def test_get_board_returns_404_when_missing(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.get(
        "/api/boards/99999",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Board not found"}


def test_update_board_changes_name(client, app):
    with app.app_context():
        user = create_user()
        board = create_member_board(user.id, role="administrator")
        board_id = board.id
        user_id = user.id

    response = client.patch(
        f"/api/boards/{board_id}",
        json={"name": "Updated Name"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"id": board_id, "name": "Updated Name"}
    }
    with app.app_context():
        assert db.session.get(Board, board_id).name == "Updated Name"


def test_update_board_accepts_description_only_and_null(client, app):
    with app.app_context():
        user = create_user()
        board = create_member_board(user.id, role="administrator")
        board_id = board.id
        user_id = user.id

    response = client.patch(
        f"/api/boards/{board_id}",
        json={"description": None},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"id": board_id, "name": "Existing Board"}
    }
    with app.app_context():
        assert db.session.get(Board, board_id).description is None


@pytest.mark.parametrize("payload", [{}, {"name": "Updated", "created_by": 7}])
def test_update_board_rejects_empty_or_unknown_payload(client, app, payload):
    with app.app_context():
        user = create_user()
        board = create_member_board(user.id, role="administrator")
        board_id = board.id
        user_id = user.id

    response = client.patch(
        f"/api/boards/{board_id}",
        json=payload,
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert "error" in response.get_json()


def test_update_board_returns_404_when_missing(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.patch(
        "/api/boards/99999",
        json={"name": "Updated"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Board not found"}


def test_delete_board_returns_200_and_removes_board(client, app):
    with app.app_context():
        user = create_user()
        board = create_member_board(user.id, role="administrator")
        board_id = board.id
        user_id = user.id

    response = client.delete(
        f"/api/boards/{board_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Board deleted"}
    }
    with app.app_context():
        assert db.session.get(Board, board_id) is None


def test_delete_board_returns_404_when_missing(client, app):
    with app.app_context():
        user = create_user()
        user_id = user.id

    response = client.delete(
        "/api/boards/99999",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Board not found"}


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("post", "/api/boards", {"name": "New Board"}),
        ("get", "/api/boards", None),
        ("get", "/api/boards/1", None),
        ("patch", "/api/boards/1", {"name": "Updated"}),
        ("delete", "/api/boards/1", None),
    ],
)
def test_all_board_endpoints_require_jwt(client, method, path, payload):
    response = getattr(client, method)(path, json=payload)

    assert response.status_code == 401
    assert "error" in response.get_json()
