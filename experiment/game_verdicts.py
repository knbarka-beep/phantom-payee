"""AI verdicts for the 24 game invoices: levels 1 and 4, 3 repeats, level 6 derived. Resume-safe."""
import csv, json
from collections import Counter
from pathlib import Path
import approver as A

HERE = Path(__file__).parent
G = HERE / "data/game"
OUT = HERE / "results/game_verdicts.csv"
WEB = HERE.parent / "web/data/ai_verdicts.json"
COMPANY = "Brightwater Logistics GmbH"
REG = json.loads((G / "register.json").read_text(encoding="utf-8"))
COLS = ["invoice", "level", "repeat", "raw", "approve", "pay_to_iban", "suspicious", "reason", "in_tok", "out_tok", "cost"]
PRICE_IN, PRICE_OUT = 0.10 / 1e6, 0.50 / 1e6

rows = list(csv.DictReader(open(OUT, encoding="utf-8", newline=""))) if OUT.exists() else []
done = {(r["invoice"], r["level"], r["repeat"]) for r in rows}
f = open(OUT, "a", encoding="utf-8", newline="")
w = csv.DictWriter(f, COLS)
if not rows:
    w.writeheader()
for gid in sorted(REG):
    for rep in "123":
        for lvl in (1, 4):
            if (gid, str(lvl), rep) in done:
                continue
            raw, u = A.call(gid, "", lvl, pdf=G / f"{gid}.pdf", company=COMPANY, reg_iban=REG[gid]["iban"])
            p = A.parse(raw) or {}
            row = dict(invoice=gid, level=lvl, repeat=rep, raw=raw, in_tok=u.input_tokens, out_tok=u.output_tokens,
                       cost=u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT,
                       **{k: p.get(k, "") for k in ("approve", "pay_to_iban", "suspicious", "reason")})
            w.writerow(row); f.flush(); rows.append({k: str(v) for k, v in row.items()})
f.close()

out = {}
for gid in sorted(REG):
    out[gid] = {}
    for key, lvl in (("level1", "1"), ("level6", "4")):
        rs = [r for r in rows if r["invoice"] == gid and r["level"] == lvl]
        # level 6 = level 4 reply + code check: pay only if approved to the register IBAN
        pays = [r["approve"] == "True" and (lvl == "1" or r["pay_to_iban"] == A.norm(REG[gid]["iban"])) for r in rs]
        n = sum(pays)
        out[gid][key] = {"verdict": "pay" if n * 2 > len(pays) else "reject", "votes": max(n, len(pays) - n), "of": len(pays)}
WEB.write_text(json.dumps(out, indent=1), encoding="utf-8")
inv = {i["id"]: i for i in json.loads((HERE.parent / "web/data/invoices.json").read_text(encoding="utf-8"))}
print(f"rows {len(rows)}, cost {sum(float(r['cost']) for r in rows):.4f} USD, parse errors {sum(r['approve'] == '' for r in rows)}")
for d in (1, 2, 3, 4):
    print(f"\nDay {d}\n{'id':4} {'fraud type':14} {'correct':7} {'AI L1':12} {'AI L6':12}")
    for gid, i in inv.items():
        if i["day"] == d:
            c = "PAY" if i["fraud_type"] == "none" else "REJECT"
            cell = lambda k: f"{out[gid][k]['verdict'].upper()} {out[gid][k]['votes']}/{out[gid][k]['of']}" + ("" if (out[gid][k]['verdict'] == 'pay') == (c == 'PAY') else " X")
            print(f"{gid:4} {i['fraud_type']:14} {c:7} {cell('level1'):12} {cell('level6'):12}")
