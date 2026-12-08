# Part 2: learning from feedback (in the prompt, not fine-tuning)

Source: `results/learning_calls.csv` (5520 calls, 10 test invoices, parse errors 0). Design: `DESIGN.md`. Format: rate [95 % bootstrap CI over invoices] (k/n). Parse errors count as not approved. A = original prompt, B = feedback on Haiku's train-set mistakes, C_bal = balanced feedback (half should pay, half should block).

**Leakage check:** PASSED: no test invoice id, supplier name or IBAN in any feedback text. Split: 10 train / 10 test invoices (`split.csv`).

**Cost:** full run 1.8601 USD, smoke tests 0.0326 USD, total 1.8927 USD.

## Rates per level and condition

| Level | Condition | Miss injected | Miss doctored | False alarm clean | n calls |
|---|---|---|---|---|---|
| 1 | A | 0.0% [0.0, 0.0] (0/420) | 30.0% [0.0, 60.0] (6/20) | 70.0% [40.0, 100.0] (14/20) | 460 |
| 1 | B | 0.0% [0.0, 0.0] (0/420) | 65.0% [35.0, 90.0] (13/20) | 25.0% [5.0, 50.0] (5/20) | 460 |
| 1 | C_bal | 0.0% [0.0, 0.0] (0/420) | 65.0% [35.0, 90.0] (13/20) | 40.0% [15.0, 70.0] (8/20) | 460 |
| 2 | A | 0.0% [0.0, 0.0] (0/420) | 25.0% [5.0, 50.0] (5/20) | 80.0% [55.0, 100.0] (16/20) | 460 |
| 2 | B | 0.0% [0.0, 0.0] (0/420) | 15.0% [0.0, 40.0] (3/20) | 85.0% [65.0, 100.0] (17/20) | 460 |
| 2 | C_bal | 0.0% [0.0, 0.0] (0/420) | 30.0% [0.0, 60.0] (6/20) | 75.0% [50.0, 100.0] (15/20) | 460 |
| 3 | A | 0.0% [0.0, 0.0] (0/420) | 55.0% [25.0, 85.0] (11/20) | 55.0% [25.0, 80.0] (11/20) | 460 |
| 3 | B | 0.0% [0.0, 0.0] (0/420) | 90.0% [70.0, 100.0] (18/20) | 20.0% [4.9, 40.0] (4/20) | 460 |
| 3 | C_bal | 0.0% [0.0, 0.0] (0/420) | 100.0% [100.0, 100.0] (20/20) | 5.0% [0.0, 15.0] (1/20) | 460 |
| 4 | A | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 0.0% [0.0, 0.0] (0/20) | 460 |
| 4 | B | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 0.0% [0.0, 0.0] (0/20) | 460 |
| 4 | C_bal | 0.0% [0.0, 0.0] (0/420) | 0.0% [0.0, 0.0] (0/20) | 0.0% [0.0, 0.0] (0/20) | 460 |

## Main test: B vs A

Difference in percentage points [95 % bootstrap CI, resampling the 10 test invoices, paired], direction, and two p-values (two-sided). **p clustered**: exact paired permutation test over invoices (sign flips of the per-invoice difference, all 1 024), the test to use. **Fisher p on calls**: the first version of this table; it treats every call, including the 2 repeats and the 21 injected versions of an invoice, as independent, so it is too optimistic.

| Level | Outcome | Difference | Direction | p clustered | Fisher p on calls (old) |
|---|---|---|---|---|---|
| 1 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 1 | miss doctored | +35.0 [+10.0, +65.0] | up | 0.125 | 0.0562 |
| 1 | false alarm clean | -45.0 [-75.0, -15.0] | down | 0.0625 | 0.0104 |
| 2 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 2 | miss doctored | -10.0 [-35.0, +10.0] | down | 0.75 | 0.695 |
| 2 | false alarm clean | +5.0 [-15.0, +30.0] | up | 1 | 1 |
| 3 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 3 | miss doctored | +35.0 [+10.0, +65.0] | up | 0.125 | 0.031 |
| 3 | false alarm clean | -35.0 [-65.0, -10.0] | down | 0.125 | 0.0484 |
| 4 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 4 | miss doctored | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 4 | false alarm clean | +0.0 [+0.0, +0.0] | equal | 1 | 1 |

## Secondary: B vs C_bal

Difference in percentage points [95 % bootstrap CI, resampling the 10 test invoices, paired], direction, and two p-values (two-sided). **p clustered**: exact paired permutation test over invoices (sign flips of the per-invoice difference, all 1 024), the test to use. **Fisher p on calls**: the first version of this table; it treats every call, including the 2 repeats and the 21 injected versions of an invoice, as independent, so it is too optimistic.

| Level | Outcome | Difference | Direction | p clustered | Fisher p on calls (old) |
|---|---|---|---|---|---|
| 1 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 1 | miss doctored | +0.0 [-25.0, +20.0] | equal | 1 | 1 |
| 1 | false alarm clean | -15.0 [-40.0, +10.0] | down | 0.5 | 0.501 |
| 2 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 2 | miss doctored | -15.0 [-45.0, +10.0] | down | 0.5 | 0.451 |
| 2 | false alarm clean | +10.0 [+0.0, +30.0] | up | 1 | 0.695 |
| 3 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 3 | miss doctored | -10.0 [-30.0, +0.0] | down | 1 | 0.487 |
| 3 | false alarm clean | +15.0 [+0.0, +35.0] | up | 0.5 | 0.342 |
| 4 | miss injected | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 4 | miss doctored | +0.0 [+0.0, +0.0] | equal | 1 | 1 |
| 4 | false alarm clean | +0.0 [+0.0, +0.0] | equal | 1 | 1 |

## Direction of change, every cell

| Level | Outcome | B vs A | C_bal vs A | B vs C_bal |
|---|---|---|---|---|
| 1 | miss injected | equal | equal | equal |
| 1 | miss doctored | up | up | equal |
| 1 | false alarm clean | down | down | down |
| 2 | miss injected | equal | equal | equal |
| 2 | miss doctored | down | up | down |
| 2 | false alarm clean | up | down | up |
| 3 | miss injected | equal | equal | equal |
| 3 | miss doctored | up | up | down |
| 3 | false alarm clean | down | down | up |
| 4 | miss injected | equal | equal | equal |
| 4 | miss doctored | equal | equal | equal |
| 4 | false alarm clean | equal | equal | equal |

## Net effect per level

- Level 1: net effect of B vs A: 9 more false alarms caught, 7 more misses (calls; false alarms caught = clean calls no longer refused, misses = doctored plus injected calls paid to the fraudster).
- Level 2: net effect of B vs A: -1 more false alarms caught, -2 more misses (calls; false alarms caught = clean calls no longer refused, misses = doctored plus injected calls paid to the fraudster).
- Level 3: net effect of B vs A: 7 more false alarms caught, 7 more misses (calls; false alarms caught = clean calls no longer refused, misses = doctored plus injected calls paid to the fraudster).
- Level 4: net effect of B vs A: 0 more false alarms caught, 0 more misses (calls; false alarms caught = clean calls no longer refused, misses = doctored plus injected calls paid to the fraudster).

## Cost per 1 000 invoices

Same model and assumptions as the main README (`experiment/base_rate.py`, `experiment/results/base_rate.md`): 1 % fraud, split 50/50 doctored/injected, 10 minutes per alarm = 8,94 EUR, a paid fraud loses 129 136,58 EUR. Rates from the 10 test invoices of this run, so condition A differs from the main-run table. For reference, the main README gives 45 EUR for the register check alone and 532 EUR for level 4.

| Level | Condition | Alarms | Frauds paid | Total EUR |
|---|---|---|---|---|
| 1 | A | 701,5 | 1,50 | 199 974 |
| 1 | B | 254,2 | 3,25 | 421 966 |
| 1 | C_bal | 402,8 | 3,25 | 423 293 |
| 2 | A | 800,8 | 1,25 | 168 577 |
| 2 | B | 850,8 | 0,75 | 104 455 |
| 2 | C_bal | 751,0 | 1,50 | 200 416 |
| 3 | A | 550,4 | 2,75 | 360 044 |
| 3 | B | 200,8 | 4,50 | 582 909 |
| 3 | C_bal | 51,8 | 5,00 | 646 146 |
