"""Shared pytest fixtures: a fresh temp database per test and Flask test clients."""

import pathlib
import sqlite3

import pytest

import michmoney
from michmoney.api.auth import hash_password

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA_SQL = (REPO_ROOT / "sql" / "schema.sql").read_text()

# bcrypt is intentionally slow, so hash the shared test password only once.
TEST_PASSWORD = "correct-horse-battery"
TEST_PASSWORD_HASH = hash_password(TEST_PASSWORD)

ADMIN_TOKEN = "test-admin-token"
USER_TOKEN = "test-user-token"
EXPIRED_TOKEN = "test-expired-token"

SEED_SQL = f"""
PRAGMA foreign_keys = ON;
INSERT INTO users (username, password, email, created) VALUES
('alice', '{TEST_PASSWORD_HASH}', 'alice@example.com', '2024-01-01 12:00:00'),
('bob', '{TEST_PASSWORD_HASH}', 'bob@example.com', '2024-01-01 12:00:00'),
('carol', '{TEST_PASSWORD_HASH}', 'carol@example.com', '2024-01-01 12:00:00');
INSERT INTO tokens (owner, token, expires, uses) VALUES
('alice', '{ADMIN_TOKEN}', datetime('now', '+7 days'), 100),
('bob', '{USER_TOKEN}', datetime('now', '+7 days'), 5),
('carol', '{EXPIRED_TOKEN}', datetime('now', '-1 day'), 5);
INSERT INTO admins (username) VALUES ('alice');
"""


@pytest.fixture
def app(tmp_path):
    """The michmoney app configured against a fresh seeded temp database."""
    db_path = tmp_path / "test.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.executescript(SCHEMA_SQL)
    connection.executescript(SEED_SQL)
    connection.commit()
    connection.close()
    michmoney.app.config.update(TESTING=True, DATABASE_FILENAME=db_path)
    return michmoney.app


@pytest.fixture
def client(app):
    """Anonymous test client."""
    return app.test_client()


@pytest.fixture
def logged_in_client(app):
    """Test client with an authenticated session for 'bob'."""
    test_client = app.test_client()
    with test_client.session_transaction() as session:
        session["username"] = "bob"
    return test_client


def get_csrf_token(test_client, path="/login/"):
    """Fetch a page to establish a session and return its CSRF token."""
    test_client.get(path)
    with test_client.session_transaction() as session:
        return session["csrf_token"]


def query_db(app, sql, params=()):
    """Run a read-only query directly against the test database."""
    connection = sqlite3.connect(app.config["DATABASE_FILENAME"])
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(sql, params).fetchall()
    finally:
        connection.close()
