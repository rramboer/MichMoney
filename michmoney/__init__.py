"""Initializer for michmoney module."""

from flask import Flask

app = Flask(__name__)

app.config.from_object("michmoney.config")

# Optional per-deployment overrides, e.g. MICHMONEY_SETTINGS=/etc/michmoney.cfg
app.config.from_envvar("MICHMONEY_SETTINGS", silent=True)

import michmoney.api  # noqa: E402,F401
import michmoney.model  # noqa: E402,F401
import michmoney.views  # noqa: E402,F401
