from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class RiskSummary:
    volatility_annualized: float | None = None
    max_drawdown: float | None = None
    beta: float | None = None
    downside_deviation: float | None = None
    observation_window_days: int | None = None
    benchmark: str | None = None


@dataclass(slots=True)
class EvaluationSummary:
    ticker: str
    evaluation_date: datetime
    company_name: str | None = None
    price: float | None = None
    annualized_return: float | None = None
    volatility: float | None = None
    pe_ratio: float | None = None
    ps_ratio: float | None = None
    pb_ratio: float | None = None
    notes: list[str] = field(default_factory=list)
    methodology: str = "research-heuristic-v1"
