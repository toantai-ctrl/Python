from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd


def sma(values: Sequence[float], window: int) -> list[float | None]:
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return [None for _ in values]
    series = pd.Series(values)
    result = series.rolling(window).mean().dropna().tolist()
    return [float(value) for value in result]


def ema(values: Sequence[float], window: int) -> list[float | None]:
    if window <= 0:
        raise ValueError("window must be positive")
    series = pd.Series(values)
    result = series.ewm(span=window, adjust=False).mean().tolist()
    return [None if pd.isna(value) else float(value) for value in result]


def rsi(values: Sequence[float], window: int = 14) -> list[float | None]:
    if len(values) <= window:
        return [None for _ in values]

    series = pd.Series(values)
    delta = series.diff()
    gains = delta.clip(lower=0)
    losses = (-delta).clip(lower=0)
    avg_gain = gains.rolling(window=window).mean()
    avg_loss = losses.rolling(window=window).mean().replace(0, 1e-12)
    rs = avg_gain / avg_loss
    rsi_values = 100 - (100 / (1 + rs))
    result = [None for _ in values]
    for index, value in enumerate(rsi_values.tolist()):
        if not pd.isna(value):
            result[index] = float(value)
    return result


def macd(values: Sequence[float], fast: int = 12, slow: int = 26, signal: int = 9) -> dict[str, list[float | None]]:
    if not values:
        return {"macd": [], "signal": [], "histogram": []}

    fast_eff = min(fast, max(2, len(values) - 1))
    slow_eff = min(slow, max(2, len(values)))
    series = pd.Series(values)
    fast_ema = series.ewm(span=fast_eff, adjust=False).mean()
    slow_ema = series.ewm(span=slow_eff, adjust=False).mean()
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm(span=max(1, min(signal, len(values))), adjust=False).mean()
    histogram = macd_line - signal_line
    return {
        "macd": [float(value) for value in macd_line.tolist()],
        "signal": [float(value) for value in signal_line.tolist()],
        "histogram": [float(value) for value in histogram.tolist()],
    }


def atr(high: Sequence[float], low: Sequence[float], close: Sequence[float], window: int = 14) -> list[float | None]:
    if not (len(high) == len(low) == len(close)):
        raise ValueError("high, low, and close must have equal lengths")
    if len(high) < window:
        return [None for _ in high]

    true_ranges = []
    for i in range(len(high)):
        if i == 0:
            true_ranges.append(max(high[i] - low[i], abs(high[i] - close[i]), abs(low[i] - close[i])))
        else:
            prev_close = close[i - 1]
            true_ranges.append(max(high[i] - low[i], abs(high[i] - prev_close), abs(low[i] - prev_close)))
    series = pd.Series(true_ranges)
    return [None if pd.isna(value) else float(value) for value in series.rolling(window).mean().tolist()]
