"""Route and code for earnings-analyzer page.

GET /earnings-analyzer/
"""

import flask

import michmoney
from michmoney.views.accounts import login_required


@michmoney.app.route("/earnings-analyzer/", methods=["GET"])
@login_required
def show_earnings():
    """Display /earnings-analyzer route."""
    context = {
        "user": {
            "is_authenticated": True,
        },
    }
    return flask.render_template("earnings.html", **context)
