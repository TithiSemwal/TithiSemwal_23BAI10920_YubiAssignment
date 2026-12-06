"""Coupon schedule generation (backward from maturity, end-of-month aware)."""
from __future__ import annotations

import calendar
from datetime import date


def _dim(y: int, m: int) -> int:
    return calendar.monthrange(y, m)[1]


def shift_months(anchor: date, months: int, eom: bool) -> date:
    idx = anchor.year * 12 + (anchor.month - 1) + months
    y, m = divmod(idx, 12)
    m += 1
    if eom and anchor.day == _dim(anchor.year, anchor.month):
        return date(y, m, _dim(y, m))
    return date(y, m, min(anchor.day, _dim(y, m)))


def coupon_periods(issue: date, maturity: date, freq: int, eom: bool = True):
    """List of (start, end) regular periods; first start <= issue, last end == maturity."""
    step = 12 // freq
    dates = [maturity]
    k = 1
    while dates[-1] > issue:
        dates.append(shift_months(maturity, -k * step, eom))
        k += 1
    dates.reverse()
    return list(zip(dates[:-1], dates[1:]))
