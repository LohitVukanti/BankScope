# BankScope - Interview Talking Points

*Educational analysis only. Not investment advice. No forecasting or recommendations.*

---

## 60-second project explanation
"I built BankScope, a Python and Streamlit analytics platform that studies how six
major U.S. banks - JPMorgan, Citi, Bank of America, Goldman Sachs, Morgan Stanley,
and Wells Fargo - performed across different interest-rate and macro environments
since 2015. I pulled daily prices from Yahoo Finance and macro data from FRED, like
the Fed Funds rate, the 10-year-minus-2-year Treasury spread, CPI, unemployment, and
the NBER recession flag. I calculated risk and performance metrics - cumulative and
annualized return, volatility, beta versus the S&P 500, correlation, and maximum
drawdown - and then I tagged every month by macro regime: rising versus falling
rates, high versus low rates, inverted versus normal yield curve, and recession
versus expansion. I compared average bank returns in each regime and packaged it all
into an interactive dashboard, an Excel workbook, and written research notes. I'm
careful to frame it as a historical, descriptive analysis - it doesn't predict prices
or give recommendations."

## 30-second project explanation
"BankScope is a Python and Streamlit dashboard that compares six big U.S. banks on
return, risk, drawdown, and market sensitivity, and shows how they historically
behaved across interest-rate and recession regimes using real data from Yahoo Finance
and FRED. It's a descriptive risk-analytics project - not a forecasting or trading
tool."

---

## 5 likely interview questions and answers

**1. What does this project actually show?**
"Historically, during the 2015-present sample, how six large banks compared on
return and risk, and how their average monthly returns differed across macro
regimes. It's descriptive - I measure what happened rather than predict what will."

**2. Why did you pick these metrics?**
"They cover reward and risk together. Cumulative and annualized return show growth;
volatility, beta, and max drawdown show the risk taken to get it. Correlation and
beta connect each bank to the broader market."

**3. What did the yield-curve regime tell you?**
"I compared average monthly bank returns in inverted versus normal-curve months and
reported the actual numbers from the data rather than assuming. The point of the
project was to measure that relationship, and to flag that inverted months are a
smaller sample."

**4. How do you know the data and results are reliable?**
"I use reputable free sources - Yahoo Finance and FRED - save the raw files so the
analysis is reproducible, and the code skips or warns on missing data instead of
fabricating it. I also display the number of months in each regime so I don't
over-read small samples."

**5. What would you add with more time?**
"Bank fundamentals like net interest margin from filings, a risk-adjusted measure
like the Sharpe ratio, and robustness checks on how I define each regime."

---

## How to explain key concepts

**Beta:** "Beta measures how sensitive a stock is to the overall market. A beta of
1.3 means that, historically, when the market moved 1%, the stock moved about 1.3%.
Banks are cyclical, so their betas are often above 1. It's covariance of the stock
with the market divided by the variance of the market."

**Max drawdown:** "Max drawdown is the largest peak-to-trough drop over the period -
the biggest loss you would have had to sit through. It's intuitive because it answers
'how bad did it get?' in a single number."

**Yield curve inversion:** "The yield curve is long-term minus short-term Treasury
yields - I use 10-year minus 2-year. Normally it's positive. When it goes negative,
it's 'inverted,' meaning short rates are above long rates. Historically that's been
associated with late-cycle conditions, and it also pressures bank margins."

**Why banks care about interest rates:** "Banks borrow short and lend long, so they
earn the spread between their funding cost and their lending rate. Rising rates can
widen that margin but can also slow loan demand and hurt the value of bonds they
hold, so the relationship isn't one-directional - which is exactly why I measured it
by regime instead of assuming."

---

## "Did AI build this for you?" - honest, professional answer
"I used AI tools to help scaffold and speed up parts of the code, the same way I'd
use documentation, Stack Overflow, or a senior teammate. I understand every piece of
it: I can explain how the data is pulled from yfinance and FRED, how each metric like
beta and max drawdown is computed, how the macro regimes are defined, and why I framed
it as historical analysis rather than prediction. The design decisions, the finance
reasoning, and the careful, non-promotional wording are mine, and I tested that it
runs end to end. AI helped me build it faster; the understanding is real - happy to
walk through any part of the code right now."
