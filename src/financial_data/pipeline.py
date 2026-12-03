"""Coordinate ingestion, persistence, and financial analysis workflows."""

from typing import TypedDict

import pandas as pd

from financial_data.analysis.portfolio import (
    calculate_correlation_matrix,
    calculate_portfolio_returns,
    calculate_portfolio_volatility,
)
from financial_data.analysis.returns import (
    calculate_cumulative_returns,
    calculate_daily_returns,
)
from financial_data.analysis.risk import (
    calculate_max_drawdown,
    calculate_rolling_volatility,
    calculate_sharpe_ratio,
    calculate_volatility,
)
from financial_data.database.operations import (
    load_stock_data,
    save_economic_data,
    save_stock_data,
)
from financial_data.ingestion.economic_data import get_economic_data
from financial_data.ingestion.stock_data import get_stock_data
from financial_data.processing.cleaning import (
    clean_economic_data,
    clean_stock_data,
)


class _StockAnalysis(TypedDict):
    ticker: str
    daily_returns: pd.Series
    cumulative_returns: pd.Series
    volatility: float
    max_drawdown: float
    sharpe_ratio: float
    rolling_volatility: pd.Series


class _AssetRiskMetrics(TypedDict):
    volatility: float
    max_drawdown: float
    sharpe_ratio: float


class _PortfolioAnalysis(TypedDict):
    weights: dict[str, float]
    asset_returns: pd.DataFrame
    portfolio_returns: pd.Series
    volatility: float
    max_drawdown: float
    sharpe_ratio: float
    correlation_matrix: pd.DataFrame
    asset_metrics: dict[str, _AssetRiskMetrics]


class _BenchmarkComparison(TypedDict):
    benchmark_ticker: str
    daily_returns: pd.DataFrame
    portfolio_cumulative_returns: pd.Series
    benchmark_cumulative_returns: pd.Series
    excess_returns: pd.Series
    portfolio_max_drawdown: float
    benchmark_max_drawdown: float


def update_stock_data(
    ticker: str,
    start_date: str,
    end_date: str,
) -> None:
    """Fetch, clean, and persist daily price history for a ticker."""
    data = get_stock_data(ticker, start_date, end_date)
    save_stock_data(clean_stock_data(data))


def update_economic_data(
    series_id: str,
    start_date: str,
    end_date: str,
) -> None:
    """Fetch, clean, and persist observations for a FRED series."""
    data = get_economic_data(series_id, start_date, end_date)
    save_economic_data(clean_economic_data(data))


def analyze_stock(
    ticker: str,
    start_date: str,
    end_date: str,
) -> _StockAnalysis:
    """Calculate daily return and risk metrics for stored stock prices."""
    stock_data = load_stock_data(ticker, start_date, end_date)
    daily_returns = calculate_daily_returns(stock_data["Close"])
    rolling_volatility = calculate_rolling_volatility(daily_returns, window=30)
    cumulative_returns = calculate_cumulative_returns(daily_returns)

    return {
        "ticker": ticker.upper(),
        "daily_returns": daily_returns,
        "cumulative_returns": cumulative_returns,
        "volatility": calculate_volatility(daily_returns),
        "max_drawdown": calculate_max_drawdown(daily_returns),
        "sharpe_ratio": calculate_sharpe_ratio(daily_returns),
        "rolling_volatility": rolling_volatility,
    }


def analyze_portfolio(
    weights: dict[str, float],
    start_date: str,
    end_date: str,
) -> _PortfolioAnalysis:
    """Calculate return, risk, and correlation metrics for a portfolio."""
    asset_returns: dict[str, pd.Series] = {}

    for ticker in weights:
        stock_data = load_stock_data(ticker, start_date, end_date)
        asset_returns[ticker] = calculate_daily_returns(stock_data["Close"])

    returns_df = pd.DataFrame(asset_returns)
    portfolio_returns = calculate_portfolio_returns(returns_df, weights)
    asset_metrics: dict[str, _AssetRiskMetrics] = {}

    for ticker in returns_df.columns:
        returns = returns_df[ticker]
        asset_metrics[ticker] = {
            "volatility": calculate_volatility(returns),
            "max_drawdown": calculate_max_drawdown(returns),
            "sharpe_ratio": calculate_sharpe_ratio(returns),
        }

    return {
        "weights": weights,
        "asset_returns": returns_df,
        "portfolio_returns": portfolio_returns,
        "volatility": calculate_portfolio_volatility(portfolio_returns),
        "max_drawdown": calculate_max_drawdown(portfolio_returns),
        "sharpe_ratio": calculate_sharpe_ratio(portfolio_returns),
        "correlation_matrix": calculate_correlation_matrix(returns_df),
        "asset_metrics": asset_metrics,
    }


def compare_portfolio_to_benchmark(
    portfolio_returns: pd.Series,
    benchmark_ticker: str,
    start_date: str,
    end_date: str,
) -> _BenchmarkComparison:
    """Compare portfolio returns with a benchmark over shared trading dates.

    Cumulative performance is measured from the first shared return. Excess
    returns are the difference between portfolio and benchmark cumulative
    returns, not a series of daily active returns.

    Raises:
        ValueError: If the portfolio and benchmark have no dates in common.
    """
    benchmark_data = load_stock_data(benchmark_ticker, start_date, end_date)
    benchmark_returns = calculate_daily_returns(benchmark_data["Close"])
    comparison = pd.concat(
        [
            portfolio_returns.rename("portfolio"),
            benchmark_returns.rename("benchmark"),
        ],
        axis=1,
    ).dropna()

    if comparison.empty:
        raise ValueError(
            "No overlapping dates between portfolio and benchmark data."
        )

    portfolio_cumulative = calculate_cumulative_returns(
        comparison["portfolio"]
    )
    benchmark_cumulative = calculate_cumulative_returns(
        comparison["benchmark"]
    )

    return {
        "benchmark_ticker": benchmark_ticker,
        "daily_returns": comparison,
        "portfolio_cumulative_returns": portfolio_cumulative,
        "benchmark_cumulative_returns": benchmark_cumulative,
        "excess_returns": portfolio_cumulative - benchmark_cumulative,
        "portfolio_max_drawdown": calculate_max_drawdown(
            comparison["portfolio"]
        ),
        "benchmark_max_drawdown": calculate_max_drawdown(
            comparison["benchmark"]
        ),
    }
