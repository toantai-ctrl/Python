from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

_TICKER_PATTERN = re.compile(r"^[A-Z0-9]+(?:[.-][A-Z0-9]+)*$")


def is_valid_ticker(ticker: str) -> bool:
    return len(ticker) <= 16 and _TICKER_PATTERN.fullmatch(ticker.upper()) is not None


@dataclass(slots=True)
class TickerSearchResult:
    """Publicly traded instrument returned by company symbol search."""

    symbol: str
    name: str
    exchange: str | None = None
    sector: str | None = None
    industry: str | None = None


@dataclass(slots=True)
class PriceBar:
    """Normalized daily OHLCV market bar."""

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    adjusted_close: float | None = None
    volume: float | None = None
    currency: str = "USD"
    source: str = "unknown"
    data_frequency: str = "daily"
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.timestamp.tzinfo is None:
            self.timestamp = self.timestamp.replace(tzinfo=UTC)


@dataclass(slots=True)
class PriceSeries:
    """Container for prices plus source metadata."""

    ticker: str
    bars: list[PriceBar]
    source: str = "unknown"
    retrieved_at: datetime | None = None
    currency: str = "USD"
