# BankScope - Project Summary for Recruiters
**U.S. Bank Performance & Macro Risk Intelligence Platform**

*Educational analysis only - not investment advice. No forecasting or recommendations.*

## One-line pitch
BankScope is a Python + Streamlit analytics platform that compares six major U.S.
banks across returns, risk, drawdowns, market sensitivity, and macroeconomic
regimes, then packages the results into an interactive dashboard, an Excel
workbook, and written research notes.

## What it does
- Pulls **real data**: daily prices from Yahoo Finance (`yfinance`) and
  macroeconomic series from FRED (`pandas_datareader`) - Fed Funds rate, the
  10Y-2Y Treasury spread, CPI, unemployment, and the NBER recession indicator.
- Computes standard finance metrics for **JPM, C, BAC, GS, MS, WFC vs SPY**:
  cumulative & annualized return, annualized volatility, beta and correlation vs
  the market, maximum drawdown, and best/worst months.
- Labels every month by **macro regime** (rising vs falling rates, high vs low
  rates, inverted vs normal yield curve, recession vs expansion) and compares
  average bank returns in each.
- Presents everything in an **interactive Streamlit dashboard** (BankScope) with
  a head-to-head peer comparison tool, scenario analysis, auto-generated research
  notes, a methodology section, and a download center.
- Also exports a **formatted Excel dashboard** and markdown write-ups.

## Why it's relevant to finance / banking / risk / data roles
- **Banking domain knowledge:** connects bank stock behavior to interest rates
  and the yield curve - core to how banks actually make money.
- **Risk analytics:** computes beta, volatility, drawdown, and correlation from
  first principles.
- **Data engineering:** an end-to-end pipeline that ingests, cleans, and aligns
  two different data sources with robust handling of missing data.
- **Communication:** turns analysis into a recruiter-friendly dashboard, an Excel
  deliverable, and plain-English research notes - the "explain it to a
  stakeholder" skill employers want.

## Tech stack
Python, pandas, numpy, yfinance, pandas_datareader, matplotlib, XlsxWriter,
Streamlit, Plotly. Everything runs locally and free.

## How to run (two commands)
```bash
python src/run_analysis.py     # builds the data + Excel + charts + write-ups
streamlit run app.py           # launches the interactive BankScope dashboard
```

## Key strengths to highlight in conversation
- It is **honest about limitations**: it flags small-sample regimes, avoids
  causal claims, and never predicts or recommends.
- It is **reproducible**: raw data is saved, and the dashboard reads cached
  outputs rather than re-downloading.
- It is **end-to-end**: from raw APIs to a polished, interview-ready deliverable.

## Limitations (stated up front)
Descriptive history only; correlation is not causation; some macro regimes have
few months; only six large surviving banks are studied; vendor data can be
revised. This is an educational project and **not investment advice**.
