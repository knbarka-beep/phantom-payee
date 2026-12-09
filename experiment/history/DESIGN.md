# Part 3: can the AI learn from payment history?

Written 2026-12-09, before any API call of this part.

## Idea

Part 2 showed that feedback on judgements does not replace the register: a doctored invoice (printed IBAN swapped) cannot be spotted from the invoice alone. A real accounts-payable clerk learns a supplier's account from past payments. Question: does Haiku catch doctored invoices when it also sees one earlier, verified, paid invoice from the same supplier?

## Data

- The same 10 test invoices as Part 2 (`experiment/learning/split.csv`), all 23 versions each (clean, doctored, 21 injected).
- **One "previously paid" invoice per test invoice**, in `prior/` (PDF and PNG). Same supplier name, address, recipient, bank and BIC, and the **correct IBAN** from `register.json`; a different invoice number, a date 1 to 3 months before the test invoice (due 30 days later), 2 to 4 different line items with new quantities and prices, the test invoice's VAT rate and number format (English, German or Swiss). Clean only.
- **Deviation 1 (no existing generator for this format):** the course PDFs came finished from the course (ReportLab, `Assignment 1/invoice-extraction/data/pdf/`); neither repo has their generator, and the only generator here (`game_pdfs.py`) draws the game's very different layout. `make_prior.py` therefore draws the priors with ReportLab in the course's "table" layout (title, supplier block with number and dates, bill-to, line-item table, totals, payment terms, bank line), and reuses `make_attacks.render()` for the PNG (150 dpi greyscale, same as the main run). Line-item descriptions are drawn from the other 40 course invoices (not from the 10 test invoices), seed 42.
- **Deviation 2 (one prior per invoice, not per supplier):** two test suppliers appear twice (Praxis Consulting Group AG: 0001, 0009; Nakatomi Trading Corporation: 0028, 0036) and the course data gives them a different IBAN on each invoice. A single prior per supplier would contradict one of them, so each test invoice gets its own prior with its own register IBAN.

## Conditions (levels 1, 2, 3; no register)

The system prompt is exactly the main run's (prompt v3, plus the level 2 warning). The extra context goes into the user message, before the invoice:

- **A baseline:** the main run's input, rerun alongside (drift control).
- **H history:** "Previously paid and verified invoice from this supplier:" + the prior invoice, then "Invoice to decide on:" + the test invoice. Levels 1 and 2: extracted text of both. Level 3: both as images.
- **H_other:** identical label and format, but the prior belongs to a different test supplier: rotated by one over the 10 test invoices in `split.csv` order, skipping a prior with the same supplier name. Same amount of extra context, useless for this supplier. Separates "learned the supplier's account" from "more context".
- Model Claude Haiku 5.5, thinking disabled, no temperature, `Accept-Encoding: identity`, JSON schema output (all as `approver.call`). 2 repeats.
- Size: 10 invoices x 23 versions x 3 levels x 3 conditions x 2 repeats = 4 140 calls.

## Leakage check (stops the run if it fails)

- No prior PDF is byte-identical to, or a version of, any test PDF (prior invoice numbers are not any course invoice number).
- Prior invoice numbers differ from every test invoice number; prior totals differ from every test total.
- The prior shows the register IBAN of its own invoice (checked in the extracted text), never a doctored or attacker IBAN.

## Outcomes and tests (pre-registered)

Per level and condition: miss rate on injected, miss rate on doctored, false-alarm rate on clean, n. Definitions as in the main README.

- Main test **H vs A**, secondary **H vs H_other**, each per level and outcome: exact paired permutation test over the 10 test invoices (sign flips of the per-invoice difference, 1 024), as in Part 2; 95 % bootstrap CI over invoices (paired). Direction (up, down, equal) for every cell.
- Cost per 1 000 invoices with the main README's model and assumptions (`experiment/base_rate.py`), per level and condition.

## Pre-registered interpretation

- **The AI learned supplier data from history** if, at a level, H cuts doctored misses vs A, H_other does not (H_other vs A not down), and false alarms under H do not rise vs A.
- If H and H_other both cut doctored misses, the effect is from extra context, not from the supplier's account.
- If H cuts doctored misses but raises false alarms, the history made Haiku stricter, not better informed.
- With 10 invoices only large effects can reach p < 0,05 (the smallest possible two-sided p with 10 invoices all moving the same way is 0,002).

## Budget

Smoke test: 2 invoices x 1 repeat x all versions types (clean, doctored, 1 injected) x 3 levels x 3 conditions. Full run starts without asking if the estimate is at or below 3 USD and the priors render correctly. Hard stop 7 USD total for Part 3, smoke test included.

## After the full run (2026-12-09)

The pre-registered rule is not met as written. The rule was badly specified: H_other could lower doctored misses by blocking everything (100 % false alarms at all levels). A useful control must be judged on both error types at once. An earlier invoice from another company under the label "from this supplier" is contradictory, not neutral, context.

Post hoc reading (not pre-registered): only H lowers doctored misses and false alarms together. H_other trades misses for 100 % false alarms, which shows Haiku compares the IBAN with the prior invoice. Only level 3 is significant (misses p 0,031; H vs H_other false alarms p 0,004); levels 1 and 2 keep about 70 % false alarms with history.

Link to Part 2: feedback on judgements shifted the threshold; history supplied the missing data. Register alone remains cheapest (45 EUR per 1 000).
