"""Bond term sheet and exact (Fraction) cash-flow terms."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from fractions import Fraction

from .daycount import DayCount, period_ratio, year_fraction
from .schedule import coupon_periods

VALID_FREQ = (1, 2, 4, 12)


@dataclass(frozen=True)
class Bond:
    issue: date
    maturity: date
    coupon: str | float  # annual rate as decimal, e.g. "0.0725"; str recommended for exactness
    freq: int = 2
    convention: DayCount = DayCount.THIRTY_360_US
    notional: int = 100
    eom: bool = True

    def __post_init__(self):
        if self.freq not in VALID_FREQ:
            raise ValueError(f"freq must be one of {VALID_FREQ}")
        if self.maturity <= self.issue:
            raise ValueError("maturity must be after issue")
        if Fraction(str(self.coupon)) < 0:
            raise ValueError("negative coupon")

    @property
    def rate(self) -> Fraction:
        return Fraction(str(self.coupon))


@dataclass(frozen=True)
class CashflowTerms:
    cf: tuple    # cash amounts (Fraction)
    k: tuple     # discount exponents in coupon periods (w + i)
    accrued: Fraction
    freq: int


def cashflow_terms(bond: Bond, settle: date) -> CashflowTerms:
    if settle < bond.issue:
        raise ValueError("settlement before issue")
    if settle >= bond.maturity:
        raise ValueError("bond matured on or before settlement")
    periods = coupon_periods(bond.issue, bond.maturity, bond.freq, bond.eom)
    remaining = [p for p in periods if p[1] > settle]
    cur0, cur1 = remaining[0]
    accr_start = max(cur0, bond.issue)
    accrued = bond.notional * bond.rate * year_fraction(
        bond.convention, accr_start, settle, cur0, cur1, bond.freq)
    w = 1 - period_ratio(bond.convention, cur0, settle, cur0, cur1)
    cfs, ks = [], []
    for j, (p0, p1) in enumerate(remaining):
        start = max(p0, bond.issue)
        c = bond.notional * bond.rate * year_fraction(
            bond.convention, start, p1, p0, p1, bond.freq)
        if j == len(remaining) - 1:
            c += bond.notional
        cfs.append(c)
        ks.append(w + j)
    return CashflowTerms(tuple(cfs), tuple(ks), accrued, bond.freq)
