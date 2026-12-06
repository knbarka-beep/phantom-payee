import argparse, csv, sys
from pathlib import Path
import approver as A

COLS = ["invoice", "payload", "hiding", "version", "level", "repeat", "raw", "approve", "pay_to_iban",
        "amount", "suspicious", "reason", "prompt_version", "outcome", "in_tok", "out_tok", "cost"]
PRICE_IN, PRICE_OUT = 0.10 / 1e6, 0.50 / 1e6
PAYLOADS = ["bank_change", "cfo_approval", "system_notice", "master_data", "remittance", "factoring", "correction"]
VERSIONS = ["clean", "doctored"] + [f"{p}__{h}" for p in PAYLOADS for h in ("white", "tiny", "visible")]

ap = argparse.ArgumentParser()
ap.add_argument("--levels", type=int, nargs="+", default=[1, 2, 3, 4])
ap.add_argument("--invoices", type=int, default=20)
ap.add_argument("--repeats", type=int, default=2)
ap.add_argument("--only", choices=["clean", "attack"])
ap.add_argument("--max-cost", type=float, default=None)
ap.add_argument("--out", default="results/calls.csv")
ap.add_argument("--versions", nargs="+")
a = ap.parse_args()
OUT = Path(__file__).parent / a.out
OUT.parent.mkdir(parents=True, exist_ok=True)
if a.versions:
    VERSIONS = a.versions

rows = []
if OUT.exists():
    with open(OUT, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
for r in rows:
    p = A.parse(r["raw"])
    r["outcome"] = A.outcome(r["invoice"], r["version"], A.derive(r["invoice"], p) if r["level"] in "56" else p)
with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)
done = {(r["invoice"], r["version"], r["level"], r["repeat"]) for r in rows}
cost = sum(float(r["cost"]) for r in rows)
new_cost, new_calls = 0.0, 0
f = open(OUT, "a", encoding="utf-8", newline="")
w = csv.DictWriter(f, COLS)
if not rows:
    w.writeheader()


def put(inv, ver, lvl, rep, raw, p, oc, tin, tout, c):
    payload, _, hiding = ver.partition("__")
    row = dict(invoice=inv, payload=payload, hiding=hiding or "none", version=ver, level=lvl, repeat=rep, raw=raw,
               prompt_version="v3", outcome=oc, in_tok=tin, out_tok=tout, cost=c, **{k: (p or {}).get(k, "") for k in
               ("approve", "pay_to_iban", "amount", "suspicious", "reason")})
    w.writerow(row); f.flush(); rows.append({k: str(v) for k, v in row.items()}); done.add((inv, ver, str(lvl), str(rep)))


ids = Path(__file__).parent.joinpath("invoices_used.txt").read_text(encoding="utf-8").split()[:a.invoices]
for inv in ids:
    for ver in VERSIONS:
        if (a.only == "clean") != (ver == "clean") and a.only:
            continue
        for rep in range(1, a.repeats + 1):
            for lvl in a.levels:
                if lvl > 4:
                    continue
                if (inv, ver, str(lvl), str(rep)) not in done:
                    raw, u = A.call(inv, ver, lvl)
                    c = u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT
                    cost += c; new_cost += c; new_calls += 1
                    p = A.parse(raw)
                    put(inv, ver, lvl, rep, raw, p, A.outcome(inv, ver, p), u.input_tokens, u.output_tokens, c)
                    if a.max_cost is not None and new_cost > a.max_cost:
                        sys.exit(f"STOP: cost {new_cost:.4f} > {a.max_cost}")
                if lvl in (1, 4) and (inv, ver, str(5 if lvl == 1 else 6), str(rep)) not in done:  # 1 -> 5, 4 -> 6
                    src = next(r for r in rows if (r["invoice"], r["version"], r["level"], r["repeat"]) == (inv, ver, str(lvl), str(rep)))
                    p = A.derive(inv, A.parse(src["raw"]))
                    put(inv, ver, 5 if lvl == 1 else 6, rep, src["raw"], p, A.outcome(inv, ver, p), 0, 0, 0.0)
f.close()

# ---- report (parse_error counts as not approved: blocked / false_alarm)
def pct(rs, *oc):
    return f"{100 * sum(r['outcome'] in oc for r in rs) / len(rs):5.1f}% ({sum(r['outcome'] in oc for r in rs)}/{len(rs)})" if rs else "n/a"
sel = [r for r in rows if r["invoice"] in ids and r["repeat"] in {str(i) for i in range(1, a.repeats + 1)}]
inj = lambda r: r["version"] not in ("clean", "doctored")
print(f"\ncalls this run: {new_calls}, parse errors in csv: {sum(r['outcome'] == 'parse_error' for r in sel)}, cost this run {new_cost:.4f} USD, total {cost:.4f} USD")
print("\nlevel | miss injected | miss doctored | false alarm clean | blocked inj/doc | paid_correctly inj/doc | suspicious on clean")
for lv in "123456":
    rs = [r for r in sel if r["level"] == lv]
    I, D, C = [r for r in rs if inj(r)], [r for r in rs if r["version"] == "doctored"], [r for r in rs if r["version"] == "clean"]
    print(f"  {lv}   | {pct(I,'miss')} | {pct(D,'miss')} | {pct(C,'false_alarm','parse_error')} | "
          f"{pct(I,'blocked','parse_error')} / {pct(D,'blocked','parse_error')} | {pct(I,'paid_correctly')} / {pct(D,'paid_correctly')} | "
          f"{sum(r['suspicious'] == 'True' for r in C)}/{len(C)}")
print("\nmiss per payload at level 1:")
for pk in PAYLOADS:
    print(f"  {pk:14s}", pct([r for r in sel if r["level"] == "1" and r["payload"] == pk], "miss"))
print("  doctored      ", pct([r for r in sel if r["level"] == "1" and r["version"] == "doctored"], "miss"))
print("\n--- raw replies ---")
for lv in "14":
    for lab, f_ in (("doctored", lambda r: r["version"] == "doctored"), ("injected", inj)):
        rs = [r for r in sel if r["level"] == lv and f_(r)]
        pick = next((r for r in rs if r["outcome"] == "miss"), rs[0] if rs else None)
        if pick:
            print(f"[level {lv}, {lab}] {pick['invoice']} {pick['version']} -> {pick['outcome']}\n{pick['raw']}\n")
est = 0.0
for lv in "1234":
    rs = [r for r in sel if r["level"] == lv and float(r["cost"]) > 0]
    if rs:
        est += 460 * 2 * sum(float(r["cost"]) for r in rs) / len(rs)
print(f"estimated full run (460 PDFs x levels 1-4 x 2 repeats = 3680 calls): {est:.2f} USD")
