# BankScope
### U.S. Bank Performance & Macro Risk Intelligence Platform

A Python + Excel + Streamlit analytics platform that studies how six major U.S.
banks performed across different interest-rate and macroeconomic regimes since
2015. It pulls real market and macroeconomic data, computes standard
risk/performance metrics, groups history into macro regimes, and presents
everything in an **interactive dashboard (BankScope)** plus a polished Excel
workbook and written research notes.

> **This is an educational analysis project, not investment advice.** It
> describes what already happened in the past. It does **not** predict prices,
> contains **no buy/sell/hold recommendations**, and is **not** a trading strategy.

---

## Key features
- **Interactive BankScope dashboard** (Streamlit + Plotly) with 7 tabs: Overview,
  Bank Detail, Peer Comparison, Scenario Analysis, Research Notes, Methodology,
  and a Download Center.
- **Head-to-head peer comparison** of any two banks with a written summary.
- **Macro scenario analysis** with a "Best Historical Performer by Regime" table
  that flags small-sample regimes.
- **Auto-generated research notes** per bank, written in careful historical wording.
- **Reproducible pipeline** that saves raw + processed data and exports a
  formatted multi-sheet Excel dashboard and markdown deliverables.

---

## Screenshots

### Overview
![BankScope Overview](docs/overview.png)

### Bank Detail
![Bank Detail](docs/bank_detail.png)

### Peer Comparison
![Peer Comparison](docs/peer_comparison.png)

### Scenario Analysis
![Scenario Analysis](docs/scenario_analysis.png)

### Research Notes
![Research Notes](docs/research_notes.png)

### Download Center
![Download Center](docs/download_center.png)

---

## What the project does
- Downloads daily prices for **6 banks** and the **SPY** market benchmark:
  - `JPM` JPMorgan Chase, `C` Citigroup, `BAC` Bank of America,
    `GS` Goldman Sachs, `MS` Morgan Stanley, `WFC` Wells Fargo
- Downloads **macro data from FRED**: Fed Funds rate (`DFF`), 10Y/2Y Treasury
  yields (`DGS10`, `DGS2`), 10Y-2Y spread (`T10Y2Y`), CPI (`CPIAUCSL`),
  unemployment (`UNRATE`), and the NBER recession flag (`USREC`).
- Computes daily and monthly returns, summary risk metrics, and drawdowns.
- Builds **macro regime analysis**: rising vs falling rates, high vs low rates,
  inverted vs normal yield curve, and recession vs expansion.
- Generates **10 charts** and a multi-sheet **Excel dashboard**.
- Writes an **executive summary**, an **interview guide**, and **resume bullets**.

## Why it's relevant to finance / banking / risk internships
Banks are highly sensitive to interest rates and the macro cycle. This project
shows you can:
- Source and clean real market + macro data from two different APIs.
- Compute and explain core risk metrics (beta, volatility, drawdown).
- Connect markets to macroeconomics (the yield curve, the rate cycle, recessions).
- Communicate results in a clean, recruiter-friendly Excel dashboard and writeup.

These skills align with the analytical, communication, and technical work common in finance, banking, risk, data, and business analyst internships.

---

## Installation
Requires Python 3.9+.

```bash
# (optional) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# install dependencies
pip install -r requirements.txt
```

## How to run

### 1. Run the analysis pipeline (required first step)
From the project root:

```bash
python src/run_analysis.py
```

To force a fresh download instead of using cached CSVs in `data/raw/`:

```bash
python src/run_analysis.py --refresh
```

The script downloads data, runs every step, and prints progress. It needs an
internet connection on the first run.

### 2. Launch the interactive dashboard
After the pipeline has run at least once (so the CSVs exist), start the
**BankScope** dashboard:

```bash
streamlit run app.py
```

This opens an interactive web app in your browser. It only **reads** the files
the pipeline already created - it does **not** re-download data. If files are
missing it shows "Run `python src/run_analysis.py` first." and lists them.

### What the dashboard shows (7 tabs)
- **Overview** - KPI cards for the selected bank (cumulative/annualized return,
  volatility, beta, correlation, max drawdown, best/worst month) plus an
  all-banks snapshot table.
- **Bank Detail** - interactive Plotly charts: cumulative return vs SPY,
  drawdown over time, and monthly returns (filtered by the date range).
- **Peer Comparison** - pick a primary and a comparison bank for a side-by-side
  table and written summary, plus all-banks bar charts.
- **Scenario Analysis** - macro environment charts, average bank returns by
  regime, and a "Best Historical Performer by Regime" table with small-sample
  warnings.
- **Research Notes** - an auto-generated, carefully worded historical research
  note for the selected bank.
- **Methodology** - data sources, metric definitions, and limitations.
- **Download Center** - download the Excel workbook and markdown deliverables.

The sidebar has a primary-bank selector, a comparison-bank selector, a date-range
selector (affects time-series charts), a regime-view selector, and a reminder
that this is historical analysis, not investment advice.

---

## Files that get generated
| Path | What it is |
| --- | --- |
| `data/raw/stock_prices.csv` | Raw downloaded prices |
| `data/raw/macro_data.csv` | Raw downloaded FRED macro series |
| `data/processed/daily_returns.csv` | Daily returns |
| `data/processed/monthly_returns.csv` | Monthly returns |
| `data/processed/drawdowns.csv` | Drawdown series per ticker |
| `data/processed/summary_metrics.csv` | Summary metrics table |
| `data/processed/regime_analysis.csv` | Regime comparison table |
| `outputs/charts/*.png` | All charts |
| `outputs/bank_macro_dashboard.xlsx` | The formatted Excel dashboard |
| `outputs/executive_summary.md` | Project overview + findings |
| `outputs/interview_guide.md` | How to explain it in interviews |
| `outputs/resume_bullets.md` | Ready-to-use resume/LinkedIn bullets |
| `outputs/project_summary_for_recruiters.md` | Portfolio/recruiter-facing summary |
| `outputs/project_walkthrough.md` | Step-by-step guide to learn & explain the project |

### Excel workbook sheets
`Dashboard`, `Summary Metrics`, `Daily Prices`, `Daily Returns`,
`Monthly Returns`, `Drawdowns`, `Macro Data`, `Regime Analysis`, `Key Findings`.

---

## What each metric means
- **Cumulative Return** - total growth over the whole period (e.g. +150%).
- **Annualized Return** - that growth expressed as a per-year rate.
- **Annualized Volatility** - how bumpy returns are (risk); daily std-dev scaled
  by √252.
- **Beta vs SPY** - market sensitivity. Beta > 1 moves more than the market;
  < 1 moves less. Formula: covariance(stock, market) / variance(market).
- **Correlation with SPY** - how tightly the stock moves with the market (-1 to +1).
- **Max Drawdown** - the worst peak-to-trough percentage loss in the period.
- **Best / Worst Month** - the single best and worst calendar-month returns.
- **Yield curve (10Y-2Y)** - long minus short Treasury yields; negative =
  "inverted," historically a late-cycle signal and a headwind for bank margins.

---

## Key limitations
- **Descriptive, not predictive.** Past regime behavior does not forecast returns.
- **Correlation is not causation.** Regime differences don't prove rates *caused*
  the moves.
- **Small samples.** Recessions and inversions are rare, so those averages rest
  on few months.
- **Scope.** Only six large surviving banks vs one benchmark; not the whole sector.
- **Vendor data quirks.** Yahoo/FRED data can have gaps or revisions; the pipeline
  skips missing data rather than fabricating it.

---

## Project structure
```
bank-macro-risk-analysis/
  README.md
  requirements.txt
  app.py            # interactive Streamlit dashboard (run after the pipeline)
  .gitignore
  data/
    raw/            # raw downloaded data
    processed/      # cleaned/derived data
  outputs/
    charts/         # PNG charts
    bank_macro_dashboard.xlsx
    executive_summary.md
    interview_guide.md
    resume_bullets.md
  src/
    run_analysis.py   # entry point (run this)
    fetch_data.py     # download prices + FRED macro data
    metrics.py        # returns, risk metrics, drawdowns
    macro_analysis.py # regime labeling + comparison
    charts.py         # matplotlib charts
    export_excel.py   # formatted Excel dashboard
    write_outputs.py  # markdown deliverables
```

---

*Disclaimer: For educational purposes only. Not investment advice. No
representation is made about future performance.*
