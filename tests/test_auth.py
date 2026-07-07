"""Tests for registration, login, logout, and account deletion."""

from tests.conftest import TEST_PASSWORD, get_csrf_token, query_db


def register(client, csrf, username="newuser", email="newuser@example.com", password="a-strong-password"):
    return client.post(
        "/accounts/register/",
        data={"username": username, "email": email, "password": password, "csrf_token": csrf},
    )


def test_register_creates_user_and_token(app, client):
    csrf = get_csrf_token(client, "/register/")
    response = register(client, csrf)
    assert response.status_code == 302
    users = query_db(app, "SELECT * FROM users WHERE username = 'newuser'")
    assert len(users) == 1
    assert users[0]["password"] != "a-strong-password"  # stored hashed
    tokens = query_db(app, "SELECT * FROM tokens WHERE owner = 'newuser'")
    assert len(tokens) == 1
    with client.session_transaction() as session:
        assert session["username"] == "newuser"


def test_register_rejects_missing_csrf(app, client):
    response = client.post(
        "/accounts/register/",
        data={"username": "newuser", "email": "newuser@example.com", "password": "a-strong-password"},
    )
    assert response.status_code == 400
    assert not query_db(app, "SELECT * FROM users WHERE username = 'newuser'")


def test_register_rejects_non_ascii_csrf_cleanly(app, client):
    # A non-ASCII csrf_token must give a clean 400, not a 500 from the
    # constant-time compare raising TypeError on non-ASCII str.
    get_csrf_token(client, "/register/")
    response = client.post(
        "/accounts/register/",
        data={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "a-strong-password",
            "csrf_token": "café-jeton",
        },
    )
    assert response.status_code == 400
    assert not query_db(app, "SELECT * FROM users WHERE username = 'newuser'")


def test_register_rejects_duplicate_username(app, client):
    csrf = get_csrf_token(client, "/register/")
    response = register(client, csrf, username="bob", email="other@example.com")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/register/")
    assert len(query_db(app, "SELECT * FROM users WHERE username = 'bob'")) == 1


def test_register_rejects_blank_and_short_fields(app, client):
    csrf = get_csrf_token(client, "/register/")
    for data in (
        {"username": "   ", "email": "x@example.com", "password": "a-strong-password"},
        {"username": "x", "email": "not-an-email", "password": "a-strong-password"},
        {"username": "x", "email": "x@example.com", "password": "short"},
        {"username": "x" * 21, "email": "x@example.com", "password": "a-strong-password"},
    ):
        response = client.post("/accounts/register/", data={**data, "csrf_token": csrf})
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/register/")
    assert not query_db(app, "SELECT * FROM users WHERE username IN ('x', '   ')")


def test_login_success(client):
    csrf = get_csrf_token(client)
    response = client.post(
        "/accounts/login/",
        data={"username": "bob", "password": TEST_PASSWORD, "csrf_token": csrf},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    with client.session_transaction() as session:
        assert session["username"] == "bob"


def test_login_wrong_password(client):
    csrf = get_csrf_token(client)
    response = client.post(
        "/accounts/login/",
        data={"username": "bob", "password": "wrong-password", "csrf_token": csrf},
    )
    assert response.headers["Location"].endswith("/login/")
    with client.session_transaction() as session:
        assert "username" not in session


def test_logout(logged_in_client):
    csrf = get_csrf_token(logged_in_client, "/")
    response = logged_in_client.post("/accounts/logout/", data={"csrf_token": csrf})
    assert response.status_code == 302
    with logged_in_client.session_transaction() as session:
        assert "username" not in session


def test_logout_not_allowed_via_get(client):
    assert client.get("/accounts/logout/").status_code == 405


def test_logout_when_anonymous_does_not_crash(client):
    csrf = get_csrf_token(client)
    response = client.post("/accounts/logout/", data={"csrf_token": csrf})
    assert response.status_code == 302


def test_delete_account(app, logged_in_client):
    csrf = get_csrf_token(logged_in_client, "/")
    response = logged_in_client.post("/accounts/delete/", data={"csrf_token": csrf})
    assert response.status_code == 302
    assert not query_db(app, "SELECT * FROM users WHERE username = 'bob'")
    # Token rows cascade with the user.
    assert not query_db(app, "SELECT * FROM tokens WHERE owner = 'bob'")


def test_delete_account_requires_login_and_post(app, client):
    assert client.get("/accounts/delete/").status_code == 405
    response = client.post("/accounts/delete/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login/")
    assert query_db(app, "SELECT * FROM users WHERE username = 'bob'")


def test_delete_account_requires_csrf(app, logged_in_client):
    response = logged_in_client.post("/accounts/delete/", data={})
    assert response.status_code == 400
    assert query_db(app, "SELECT * FROM users WHERE username = 'bob'")
