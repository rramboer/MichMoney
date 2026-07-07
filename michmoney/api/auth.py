"""Authentication functions for the API."""

import hmac
import secrets

import bcrypt
import flask

import michmoney
from michmoney.api.api_exceptions import InvalidUsage
from michmoney.utils import format_eastern


class Tier:
    """Access tiers for API tokens."""

    class Free:
        """Free trial."""

        price = 0
        uses = 10
        expiration = "+7 days"

    class Plus:
        """Plus tier."""

        price = 5
        uses = 150
        expiration = "+90 days"

    class Premium:
        """Premium tier."""

        price = 15
        uses = 800
        expiration = "+365 days"

    class Lifetime:
        """Lifetime tier."""

        price = 100
        uses = 1000000000
        expiration = "+100 years"

    class Developer:
        """Developer tier."""

        price = 0
        uses = 1000000000
        expiration = "+100 years"


@michmoney.app.route("/api/account", methods=["POST"])
def api_account_info():
    """Return credentials information."""
    api_key = flask.request.headers.get("Authorization")

    # Check the API key before looking at the requested username so that
    # unauthenticated callers cannot probe which accounts exist.
    if api_key is None:
        raise InvalidUsage("Authorization Error. Missing API key.", status_code=403)

    input_json = flask.request.get_json(silent=True)
    if not isinstance(input_json, dict):
        raise InvalidUsage("Parse Error. Unable to parse request as JSON.")
    if "username" not in input_json:
        raise InvalidUsage("Parse Error. Username required.")
    if not isinstance(input_json["username"], str):
        raise InvalidUsage("Parse Error. Username must be a string.")
    username = input_json["username"]

    connection = michmoney.model.get_db()
    cur = connection.execute("SELECT * FROM users WHERE username = ?", (username,))
    result_users = cur.fetchone()
    cur = connection.execute("SELECT * FROM tokens WHERE owner = ?", (username,))
    result_tokens = cur.fetchone()

    # Uniform 403 for unknown username, missing token row, or key mismatch to
    # avoid confirming account existence to unauthorized callers.  Compare as
    # bytes: hmac.compare_digest raises TypeError on a non-ASCII str (e.g. a
    # non-ASCII Authorization header), which would leak as a 500 rather than 403.
    if (
        result_users is None
        or result_tokens is None
        or not hmac.compare_digest(result_tokens["token"].encode(), api_key.encode())
    ):
        raise InvalidUsage("Authorization Error. Invalid API key.", status_code=403)

    output_json = {
        "username": result_users["username"],
        "email": result_users["email"],
        "account_created": format_eastern(result_users["created"]),
        "access_expires": format_eastern(result_tokens["expires"]),
        "optimizations_remaining": result_tokens["uses"],
        "api_key": api_key,
    }

    return flask.jsonify(output_json)


def generate_api_key(owner: str, tier: type[Tier.Free]) -> str:
    """Generate a new API key and add it to the database."""
    api_key = secrets.token_urlsafe(16)
    connection = michmoney.model.get_db()
    connection.execute(
        "INSERT INTO tokens (owner, token, expires, uses) VALUES (?, ?, (datetime('now', ?)), ?)",
        (owner, api_key, tier.expiration, tier.uses),
    )
    return api_key


def check_api_key(charge: bool = True) -> bool:
    """Check that the request's API key is valid; raise InvalidUsage otherwise.

    When ``charge`` is true, one use is consumed atomically so concurrent
    requests cannot both spend the same remaining use.
    """
    api_key = flask.request.headers.get("Authorization")
    if api_key is None:
        raise InvalidUsage("No API key provided.", status_code=401)
    connection = michmoney.model.get_db()

    # Check if API key exists
    cur = connection.execute("SELECT * FROM tokens WHERE token = ?", (api_key,))
    result = cur.fetchone()
    if result is None:
        raise InvalidUsage("Authorization Error. Invalid API key.", status_code=403)

    # Check if API key has expired
    expiration_time = result["expires"]
    cur = connection.execute("SELECT datetime('now') AS now")
    current_time = cur.fetchone()["now"]
    if current_time > expiration_time:
        raise InvalidUsage("Authorization Error. API key has expired.", status_code=403)

    # Check if API key has been used too many times
    if result["uses"] == 0:
        raise InvalidUsage("Authorization Error. API key has run out of uses. ", status_code=403)

    if charge:
        charge_api_key(api_key)
    return True


def charge_api_key(api_key: str) -> None:
    """Atomically consume one use from an API key."""
    connection = michmoney.model.get_db()
    cur = connection.execute(
        "UPDATE tokens SET uses = uses - 1 WHERE token = ? AND uses > 0",
        (api_key,),
    )
    if cur.rowcount == 0:
        raise InvalidUsage("Authorization Error. API key has run out of uses. ", status_code=403)


def hash_password(_password: str) -> str:
    """Hash a users password."""
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(_password.encode("utf-8"), salt)
    return hashed_password.decode("utf-8")


def check_user_password(username: str, password: str) -> bool:
    """Check if plaintext password matches password in database."""
    connection = michmoney.model.get_db()
    cur = connection.execute("SELECT password FROM users WHERE username = ?", (username,))
    result = cur.fetchone()
    if result is None:
        return False
    hashed_password = result["password"].encode("utf-8")
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password)


def check_user_exists(username: str) -> bool:
    """Return true if username exists."""
    connection = michmoney.model.get_db()
    cur = connection.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone() is not None


def check_email_exists(email: str) -> bool:
    """Return true if email exists."""
    connection = michmoney.model.get_db()
    cur = connection.execute("SELECT * FROM users WHERE email = ?", (email,))
    return cur.fetchone() is not None
