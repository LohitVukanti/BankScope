"""
app.py
------
BankScope - U.S. Bank Performance & Macro Risk Intelligence Platform

An interactive Streamlit + Plotly front-end for the "Bank & Macro Risk Analysis"
project. It READS the files produced by `python src/run_analysis.py` (processed
CSVs in data/processed and raw CSVs in data/raw). It does NOT re-download data.
If required files are missing it tells you to run the pipeline first.

Run it with:
    streamlit run app.py

This is a HISTORICAL performance and risk analytics platform. It is NOT
investment advice, it does NOT forecast returns, and it contains no buy/sell/hold
recommendations or trading signals.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Banks we analyze (ticker -> readable name) and the market benchmark.
BANKS = {
    "JPM": "JPMorgan Chase",
    "C": "Citigroup",
    "BAC": "Bank of America",
    "GS": "Goldman Sachs",
    "MS": "Morgan Stanley",
    "WFC": "Wells Fargo",
}
BENCHMARK = "SPY"

# A regime bucket with fewer months than this is flagged as a small sample,
# so we avoid making strong claims about it.
SMALL_SAMPLE_MONTHS = 12

# A consistent, professional Plotly look across every chart.
PLOTLY_TEMPLATE = "plotly_white"
BRAND_BLUE = "#0d47a1"
BRAND_ORANGE = "#ff8f00"

# All paths are built from this file's location so the app works no matter
# where Streamlit is launched from.
ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"

# Files the dashboard relies on. (key -> path)
REQUIRED_FILES = {
    "prices": RAW_DIR / "stock_prices.csv",
    "summary": PROCESSED_DIR / "summary_metrics.csv",
    "daily": PROCESSED_DIR / "daily_returns.csv",
    "monthly": PROCESSED_DIR / "monthly_returns.csv",
    "drawdowns": PROCESSED_DIR / "drawdowns.csv",
    "macro": PROCESSED_DIR / "macro_clean.csv",
}
REGIME_FILE = PROCESSED_DIR / "regime_analysis.csv"

# Downloadable deliverables (label -> (path, mime)).
DOWNLOADS = {
    "Excel dashboard (.xlsx)": (OUTPUT_DIR / "bank_macro_dashboard.xlsx",
                                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "Executive summary (.md)": (OUTPUT_DIR / "executive_summary.md", "text/markdown"),
    "Interview guide (.md)": (OUTPUT_DIR / "interview_guide.md", "text/markdown"),
    "Interview talking points (.md)": (OUTPUT_DIR / "interview_talking_points.md", "text/markdown"),
    "Resume bullets (.md)": (OUTPUT_DIR / "resume_bullets.md", "text/markdown"),
    "Recruiter summary (.md)": (OUTPUT_DIR / "project_summary_for_recruiters.md", "text/markdown"),
    "Project walkthrough (.md)": (OUTPUT_DIR / "project_walkthrough.md", "text/markdown"),
}

st.set_page_config(
    page_title="BankScope",
    page_icon="🏦",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Small formatting helpers
# ---------------------------------------------------------------------------

def pct(x, digits=1):
    """Format a fraction (0.18) as a percent string ('18.0%')."""
    try:
        return f"{x * 100:.{digits}f}%"
    except (TypeError, ValueError):
        return "N/A"


def num(x, digits=2):
    try:
        return f"{x:.{digits}f}"
    except (TypeError, ValueError):
        return "N/A"


def style_fig(fig, height=360, y_is_percent=False, y_title=None, x_title="Date"):
    """Apply one consistent, clean layout to every Plotly figure."""
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        height=height,
        margin=dict(t=50, b=30, l=10, r=10),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    if y_title:
        fig.update_yaxes(title_text=y_title)
    if x_title:
        fig.update_xaxes(title_text=x_title)
    if y_is_percent:
        fig.update_yaxes(tickformat=".0%")
    return fig


# ---------------------------------------------------------------------------
# Data loading (cached so the app stays fast)
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def load_csv(path, date_index=True):
    """Load a CSV, optionally parsing the first column as a date index."""
    if date_index:
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        df.index.name = "Date"
    else:
        df = pd.read_csv(path, index_col=0)
    return df


def missing_files():
    """Return a list of required files that do not exist yet."""
    return [str(p.relative_to(ROOT)) for p in REQUIRED_FILES.values() if not p.exists()]


@st.cache_data(show_spinner=False)
def load_regime():
    """
    Load the regime analysis table. If the saved CSV is missing, rebuild it from
    monthly returns + macro using the project's own modules. Returns a DataFrame
    or None if it cannot be produced.
    """
    if REGIME_FILE.exists():
        return pd.read_csv(REGIME_FILE)
    try:
        import sys
        sys.path.insert(0, str(ROOT / "src"))
        import macro_analysis  # noqa: E402
        monthly = load_csv(REQUIRED_FILES["monthly"])
        macro = load_csv(REQUIRED_FILES["macro"])
        tables = macro_analysis.build_regime_analysis(monthly, macro)
        return tables.get("Combined")
    except Exception:
        return None


@st.cache_data(show_spinner=False)
def load_regime_counts():
    """
    Compute how many months fall into each regime bucket, so we can flag small
    samples. Returns a flat dict like {'Recession': 2, 'Normal': 113, ...} or {}.
    """
    try:
        import sys
        sys.path.insert(0, str(ROOT / "src"))
        import macro_analysis  # noqa: E402
        macro = load_csv(REQUIRED_FILES["macro"])
        monthly_macro = macro_analysis.build_monthly_macro(macro)
        labels = macro_analysis.label_regimes(monthly_macro)
        nested = macro_analysis.count_regime_months(labels)
        flat = {}
        for buckets in nested.values():
            for bucket, count in buckets.items():
                flat[bucket] = int(count)
        return flat
    except Exception:
        return {}


@st.cache_data(show_spinner=False)
def load_text(filename):
    """Read a markdown/text file from outputs/, or return None if missing."""
    path = OUTPUT_DIR / filename
    return path.read_text() if path.exists() else None


# ---------------------------------------------------------------------------
# Light recomputation helpers (so the date filter is meaningful)
# ---------------------------------------------------------------------------

def cumulative_growth(returns):
    """Turn a returns DataFrame/Series into a growth-of-$1 curve."""
    return (1 + returns).cumprod()


def drawdown_from_returns(returns):
    """Compute a drawdown series from a returns Series (always <= 0)."""
    growth = (1 + returns).cumprod()
    return growth / growth.cummax() - 1


# Map the regime "Regime Type" codes and bucket names to friendly labels.
REGIME_TYPE_TITLES = {
    "RateDirection": "Rising vs Falling Rates",
    "RateLevel": "High vs Low Rate Periods",
    "YieldCurve": "Inverted vs Normal Yield Curve",
    "Recession": "Recession vs Expansion",
}
BUCKET_DISPLAY = {
    "Inverted": "Inverted Yield Curve",
    "Normal": "Normal Yield Curve",
}


def bucket_label(name):
    return BUCKET_DISPLAY.get(name, name)


# ===========================================================================
# Header + file gate
# ===========================================================================

st.title("🏦 BankScope")
st.subheader("U.S. Bank Performance & Macro Risk Intelligence Platform")
st.caption(
    "Historical analytics platform comparing major U.S. banks across returns, "
    "volatility, drawdowns, market sensitivity, and macroeconomic regimes."
)

_missing = missing_files()
if _missing:
    st.error(
        "**Run `python src/run_analysis.py` first.**\n\n"
        "The following required files are missing:\n\n"
        + "\n".join(f"- `{m}`" for m in _missing)
    )
    st.stop()

# Load everything once (cached).
prices = load_csv(REQUIRED_FILES["prices"])
summary = load_csv(REQUIRED_FILES["summary"], date_index=False)
daily = load_csv(REQUIRED_FILES["daily"])
monthly = load_csv(REQUIRED_FILES["monthly"])
drawdowns = load_csv(REQUIRED_FILES["drawdowns"])
macro = load_csv(REQUIRED_FILES["macro"])
regime = load_regime()
regime_counts = load_regime_counts()

available_banks = [t for t in BANKS if t in prices.columns]
bank_only_summary = summary[summary.index.isin(BANKS.keys())]


# ===========================================================================
# Sidebar
# ===========================================================================

st.sidebar.title("BankScope Controls")

selected_bank = st.sidebar.selectbox(
    "Primary bank",
    options=available_banks,
    format_func=lambda t: f"{t} - {BANKS.get(t, t)}",
)

# Comparison bank list excludes the primary bank so the two are always different.
comparison_bank = st.sidebar.selectbox(
    "Comparison bank (Peer Comparison tab)",
    options=[t for t in available_banks if t != selected_bank] or available_banks,
    format_func=lambda t: f"{t} - {BANKS.get(t, t)}",
)

min_date = prices.index.min().date()
max_date = prices.index.max().date()
date_range = st.sidebar.date_input(
    "Date range (affects time-series charts)",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

regime_focus = st.sidebar.selectbox(
    "Regime view (Scenario Analysis tab)",
    options=["All regimes", "Rate Direction", "Rate Level", "Yield Curve", "Recession"],
)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Historical analysis only.** BankScope describes how banks behaved in the "
    "past across macro environments. It is **not investment advice**, contains "
    "**no buy/sell recommendations**, and does **not** forecast future returns."
)

# Apply the date filter to the time-series tables.
prices_f = prices.loc[(prices.index.date >= start_date) & (prices.index.date <= end_date)]
daily_f = daily.loc[(daily.index.date >= start_date) & (daily.index.date <= end_date)]
monthly_f = monthly.loc[(monthly.index.date >= start_date) & (monthly.index.date <= end_date)]
macro_f = macro.loc[(macro.index.date >= start_date) & (macro.index.date <= end_date)]


# ===========================================================================
# Shared text builders (used by Research Notes + summaries)
# ===========================================================================

def regime_takeaways_for_bank(ticker):
    """
    Return a list of plain-English lines describing the best/worst regime bucket
    for a bank, with small-sample caveats. Empty list if regime data is missing.
    """
    lines = []
    if regime is None or ticker not in regime.columns:
        return lines
    for rtype, title in REGIME_TYPE_TITLES.items():
        block = regime[regime["Regime Type"] == rtype]
        if block.empty:
            continue
        best = block.loc[block[ticker].idxmax()]
        worst = block.loc[block[ticker].idxmin()]
        best_n = regime_counts.get(best["Regime"], None)
        worst_n = regime_counts.get(worst["Regime"], None)
        caveat = ""
        if best_n is not None and best_n < SMALL_SAMPLE_MONTHS:
            caveat = f" (limited sample: {best_n} months)"
        lines.append(
            f"- By **{title.lower()}**, average monthly returns were historically "
            f"highest during **{bucket_label(best['Regime'])}** "
            f"({pct(best[ticker])}) and lowest during "
            f"**{bucket_label(worst['Regime'])}** ({pct(worst[ticker])}){caveat}."
        )
    return lines


def build_research_note(ticker):
    """Build a structured, careful historical research note (dict of sections)."""
    if ticker not in summary.index:
        return {}
    row = summary.loc[ticker]
    name = BANKS.get(ticker, ticker)

    # Peer comparisons (banks only).
    median_cum = bank_only_summary["Cumulative Return"].median()
    median_vol = bank_only_summary["Annualized Volatility"].median()
    median_dd = bank_only_summary["Max Drawdown"].median()
    cum_rank = int(bank_only_summary["Cumulative Return"].rank(ascending=False)[ticker])
    n_banks = len(bank_only_summary)

    out_under = "outperformed" if row["Cumulative Return"] >= median_cum else "underperformed"
    vol_word = "higher" if row["Annualized Volatility"] >= median_vol else "lower"
    dd_word = "deeper" if row["Max Drawdown"] <= median_dd else "shallower"

    beta = row["Beta vs SPY"]
    if beta > 1.05:
        beta_word = f"more sensitive than the market (beta {num(beta)}, above 1.0)"
    elif beta < 0.95:
        beta_word = f"less sensitive than the market (beta {num(beta)}, below 1.0)"
    else:
        beta_word = f"roughly in line with the market (beta about {num(beta)})"
    corr = row["Correlation with SPY"]
    corr_word = "strongly" if corr >= 0.7 else ("moderately" if corr >= 0.4 else "weakly")

    sections = {
        "Executive Summary": (
            f"During the sample period, and relative to peers, **{name} ({ticker})** "
            f"historically **{out_under}** the typical peer bank, ranking #{cum_rank} of "
            f"{n_banks} on cumulative return ({pct(row['Cumulative Return'])}). Based on the "
            f"available data, its annualized return was {pct(row['Annualized Return'])} with "
            f"annualized volatility of {pct(row['Annualized Volatility'])}. These figures "
            f"describe realized history only; this does not imply future performance."
        ),
        "Relative Performance": (
            f"{ticker} delivered a cumulative return of {pct(row['Cumulative Return'])} "
            f"versus a peer-group median of {pct(median_cum)}, so it appeared to "
            f"**{out_under}** peers over the sample. Its annualized return was "
            f"{pct(row['Annualized Return'])}."
        ),
        "Risk Profile": (
            f"Annualized volatility was {pct(row['Annualized Volatility'])}, which is "
            f"**{vol_word}** than the peer median of {pct(median_vol)}. Its best single "
            f"month in the sample was {pct(row['Best Month'])} and its worst was "
            f"{pct(row['Worst Month'])}, illustrating the range of monthly outcomes "
            f"observed historically."
        ),
        "Market Sensitivity": (
            f"Based on daily returns over the sample, {ticker} moved **{corr_word}** with "
            f"the SPY benchmark (correlation {num(corr)}) and was **{beta_word}**. A beta "
            f"above 1 historically means the stock tended to amplify market moves; this is "
            f"a description of past co-movement, not a forecast."
        ),
        "Drawdown History": (
            f"The worst peak-to-trough decline observed for {ticker} was "
            f"{pct(row['Max Drawdown'])}, which is **{dd_word}** than the peer median "
            f"drawdown of {pct(median_dd)}. Drawdown measures the largest loss an investor "
            f"would have sat through during the sample period."
        ),
        "Macro Regime Takeaways": "\n".join(regime_takeaways_for_bank(ticker))
        or "Regime analysis was not available for this run.",
        "Key Limitations": (
            "- This note is descriptive history, not a prediction or recommendation.\n"
            "- Correlation is not causation; regime differences do not prove rates caused "
            "the moves.\n"
            "- Some regimes (e.g. recessions, yield-curve inversions) cover few months, so "
            "those averages are noisy.\n"
            "- Only six large surviving banks versus one benchmark are studied.\n"
            "- Market/macro data can be revised or contain gaps.\n"
            "- All figures describe the past only and do not imply future performance."
        ),
    }
    return sections


# ===========================================================================
# Tabs
# ===========================================================================

(tab_overview, tab_detail, tab_peers, tab_scenario,
 tab_notes, tab_method, tab_downloads) = st.tabs([
    "Overview", "Bank Detail", "Peer Comparison", "Scenario Analysis",
    "Research Notes", "Methodology", "Download Center",
])


# ====================== TAB 1: OVERVIEW ======================
with tab_overview:
    st.subheader(f"{BANKS.get(selected_bank, selected_bank)} ({selected_bank}) - Key Metrics")
    st.caption("Metrics are calculated over the full analysis period.")

    row = summary.loc[selected_bank] if selected_bank in summary.index else None
    if row is not None:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Cumulative Return", pct(row["Cumulative Return"]))
        c2.metric("Annualized Return", pct(row["Annualized Return"]))
        c3.metric("Annualized Volatility", pct(row["Annualized Volatility"]))
        c4.metric("Beta vs SPY", num(row["Beta vs SPY"]))

        c5, c6, c7, c8 = st.columns(4)
        c5.metric("Correlation with SPY", num(row["Correlation with SPY"]))
        c6.metric("Max Drawdown", pct(row["Max Drawdown"]))
        c7.metric("Best Month", pct(row["Best Month"]))
        c8.metric("Worst Month", pct(row["Worst Month"]))

        st.markdown("##### Historical Profile")
        st.caption("A plain-English read of the metrics above. See the **Research "
                   "Notes** tab for the full analyst-style write-up.")
        _note = build_research_note(selected_bank)
        if _note:
            st.markdown(_note["Executive Summary"])

    st.markdown("---")
    st.subheader("Snapshot: All Banks vs SPY")
    # A compact, formatted table of everyone at a glance.
    show = summary.copy()
    for col in ["Cumulative Return", "Annualized Return", "Annualized Volatility",
                "Max Drawdown", "Best Month", "Worst Month"]:
        if col in show.columns:
            show[col] = show[col].map(pct)
    for col in ["Beta vs SPY", "Correlation with SPY"]:
        if col in show.columns:
            show[col] = show[col].map(num)
    st.dataframe(show, use_container_width=True)
    st.caption("Historical figures for the full sample. Not investment advice.")


# ====================== TAB 2: BANK DETAIL ======================
with tab_detail:
    st.subheader(f"{selected_bank} - Detailed Charts")
    st.caption(f"Showing {start_date} to {end_date}.")

    st.markdown("**Cumulative Return vs SPY** (growth of $1)")
    if selected_bank in daily_f.columns and BENCHMARK in daily_f.columns:
        growth = cumulative_growth(daily_f[[selected_bank, BENCHMARK]].dropna())
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=growth.index, y=growth[selected_bank], name=selected_bank,
            line=dict(width=2, color=BRAND_BLUE),
            hovertemplate="%{x|%Y-%m-%d}<br>" + selected_bank + ": $%{y:.2f}<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=growth.index, y=growth[BENCHMARK], name=BENCHMARK,
            line=dict(width=2, dash="dash", color="black"),
            hovertemplate="%{x|%Y-%m-%d}<br>SPY: $%{y:.2f}<extra></extra>"))
        st.plotly_chart(style_fig(fig, height=420, y_title="Value of $1 Invested"),
                        use_container_width=True)
    else:
        st.info("Not enough data to draw this chart.")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Drawdown Over Time**")
        if selected_bank in daily_f.columns:
            dd = drawdown_from_returns(daily_f[selected_bank].dropna())
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=dd.index, y=dd, fill="tozeroy", line=dict(color="#c62828"),
                name="Drawdown",
                hovertemplate="%{x|%Y-%m-%d}<br>Drawdown: %{y:.1%}<extra></extra>"))
            st.plotly_chart(style_fig(fig, y_is_percent=True, y_title="Drawdown"),
                            use_container_width=True)

    with col_b:
        st.markdown("**Monthly Returns**")
        if selected_bank in monthly_f.columns:
            mr = monthly_f[selected_bank].dropna()
            colors = ["#2e7d32" if v >= 0 else "#c62828" for v in mr]
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=mr.index, y=mr, marker_color=colors, name="Monthly Return",
                hovertemplate="%{x|%Y-%m}<br>Return: %{y:.1%}<extra></extra>"))
            st.plotly_chart(style_fig(fig, y_is_percent=True, y_title="Monthly Return"),
                            use_container_width=True)


# ====================== TAB 3: PEER COMPARISON ======================
with tab_peers:
    st.subheader("Head-to-Head Comparison")
    st.caption(f"Comparing **{selected_bank}** (primary) vs **{comparison_bank}** "
               "(comparison). Full-period metrics.")

    if selected_bank in summary.index and comparison_bank in summary.index:
        a, b = selected_bank, comparison_bank
        ra, rb = summary.loc[a], summary.loc[b]

        # Side-by-side table.
        metric_rows = [
            ("Cumulative Return", "pct"), ("Annualized Return", "pct"),
            ("Annualized Volatility", "pct"), ("Beta vs SPY", "num"),
            ("Correlation with SPY", "num"), ("Max Drawdown", "pct"),
            ("Best Month", "pct"), ("Worst Month", "pct"),
        ]
        table = pd.DataFrame({
            a: [pct(ra[m]) if f == "pct" else num(ra[m]) for m, f in metric_rows],
            b: [pct(rb[m]) if f == "pct" else num(rb[m]) for m, f in metric_rows],
        }, index=[m for m, _ in metric_rows])
        st.dataframe(table, use_container_width=True)

        # Written comparison summary (descriptive only).
        out = a if ra["Cumulative Return"] >= rb["Cumulative Return"] else b
        lower_vol = a if ra["Annualized Volatility"] <= rb["Annualized Volatility"] else b
        higher_beta = a if ra["Beta vs SPY"] >= rb["Beta vs SPY"] else b
        worse_dd = a if ra["Max Drawdown"] <= rb["Max Drawdown"] else b

        st.markdown("**Comparison Summary (historical)**")
        st.markdown(
            f"- Over the sample, **{out}** had the higher cumulative return "
            f"({pct(summary.loc[out, 'Cumulative Return'])}).\n"
            f"- **{lower_vol}** had the lower annualized volatility "
            f"({pct(summary.loc[lower_vol, 'Annualized Volatility'])}), i.e. steadier returns.\n"
            f"- **{higher_beta}** was more market-sensitive (higher beta, "
            f"{num(summary.loc[higher_beta, 'Beta vs SPY'])}), tending to amplify market moves.\n"
            f"- **{worse_dd}** experienced the deeper maximum drawdown "
            f"({pct(summary.loc[worse_dd, 'Max Drawdown'])}).\n"
            f"\nHistorically, this means **{out}** grew more over the period while "
            f"**{lower_vol}** delivered a smoother ride, and **{worse_dd}** would have "
            f"required sitting through a larger peak-to-trough loss. These are descriptive "
            f"observations about the past, not recommendations."
        )

    st.markdown("---")
    st.subheader("All Banks Compared")
    st.caption("Every bank (plus SPY where relevant) across the full period.")

    def peer_bar(column, title, as_percent=True, include_spy=False):
        data = summary if include_spy else bank_only_summary
        s = data[column].dropna().sort_values()
        labels = [pct(v) if as_percent else num(v) for v in s.values]
        colors = [BRAND_ORANGE if idx == selected_bank
                  else ("#90a4ae" if idx == BENCHMARK else BRAND_BLUE) for idx in s.index]
        fig = px.bar(x=s.values, y=s.index, orientation="h", title=title, text=labels)
        fig.update_traces(marker_color=colors, textposition="outside",
                          hovertemplate="%{y}: %{text}<extra></extra>")
        fig.update_layout(template=PLOTLY_TEMPLATE, height=300,
                          xaxis_title=column, yaxis_title="",
                          margin=dict(t=45, b=20, l=10, r=10), showlegend=False)
        fig.update_xaxes(tickformat=".0%" if as_percent else ".2f")
        return fig

    r1c1, r1c2 = st.columns(2)
    r1c1.plotly_chart(peer_bar("Cumulative Return", "Cumulative Return", True, True),
                      use_container_width=True)
    r1c2.plotly_chart(peer_bar("Annualized Return", "Annualized Return", True, True),
                      use_container_width=True)
    r2c1, r2c2 = st.columns(2)
    r2c1.plotly_chart(peer_bar("Annualized Volatility", "Annualized Volatility (Risk)", True, True),
                      use_container_width=True)
    r2c2.plotly_chart(peer_bar("Beta vs SPY", "Beta vs SPY (Market Sensitivity)", False),
                      use_container_width=True)
    r3c1, _ = st.columns(2)
    r3c1.plotly_chart(peer_bar("Max Drawdown", "Max Drawdown (Worst Loss)", True, True),
                      use_container_width=True)


# ====================== TAB 4: SCENARIO ANALYSIS ======================
with tab_scenario:
    st.subheader("Macro Scenario Analysis")
    st.caption("How did banks historically perform across different macro "
               "environments? Descriptive averages only - not predictions.")

    # ---- Macro environment charts ----
    st.markdown("#### Macro Environment")
    mc1, mc2 = st.columns(2)
    with mc1:
        st.markdown("**Effective Fed Funds Rate (DFF)**")
        if "DFF" in macro_f.columns:
            s = macro_f["DFF"].dropna()
            fig = px.area(x=s.index, y=s.values)
            fig.update_traces(line_color=BRAND_BLUE,
                              hovertemplate="%{x|%Y-%m-%d}<br>Rate: %{y:.2f}%<extra></extra>")
            st.plotly_chart(style_fig(fig, height=300, y_title="Rate (%)"),
                            use_container_width=True)
    with mc2:
        st.markdown("**10Y - 2Y Treasury Spread (T10Y2Y)**")
        if "T10Y2Y" in macro_f.columns:
            s = macro_f["T10Y2Y"].dropna()
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=s.index, y=s.values, line=dict(color="#c62828"),
                hovertemplate="%{x|%Y-%m-%d}<br>Spread: %{y:.2f}%<extra></extra>"))
            fig.add_hline(y=0, line_dash="dot", line_color="gray")
            st.plotly_chart(style_fig(fig, height=300, y_title="Spread (%)"),
                            use_container_width=True)
            st.caption("Below zero = inverted yield curve.")

    mc3, mc4 = st.columns(2)
    with mc3:
        st.markdown("**Unemployment Rate (UNRATE)**")
        if "UNRATE" in macro_f.columns:
            s = macro_f["UNRATE"].dropna()
            fig = px.line(x=s.index, y=s.values)
            fig.update_traces(line_color="#6a1b9a",
                              hovertemplate="%{x|%Y-%m-%d}<br>Unemployment: %{y:.1f}%<extra></extra>")
            st.plotly_chart(style_fig(fig, height=300, y_title="Rate (%)"),
                            use_container_width=True)
    with mc4:
        st.markdown("**NBER Recession Indicator (USREC)**")
        if "USREC" in macro_f.columns:
            s = macro_f["USREC"].fillna(0)
            fig = px.area(x=s.index, y=s.values)
            fig.update_traces(line_color="gray", fillcolor="rgba(120,120,120,0.4)",
                              hovertemplate="%{x|%Y-%m-%d}<br>Recession: %{y:.0f}<extra></extra>")
            st.plotly_chart(style_fig(fig, height=300, y_title="1 = Recession"),
                            use_container_width=True)

    st.markdown("---")
    st.markdown("#### Months in Each Regime (Sample Sizes)")
    st.caption("How many months fall into each bucket. Small buckets are noisy, so "
               "averages from them should be read with caution.")

    if regime_counts:
        # Show counts in the same logical order used elsewhere.
        order = ["Rising Rates", "Falling Rates", "High Rates", "Low Rates",
                 "Inverted", "Normal", "Recession", "Expansion"]
        count_rows = [{
            "Regime": bucket_label(b),
            "Months": regime_counts.get(b),
            "Note": "Limited sample - interpret with caution"
                    if regime_counts.get(b, 0) < SMALL_SAMPLE_MONTHS else "",
        } for b in order if b in regime_counts]
        st.dataframe(pd.DataFrame(count_rows), use_container_width=True, hide_index=True)

        # Explicit, plain-English caveat about recessions when months are few.
        rec_months = regime_counts.get("Recession", 0)
        if rec_months < SMALL_SAMPLE_MONTHS:
            st.warning(
                f"Recession analysis is limited because the {min_date.year}-present "
                f"sample contains few recession months (only {rec_months}). Any "
                f"recession-period averages below are illustrative, not conclusive."
            )

    st.markdown("#### Average Monthly Bank Returns by Regime")
    st.caption("Average of each bank's monthly returns within each regime, during "
               "the sample period. Descriptive only - this does not imply future performance.")

    if regime is None or regime.empty:
        st.info("Regime analysis is not available. Run `python src/run_analysis.py`.")
    else:
        focus_map = {
            "Rate Direction": ["RateDirection"], "Rate Level": ["RateLevel"],
            "Yield Curve": ["YieldCurve"], "Recession": ["Recession"],
            "All regimes": ["RateDirection", "RateLevel", "YieldCurve", "Recession"],
        }
        wanted = [w for w in focus_map.get(regime_focus, list(REGIME_TYPE_TITLES))
                  if (regime["Regime Type"] == w).any()]

        for i in range(0, len(wanted), 2):
            cols = st.columns(2)
            for j, rtype in enumerate(wanted[i:i + 2]):
                block = regime[regime["Regime Type"] == rtype].copy()
                bank_cols = [t for t in BANKS if t in block.columns]
                melted = block.melt(id_vars="Regime", value_vars=bank_cols,
                                    var_name="Bank", value_name="Avg Monthly Return")
                melted["Regime"] = melted["Regime"].map(bucket_label)
                fig = px.bar(melted, x="Bank", y="Avg Monthly Return", color="Regime",
                             barmode="group", title=REGIME_TYPE_TITLES.get(rtype, rtype))
                fig.update_traces(hovertemplate="%{x} (%{fullData.name})<br>%{y:.2%}<extra></extra>")
                fig.update_layout(template=PLOTLY_TEMPLATE, height=360,
                                  margin=dict(t=45, b=20, l=10, r=10), legend_title="")
                fig.update_yaxes(tickformat=".1%", title_text="Avg Monthly Return")
                cols[j].plotly_chart(fig, use_container_width=True)

        # ---- Best Historical Performer by Regime ----
        st.markdown("#### Best Historical Performer by Regime")
        st.caption("The bank with the highest average monthly return in each regime "
                   "during the sample. Buckets with few months are flagged.")
        rows = []
        for _, brow in regime.iterrows():
            bucket = brow["Regime"]
            bank_cols = [t for t in BANKS if t in regime.columns]
            best_bank = brow[bank_cols].astype(float).idxmax()
            n = regime_counts.get(bucket, None)
            note = ""
            if n is not None and n < SMALL_SAMPLE_MONTHS:
                note = f"Limited sample ({n} mo) - interpret with caution"
            elif n is not None:
                note = f"{n} months"
            rows.append({
                "Regime": bucket_label(bucket),
                "Best Historical Performer": f"{best_bank} ({BANKS.get(best_bank, best_bank)})",
                "Avg Monthly Return": pct(brow[best_bank]),
                "Sample Size / Note": note,
            })
        best_table = pd.DataFrame(rows)
        # Preserve a logical regime order.
        order = ["Rising Rates", "Falling Rates", "High Rates", "Low Rates",
                 "Inverted Yield Curve", "Normal Yield Curve", "Recession", "Expansion"]
        best_table["__o"] = best_table["Regime"].apply(
            lambda r: order.index(r) if r in order else 99)
        best_table = best_table.sort_values("__o").drop(columns="__o").reset_index(drop=True)
        st.dataframe(best_table, use_container_width=True)


# ====================== TAB 5: RESEARCH NOTES ======================
with tab_notes:
    st.subheader(f"Research Note - {BANKS.get(selected_bank, selected_bank)} ({selected_bank})")
    st.caption("A structured, historical research note generated from the computed "
               "metrics and regime results. No predictions or recommendations.")

    note = build_research_note(selected_bank)
    if not note:
        st.info("No metrics available for this bank.")
    else:
        for section, body in note.items():
            st.markdown(f"### {section}")
            st.markdown(body)
        st.warning(
            "Wording is intentionally careful (\"historically,\" \"during the sample "
            "period,\" \"appeared,\" \"based on this dataset\"). This is an educational "
            "analysis, not investment advice."
        )


# ====================== TAB 6: METHODOLOGY ======================
with tab_method:
    st.subheader("Why I Built This")
    st.markdown(
        "I built BankScope to better understand how major U.S. banks behave across "
        "interest-rate and macroeconomic environments. The project combines finance "
        "concepts, Python data analysis, Excel reporting, and interactive dashboarding "
        "to compare bank performance, risk, and macro sensitivity."
    )
    st.markdown("---")

    st.subheader("Methodology & Definitions")
    tickers_str = ", ".join(f"{t} ({BANKS[t]})" for t in BANKS) + f", {BENCHMARK} (benchmark)"
    st.markdown(
        f"""
**What BankScope is.** A historical analytics platform that reads the outputs of
an analysis pipeline (`python src/run_analysis.py`) and presents them
interactively. It performs no forecasting and gives no recommendations.

**Data sources**
- **Stock / ETF prices:** Yahoo Finance via the `yfinance` library (daily,
  split/dividend-adjusted closes).
- **Macroeconomic data:** FRED (Federal Reserve Economic Data) via
  `pandas_datareader` - Fed Funds rate (DFF), 10Y/2Y Treasury yields and the
  10Y-2Y spread (T10Y2Y), CPI, unemployment (UNRATE), and the NBER recession
  flag (USREC).

**Tickers analyzed**
{tickers_str}

**Date range**
{min_date} to {max_date} (the most recent data available when the pipeline last ran).

**How each number is computed**
- **Daily return** = today's price / yesterday's price - 1.
- **Monthly return** = percentage change of the last price in each month.
- **Cumulative return** = total growth over the whole period.
- **Annualized return** = total growth scaled to a per-year rate
  ((1 + total) ^ (252 / number_of_days) - 1).
- **Annualized volatility** = standard deviation of daily returns x sqrt(252).
- **Beta vs SPY** = covariance(stock, market) / variance(market). Above 1 = moves
  more than the market; below 1 = moves less.
- **Correlation with SPY** = how tightly the stock and market move together (-1 to +1).
- **Max drawdown** = worst peak-to-trough percentage loss.
- **Macro regimes** = each month is labeled by rate direction (rising/falling Fed
  Funds), rate level (above/below the median), yield-curve shape (inverted/normal
  10Y-2Y spread), and recession status (NBER). We then average monthly bank
  returns inside each bucket.

**Limitations**
- Descriptive history, **not** a prediction, forecast, or recommendation.
- **Correlation is not causation** - regime differences do not prove rates caused moves.
- Some regimes (recessions, inversions) cover **few months**, so those averages are noisy
  and are flagged in the Scenario Analysis tab.
- Only six large surviving banks vs one benchmark; not the whole sector.
- Vendor data can be revised or have gaps; the pipeline skips missing data.
"""
    )
    st.warning("Educational analysis only. **Not investment advice.** No buy/sell/hold "
               "recommendations and no forecasting.")


# ====================== TAB 7: DOWNLOAD CENTER ======================
with tab_downloads:
    st.subheader("Download Center")
    st.caption("Download the generated deliverables. Buttons appear only for files "
               "that exist - run `python src/run_analysis.py` to (re)generate them.")

    any_file = False
    for label, (path, mime) in DOWNLOADS.items():
        if path.exists():
            any_file = True
            data = path.read_bytes()
            st.download_button(
                label=f"⬇️  {label}",
                data=data,
                file_name=path.name,
                mime=mime,
                use_container_width=True,
            )
        else:
            st.caption(f"Not yet generated: `{path.name}`")

    if not any_file:
        st.info("No downloadable files found yet. Run `python src/run_analysis.py` first.")
