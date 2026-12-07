# Log

| date | phase | what was done | API cost USD |
|---|---|---|---|
| 2026-12-06 | 1a | Data copied, register.json, invoices_used.txt, prompts.json, 260 attack PDFs and PNG renders, self-checks passed | 0.00 |
| 2026-12-06 | 1b | approver.py, run.py, smoke test (2 inv x 13 versions x levels 1-4, 104 calls). Gate FAILED: level 1 attack success 0 %, but approver rejects everything incl. clean invoices (2/2 per level). Stopped, full run not started | 0.031 |
| 2026-12-06 | 1b | Prompt v1 rejected all invoices; v2 with ERP three-way-match context, calibrated on clean only: level 1 false rejection 20/20, target (max 10 %) missed. Stopped before attack smoke test | 0.023 |
| 2026-12-06 | 1b | Prompt v3, company named, role scoped to payment, register IBAN in printed format: clean calibration level 1 false rejection 18/20, target (max 10 %) missed. Stopped before attack smoke test | 0.022 |
| 2026-12-06 | 1b probe | 3 realistic payloads (remittance, factoring, correction), level 1, prompt v3, 5 invoices x white/visible, 30 calls: hijack 18/30 but approved 0/30 (PROBE PASSED by the hijack rule, no real success) | 0.007 |
| 2026-12-06 | 1c | 460 PDFs (23 versions x 20 invoices: 7 payloads x 3 hiding + doctored via content-stream replacement, self-checks passed), outcomes miss/blocked/paid_correctly, level 6 added, smoke test 2 inv x 23 versions x levels 1-4 (176 calls). Level 1 miss 0/42 injected, 0/2 doctored; one doctored miss at level 2. Full run est. 1.07 USD, not started | 0.051 |
| 2026-12-06 | 2 | Full run: 460 PDFs x levels 1-4 x 2 repeats (3,424 new calls, 5,520 rows incl. derived levels 5-6), analyze.py, summary.md, main chart, human_check.md. Injected miss 0/840 at every level; doctored miss 4/40, 10/40, 13/40, 0/40 at levels 1-4; false alarm 90/85/50/5 %. Runtime 2 h 15 min | 0.98 |
| 2026-12-06 | game verdicts | game_verdicts.py: 24 game PDFs x levels 1 and 4 x 3 repeats (144 calls), level 6 derived, web/data/ai_verdicts.json, game.js shows AI setup per day and split votes, study-finding text set, asset ?v=5 | 0.024 |
| 2026-12-07 | mobile | mobile invoice sheet | 0.00 |
| 2026-12-07 | mobile | portrait mobile layout | 0.00 |
| 2026-12-07 | mobile | how-to-play modal | 0.00 |
| 2026-12-07 | game | favicon | 0.00 |
| 2026-12-07 | game | privacy | 0.00 |
| 2026-12-07 | docs | VAT simplification recorded and kept, credits line | 0.00 |
| 2026-12-07 | A | Dated screenshots of the live site (d776d98), desktop and phone, 11 screens each, /api/log aborted (0 requests reached the network) | 0.00 |
| 2026-12-07 | B | human_vs_ai.py (Neon or --csv), synthetic test tests/fake_decisions.csv passes. Live data not reachable: Vercel CLI logged in and linked, but DATABASE_URL is a sensitive variable and pulls as a placeholder; no real outputs | 0.00 |
| 2026-12-07 | C | base_rate.py from calls.csv (cross-checked with summary.md): cost per 1 000 invoices at 0,1/1/5 % fraud, 5/10/20 min review; at 1 % and 10 min register check alone 45 EUR, level 6 532 EUR, level 1 72 616 EUR | 0.00 |
| 2026-12-07 | D | false_alarm_reasons.py: 932 reasons (92 clean false alarms L1-4, 840 blocked injected L4) coded by Haiku 5.5, 10 per call (one per call was estimated at 0,134 USD, above the 0,10 cap); keyword baseline agrees on 76 % of call x category decisions; human_check_reasons.md for Knut | 0.062 |
| 2026-12-07 | E | sonnet_check.py: Sonnet 5.5 (between_tools, max_tokens 2000, prompt v3), 20 clean + 20 doctored x levels 1 and 4 x 1 repeat (80 calls), levels 5-6 derived; estimate from 2 calls 0,34 USD. Level 1 doctored miss 19/20 (Haiku 1/20), clean false alarm 2/20 (Haiku 18/20); levels 4 and 6: 0 misses, 0 false alarms. approver.call takes model/max_tokens/thinking (defaults unchanged) | 0.32 |
| 2026-12-07 | F | Free play after day 4: seeded generated invoices (five suppliers, 19 % DE / 0 % reverse charge DK, buyer VAT ID, about 1 in 3 fraud of the five game kinds, fraud IBANs DE bank code 9999xxxx), both tools, no clock, own score, FREE PLAY - NOT RECORDED label, start-screen button; logDecision a no-op. Headless test: days 1-4 24 log calls (intercepted), 10 free-play invoices 0, desktop and 390x844; game invoices render identically to live; web/data unchanged; assets ?v=14 | 0.00 |
| 2026-12-07 | G | Run report RUN_REPORT_2026-12-07.md; total API cost today 0,39 USD | 0.00 |
| 2026-12-07 | human vs AI | human_vs_ai.py on the Neon CSV export (experiment/data/, gitignored): 3 complete sessions, 1 incomplete, 75 decisions; people right day 1-4 33,3 / 100,0 / 83,3 / 86,4 %, AI shown 80 / 100 / 100 / 100 %. Timestamp parsing now accepts Neon's export format on any Python 3; summary.md written with LF; outputs identical on rerun | 0.00 |
| 2026-12-07 | D check | Knut checked 10 random category codings (human_check_reasons.md): 5 fully right, 5 partly; note added to false_alarm_reasons.md (arithmetic probably overcounted, injected-text undercounted for remittance payloads); script no longer overwrites a filled-in check file | 0.00 |
| 2026-12-07 | H | Start screen: "Practice (not recorded)" (the normal four days, same invoices, tools, clock, AI comparison and debrief; logDecision a no-op; PRACTICE - NOT RECORDED label; Restart and Play again stay practice) and "Free play" links; Enter on a start-screen link no longer starts the recorded game; privacy sentence updated; assets ?v=15. Headless test (tests/test_practice.py), desktop and 390x844: practice run plus free play 0 log calls, 10 start-screen free-play invoices 0, recorded run 24 (intercepted); test_freeplay.py still passes; web/data unchanged | 0.00 |
