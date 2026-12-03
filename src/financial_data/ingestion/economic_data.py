"""Retrieve economic time series from the Federal Reserve Economic Data API."""

import os

import pandas as pd
from dotenv import load_dotenv
from fredapi import Fred

load_dotenv()

FRED_API_KEY: str | None = os.getenv("FRED_API_KEY")


def get_fred_client() -> Fred:
    """Create an authenticated FRED client using the configured API key.

    Raises:
        ValueError: If ``FRED_API_KEY`` is not configured.
    """
    if not FRED_API_KEY:
        raise ValueError("FRED_API_KEY not found in .env file.")

    return Fred(api_key=FRED_API_KEY)


def get_economic_data(
    series_id: str,
    start_date: str,
    end_date: str,
) -> pd.Series:
    """Fetch observations for a FRED series over an inclusive date range.

    Args:
        series_id: FRED series identifier, such as ``"GDP"``.
        start_date: First observation date in ``YYYY-MM-DD`` format.
        end_date: Last observation date in ``YYYY-MM-DD`` format.

    Returns:
        A date-indexed series named with ``series_id``.

    Raises:
        ValueError: If FRED returns no observations for the requested range.
    """
    fred = get_fred_client()
    data = fred.get_series(
        series_id,
        observation_start=start_date,
        observation_end=end_date,
    )

    if data.empty:
        raise ValueError(f"No observations found for series {series_id}.")

    data.name = series_id
    return data
