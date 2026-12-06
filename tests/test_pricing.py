import random
from datetime import date, timedelta

import numpy as np

from bondpricer import BatchPricer, Bond, DayCount, PricedBond
from bondpricer.pricing import exact_dirty
from bondpricer.synthetic import random_bonds


def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False


def test_par_bond_prices_at_par_on_coupon_date():
    for conv in (DayCount.ACT_ACT_ICMA, DayCount.THIRTY_360_US, DayCount.THIRTY_E_360):
        for f in (1, 2, 4, 12):
            b = Bond(date(2020, 3, 15), date(2030, 3, 15), "0.06", f, conv)
            pb = PricedBond(b, date(2020, 3, 15))
            assert abs(pb.clean(0.06) - 100.0) < 1e-9, (conv, f)
            assert pb.accrued == 0.0


def test_zero_coupon_closed_form():
    b = Bond(date(2020, 1, 15), date(2030, 1, 15), "0", 2, DayCount.ACT_ACT_ICMA)
    pb = PricedBond(b, date(2020, 1, 15))
    assert abs(pb.clean(0.05) - 100 / 1.025 ** 20) < 1e-9


def test_zero_and_negative_yield():
    b = Bond(date(2020, 1, 15), date(2025, 1, 15), "0.03", 2, DayCount.ACT_ACT_ICMA)
    pb = PricedBond(b, date(2020, 1, 15))
    assert abs(pb.clean(0.0) - (100 + 5 * 3.0)) < 1e-9          # y = 0 -> sum of cash flows
    y = pb.yield_from_clean(pb.clean(-0.01))
    assert abs(y + 0.01) < 1e-9


def test_accrued_midperiod_30_360():
    b = Bond(date(2020, 1, 1), date(2025, 1, 1), "0.06", 2, DayCount.THIRTY_360_US)
    pb = PricedBond(b, date(2020, 4, 1))        # 90 of 180 days -> half a coupon
    assert abs(pb.accrued - 1.5) < 1e-12


def test_settle_on_coupon_date_is_ex_coupon():
    b = Bond(date(2020, 1, 1), date(2025, 1, 1), "0.06", 2, DayCount.ACT_ACT_ICMA)
    pb = PricedBond(b, date(2021, 1, 1))
    assert pb.accrued == 0.0 and len(pb.cf) == 8   # 8 coupons left, none paid today


def test_invalid_inputs():
    assert _raises(lambda: Bond(date(2020, 1, 1), date(2019, 1, 1), "0.05"))
    assert _raises(lambda: Bond(date(2020, 1, 1), date(2025, 1, 1), "0.05", freq=3))
    assert _raises(lambda: Bond(date(2020, 1, 1), date(2025, 1, 1), "-0.05"))
    b = Bond(date(2020, 1, 1), date(2025, 1, 1), "0.05")
    assert _raises(lambda: PricedBond(b, date(2025, 1, 1)))       # matured
    assert _raises(lambda: PricedBond(b, date(2019, 12, 31)))     # before issue
    pb = PricedBond(b, date(2021, 1, 1))
    assert _raises(lambda: pb.yield_from_clean(-5.0))
    assert _raises(lambda: pb.yield_from_clean(1e40))


def test_stub_periods():
    # odd first coupon: issue mid-period; settle inside the stub
    b = Bond(date(2020, 5, 10), date(2024, 12, 31), "0.05", 2, DayCount.ACT_ACT_ICMA)
    pb = PricedBond(b, date(2020, 6, 1))
    assert pb.accrued > 0 and pb.cf[0] < 2.5     # first coupon is short
    y = pb.yield_from_clean(pb.clean(0.045))
    assert abs(y - 0.045) < 1e-9


def test_price_yield_roundtrip_property():
    rng = random.Random(11)
    for bond, settle in random_bonds(400, seed=3):
        pb = PricedBond(bond, settle)
        y = rng.uniform(-0.01, 0.30)
        back = pb.yield_from_clean(pb.clean(y))
        assert abs(back - y) < 1e-8, (bond, settle, y, back)


def test_price_monotone_decreasing_in_yield():
    for bond, settle in random_bonds(200, seed=5):
        pb = PricedBond(bond, settle)
        ys = np.linspace(-0.01, 0.4, 30)
        ps = [pb.dirty(float(y)) for y in ys]
        assert all(a > b for a, b in zip(ps, ps[1:]))


def test_risk_matches_finite_differences():
    h = 1e-5
    for bond, settle in random_bonds(100, seed=9):
        pb = PricedBond(bond, settle)
        y = 0.05
        r = pb.risk(y)
        p0, pu, pd = pb.dirty(y), pb.dirty(y + h), pb.dirty(y - h)
        assert abs(r["modified"] - (-(pu - pd) / (2 * h) / p0)) < 1e-5 * max(1, r["modified"])
        assert abs(r["convexity"] - ((pu - 2 * p0 + pd) / h**2 / p0)) < 1e-3 * max(1, r["convexity"])
        assert abs(r["elasticity"] + r["modified"] * y) < 1e-12


def test_float_matches_exact_decimal_reference():
    rng = random.Random(21)
    for bond, settle in random_bonds(200, seed=13):
        pb = PricedBond(bond, settle)
        y = round(rng.uniform(-0.005, 0.25), 6)
        ref = float(exact_dirty(pb.terms, y))
        assert abs(pb.dirty(y) - ref) <= 1e-10 * max(1.0, ref)


def test_batch_matches_scalar():
    items = random_bonds(300, seed=17)
    priced = [PricedBond(b, s) for b, s in items]
    batch = BatchPricer(priced)
    rng = np.random.default_rng(1)
    ys = rng.uniform(-0.005, 0.25, len(priced))
    bd = batch.dirty(ys)
    for i, pb in enumerate(priced):
        assert abs(bd[i] - pb.dirty(float(ys[i]))) <= 1e-9 * max(1.0, bd[i])
    solved = batch.solve_yield(batch.clean(ys))
    assert np.nanmax(np.abs(solved - ys)) < 1e-8
    risk = batch.risk(ys)
    for i in range(0, 300, 25):
        r = priced[i].risk(float(ys[i]))
        assert abs(risk["modified"][i] - r["modified"]) < 1e-9
        assert abs(risk["convexity"][i] - r["convexity"]) < 1e-7 * max(1, r["convexity"])


def test_batch_flags_unsolvable_prices_as_nan():
    b = Bond(date(2020, 1, 1), date(2030, 1, 1), "0.05")
    batch = BatchPricer([PricedBond(b, date(2021, 1, 1))] * 2)
    out = batch.solve_yield(np.array([-50.0, 99.0]))
    assert np.isnan(out[0]) and np.isfinite(out[1])


def test_determinism():
    items = random_bonds(50, seed=1)
    run1 = [PricedBond(b, s).dirty(0.04) for b, s in items]
    run2 = [PricedBond(b, s).dirty(0.04) for b, s in items]
    assert run1 == run2
