"""Tests for the /api/optimize/ endpoint and API-key accounting."""

import sqlite3

import pytest

from tests.conftest import EXPIRED_TOKEN, USER_TOKEN, query_db


def remaining_uses(app, token):
    return query_db(app, "SELECT uses FROM tokens WHERE token = ?", (token,))[0]["uses"]


def optimize(client, payload, token=USER_TOKEN):
    headers = {"Authorization": token} if token else {}
    return client.post("/api/optimize/", json=payload, headers=headers)


def test_optimize_requires_api_key(client):
    assert optimize(client, {}, token=None).status_code == 401


def test_optimize_rejects_invalid_key(client):
    assert optimize(client, {}, token="bogus").status_code == 403


def test_optimize_rejects_expired_key(client):
    assert optimize(client, {}, token=EXPIRED_TOKEN).status_code == 403


def test_optimize_rejects_exhausted_key(app, client):
    connection = sqlite3.connect(app.config["DATABASE_FILENAME"])
    connection.execute("UPDATE tokens SET uses = 0 WHERE token = ?", (USER_TOKEN,))
    connection.commit()
    connection.close()
    assert optimize(client, {"initial_cash": 1000}).status_code == 403


def test_optimize_success_charges_one_use(app, client):
    payload = {"initial_cash": 10000, "universe": ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]}
    response = optimize(client, payload)
    assert response.status_code == 200
    output = response.get_json()
    portfolio = output["optimized_portfolio"]
    assert portfolio, "expected at least one position"
    total_weight = sum(pos["percent_weight"] for pos in portfolio.values())
    assert total_weight == pytest.approx(100, abs=1)
    total_value = sum(pos["value"] for pos in portfolio.values())
    assert total_value == pytest.approx(10000, abs=100)
    assert output["metrics"]["portfolio_value"] == 10000
    assert remaining_uses(app, USER_TOKEN) == 4


def test_optimize_invalid_ticker_is_400_and_not_charged(app, client):
    payload = {"initial_cash": 10000, "universe": ["AAPL", "NOTATICKER"]}
    response = optimize(client, payload)
    assert response.status_code == 400
    assert "NOTATICKER" in response.get_json()["error"]["message"]
    # Input validation failures must not consume paid uses.
    assert remaining_uses(app, USER_TOKEN) == 5


def test_optimize_validates_ticker_after_topn_alias(app, client):
    # Regression: mutate-while-iterating used to skip validating the element
    # right after a "topN" alias.
    payload = {"initial_cash": 10000, "universe": ["top20", "NOTATICKER"]}
    response = optimize(client, payload)
    assert response.status_code == 400
    assert remaining_uses(app, USER_TOKEN) == 5


def test_optimize_topn_alias_expands(client):
    payload = {"initial_cash": 5000, "universe": ["top20"], "exclude_metrics": True}
    response = optimize(client, payload)
    assert response.status_code == 200
    assert "metrics" not in response.get_json()


def test_optimize_zero_investment_rejected(app, client):
    response = optimize(client, {"universe": ["AAPL", "MSFT"]})
    assert response.status_code == 400
