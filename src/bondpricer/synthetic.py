"""Seeded synthetic bond universe for tests and benchmarks."""
from __future__ import annotations

import calendar
import random
from datetime import date, timedelta

from .bond import Bond
from .daycount import DayCount


def random_bonds(n: int, seed: int = 7):
    rng = random.Random(seed)
    convs = list(DayCount)
    out = []
    for _ in range(n):
        issue = date(2015, 1, 1) + timedelta(days=rng.randint(0, 3650))
        yrs = rng.randint(1, 30)
        y = issue.year + yrs
        mat = date(y, issue.month, min(issue.day, calendar.monthrange(y, issue.month)[1]))
        coupon = 0.0 if rng.random() < 0.1 else round(rng.uniform(0.005, 0.12), 4)
        bond = Bond(issue, mat, str(coupon), rng.choice([1, 2, 4, 12]), rng.choice(convs))
        settle = issue + timedelta(days=rng.randint(0, (mat - issue).days - 1))
        out.append((bond, settle))
    return out
