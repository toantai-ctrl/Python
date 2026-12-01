from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def annualized_volatility(returns: Sequence[float], periods_per_year: int = 252) -> float | None:
    """Annualized volatility for an observed series of returns."""
    if len(returns) < 2:
        return None
    observed = np.asarray(returns, dtype=float)
    return float(np.std(observed, ddof=1) * np.sqrt(periods_per_year))


def max_drawdown(values: Sequence[float]) -> float | None:
    """Maximum peak-to-trough drawdown as a fraction."""
    if not values:
        return None
    peak = values[0]
    worst = 0.0
    for value in values:
        if value > peak:
            peak = value
        drawdown = (peak - value) / peak if peak else 0.0
        worst = max(worst, drawdown)
    return worst


def beta(returns: Sequence[float], benchmark_returns: Sequence[float]) -> float | None:
    """Beta relative to a benchmark using covariance/variance convention."""
    if len(returns) != len(benchmark_returns) or len(returns) < 2:
        return None
    a = np.asarray(returns, dtype=float)
    b = np.asarray(benchmark_returns, dtype=float)
    var = float(np.var(b, ddof=1))
    if var == 0:
        return None
    return float(np.cov(a, b, ddof=1)[0, 1] / var)


def downside_deviation(returns: Sequence[float], target: float = 0.0) -> float | None:
    if len(returns) < 2:
        return None
    observed = np.asarray(returns, dtype=float)
    downside = observed[observed < target]
    if downside.size == 0:
        return 0.0
    return float(np.std(downside, ddof=1))
