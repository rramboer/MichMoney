"""Smoke tests: every page responds without a server error."""

import pytest


@pytest.mark.parametrize("path", ["/", "/login/", "/register/"])
def test_public_pages_render(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/account/", "/forex/", "/earnings-analyzer/"])
def test_protected_pages_redirect_anonymous_to_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login/")


@pytest.mark.parametrize("path", ["/", "/account/", "/forex/", "/earnings-analyzer/"])
def test_protected_pages_render_when_logged_in(logged_in_client, path):
    assert logged_in_client.get(path).status_code == 200


def test_account_page_shows_user_details(logged_in_client):
    response = logged_in_client.get("/account/")
    body = response.get_data(as_text=True)
    assert "bob" in body
    assert "bob@example.com" in body
    assert "ET" in body  # formatted Eastern timestamps


def test_api_index_lists_public_endpoints(client):
    response = client.post("/api/")
    assert response.status_code == 200
    assert "/api/account/" in response.get_json()
    assert "/api/db/dump/" not in response.get_json()
