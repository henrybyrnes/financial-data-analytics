"""Build chart range breaks from the NYSE trading calendar."""

from datetime import date, datetime

import pandas as pd
import pandas_market_calendars as mcal


def get_market_rangebreaks(
    start_date: str | date | datetime,
    end_date: str | date | datetime,
    interval: str = "1d",
) -> list[dict[str, object]]:
    """Create Plotly range breaks for dates outside NYSE trading sessions.

    Weekends and market holidays are hidden at every interval. Intraday charts
    also omit overnight hours and the unused portion of early-close sessions.
    """
    nyse = mcal.get_calendar("NYSE")
    schedule = nyse.schedule(
        start_date=start_date,
        end_date=end_date,
    )

    all_dates = pd.date_range(
        start=start_date,
        end=end_date,
        freq="D",
    )
    trading_dates = set(schedule.index.strftime("%Y-%m-%d"))
    holidays = [
        date.strftime("%Y-%m-%d")
        for date in all_dates
        if date.weekday() < 5
        and date.strftime("%Y-%m-%d") not in trading_dates
    ]

    rangebreaks: list[dict[str, object]] = [
        {"bounds": ["sat", "mon"]},
        {
            "values": holidays,
            "dvalue": 24 * 60 * 60 * 1000,
        },
    ]

    if interval != "1d":
        rangebreaks.append(
            {
                "bounds": [16, 9.5],
                "pattern": "hour",
            }
        )

        for _, session in schedule.iterrows():
            market_close = session["market_close"].tz_convert(
                "America/New_York"
            )
            regular_close = market_close.normalize() + pd.Timedelta(hours=16)

            if market_close < regular_close:
                missing_duration = (
                    regular_close - market_close
                ).total_seconds() * 1000
                rangebreaks.append(
                    {
                        "values": [market_close],
                        "dvalue": missing_duration,
                    }
                )

    return rangebreaks
