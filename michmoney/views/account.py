"""Routes for the account page."""

import flask
from flask import render_template

import michmoney
from michmoney.utils import format_eastern
from michmoney.views.accounts import login_required


@michmoney.app.route("/account/", methods=["GET"])
@login_required
def show_account():
    """Display /account route."""
    connection = michmoney.model.get_db()
    cur = connection.execute(
        "SELECT username, email, created FROM users WHERE username = ?",
        (flask.session["username"],),
    )
    account = cur.fetchone()
    if account is None:
        # Stale session referencing a deleted user.
        flask.session.pop("username", None)
        return flask.redirect(flask.url_for("show_login"))

    cur = connection.execute("SELECT * FROM tokens WHERE owner = ?", (flask.session["username"],))
    tokens = cur.fetchone()

    context = {
        "user": {
            "is_authenticated": True,
            "username": account["username"],
        },
        "email": account["email"],
        "created": format_eastern(account["created"]),
        "expiration_date": format_eastern(tokens["expires"]) if tokens else "N/A",
    }

    return render_template("account.html", **context)
