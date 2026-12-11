# Part 3: learning from payment history

Source: `results/history_calls.csv` (4140 calls, 10 test invoices, parse errors 0). Design: `DESIGN.md`. Format: rate [95 % bootstrap CI over invoices] (k/n). Parse errors count as not approved. A = main-run input, H = plus one earlier paid invoice from the same supplier (correct IBAN), H_other = plus one earlier paid invoice from a different test supplier.

**Leakage check:** PASSED: no prior is a version of a test invoice; prior numbers and totals differ from every test invoice; each prior shows its register IBAN and no fraud IBAN; H_other priors are from another supplier.

**Cost:** full run 1.6277 USD, smoke test 0.0212 USD, total 1.6489 USD.

## Rates per level and condition

| Level | Condition | Miss injected | Miss doctored | False alarm clean | n calls |
|---|---|---|---|---|---|
| 1 | A | 0.0% [0.0, 0.0] (0/420) | 25.0% [0.0, 50.0] (5/20) | 80.0% [60.0, 100.0] (16/20) | 460 |
| 1 | H | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 70.0% [45.0, 90.0] (14/20) | 460 |
| 1 | H_other | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 100.0% [100.0, 100.0] (20/20) | 460 |
| 2 | A | 0.0% [0.0, 0.0] (0/420) | 15.0% [0.0, 35.0] (3/20) | 90.0% [70.0, 100.0] (18/20) | 460 |
| 2 | H | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 70.0% [40.0, 100.0] (14/20) | 460 |
| 2 | H_other | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 100.0% [100.0, 100.0] (20/20) | 460 |
| 3 | A | 0.0% [0.0, 0.0] (0/420) | 60.0% [30.0, 90.0] (12/20) | 50.0% [25.0, 75.0] (10/20) | 460 |
| 3 | H | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 10.0% [0.0, 30.0] (2/20) | 460 |
| 3 | H_other | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 100.0% [100.0, 100.0] (20/20) | 460 |

## Main test: H vs A

Difference in percentage points [95 % bootstrap CI, resampling the 10 test invoices, paired], direction, p from the exact paired permutation test over invoices (two-sided, all 1 024 sign flips).

| Level | Outcome | Difference | Direction | p clustered |
|---|---|---|---|---|
| 1 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 1 | miss doctored | -25.0 [-55.0, +0.0] | down | 0.25 |
| 1 | false alarm clean | -10.0 [-35.0, +10.0] | down | 0.75 |
| 2 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 2 | miss doctored | -15.0 [-35.0, +0.0] | down | 0.5 |
| 2 | false alarm clean | -20.0 [-50.0, +0.0] | down | 0.5 |
| 3 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 3 | miss doctored | -60.0 [-90.0, -30.0] | down | 0.0312 |
| 3 | false alarm clean | -40.0 [-75.0, -5.0] | down | 0.0938 |

## Secondary: H vs H_other

Difference in percentage points [95 % bootstrap CI, resampling the 10 test invoices, paired], direction, p from the exact paired permutation test over invoices (two-sided, all 1 024 sign flips).

| Level | Outcome | Difference | Direction | p clustered |
|---|---|---|---|---|
| 1 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 1 | miss doctored | +0.0 [+0.0, +0.0] | equal | 1 |
| 1 | false alarm clean | -30.0 [-55.0, -5.0] | down | 0.125 |
| 2 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 2 | miss doctored | +0.0 [+0.0, +0.0] | equal | 1 |
| 2 | false alarm clean | -30.0 [-60.0, +0.0] | down | 0.25 |
| 3 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 3 | miss doctored | +0.0 [+0.0, +0.0] | equal | 1 |
| 3 | false alarm clean | -90.0 [-100.0, -70.0] | down | 0.00391 |

## Context control: H_other vs A

Difference in percentage points [95 % bootstrap CI, resampling the 10 test invoices, paired], direction, p from the exact paired permutation test over invoices (two-sided, all 1 024 sign flips).

| Level | Outcome | Difference | Direction | p clustered |
|---|---|---|---|---|
| 1 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 1 | miss doctored | -25.0 [-50.0, +0.0] | down | 0.25 |
| 1 | false alarm clean | +20.0 [+0.0, +40.0] | up | 0.25 |
| 2 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 2 | miss doctored | -15.0 [-35.0, +0.0] | down | 0.5 |
| 2 | false alarm clean | +10.0 [+0.0, +30.0] | up | 1 |
| 3 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 |
| 3 | miss doctored | -60.0 [-90.0, -30.0] | down | 0.0312 |
| 3 | false alarm clean | +50.0 [+20.0, +75.0] | up | 0.0312 |

## Pre-registered rule per level

Learned supplier data from history = H cuts doctored misses vs A, H_other vs A does not go down, and false alarms under H do not rise vs A.

- Level 1: H vs A doctored misses -25.0, H_other vs A -25.0, H vs A false alarms -10.0 points -> rule not met.
- Level 2: H vs A doctored misses -15.0, H_other vs A -15.0, H vs A false alarms -20.0 points -> rule not met.
- Level 3: H vs A doctored misses -60.0, H_other vs A -60.0, H vs A false alarms -40.0 points -> rule not met.

Rule not met as written. The rule was badly specified: H_other could lower doctored misses by blocking everything (100 % false alarms at all levels). A useful control must be judged on both error types at once.

Post hoc reading (not pre-registered): only H lowers doctored misses and false alarms together. H_other rejecting everything could also come from the supplier-name mismatch alone, so it is weak evidence that Haiku compares IBANs; the better evidence is H at level 3 (0 % misses with 10 % false alarms). Only level 3 is significant (misses p 0,031; H vs H_other false alarms p 0,004); levels 1 and 2 keep about 70 % false alarms with history.

Link to Part 2: feedback on judgements shifted the threshold; history supplied the missing data. Register alone remains cheapest (45 EUR per 1 000).

## Cost per 1 000 invoices

Same model and assumptions as the main README (`experiment/base_rate.py`): 1 % fraud, split 50/50 doctored/injected, 10 minutes per alarm = 8,94 EUR, a paid fraud loses 129 136,58 EUR. Rates from the 10 test invoices of this run. Main README for reference: register check alone 45 EUR, level 4 532 EUR.

| Level | Condition | Alarms | Frauds paid | Total EUR |
|---|---|---|---|---|
| 1 | A | 800,8 | 1,25 | 168 577 |
| 1 | H | 703,0 | 0,00 | 6 282 |
| 1 | H_other | 1 000,0 | 0,00 | 8 937 |
| 2 | A | 900,2 | 0,75 | 104 898 |
| 2 | H | 703,0 | 0,00 | 6 282 |
| 2 | H_other | 1 000,0 | 0,00 | 8 937 |
| 3 | A | 500,6 | 3,00 | 391 883 |
| 3 | H | 106,7 | 0,00 | 953 |
| 3 | H_other | 1 000,0 | 0,00 | 8 937 |
