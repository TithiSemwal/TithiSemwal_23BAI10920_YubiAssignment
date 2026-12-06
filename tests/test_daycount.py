from datetime import date
from fractions import Fraction

from bondpricer.daycount import DayCount, days_30_360_us, days_30e_360, year_fraction
from bondpricer.schedule import coupon_periods, shift_months


def test_30_360_known_values():
    assert days_30_360_us(date(2020, 1, 31), date(2020, 3, 31)) == 60
    assert days_30e_360(date(2020, 1, 31), date(2020, 3, 31)) == 60
    # US vs European differ when start is last day of Feb and end is the 31st
    assert days_30_360_us(date(2020, 2, 29), date(2020, 3, 31)) == 30
    assert days_30e_360(date(2020, 2, 29), date(2020, 3, 31)) == 31


def test_act_act_isda_leap_year():
    a, b = date(2024, 1, 1), date(2025, 1, 1)
    assert year_fraction(DayCount.ACT_ACT_ISDA, a, b, a, b, 1) == 1
    # span across year boundary splits denominators 365 / 366
    f = year_fraction(DayCount.ACT_ACT_ISDA, date(2023, 12, 31), date(2024, 1, 2), a, b, 1)
    assert f == Fraction(1, 365) + Fraction(1, 366)


def test_act_basis():
    a, b = date(2021, 1, 1), date(2021, 7, 1)
    assert year_fraction(DayCount.ACT_360, a, b, a, b, 2) == Fraction(181, 360)
    assert year_fraction(DayCount.ACT_365F, a, b, a, b, 2) == Fraction(181, 365)
    assert year_fraction(DayCount.ACT_ACT_ICMA, a, b, a, b, 2) == Fraction(1, 2)


def test_eom_roll_and_leap():
    assert shift_months(date(2021, 2, 28), -6, True) == date(2020, 8, 31)
    assert shift_months(date(2021, 2, 28), -6, False) == date(2020, 8, 28)
    assert shift_months(date(2020, 8, 31), 6, True) == date(2021, 2, 28)
    assert shift_months(date(2020, 2, 29), 12, True) == date(2021, 2, 28)


def test_schedule_structure():
    ps = coupon_periods(date(2020, 3, 15), date(2025, 1, 31), 2)
    assert ps[0][0] <= date(2020, 3, 15) < ps[0][1]
    assert ps[-1][1] == date(2025, 1, 31)
    assert all(p[1] == q[0] for p, q in zip(ps, ps[1:]))  # contiguous, no gaps/overlaps
