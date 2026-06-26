"""
charts.py
---------
Builds every chart with matplotlib and saves them as PNG files in
outputs/charts. Each function returns the path it saved to, and the top-level
make_all_charts() returns a dictionary of {chart_key: file_path} so the Excel
exporter can embed them.

We use the non-interactive 'Agg' backend so the script runs anywhere (servers,
CI, no display) without trying to pop open a window.
"""

import os

import matplotlib
matplotlib.use("Agg")  # must be set before importing pyplot
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from fetch_data import BANKS, BENCHMARK
from metrics import compute_daily_returns, compute_monthly_returns

CHART_DIR = os.path.join("outputs", "charts")

# A simple, readable color palette.
plt.rcParams.update({
    "figure.autolayout": True,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 10,
})


def _save(fig, name):
    """Save a figure to outputs/charts/<name> and close it to free memory."""
    os.makedirs(CHART_DIR, exist_ok=True)
    path = os.path.join(CHART_DIR, name)
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK]   Chart saved -> {path}")
    return path


def chart_cumulative_returns(prices):
    """Line chart: growth of $1 invested in each ticker over time."""
    daily = compute_daily_returns(prices)
    growth = (1 + daily).cumprod()

    fig, ax = plt.subplots(figsize=(10, 6))
    for col in growth.columns:
        # Make the benchmark stand out with a thick black dashed line.
        if col == BENCHMARK:
            ax.plot(growth.index, growth[col], label=col, linewidth=2.5,
                    color="black", linestyle="--")
        else:
            ax.plot(growth.index, growth[col], label=col, linewidth=1.5)

    ax.set_title("Growth of $1 Invested (Cumulative Return)")
    ax.set_xlabel("Date")
    ax.set_ylabel("Value of $1 Invested")
    ax.legend(ncol=4, fontsize=9)
    return _save(fig, "cumulative_returns.png")


def _bar(values, title, ylabel, name, as_percent=True, color_by_sign=False):
    """Generic vertical bar chart helper used by several metric charts."""
    values = values.dropna()
    fig, ax = plt.subplots(figsize=(9, 5.5))

    if color_by_sign:
        colors = ["#2e7d32" if v >= 0 else "#c62828" for v in values]
    else:
        colors = "#1565c0"

    bars = ax.bar(values.index, values.values, color=colors)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", linewidth=0.8)

    # Add a readable data label on top of each bar.
    for bar, v in zip(bars, values.values):
        label = f"{v*100:.1f}%" if as_percent else f"{v:.2f}"
        offset = (max(abs(values.values)) * 0.02) if len(values) else 0
        va = "bottom" if v >= 0 else "top"
        ax.text(bar.get_x() + bar.get_width() / 2,
                v + (offset if v >= 0 else -offset),
                label, ha="center", va=va, fontsize=9)
    return _save(fig, name)


def chart_annualized_return(summary):
    return _bar(summary["Annualized Return"],
                "Annualized Return by Bank", "Annualized Return",
                "annualized_return.png", as_percent=True, color_by_sign=True)


def chart_annualized_volatility(summary):
    return _bar(summary["Annualized Volatility"],
                "Annualized Volatility by Bank (Risk)", "Annualized Volatility",
                "annualized_volatility.png", as_percent=True)


def chart_beta(summary):
    return _bar(summary["Beta vs SPY"],
                "Beta vs SPY (Market Sensitivity)", "Beta",
                "beta_vs_spy.png", as_percent=False)


def chart_max_drawdown(summary):
    return _bar(summary["Max Drawdown"],
                "Maximum Drawdown by Bank (Worst Peak-to-Trough Loss)",
                "Max Drawdown", "max_drawdown.png",
                as_percent=True, color_by_sign=True)


def chart_monthly_heatmap(prices):
    """
    Heatmap of the average monthly return across all 6 banks.
    Rows = year, columns = month. Greens = positive, reds = negative.
    """
    monthly = compute_monthly_returns(prices)
    bank_cols = [t for t in BANKS.keys() if t in monthly.columns]
    if not bank_cols:
        print("[WARN] No bank columns for heatmap; skipping.")
        return None

    avg_banks = monthly[bank_cols].mean(axis=1)
    table = pd.DataFrame({
        "Year": avg_banks.index.year,
        "Month": avg_banks.index.month,
        "Return": avg_banks.values,
    })
    grid = table.pivot(index="Year", columns="Month", values="Return")

    fig, ax = plt.subplots(figsize=(11, 0.6 * len(grid) + 2))
    data = grid.values.astype(float)
    vmax = np.nanmax(np.abs(data)) if np.isfinite(data).any() else 0.1
    im = ax.imshow(data, cmap="RdYlGn", vmin=-vmax, vmax=vmax, aspect="auto")

    ax.set_xticks(range(grid.shape[1]))
    ax.set_xticklabels([["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul",
                         "Aug", "Sep", "Oct", "Nov", "Dec"][m - 1]
                        for m in grid.columns])
    ax.set_yticks(range(grid.shape[0]))
    ax.set_yticklabels(grid.index)
    ax.set_title("Average Monthly Return Across the 6 Banks")

    # Write the value inside each cell.
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            val = data[i, j]
            if np.isfinite(val):
                ax.text(j, i, f"{val*100:.1f}", ha="center", va="center",
                        fontsize=7, color="black")

    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02, label="Monthly Return")
    return _save(fig, "monthly_heatmap.png")


def _grouped_regime_bar(table, title, name):
    """
    Grouped bar chart from a regime table (rows = regimes, columns = tickers).
    We plot one group of bars per bank, one bar per regime.
    """
    if table is None or table.empty:
        return None
    bank_cols = [t for t in BANKS.keys() if t in table.columns]
    if not bank_cols:
        return None

    sub = table[bank_cols]
    regimes = list(sub.index)
    x = np.arange(len(bank_cols))
    width = 0.8 / max(len(regimes), 1)

    fig, ax = plt.subplots(figsize=(10, 6))
    for i, regime in enumerate(regimes):
        ax.bar(x + i * width, sub.loc[regime].values * 100,
               width=width, label=str(regime))

    ax.set_xticks(x + width * (len(regimes) - 1) / 2)
    ax.set_xticklabels(bank_cols)
    ax.set_ylabel("Average Monthly Return (%)")
    ax.set_title(title)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.legend()
    return _save(fig, name)


def chart_rate_regime(regime_tables):
    """Average bank returns in rising vs falling rate months."""
    table = regime_tables.get("RateDirection")
    return _grouped_regime_bar(
        table,
        "Average Monthly Bank Returns: Rising vs Falling Rates",
        "regime_rate_direction.png",
    )


def chart_rate_level(regime_tables):
    """Average bank returns in high vs low rate periods."""
    table = regime_tables.get("RateLevel")
    return _grouped_regime_bar(
        table,
        "Average Monthly Bank Returns: High vs Low Rate Periods",
        "regime_rate_level.png",
    )


def chart_yield_curve_regime(regime_tables):
    """Average bank returns during inverted vs normal yield curve months."""
    table = regime_tables.get("YieldCurve")
    return _grouped_regime_bar(
        table,
        "Average Monthly Bank Returns: Inverted vs Normal Yield Curve",
        "regime_yield_curve.png",
    )


def chart_macro_rates(macro):
    """
    Line chart: Fed Funds rate and the 10Y-2Y yield spread over time, with
    recessions shaded if available. Two y-axes because the scales differ.
    """
    if macro is None or macro.empty:
        return None

    fig, ax1 = plt.subplots(figsize=(11, 6))

    if "DFF" in macro.columns:
        ax1.plot(macro.index, macro["DFF"], color="#1565c0",
                 label="Fed Funds Rate (DFF)", linewidth=1.5)
    ax1.set_xlabel("Date")
    ax1.set_ylabel("Fed Funds Rate (%)", color="#1565c0")
    ax1.tick_params(axis="y", labelcolor="#1565c0")

    ax2 = ax1.twinx()
    ax2.grid(False)
    if "T10Y2Y" in macro.columns:
        ax2.plot(macro.index, macro["T10Y2Y"], color="#c62828",
                 label="10Y-2Y Spread", linewidth=1.5)
        ax2.axhline(0, color="#c62828", linestyle=":", linewidth=1)
    ax2.set_ylabel("10Y-2Y Spread (%)", color="#c62828")
    ax2.tick_params(axis="y", labelcolor="#c62828")

    # Shade recession months in light gray.
    if "USREC" in macro.columns:
        rec = macro["USREC"].fillna(0)
        in_rec = rec >= 0.5
        ax1.fill_between(macro.index, ax1.get_ylim()[0], ax1.get_ylim()[1],
                         where=in_rec, color="gray", alpha=0.2,
                         label="Recession")

    ax1.set_title("Interest Rate Environment: Fed Funds Rate & 10Y-2Y Spread")
    # Combine legends from both axes.
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)
    return _save(fig, "macro_rates.png")


def make_all_charts(prices, summary, regime_tables, macro):
    """
    Build every chart and return {chart_key: path} for the ones that succeeded.
    Each chart is wrapped so one failure does not stop the rest.
    """
    charts = {}

    def safe(key, func, *args):
        try:
            path = func(*args)
            if path:
                charts[key] = path
        except Exception as exc:
            print(f"[WARN] Chart '{key}' failed: {exc}")

    safe("cumulative_returns", chart_cumulative_returns, prices)
    safe("annualized_return", chart_annualized_return, summary)
    safe("annualized_volatility", chart_annualized_volatility, summary)
    safe("beta", chart_beta, summary)
    safe("max_drawdown", chart_max_drawdown, summary)
    safe("monthly_heatmap", chart_monthly_heatmap, prices)
    safe("regime_rate_direction", chart_rate_regime, regime_tables)
    safe("regime_rate_level", chart_rate_level, regime_tables)
    safe("regime_yield_curve", chart_yield_curve_regime, regime_tables)
    safe("macro_rates", chart_macro_rates, macro)

    return charts
