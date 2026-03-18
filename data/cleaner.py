import numpy as np
import pandas as pd
from config import GAP_DAYS, ESTIMATION_WINDOW_DAYS, EVENT_WINDOW

# log returns are better for statistical modeling and calculating
# cumalative returns over longer time frames than simple returns
def compute_log_returns(prices):
    log_returns = np.log(prices / prices.shift(1)) # formula is ln(Pt / P(t-1))
    return log_returns.dropna()

def infer_day_zero(event_date, log_returns):
    # find first trading day on or after event date
    trading_days = log_returns.index
    event_date = pd.Timestamp(event_date).tz_localize(None).normalize()  # remove time and keep date

    # First trading day on or after the event date — reaction day if announced pre-market
    candidate = trading_days[trading_days >= event_date][0]
    # The following trading day — reaction day if announced after market close
    next_day = trading_days[trading_days > candidate][0]

    # Whichever day had the larger absolute move is treated as day zero
    if abs(log_returns[next_day]) > abs(log_returns[candidate]):
        return next_day
    return candidate

def compute_surprise(actual, estimate):
    #normalize by absolute estimate so surprise is comparable across different price levels
    if estimate == 0:
        return float("nan")
    return (actual - estimate) / abs(estimate)

# Returns the estimation window (model training) and event window (reaction measurement) for a given day_zero
def get_windows(day_zero, log_returns):
    idx = log_returns.index.get_loc(day_zero)

    #slice by position to get trading days and not all calendar days
    estimation = log_returns.iloc[idx - GAP_DAYS - ESTIMATION_WINDOW_DAYS : idx - GAP_DAYS]
    event = log_returns.iloc[idx + EVENT_WINDOW[0] : idx + EVENT_WINDOW[1] + 1]

    return {"estimation": estimation, "event": event}

def clean_all(raw_data):
    log_returns = compute_log_returns(raw_data["prices"])
    market_returns = compute_log_returns(raw_data["market"])

    events = raw_data["events"].copy()
    events["day_zero"] = events["event_date"].apply(lambda d: infer_day_zero(d, log_returns))
    events["surprise"] = events.apply(
        lambda row: compute_surprise(row["Reported EPS"], row["EPS Estimate"]), axis=1
    )

    return {"events": events, "log_returns": log_returns, "market_returns": market_returns}