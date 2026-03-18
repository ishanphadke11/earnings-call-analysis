import yfinance as yf
import pandas as pd
from datetime import timedelta
from config import NUM_EVENTS, ESTIMATION_WINDOW_DAYS, GAP_DAYS, BENCHMARK_TICKER


def get_earnings_events(ticker):
    ticker_obj = yf.Ticker(ticker)
    earnings = ticker_obj.get_earnings_dates(limit=20)

    # drop future scheduled events as they have no data
    earnings = earnings.dropna(subset=["Reported EPS"])
    earnings = earnings.head(NUM_EVENTS)
    earnings = earnings.reset_index()
    earnings = earnings.rename(columns={"Earnings Date": "event_date"})

    return earnings

def get_price_history(ticker, start, end):

    # get historical closing prices from start date to end date
    prices = yf.Ticker(ticker).history(start=start, end=end)["Close"]

    # normalize the index to date only
    prices.index = pd.to_datetime(prices.index).tz_localize(None).normalize()
    prices.name = ticker

    return prices

def fetch_all(ticker):
    events = get_earnings_events(ticker)

    oldest_event = events["event_date"].min()

    # need to make sure start date goes back far enough before the first event
    start = oldest_event - timedelta(days=ESTIMATION_WINDOW_DAYS + GAP_DAYS + 30)
    # need to make sure end date goes past the latest event
    end = events["event_date"].max() + timedelta(days=30)

    prices = get_price_history(ticker, start, end)  # fetch price history for stock
    market = get_price_history(BENCHMARK_TICKER, start, end) # fetch price for S&P 500

    return {"events": events, "prices": prices, "market": market}