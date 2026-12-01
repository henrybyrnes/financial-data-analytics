import pandas as pd


def calculate_daily_returns(prices: pd.Series) -> pd.Series:
    """Calculate daily percentage returns from a price series."""

    # pct_change compares each price with the prior one; the first return is undefined.
    returns = prices.pct_change()

    return returns.dropna()


def calculate_cumulative_returns(returns: pd.Series) -> pd.Series:
    """Calculate cumulative returns from a series of daily returns."""

    # Compound each period's growth factor, then convert the result back to a return.
    cumulative_returns = (1 + returns).cumprod() - 1

    return cumulative_returns
