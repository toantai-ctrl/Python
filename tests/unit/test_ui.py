from datetime import UTC, datetime

from stock_evaluator.models.analysis import EvaluationSummary
from stock_evaluator.models.fundamentals import FundamentalPeriod
from stock_evaluator.models.market import TickerSearchResult
from stock_evaluator.ui import (
    _format_metric,
    _format_money,
    _fundamentals_table,
    _summary_table,
    _ticker_option_label,
)


def test_ui_formats_fractions_as_percentages() -> None:
    assert _format_metric(0.246, "%", percent=True) == "24.60%"


def test_summary_table_shows_missing_metrics_explicitly() -> None:
    summary = EvaluationSummary(
        ticker="UNH",
        evaluation_date=datetime(2026, 11, 5, tzinfo=UTC),
        annualized_return=0.1,
        volatility=None,
    )

    table = _summary_table(summary).set_index("Metric")["Value"]

    assert table["Annualized return"] == "10.00%"
    assert table["Annualized volatility"] == "N/A"
    assert table["P/E"] == "N/A"


def test_ticker_search_label_includes_symbol_company_and_exchange() -> None:
    result = TickerSearchResult(
        symbol="UNH",
        name="UnitedHealth Group Incorporated",
        exchange="NYSE",
    )

    assert _ticker_option_label(result) == "UNH — UnitedHealth Group Incorporated · NYSE"


def test_money_formatter_abbreviates_millions_and_billions() -> None:
    assert _format_money(1_250_000_000, "USD") == "1.25B USD"
    assert _format_money(12_500_000, "USD") == "12.50M USD"
    assert _format_money(125_000, "USD") == "125,000.00 USD"
    assert _format_money(-2_000_000_000, "USD") == "-2.00B USD"
    assert _format_money(None, "USD") == "N/A"


def test_fundamentals_table_formats_monetary_columns() -> None:
    period = FundamentalPeriod(
        period_end=datetime(2024, 12, 31, tzinfo=UTC),
        revenue=1_500_000_000,
        gross_profit=750_000_000,
        operating_income=100_000_000,
        net_income=50_000_000,
        free_cash_flow=25_000_000,
        total_debt=5_000_000,
        total_equity=3_000_000,
    )

    row = _fundamentals_table([period]).iloc[0]

    assert row["Revenue"] == "1.50B USD"
    assert row["Gross profit"] == "750.00M USD"
    assert row["Net income"] == "50.00M USD"
    assert row["Equity"] == "3.00M USD"

