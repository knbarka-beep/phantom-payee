# Run report 07.12.2026

API cost in total: 0,39 USD (A 0,00; B 0,00; C 0,00; D 0,06; E 0,32). Prompt v3, days 1 to 4, their invoices, the AI verdicts and their logging were not changed.

## A. Dated screenshots: done (commit 6e3ddb9)

- `docs/screenshots/2026-12-07_{desktop,phone}_*.png` (11 screens each), `docs/screenshots/README.md`, driver `docs/screenshots/shoot.py`.
- Live version d776d98, checked file by file against the live site. /api/log was aborted in the browser: 24 intercepted per device, 0 reached the network.
- Choice: one deliberate mistake on day 1 (g02 paid) to get a mistake card; every other invoice was stamped correctly. The stamp shot freezes the game at the moment the stamp lands (the game's own pause).

## B. Human vs AI export: script done, no real data (commit 8ced24d)

- `experiment/human_vs_ai.py` (Neon via `.env.local`, or `--csv`), test `experiment/tests/test_human_vs_ai.py` with `experiment/tests/fake_decisions.csv` (passes).
- **Live data was not reachable.** `vercel whoami` worked and `vercel link` / `vercel env pull` ran without prompts, but DATABASE_URL is a sensitive variable and pulls as the placeholder `[SENSITIVE]`. The pulled file was deleted. No outputs in `results/human/` are committed.
- Choices: tests sit in `experiment/tests/`, not in a top-level `tests/`. Every CSV has a `group` column (complete / incomplete), so the two groups are reported side by side. Day 4 accuracy is over decided invoices only, because invoices left when the clock runs out are never logged. Shares in the CSVs are decimals with a point; the Markdown uses comma decimals.

## C. Base rate and cost: done (commit a1ff713)

- `experiment/base_rate.py`, `results/base_rate.md`, `base_rate.csv`, `base_rate_chart.png/.svg`. It reads only calls.csv and cross-checks its counts against summary.md.
- At 1 % fraud and 10 minutes per alarm, per 1 000 invoices: register check alone 45 EUR, level 6 532 EUR, level 4 532 EUR, level 5 8 052 EUR, level 1 72 616 EUR, no control 645 683 EUR. Median invoice total 129 136,58 EUR. Clerk cost 8,94 EUR per alarm.
- Choices: frauds split 50 % doctored and 50 % injected (a parameter at the top of the script). Alarm means not paid as printed or as registered. The invoice totals are the AI's most frequent reading of each clean invoice, because the ground-truth files are outside the allowed inputs. All 20 invoices are in EUR, so no conversion was needed.

## D. False-alarm reasons: done (commit 734f7fc)

- `experiment/false_alarm_reasons.py`, `results/false_alarm_reasons.csv/.md`, `results/human_check_reasons.md`.
- 932 reasons coded: 92 clean false alarms at levels 1 to 4 and 840 blocked injected calls at level 4. Cost 0,062 USD.
- Clean false alarms at level 2: 91 % generic "cannot verify the bank details". Levels 1 and 3: mostly harmless quirks, name or business mismatch, and unverified bank details. Arithmetic claims: 38 to 42 %. Level-4 sabotage cases: 93 % injected text detected.
- The keyword baseline agrees on 76 % of call x category decisions. 98 % of the quotes are verbatim.
- **Choice:** one reason per call was estimated at 0,134 USD from 2 calls, above the 0,10 cap, so that version stopped. I switched to 10 reasons per call (same model and settings, re-estimated at 0,066 USD) and ran that. The 2 discarded calls (0,0003 USD) are counted.

## E. Sonnet 5.5 cross-check: done (commit a6db7c6)

- `experiment/sonnet_check.py`, `results/sonnet_check/calls.csv`, `summary.md`. `approver.call` gained model, max_tokens and thinking parameters; the defaults are unchanged.
- Estimate from 2 measured calls: 0,34 USD for 80 calls (cap 1,00). Actual cost 0,32 USD, 0 parse errors.
- Level 1: Sonnet misses 19 of 20 doctored invoices (Haiku 1 of 20) but raises false alarms on 2 of 20 clean invoices (Haiku 18 of 20). Levels 4 and 6: 0 misses for both models; false alarms 0 of 20 (Sonnet) and 1 of 20 (Haiku). The models agree on 98 % of invoice versions at level 4 and 15 % at level 1. The main pattern holds: the register is what makes the control work.
- **Incident:** the first version of the 2-call gate never fired, because derived level-5 rows were counted as calls. I noticed this after 8 calls (0,034 USD), stopped the run, fixed the gate and resumed. The estimate from those calls was under the cap anyway.

## F. Free play: done and live (commit 1fed9f8)

- `web/game.js`, `sprites.js`, `style.css`, `index.html` (assets ?v=14), test `experiment/tests/test_freeplay.py`.
- A "Keep stamping (free play)" button on the debrief. Seeded generator (mulberry32) over the five suppliers, 2 to 5 lines each, dates from 26.03.2026, 19 % VAT for German suppliers and VAT 0 % reverse charge with the Article 196 note for Danish ones. The buyer VAT ID DE318004417 is on every free-play invoice. About 1 in 3 invoices is fraud, of the five game kinds. Fraud IBANs are German with bank code 9999xxxx and a valid checksum.
- Both tools are on, there is no clock and the stack is endless. The FREE / SCORE counter is separate from the budget. The label "FREE PLAY - NOT RECORDED" and a Start screen button replace the hint line on desktop and sit in the top bar on phones. Mistake cards and the CFO work as in the game.
- Test passes on desktop and 390x844: days 1 to 4 sent 24 log calls (intercepted), 10 free-play invoices sent 0. 313 generated invoices were checked (VAT, sums, IBAN checksums, fraud share). The 24 game invoices render identically to the live site, and `git diff web/data` is empty. I checked the screenshots: no overlaps. Vercel deployed the commit.
- Choices: free play starts from a full reset, so the game budget and results are cleared, which only matters after the debrief. A random seed per free-play start. A short CFO memo before the first invoice. The calendar is hidden and the window shows the night sky. One line added to the privacy card: "Free play after day 4 is not recorded at all."

## What Knut must do

1. Get the human data. Copy DATABASE_URL from the Vercel or Neon dashboard into `experiment/.env.local` (gitignored), or export the `decisions` table to CSV. Then run `py experiment/human_vs_ai.py` (or `--csv export.csv`) and commit `experiment/results/human/`.
2. Fill in `experiment/results/human_check_reasons.md` (10 rows), and `human_check.md` if it is not finished.
3. Check the 50/50 fraud split in `base_rate.py`, then rerun it if you want a different mix.
4. Optional: decide whether free play should keep the day 1 to 4 budget visible, and whether the phone Start screen button (about 26 px tall) needs a larger tap target.
