from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class CompanyProfile:
    ticker: str
    company_name: str
    exchange: str
    sector: str | None = None
    industry: str | None = None
    currency: str = "USD"
    market_cap: float | None = None
    source: str = "unknown"
    retrieved_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FundamentalPeriod:
    """Single-period financial statement snapshot."""

    period_end: datetime
    revenue: float | None = None
    gross_profit: float | None = None
    operating_income: float | None = None
    ebitda: float | None = None
    net_income: float | None = None
    free_cash_flow: float | None = None
    total_debt: float | None = None
    cash_and_equivalents: float | None = None
    total_equity: float | None = None
    current_assets: float | None = None
    current_liabilities: float | None = None
    shares_outstanding: float | None = None
    diluted_eps: float | None = None
    currency: str = "USD"
    source: str = "unknown"
    retrieved_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
