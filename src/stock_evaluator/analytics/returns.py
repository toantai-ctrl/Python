from __future__ import annotations

from collections.abc import Sequence


def _normalise(value: float | None) -> float | None:
    if value is None:
        return None
    if abs(value) < 1e-12:
        return 0.0
    return round(float(value), 12)


def daily_return(values: Sequence[float]) -> list[float | None]:
    """Return daily percentage change as a fraction.

    Formula: (current / previous) - 1 for consecutive observations.
    If the prior value is zero and the current value is also zero, we treat it as zero;
    otherwise the denominator is invalid and the function returns None for that step.
    """
    if len(values) < 2:
        return []

    result: list[float | None] = []
    for previous, current in zip(values, values[1:]):
        if previous == 0 and current == 0:
            result.append(0.0)
        elif previous == 0:
            result.append(None)
        else:
            result.append(_normalise((current / previous) - 1))
    return result


def cumulative_return(values: Sequence[float]) -> float | None:
    """Cumulative return for a sequence of values starting from a non-zero first value."""
    if not values:
        return None
    start = values[0]
    if start == 0:
        return 0.0 if all(value == 0 for value in values) else None
    return _normalise((values[-1] / start) - 1)


def period_return(start_value: float, end_value: float) -> float | None:
    """Return for a period from start to end."""
    if start_value == 0:
        return 0.0 if end_value == 0 else None
    return _normalise((end_value / start_value) - 1)


def moving_average(values: Sequence[float], window: int) -> list[float | None]:
    """Simple moving average, returning None for windows without enough data."""
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return [None for _ in values]

    averages: list[float | None] = []
    for index in range(len(values) - window + 1):
        slice_values = list(values[index : index + window])
        averages.append(_normalise(sum(slice_values) / window))
    return averages


def relative_performance(series: Sequence[float], benchmark: Sequence[float]) -> float | None:
    """Relative return of a security compared to a benchmark over the same period."""
    if not series or not benchmark:
        return None
    if len(series) != len(benchmark):
        raise ValueError("series and benchmark must have equal length")
    if series[0] == 0:
        return None
    security_return = (series[-1] / series[0]) - 1
    benchmark_return = (benchmark[-1] / benchmark[0]) - 1
    return _normalise(security_return - benchmark_return)
