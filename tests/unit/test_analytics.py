import math

from stock_evaluator.analytics.fundamentals import current_ratio, debt_to_equity, revenue_growth
from stock_evaluator.analytics.returns import cumulative_return, daily_return, moving_average, period_return, relative_performance
from stock_evaluator.analytics.risk import annualized_volatility, beta, downside_deviation, max_drawdown
from stock_evaluator.analytics.technicals import atr, ema, macd, rsi, sma
from stock_evaluator.analytics.valuation import ev_ebitda, free_cash_flow_yield, pb_ratio, pe_ratio, ps_ratio


def test_daily_return_and_cumulative_return() -> None:
    values = [100.0, 110.0, 121.0]
    assert daily_return(values) == [0.1, 0.1]
    assert cumulative_return(values) == 0.21


def test_period_return_and_relative_performance() -> None:
    assert period_return(100.0, 125.0) == 0.25
    assert relative_performance([100.0, 125.0], [100.0, 110.0]) == 0.15


def test_moving_average_handles_short_history() -> None:
    assert moving_average([1.0, 2.0, 3.0], 4) == [None, None, None]
    assert moving_average([1.0, 2.0, 3.0, 4.0], 2) == [1.5, 2.5, 3.5]


def test_revenue_growth_and_ratios() -> None:
    assert revenue_growth([100.0, 125.0, 150.0]) == 0.5
    assert current_ratio(200.0, 100.0) == 2.0
    assert debt_to_equity(50.0, 100.0) == 0.5


def test_pe_and_book_ratios() -> None:
    assert pe_ratio(100.0, 10.0) == 10.0
    assert pb_ratio(100.0, 25.0) == 4.0
    assert ps_ratio(100.0, 20.0) == 5.0
    assert ev_ebitda(1000.0, 200.0) == 5.0
    assert free_cash_flow_yield(50.0, 1000.0) == 0.05


def test_technical_indicators() -> None:
    assert sma([1.0, 2.0, 3.0, 4.0], 2) == [1.5, 2.5, 3.5]
    assert ema([1.0, 2.0, 3.0], 2)[-1] > 2.0
    assert rsi([1.0, 2.0, 3.0, 4.0, 5.0], 2)[-1] > 0.0
    macd_result = macd([1.0, 2.0, 3.0, 4.0, 5.0])
    assert all(value is not None for value in macd_result["macd"])
    atr_values = atr([10, 12, 11, 14], [9, 10, 8, 12], [10, 11, 10, 13])
    assert len(atr_values) == 4


def test_risk_metrics() -> None:
    ret = [0.01, -0.02, 0.03, 0.04]
    bench = [0.02, -0.01, 0.01, 0.02]
    assert annualized_volatility(ret) is not None
    assert max_drawdown([100.0, 90.0, 80.0, 85.0]) == 0.2
    assert beta(ret, bench) is not None
    assert downside_deviation(ret) is not None


def test_edge_cases() -> None:
    assert pe_ratio(100.0, 0.0) is None
    assert relative_performance([0.0, 10.0], [1.0, 2.0]) is None
    assert moving_average([], 2) == []
    assert max_drawdown([]) is None
