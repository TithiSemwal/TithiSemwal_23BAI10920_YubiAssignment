# Yubi Challenge: Problem 1, High-Precision Bond Pricing Engine

Deterministic bond pricing: schedules, day-counts, accrued interest, price<->yield,
duration / convexity / DV01 / price elasticity, plus a vectorised batch path.

## Run (one command, ~30 s)
    make run            # docker build (runs the test-suite) + demo + benchmark
Without Docker: `pip install -r requirements.txt && make local`; tests: `make test`
(or `python tests/run_all.py`, which needs no pytest).

## Execution flow
    Bond term sheet --> coupon_periods() (backward from maturity, EOM-aware)
        --> cashflow_terms(settle): exact Fractions for cash flows, accrued, exponents k = w + i
        --> PricedBond (float64 arrays)   --> price / yield (safeguarded Newton) / risk
        --> BatchPricer (padded N x M matrices) --> vectorised price / yield / risk for N bonds
    exact_dirty(): independent 60-digit Decimal reference used for numerical-parity tests

## Layout
    src/bondpricer/{daycount,schedule,bond,pricing,batch,synthetic}.py
    tests/            unit, edge-case and property/invariant tests
    sample_data/      sample term sheets + market prices (illustrative, not real quotes)

## Conventions
30/360 US, 30E/360, ACT/360, ACT/365F, ACT/ACT ICMA, ACT/ACT ISDA; yield = annual, periodic
compounding (street convention); price per 100 notional; settle on a coupon date is ex-coupon.
Not modelled: holiday calendars / business-day adjustment, ex-dividend windows, call/put features.
