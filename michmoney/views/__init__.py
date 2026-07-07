"""Initializer for views module."""

import michmoney
import michmoney.views.account
import michmoney.views.accounts
import michmoney.views.earnings
import michmoney.views.forex
import michmoney.views.index
import michmoney.views.login
import michmoney.views.register
from michmoney.utils import get_csrf_token


@michmoney.app.context_processor
def inject_csrf_token():
    """Expose csrf_token() to all templates."""
    return {"csrf_token": get_csrf_token}
