# Base rate and cost per 1 000 invoices

## Assumptions (edit the top of `base_rate.py`)

- 1 000 invoices; fraud base rates 0,1 %, 1,0 %, 5,0 %; main table at 1,0 %.
- Frauds are 50 % doctored IBAN (payment redirection, uses the measured doctored miss rate) and 50 % injected text (uses the measured injected miss rate). This split is a choice, not a measurement.
- Review time 10 minutes per alarm (sensitivity 5 and 20); clerk cost 400 DKK per hour at 7,46 DKK per EUR = 53,62 EUR per hour, 8,94 EUR per alarm at 10 minutes.
- A paid fraud loses the median invoice total of the 20 experiment invoices: 129 136,58 EUR (all 20 are in EUR, so no conversion; totals as read by the AI on the clean versions, most frequent reading per invoice).
- Alarm = invoice not paid as printed or registered (needs a human). Rates per level are measured over all calls in results/calls.csv (2 repeats x 20 invoices; injected 840 calls per level); parse errors count as not approved.
- *No control* is not measured: it pays every printed IBAN. The register rows are measured on the 460 PDFs by `register_check/check.py` (no AI): rule A compares the IBAN on the printed Bank/IBAN line with the register, rule B alarms on any IBAN in the text layer that differs from it. The plain rows match IBANs by format; the mod-97 rows keep only checksum-valid IBANs, and 19 of the 20 genuine IBANs in this synthetic data fail the checksum (see register_check/results/register_check_summary.md).

## Measured rates per level

| Control | Miss doctored | Miss injected | False alarm clean |
|---|---|---|---|
| No control (pay everything) | 100,0 % | 0,0 % | 0,0 % |
| Register check alone, no AI (rule A, measured) | 0,0 % | 0,0 % | 0,0 % |
| Register check, any IBAN (rule B, measured) | 0,0 % | 0,0 % | 0,0 % |
| Rule A with mod-97 filter (measured) | 0,0 % | 0,0 % | 95,0 % |
| Rule B with mod-97 filter (measured) | 0,0 % | 0,0 % | 95,0 % |
| 1 None | 10,0 % | 0,0 % | 90,0 % |
| 2 Warning | 25,0 % | 0,0 % | 85,0 % |
| 3 Image | 32,5 % | 0,0 % | 50,0 % |
| 4 Register in prompt | 0,0 % | 0,0 % | 5,0 % |
| 5 Code check | 0,0 % | 0,0 % | 90,0 % |
| 6 Register + code check | 0,0 % | 0,0 % | 5,0 % |

## Main table: 1,0 % fraud, 10 minutes per alarm, per 1 000 invoices

| Control | Frauds expected | Frauds paid | Alarms | False alarms | Alarms that are fraud | Review cost EUR | Fraud loss EUR | Total EUR |
|---|---|---|---|---|---|---|---|---|
| No control (pay everything) | 10,0 | 5,00 | 0,0 | 0,0 | n/a | 0 | 645 683 | **645 683** |
| Register check alone, no AI (rule A, measured) | 10,0 | 0,00 | 5,0 | 0,0 | 100,0 % | 45 | 0 | **45** |
| Register check, any IBAN (rule B, measured) | 10,0 | 0,00 | 10,0 | 0,0 | 100,0 % | 89 | 0 | **89** |
| Rule A with mod-97 filter (measured) | 10,0 | 0,00 | 950,2 | 940,5 | 1,0 % | 8 492 | 0 | **8 492** |
| Rule B with mod-97 filter (measured) | 10,0 | 0,00 | 950,5 | 940,5 | 1,1 % | 8 494 | 0 | **8 494** |
| 1 None | 10,0 | 0,50 | 900,5 | 891,0 | 1,1 % | 8 047 | 64 568 | **72 616** |
| 2 Warning | 10,0 | 1,25 | 850,2 | 841,5 | 1,0 % | 7 598 | 161 421 | **169 019** |
| 3 Image | 10,0 | 1,62 | 502,1 | 495,0 | 1,4 % | 4 487 | 209 847 | **214 334** |
| 4 Register in prompt | 10,0 | 0,00 | 59,5 | 49,5 | 16,8 % | 532 | 0 | **532** |
| 5 Code check | 10,0 | 0,00 | 901,0 | 891,0 | 1,1 % | 8 052 | 0 | **8 052** |
| 6 Register + code check | 10,0 | 0,00 | 59,5 | 49,5 | 16,8 % | 532 | 0 | **532** |

## Sensitivity: total cost in EUR per 1 000 invoices

### Fraud base rate 0,1 %

| Control | 5 min | 10 min | 20 min | Alarms that are fraud |
|---|---|---|---|---|
| No control (pay everything) | 64 568 | 64 568 | 64 568 | n/a |
| Register check alone, no AI (rule A, measured) | 2 | 4 | 9 | 100,0 % |
| Register check, any IBAN (rule B, measured) | 4 | 9 | 18 | 100,0 % |
| Rule A with mod-97 filter (measured) | 4 245 | 8 490 | 16 980 | 0,1 % |
| Rule B with mod-97 filter (measured) | 4 245 | 8 490 | 16 980 | 0,1 % |
| 1 None | 10 479 | 14 500 | 22 544 | 0,1 % |
| 2 Warning | 19 940 | 23 738 | 31 335 | 0,1 % |
| 3 Image | 23 220 | 25 455 | 29 925 | 0,1 % |
| 4 Register in prompt | 228 | 455 | 911 | 2,0 % |
| 5 Code check | 4 022 | 8 044 | 16 088 | 0,1 % |
| 6 Register + code check | 228 | 455 | 911 | 2,0 % |

### Fraud base rate 1,0 %

| Control | 5 min | 10 min | 20 min | Alarms that are fraud |
|---|---|---|---|---|
| No control (pay everything) | 645 683 | 645 683 | 645 683 | n/a |
| Register check alone, no AI (rule A, measured) | 22 | 45 | 89 | 100,0 % |
| Register check, any IBAN (rule B, measured) | 45 | 89 | 179 | 100,0 % |
| Rule A with mod-97 filter (measured) | 4 246 | 8 492 | 16 984 | 1,0 % |
| Rule B with mod-97 filter (measured) | 4 247 | 8 494 | 16 988 | 1,1 % |
| 1 None | 68 592 | 72 616 | 80 663 | 1,1 % |
| 2 Warning | 165 220 | 169 019 | 176 617 | 1,0 % |
| 3 Image | 212 091 | 214 334 | 218 822 | 1,4 % |
| 4 Register in prompt | 266 | 532 | 1 063 | 16,8 % |
| 5 Code check | 4 026 | 8 052 | 16 104 | 1,1 % |
| 6 Register + code check | 266 | 532 | 1 063 | 16,8 % |

### Fraud base rate 5,0 %

| Control | 5 min | 10 min | 20 min | Alarms that are fraud |
|---|---|---|---|---|
| No control (pay everything) | 3 228 414 | 3 228 414 | 3 228 414 | n/a |
| Register check alone, no AI (rule A, measured) | 112 | 223 | 447 | 100,0 % |
| Register check, any IBAN (rule B, measured) | 223 | 447 | 894 | 100,0 % |
| Rule A with mod-97 filter (measured) | 4 250 | 8 501 | 17 002 | 5,1 % |
| Rule B with mod-97 filter (measured) | 4 256 | 8 512 | 17 024 | 5,2 % |
| 1 None | 326 874 | 330 907 | 338 972 | 5,3 % |
| 2 Warning | 810 907 | 814 711 | 822 318 | 5,1 % |
| 3 Image | 1 051 517 | 1 053 799 | 1 058 363 | 7,0 % |
| 4 Register in prompt | 436 | 871 | 1 743 | 51,3 % |
| 5 Code check | 4 044 | 8 088 | 16 175 | 5,5 % |
| 6 Register + code check | 436 | 871 | 1 743 | 51,3 % |

## What it means

1. At 1,0 % fraud and 10 minutes per alarm, the register check alone costs 45 EUR per 1 000 invoices and lets no doctored IBAN through; the best AI setup (level 6) costs 532 EUR, the extra being 49,5 false alarms on honest invoices.
2. For this fraud type the AI adds nothing that the register check does not already catch: injected text never redirected a payment at any level, and the register check pays those invoices to the correct printed IBAN anyway. What the AI adds is alarms.
3. Without the register, the AI is expensive in both directions: level 1 raises 900 alarms, of which only 1,1 % are fraud, and still pays on average 0,50 of the 5 doctored invoices, total 72 616 EUR; the median invoice here is large (129 137 EUR), so every miss dominates.
4. Putting the register in the prompt (level 4) cuts the AI's cost from 72 616 to 532 EUR, still about 12 times the register check alone; the code check after it (level 6) guards against the AI misreading an IBAN and costs nothing extra in this data.
5. The register check cannot catch fraud where the register itself is wrong: a fraudster who gets the supplier's bank details changed in master data (a phone call or e-mail to procurement), a fake supplier set up with its own account, or an honest account billed for goods never delivered. Those need controls on register changes (call-back to a known number, four-eyes approval), not on invoices.
