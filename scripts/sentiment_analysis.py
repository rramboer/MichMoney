"""Offline generator for the earnings-call sentiment treemap.

This is a one-off hackathon data pipeline, kept for reference and
reproducibility.  It:

1. Loads earnings-call transcripts from ``motley-fool-data.pkl`` (a pandas
   DataFrame with ``ticker``, ``q``, and ``transcript`` columns).  That
   dataset is NOT distributed with this repository -- the treemap embedded in
   ``michmoney/templates/earnings.html`` is a frozen snapshot of this script's
   output from the hackathon.
2. Scores each transcript's sentiment with TextBlob.
3. Scrapes sector/industry/market-cap data from finviz.com.
4. Renders a Plotly treemap to ``live_sentiment.html``.

Requires the optional script dependencies: ``uv sync --extra scripts``.

SECURITY NOTE: the input is a pickle file, and unpickling executes arbitrary
code.  Only run this script against a pickle file you created yourself or
obtained from a source you trust.

Usage:
    python scripts/sentiment_analysis.py
"""

import pickle
import random

import pandas as pd
import plotly.express as px
import requests
from bs4 import BeautifulSoup
from textblob import TextBlob

TRANSCRIPTS_PICKLE = "motley-fool-data.pkl"
OUTPUT_HTML = "live_sentiment.html"

COMPANIES = [
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "META",
    "BRK-B",
    "TSLA",
    "LLY",
    "V",
    "AVGO",
    "UNH",
    "NVO",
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
    "ASML",
    "ADBE",
    "CRM",
    "BAC",
    "KO",
    "AMD",
    "PEP",
    "AZN",
    "ACN",
    "NFLX",
    "MCD",
    "TMO",
    "CSCO",
    "PDD",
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
    "NOW",
    "CAT",
    "MS",
    "IBM",
    "PM",
    "BX",
    "UNP",
    "GE",
    "SPGI",
    "UPS",
    "AXP",
    "BA",
    "HON",
    "COP",
    "UBER",
    "ISRG",
    "LOW",
    "AMAT",
    "NEE",
    "BKNG",
    "GS",
    "RTX",
    "PLD",
    "SCHW",
    "BLK",
    "SYK",
    "T",
    "MDT",
    "ELV",
    "LMT",
    "VRTX",
    "DE",
    "TJX",
    "GILD",
    "SBUX",
    "BMY",
    "PANW",
    "CVS",
    "LRCX",
    "REGN",
    "C",
    "MDLZ",
    "PGR",
    "ETN",
    "AMT",
    "ADP",
    "MMC",
    "ADI",
    "CB",
    "MU",
    "ZTS",
    "CI",
    "ABNB",
    "BSX",
    "FI",
    "MELI",
    "ANET",
    "SO",
    "ITW",
    "KLAC",
    "SHW",
    "SNPS",
    "HCA",
    "EQIX",
    "DUK",
    "MO",
    "WDAY",
    "KKR",
    "CDNS",
    "ICE",
    "WM",
    "ARM",
    "CME",
    "NOC",
    "SLB",
    "MCO",
    "CRWD",
    "CSX",
    "BDX",
    "GD",
    "EOG",
    "USB",
    "MAR",
    "CL",
    "PYPL",
    "TGT",
    "MCK",
    "SNOW",
    "SCCO",
    "FDX",
    "TEAM",
    "CMG",
    "LULU",
    "MNST",
    "PNC",
    "MMM",
    "AON",
    "CTAS",
    "PH",
    "MPC",
    "FCX",
    "APD",
    "EPD",
    "APH",
    "PSX",
    "MRVL",
    "ROP",
    "DELL",
    "ECL",
    "TDG",
    "HUM",
    "TT",
    "ORLY",
    "NXPI",
    "CHTR",
    "EMR",
    "SPG",
    "APO",
    "MSI",
    "DHI",
    "RSG",
    "PXD",
    "ADSK",
    "MET",
    "NSC",
    "PSA",
    "OXY",
    "AJG",
    "WELL",
    "TFC",
    "EL",
    "PCAR",
    "DXCM",
    "GM",
    "CCI",
    "COF",
    "CRH",
    "CARR",
    "AFL",
    "FTNT",
    "AIG",
    "SRE",
    "STZ",
    "F",
    "ET",
    "HLT",
    "KHC",
    "IDXX",
    "MCHP",
    "ROST",
    "CPRT",
    "EW",
    "PCG",
    "KDP",
    "TRV",
    "AZO",
    "COR",
    "LEN",
    "VLO",
    "MSCI",
    "NEM",
    "NU",
    "HES",
    "O",
    "PAYX",
    "CNC",
    "ODFL",
    "WMB",
    "AEP",
    "KVUE",
    "KMB",
    "MRNA",
    "SQ",
    "GWW",
    "DLR",
    "DASH",
    "TEL",
    "NUE",
    "OKE",
    "BK",
    "DDOG",
    "KMI",
    "D",
    "ALL",
    "JCI",
    "SPOT",
    "IQV",
    "HSY",
    "LHX",
    "AMP",
    "SYY",
    "A",
    "FERG",
    "AME",
    "DOW",
    "CTSH",
    "LVS",
    "URI",
    "PRU",
    "MPLX",
    "ADM",
    "EA",
    "CEG",
    "FIS",
    "IBKR",
    "ARES",
    "PLTR",
    "FAST",
    "COIN",
    "YUM",
    "EXC",
    "BIIB",
    "GIS",
    "OTIS",
    "IT",
    "ROK",
    "GEHC",
    "PPG",
    "GPN",
    "VRSK",
    "ZS",
    "CMI",
    "XEL",
    "CSGP",
    "TTD",
    "KR",
    "EXR",
    "VEEV",
    "NDAQ",
    "VICI",
    "DD",
    "CTVA",
    "ON",
    "RCL",
    "BKR",
    "GFS",
    "ED",
    "IR",
    "ANSS",
    "MLM",
    "LYB",
    "HAL",
    "CCEP",
    "PEG",
    "FICO",
    "EFX",
    "VMC",
    "HPQ",
    "CDW",
    "CPNG",
    "DLTR",
    "PWR",
    "DG",
    "ACGL",
    "HUBS",
    "MDB",
    "MPWR",
    "SNAP",
    "DVN",
    "DFS",
    "TTWO",
    "EIX",
    "DAL",
    "NET",
    "FANG",
    "XYL",
    "BF-B",
    "WBD",
    "KEYS",
    "RBLX",
    "WST",
    "GLW",
    "RMD",
    "CAH",
    "AVB",
    "WEC",
    "CBRE",
    "SBAC",
    "ZBH",
    "SPLK",
    "MTD",
    "AWK",
    "WTW",
    "PINS",
    "BNTX",
    "FTV",
    "MBLY",
    "HIG",
    "RKT",
    "WY",
    "ALNY",
    "TROW",
    "CHD",
    "TSCO",
    "SYM",
    "FITB",
    "BR",
    "APTV",
    "GRMN",
    "STT",
    "EQR",
    "ULTA",
    "RJF",
    "NVR",
    "CCL",
    "HWM",
    "PHM",
    "WAB",
    "MTB",
    "ILMN",
    "MOH",
    "TW",
    "DTE",
    "STE",
    "ARE",
    "SE",
    "FE",
    "EBAY",
    "ETR",
    "HPE",
    "ROL",
    "ALGN",
    "LYV",
    "ICLR",
    "EXPE",
    "ZM",
    "OWL",
    "INVH",
    "VRSN",
    "HEI",
    "TDY",
    "BRO",
    "WBA",
    "BLDR",
    "DOV",
    "PTC",
    "IFF",
    "UWMC",
    "BAX",
    "FLT",
    "FCNCA",
    "SIRI",
    "ES",
]  # noqa: E501


def pick_companies(universe: list[str]) -> list[str]:
    """Sample a subset of the universe (30% from the front, 20% from the rest)."""
    pool = universe.copy()
    num_from_start = int(len(pool) * 0.3)
    random.shuffle(pool)
    from_start = pool[:num_from_start]
    rest = pool[num_from_start:]
    from_rest = random.sample(rest, int(len(pool) * 0.2))
    return from_start + from_rest


def score_transcripts(companies: list[str]) -> dict:
    """Score 2022-Q2 earnings-call transcripts for the given companies."""
    result = {}
    with open(TRANSCRIPTS_PICKLE, "rb") as file:
        transcripts = pickle.load(file)  # noqa: S301 -- trusted local dataset only; see module docstring
    for _, row in transcripts.iterrows():
        if row["ticker"] in companies and row["ticker"] not in result and row["q"] == "2022-Q2":
            testimonial = TextBlob(row["transcript"])
            result[row["ticker"]] = [row["q"], row["transcript"], testimonial.sentiment.polarity]
            print(row["ticker"], result[row["ticker"]][2], result[row["ticker"]][0])
    return result


def fetch_finviz_profile(ticker: str) -> dict | None:
    """Scrape sector, industry, and market cap for a ticker from finviz."""
    url = f"https://finviz.com/quote.ashx?t={ticker}"
    headers = {"User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:76.0) Gecko/20100101 Firefox/76.0"}
    soup = BeautifulSoup(requests.get(url, headers=headers, timeout=30).content, "html.parser")
    data = {}
    key = None
    for i, row in enumerate(soup.select(".snapshot-td2")):
        if i % 2 == 0:
            key = row.text
        else:
            data[key] = row.text
    try:
        data["Sector"] = soup.select(".quote-links")[0].select(".tab-link")[0].text
        data["Industry"] = soup.select(".quote-links")[0].select(".tab-link")[1].text
    except (IndexError, AttributeError) as exc:
        print(f"Could not parse sector/industry for {ticker}: {exc}")
        return None
    market_cap = data.get("Market Cap")
    if not market_cap:
        return None
    if market_cap[-1] == "B":
        data["Market Cap"] = float(market_cap[:-1]) * 1e9
    elif market_cap[-1] == "M":
        data["Market Cap"] = float(market_cap[:-1]) * 1e6
    return data


def main() -> None:
    companies = pick_companies(COMPANIES)
    sentiment = score_transcripts(companies)

    tickers, scores, sectors, industries, marketcap = [], [], [], [], []
    for ticker in companies:
        if ticker not in sentiment:
            continue
        profile = fetch_finviz_profile(ticker)
        if profile is None:
            continue
        tickers.append(ticker)
        scores.append(sentiment[ticker][2])
        sectors.append(profile["Sector"])
        industries.append(profile["Industry"])
        marketcap.append(profile["Market Cap"])

    df = pd.DataFrame(
        {
            "Symbol": tickers,
            "Sector": sectors,
            "Industry": industries,
            "Market Cap": marketcap,
            "Sentiment Score": scores,
        }
    )

    fig = px.treemap(
        df,
        path=[px.Constant("Sentiment Heatmap"), "Sector", "Industry", "Symbol"],
        values="Market Cap",
        color="Sentiment Score",
        hover_data=[],
        color_continuous_scale=["#FF0000", "#000000", "#00FF00"],
        color_continuous_midpoint=0,
    )
    fig.update_traces(textposition="middle center")
    fig.update_layout(margin={"t": 30, "l": 10, "r": 10, "b": 10}, font_size=20)

    with open(OUTPUT_HTML, "w") as f:
        f.write(fig.to_html(full_html=False, include_plotlyjs="cdn"))
    print(f"Wrote treemap to {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
