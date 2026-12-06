# Problem 1 – High-Precision Bond Pricing Engine
**Candidate Name:** Tithi Semwal
**Institution & Roll Identifier:** VIT University | 23BAI10920
**GitHub Repository Link:** https://github.com/TithiSemwal/TithiSemwal_23BAI10920_YubiAssignment
**Target Commit Hash:** c976a9e138a3588068c89eec3f26e813379e039b

## 1. Problem Definition
Price fixed-coupon bonds deterministically and at high throughput from term-sheet conventions: schedule generation, day-counts, accrued interest, clean/dirty price, yield solving, and price sensitivity (duration, convexity, DV01, elasticity).

## 2. Solution Approach
1. User supplies a term sheet (issue, maturity, coupon, frequency, day-count, EOM flag) and a settlement date.
2. Engine builds the schedule and cash flows, then returns clean/dirty price from a yield, or yield from a market clean price, plus risk metrics.
3. For portfolios, `BatchPricer` prices/solves/risks N bonds in one vectorised pass.

Trade-offs: exact `Fraction` arithmetic for cash-flow terms (correctness, parity reference) vs float64 NumPy for the hot path (speed); safeguarded Newton (fast, quadratic) with bisection fallback (guaranteed convergence); weekends/holidays not modelled (scope).

## 3. User Interface
CLI (`python -m bondpricer`) reading a CSV of term sheets and prices, printing a yield/risk table and benchmark.

## 4. System Architecture & Technical Approach
Dirty price with k_i = w + i periods to cash flow i, w = 1 − elapsed fraction of the current period (by the bond's day-count):
P = Σ CF_i (1 + y/f)^(−k_i); clean = P − accrued.
Macaulay D = Σ (k_i/f)·PV_i / P; modified = D/(1+y/f); convexity = Σ CF_i k_i(k_i+1) f⁻² (1+y/f)^(−k_i−2) / P; DV01 = modified·P·1e-4.
**Elasticity** (price elasticity to yield) = (dP/P)/(dy/y) = −modified·y.
Schedules roll backward from maturity (so odd first coupons become stubs), with end-of-month preservation. Stub coupons are scaled by the accrued fraction from issue. Padded matrices make the batch path a pure NumPy broadcast; the vectorised solver keeps per-bond brackets so bad inputs return NaN instead of corrupting neighbours.

## 5. Invariants, Concurrency & Edge Conditions
Invariants (tested): determinism (bit-identical reruns); price strictly decreasing in yield; yield(price(y)) = y within 1e-8 across 400 random bonds; par bond prices at 100 on a coupon date; float price matches 60-digit Decimal reference within 1e-10 relative; batch = scalar; analytic duration/convexity match finite differences; no shared mutable state (thread-safe, pure functions).
Edge cases: zero coupon, zero and negative yields, stubs, settle on coupon date, Feb-29 and EOM rolls, 30/360 US vs 30E/360 divergences, ACT/ACT ISDA leap splits, matured/pre-issue settle, negative/unsolvable prices, invalid frequency.

## 6. Empirical Benchmarks
Environment: Python 3.12, NumPy, single thread, sandbox CPU; 20,000 synthetic bonds (seed 7; tenors 1–30y, all 6 conventions, freq 1/2/4/12, 10% zero-coupon).
- Batch price from yield: ~59 ms (≈337k bonds/s)
- Batch yield solve: ~1.36 s (≈15k bonds/s), max yield error 1.2e-11
- Scalar price+solve latency: p50 13 µs, p99 35 µs
- Cash-flow construction (exact Fractions): 10.7 s (≈1.9k bonds/s)
Re-run on your hardware with `make run`; numbers vary by machine.

## 7. Trade-Offs & Scalability
Exact Fraction construction is the bottleneck: at 10× scale (200k bonds) it dominates (~100 s). Remediation: cache schedules by (issue, maturity, freq, EOM), compute terms in integers/float on the hot path with Fractions only in verification, shard across processes, or port to Rust. The yield solver wastes iterations on converged lanes; compaction of the active set and a better starting guess (coupon rate) would cut it. Memory is N×M padded; very mixed tenors waste space (bucket by length).

## 8. AI Assistance Audit Log
Tools: Claude (chat) for scaffolding and test design.
Flaw found: the first yield solver bracketed y at −0.99·f. For long bonds, (0.01)^(−k) overflowed to inf, and zero-coupon bonds' empty cash-flow slots gave 0·inf = NaN, so the bracket check failed and valid prices raised "outside solvable range" (caught by the round-trip property test). Fix: lower bound −0.5·f (1+y/f ≥ 0.5), which cannot overflow at 360 periods. A second flaw: one edge-case test used 1e12 as an "unsolvable" price although it was solvable at a very negative yield; corrected to 1e40.
