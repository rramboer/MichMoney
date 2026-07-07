"""Tests for the /api/account endpoint."""

from tests.conftest import USER_TOKEN


def test_account_info_with_valid_key(client):
    response = client.post("/api/account", json={"username": "bob"}, headers={"Authorization": USER_TOKEN})
    assert response.status_code == 200
    info = response.get_json()
    assert info["username"] == "bob"
    assert info["email"] == "bob@example.com"
    assert info["api_key"] == USER_TOKEN
    assert info["optimizations_remaining"] == 5
    assert info["account_created"].endswith("ET")


def test_account_info_missing_key(client):
    response = client.post("/api/account", json={"username": "bob"})
    assert response.status_code == 403


def test_account_info_wrong_key(client):
    response = client.post("/api/account", json={"username": "bob"}, headers={"Authorization": "bogus"})
    assert response.status_code == 403


def test_account_info_unknown_username_is_uniform_403(client):
    # Unknown usernames must not be distinguishable from a bad key.
    response = client.post("/api/account", json={"username": "ghost"}, headers={"Authorization": "bogus"})
    assert response.status_code == 403
    response2 = client.post("/api/account", json={"username": "ghost"}, headers={"Authorization": USER_TOKEN})
    assert response2.status_code == 403
    assert response.get_json() == response2.get_json()


def test_account_info_malformed_json(client):
    response = client.post(
        "/api/account", data="not json", content_type="application/json", headers={"Authorization": USER_TOKEN}
    )
    assert response.status_code == 400


def test_account_info_non_ascii_key_is_403_not_500(client):
    # A non-ASCII Authorization header must be rejected cleanly, not crash the
    # constant-time compare with a TypeError (which would surface as a 500).
    response = client.post("/api/account", json={"username": "bob"}, headers={"Authorization": "café-clé"})
    assert response.status_code == 403
