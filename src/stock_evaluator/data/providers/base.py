from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta

from stock_evaluator.models.fundamentals import CompanyProfile, FundamentalPeriod
from stock_evaluator.models.market import PriceBar, PriceSeries, TickerSearchResult, is_valid_ticker


class ProviderError(RuntimeError):
    """Raised when a provider cannot fulfill a data request."""


class BaseProvider(ABC):
    """Abstract provider contract for market, fundamental, and profile data."""

    name: str = "base"

    def search_tickers(self, query: str, max_results: int = 8) -> list[TickerSearchResult]:
        raise ProviderError(f"Provider {self.name!r} does not support ticker search.")

    @abstractmethod
    def fetch_price_history(
        self,
        ticker: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> PriceSeries:
        raise NotImplementedError

    @abstractmethod
    def fetch_company_profile(self, ticker: str) -> CompanyProfile:
        raise NotImplementedError

    @abstractmethod
    def fetch_fundamentals(self, ticker: str) -> list[FundamentalPeriod]:
        raise NotImplementedError


class DemoProvider(BaseProvider):
    """Deterministic demo provider used for tests and quick local exploration."""

    name = "demo"

    def fetch_price_history(
        self,
        ticker: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> PriceSeries:
        if not is_valid_ticker(ticker):
            raise ProviderError("Ticker must contain 1-16 letters, numbers, dots, or hyphens.")

        end = end_date or date.today()
        if start_date is None:
            start = end - timedelta(days=365)
        else:
            start = start_date
        bars: list[PriceBar] = []
        current = max(90.0, float(len(ticker)) * 10 + 50)
        day_cursor = start
        while day_cursor <= end:
            change = 0.015 * (1 if day_cursor.day % 2 else -1)
            open_price = current
            close_price = current * (1 + change)
            high = max(open_price, close_price) * 1.02
            low = min(open_price, close_price) * 0.98
            bars.append(
                PriceBar(
                    timestamp=datetime.combine(day_cursor, datetime.min.time()),
                    open=open_price,
                    high=high,
                    low=low,
                    close=close_price,
                    adjusted_close=close_price,
                    volume=1_000_000.0,
                    source=self.name,
                    currency="USD",
                    metadata={"ticker": ticker},
                )
            )
            current = close_price
            day_cursor = day_cursor.fromordinal(day_cursor.toordinal() + 1)
        return PriceSeries(ticker=ticker, bars=bars, source=self.name, currency="USD")

    def fetch_company_profile(self, ticker: str) -> CompanyProfile:
        return CompanyProfile(
            ticker=ticker,
            company_name=f"{ticker} Demo Company",
            exchange="NASDAQ",
            sector="Technology",
            industry="Software",
            market_cap=1_200_000_000.0,
            source=self.name,
        )

    def fetch_fundamentals(self, ticker: str) -> list[FundamentalPeriod]:
        period_end = date.today()
        return [
            FundamentalPeriod(
                period_end=datetime.combine(period_end, datetime.min.time()),
                revenue=500_000_000.0,
                gross_profit=300_000_000.0,
                operating_income=180_000_000.0,
                ebitda=210_000_000.0,
                net_income=120_000_000.0,
                free_cash_flow=140_000_000.0,
                total_debt=100_000_000.0,
                cash_and_equivalents=70_000_000.0,
                total_equity=420_000_000.0,
                current_assets=260_000_000.0,
                current_liabilities=120_000_000.0,
                shares_outstanding=20_000_000.0,
                diluted_eps=6.0,
                currency="USD",
                source=self.name,
            )
        ]
