"""Integration tests for Column endpoints (T048)."""

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import event

from app import create_app
from app.extensions import db
from app.models import Board, BoardMembership, Column, User, Card, CardAssignment, Comment, Notification


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "revotask-column-endpoints-test-secret-key-32-bytes",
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


def create_user(email="column-endpoint@example.com"):
    user = User(
        name="Column Endpoint User",
        email=email,
        password_hash="test-hash",
    )
    db.session.add(user)
    db.session.commit()
    return user


def create_board_for_user(user_id, *, role="administrator", name="Column Board"):
    board = Board(name=name, created_by=user_id)
    board.memberships.append(
        BoardMembership(user_id=user_id, role=role)
    )
    db.session.add(board)
    db.session.commit()
    return board


def auth_headers(app, user_id):
    with app.app_context():
        token = create_access_token(identity=user_id)
    return {"Authorization": f"Bearer {token}"}


def create_column_for_board(board_id, *, name="To Do", order=1.0):
    column = Column(
        board_id=board_id,
        name=name,
        order=order,
        is_done=False,
    )
    db.session.add(column)
    db.session.commit()
    return column


def test_create_column_returns_201_with_public_fields(client, app):
    with app.app_context():
        user = create_user()
        board = create_board_for_user(user.id)
        board_id = board.id
        user_id = user.id

    response = client.post(
        f"/api/boards/{board_id}/columns",
        json={"name": "To Do"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 201
    body = response.get_json()
    assert set(body) == {"data"}
    assert body["data"]["name"] == "To Do"
    assert body["data"]["board_id"] == board_id
    assert body["data"]["order"] == 1.0
    assert body["data"]["is_done"] is False
    assert "id" in body["data"]
    assert "created_at" in body["data"]


def test_create_column_appends_after_existing_columns(client, app):
    with app.app_context():
        user = create_user("append-column@example.com")
        board = create_board_for_user(user.id)
        create_column_for_board(board.id, name="To Do", order=1.0)
        create_column_for_board(board.id, name="In Progress", order=2.0)
        board_id = board.id
        user_id = user.id

    response = client.post(
        f"/api/boards/{board_id}/columns",
        json={"name": "Done"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["order"] == 3.0


def test_create_column_accepts_is_done(client, app):
    with app.app_context():
        user = create_user("done-column@example.com")
        board = create_board_for_user(user.id)
        board_id = board.id
        user_id = user.id

    response = client.post(
        f"/api/boards/{board_id}/columns",
        json={"name": "Completed", "is_done": True},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["is_done"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 256},
        {"name": "Valid", "board_id": 999},
        {"name": "Valid", "order": 99.0},
    ],
)
def test_create_column_rejects_invalid_payload(client, app, payload):
    with app.app_context():
        user = create_user("invalid-create@example.com")
        board = create_board_for_user(user.id)
        board_id = board.id
        user_id = user.id

    response = client.post(
        f"/api/boards/{board_id}/columns",
        json=payload,
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert "error" in response.get_json()


def test_create_column_rejects_non_object_json(client, app):
    with app.app_context():
        user = create_user("non-object-create@example.com")
        board = create_board_for_user(user.id)
        board_id = board.id
        user_id = user.id

    response = client.post(
        f"/api/boards/{board_id}/columns",
        json=["not", "an", "object"],
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert response.get_json() == {
        "error": "Request body must be a JSON object"
    }


def test_create_column_returns_404_when_board_missing(client, app):
    with app.app_context():
        user = create_user("missing-board-column@example.com")
        user_id = user.id

    response = client.post(
        "/api/boards/99999/columns",
        json={"name": "To Do"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Board not found"}


def test_create_column_returns_403_for_non_member(client, app):
    with app.app_context():
        owner = create_user("column-owner@example.com")
        outsider = create_user("column-outsider@example.com")
        board = create_board_for_user(owner.id)
        board_id = board.id
        outsider_id = outsider.id

    response = client.post(
        f"/api/boards/{board_id}/columns",
        json={"name": "To Do"},
        headers=auth_headers(app, outsider_id),
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


def test_update_column_renames_column(client, app):
    with app.app_context():
        user = create_user("rename-column@example.com")
        board = create_board_for_user(user.id)
        column = create_column_for_board(board.id)
        column_id = str(column.id)
        user_id = user.id

    response = client.patch(
        f"/api/columns/{column_id}",
        json={"name": "In Progress"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json()["data"] == {
        "id": column_id,
        "name": "In Progress",
        "is_done": False,
    }

    with app.app_context():
        assert db.session.get(Column, column.id).name == "In Progress"


def test_update_column_can_change_is_done(client, app):
    with app.app_context():
        user = create_user("update-done-column@example.com")
        board = create_board_for_user(user.id)
        column = create_column_for_board(board.id)
        column_id = str(column.id)
        user_id = user.id

    response = client.patch(
        f"/api/columns/{column_id}",
        json={"is_done": True},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["is_done"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": "   "},
        {"name": "Valid", "board_id": 123},
        {"is_done": "yes"},
    ],
)
def test_update_column_rejects_invalid_payload(client, app, payload):
    with app.app_context():
        user = create_user("invalid-update-column@example.com")
        board = create_board_for_user(user.id)
        column = create_column_for_board(board.id)
        column_id = str(column.id)
        user_id = user.id

    response = client.patch(
        f"/api/columns/{column_id}",
        json=payload,
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert "error" in response.get_json()


def test_update_column_returns_404_when_missing(client, app):
    with app.app_context():
        user = create_user("missing-update-column@example.com")
        user_id = user.id

    response = client.patch(
        "/api/columns/00000000-0000-0000-0000-000000000001",
        json={"name": "Updated"},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Column not found"}


def test_update_column_returns_403_for_non_member(client, app):
    with app.app_context():
        owner = create_user("update-owner@example.com")
        outsider = create_user("update-outsider@example.com")
        board = create_board_for_user(owner.id)
        column = create_column_for_board(board.id)
        column_id = str(column.id)
        outsider_id = outsider.id

    response = client.patch(
        f"/api/columns/{column_id}",
        json={"name": "Forbidden Update"},
        headers=auth_headers(app, outsider_id),
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


def test_delete_column_returns_200_for_board_administrator(client, app):
    with app.app_context():
        user = create_user("delete-admin-column@example.com")
        board = create_board_for_user(user.id, role="administrator")
        column = create_column_for_board(board.id)
        column_id = column.id
        column_id_text = str(column.id)
        user_id = user.id

    response = client.delete(
        f"/api/columns/{column_id_text}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Column deleted"}
    }

    with app.app_context():
        assert db.session.get(Column, column_id) is None


def test_delete_column_member_can_delete_empty_column_legacy(client, app):
    with app.app_context():
        user = create_user("delete-member-column@example.com")
        board = create_board_for_user(user.id, role="member")
        column = create_column_for_board(board.id)

        column_id = str(column.id)
        column_pk = column.id
        user_id = user.id

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Column deleted"}
    }

    with app.app_context():
        assert db.session.get(Column, column_pk) is None

def test_delete_column_returns_404_when_missing(client, app):
    with app.app_context():
        user = create_user("missing-delete-column@example.com")
        user_id = user.id

    response = client.delete(
        "/api/columns/00000000-0000-0000-0000-000000000001",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Column not found"}


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("post", "/api/boards/1/columns", {"name": "To Do"}),
        (
            "patch",
            "/api/columns/00000000-0000-0000-0000-000000000001",
            {"name": "Updated"},
        ),
        (
            "delete",
            "/api/columns/00000000-0000-0000-0000-000000000001",
            None,
        ),
    ],
)
def test_all_column_endpoints_require_jwt(client, method, path, payload):
    response = getattr(client, method)(path, json=payload)

    assert response.status_code == 401
    assert "error" in response.get_json()


def test_column_endpoints_reject_invalid_uuid_path(client):
    response = client.patch(
        "/api/columns/not-a-uuid",
        json={"name": "Updated"},
    )

    assert response.status_code == 404



# --------------------------------------------------
# T049: Column deletion authorization and cascade.
# --------------------------------------------------

def create_card_for_column(
    column_id,
    *,
    title="T049 test card",
    deleted=False,
):
    from datetime import datetime, timezone

    card = Card(
        column_id=column_id,
        title=title,
        order=1.0,
        created_by=None,
    )

    if deleted:
        card.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.session.add(card)
    db.session.flush()
    return card


def test_delete_column_member_can_delete_empty_column(client, app):
    with app.app_context():
        user = create_user("t049-member-empty@example.com")
        board = create_board_for_user(user.id, role="member")
        column = create_column_for_board(board.id)
        column_id = str(column.id)
        column_pk = column.id
        user_id = user.id

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Column deleted"}
    }

    with app.app_context():
        assert db.session.get(Column, column_pk) is None


def test_delete_column_member_cannot_delete_populated_column(
    client,
    app,
):
    with app.app_context():
        user = create_user("t049-member-active@example.com")
        board = create_board_for_user(user.id, role="member")
        column = create_column_for_board(board.id)
        card = create_card_for_column(column.id)

        column_id = str(column.id)

        column_pk = column.id
        card_id = card.id
        user_id = user.id

        db.session.commit()

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}

    with app.app_context():
        assert db.session.get(Column, column_pk) is not None
        assert db.session.get(Card, card_id) is not None


def test_delete_column_member_cannot_delete_soft_deleted_card(
    client,
    app,
):
    with app.app_context():
        user = create_user("t049-member-soft-deleted@example.com")
        board = create_board_for_user(user.id, role="member")
        column = create_column_for_board(board.id)

        card = create_card_for_column(
            column.id,
            deleted=True,
        )

        column_id = str(column.id)

        column_pk = column.id
        card_id = card.id
        user_id = user.id

        db.session.commit()

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}

    with app.app_context():
        retained_card = db.session.get(Card, card_id)
        assert retained_card is not None
        assert retained_card.deleted_at is not None


def test_delete_column_admin_cascades_cards_and_preserves_notification(
    client,
    app,
):
    with app.app_context():
        user = create_user("t049-admin-cascade@example.com")
        board = create_board_for_user(user.id, role="administrator")
        column = create_column_for_board(board.id)

        card = create_card_for_column(
            column.id,
            title="Card for cascade",
        )
        card_id = card.id
        column_id = str(column.id)

        column_pk = column.id
        assignment = CardAssignment(
            card_id=card.id,
            user_id=user.id,
        )

        comment = Comment(
            card_id=card.id,
            user_id=user.id,
            body="T049 cascade test comment",
        )

        notification = Notification(
            recipient_id=user.id,
            actor_id=user.id,
            card_id=card.id,
            event_type="comment_added",
            is_read=False,
        )

        db.session.add_all([
            assignment,
            comment,
            notification,
        ])
        db.session.commit()

        assignment_id = assignment.id
        comment_id = comment.id
        notification_id = notification.id
        user_id = user.id

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Column deleted"}
    }

    with app.app_context():
        assert db.session.get(Column, column_pk) is None
        assert db.session.get(Card, card_id) is None
        assert db.session.get(CardAssignment, assignment_id) is None
        assert db.session.get(Comment, comment_id) is None

        retained_notification = db.session.get(
            Notification,
            notification_id,
        )

        assert retained_notification is not None
        assert retained_notification.card_id is None


def test_delete_column_non_member_is_forbidden(client, app):
    with app.app_context():
        owner = create_user("t049-owner@example.com")
        outsider = create_user("t049-outsider@example.com")

        board = create_board_for_user(
            owner.id,
            role="administrator",
        )
        column = create_column_for_board(board.id)

        column_id = str(column.id)

        column_pk = column.id
        outsider_id = outsider.id

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, outsider_id),
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


def test_delete_column_member_with_populated_column_does_not_delete_data(
    client,
    app,
):
    with app.app_context():
        user = create_user("t049-member-preserve@example.com")
        board = create_board_for_user(user.id, role="member")
        column = create_column_for_board(board.id)
        card = create_card_for_column(column.id)

        column_id = str(column.id)

        column_pk = column.id
        card_id = card.id
        user_id = user.id

        db.session.commit()

    response = client.delete(
        f"/api/columns/{column_id}",
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 403

    with app.app_context():
        assert db.session.get(Column, column_pk) is not None
        assert db.session.get(Card, card_id) is not None


# T051: Column reorder endpoint tests.
def test_reorder_columns_persists_full_list_order(client, app):
    with app.app_context():
        user = create_user("t051-reorder-success@example.com")
        board = create_board_for_user(user.id)
        first = create_column_for_board(board.id, name="To Do", order=1.0)
        second = create_column_for_board(board.id, name="Doing", order=2.0)
        third = create_column_for_board(board.id, name="Done", order=3.0)

        board_id = board.id
        user_id = user.id
        ordered_ids = [str(third.id), str(first.id), str(second.id)]

    response = client.patch(
        f"/api/boards/{board_id}/columns/reorder",
        json={"ordered_ids": ordered_ids},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"message": "Columns reordered"}
    }

    with app.app_context():
        db.session.expire_all()
        persisted = (
            db.session.query(Column)
            .filter(Column.board_id == board_id)
            .order_by(Column.order.asc())
            .all()
        )

        assert [str(column.id) for column in persisted] == ordered_ids
        assert [column.order for column in persisted] == [1.0, 2.0, 3.0]


def test_reorder_columns_allows_board_member(client, app):
    with app.app_context():
        owner = create_user("t051-reorder-owner@example.com")
        member = create_user("t051-reorder-member@example.com")
        board = create_board_for_user(owner.id)
        board.memberships.append(
            BoardMembership(user_id=member.id, role="member")
        )
        db.session.commit()

        first = create_column_for_board(board.id, name="First", order=1.0)
        second = create_column_for_board(board.id, name="Second", order=2.0)

        board_id = board.id
        member_id = member.id
        ordered_ids = [str(second.id), str(first.id)]

    response = client.patch(
        f"/api/boards/{board_id}/columns/reorder",
        json={"ordered_ids": ordered_ids},
        headers=auth_headers(app, member_id),
    )

    assert response.status_code == 200


def test_reorder_columns_rejects_invalid_payloads(client, app):
    with app.app_context():
        user = create_user("t051-reorder-invalid@example.com")
        board = create_board_for_user(user.id)
        first = create_column_for_board(board.id, name="First", order=1.0)
        second = create_column_for_board(board.id, name="Second", order=2.0)

        board_id = board.id
        user_id = user.id
        first_id = str(first.id)
        second_id = str(second.id)

    invalid_payloads = [
        {},
        {"ordered_ids": []},
        {"ordered_ids": [first_id]},
        {"ordered_ids": [first_id, first_id]},
        {"ordered_ids": [first_id, "not-a-uuid"]},
        {"ordered_ids": [first_id, second_id], "extra": True},
    ]

    for payload in invalid_payloads:
        response = client.patch(
            f"/api/boards/{board_id}/columns/reorder",
            json=payload,
            headers=auth_headers(app, user_id),
        )

        assert response.status_code == 422
        assert response.get_json() == {"error": "Invalid column IDs"}

    with app.app_context():
        db.session.expire_all()
        columns = (
            db.session.query(Column)
            .filter(Column.board_id == board_id)
            .order_by(Column.order.asc())
            .all()
        )
        assert [str(column.id) for column in columns] == [first_id, second_id]
        assert [column.order for column in columns] == [1.0, 2.0]


def test_reorder_columns_rejects_column_from_another_board(client, app):
    with app.app_context():
        user = create_user("t051-reorder-foreign@example.com")
        board = create_board_for_user(user.id, name="Target Board")
        other_board = create_board_for_user(
            user.id,
            name="Other Board",
        )

        first = create_column_for_board(board.id, name="First", order=1.0)
        foreign = create_column_for_board(
            other_board.id,
            name="Foreign",
            order=1.0,
        )

        board_id = board.id
        user_id = user.id
        first_id = str(first.id)
        foreign_id = str(foreign.id)

    response = client.patch(
        f"/api/boards/{board_id}/columns/reorder",
        json={"ordered_ids": [first_id, foreign_id]},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 422
    assert response.get_json() == {"error": "Invalid column IDs"}


def test_reorder_columns_returns_403_for_non_member(client, app):
    with app.app_context():
        owner = create_user("t051-reorder-owner-403@example.com")
        outsider = create_user("t051-reorder-outsider@example.com")
        board = create_board_for_user(owner.id)
        first = create_column_for_board(board.id, order=1.0)

        board_id = board.id
        outsider_id = outsider.id
        ordered_ids = [str(first.id)]

    response = client.patch(
        f"/api/boards/{board_id}/columns/reorder",
        json={"ordered_ids": ordered_ids},
        headers=auth_headers(app, outsider_id),
    )

    assert response.status_code == 403
    assert response.get_json() == {"error": "Forbidden"}


def test_reorder_columns_returns_404_when_board_missing(client, app):
    with app.app_context():
        user = create_user("t051-reorder-missing@example.com")
        user_id = user.id

    response = client.patch(
        "/api/boards/99999/columns/reorder",
        json={"ordered_ids": ["00000000-0000-0000-0000-000000000001"]},
        headers=auth_headers(app, user_id),
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "Board not found"}


def test_reorder_columns_requires_jwt(client):
    response = client.patch(
        "/api/boards/1/columns/reorder",
        json={"ordered_ids": ["00000000-0000-0000-0000-000000000001"]},
    )

    assert response.status_code == 401
