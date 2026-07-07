"""Accounts pages and helper functions."""

import functools

import flask

import michmoney
from michmoney.api.auth import (
    Tier,
    check_email_exists,
    check_user_exists,
    check_user_password,
    generate_api_key,
    hash_password,
)
from michmoney.utils import validate_csrf

MAX_USERNAME_LENGTH = 20  # matches VARCHAR(20) in sql/schema.sql
MAX_EMAIL_LENGTH = 256
MIN_PASSWORD_LENGTH = 8


def is_logged_in() -> bool:
    """Check if session contains username."""
    return "username" in flask.session


def login_required(view):
    """Redirect anonymous visitors to the login page."""

    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not is_logged_in():
            return flask.redirect(flask.url_for("show_login"))
        return view(*args, **kwargs)

    return wrapped


@michmoney.app.route("/accounts/register/", methods=["POST"])
def accounts_create():
    """Create a new user account."""
    validate_csrf()
    connection = michmoney.model.get_db()
    username = (flask.request.form.get("username") or "").strip()
    email = (flask.request.form.get("email") or "").strip()
    password = flask.request.form.get("password") or ""
    if not username or not email or not password:
        flask.flash("All fields are required.")
        return flask.redirect(flask.url_for("show_register"))
    if len(username) > MAX_USERNAME_LENGTH:
        flask.flash(f"Username must be at most {MAX_USERNAME_LENGTH} characters.")
        return flask.redirect(flask.url_for("show_register"))
    if len(email) > MAX_EMAIL_LENGTH or "@" not in email:
        flask.flash("Please enter a valid email address.")
        return flask.redirect(flask.url_for("show_register"))
    if len(password) < MIN_PASSWORD_LENGTH:
        flask.flash(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        return flask.redirect(flask.url_for("show_register"))
    if check_user_exists(username):
        flask.flash("Username already exists.")
        return flask.redirect(flask.url_for("show_register"))
    if check_email_exists(email):
        flask.flash("Email already exists.")
        return flask.redirect(flask.url_for("show_register"))
    connection.execute(
        "INSERT INTO users (username, email, password, created) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
        (username, email, hash_password(password)),
    )
    generate_api_key(username, Tier.Free)
    flask.session["username"] = username
    return flask.redirect(flask.url_for("show_landing"))


@michmoney.app.route("/accounts/login/", methods=["POST"])
def login():
    """Login a user."""
    if is_logged_in() is True:
        return flask.redirect(flask.url_for("show_landing"))
    validate_csrf()
    user = (flask.request.form.get("username") or "").strip()
    pwd = flask.request.form.get("password") or ""
    if not user or not pwd:
        flask.flash("Username and password are required.")
        return flask.redirect(flask.url_for("show_login"))
    if not check_user_exists(user) or not check_user_password(user, pwd):
        flask.flash("Incorrect username or password.")
        return flask.redirect(flask.url_for("show_login"))
    flask.session["username"] = user
    return flask.redirect(flask.url_for("show_landing"))


@michmoney.app.route("/accounts/logout/", methods=["POST"])
def logout():
    """Logout a user."""
    validate_csrf()
    flask.session.pop("username", None)
    return flask.redirect(flask.url_for("show_landing"))


@michmoney.app.route("/accounts/delete/", methods=["POST"])
@login_required
def accounts_delete():
    """Delete a user account."""
    validate_csrf()
    username = flask.session.pop("username")
    connection = michmoney.model.get_db()
    connection.execute("DELETE FROM users WHERE username = ?", (username,))
    return flask.redirect(flask.url_for("show_landing"))
