"""Generate the sample market data shipped in michmoney/data/.

The optimizer API (/api/optimize/) needs a ticker universe and a matrix of
historical prices.  Real market data is not distributed with this repository;
instead we commit a small, deterministic, SYNTHETIC dataset so the app works
offline from a fresh clone.  Prices are seeded geometric random walks -- they
are demo data, not real quotes, and must never be used for actual investing.

Usage:
    python scripts/generate_sample_market_data.py
"""

import csv
import pathlib

import numpy as np
import pandas as pd

DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "michmoney" / "data"

# A representative slice of large-cap tickers (symbols are real; prices are not).
TICKERS = [
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "META",
    "TSLA",
    "BRK-B",
    "LLY",
    "V",
    "AVGO",
    "UNH",
    "JPM",
    "WMT",
    "MA",
    "XOM",
    "JNJ",
    "HD",
    "PG",
    "MRK",
    "COST",
    "ABBV",
    "ORCL",
    "CVX",
    "ADBE",
    "CRM",
    "BAC",
    "KO",
    "AMD",
    "PEP",
    "ACN",
    "NFLX",
    "MCD",
    "TMO",
    "CSCO",
    "INTC",
    "ABT",
    "LIN",
    "TMUS",
    "WFC",
    "CMCSA",
    "INTU",
    "DHR",
    "DIS",
    "AMGN",
    "NKE",
    "PFE",
    "VZ",
    "QCOM",
    "TXN",
]

N_DAYS = 252  # one trading year
RNG_SEED = 485


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RNG_SEED)

    with open(DATA_DIR / "ticker_universe.csv", "w", newline="") as f:
        writer = csv.writer(f)
        for ticker in TICKERS:
            writer.writerow([ticker])

    dates = pd.bdate_range(end="2024-01-19", periods=N_DAYS)
    prices = {}
    for ticker in TICKERS:
        start = rng.uniform(20, 500)
        drift = rng.uniform(-0.0002, 0.0012)
        vol = rng.uniform(0.008, 0.025)
        returns = rng.normal(drift, vol, size=N_DAYS)
        prices[ticker] = np.round(start * np.exp(np.cumsum(returns)), 2)

    frame = pd.DataFrame(prices, index=dates)
    frame.index.name = "Date"
    frame.to_csv(DATA_DIR / "historical_prices.csv")
    print(f"Wrote {len(TICKERS)} tickers x {N_DAYS} days of synthetic prices to {DATA_DIR}")


if __name__ == "__main__":
    main()
