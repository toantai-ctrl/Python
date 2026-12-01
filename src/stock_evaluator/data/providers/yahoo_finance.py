from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from math import isfinite
from typing import Protocol, SupportsFloat, cast

import pandas as pd
import yfinance as yf

from stock_evaluator.config import Settings
from stock_evaluator.data.providers.base import BaseProvider, ProviderError
from stock_evaluator.models.fundamentals import CompanyProfile, FundamentalPeriod
from stock_evaluator.models.market import (
    PriceBar,
    PriceSeries,
    TickerSearchResult,
    is_valid_ticker,
)


class YahooTicker(Protocol):
    def history(self, **kwargs: object) -> pd.DataFrame: ...

    def get_info(self) -> dict[str, object]: ...

    @property
    def financials(self) -> pd.DataFrame: ...

    @property
    def balance_sheet(self) -> pd.DataFrame: ...

    @property
    def cashflow(self) -> pd.DataFrame: ...


def _number(value: object) -> float | None:
    if value is None:
        return None
    try:
        result = float(cast(SupportsFloat, value))
    except (TypeError, ValueError):
        return None
    return result if isfinite(result) else None


def _date_from_column(value: object) -> date | None:
    try:
        timestamp = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(timestamp):
        return None
    return cast(date, timestamp.date())


class YahooFinanceProvider(BaseProvider):
    """Yahoo Finance daily history and annual fundamentals via yfinance."""

    name = "yfinance"
    source_name = "Yahoo Finance via yfinance"

    def __init__(
        self,
        ticker_factory: Callable[[str], YahooTicker] | None = None,
        request_timeout: float | None = None,
    ) -> None:
        self._ticker_factory = ticker_factory or cast(Callable[[str], YahooTicker], yf.Ticker)
        self._request_timeout = (
            request_timeout if request_timeout is not None else Settings().request_timeout
        )

    def _ticker(self, ticker: str) -> YahooTicker:
        if not is_valid_ticker(ticker):
            raise ProviderError("Ticker must contain 1-16 letters, numbers, dots, or hyphens.")
        return self._ticker_factory(ticker.upper())

    def search_tickers(self, query: str, max_results: int = 8) -> list[TickerSearchResult]:
        query = query.strip()
        if not query:
            raise ValueError("Enter a company name or ticker to search.")
        if not 1 <= max_results <= 20:
            raise ValueError("max_results must be between 1 and 20.")

        try:
            search = yf.Search(
                query,
                max_results=max_results,
                news_count=0,
                lists_count=0,
                timeout=self._request_timeout,
            )
            quotes = search.quotes
        except Exception as exc:
            raise ProviderError(
                f"Yahoo Finance company search failed: {type(exc).__name__}."
            ) from exc

        results: list[TickerSearchResult] = []
        seen_symbols: set[str] = set()
        for quote in quotes:
            if not isinstance(quote, dict):
                continue
            symbol = quote.get("symbol")
            quote_type = quote.get("quoteType")
            name = quote.get("longname") or quote.get("shortname")
            if (
                not isinstance(symbol, str)
                or not is_valid_ticker(symbol)
                or quote_type != "EQUITY"
                or not isinstance(name, str)
                or symbol in seen_symbols
            ):
                continue
            seen_symbols.add(symbol)
            results.append(
                TickerSearchResult(
                    symbol=symbol,
                    name=name,
                    exchange=(
                        quote.get("exchDisp") if isinstance(quote.get("exchDisp"), str) else None
                    ),
                    sector=(
                        quote.get("sectorDisp")
                        if isinstance(quote.get("sectorDisp"), str)
                        else None
                    ),
                    industry=(
                        quote.get("industryDisp")
                        if isinstance(quote.get("industryDisp"), str)
                        else None
                    ),
                )
            )
            if len(results) >= max_results:
                break
        return results

    @staticmethod
    def _request(ticker: str, operation: str, callback: Callable[[], object]) -> object:
        try:
            return callback()
        except Exception as exc:
            raise ProviderError(
                f"Yahoo Finance {operation} request failed for {ticker}: {type(exc).__name__}."
            ) from exc

    def fetch_price_history(
        self,
        ticker: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> PriceSeries:
        client = self._ticker(ticker)
        query: dict[str, object] = {
            "interval": "1d",
            "auto_adjust": False,
            "actions": False,
            "timeout": self._request_timeout,
        }
        if start_date is None and end_date is None:
            query["period"] = "1y"
        else:
            history_start = start_date
            if history_start is None and end_date is not None:
                history_start = end_date - timedelta(days=365)
            if history_start is not None:
                query["start"] = datetime.combine(history_start, time.min)
            if end_date is not None:
                query["end"] = datetime.combine(end_date + timedelta(days=1), time.min)

        history = self._request(
            ticker,
            "daily price history",
            lambda: client.history(**query),
        )
        if not isinstance(history, pd.DataFrame) or history.empty:
            raise ProviderError(f"Yahoo Finance returned no daily price history for {ticker}.")

        required_columns = {"Open", "High", "Low", "Close"}
        missing_columns = required_columns.difference(history.columns)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ProviderError(f"Yahoo Finance price history for {ticker} is missing: {missing}.")

        retrieved_at = datetime.now(UTC)
        currency = "USD"
        bars: list[PriceBar] = []
        for timestamp, row in history.iterrows():
            open_price = _number(row["Open"])
            high = _number(row["High"])
            low = _number(row["Low"])
            close = _number(row["Close"])
            if open_price is None or high is None or low is None or close is None:
                continue
            bar_timestamp = timestamp.to_pydatetime()
            bars.append(
                PriceBar(
                    timestamp=bar_timestamp,
                    open=open_price,
                    high=high,
                    low=low,
                    close=close,
                    adjusted_close=_number(row.get("Adj Close")),
                    volume=_number(row.get("Volume")),
                    currency=currency,
                    source=self.source_name,
                    data_frequency="daily",
                    metadata={
                        "market_timezone": str(history.index.tz or "UTC"),
                        "freshness": "latest available daily history; not guaranteed real-time",
                    },
                )
            )

        if not bars:
            raise ProviderError(f"Yahoo Finance returned no valid OHLC rows for {ticker}.")
        return PriceSeries(
            ticker=ticker.upper(),
            bars=bars,
            source=self.source_name,
            retrieved_at=retrieved_at,
            currency=currency,
        )

    def fetch_company_profile(self, ticker: str) -> CompanyProfile:
        client = self._ticker(ticker)
        info = self._request(
            ticker,
            "company profile",
            client.get_info,
        )
        if not isinstance(info, dict) or not info:
            raise ProviderError(f"Yahoo Finance returned no company profile for {ticker}.")

        company_name = info.get("longName") or info.get("shortName")
        exchange = info.get("fullExchangeName") or info.get("exchange")
        if not isinstance(company_name, str) or not isinstance(exchange, str):
            raise ProviderError(
                f"Yahoo Finance profile for {ticker} is missing company name or exchange."
            )

        market_cap = _number(info.get("marketCap"))
        currency = info.get("currency")
        retrieved_at = datetime.now(UTC)
        return CompanyProfile(
            ticker=ticker.upper(),
            company_name=company_name,
            exchange=exchange,
            sector=info.get("sector") if isinstance(info.get("sector"), str) else None,
            industry=info.get("industry") if isinstance(info.get("industry"), str) else None,
            currency=currency if isinstance(currency, str) else "USD",
            market_cap=market_cap,
            source=self.source_name,
            retrieved_at=retrieved_at,
        )

    @staticmethod
    def _row_value(
        frame: pd.DataFrame,
        period_end: date,
        row_names: tuple[str, ...],
    ) -> float | None:
        if frame.empty:
            return None

        matching_column = next(
            (column for column in frame.columns if _date_from_column(column) == period_end),
            None,
        )
        if matching_column is None:
            return None

        normalized_names = {name.casefold() for name in row_names}
        for row_name in frame.index:
            if str(row_name).casefold() in normalized_names:
                return _number(frame.loc[row_name, matching_column])
        return None

    def fetch_fundamentals(self, ticker: str) -> list[FundamentalPeriod]:
        client = self._ticker(ticker)
        financials = self._request(ticker, "annual income statement", lambda: client.financials)
        balance_sheet = self._request(ticker, "annual balance sheet", lambda: client.balance_sheet)
        cashflow = self._request(ticker, "annual cash flow", lambda: client.cashflow)
        if not isinstance(financials, pd.DataFrame):
            raise ProviderError(
                f"Yahoo Finance returned a malformed income statement for {ticker}."
            )
        if not isinstance(balance_sheet, pd.DataFrame):
            raise ProviderError(f"Yahoo Finance returned a malformed balance sheet for {ticker}.")
        if not isinstance(cashflow, pd.DataFrame):
            raise ProviderError(
                f"Yahoo Finance returned a malformed cash flow statement for {ticker}."
            )

        income_periods = sorted(
            {
                period
                for column in financials.columns
                if (period := _date_from_column(column)) is not None
            }
        )
        retrieved_at = datetime.now(UTC)
        results: list[FundamentalPeriod] = []
        for period in income_periods:
            results.append(
                FundamentalPeriod(
                    period_end=datetime.combine(period, time.min, tzinfo=UTC),
                    revenue=self._row_value(
                        financials, period, ("Total Revenue", "Operating Revenue")
                    ),
                    gross_profit=self._row_value(financials, period, ("Gross Profit",)),
                    operating_income=self._row_value(financials, period, ("Operating Income",)),
                    ebitda=self._row_value(financials, period, ("EBITDA",)),
                    net_income=self._row_value(
                        financials, period, ("Net Income", "Net Income Common Stockholders")
                    ),
                    free_cash_flow=self._row_value(cashflow, period, ("Free Cash Flow",)),
                    total_debt=self._row_value(
                        balance_sheet, period, ("Total Debt", "Long Term Debt")
                    ),
                    cash_and_equivalents=self._row_value(
                        balance_sheet,
                        period,
                        (
                            "Cash And Cash Equivalents",
                            "Cash Cash Equivalents And Short Term Investments",
                        ),
                    ),
                    total_equity=self._row_value(
                        balance_sheet,
                        period,
                        ("Stockholders Equity", "Total Equity Gross Minority Interest"),
                    ),
                    current_assets=self._row_value(balance_sheet, period, ("Current Assets",)),
                    current_liabilities=self._row_value(
                        balance_sheet, period, ("Current Liabilities",)
                    ),
                    shares_outstanding=self._row_value(
                        balance_sheet,
                        period,
                        ("Ordinary Shares Number", "Share Issued"),
                    ),
                    diluted_eps=self._row_value(
                        financials,
                        period,
                        ("Diluted EPS", "Diluted EPS Continuing Operations"),
                    ),
                    source=self.source_name,
                    retrieved_at=retrieved_at,
                    metadata={"period_type": "annual"},
                )
            )
        return results
