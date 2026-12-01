from __future__ import annotations


def pe_ratio(price: float | None, earnings_per_share: float | None) -> float | None:
    """Price-to-earnings ratio. Returns None when earnings are zero or negative."""
    if price is None or earnings_per_share in (None, 0):
        return None
    return price / earnings_per_share


def ps_ratio(price: float | None, revenue_per_share: float | None) -> float | None:
    if price is None or revenue_per_share in (None, 0):
        return None
    return price / revenue_per_share


def pb_ratio(price: float | None, book_value_per_share: float | None) -> float | None:
    if price is None or book_value_per_share in (None, 0):
        return None
    return price / book_value_per_share


def ev_ebitda(enterprise_value: float | None, ebitda: float | None) -> float | None:
    if enterprise_value is None or ebitda in (None, 0):
        return None
    return enterprise_value / ebitda


def free_cash_flow_yield(free_cash_flow: float | None, enterprise_value: float | None) -> float | None:
    if free_cash_flow is None or enterprise_value in (None, 0):
        return None
    return free_cash_flow / enterprise_value
