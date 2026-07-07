"""Route and code for forex page.

GET /forex/
"""

import flask

import michmoney
from michmoney.views.accounts import login_required


@michmoney.app.route("/forex/", methods=["GET"])
@login_required
def show_forex():
    """Display /forex route."""
    context = {
        "user": {
            "is_authenticated": True,
        },
    }
    return flask.render_template("forex.html", **context)
