from __future__ import annotations

from collections.abc import Sequence


def revenue_growth(revenue_history: Sequence[float]) -> float | None:
    """Revenue growth rate over the period. Formula: (end / start) - 1."""
    if len(revenue_history) < 2:
        return None
    start = revenue_history[0]
    end = revenue_history[-1]
    if start == 0:
        return 0.0 if end == 0 else None
    return (end / start) - 1


def gross_margin(gross_profit: float | None, revenue: float | None) -> float | None:
    if gross_profit is None or revenue in (None, 0):
        return None
    return gross_profit / revenue


def operating_margin(operating_income: float | None, revenue: float | None) -> float | None:
    if operating_income is None or revenue in (None, 0):
        return None
    return operating_income / revenue


def net_margin(net_income: float | None, revenue: float | None) -> float | None:
    if net_income is None or revenue in (None, 0):
        return None
    return net_income / revenue


def roe(net_income: float | None, total_equity: float | None) -> float | None:
    if net_income is None or total_equity in (None, 0):
        return None
    return net_income / total_equity


def current_ratio(current_assets: float | None, current_liabilities: float | None) -> float | None:
    if current_assets is None or current_liabilities in (None, 0):
        return None
    return current_assets / current_liabilities


def debt_to_equity(total_debt: float | None, total_equity: float | None) -> float | None:
    if total_debt is None or total_equity in (None, 0):
        return None
    return total_debt / total_equity


def free_cash_flow_margin(free_cash_flow: float | None, revenue: float | None) -> float | None:
    if free_cash_flow is None or revenue in (None, 0):
        return None
    return free_cash_flow / revenue
