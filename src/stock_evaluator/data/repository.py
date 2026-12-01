from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime

from stock_evaluator.config import Settings
from stock_evaluator.data.cache import DataCache
from stock_evaluator.data.providers.base import BaseProvider, DemoProvider, ProviderError
from stock_evaluator.data.providers.yahoo_finance import YahooFinanceProvider
from stock_evaluator.models.fundamentals import CompanyProfile, FundamentalPeriod
from stock_evaluator.models.market import PriceBar, PriceSeries, TickerSearchResult


class MarketDataRepository:
    def __init__(
        self, provider: BaseProvider | None = None, cache: DataCache | None = None
    ) -> None:
        settings = Settings()
        self.provider = provider or self._build_provider(settings.provider)
        self.cache = cache or DataCache(settings.cache_dir)

    @staticmethod
    def _build_provider(name: str) -> BaseProvider:
        providers: dict[str, type[BaseProvider]] = {
            "demo": DemoProvider,
            "yahoo": YahooFinanceProvider,
            "yfinance": YahooFinanceProvider,
        }
        try:
            return providers[name.strip().lower()]()
        except KeyError as exc:
            choices = ", ".join(sorted(providers))
            raise ProviderError(
                f"Unknown market data provider {name!r}; choose from {choices}."
            ) from exc

    @staticmethod
    def _serialize_value(value):
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, dict):
            return {key: MarketDataRepository._serialize_value(item) for key, item in value.items()}
        if isinstance(value, list):
            return [MarketDataRepository._serialize_value(item) for item in value]
        return value

    @staticmethod
    def _restore_price_bars(raw_bars: list[dict]) -> list[PriceBar]:
        bars: list[PriceBar] = []
        for item in raw_bars:
            payload = dict(item)
            if isinstance(payload.get("timestamp"), str):
                payload["timestamp"] = datetime.fromisoformat(payload["timestamp"])
            bars.append(PriceBar(**payload))
        return bars

    @staticmethod
    def _restore_company_profile(raw: dict) -> CompanyProfile:
        payload = dict(raw)
        for field in ("retrieved_at",):
            value = payload.get(field)
            if isinstance(value, str):
                payload[field] = datetime.fromisoformat(value)
        return CompanyProfile(**payload)

    @staticmethod
    def _restore_fundamentals(raw: list[dict]) -> list[FundamentalPeriod]:
        items: list[FundamentalPeriod] = []
        for entry in raw:
            payload = dict(entry)
            if isinstance(payload.get("period_end"), str):
                payload["period_end"] = datetime.fromisoformat(payload["period_end"])
            if isinstance(payload.get("retrieved_at"), str):
                payload["retrieved_at"] = datetime.fromisoformat(payload["retrieved_at"])
            items.append(FundamentalPeriod(**payload))
        return items

    def get_price_history(
        self,
        ticker: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> PriceSeries:
        key = f"{self.provider.name}:{ticker}:{start_date or 'all'}:{end_date or 'all'}"
        cached = self.cache.get("prices", key)
        if cached is not None:
            bars = cached.get("bars", [])
            if bars:
                return PriceSeries(
                    ticker=ticker,
                    bars=self._restore_price_bars(bars),
                    source=cached.get("source", self.provider.name),
                    retrieved_at=(
                        datetime.fromisoformat(cached["retrieved_at"])
                        if cached.get("retrieved_at")
                        else None
                    ),
                    currency=cached.get("currency", "USD"),
                )

        series = self.provider.fetch_price_history(ticker, start_date=start_date, end_date=end_date)
        self.cache.set(
            "prices",
            key,
            {
                "bars": [self._serialize_value(asdict(bar)) for bar in series.bars],
                "source": series.source,
                "retrieved_at": self._serialize_value(series.retrieved_at),
                "currency": series.currency,
            },
            ttl_hours=0.25 if self.provider.name == "yfinance" else None,
        )
        return series

    def get_company_profile(self, ticker: str) -> CompanyProfile:
        key = f"{self.provider.name}:profile:{ticker}"
        cached = self.cache.get("profiles", key)
        if cached is not None:
            return self._restore_company_profile(cached)
        profile = self.provider.fetch_company_profile(ticker)
        self.cache.set("profiles", key, self._serialize_value(asdict(profile)))
        return profile

    def get_fundamentals(self, ticker: str) -> list[FundamentalPeriod]:
        key = f"{self.provider.name}:fundamentals:{ticker}"
        cached = self.cache.get("fundamentals", key)
        if cached is not None:
            return self._restore_fundamentals(cached)
        series = self.provider.fetch_fundamentals(ticker)
        self.cache.set(
            "fundamentals", key, [self._serialize_value(asdict(item)) for item in series]
        )
        return series

    def search_tickers(self, query: str, max_results: int = 8) -> list[TickerSearchResult]:
        search_provider = (
            self.provider
            if isinstance(self.provider, YahooFinanceProvider)
            else YahooFinanceProvider()
        )
        return search_provider.search_tickers(query, max_results=max_results)
