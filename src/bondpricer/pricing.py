"""Scalar pricing, yield solving, risk measures and an exact Decimal reference."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, localcontext

import numpy as np

from .bond import Bond, CashflowTerms, cashflow_terms

Y_LO_FACTOR = -0.5    # lower yield bound = -0.5 * freq, i.e. 1 + y/f >= 0.5 (no overflow for 360 periods)
Y_HI = 100.0
TOL = 1e-13


class PricedBond:
    """A bond bound to a settlement date. Yields are annual, periodic (street) compounding."""

    def __init__(self, bond: Bond, settle: date):
        self.bond, self.settle = bond, settle
        self.terms: CashflowTerms = cashflow_terms(bond, settle)
        self.f = float(bond.freq)
        self.cf = np.array([float(x) for x in self.terms.cf])
        self.k = np.array([float(x) for x in self.terms.k])
        self.accrued = float(self.terms.accrued)

    # ---- price from yield ------------------------------------------------
    def dirty(self, y: float) -> float:
        return float(np.sum(self.cf * (1.0 + y / self.f) ** (-self.k)))

    def clean(self, y: float) -> float:
        return self.dirty(y) - self.accrued

    def _ddirty(self, y: float) -> float:
        b = 1.0 + y / self.f
        return float(np.sum(self.cf * (-self.k / self.f) * b ** (-self.k - 1.0)))

    # ---- yield from price: safeguarded Newton (bisection fallback) -------
    def yield_from_clean(self, clean_price: float) -> float:
        target = clean_price + self.accrued
        if target <= 0:
            raise ValueError("non-positive dirty price")
        lo, hi = Y_LO_FACTOR * self.f, Y_HI
        if not (self.dirty(hi) <= target <= self.dirty(lo)):
            raise ValueError("price outside solvable yield range")
        y = 0.05
        for _ in range(200):
            diff = self.dirty(y) - target
            if abs(diff) <= TOL * target:
                return y
            if diff > 0:
                lo = y
            else:
                hi = y
            d = self._ddirty(y)
            yn = y - diff / d if d != 0 else float("nan")
            y = yn if (lo < yn < hi) else 0.5 * (lo + hi)
        return y

    # ---- risk ------------------------------------------------------------
    def risk(self, y: float) -> dict:
        b = 1.0 + y / self.f
        pv = self.cf * b ** (-self.k)
        p = float(pv.sum())
        mac = float(np.sum(self.k / self.f * pv) / p)
        mod = mac / b
        conv = float(np.sum(self.cf * self.k * (self.k + 1) / self.f**2 * b ** (-self.k - 2)) / p)
        return {"dirty": p, "clean": p - self.accrued, "accrued": self.accrued,
                "macaulay": mac, "modified": mod, "convexity": conv,
                "dv01": mod * p * 1e-4,
                "elasticity": -mod * y}   # (dP/P)/(dy/y)


def exact_dirty(terms: CashflowTerms, y, prec: int = 60) -> Decimal:
    """High-precision Decimal reference price (independent of the float path)."""
    with localcontext() as ctx:
        ctx.prec = prec
        yd, f = Decimal(str(y)), Decimal(terms.freq)
        base = 1 + yd / f
        total = Decimal(0)
        for c, k in zip(terms.cf, terms.k):
            cd = Decimal(c.numerator) / Decimal(c.denominator)
            kd = Decimal(k.numerator) / Decimal(k.denominator)
            total += cd * base ** (-kd)
        return total
