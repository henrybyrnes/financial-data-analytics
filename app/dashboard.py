
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from financial_data.market_calendar import get_market_rangebreaks

from financial_data.pipeline import (
    analyze_stock,
    update_stock_data,
    analyze_portfolio,
    compare_portfolio_to_benchmark,
    update_economic_data,
)

from financial_data.database.operations import (
    load_economic_data,
    load_stock_data,
)

from financial_data.ingestion.stock_data import get_intraday_stock_data

# FRED series IDs grouped by topic for the recommended-indicator selector.
ECONOMIC_INDICATORS = {
    "Economic Growth": {
        "Real GDP": "GDPC1",
        "Nominal GDP": "GDP"
    },
    "Inflation": {
        "Consumer Price Index (CPI)": "CPIAUCSL",
        "Personal Consumption Expenditures (PCE)": "PCEPI"
    },
    "Employment": {
        "Unemployment Rate": "UNRATE",
        "Nonfarm Payrolls": "PAYEMS"
    },
    "Interest Rates": {
        "Federal Funds Rate": "FEDFUNDS",
        "10-Year Treasury Yield": "GS10"
    },
    "Housing": {
        "Housing Starts": "HOUST"
    },
    "Consumer Activity": {
        "Retail Sales": "RSAFS"
    }
}


# Shared Plotly controls keep chart interactions consistent across pages.
PLOTLY_CONFIG = {
    "scrollZoom": True,
    "displaylogo": False
}


# Configure the page before creating any Streamlit widgets or output.
st.set_page_config(
    page_title="Financial Data Analytics",
    layout="wide"
)


st.title("Financial Data Analytics Platform")

st.write(
    "Analyze historical market data, evaluate portfolio performance, "
    "and compare investments against market benchmarks."
)


st.sidebar.title("Navigation")

# Streamlit reruns this script after widget changes. This selection decides which page renders.
page = st.sidebar.radio(
    "Select an analysis",
    [
        "Stock Analysis",
        "Portfolio Analysis",
        "Benchmark Comparison",
        "Economic Data"
    ]
)


if page == "Stock Analysis":
    # Gather the symbol, date range, and candle interval before requesting data.
    st.header("Stock Analysis")

    ticker = st.text_input(
        "Enter stock ticker",
        value="AAPL"
    ).upper().strip()

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start date",
            value=pd.to_datetime("2025-01-01")
        )

    with col2:
        end_date = st.date_input(
            "End date",
            value=pd.Timestamp.today()
        )

    candle_interval = st.selectbox(
        "Candlestick Interval",
        options=[
            "5 Minutes",
            "15 Minutes",
            "30 Minutes",
            "1 Hour",
            "1 Day"
        ],
        index=4
    )

    # Convert readable labels to the interval codes expected by the data functions.
    interval_value = {
        "5 Minutes": "5m",
        "15 Minutes": "15m",
        "30 Minutes": "30m",
        "1 Hour": "1h",
        "1 Day": "1d"
    }[candle_interval]

    if interval_value != "1d":
        st.info(
            "Intraday data (5-minute to 1-hour candles) is "
            "available for the most recent 60 days only. "
            "Please select a date range of 60 days or less."
        )

    # Downloading and analysis run only after an explicit button click.
    if st.button("Download Data and Analyze"):
        try:
            # Validate the request before starting any potentially slow data calls.
            if not ticker:
                raise ValueError("Please enter a stock ticker.")

            if start_date >= end_date:
                raise ValueError(
                    "Start date must be before end date."
                )

            if (
                interval_value != "1d"
                and (end_date - start_date).days > 60
            ):
                raise ValueError(
                    "Intraday data is limited to recent history. "
                    "Please select a date range of 60 days or less."
                )

            # The data range uses an exclusive end; add a day to include the selected final date.
            end_date_exclusive = (
                pd.Timestamp(end_date) + pd.Timedelta(days=1)
            ).strftime("%Y-%m-%d")

            with st.spinner("Downloading and storing daily stock data..."):
                update_stock_data(
                    ticker,
                    str(start_date),
                    end_date_exclusive
                )

            # Metrics use daily history; the chart can use daily or intraday prices.
            with st.spinner("Calculating financial metrics..."):
                results = analyze_stock(
                    ticker,
                    str(start_date),
                    end_date_exclusive
                )

                # Daily prices come from the database; intraday candles are fetched separately.
                if interval_value == "1d":
                    stock_data = load_stock_data(
                        ticker,
                        str(start_date),
                        end_date_exclusive
                    )

                else:
                    stock_data = get_intraday_stock_data(
                        ticker,
                        str(start_date),
                        end_date_exclusive,
                        interval=interval_value
                    )

                # Each candle visualizes the interval's open, high, low, and close prices.
                st.subheader("Price Candlestick Chart")

                candlestick = go.Figure(
                    data=[
                        go.Candlestick(
                            x=stock_data.index,
                            open=stock_data["Open"],
                            high=stock_data["High"],
                            low=stock_data["Low"],
                            close=stock_data["Close"],
                            name=ticker.upper()
                        )
                    ]
                )

                candlestick.update_layout(
                    title=f"{ticker.upper()} Price History",
                    xaxis_title="Date",
                    yaxis_title="Price",
                    xaxis_rangeslider_visible=False,
                    dragmode="pan"
                )

                rangebreaks = get_market_rangebreaks(
                    start_date,
                    end_date,
                    interval=interval_value
                )

                # Intraday charts hide overnight hours; daily charts need only date breaks.
                if interval_value != "1d":
                    rangebreaks.append(
                        dict(
                            bounds=[16, 9.5],
                            pattern="hour"
                        )
                    )

                candlestick.update_xaxes(
                    rangebreaks=rangebreaks,
                    rangeslider_visible=False
                )

                st.plotly_chart(
                    candlestick,
                    use_container_width=True,
                    config=PLOTLY_CONFIG
                )

            st.subheader("Trading Volume")

            # Reuse the price chart's date breaks so both charts stay aligned.
            volume_chart = px.bar(
                stock_data,
                x=stock_data.index,
                y="Volume",
                labels={
                    "x": "Date",
                    "Volume": "Shares Traded"
                },
                title=f"{ticker.upper()} Trading Volume"
            )

            volume_chart.update_layout(
                dragmode="pan"
            )

            volume_chart.update_xaxes(
                rangebreaks=rangebreaks
            )

            st.plotly_chart(
                volume_chart,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            # Display the metrics and return series produced by the analysis pipeline.
            st.subheader(f"{ticker} Analysis")

            metric1, metric2, metric3 = st.columns(3)

            metric1.metric(
                "Annualized Volatility",
                f"{results['volatility']:.2%}"
            )

            metric2.metric(
                "Maximum Drawdown",
                f"{results['max_drawdown']:.2%}"
            )

            metric3.metric(
                "Sharpe Ratio",
                f"{results['sharpe_ratio']:.2f}"
            )

            st.subheader("Cumulative Returns")

            cumulative_chart = px.line(
                results["cumulative_returns"],
                labels={
                    "index": "Date",
                    "value": "Cumulative Return"
                },
                title="Cumulative Returns"
            )

            cumulative_chart.update_layout(
                dragmode="pan",
                yaxis_tickformat=".1%",
                showlegend=False
            )

            st.plotly_chart(
                cumulative_chart,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            st.subheader("Daily Returns")

            # Unlike cumulative returns above, this chart shows each period's individual change.
            daily_returns_chart = px.line(
                results["daily_returns"],
                labels={
                    "index": "Date",
                    "value": "Daily Return"
                },
                title="Daily Returns"
            )

            daily_returns_chart.update_layout(
                dragmode="pan",
                yaxis_tickformat=".2%",
                showlegend=False
            )

            st.plotly_chart(
                daily_returns_chart,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            st.subheader("30-Day Rolling Volatility")

            # A rolling window shows how recent, annualized price variability changes over time.
            rolling_volatility = results["rolling_volatility"]

            fig = px.line(
                rolling_volatility,
                x=rolling_volatility.index,
                y=rolling_volatility.values,
                labels={
                    "x": "Date",
                    "y": "Annualized Volatility"
                },
                title="30-Day Rolling Annualized Volatility"
            )

            fig.update_layout(
                yaxis_tickformat=".1%",
                dragmode="pan"
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

        except Exception as error:
            st.error(f"Analysis failed: {error}")


elif page == "Portfolio Analysis":
    # Portfolio analysis combines user-supplied assets and weights over one date range.
    st.header("Portfolio Analysis")

    st.write(
        "Evaluate portfolio performance, measure risk, "
        "and examine relationships between assets."
    )

    st.subheader("Portfolio Configuration")

    tickers_input = st.text_input(
        "Enter stock tickers (comma-separated)",
        value="AAPL, MSFT"
    )

    weights_input = st.text_input(
        "Enter portfolio weights (comma-separated)",
        value="0.60, 0.40"
    )

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start date",
            value=pd.to_datetime("2025-01-01"),
            key="portfolio_start_date"
        )

    with col2:
        end_date = st.date_input(
            "End date",
            value=pd.Timestamp.today(),
            key="portfolio_end_date"
        )

    # Parse the comma-separated form inputs into values the analysis pipeline can use.
    if st.button("Analyze Portfolio"):

        try:
            tickers = [
                ticker.strip().upper()
                for ticker in tickers_input.split(",")
                if ticker.strip()
            ]

            weights = [
                float(weight.strip())
                for weight in weights_input.split(",")
            ]

            # Each asset needs one weight, and the weights must describe a fully invested portfolio.
            if len(tickers) != len(weights):
                raise ValueError(
                    "You must provide exactly one weight for each ticker."
                )

            if len(set(tickers)) != len(tickers):
                raise ValueError(
                    "Duplicate stock tickers are not allowed."
                )

            portfolio_weights = dict(zip(tickers, weights))

            if not abs(sum(weights) - 1.0) < 1e-9:
                raise ValueError(
                    "Portfolio weights must sum to 1.0 (100%)."
                )

            with st.spinner("Downloading and storing portfolio data..."):

                # Ensure every requested asset has price history before portfolio analysis.
                for ticker in tickers:
                    update_stock_data(
                        ticker,
                        str(start_date),
                        str(end_date)
                    )

            with st.spinner("Calculating portfolio metrics..."):
                results = analyze_portfolio(
                    portfolio_weights,
                    str(start_date),
                    str(end_date)
                )

            # The result includes aggregate portfolio metrics and per-asset details.
            st.subheader("Portfolio Performance")

            metric1, metric2, metric3 = st.columns(3)

            metric1.metric(
                "Annualized Volatility",
                f"{results['volatility']:.2%}"
            )

            metric2.metric(
                "Maximum Drawdown",
                f"{results['max_drawdown']:.2%}"
            )

            metric3.metric(
                "Sharpe Ratio",
                f"{results['sharpe_ratio']:.2f}"
            )

            st.subheader("Individual Asset Risk Metrics")

            # Compare each holding's risk measures with the portfolio-wide measures above.
            asset_metrics = results["asset_metrics"]

            for ticker, metrics in asset_metrics.items():

                st.write(f"### {ticker}")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Annualized Volatility",
                    f"{metrics['volatility']:.2%}"
                )

                col2.metric(
                    "Maximum Drawdown",
                    f"{metrics['max_drawdown']:.2%}"
                )

                col3.metric(
                    "Sharpe Ratio",
                    f"{metrics['sharpe_ratio']:.2f}"
                )

            st.subheader("Portfolio Cumulative Returns")

            # Compound daily returns to show the portfolio's cumulative growth.
            cumulative_returns = (
                (1 + results["portfolio_returns"]).cumprod() - 1
            )

            portfolio_cumulative_chart = px.line(
                cumulative_returns,
                labels={
                    "index": "Date",
                    "value": "Cumulative Return"
                },
                title="Portfolio Cumulative Returns"
            )

            portfolio_cumulative_chart.update_layout(
                dragmode="pan",
                yaxis_tickformat=".1%",
                showlegend=False
            )

            st.plotly_chart(
                portfolio_cumulative_chart,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            st.subheader("Portfolio Daily Returns")

            # This is the portfolio's per-day return series, before compounding.
            portfolio_daily_chart = px.line(
                results["portfolio_returns"],
                labels={
                    "index": "Date",
                    "value": "Daily Return"
                },
                title="Portfolio Daily Returns"
            )

            portfolio_daily_chart.update_layout(
                dragmode="pan",
                yaxis_tickformat=".2%",
                showlegend=False
            )

            st.plotly_chart(
                portfolio_daily_chart,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            # Correlations show how each pair of assets' returns move together (-1 to 1).
            correlation_matrix = results["correlation_matrix"]

            fig = px.imshow(
                correlation_matrix,
                text_auto=".2f",
                color_continuous_scale="RdBu",
                zmin=-1,
                zmax=1,
                aspect="auto",
                labels={
                    "color": "Correlation",
                    "x": "Asset",
                    "y": "Asset"
                }
            )

            fig.update_layout(
                xaxis_title="Asset",
                yaxis_title="Asset",
                dragmode="pan"
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            st.subheader("Individual Asset Performance")

            # Compound each asset's daily returns separately to compare its growth with peers.
            asset_cumulative_returns = (
                (1 + results["asset_returns"]).cumprod() - 1
            )

            fig = px.line(
                asset_cumulative_returns,
                x=asset_cumulative_returns.index,
                y=asset_cumulative_returns.columns,
                labels={
                    "x": "Date",
                    "value": "Cumulative Return",
                    "variable": "Asset"
                },
                title="Cumulative Returns by Asset"
            )

            fig.update_layout(
                dragmode="pan",
                yaxis_tickformat=".1%"
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

        except Exception as error:
            st.exception(error)


elif page == "Benchmark Comparison":
    # Compare a weighted portfolio with one market index over the same dates.
    st.header("Benchmark Comparison")

    st.write(
        "Compare your portfolio's historical performance "
        "against a market benchmark."
    )

    tickers_input = st.text_input(
        "Portfolio Tickers (comma-separated)",
        value="AAPL, MSFT",
        key="benchmark_tickers"
    )

    weights_input = st.text_input(
        "Portfolio Weights (comma-separated)",
        value="0.60, 0.40",
        key="benchmark_weights"
    )

    benchmark_ticker = st.text_input(
        "Benchmark Ticker",
        value="^GSPC",
        key="benchmark_ticker"
    )

    start_date = st.date_input(
        "Start Date",
        value=pd.to_datetime("2020-01-01"),
        key="benchmark_start_date"
    )

    end_date = st.date_input(
        "End Date",
        value=pd.Timestamp.today(),
        key="benchmark_end_date"
    )

    # Validate all symbols, weights, and dates before downloading either dataset.
    if st.button("Compare Against Benchmark"):

        try:
            tickers = [
                ticker.strip().upper()
                for ticker in tickers_input.split(",")
            ]

            weights = [
                float(weight.strip())
                for weight in weights_input.split(",")
            ]

            if len(tickers) != len(weights):
                raise ValueError(
                    "The number of tickers must match the number of weights."
                )

            if len(set(tickers)) != len(tickers):
                raise ValueError("Duplicate tickers are not allowed.")

            if not tickers or any(not ticker for ticker in tickers):
                raise ValueError("Please enter valid ticker symbols.")

            if not benchmark_ticker.strip():
                raise ValueError("Please enter a benchmark ticker.")

            if not weights or any(weight < 0 or weight > 1 for weight in weights):
                raise ValueError("Weights must be between 0 and 1.")

            if not abs(sum(weights) - 1.0) < 1e-9:
                raise ValueError("Portfolio weights must sum to 1.")

            if start_date >= end_date:
                raise ValueError("Start date must be before end date.")

            portfolio_weights = dict(zip(tickers, weights))

            with st.spinner("Downloading portfolio and benchmark data..."):

                # Fetch the component assets and benchmark before calculating returns.
                for ticker in tickers:
                    update_stock_data(
                        ticker,
                        str(start_date),
                        str(end_date)
                    )

                update_stock_data(
                    benchmark_ticker.strip().upper(),
                    str(start_date),
                    str(end_date)
                )

                # Compare the portfolio's daily returns with the selected benchmark series.
                portfolio_results = analyze_portfolio(
                    portfolio_weights,
                    str(start_date),
                    str(end_date)
                )

                comparison_results = compare_portfolio_to_benchmark(
                    portfolio_results["portfolio_returns"],
                    benchmark_ticker.strip().upper(),
                    str(start_date),
                    str(end_date)
                )

            st.success("Benchmark comparison completed!")

            st.subheader("Portfolio vs Benchmark")

            col1, col2 = st.columns(2)

            col1.metric(
                "Portfolio Maximum Drawdown",
                f"{comparison_results['portfolio_max_drawdown']:.2%}"
            )

            col2.metric(
                "Benchmark Maximum Drawdown",
                f"{comparison_results['benchmark_max_drawdown']:.2%}"
            )

            # Show both investments from a common starting point for easier comparison.
            st.subheader("Cumulative Performance")

            performance_data = pd.DataFrame({
                "Portfolio": comparison_results["portfolio_cumulative_returns"],
                "Benchmark": comparison_results["benchmark_cumulative_returns"]
            })

            fig = px.line(
                performance_data,
                x=performance_data.index,
                y=["Portfolio", "Benchmark"],
                labels={
                    "x": "Date",
                    "value": "Cumulative Return",
                    "variable": "Investment"
                },
                title="Portfolio vs Benchmark Returns"
            )

            fig.update_layout(
                dragmode="pan",
                yaxis_tickformat=".1%",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            st.subheader("Excess Returns")

            # Excess return is the portfolio return minus the benchmark return for each date.
            fig = px.line(
                comparison_results["excess_returns"],
                labels={
                    "index": "Date",
                    "value": "Excess Return"
                },
                title="Portfolio Performance Relative to Benchmark"
            )

            fig.update_layout(
                yaxis_title="Excess Return",
                yaxis_tickformat=".2%",
                dragmode="pan",
                showlegend=False
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

            st.subheader("Daily Return Comparison")

            # Compare the day-to-day movements, not just the cumulative performance.
            fig = px.line(
                comparison_results["daily_returns"],
                labels={
                    "index": "Date",
                    "value": "Daily Return",
                    "variable": "Investment"
                },
                title="Daily Portfolio vs Benchmark Returns"
            )

            fig.update_layout(
                yaxis_title="Daily Return",
                yaxis_tickformat=".2%",
                dragmode="pan"
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

        except ValueError as error:
            st.error(f"Invalid input: {error}")


elif page == "Economic Data":
    # This page retrieves individual FRED series or compares several recommended series.
    st.header("Economic Data Analysis")

    st.write(
        "Retrieve and visualize historical economic indicators "
        "using data from the Federal Reserve Economic Database (FRED)."
    )

    # Flatten grouped choices so the selector can use one option per indicator.
    recommended_indicators = {
        name: series_id
        for category in ECONOMIC_INDICATORS.values()
        for name, series_id in category.items()
    }

    indicator_choice = st.selectbox(
        "Search Recommended Economic Indicators",
        options=list(recommended_indicators.keys()),
        index=0
    )

    custom_series_id = st.text_input(
        "Or Enter a Custom FRED Series ID",
        placeholder="Example: DGS2"
    )

    # A custom ID takes precedence; otherwise use the selected recommended series.
    if custom_series_id.strip():
        series_id = custom_series_id.strip().upper()
    else:
        series_id = recommended_indicators[indicator_choice]

    st.write(f"Selected FRED Series ID: `{series_id}`")

    start_date = st.date_input(
        "Start Date",
        value=pd.to_datetime("2015-01-01"),
        key="economic_start_date"
    )

    end_date = st.date_input(
        "End Date",
        value=pd.Timestamp.today(),
        key="economic_end_date"
    )

    # Retrieve and persist the selected series only when requested.
    if st.button("Retrieve Economic Data"):

        try:
            if not series_id.strip():
                raise ValueError("Please enter a FRED series ID.")

            if start_date >= end_date:
                raise ValueError("Start date must be before end date.")

            with st.spinner("Retrieving economic data..."):

                update_economic_data(
                    series_id.strip().upper(),
                    str(start_date),
                    str(end_date)
                )

                economic_data = load_economic_data(
                    series_id.strip().upper(),
                    str(start_date),
                    str(end_date)
                )

            st.success(
                f"Successfully retrieved {series_id.upper()} data."
            )

            st.subheader("Historical Economic Data")

            # Plot the selected series in its original units and observation frequency.
            fig = px.line(
                economic_data,
                x=economic_data.index,
                y=economic_data.values,
                labels={
                    "x": "Date",
                    "y": series_id.upper()
                },
                title=f"{series_id.upper()} Historical Data"
            )

            fig.update_layout(
                dragmode="pan"
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

        except Exception as error:
            st.exception(error)

    st.divider()

    st.subheader("Compare Economic Indicators")

    selected_indicators = st.multiselect(
        "Select Indicators to Compare",
        options=list(recommended_indicators.keys()),
        default=[
            "Real GDP",
            "Unemployment Rate",
            "Consumer Price Index (CPI)"
        ]
    )

    if st.button("Compare Indicators"):

        try:
            if len(selected_indicators) < 2:
                raise ValueError(
                    "Please select at least two indicators."
                )

            indicator_data = {}

            with st.spinner("Retrieving economic indicators..."):

                for indicator in selected_indicators:

                    series_id = recommended_indicators[indicator]

                    update_economic_data(
                        series_id,
                        str(start_date),
                        str(end_date)
                    )

                    indicator_data[indicator] = load_economic_data(
                        series_id,
                        str(start_date),
                        str(end_date)
                    )

            # Align series by date; indicators can have different ranges and frequencies.
            comparison_data = pd.concat(
                indicator_data,
                axis=1
            )

            percentage_change_data = pd.DataFrame(
                index=comparison_data.index
            )

            # Use each series' first available value as the percentage-change baseline.
            for indicator in comparison_data.columns:

                series = comparison_data[indicator].dropna()

                if series.empty or series.iloc[0] == 0:
                    raise ValueError(
                        f"Cannot calculate percentage change for {indicator}."
                    )

                percentage_change_data[indicator] = (
                    (comparison_data[indicator] / series.iloc[0]) - 1
                ) * 100

            st.success("Successfully retrieved all indicators.")

            st.subheader("Economic Indicator Percentage Changes")

            fig = px.line(
                percentage_change_data,
                labels={
                    "value": "Percentage Change",
                    "index": "Date",
                    "variable": "Economic Indicator"
                },
                title="Percentage Change in Economic Indicators"
            )

            # Connect sparse observations so lower-frequency series remain readable.
            fig.update_traces(
                connectgaps=True
            )

            fig.update_layout(
                yaxis_ticksuffix="%",
                dragmode="pan"
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config=PLOTLY_CONFIG
            )

        except Exception as error:
            st.exception(error)
