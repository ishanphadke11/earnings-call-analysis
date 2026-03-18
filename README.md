# Earnings Impact Analyzer

A Streamlit app that breaks down how much a company's stock price movement around earnings announcements is driven by the earnings news itself versus normal market conditions.

## What It Does

Enter any stock ticker. The app pulls the company's last 4 quarterly earnings announcements and, for each one, decomposes the stock's price movement into two pieces:

- **Market-explained return** — the portion of the move that would have happened anyway, based on how the broader market (S&P 500) performed and how sensitive the stock normally is to market movements.
- **Earnings-attributed return (abnormal return)** — the leftover. The part of the price move that can't be explained by the market and is therefore attributable to the earnings news.

For example, if a stock rose 3.1% around its earnings call but the model predicted it should have risen 0.8% based on market conditions that week, the remaining 2.3% is the abnormal return — the earnings signal.

## Plain Language Explanation

**The core question the app answers:**

> When a company reports earnings and its stock moves 5%, how much of that was the stock market just having a good day — and how much was actually because of the earnings news?

### The Method

Think of it like a controlled experiment. For each earnings announcement:

**Step 1 — Learn the stock's "normal" behavior**
Look at ~120 trading days of price history *before* the earnings period. During this time, no earnings news is happening, so we can study how the stock normally moves in relation to the S&P 500. We fit a simple line to this: `stock return = α + β × market return`. This gives us two numbers:
- **Beta (β)** — if the market goes up 1%, does this stock usually go up 0.8%? 1.5%? That's beta.
- **Alpha (α)** — the stock's baseline daily drift, independent of the market (usually near zero).

**Step 2 — Predict what "should" have happened**
During the earnings week, the S&P 500 moved some amount. Using the formula from Step 1, calculate what the stock *should* have returned if nothing special happened.

**Step 3 — Measure the gap**
`Abnormal Return = What actually happened − What the model predicted`

That gap is the earnings signal. Sum it across the event window (±5 days) and you get the **CAR (Cumulative Abnormal Return)** — the total earnings-attributed move.

### The Timeline (per event)

```
|--- estimation window (~120 days) ---| gap (30d) |--- event window (±5 days) ---|
        (learn normal behavior)         (buffer)        (measure the reaction)
```

The 30-day gap exists so that pre-earnings anticipation (stock drifting up before the announcement) doesn't contaminate the baseline.

### One Wrinkle: Day Zero

Yahoo Finance tells you *when* earnings were announced but not *whether it was before or after market open*. If a company reports after the close on Tuesday, the market reaction happens Wednesday — not Tuesday. The app infers this by checking which day had the bigger absolute move: the announcement date or the next trading day.

### What the App Shows

Four earnings events per stock, each with:
- The raw total move over the event window
- How much the market explains
- How much is attributable to earnings (the CAR)
- A chart of daily abnormal returns — did the market react sharply on day zero, or did it drift over several days?

---

## How It Works

For each earnings event, the app:

1. **Learns the stock's normal behavior** — using ~120 trading days of price history before the earnings announcement, it fits a regression that captures the stock's typical relationship to the S&P 500 (its alpha and beta).
2. **Predicts what should have happened** — using that regression and the S&P 500's actual returns during the earnings window, it calculates what the stock would have returned if nothing special happened.
3. **Measures the difference** — the gap between what actually happened and what the model predicted is the abnormal return. That gap is attributed to the earnings announcement.

The underlying method is a standard event study using the market model, the most widely used approach in empirical finance for isolating the effect of corporate events on stock prices.

---

## Data

All data comes from Yahoo Finance via the `yfinance` library. No API keys, no accounts, no external databases required. Two calls per analysis — one for the stock, one for the S&P 500 — and everything is held in memory.

### Data Points Pulled From yfinance

**Stock prices** (via `yf.Ticker(symbol).history(start, end)`):
- `date` — trading day
- `adj_close` — split- and dividend-adjusted closing price

**Earnings events** (via `yf.Ticker(symbol).earnings_dates`):
- `event_date` — calendar date of the earnings announcement
- `actual_eps` — reported earnings per share
- `estimated_eps` — consensus analyst estimate

**Benchmark** (via `yf.Ticker("^GSPC").history(start, end)`):
- `market_close` — S&P 500 adjusted closing price

### Data Points Computed

**During cleaning:**
- `log_return` — daily log return for the stock: `ln(close_today / close_yesterday)`
- `market_log_return` — daily log return for the S&P 500
- `surprise` — standardized earnings surprise: `(actual - estimate) / |estimate|`
- `day_zero` — inferred first reaction trading day (see Day Zero Inference below)

**Per earnings event (from the market model):**
- `alpha` — intercept from estimation window regression
- `beta` — slope (market sensitivity) from estimation window regression
- `sigma` — residual standard deviation (stock's normal daily noise level)
- `expected_return` — predicted return for each event window day
- `ar` — abnormal return for each event window day (actual minus expected)
- `car` — cumulative abnormal return over the full event window

---

## The Math

### Event Study Timeline

For each of the 4 earnings events, three time periods are defined relative to day zero:

- **Estimation window** (~120 trading days, ending 30 days before the event): used to fit the market model and learn the stock's normal relationship to the market.
- **Gap** (30 trading days before the event): excluded so earnings anticipation doesn't contaminate the baseline.
- **Event window** (default [-5, +5] trading days around day zero): where abnormal returns are measured.

### Day Zero Inference

yfinance does not provide announcement timing (pre-market vs. post-market). Day zero is inferred by comparing the absolute return on the announcement date vs. the next trading day. Whichever is larger is treated as day zero.

### Market Model

Fit via OLS on the estimation window:

```
R_stock,t = α + β × R_market,t + ε_t
```

- `α` (alpha) — stock's baseline daily return independent of the market
- `β` (beta) — stock's sensitivity to market movements
- `σ` (sigma) — residual standard deviation, the stock's normal noise level

### Abnormal Returns

For each day in the event window:

```
expected_return_t = α + β × R_market,t
abnormal_return_t = R_actual,t - expected_return_t
```

### Cumulative Abnormal Return (CAR)

The sum of daily abnormal returns over the event window:

```
CAR = Σ AR_t  (from t = window_start to t = window_end)
```

This works because log returns are additive over time.

### Per-Event Decomposition

The final output for each event is three numbers:
- **Total stock movement** — raw cumulative log return over the event window
- **Market-explained portion** — cumulative expected return
- **Earnings-attributed portion** — the CAR (total minus market-explained)

---

## Project Structure

```
event_study/
├── README.md              # This file — main project reference
├── CLAUDE.md              # Instructions for Claude Code
├── app.py                 # Streamlit app (entry point)
├── config.py              # Default parameters
├── data/
│   ├── fetcher.py         # yfinance data acquisition
│   └── cleaner.py         # Date alignment and event filtering
├── models/
│   ├── market_model.py    # OLS regression for expected returns
│   └── abnormal_returns.py # AR and CAR computation
├── visualization/
│   └── plots.py           # Plotly chart builders
└── requirements.txt
```

---

## Streamlit App Layout

**Input:** a single text box for the stock ticker and a "Run Analysis" button.

**Output (after running):**
- Summary cards — one per earnings event showing the date, EPS surprise, total stock move, market-explained portion, and earnings-attributed abnormal return
- Decomposition bar chart — for each event, a grouped bar showing total move broken into market vs. earnings components
- Daily AR chart — for each event, a bar chart of daily abnormal returns over the event window showing whether the reaction was a sharp spike or a gradual drift
- Comparison across events — all 4 events side by side showing whether the stock consistently reacts to earnings or varies

---

## Development Milestones

### Milestone 1: Project Setup
Initialize the repo, install dependencies, create the file structure, and get a minimal Streamlit app running with just the text input and a placeholder.

### Milestone 2: Data Fetching
Build `data/fetcher.py` to pull stock prices, S&P 500 prices, and earnings event data from yfinance. Verify the raw data looks correct.

### Milestone 3: Data Cleaning
Build `data/cleaner.py` to compute log returns, infer day zero for each event, compute earnings surprise, filter out events with missing data, and define estimation/event windows.

### Milestone 4: Market Model
Build `models/market_model.py` to fit the OLS regression on the estimation window and predict expected returns over the event window. Verify alpha, beta, and sigma values are sensible.

### Milestone 5: Abnormal Return Computation
Build `models/abnormal_returns.py` to compute daily ARs, CARs, and the per-event decomposition (total move, market-explained, earnings-attributed).

### Milestone 6: Visualization
Build `visualization/plots.py` to create the decomposition bar chart, daily AR charts, and cross-event comparison using plotly.

### Milestone 7: Streamlit Integration
Wire everything together in `app.py` — connect the text input to the pipeline, display results with the plotly charts, handle errors and edge cases gracefully.

### Milestone 8: Polish
Error handling, loading states, edge case messaging, UI cleanup, and final testing with a variety of tickers.

---

## Limitations

- **4 events is a small sample.** The app shows what happened at each earnings call, but you can't draw statistically rigorous conclusions from 4 data points. It's a diagnostic lens, not a hypothesis test.
- **Announcement timing is inferred.** Yahoo Finance doesn't indicate pre-market vs. post-market. The heuristic is usually right but not guaranteed.
- **The market model is simple by design.** It controls for broad market movements but not for sector rotation, interest rate shifts, or other coincidental factors.
- **EPS data quality varies.** Consensus estimates are generally reliable for large-cap stocks but can be spotty for smaller names.

---

## Running the App

```bash
pip install -r requirements.txt
streamlit run app.py
```
