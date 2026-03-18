ESTIMATION_WINDOW_DAYS = 120  # how many days of historical stock prices to look at to learn normal stock behavior
GAP_DAYS = 30  # buffer between the end of the estimation window and start of event window
EVENT_WINDOW = (-5, 5)  #The range of trading days around day zero where we measure the abnormal return
BENCHMARK_TICKER = "^GSPC"  # yfinance ticker for S&P500
NUM_EVENTS = 4  # how many past earnings announcements to look at