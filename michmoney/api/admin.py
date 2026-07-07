"""Admin API endpoints."""

import functools

import flask

import michmoney
from michmoney.api.api_exceptions import InvalidUsage
from michmoney.utils import eastern_to_utc, format_eastern


def check_admin_priv(api_key: str | None) -> bool:
    """Return true if the API key belongs to an admin."""
    if api_key is None:
        return False
    connection = michmoney.model.get_db()
    username_result = connection.execute("SELECT * FROM tokens WHERE token = ?", (api_key,)).fetchone()
    if username_result is None:
        return False
    username = username_result["owner"]
    is_admin = connection.execute("SELECT username FROM admins WHERE username = ?", (username,)).fetchone()
    return is_admin is not None


def require_admin(view):
    """Fail closed: reject the request unless it carries a valid admin API key."""

    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not check_admin_priv(flask.request.headers.get("Authorization")):
            raise InvalidUsage("Forbidden.", status_code=403)
        return view(*args, **kwargs)

    return wrapped


def _require_json_username() -> str:
    """Parse the request body as JSON and return its 'username' field."""
    input_json = flask.request.get_json(silent=True)
    if not isinstance(input_json, dict):
        raise InvalidUsage("Parse Error. Unable to parse request as JSON.")
    if "username" not in input_json:
        raise InvalidUsage("Parse Error. Username required.")
    if not isinstance(input_json["username"], str):
        raise InvalidUsage("Parse Error. Username must be a string.")
    return input_json["username"]


@michmoney.app.route("/api/admin/add/", methods=["POST"])
@require_admin
def add_admin():
    """Add user to admin list."""
    username = _require_json_username()
    connection = michmoney.model.get_db()
    cur = connection.execute("SELECT * FROM users WHERE username = ?", (username,))
    if cur.fetchone() is None:
        raise InvalidUsage("Username does not exist. User must be registered.")
    cur = connection.execute("SELECT * FROM admins WHERE username = ?", (username,))
    if cur.fetchone() is not None:
        raise InvalidUsage("User is already an admin.")
    connection.execute("INSERT INTO admins (username) VALUES (?)", (username,))
    return flask.jsonify({"success": f"User {username} added to admin list."})


@michmoney.app.route("/api/admin/remove/", methods=["POST"])
@require_admin
def remove_admin():
    """Remove user from admin list."""
    username = _require_json_username()
    connection = michmoney.model.get_db()
    cur = connection.execute("SELECT * FROM admins WHERE username = ?", (username,))
    if cur.fetchone() is None:
        raise InvalidUsage("User is not an admin.")
    connection.execute("DELETE FROM admins WHERE username = ?", (username,))
    return flask.jsonify({"success": f"User {username} removed from admin list."})


@michmoney.app.route("/api/db/dump/", methods=["GET", "POST"])
@require_admin
def db_dump():
    """Dump non-sensitive database contents. Requires admin privileges.

    Password hashes and raw token values are intentionally never returned.
    """
    conn = michmoney.model.get_db()
    cur = conn.cursor()
    cur.execute("SELECT username, email, created FROM users")
    users = cur.fetchall()
    cur.execute("SELECT owner, expires, uses FROM tokens")
    tokens = cur.fetchall()
    cur.execute("SELECT * FROM admins")
    admins = cur.fetchall()
    output_json = {"users": users, "tokens": tokens, "admins": []}
    for user in admins:
        output_json["admins"].append(user["username"])
    return flask.jsonify(output_json)


@michmoney.app.route("/api/db/status/", methods=["POST"])
@require_admin
def db_test():
    """Test database in route. Requires admin privileges."""
    conn = michmoney.model.get_db()
    try:
        conn.cursor()
        status = True
    except Exception:
        status = False
    return flask.jsonify({"status": ("available" if status else "unavailable")})


@michmoney.app.route("/api/admin/user-info", methods=["POST"])
@require_admin
def user_info():
    """Get user info."""
    username = _require_json_username()
    connection = michmoney.model.get_db()
    cur = connection.execute(
        "SELECT username, email, created FROM users WHERE username = ?",
        (username,),
    )
    account = cur.fetchone()
    if account is None:
        raise InvalidUsage("Username does not exist.", status_code=404)
    cur = connection.execute("SELECT * FROM tokens WHERE owner = ?", (username,))
    tokens = cur.fetchone()
    result = {
        "username": account["username"],
        "email": account["email"],
        "account_created": format_eastern(account["created"]),
        "access_expires": format_eastern(tokens["expires"]) if tokens else None,
        "optimizations_remaining": tokens["uses"] if tokens else None,
        "api_key": tokens["token"] if tokens else None,
        "admin": connection.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone() is not None,
    }
    return flask.jsonify(result)


@michmoney.app.route("/api/admin/update-user/", methods=["POST"])
@require_admin
def update_user():
    """Update a user's information."""
    input_json = flask.request.get_json(silent=True)
    if not isinstance(input_json, dict):
        raise InvalidUsage("Parse Error. Unable to parse request as JSON.")
    if "username" not in input_json:
        raise InvalidUsage("Parse Error. Username required.")
    if not isinstance(input_json["username"], str):
        raise InvalidUsage("Parse Error. Username must be a string.")
    username = input_json["username"]
    connection = michmoney.model.get_db()
    if "uses" in input_json:
        if not isinstance(input_json["uses"], int):
            raise InvalidUsage("Parse Error. Uses must be an integer.")
        uses = input_json["uses"]
        if uses < 0:
            raise InvalidUsage("Parse Error. Uses must be greater than or equal to 0.")
        connection.execute("UPDATE tokens SET uses = ? WHERE owner = ?", (uses, username))
    if "expires" in input_json:
        if not isinstance(input_json["expires"], str):
            raise InvalidUsage("Parse Error. Expiration must be a string.")
        try:
            expires_utc = eastern_to_utc(input_json["expires"])
        except ValueError as exc:
            raise InvalidUsage("Parse Error. Expiration must be in the format YYYY-MM-DD HH:MM:SS.") from exc
        connection.execute("UPDATE tokens SET expires = ? WHERE owner = ?", (expires_utc, username))
    if "email" in input_json:
        if not isinstance(input_json["email"], str):
            raise InvalidUsage("Parse Error. Email must be a string.")
        if michmoney.api.auth.check_email_exists(input_json["email"]):
            raise InvalidUsage("Email already exists.")
        connection.execute("UPDATE users SET email = ? WHERE username = ?", (input_json["email"], username))
    return flask.jsonify({"success": f"User {username} updated."})


@michmoney.app.route("/api/admin/delete-user/", methods=["POST"])
@require_admin
def delete_user():
    """Delete a user."""
    username = _require_json_username()
    if not michmoney.api.auth.check_user_exists(username):
        raise InvalidUsage("Username does not exist.")
    connection = michmoney.model.get_db()
    connection.execute("DELETE FROM users WHERE username = ?", (username,))
    return flask.jsonify({"success": f"User {username} deleted."})
