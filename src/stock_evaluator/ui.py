from __future__ import annotations

from datetime import date

import pandas as pd
import pyodbc
import streamlit as st

from stock_evaluator.data.providers.base import ProviderError
from stock_evaluator.data.repository import MarketDataRepository
from stock_evaluator.models.analysis import EvaluationSummary
from stock_evaluator.models.fundamentals import CompanyProfile, FundamentalPeriod
from stock_evaluator.models.market import PriceSeries, TickerSearchResult, is_valid_ticker
from stock_evaluator.services.evaluation_service import EvaluationService


def _format_metric(value: float | None, suffix: str = "", *, percent: bool = False) -> str:
    if value is None:
        return "N/A"
    if percent:
        value *= 100
    return f"{value:,.2f}{suffix}"


def _format_money(value: float | None, currency: str) -> str:
    if value is None:
        return "N/A"
    magnitude = abs(value)
    if magnitude >= 1_000_000_000:
        return f"{value / 1_000_000_000:,.2f}B {currency}"
    if magnitude >= 1_000_000:
        return f"{value / 1_000_000:,.2f}M {currency}"
    return f"{value:,.2f} {currency}"


def _summary_table(summary: EvaluationSummary) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Metric": "Annualized return",
                "Value": _format_metric(summary.annualized_return, "%", percent=True),
            },
            {
                "Metric": "Annualized volatility",
                "Value": _format_metric(summary.volatility, "%", percent=True),
            },
            {"Metric": "P/E", "Value": _format_metric(summary.pe_ratio)},
            {"Metric": "P/S", "Value": _format_metric(summary.ps_ratio)},
            {"Metric": "P/B", "Value": _format_metric(summary.pb_ratio)},
        ]
    )


def _price_table(series: PriceSeries) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Date": bar.timestamp.date(),
                "Open": bar.open,
                "High": bar.high,
                "Low": bar.low,
                "Close": bar.close,
                "Adjusted close": bar.adjusted_close,
                "Volume": bar.volume,
                "Currency": bar.currency,
            }
            for bar in series.bars
        ]
    ).sort_values("Date", ascending=False)


def _fundamentals_table(periods: list[FundamentalPeriod]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Period end": period.period_end.date(),
                "Revenue": _format_money(period.revenue, period.currency),
                "Gross profit": _format_money(period.gross_profit, period.currency),
                "Operating income": _format_money(period.operating_income, period.currency),
                "Net income": _format_money(period.net_income, period.currency),
                "Free cash flow": _format_money(period.free_cash_flow, period.currency),
                "Total debt": _format_money(period.total_debt, period.currency),
                "Equity": _format_money(period.total_equity, period.currency),
            }
            for period in periods
        ]
    ).sort_values("Period end", ascending=False)


def _ticker_option_label(result: TickerSearchResult) -> str:
    exchange = f" · {result.exchange}" if result.exchange else ""
    return f"{result.symbol} — {result.name}{exchange}"


def _render_summary(
    summary: EvaluationSummary,
    profile: CompanyProfile,
    prices: PriceSeries,
    fundamentals: list[FundamentalPeriod],
) -> None:
    st.header(f"{summary.ticker} — {summary.company_name or summary.ticker}")
    st.caption(
        f"{profile.exchange} · {profile.sector or 'Sector unavailable'} · "
        f"Evaluation date: {summary.evaluation_date.date().isoformat()}"
    )
    if summary.price is not None:
        st.metric(f"Latest daily close ({profile.currency})", f"{summary.price:,.2f}")

    columns = st.columns(4)
    columns[0].metric(
        "Annualized return",
        _format_metric(summary.annualized_return, "%", percent=True),
    )
    columns[1].metric(
        "Annualized volatility",
        _format_metric(summary.volatility, "%", percent=True),
    )
    columns[2].metric("P/E", _format_metric(summary.pe_ratio))
    columns[3].metric("P/S", _format_metric(summary.ps_ratio))

    st.subheader("Price history")
    if prices.bars:
        chart = pd.DataFrame(
            [
                {
                    "Date": bar.timestamp,
                    "Close": bar.close,
                    "Adjusted close": bar.adjusted_close,
                }
                for bar in prices.bars
            ]
        ).set_index("Date")
        st.line_chart(chart)
        st.caption(
            f"Source: {prices.source} · Retrieved: "
            f"{prices.retrieved_at.isoformat() if prices.retrieved_at else 'not provided'} · "
            "Daily data; not guaranteed real-time."
        )
        with st.expander("Daily OHLCV data"):
            st.dataframe(_price_table(prices), use_container_width=True, hide_index=True)
    else:
        st.info("No price history is available for this ticker and date.")

    st.subheader("Valuation and risk")
    st.dataframe(_summary_table(summary), use_container_width=True, hide_index=True)

    st.subheader("Annual fundamentals")
    if fundamentals:
        st.dataframe(
            _fundamentals_table(fundamentals),
            use_container_width=True,
            hide_index=True,
        )
        st.caption("Monetary values are abbreviated in millions (M) or billions (B).")
        st.caption("Annual statements are not point-in-time historical snapshots.")
    else:
        st.info("Annual fundamentals are unavailable from the selected provider.")

    st.subheader("Methodology and data notes")
    st.write(f"Methodology version: `{summary.methodology}`")
    for note in summary.notes:
        st.write(f"- {note}")
    st.caption(
        "Research and educational information only. Historical performance and risk metrics "
        "do not guarantee future results and are not investment recommendations."
    )


def main() -> None:
    st.set_page_config(page_title="Stock Evaluator", page_icon="📈", layout="wide")
    title_column, search_column = st.columns([2, 1])
    with title_column:
        st.title("Stock Evaluator")
        st.caption("Research dashboard · Daily market data may be delayed.")

    with search_column:
        with st.container(border=True):
            st.caption("Company search")
            with st.form("company_search_form"):
                search_input, search_button = st.columns([4, 1])
                company_query = search_input.text_input(
                    "Find company or ticker",
                    placeholder="Company or symbol",
                    label_visibility="collapsed",
                    key="company_search_query",
                )
                search_submitted = search_button.form_submit_button("Find")

            if search_submitted:
                if not company_query.strip():
                    st.session_state.pop("ticker_search_results", None)
                    st.warning("Enter a company name or ticker to search.")
                else:
                    try:
                        results = MarketDataRepository().search_tickers(company_query)
                        st.session_state["ticker_search_results"] = results
                        if not results:
                            st.info("No listed companies matched that search.")
                    except (ProviderError, ValueError) as exc:
                        st.session_state.pop("ticker_search_results", None)
                        st.error(f"Company search failed: {exc}")

            search_results = st.session_state.get("ticker_search_results", [])
            if search_results:
                selected_result = st.selectbox(
                    "Matching companies",
                    options=search_results,
                    format_func=_ticker_option_label,
                    label_visibility="collapsed",
                    key="selected_ticker_result",
                )
                if st.button("Use ticker", key="use_selected_ticker"):
                    st.session_state["ticker_input"] = selected_result.symbol
                    st.rerun()

    with st.form("evaluation_form"):
        columns = st.columns([2, 1, 1])
        ticker = (
            columns[0]
            .text_input(
                "Ticker",
                value="UNH",
                max_chars=16,
                key="ticker_input",
            )
            .strip()
            .upper()
        )
        as_of = columns[1].date_input("Evaluation date", value=date.today())
        submitted = columns[2].form_submit_button("Evaluate", type="primary")

    if submitted:
        if not is_valid_ticker(ticker):
            st.error("Enter a valid ticker using letters, numbers, dots, or hyphens.")
            st.stop()
        try:
            with st.spinner(f"Evaluating {ticker}..."):
                service = EvaluationService()
                summary = service.evaluate_ticker(ticker, as_of)
                repository = service.repository
                prices = repository.get_price_history(ticker, end_date=as_of)
                profile = repository.get_company_profile(ticker)
                fundamentals = repository.get_fundamentals(ticker)
            st.session_state["evaluation"] = {
                "summary": summary,
                "prices": prices,
                "profile": profile,
                "fundamentals": fundamentals,
            }
        except (ProviderError, RuntimeError, ValueError, pyodbc.Error) as exc:
            st.error(f"Evaluation failed: {exc}")
            st.stop()

    result = st.session_state.get("evaluation")
    if result:
        _render_summary(
            result["summary"],
            result["profile"],
            result["prices"],
            result["fundamentals"],
        )


if __name__ == "__main__":
    main()
