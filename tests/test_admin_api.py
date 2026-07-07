"""Admin API endpoints must fail closed without a valid admin token."""

import pytest

from tests.conftest import ADMIN_TOKEN, USER_TOKEN

ADMIN_ENDPOINTS = [
    ("/api/admin/add/", "POST"),
    ("/api/admin/remove/", "POST"),
    ("/api/db/dump/", "GET"),
    ("/api/db/status/", "POST"),
    ("/api/admin/user-info", "POST"),
    ("/api/admin/update-user/", "POST"),
    ("/api/admin/delete-user/", "POST"),
]


@pytest.mark.parametrize(("path", "method"), ADMIN_ENDPOINTS)
def test_admin_endpoints_reject_missing_token(client, path, method):
    response = client.open(path, method=method, json={"username": "bob"})
    assert response.status_code == 403


@pytest.mark.parametrize(("path", "method"), ADMIN_ENDPOINTS)
def test_admin_endpoints_reject_non_admin_token(client, path, method):
    response = client.open(path, method=method, json={"username": "bob"}, headers={"Authorization": USER_TOKEN})
    assert response.status_code == 403


@pytest.mark.parametrize(("path", "method"), ADMIN_ENDPOINTS)
def test_admin_endpoints_reject_invalid_token(client, path, method):
    response = client.open(path, method=method, json={"username": "bob"}, headers={"Authorization": "bogus"})
    assert response.status_code == 403


def admin_post(client, path, payload):
    return client.post(path, json=payload, headers={"Authorization": ADMIN_TOKEN})


def test_db_status(client):
    response = admin_post(client, "/api/db/status/", {})
    assert response.status_code == 200
    assert response.get_json() == {"status": "available"}


def test_db_dump_redacts_secrets(client):
    response = client.get("/api/db/dump/", headers={"Authorization": ADMIN_TOKEN})
    assert response.status_code == 200
    dump = response.get_json()
    assert {"alice", "bob", "carol"} == {u["username"] for u in dump["users"]}
    assert all("password" not in user for user in dump["users"])
    assert all("token" not in token_row for token_row in dump["tokens"])
    assert dump["admins"] == ["alice"]


def test_add_and_remove_admin_roundtrip(client):
    # Regression: these endpoints used to declare a phantom `username`
    # parameter and 500 on every request.
    response = admin_post(client, "/api/admin/add/", {"username": "bob"})
    assert response.status_code == 200

    response = client.get("/api/db/dump/", headers={"Authorization": ADMIN_TOKEN})
    assert sorted(response.get_json()["admins"]) == ["alice", "bob"]

    response = admin_post(client, "/api/admin/remove/", {"username": "bob"})
    assert response.status_code == 200

    response = admin_post(client, "/api/admin/add/", {"username": "ghost"})
    assert response.status_code == 400


def test_user_info(client):
    response = admin_post(client, "/api/admin/user-info", {"username": "bob"})
    assert response.status_code == 200
    info = response.get_json()
    assert info["username"] == "bob"
    assert info["email"] == "bob@example.com"
    assert info["admin"] is False
    assert info["optimizations_remaining"] == 5


def test_user_info_unknown_user_is_404_not_500(client):
    response = admin_post(client, "/api/admin/user-info", {"username": "ghost"})
    assert response.status_code == 404


def test_update_user_uses(client):
    response = admin_post(client, "/api/admin/update-user/", {"username": "bob", "uses": 42})
    assert response.status_code == 200
    info = admin_post(client, "/api/admin/user-info", {"username": "bob"}).get_json()
    assert info["optimizations_remaining"] == 42


def test_delete_user(client):
    response = admin_post(client, "/api/admin/delete-user/", {"username": "bob"})
    assert response.status_code == 200
    response = admin_post(client, "/api/admin/user-info", {"username": "bob"})
    assert response.status_code == 404


def test_malformed_json_is_400_not_500(client):
    response = client.post(
        "/api/admin/user-info",
        data="null",
        content_type="application/json",
        headers={"Authorization": ADMIN_TOKEN},
    )
    assert response.status_code == 400


def test_api_index_lists_admin_endpoints_for_admins(client):
    response = client.post("/api/", headers={"Authorization": ADMIN_TOKEN})
    assert "/api/db/dump/" in response.get_json()
