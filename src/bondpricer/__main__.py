"""python -m bondpricer  -> demo on sample_data/bonds.csv + benchmark."""
from __future__ import annotations

import argparse
import csv
import statistics
import time
from datetime import date
from pathlib import Path

import numpy as np

from . import BatchPricer, Bond, DayCount, PricedBond
from .synthetic import random_bonds


def run_demo(path: Path):
    print(f"{'id':<14}{'yield%':>9}{'dirty':>10}{'accrued':>9}{'modDur':>8}{'convex':>9}{'DV01':>8}{'elast':>8}")
    with open(path) as fh:
        for r in csv.DictReader(fh):
            b = Bond(date.fromisoformat(r["issue"]), date.fromisoformat(r["maturity"]),
                     r["coupon"], int(r["freq"]), DayCount(r["convention"]))
            pb = PricedBond(b, date.fromisoformat(r["settle"]))
            y = pb.yield_from_clean(float(r["clean_price"]))
            k = pb.risk(y)
            print(f"{r['id']:<14}{y*100:>9.4f}{k['dirty']:>10.4f}{k['accrued']:>9.4f}"
                  f"{k['modified']:>8.3f}{k['convexity']:>9.2f}{k['dv01']:>8.4f}{k['elasticity']:>8.3f}")


def run_bench(n: int):
    print(f"\nBenchmark: {n} synthetic bonds (seed=7), numpy {np.__version__}, single thread")
    t0 = time.perf_counter()
    items = random_bonds(n)
    priced = [PricedBond(b, s) for b, s in items]
    t_build = time.perf_counter() - t0
    batch = BatchPricer(priced)
    ys = np.random.default_rng(0).uniform(0.0, 0.15, n)

    reps = 5
    t0 = time.perf_counter()
    for _ in range(reps):
        clean = batch.clean(ys)
    t_price = (time.perf_counter() - t0) / reps
    t0 = time.perf_counter()
    solved = batch.solve_yield(clean)
    t_solve = time.perf_counter() - t0
    err = float(np.nanmax(np.abs(solved - ys)))

    sample = priced[: min(n, 2000)]
    lat = []
    for pb in sample:
        t0 = time.perf_counter()
        pb.yield_from_clean(pb.clean(0.05))
        lat.append((time.perf_counter() - t0) * 1e6)
    lat.sort()
    print(f"cash-flow build (python, exact Fractions): {t_build:.2f}s  ({n/t_build:,.0f} bonds/s)")
    print(f"batch price from yield:   {t_price*1e3:8.2f} ms  ({n/t_price:,.0f} bonds/s)")
    print(f"batch yield solve:        {t_solve*1e3:8.2f} ms  ({n/t_solve:,.0f} bonds/s)  max|y err|={err:.2e}")
    print(f"scalar price+solve latency over {len(sample)} bonds: "
          f"p50={statistics.median(lat):.0f}us  p99={lat[int(0.99*len(lat))]:.0f}us")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(Path(__file__).resolve().parents[2] / "sample_data" / "bonds.csv"))
    ap.add_argument("--bench-n", type=int, default=20000)
    a = ap.parse_args()
    run_demo(Path(a.csv))
    run_bench(a.bench_n)


if __name__ == "__main__":
    main()
