# Interview Guide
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
