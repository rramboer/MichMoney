"""Global state of application."""

import csv
import pathlib

import pandas as pd

# Market data ships with the package so the optimizer works from a fresh
# clone.  See scripts/generate_sample_market_data.py for how the sample data
# is (re)generated.
DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "data"
TICKER_UNIVERSE_CSV = DATA_DIR / "ticker_universe.csv"
HISTORICAL_PRICES_CSV = DATA_DIR / "historical_prices.csv"


class ApplicationState:
    """Singleton holding the ticker universe and historical price data."""

    _instance = None

    def __new__(cls):
        """Global state. Singleton."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """Initialize ONLY ON FIRST INSTANTIATION."""
        if not hasattr(self, "initialized"):
            self.initialized: bool = True
            self.HISTORICAL_PRICES: pd.DataFrame = pd.DataFrame()
            self.TICKER_UNIVERSE: list = []
            self.load_ticker_universe()
            self.load_historical_prices()

    def load_ticker_universe(self) -> None:
        """Load Ticker Universe from CSV."""
        if not TICKER_UNIVERSE_CSV.exists():
            raise FileNotFoundError(
                f"Missing market data file {TICKER_UNIVERSE_CSV}. "
                "Regenerate it with: python scripts/generate_sample_market_data.py"
            )
        with open(TICKER_UNIVERSE_CSV, newline="") as f:
            reader = csv.reader(f)
            for row in reader:
                self.TICKER_UNIVERSE.append(row[0])

    def load_historical_prices(self) -> None:
        """Load historical prices of tickers in universe into DataFrame."""
        if not HISTORICAL_PRICES_CSV.exists():
            raise FileNotFoundError(
                f"Missing market data file {HISTORICAL_PRICES_CSV}. "
                "Regenerate it with: python scripts/generate_sample_market_data.py"
            )
        self.HISTORICAL_PRICES = pd.read_csv(HISTORICAL_PRICES_CSV, parse_dates=True, index_col="Date")

    def fetch_ticker_price(self, ticker: str) -> float:
        """Return current stock price of ticker."""
        return self.HISTORICAL_PRICES[ticker].iloc[-1]
