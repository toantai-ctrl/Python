from datetime import date, datetime

import pandas as pd
import pytest

from stock_evaluator.data.providers import yahoo_finance
from stock_evaluator.data.providers.base import ProviderError
from stock_evaluator.data.providers.yahoo_finance import YahooFinanceProvider
from stock_evaluator.models.market import is_valid_ticker


class FakeTicker:
    def __init__(self) -> None:
        self.history_kwargs: dict[str, object] = {}
        self.financials = pd.DataFrame(
            {
                pd.Timestamp("2024-12-31"): {
                    "Total Revenue": 1000.0,
                    "Gross Profit": 600.0,
                    "Operating Income": 200.0,
                    "EBITDA": 250.0,
                    "Net Income": 150.0,
                    "Diluted EPS": 3.0,
                }
            }
        )
        self.balance_sheet = pd.DataFrame(
            {
                pd.Timestamp("2024-12-31"): {
                    "Total Debt": 100.0,
                    "Cash And Cash Equivalents": 50.0,
                    "Stockholders Equity": 400.0,
                    "Current Assets": 200.0,
                    "Current Liabilities": 100.0,
                    "Ordinary Shares Number": 50.0,
                }
            }
        )
        self.cashflow = pd.DataFrame({pd.Timestamp("2024-12-31"): {"Free Cash Flow": 120.0}})

    def history(self, **kwargs: object) -> pd.DataFrame:
        self.history_kwargs = kwargs
        index = pd.DatetimeIndex(["2024-01-30", "2024-01-31"], tz="America/New_York")
        return pd.DataFrame(
            {
                "Open": [98.0, 100.0],
                "High": [101.0, 103.0],
                "Low": [97.0, 99.0],
                "Close": [100.0, 102.0],
                "Adj Close": [99.0, 101.0],
                "Volume": [1_000_000, 1_100_000],
            },
            index=index,
        )

    def get_info(self) -> dict[str, object]:
        return {
            "longName": "Example Corporation",
            "fullExchangeName": "NasdaqGS",
            "sector": "Technology",
            "industry": "Software",
            "currency": "USD",
            "marketCap": 1_000_000,
        }


def test_fetch_price_history_normalizes_daily_data_and_inclusive_end_date() -> None:
    ticker = FakeTicker()
    provider = YahooFinanceProvider(ticker_factory=lambda _: ticker)

    series = provider.fetch_price_history("TEST", end_date=date(2024, 1, 31))

    assert len(series.bars) == 2
    assert series.bars[-1].close == 102.0
    assert series.bars[-1].adjusted_close == 101.0
    assert series.source == "Yahoo Finance via yfinance"
    assert series.retrieved_at is not None
    assert ticker.history_kwargs["start"] == datetime(2023, 1, 31)
    assert ticker.history_kwargs["end"] == pd.Timestamp("2024-02-01")
    assert ticker.history_kwargs["auto_adjust"] is False


def test_fetch_profile_and_annual_fundamentals() -> None:
    provider = YahooFinanceProvider(ticker_factory=lambda _: FakeTicker())

    profile = provider.fetch_company_profile("TEST")
    periods = provider.fetch_fundamentals("TEST")

    assert profile.company_name == "Example Corporation"
    assert profile.exchange == "NasdaqGS"
    assert len(periods) == 1
    assert periods[0].revenue == 1000.0
    assert periods[0].free_cash_flow == 120.0
    assert periods[0].period_end.date() == date(2024, 12, 31)
    assert periods[0].metadata["period_type"] == "annual"


def test_empty_history_is_reported_as_provider_error() -> None:
    class EmptyHistoryTicker(FakeTicker):
        def history(self, **kwargs: object) -> pd.DataFrame:
            return pd.DataFrame()

    provider = YahooFinanceProvider(ticker_factory=lambda _: EmptyHistoryTicker())

    with pytest.raises(ProviderError, match="no daily price history"):
        provider.fetch_price_history("TEST")


def test_search_tickers_returns_unique_equities(monkeypatch) -> None:
    class FakeSearch:
        def __init__(self, query: str, **kwargs: object) -> None:
            assert query == "UnitedHealth"
            assert kwargs["max_results"] == 8
            self.quotes = [
                {
                    "symbol": "UNH",
                    "quoteType": "EQUITY",
                    "longname": "UnitedHealth Group Incorporated",
                    "exchDisp": "NYSE",
                    "sectorDisp": "Healthcare",
                },
                {
                    "symbol": "UNH",
                    "quoteType": "EQUITY",
                    "shortname": "Duplicate result",
                },
                {
                    "symbol": "SUNH0=F",
                    "quoteType": "FUTURE",
                    "longname": "Futures contract",
                },
                {
                    "symbol": "BRK-B",
                    "quoteType": "EQUITY",
                    "shortname": "Berkshire Hathaway Inc.",
                },
            ]

    monkeypatch.setattr(yahoo_finance.yf, "Search", FakeSearch)
    provider = YahooFinanceProvider()

    results = provider.search_tickers(" UnitedHealth ")

    assert [result.symbol for result in results] == ["UNH", "BRK-B"]
    assert results[0].name == "UnitedHealth Group Incorporated"
    assert results[0].exchange == "NYSE"
    assert is_valid_ticker("BRK.B")
    assert not is_valid_ticker("=BAD")


def test_search_tickers_validates_query_and_result_limit() -> None:
    provider = YahooFinanceProvider()

    with pytest.raises(ValueError, match="company name or ticker"):
        provider.search_tickers(" ")
    with pytest.raises(ValueError, match="max_results"):
        provider.search_tickers("Example", max_results=0)
