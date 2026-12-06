"""Vectorised batch pricing: padded NumPy matrices, one pass for N bonds."""
from __future__ import annotations

import numpy as np

from .pricing import PricedBond, Y_HI, Y_LO_FACTOR, TOL


class BatchPricer:
    def __init__(self, priced):
        n = len(priced)
        m = max(len(p.cf) for p in priced)
        self.cf = np.zeros((n, m))
        self.k = np.zeros((n, m))
        for i, p in enumerate(priced):
            self.cf[i, : len(p.cf)] = p.cf
            self.k[i, : len(p.k)] = p.k
        self.f = np.array([p.f for p in priced])
        self.accrued = np.array([p.accrued for p in priced])
        self.n = n

    def dirty(self, y):
        b = 1.0 + y / self.f
        with np.errstate(over="ignore", invalid="ignore"):
            return (self.cf * b[:, None] ** (-self.k)).sum(axis=1)

    def clean(self, y):
        return self.dirty(y) - self.accrued

    def _ddirty(self, y):
        b = 1.0 + y / self.f
        with np.errstate(over="ignore", invalid="ignore"):
            return (self.cf * (-self.k / self.f[:, None]) * b[:, None] ** (-self.k - 1.0)).sum(axis=1)

    def solve_yield(self, clean, max_iter: int = 200):
        t = clean + self.accrued
        lo = Y_LO_FACTOR * self.f
        hi = np.full(self.n, Y_HI)
        bad = ~((self.dirty(hi) <= t) & (t <= self.dirty(lo))) | (t <= 0)
        y = np.full(self.n, 0.05)
        for _ in range(max_iter):
            diff = self.dirty(y) - t
            done = np.abs(diff) <= TOL * np.abs(t)
            if (done | bad).all():
                break
            lo = np.where(diff > 0, y, lo)
            hi = np.where(diff > 0, hi, y)
            d = self._ddirty(y)
            with np.errstate(divide="ignore", invalid="ignore"):
                yn = y - diff / d
            inside = np.isfinite(yn) & (yn > lo) & (yn < hi)
            y = np.where(done | bad, y, np.where(inside, yn, 0.5 * (lo + hi)))
        return np.where(bad, np.nan, y)

    def risk(self, y):
        b = 1.0 + y / self.f
        pv = self.cf * b[:, None] ** (-self.k)
        p = pv.sum(axis=1)
        mac = (self.k / self.f[:, None] * pv).sum(axis=1) / p
        mod = mac / b
        conv = (self.cf * self.k * (self.k + 1) / self.f[:, None] ** 2
                * b[:, None] ** (-self.k - 2)).sum(axis=1) / p
        return {"dirty": p, "modified": mod, "convexity": conv,
                "dv01": mod * p * 1e-4, "elasticity": -mod * y}
