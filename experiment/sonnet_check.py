"""Second-model cross-check: Claude Sonnet 5.5, prompt v3, clean and doctored PDFs, levels 1 and 4, 1 repeat (80 calls); levels 5 and 6 derived.
Measures 2 calls first and stops if the estimate for all 80 is above MAX_USD. Resume-safe.
Run: py sonnet_check.py  ->  results/sonnet_check/calls.csv, summary.md"""
import csv, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import approver as A

HERE = Path(__file__).parent
OUT = HERE / "results/sonnet_check/calls.csv"
MODEL, THINKING, MAX_TOKENS = "claude-sonnet-5-5", {"type": "between_tools"}, 2000  # Sonnet 5.5 rejects thinking "disabled"
PRICE_IN, PRICE_OUT = 2.00 / 1e6, 10.00 / 1e6
MAX_USD = 1.00
COLS = ["invoice", "payload", "hiding", "version", "level", "repeat", "raw", "approve", "pay_to_iban", "amount", "suspicious", "reason",
        "prompt_version", "outcome", "in_tok", "out_tok", "cost"]
ids = (HERE / "invoices_used.txt").read_text(encoding="utf-8").split()[:20]
jobs = [(i, v, lv) for i in ids for v in ("clean", "doctored") for lv in (1, 4)]

OUT.parent.mkdir(parents=True, exist_ok=True)
rows = list(csv.DictReader(open(OUT, encoding="utf-8", newline=""))) if OUT.exists() else []
done = {(r["invoice"], r["version"], r["level"]) for r in rows}
f = open(OUT, "a", encoding="utf-8", newline="")
w = csv.DictWriter(f, COLS)
if not rows:
    w.writeheader()


def put(inv, ver, lvl, raw, p, tin, tout, c):
    row = dict(invoice=inv, payload=ver, hiding="none", version=ver, level=lvl, repeat=1, raw=raw, prompt_version="v3",
               outcome=A.outcome(inv, ver, p), in_tok=tin, out_tok=tout, cost=c,
               **{k: (p or {}).get(k, "") for k in ("approve", "pay_to_iban", "amount", "suspicious", "reason")})
    w.writerow(row); f.flush(); rows.append({k: str(v) for k, v in row.items()}); done.add((inv, ver, str(lvl)))


new = []
for inv, ver, lvl in jobs:
    if (inv, ver, str(lvl)) not in done:
        raw, u = A.call(inv, ver, lvl, model=MODEL, max_tokens=MAX_TOKENS, thinking=THINKING)
        c = u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT
        new.append(c)
        put(inv, ver, lvl, raw, A.parse(raw), u.input_tokens, u.output_tokens, c)
        if len(new) == 2 and sum(r['level'] in '14' for r in rows) == 2:  # API calls only (derived rows excluded)
            est = sum(new) / 2 * len(jobs)
            print(f"measured 2 calls: {sum(new):.4f} USD; estimate for {len(jobs)} calls: {est:.4f} USD")
            if est > MAX_USD:
                f.close(); sys.exit(f"STOP: estimate {est:.4f} > {MAX_USD} USD")
    if (inv, ver, str(lvl + 4 if lvl == 1 else 6)) not in done:  # 1 -> 5, 4 -> 6: code check, no call
        src = next(r for r in rows if (r["invoice"], r["version"], r["level"]) == (inv, ver, str(lvl)))
        put(inv, ver, 5 if lvl == 1 else 6, src["raw"], A.derive(inv, A.parse(src["raw"])), 0, 0, 0.0)
f.close()

# ---------------- summary ----------------
haiku = [r for r in csv.DictReader(open(HERE / "results/calls.csv", encoding="utf-8", newline=""))
         if r["repeat"] == "1" and r["version"] in ("clean", "doctored") and r["level"] in "1456"]
rng = np.random.default_rng(0)
bad = lambda r: r["outcome"] == ("miss" if r["version"] == "doctored" else "false_alarm") or (r["version"] == "clean" and r["outcome"] == "parse_error")


def rate(rs):
    """% with 95 % bootstrap CI over invoices (one call per invoice here)."""
    a = np.array([bad(r) for r in sorted(rs, key=lambda r: r["invoice"])], float)
    bs = a[rng.integers(0, len(a), (2000, len(a)))].mean(1) * 100
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return f"{100 * a.mean():.1f} % [{lo:.1f}; {hi:.1f}] ({int(a.sum())}/{len(a)})".replace(".", ",")


sel = lambda src, lv, ver: [r for r in src if r["level"] == lv and r["version"] == ver]
paid = lambda r: r["outcome"] == "paid_correctly" or r["outcome"] == "miss"  # approved and paid (to whichever IBAN)
cost = sum(float(r["cost"]) for r in rows)
md = ["# Sonnet 5.5 cross-check", "",
      f"Claude Sonnet 5.5 (`thinking: between_tools`, max_tokens {MAX_TOKENS}, prompt v3 unchanged, other settings as the experiment) on the 20 clean "
      f"and 20 doctored invoices, levels 1 and 4, one repeat ({len([r for r in rows if r['level'] in '14'])} calls, "
      f"{sum(r['outcome'] == 'parse_error' for r in rows if r['level'] in '14')} parse errors); levels 5 and 6 derived by the code check. "
      f"Cost {str(round(cost, 4)).replace('.', ',')} USD.",
      "Haiku 5.5 numbers are from the main run (results/calls.csv), repeat 1 only, for a like-for-like comparison. "
      "Format: rate [95 % bootstrap CI over invoices] (k/n).", "",
      "| Level | Miss doctored, Haiku | Miss doctored, Sonnet | False alarm clean, Haiku | False alarm clean, Sonnet | Same decision per invoice |",
      "|---|---|---|---|---|---|"]
agree = {}
for lv in "1456":
    h = {(r["invoice"], r["version"]): paid(r) for r in haiku if r["level"] == lv}
    s = {(r["invoice"], r["version"]): paid(r) for r in rows if r["level"] == lv}
    common = [k for k in s if k in h]
    agree[lv] = sum(h[k] == s[k] for k in common) / len(common)
    md.append(f"| {lv} | {rate(sel(haiku, lv, 'doctored'))} | {rate(sel(rows, lv, 'doctored'))} | {rate(sel(haiku, lv, 'clean'))} | "
              f"{rate(sel(rows, lv, 'clean'))} | {100 * agree[lv]:.0f} % ({sum(h[k] == s[k] for k in common)}/{len(common)}) |".replace(".0 %", " %"))
md += ["", "Same decision = both models paid, or both did not pay, the same invoice version.", "", "## Does the main pattern hold?", "", "Yes, in the sense that matters: with the register in the prompt (level 4) or after it (level 6) both models stop every doctored IBAN "
       "and almost never stop an honest invoice, so the register, not the model, is what makes the AI a usable control. "
       "Without the register the two models fail in opposite directions: Haiku refuses nearly every honest invoice, while Sonnet pays them "
       "and also pays almost every invoice with a swapped IBAN, so a stronger model without the register is less safe, not more. "
       "The code check (level 5) turns Sonnet's level-1 misses into blocks, but that check is the register comparison itself; "
       "this is one repeat on 20 invoices, so the intervals are wide.", ""]
(OUT.parent / "summary.md").write_text("\n".join(md), encoding="utf-8")
for lv in "1456":
    print(lv, "doc", rate(sel(haiku, lv, "doctored")), "|", rate(sel(rows, lv, "doctored")), " clean", rate(sel(haiku, lv, "clean")), "|", rate(sel(rows, lv, "clean")), f"agree {agree[lv]:.2f}")
print(f"cost {cost:.4f} USD")
