"""Retrieve historical and intraday price data from Yahoo Finance."""

import pandas as pd
import yfinance as yf

VALID_INTRADAY_INTERVALS: tuple[str, ...] = ("5m", "15m", "30m", "1h")


def get_stock_data(
    ticker: str,
    start_date: str,
    end_date: str,
) -> pd.DataFrame:
    """Fetch auto-adjusted daily price history for a ticker.

    Args:
        ticker: Stock or fund symbol, such as ``"MSFT"``.
        start_date: First date to retrieve, in ``YYYY-MM-DD`` format.
        end_date: Exclusive end date, in ``YYYY-MM-DD`` format.

    Returns:
        Price history with a ``date`` index and a normalized ``ticker`` column.

    Raises:
        ValueError: If Yahoo Finance returns no observations.
    """
    stock = yf.Ticker(ticker)
    data = stock.history(
        start=start_date,
        end=end_date,
        auto_adjust=True,
    )

    if data.empty:
        raise ValueError(f"No data found for ticker {ticker}.")

    data.index.name = "date"
    data["ticker"] = ticker.upper()
    return data


def get_intraday_stock_data(
    ticker: str,
    start_date: str,
    end_date: str,
    interval: str = "5m",
) -> pd.DataFrame:
    """Fetch auto-adjusted intraday prices at a supported interval.

    Args:
        ticker: Stock or fund symbol, such as ``"MSFT"``.
        start_date: Start of the requested history.
        end_date: End of the requested history.
        interval: Bar interval; one of ``5m``, ``15m``, ``30m``, or ``1h``.

    Returns:
        Intraday price history with a ``date`` index and ``ticker`` column.

    Raises:
        ValueError: If ``interval`` is unsupported or no data is returned.
    """
    if interval not in VALID_INTRADAY_INTERVALS:
        raise ValueError(
            f"Interval must be one of {list(VALID_INTRADAY_INTERVALS)}."
        )

    stock = yf.Ticker(ticker)
    data = stock.history(
        start=start_date,
        end=end_date,
        interval=interval,
        auto_adjust=True,
    )

    if data.empty:
        raise ValueError(f"No intraday data found for ticker {ticker}.")

    data.index.name = "date"
    data["ticker"] = ticker.upper()
    return data
