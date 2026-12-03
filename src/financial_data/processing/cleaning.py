"""Validate, order, and de-duplicate market and economic observations."""

import pandas as pd

REQUIRED_STOCK_COLUMNS: tuple[str, ...] = (
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
)


def clean_stock_data(data: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of OHLCV data.

    Rows missing any required market field are removed. Remaining values in
    those fields must be convertible to numeric types.
    """
    cleaned = data.copy().sort_index()
    cleaned = cleaned[~cleaned.index.duplicated(keep="last")]
    cleaned = cleaned.dropna(subset=list(REQUIRED_STOCK_COLUMNS))

    for column in REQUIRED_STOCK_COLUMNS:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="raise")

    return cleaned


def clean_economic_data(data: pd.Series) -> pd.Series:
    """Return a cleaned copy of an economic series.

    Observations are sorted by date, duplicate dates keep their last value,
    and missing or non-numeric observations are removed or rejected.
    """
    cleaned = data.copy().sort_index()
    cleaned = cleaned[~cleaned.index.duplicated(keep="last")]
    cleaned = cleaned.dropna()
    return pd.to_numeric(cleaned, errors="raise")
