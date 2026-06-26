# Executive Summary
**Bank & Macro Risk Analysis: U.S. Bank Performance Across Interest Rate Environments**

*Generated: 2026-06-25. Educational analysis only - not investment advice.*

## Project Overview
This project studies how six large U.S. banks performed across different
interest-rate and macroeconomic environments from 2015-01-01 to the present.
It combines daily stock price data with macroeconomic indicators to describe
(not predict) how bank stocks behaved when rates rose or fell, when the yield
curve inverted, and during recessions. The banks analyzed are: JPMorgan Chase (JPM), Citigroup (C), Bank of America (BAC), Goldman Sachs (GS), Morgan Stanley (MS), Wells Fargo (WFC).
Performance is compared against the SPY market benchmark (S&P 500).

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
- **DFF** - Effective Federal Funds Rate
- **DGS10** - 10-Year Treasury Yield
- **DGS2** - 2-Year Treasury Yield
- **T10Y2Y** - 10Y minus 2Y Treasury Spread
- **CPIAUCSL** - Consumer Price Index (CPI)
- **UNRATE** - Unemployment Rate
- **USREC** - NBER Recession Indicator

## Key Findings
1. Morgan Stanley (MS) had the highest cumulative return (678.2%), while Wells Fargo (WFC) had the lowest (113.3%) since 2015.
2. 3 of 6 banks beat the SPY market benchmark (SPY cumulative return: 332.7%) over the full period.
3. Citigroup (C) was the most volatile bank (32.7% annualized), and JPMorgan Chase (JPM) the least (27.0%).
4. Bank betas averaged 1.22 vs SPY, meaning the group tends to move more than the broad market; Morgan Stanley (MS) was the most market-sensitive (beta 1.33).
5. The deepest peak-to-trough loss was Wells Fargo (WFC) at -64.5%, a reminder of how much bank stocks can fall in stress periods.
6. Average monthly bank returns were 2.3% during inverted-yield-curve months vs 1.4% during normal months (higher when the curve was inverted).
7. Banks averaged -0.1% per month when the Fed Funds rate rose vs 2.5% when it fell.
8. During NBER recession months banks averaged -7.1% per month vs 1.6% during expansions.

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
