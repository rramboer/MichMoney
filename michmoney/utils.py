"""Shared helpers: timestamp formatting and CSRF protection."""

import datetime
import hmac
import secrets
from zoneinfo import ZoneInfo

import flask

UTC = ZoneInfo("UTC")
EASTERN = ZoneInfo("America/Detroit")
SQLITE_TS_FORMAT = "%Y-%m-%d %H:%M:%S"


def format_eastern(ts_utc: str) -> str:
    """Format a UTC 'YYYY-MM-DD HH:MM:SS' timestamp as US Eastern local time.

    Uses zoneinfo so EST/EDT transitions are handled correctly.
    """
    parsed = datetime.datetime.strptime(ts_utc, SQLITE_TS_FORMAT).replace(tzinfo=UTC)
    return parsed.astimezone(EASTERN).strftime("%Y-%m-%d %I:%M %p") + " ET"


def eastern_to_utc(ts_eastern: str) -> str:
    """Convert an Eastern-local 'YYYY-MM-DD HH:MM:SS' timestamp to UTC."""
    parsed = datetime.datetime.strptime(ts_eastern, SQLITE_TS_FORMAT).replace(tzinfo=EASTERN)
    return parsed.astimezone(UTC).strftime(SQLITE_TS_FORMAT)


def get_csrf_token() -> str:
    """Return the per-session CSRF token, creating it if necessary."""
    if "csrf_token" not in flask.session:
        flask.session["csrf_token"] = secrets.token_urlsafe(32)
    return flask.session["csrf_token"]


def validate_csrf() -> None:
    """Abort with 400 if the submitted form lacks a valid CSRF token."""
    token = flask.session.get("csrf_token")
    submitted = flask.request.form.get("csrf_token")
    # Compare as bytes: hmac.compare_digest raises TypeError on non-ASCII str,
    # which would surface as a 500 instead of the intended 400 abort.
    if not token or not submitted or not hmac.compare_digest(token.encode(), submitted.encode()):
        flask.abort(400, description="Invalid or missing CSRF token.")
