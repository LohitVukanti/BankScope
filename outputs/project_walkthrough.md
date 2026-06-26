# BankScope - Project Walkthrough (Learn & Explain It)

This guide walks through the project step by step so you can understand every part
and talk about it confidently in interviews. It is an **educational, historical
analysis** - not investment advice, not forecasting, no recommendations.

---

## 1. The big picture
BankScope answers one question with data: *how did six big U.S. banks behave,
in terms of return and risk, across different interest-rate and macro
environments since 2015?*

There are two halves:
1. **The pipeline** (`src/run_analysis.py`) - downloads data, computes metrics,
   and saves results to `data/` and `outputs/`.
2. **The dashboard** (`app.py`) - an interactive Streamlit app that reads those
   saved results and presents them.

The dashboard never re-downloads data; it just reads what the pipeline made.

---

## 2. The pipeline, step by step (`src/`)
| File | What it does |
| --- | --- |
| `fetch_data.py` | Downloads prices (yfinance) and macro data (FRED). Saves raw CSVs. Handles failures cleanly. |
| `metrics.py` | Turns prices into daily/monthly returns and computes the risk metrics and drawdowns. |
| `macro_analysis.py` | Labels each month by macro regime and averages bank returns per regime. |
| `charts.py` | Builds matplotlib PNG charts. |
| `export_excel.py` | Writes the formatted Excel dashboard. |
| `write_outputs.py` | Generates the markdown write-ups and key findings. |
| `run_analysis.py` | Runs all the above in order. |

**Talking point:** "I separated concerns into small modules - fetching, metrics,
macro logic, charts, Excel, and writeups - so each piece is easy to test and explain."

---

## 3. The metrics (know these cold)
- **Daily return** = price_today / price_yesterday - 1.
- **Cumulative return** = total growth over the whole period.
- **Annualized return** = total growth scaled to a per-year rate using 252 trading days.
- **Annualized volatility** = standard deviation of daily returns x sqrt(252). It
  measures risk / how bumpy returns are.
- **Beta vs SPY** = covariance(stock, market) / variance(market). Beta > 1 means
  the stock historically moved more than the market (banks are cyclical, so betas
  are often above 1).
- **Correlation with SPY** = how tightly the stock moves with the market (-1 to +1).
- **Max drawdown** = the worst peak-to-trough loss; "the biggest drop you'd have
  sat through."

**Talking point:** "Returns tell you reward; volatility, beta, and drawdown tell
you the risk you took to get it."

---

## 4. The macro regimes
Each month is tagged four ways using FRED data:
- **Rate direction:** did the Fed Funds rate rise or fall this month?
- **Rate level:** is the rate above or below its historical median?
- **Yield curve:** is the 10Y-2Y spread negative (inverted) or positive (normal)?
- **Recession:** is the NBER recession flag on?

Then we average each bank's monthly returns inside each bucket.

**Talking point:** "The yield curve matters for banks because they borrow short
and lend long. When the curve inverts, that spread compresses, which can pressure
net interest margins. So I measured how bank returns differed by regime instead of
assuming the relationship."

**Honesty point:** Some regimes are rare. For example, the NBER recession bucket
in this sample is essentially just 2020 (very few months), so I flag it as a
limited sample and avoid strong claims.

---

## 5. The dashboard tabs (`app.py`)
- **Overview** - KPI cards for the selected bank and an all-banks snapshot table.
- **Bank Detail** - interactive charts: cumulative return vs SPY, drawdown over
  time, monthly returns (filtered by the date range).
- **Peer Comparison** - pick a primary and a comparison bank for a side-by-side
  table and a written summary, plus all-banks bar charts.
- **Scenario Analysis** - macro charts, average bank returns by regime, and a
  "Best Historical Performer by Regime" table with small-sample warnings.
- **Research Notes** - an auto-generated, carefully worded historical note for the
  selected bank (Executive Summary, Relative Performance, Risk Profile, Market
  Sensitivity, Drawdown History, Macro Regime Takeaways, Key Limitations).
- **Methodology** - data sources, definitions, and limitations.
- **Download Center** - download the Excel workbook and markdown deliverables.

**Talking point:** "I used `@st.cache_data` so the app loads the CSVs once and
stays fast, and I gated the whole app so it shows a clear 'run the pipeline first'
message if data is missing instead of crashing."

---

## 6. How to run it
```bash
# 1. (optional) virtual environment
python -m venv .venv && source .venv/bin/activate

# 2. install dependencies
pip install -r requirements.txt

# 3. build the data + outputs
python src/run_analysis.py

# 4. launch the dashboard
streamlit run app.py
```

---

## 7. How to keep your wording safe
- Say "**historically**," "**during the sample period**," "**appeared**,"
  "**based on this dataset**."
- Never say "will," "predicts," "forecast," "should buy/sell," or "best stock."
- Call it a "**descriptive risk/performance analysis**," not a model or strategy.
- Acknowledge **correlation is not causation** and call out **small samples**.

---

## 8. Likely interview questions
- *Why beta?* It captures market sensitivity; banks are cyclical so their betas
  are often above 1.
- *What did the yield curve regime show?* Quote the actual numbers from the
  Scenario Analysis tab rather than guessing - the point was to measure it.
- *How do you know the data is right?* Reputable free sources, saved raw files for
  reproducibility, and the code warns/skips on missing data instead of inventing it.
- *Does it predict returns?* No - it's deliberately historical and descriptive.
