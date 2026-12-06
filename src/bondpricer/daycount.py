"""Day-count conventions. All fractions are exact (fractions.Fraction)."""
from __future__ import annotations

import calendar
from datetime import date
from enum import Enum
from fractions import Fraction


class DayCount(str, Enum):
    THIRTY_360_US = "30/360US"
    THIRTY_E_360 = "30E/360"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ICMA = "ACT/ACT-ICMA"
    ACT_ACT_ISDA = "ACT/ACT-ISDA"


def _last_feb(d: date) -> bool:
    return d.month == 2 and d.day == calendar.monthrange(d.year, 2)[1]


def days_30_360_us(a: date, b: date) -> int:
    d1, d2 = a.day, b.day
    if _last_feb(a) and _last_feb(b):
        d2 = 30
    if _last_feb(a):
        d1 = 30
    if d2 == 31 and d1 >= 30:
        d2 = 30
    if d1 == 31:
        d1 = 30
    return 360 * (b.year - a.year) + 30 * (b.month - a.month) + (d2 - d1)


def days_30e_360(a: date, b: date) -> int:
    d1, d2 = min(a.day, 30), min(b.day, 30)
    return 360 * (b.year - a.year) + 30 * (b.month - a.month) + (d2 - d1)


def _isda(a: date, b: date) -> Fraction:
    total = Fraction(0)
    for y in range(a.year, b.year + 1):
        s, e = max(a, date(y, 1, 1)), min(b, date(y + 1, 1, 1))
        if e > s:
            total += Fraction((e - s).days, 366 if calendar.isleap(y) else 365)
    return total


def year_fraction(conv: DayCount, a: date, b: date,
                  p0: date, p1: date, freq: int) -> Fraction:
    """Accrual year-fraction from a to b inside the coupon period [p0, p1]."""
    if b < a:
        raise ValueError("end before start")
    if conv is DayCount.THIRTY_360_US:
        return Fraction(days_30_360_us(a, b), 360)
    if conv is DayCount.THIRTY_E_360:
        return Fraction(days_30e_360(a, b), 360)
    if conv is DayCount.ACT_360:
        return Fraction((b - a).days, 360)
    if conv is DayCount.ACT_365F:
        return Fraction((b - a).days, 365)
    if conv is DayCount.ACT_ACT_ISDA:
        return _isda(a, b)
    return Fraction((b - a).days, (p1 - p0).days) / freq  # ICMA


def period_ratio(conv: DayCount, a: date, b: date, p0: date, p1: date) -> Fraction:
    """Fraction of coupon period [p0, p1] covered by [a, b] (drives discount exponent)."""
    if conv is DayCount.THIRTY_360_US:
        return Fraction(days_30_360_us(a, b), days_30_360_us(p0, p1))
    if conv is DayCount.THIRTY_E_360:
        return Fraction(days_30e_360(a, b), days_30e_360(p0, p1))
    return Fraction((b - a).days, (p1 - p0).days)
