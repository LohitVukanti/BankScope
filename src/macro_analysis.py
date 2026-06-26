"""
macro_analysis.py
-----------------
Labels each month with a macro "regime" and then compares how the banks
performed on average inside each regime.

The four regime questions we answer:
  1. Rising-rate months vs falling-rate months   (direction of the Fed Funds rate)
  2. High-rate periods vs low-rate periods        (level of the Fed Funds rate)
  3. Inverted yield curve vs normal yield curve   (sign of the 10Y-2Y spread)
  4. Recession months vs non-recession months     (NBER recession indicator)

This is descriptive history, NOT prediction. We are simply grouping past months
into buckets and averaging the realized returns inside each bucket.
"""

import numpy as np
import pandas as pd

from fetch_data import BANKS, BENCHMARK


def build_monthly_macro(macro):
    """
    Convert the daily/monthly mixed macro data into one clean month-end table.

    Daily series (rates, spread) are sampled at month-end (last value of the
    month). Monthly series (CPI, unemployment, recession flag) are also aligned
    to month-end so everything shares one date index.
    """
    if macro is None or macro.empty:
        return pd.DataFrame()

    monthly = macro.resample("ME").last()
    return monthly


def label_regimes(monthly_macro):
    """
    Add regime label columns to the monthly macro table.

    Returns a copy of the table with these extra text columns:
      - RateDirection : 'Rising Rates' / 'Falling Rates'
      - RateLevel     : 'High Rates' / 'Low Rates'   (vs the period median)
      - YieldCurve    : 'Inverted'   / 'Normal'
      - Recession     : 'Recession'  / 'Expansion'
    """
    df = monthly_macro.copy()

    # 1) Rate DIRECTION: did the Fed Funds rate go up or down this month?
    if "DFF" in df.columns:
        rate_change = df["DFF"].diff()
        df["RateDirection"] = np.where(rate_change > 0, "Rising Rates", "Falling Rates")
        # Months with no change (or first month) are left as Falling by the
        # np.where default; treat exact-zero changes as their own neutral case
        # by only labeling clear moves. We keep it simple: >0 rising else falling.
        df.loc[rate_change.isna(), "RateDirection"] = np.nan

    # 2) Rate LEVEL: is the rate above or below its historical median?
    if "DFF" in df.columns:
        median_rate = df["DFF"].median()
        df["RateLevel"] = np.where(df["DFF"] >= median_rate, "High Rates", "Low Rates")
        df.loc[df["DFF"].isna(), "RateLevel"] = np.nan

    # 3) YIELD CURVE: inverted when 10Y-2Y spread is negative.
    if "T10Y2Y" in df.columns:
        df["YieldCurve"] = np.where(df["T10Y2Y"] < 0, "Inverted", "Normal")
        df.loc[df["T10Y2Y"].isna(), "YieldCurve"] = np.nan

    # 4) RECESSION: NBER flag (1 = recession month).
    if "USREC" in df.columns:
        df["Recession"] = np.where(df["USREC"] >= 0.5, "Recession", "Expansion")
        df.loc[df["USREC"].isna(), "Recession"] = np.nan

    return df


def _average_returns_by_regime(monthly_returns, regime_labels, regime_col, order):
    """
    For one regime column, compute the average monthly return of each ticker
    inside each regime bucket, plus an 'All Banks Avg' column.

    Returns a DataFrame: rows = regime buckets, columns = tickers + All Banks Avg.
    """
    # Align returns and labels on the same month-end dates.
    joined = monthly_returns.join(regime_labels[regime_col], how="inner")
    joined = joined.dropna(subset=[regime_col])

    bank_tickers = [t for t in BANKS.keys() if t in monthly_returns.columns]
    value_cols = [c for c in monthly_returns.columns]

    grouped = joined.groupby(regime_col)[value_cols].mean()

    # Cross-bank average return inside each regime (mean across the 6 banks).
    if bank_tickers:
        grouped["All Banks Avg"] = grouped[bank_tickers].mean(axis=1)

    # Keep a sensible, fixed row order when possible.
    existing_order = [r for r in order if r in grouped.index]
    if existing_order:
        grouped = grouped.reindex(existing_order)
    return grouped


def build_regime_analysis(monthly_returns, macro):
    """
    Master function: returns a dictionary of regime tables plus one combined
    table that is convenient to drop into Excel.

    Output dictionary keys:
      'RateDirection', 'RateLevel', 'YieldCurve', 'Recession'  -> per-regime tables
      'Combined'                                                -> all stacked together
    """
    monthly_macro = build_monthly_macro(macro)
    if monthly_macro.empty:
        print("[WARN] No macro data available; skipping regime analysis.")
        return {}

    labels = label_regimes(monthly_macro)

    specs = [
        ("RateDirection", ["Rising Rates", "Falling Rates"]),
        ("RateLevel", ["High Rates", "Low Rates"]),
        ("YieldCurve", ["Inverted", "Normal"]),
        ("Recession", ["Recession", "Expansion"]),
    ]

    tables = {}
    combined_rows = []
    for col, order in specs:
        if col not in labels.columns:
            continue
        table = _average_returns_by_regime(monthly_returns, labels, col, order)
        if table.empty:
            continue
        tables[col] = table

        # Add a labeled block to the combined table.
        block = table.copy()
        block.insert(0, "Regime Type", col)
        block.index.name = "Regime"
        combined_rows.append(block.reset_index())

    if combined_rows:
        combined = pd.concat(combined_rows, ignore_index=True)
        tables["Combined"] = combined

    # Also hand back the labeled monthly macro table so other code can reuse it.
    tables["_labeled_macro"] = labels
    return tables


def count_regime_months(labels):
    """
    Quick sanity table: how many months fall into each regime bucket.
    Useful for the README / executive summary and to spot tiny samples.
    """
    counts = {}
    for col in ["RateDirection", "RateLevel", "YieldCurve", "Recession"]:
        if col in labels.columns:
            counts[col] = labels[col].value_counts(dropna=True).to_dict()
    return counts
