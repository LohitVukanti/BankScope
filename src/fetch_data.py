"""
fetch_data.py
-------------
Downloads the two kinds of data this project needs:

1. Daily stock/ETF prices (the 6 banks + the SPY market benchmark) using yfinance.
2. Macroeconomic time series from FRED (the St. Louis Fed database)
   using pandas_datareader.

Everything is saved to data/raw so the rest of the pipeline can re-use it
without re-downloading. We NEVER fabricate data: if a download fails we print
a clear, helpful message and let the caller decide what to do.
"""

import os
import pandas as pd

# yfinance and pandas_datareader are imported lazily inside the functions so
# that importing this module never crashes even if a package is missing.

# ---------------------------------------------------------------------------
# Project-wide configuration (imported by the other modules too)
# ---------------------------------------------------------------------------

# Bank tickers -> readable names. These are the 6 large U.S. banks we analyze.
BANKS = {
    "JPM": "JPMorgan Chase",
    "C": "Citigroup",
    "BAC": "Bank of America",
    "GS": "Goldman Sachs",
    "MS": "Morgan Stanley",
    "WFC": "Wells Fargo",
}

# The market benchmark. SPY tracks the S&P 500.
BENCHMARK = "SPY"

# Every ticker we download (banks + benchmark).
ALL_TICKERS = list(BANKS.keys()) + [BENCHMARK]

# FRED macro series -> readable names.
MACRO_SERIES = {
    "DFF": "Effective Federal Funds Rate",
    "DGS10": "10-Year Treasury Yield",
    "DGS2": "2-Year Treasury Yield",
    "T10Y2Y": "10Y minus 2Y Treasury Spread",
    "CPIAUCSL": "Consumer Price Index (CPI)",
    "UNRATE": "Unemployment Rate",
    "USREC": "NBER Recession Indicator",
}

# Date range for the whole study.
START_DATE = "2015-01-01"
END_DATE = None  # None means "most recent available date".

# Folder locations (relative to the project root).
RAW_DIR = os.path.join("data", "raw")
PROCESSED_DIR = os.path.join("data", "processed")


def ensure_folders():
    """Create every output folder if it does not already exist."""
    for folder in [
        RAW_DIR,
        PROCESSED_DIR,
        os.path.join("outputs", "charts"),
    ]:
        os.makedirs(folder, exist_ok=True)


def fetch_prices():
    """
    Download daily prices for all tickers using yfinance.

    Returns a DataFrame of adjusted close prices (one column per ticker,
    indexed by date), or None if the download fails.
    """
    try:
        import yfinance as yf
    except ImportError:
        print("[ERROR] yfinance is not installed. Run: pip install -r requirements.txt")
        return None

    print(f"[INFO] Downloading prices for: {', '.join(ALL_TICKERS)}")
    try:
        # auto_adjust=True returns prices already adjusted for splits/dividends,
        # which is what we want for honest total-return style comparisons.
        raw = yf.download(
            ALL_TICKERS,
            start=START_DATE,
            end=END_DATE,
            auto_adjust=True,
            progress=False,
        )
    except Exception as exc:  # network error, etc.
        print(f"[ERROR] yfinance download failed: {exc}")
        return None

    if raw is None or len(raw) == 0:
        print("[ERROR] yfinance returned no data. Check your internet connection.")
        return None

    # When multiple tickers are requested yfinance returns a column MultiIndex
    # like ('Close', 'JPM'). We pull out just the 'Close' block.
    try:
        if isinstance(raw.columns, pd.MultiIndex):
            prices = raw["Close"].copy()
        else:
            # Single ticker fallback (not expected here, but safe).
            prices = raw[["Close"]].copy()
            prices.columns = ALL_TICKERS[:1]
    except KeyError:
        print("[ERROR] Could not find 'Close' prices in the yfinance response.")
        return None

    # Keep a consistent, friendly column order.
    prices = prices[[t for t in ALL_TICKERS if t in prices.columns]]

    # Drop days where every value is missing (e.g. market holidays).
    prices = prices.dropna(how="all")

    # Warn about any ticker that came back completely empty.
    for ticker in ALL_TICKERS:
        if ticker not in prices.columns or prices[ticker].dropna().empty:
            print(f"[WARN] No price data returned for '{ticker}'.")

    prices.index.name = "Date"
    out_path = os.path.join(RAW_DIR, "stock_prices.csv")
    prices.to_csv(out_path)
    print(f"[OK]   Saved raw prices -> {out_path}  ({len(prices)} rows)")
    return prices


def fetch_macro():
    """
    Download all FRED macro series using pandas_datareader.

    Each series is fetched individually so that one failing series does not
    stop the others. Returns a DataFrame (one column per series, indexed by
    date) or None if nothing could be downloaded.
    """
    try:
        from pandas_datareader import data as pdr
    except ImportError:
        print("[ERROR] pandas_datareader is not installed. Run: pip install -r requirements.txt")
        return None

    frames = {}
    for code, name in MACRO_SERIES.items():
        try:
            series = pdr.DataReader(code, "fred", START_DATE, END_DATE)
            frames[code] = series[code]
            print(f"[OK]   FRED {code:9s} ({name})")
        except Exception as exc:
            # Clean handling: skip this series but keep going.
            print(f"[WARN] Could not download FRED series '{code}' ({name}): {exc}")

    if not frames:
        print("[ERROR] No FRED macro data could be downloaded.")
        return None

    macro = pd.DataFrame(frames)
    macro.index.name = "Date"
    out_path = os.path.join(RAW_DIR, "macro_data.csv")
    macro.to_csv(out_path)
    print(f"[OK]   Saved raw macro data -> {out_path}  ({len(macro)} rows)")
    return macro


def load_or_fetch(force_refresh=False):
    """
    Convenience helper used by run_analysis.py.

    If raw files already exist (and we are not forcing a refresh) we load them
    from disk; otherwise we download fresh copies. Returns (prices, macro).
    """
    ensure_folders()

    prices_path = os.path.join(RAW_DIR, "stock_prices.csv")
    macro_path = os.path.join(RAW_DIR, "macro_data.csv")

    if not force_refresh and os.path.exists(prices_path):
        print(f"[INFO] Loading cached prices from {prices_path}")
        prices = pd.read_csv(prices_path, index_col="Date", parse_dates=True)
    else:
        prices = fetch_prices()

    if not force_refresh and os.path.exists(macro_path):
        print(f"[INFO] Loading cached macro data from {macro_path}")
        macro = pd.read_csv(macro_path, index_col="Date", parse_dates=True)
    else:
        macro = fetch_macro()

    return prices, macro
