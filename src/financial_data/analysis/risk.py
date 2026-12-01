import pandas as pd


def calculate_volatility(
    returns: pd.Series,
    periods_per_year: int = 252
) -> float:
    """Calculate annualized volatility from periodic returns."""

    # Scale periodic standard deviation by the square root of periods in a year.
    return returns.std() * (periods_per_year ** 0.5)


def calculate_max_drawdown(returns: pd.Series) -> float:
    """Calculate the maximum drawdown from a series of returns."""

    # Turn periodic returns into a cumulative value series to track portfolio growth.
    cumulative_returns = (1 + returns).cumprod()

    # Compare each value with the highest value observed so far.
    running_max = cumulative_returns.cummax()

    drawdowns = (cumulative_returns / running_max) - 1

    return drawdowns.min()


def calculate_sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252
) -> float:
    """Calculate the annualized Sharpe ratio."""

    # Convert the annual risk-free rate to the same period as the input returns.
    excess_returns = returns - (risk_free_rate / periods_per_year)

    volatility = excess_returns.std()

    if volatility == 0 or pd.isna(volatility):
        raise ValueError("Sharpe ratio cannot be calculated with zero volatility.")

    # Annualize the average excess return per unit of periodic risk.
    return (
        excess_returns.mean() / volatility
    ) * (periods_per_year ** 0.5)


def calculate_rolling_volatility(
    returns: pd.Series,
    window: int = 30,
    periods_per_year: int = 252
) -> pd.Series:
    """Calculate annualized rolling volatility from periodic returns."""

    # Rolling windows summarize local risk; annualize each window's standard deviation.
    rolling_volatility = (
        returns.rolling(window).std()
        * (periods_per_year ** 0.5)
    )

    # Drop initial incomplete windows; the first result needs a full window.
    return rolling_volatility.dropna()