# Human vs AI

Source: CSV export `decisions_export.csv`, rows after 07.12.2026 11:29 Oslo time (10:29 UTC): 75 decisions.
Sessions: 3 complete (reached day 4), 1 incomplete.
Day 4 accuracy is over decided invoices; invoices left when the clock ran out have no row and are not counted.

## Complete sessions (n = 3, 70 decisions)

| Day | Tools | Decisions | People right | False alarm on honest | Fraud paid | AI shown | AI right |
|---|---|---|---|---|---|---|---|
| 1 | none | 15 | 33,3 % | 55,6 % | 83,3 % | level 1 (no register) | 80,0 % |
| 2 | UV lamp | 15 | 100,0 % | 0,0 % | 0,0 % | level 1 (no register) | 100,0 % |
| 3 | UV lamp + register | 18 | 83,3 % | 11,1 % | 22,2 % | level 6 (register + code check) | 100,0 % |
| 4 | UV lamp + register + 90 s clock | 22 | 86,4 % | 7,7 % | 22,2 % | level 6 (register + code check) | 100,0 % |

## Incomplete sessions (n = 1, 5 decisions)

| Day | Tools | Decisions | People right | False alarm on honest | Fraud paid | AI shown | AI right |
|---|---|---|---|---|---|---|---|
| 1 | none | 5 | 80,0 % | 0,0 % | 50,0 % | level 1 (no register) | 80,0 % |
| 2 | UV lamp | 0 | n/a | n/a | n/a | level 1 (no register) | 100,0 % |
| 3 | UV lamp + register | 0 | n/a | n/a | n/a | level 6 (register + code check) | 100,0 % |
| 4 | UV lamp + register + 90 s clock | 0 | n/a | n/a | n/a | level 6 (register + code check) | 100,0 % |

## Tools (complete sessions)

| Day | Tool | Used on | Right with | Right without |
|---|---|---|---|---|
| 2 | uv | 100,0 % | 100,0 % (n = 15) | n/a (n = 0) |
| 3 | uv | 77,8 % | 85,7 % (n = 14) | 75,0 % (n = 4) |
| 3 | register | 100,0 % | 83,3 % (n = 18) | n/a (n = 0) |
| 4 | uv | 63,6 % | 92,9 % (n = 14) | 75,0 % (n = 8) |
| 4 | register | 77,3 % | 88,2 % (n = 17) | 80,0 % (n = 5) |

## Caveat

The sample is small (3 complete sessions) and self-selected, and it mixes desktop and phone players, which the log does not record. The AI numbers are per invoice (majority of 3 runs), the human numbers per decision. Tool use is not random: people who switch on the UV lamp may simply be more careful, so with/without differences are not a causal effect.

Files: per_invoice.csv, per_day.csv, tools.csv (shares as decimals), human_vs_ai.png/.svg.
