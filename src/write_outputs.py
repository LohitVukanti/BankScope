"""
write_outputs.py
----------------
Generates the human-readable deliverables in the outputs/ folder:
  - executive_summary.md   (project overview, methodology, findings, limitations)
  - interview_guide.md     (how to talk about the project in interviews)
  - resume_bullets.md      (ready-to-paste resume + LinkedIn bullets)

It also builds the data-driven `key_findings` list that is reused on the Excel
Dashboard and Key Findings sheet, so the same numbers appear everywhere.

Every number is pulled straight from the computed tables, so nothing here is
made up. If a piece of data is missing we phrase findings generically instead.
"""

import os
from datetime import date

from fetch_data import BANKS, BENCHMARK, MACRO_SERIES, START_DATE

OUTPUT_DIR = "outputs"


def _pct(x):
    """Format a fraction as a percentage string, safe against missing values."""
    try:
        return f"{x*100:.1f}%"
    except (TypeError, ValueError):
        return "N/A"


def _num(x):
    try:
        return f"{x:.2f}"
    except (TypeError, ValueError):
        return "N/A"


def _bank_name(ticker):
    return BANKS.get(ticker, ticker)


def generate_key_findings(summary, regime_tables, macro):
    """
    Build a list of short, data-driven findings (strings). These are written to
    the Excel dashboard, the Key Findings sheet, and the executive summary.
    """
    findings = []
    if summary is not None and not summary.empty:
        bank_only = summary[summary.index.isin(BANKS.keys())]

        # Best / worst cumulative performer among the banks.
        if "Cumulative Return" in bank_only.columns and bank_only["Cumulative Return"].notna().any():
            best = bank_only["Cumulative Return"].idxmax()
            worst = bank_only["Cumulative Return"].idxmin()
            findings.append(
                f"{_bank_name(best)} ({best}) had the highest cumulative return "
                f"({_pct(bank_only.loc[best, 'Cumulative Return'])}), while "
                f"{_bank_name(worst)} ({worst}) had the lowest "
                f"({_pct(bank_only.loc[worst, 'Cumulative Return'])}) since {START_DATE[:4]}."
            )

        # Benchmark comparison.
        if BENCHMARK in summary.index and "Cumulative Return" in summary.columns:
            spy_ret = summary.loc[BENCHMARK, "Cumulative Return"]
            beat = bank_only["Cumulative Return"] > spy_ret
            n_beat = int(beat.sum())
            findings.append(
                f"{n_beat} of {len(bank_only)} banks beat the SPY market benchmark "
                f"(SPY cumulative return: {_pct(spy_ret)}) over the full period."
            )

        # Volatility / risk.
        if "Annualized Volatility" in bank_only.columns and bank_only["Annualized Volatility"].notna().any():
            most_vol = bank_only["Annualized Volatility"].idxmax()
            least_vol = bank_only["Annualized Volatility"].idxmin()
            findings.append(
                f"{_bank_name(most_vol)} ({most_vol}) was the most volatile bank "
                f"({_pct(bank_only.loc[most_vol, 'Annualized Volatility'])} annualized), "
                f"and {_bank_name(least_vol)} ({least_vol}) the least "
                f"({_pct(bank_only.loc[least_vol, 'Annualized Volatility'])})."
            )

        # Beta.
        if "Beta vs SPY" in bank_only.columns and bank_only["Beta vs SPY"].notna().any():
            avg_beta = bank_only["Beta vs SPY"].mean()
            high_beta = bank_only["Beta vs SPY"].idxmax()
            findings.append(
                f"Bank betas averaged {_num(avg_beta)} vs SPY, meaning the group "
                f"tends to move {'more' if avg_beta > 1 else 'less'} than the broad "
                f"market; {_bank_name(high_beta)} ({high_beta}) was the most "
                f"market-sensitive (beta {_num(bank_only.loc[high_beta, 'Beta vs SPY'])})."
            )

        # Drawdown.
        if "Max Drawdown" in bank_only.columns and bank_only["Max Drawdown"].notna().any():
            worst_dd = bank_only["Max Drawdown"].idxmin()
            findings.append(
                f"The deepest peak-to-trough loss was {_bank_name(worst_dd)} ({worst_dd}) "
                f"at {_pct(bank_only.loc[worst_dd, 'Max Drawdown'])}, a reminder of how "
                f"much bank stocks can fall in stress periods."
            )

    # Regime findings.
    yc = regime_tables.get("YieldCurve") if regime_tables else None
    if yc is not None and "All Banks Avg" in yc.columns and {"Inverted", "Normal"}.issubset(yc.index):
        inv = yc.loc["Inverted", "All Banks Avg"]
        nrm = yc.loc["Normal", "All Banks Avg"]
        findings.append(
            f"Average monthly bank returns were {_pct(inv)} during inverted-yield-curve "
            f"months vs {_pct(nrm)} during normal months "
            f"({'lower' if inv < nrm else 'higher'} when the curve was inverted)."
        )

    rd = regime_tables.get("RateDirection") if regime_tables else None
    if rd is not None and "All Banks Avg" in rd.columns and {"Rising Rates", "Falling Rates"}.issubset(rd.index):
        rise = rd.loc["Rising Rates", "All Banks Avg"]
        fall = rd.loc["Falling Rates", "All Banks Avg"]
        findings.append(
            f"Banks averaged {_pct(rise)} per month when the Fed Funds rate rose vs "
            f"{_pct(fall)} when it fell."
        )

    rec = regime_tables.get("Recession") if regime_tables else None
    if rec is not None and "All Banks Avg" in rec.columns and {"Recession", "Expansion"}.issubset(rec.index):
        r = rec.loc["Recession", "All Banks Avg"]
        e = rec.loc["Expansion", "All Banks Avg"]
        findings.append(
            f"During NBER recession months banks averaged {_pct(r)} per month vs "
            f"{_pct(e)} during expansions."
        )

    if not findings:
        findings.append("Data was insufficient to compute findings; re-run with a working connection.")
    return findings


def write_executive_summary(summary, regime_tables, macro, key_findings):
    """Write outputs/executive_summary.md."""
    today = date.today().isoformat()
    bank_list = ", ".join(f"{name} ({t})" for t, name in BANKS.items())
    macro_list = "\n".join(f"- **{code}** - {name}" for code, name in MACRO_SERIES.items())
    findings_md = "\n".join(f"{i}. {f}" for i, f in enumerate(key_findings, 1))

    text = f"""# Executive Summary
**Bank & Macro Risk Analysis: U.S. Bank Performance Across Interest Rate Environments**

*Generated: {today}. Educational analysis only - not investment advice.*

## Project Overview
This project studies how six large U.S. banks performed across different
interest-rate and macroeconomic environments from {START_DATE} to the present.
It combines daily stock price data with macroeconomic indicators to describe
(not predict) how bank stocks behaved when rates rose or fell, when the yield
curve inverted, and during recessions. The banks analyzed are: {bank_list}.
Performance is compared against the {BENCHMARK} market benchmark (S&P 500).

## Methodology
1. **Data collection** - Daily adjusted prices were pulled with `yfinance`;
   macroeconomic series were pulled from FRED with `pandas_datareader`.
2. **Returns** - Daily and monthly simple returns were computed from prices.
3. **Risk / performance metrics** - For each ticker we computed cumulative
   return, annualized return, annualized volatility, beta and correlation vs
   SPY, maximum drawdown, and best/worst months.
4. **Macro regimes** - Each month was labeled by rate direction (rising vs
   falling Fed Funds), rate level (high vs low vs the median), yield-curve shape
   (inverted vs normal 10Y-2Y spread), and recession status (NBER indicator).
5. **Regime comparison** - Average monthly bank returns were compared across
   each regime bucket.
6. **Reporting** - Results were exported to an Excel dashboard, PNG charts, and
   these markdown write-ups.

## Data Sources
- **Stock / ETF prices:** Yahoo Finance via the `yfinance` library.
- **Macroeconomic data:** Federal Reserve Economic Data (FRED), St. Louis Fed,
  via `pandas_datareader`. Series used:
{macro_list}

## Key Findings
{findings_md}

## Limitations
- **Descriptive, not predictive.** All results describe what already happened.
  Past regime behavior does not forecast future returns.
- **Correlation is not causation.** Banks moving differently across rate regimes
  does not prove rates *caused* those moves; many factors move together.
- **Small samples in some regimes.** Recessions and yield-curve inversions are
  rare, so those averages rest on relatively few months.
- **Survivorship / scope.** Only six large surviving banks are studied; the
  results do not represent the whole banking sector.
- **Data vendor quirks.** Yahoo and FRED data can be revised or have gaps; the
  pipeline skips missing pieces rather than inventing data.

## What I Learned
- How to source, clean, and align market and macro data from two different APIs.
- The meaning of core risk metrics (beta, volatility, drawdown) and how to
  compute them from first principles.
- How the yield curve and interest-rate cycle relate to bank stock behavior.
- How to package an analysis into a clean Excel dashboard and written summary
  that a non-technical stakeholder could read.
"""
    path = os.path.join(OUTPUT_DIR, "executive_summary.md")
    with open(path, "w") as f:
        f.write(text)
    print(f"[OK]   Wrote {path}")
    return path


def write_interview_guide():
    """Write outputs/interview_guide.md."""
    text = f"""# Interview Guide
*How to talk about the Bank & Macro Risk Analysis project.*

## 60-Second Explanation
"I built a Python and Excel project that analyzes how six big U.S. banks - JPMorgan,
Citi, Bank of America, Goldman Sachs, Morgan Stanley, and Wells Fargo - performed
across different interest-rate and macro environments since 2015. I pulled daily
prices from Yahoo Finance and macro data like the Fed Funds rate, the 10Y-2Y yield
spread, CPI, unemployment, and the NBER recession flag from FRED. I calculated risk
and performance metrics - cumulative and annualized return, volatility, beta versus
the S&P 500, and maximum drawdown - and then I tagged every month as rising vs
falling rates, high vs low rates, inverted vs normal yield curve, and recession vs
expansion, and compared average bank returns in each. Everything is exported to a
formatted Excel dashboard with charts. It's a descriptive risk analysis - I'm
careful not to claim it predicts the market."

## Explaining the Core Concepts
- **Beta:** How sensitive a stock is to the overall market. Beta of 1.3 means when
  the market moves 1%, the stock has historically moved about 1.3%. Banks are
  cyclical, so their betas are often above 1. Formula: covariance(stock, market)
  divided by variance(market).
- **Volatility:** How bumpy returns are - the standard deviation of returns. I
  annualize daily volatility by multiplying by the square root of 252 (trading
  days). Higher volatility means more risk/uncertainty.
- **Drawdown / Max Drawdown:** The percentage drop from a previous peak. Max
  drawdown is the worst such drop in the period. It answers "what's the biggest
  loss I'd have ridden through?" - a very intuitive risk measure.
- **Yield curve (10Y-2Y spread):** The 10-year Treasury yield minus the 2-year.
  Normally positive. When it goes negative ("inverted"), short rates are above
  long rates - historically associated with late-cycle conditions. Inversion
  also pressures bank net interest margins, since banks borrow short and lend long.
- **Interest-rate sensitivity:** Banks earn money on the spread between what they
  pay for funding and what they earn on loans. Rising rates can help margins but
  can also slow loan demand and hurt bond portfolios, so the relationship isn't
  one-directional - which is exactly why I looked at it empirically by regime.

## Likely Interview Questions & Strong Answers
**Q: Why these metrics?**
A: They cover the two things investors care about - return and risk. Cumulative and
annualized return show growth; volatility, beta, and drawdown show how risky that
growth was. Together they let you compare banks on a risk-adjusted basis.

**Q: What did you find about the yield curve?**
A: I compared average monthly bank returns in inverted vs normal-curve months. I
report the actual numbers from my data rather than assuming - the point of the
project was to measure it, not guess. (Pull the figure from executive_summary.md.)

**Q: How do you know your data is right?**
A: I pull from reputable free sources (Yahoo Finance, FRED), save the raw files so
results are reproducible, and the code skips or warns on missing data instead of
fabricating it. I also sanity-check counts per regime so I don't over-read tiny
samples.

**Q: What would you do with more time?**
A: Add net interest margin and bank fundamentals from filings, compute
risk-adjusted ratios like Sharpe, and test regime definitions for robustness.

**Q: Does this predict bank stock returns?**
A: No - and I'm deliberate about that. It's a historical, descriptive study. I
group past months into regimes and report realized averages. I don't model or
forecast future prices.

## How to Avoid Overclaiming
- Say "associated with" or "historically," never "causes" or "will."
- Call it a "descriptive risk/performance analysis," not a "model" or "strategy."
- Acknowledge small samples (recessions, inversions are rare).
- Emphasize correlation is not causation when discussing regimes.
- Never frame it as a trading signal or a prediction.
"""
    path = os.path.join(OUTPUT_DIR, "interview_guide.md")
    with open(path, "w") as f:
        f.write(text)
    print(f"[OK]   Wrote {path}")
    return path


def write_resume_bullets():
    """Write outputs/resume_bullets.md."""
    text = """# BankScope - Resume & LinkedIn Bullets
*Honest, non-exaggerated bullets. Replace any bracketed figures with the real
numbers from your run (see executive_summary.md or the Excel Dashboard).*

## Finance / Banking Resume (3 bullets)
- Built **BankScope**, a Python and Excel analytics project comparing six major
  U.S. banks (JPM, C, BAC, GS, MS, WFC) against the S&P 500 on cumulative and
  annualized return, volatility, and market beta over a 2015-present sample.
- Constructed an interest-rate and macro **regime framework** from FRED data (Fed
  Funds rate, 10Y-2Y yield spread, NBER recessions) to compare how average bank
  returns differed across rising vs falling rates and inverted vs normal yield
  curves, while explicitly flagging small-sample regimes.
- Produced a finance-style **Excel dashboard** and written research notes that
  translate the metrics into plain-English, recruiter-readable summaries.

## Data / Risk Analytics Resume (3 bullets)
- Engineered an end-to-end **Python data pipeline** (yfinance + pandas_datareader)
  to ingest, clean, and align market and macroeconomic time series, with robust
  handling of missing data and reproducible raw/processed data layers.
- Computed core **risk metrics** from first principles - annualized volatility,
  beta, correlation, and maximum drawdown - across seven assets and 2,500+ trading
  days using pandas and numpy.
- Automated reporting with **matplotlib charts**, a multi-sheet formatted Excel
  workbook, and an interactive **Streamlit + Plotly dashboard**, turning a manual
  analysis into a single reproducible run.

## AI / Product Resume (2 bullets)
- Used AI-assisted development to design and ship a multi-module analytics
  application end to end, while retaining full ownership of the finance logic,
  metric definitions, and careful non-promotional wording.
- Designed an interactive **Streamlit** product with seven task-focused tabs
  (overview, peer comparison, scenario analysis, research notes, methodology, and a
  download center), prioritizing clarity, reliability, and honest framing over
  unnecessary complexity.

## Shorter LinkedIn project descriptions
- **Version A:** BankScope - a Python + Streamlit + Excel platform measuring how six
  major U.S. banks performed across interest-rate and recession regimes since 2015,
  with risk metrics (beta, volatility, drawdown) and a polished dashboard.
  Descriptive risk analysis, not market prediction.
- **Version B:** Built an automated pipeline pulling market data (yfinance) and macro
  data (FRED) to compare six U.S. banks vs the S&P 500, tag each month by rate and
  yield-curve regime, and present it in an interactive dashboard and Excel workbook.
"""
    path = os.path.join(OUTPUT_DIR, "resume_bullets.md")
    with open(path, "w") as f:
        f.write(text)
    print(f"[OK]   Wrote {path}")
    return path


def write_all_outputs(summary, regime_tables, macro):
    """Generate findings + all three markdown deliverables. Returns key_findings."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    key_findings = generate_key_findings(summary, regime_tables, macro)
    write_executive_summary(summary, regime_tables, macro, key_findings)
    write_interview_guide()
    write_resume_bullets()
    return key_findings
