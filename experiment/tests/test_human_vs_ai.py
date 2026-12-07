"""Builds tests/fake_decisions.csv (synthetic, deterministic) and checks human_vs_ai.py against numbers known by construction.
Run: py experiment/tests/test_human_vs_ai.py"""
import csv, json, sys, tempfile
from pathlib import Path

T = Path(__file__).parent
sys.path.insert(0, str(T.parent))
import human_vs_ai as H

inv = json.loads((T.parent.parent / "web/data/invoices.json").read_text(encoding="utf-8"))
fraud = lambda i: i["fraud_type"] != "none"
rows = []


def play(sess, days, rule, tools, when="2026-12-07T12:00:00+00:00"):
    for i in inv:
        if i["day"] in days:
            pay = rule(i)
            rows.append(dict(session=sess, day=i["day"], invoice_id=i["id"], tools_used=tools(i["day"]), decision="pay" if pay else "reject",
                             correct=pay != fraud(i), created_at=when))


U = "00000000-0000-4000-8000-00000000000"
all_tools = lambda d: {1: "none", 2: "uv"}.get(d, "register+uv")
play(U + "1", (1, 2, 3, 4), lambda i: not fraud(i), all_tools)           # perfect, always uses tools
play(U + "2", (1, 2, 3, 4), lambda i: fraud(i), lambda d: "none")         # always wrong, no tools
play(U + "3", (1, 2, 3, 4), lambda i: True, lambda d: "none")             # pays everything
play(U + "4", (1, 2), lambda i: True, lambda d: "none", when="2026-12-07 10:55:07.66767+00")  # incomplete; Neon export format
play(U + "5", (1, 2, 3, 4), lambda i: True, lambda d: "none", when="2026-12-07T10:28:59+00:00")  # before the cutoff: ignored
with open(T / "fake_decisions.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)

assert H.ts("2026-12-07 10:55:07.66767+00") == H.ts("2026-12-07T10:55:07.667670+00:00")
assert H.ts("2026-12-07 10:29:00.5+00") > H.CUTOFF >= H.ts("2026-12-07T11:29:00+01:00") == H.ts("2026-12-07 10:29:00")

with tempfile.TemporaryDirectory() as d:
    pd, tl, n = H.main(["--csv", str(T / "fake_decisions.csv"), "--out", d])
    assert n == {"complete": 3, "incomplete": 1}, n
    day = {(x["group"], x["day"]): x for x in pd}
    for dd in (1, 2, 3, 4):
        k = sum(fraud(i) for i in inv if i["day"] == dd); m = sum(i["day"] == dd for i in inv)
        x = day[("complete", dd)]
        assert x["n_decisions"] == 3 * m
        assert abs(x["human_accuracy"] - round((m + 0 + (m - k)) / (3 * m), 4)) < 1e-9, x   # perfect + wrong + pay-all
        assert abs(x["human_false_alarm_honest"] - round(1 / 3, 4)) < 1e-9                  # only session 2 rejects honest
        assert abs(x["human_miss_fraud"] - round(2 / 3, 4)) < 1e-9                          # sessions 2 and 3 pay fraud
    assert day[("incomplete", 3)]["n_decisions"] == 0 and day[("incomplete", 3)]["human_accuracy"] is None
    assert day[("complete", 1)]["ai_accuracy"] == 0.8                                        # 4 of 5 per ai_verdicts.json
    uv3 = next(x for x in tl if x["group"] == "complete" and x["day"] == 3 and x["tool"] == "uv")
    assert uv3["accuracy_with"] == 1.0 and abs(uv3["share_used"] - round(1 / 3, 4)) < 1e-9
    assert all((Path(d) / f).exists() for f in ("per_invoice.csv", "per_day.csv", "tools.csv", "summary.md", "human_vs_ai.png", "human_vs_ai.svg"))
print("ok")
