"""MichMoney configuration.

Values here are development defaults.  Production deployments MUST set the
MICHMONEY_SECRET_KEY environment variable (see README "Configuration"); the
fallback below is intentionally public and only suitable for local development.
"""

import os
import pathlib

# Root of this application, useful if it doesn't occupy an entire domain
APPLICATION_ROOT = "/"

# Secret key for signing session cookies.
# NOTE: the key previously hardcoded here was committed to a public repository
# and must be considered compromised; never reuse it.  Set MICHMONEY_SECRET_KEY
# in the environment for any real deployment.
SECRET_KEY = os.environ.get("MICHMONEY_SECRET_KEY", "dev-only-insecure-key-set-MICHMONEY_SECRET_KEY")
SESSION_COOKIE_NAME = "login"

# Reject request bodies larger than 16 MiB (Flask enforces this globally),
# bounding memory use from oversized or malicious payloads.
MAX_CONTENT_LENGTH = 16 * 1024 * 1024

# Root of the repository (parent of the michmoney package)
MICHMONEY_ROOT = pathlib.Path(__file__).resolve().parent.parent

# Database file is var/michmoney.sqlite3
DATABASE_FILENAME = MICHMONEY_ROOT / "var" / "michmoney.sqlite3"
