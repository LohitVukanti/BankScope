"""
metrics.py
----------
Turns raw prices into returns and risk/performance metrics.

All formulas are standard finance-101 calculations and are commented so you can
explain them in an interview. Nothing here predicts the future; everything is a
description of what already happened (historical performance and risk).
"""

import numpy as np
import pandas as pd

# A U.S. stock market year has ~252 trading days. We use this to "annualize"
# daily numbers (scale them up to a yearly figure).
TRADING_DAYS_PER_YEAR = 252
MONTHS_PER_YEAR = 12


def compute_daily_returns(prices):
    """
    Daily simple return = (today's price / yesterday's price) - 1.

    pct_change() does exactly this. The first row becomes NaN (no prior day),
    so we drop it.
    """
    returns = prices.pct_change().dropna(how="all")
    returns.index.name = "Date"
    return returns


def compute_monthly_returns(prices):
    """
    Monthly return = percentage change of the LAST price of each month.

    We resample to month-end ('ME'), take the last observed price, then take
    the percentage change month over month.
    """
    monthly_prices = prices.resample("ME").last()
    monthly = monthly_prices.pct_change().dropna(how="all")
    monthly.index.name = "Date"
    return monthly


def compute_drawdown_series(prices):
    """
    Drawdown = how far below the previous peak we are, at every point in time.

    Steps:
      1. Build a growth curve (cumulative return path) from daily returns.
      2. Track the running maximum (the highest point reached so far).
      3. Drawdown = curve / running_max - 1  (always <= 0).

    Returns a DataFrame of drawdowns (one column per ticker).
    """
    daily = compute_daily_returns(prices)
    # Growth of $1 invested at the start.
    growth = (1 + daily).cumprod()
    running_max = growth.cummax()
    drawdown = growth / running_max - 1
    drawdown.index.name = "Date"
    return drawdown


def _annualized_return(daily_returns):
    """
    Annualized (geometric) return.

    We compound all daily returns to get the total growth, then scale it to a
    one-year figure using the number of days actually observed:
        (total_growth) ** (252 / n_days) - 1
    """
    clean = daily_returns.dropna()
    if len(clean) == 0:
        return np.nan
    total_growth = (1 + clean).prod()
    n_days = len(clean)
    return total_growth ** (TRADING_DAYS_PER_YEAR / n_days) - 1


def _annualized_volatility(daily_returns):
    """
    Annualized volatility = daily standard deviation * sqrt(252).

    Volatility measures how bumpy the daily returns are (risk). Multiplying the
    daily std-dev by sqrt(252) converts it to a yearly figure.
    """
    clean = daily_returns.dropna()
    if len(clean) < 2:
        return np.nan
    return clean.std() * np.sqrt(TRADING_DAYS_PER_YEAR)


def _beta_and_correlation(stock_returns, market_returns):
    """
    Beta = sensitivity of a stock to the overall market.
         = covariance(stock, market) / variance(market)
      - beta > 1  : moves MORE than the market (more cyclical/risky)
      - beta = 1  : moves with the market
      - beta < 1  : moves LESS than the market (more defensive)

    Correlation = how tightly the stock and market move together (-1 to +1).
    """
    # Align the two series on the same dates and drop any missing rows.
    df = pd.concat([stock_returns, market_returns], axis=1).dropna()
    df.columns = ["stock", "market"]
    if len(df) < 2:
        return np.nan, np.nan

    covariance = df["stock"].cov(df["market"])
    market_variance = df["market"].var()
    beta = covariance / market_variance if market_variance != 0 else np.nan
    correlation = df["stock"].corr(df["market"])
    return beta, correlation


def _max_drawdown(daily_returns):
    """Largest peak-to-trough drop for a single return series (a negative %)."""
    clean = daily_returns.dropna()
    if len(clean) == 0:
        return np.nan
    growth = (1 + clean).cumprod()
    running_max = growth.cummax()
    drawdown = growth / running_max - 1
    return drawdown.min()


def compute_summary_metrics(prices, benchmark="SPY"):
    """
    Build the master metrics table: one row per ticker, one column per metric.

    Metrics:
      - Cumulative Return     : total growth over the whole period
      - Annualized Return     : that growth expressed as a per-year rate
      - Annualized Volatility : yearly risk (std-dev of returns)
      - Beta vs SPY           : sensitivity to the market
      - Correlation with SPY  : co-movement with the market
      - Max Drawdown          : worst peak-to-trough loss
      - Best Month            : best single calendar month return
      - Worst Month           : worst single calendar month return
    """
    daily = compute_daily_returns(prices)
    monthly = compute_monthly_returns(prices)

    if benchmark not in daily.columns:
        print(f"[WARN] Benchmark '{benchmark}' not in price data; beta/correlation will be NaN.")
        market_returns = pd.Series(dtype=float)
    else:
        market_returns = daily[benchmark]

    rows = []
    for ticker in prices.columns:
        stock_daily = daily[ticker]
        beta, corr = _beta_and_correlation(stock_daily, market_returns)

        # Cumulative return = final growth of $1 minus the original $1.
        clean_daily = stock_daily.dropna()
        cumulative = (1 + clean_daily).prod() - 1 if len(clean_daily) else np.nan

        if ticker in monthly.columns and monthly[ticker].dropna().size:
            best_month = monthly[ticker].max()
            worst_month = monthly[ticker].min()
        else:
            best_month = worst_month = np.nan

        rows.append(
            {
                "Ticker": ticker,
                "Cumulative Return": cumulative,
                "Annualized Return": _annualized_return(stock_daily),
                "Annualized Volatility": _annualized_volatility(stock_daily),
                "Beta vs SPY": beta,
                "Correlation with SPY": corr,
                "Max Drawdown": _max_drawdown(stock_daily),
                "Best Month": best_month,
                "Worst Month": worst_month,
            }
        )

    summary = pd.DataFrame(rows).set_index("Ticker")
    return summary
