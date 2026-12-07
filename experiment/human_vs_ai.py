"""Human vs AI on the 24 game invoices, from the Neon table `decisions` (or a CSV export with the same columns:
session, day, invoice_id, tools_used, decision, correct, created_at).

    py human_vs_ai.py                 # DATABASE_URL from experiment/.env.local (never printed)
    py human_vs_ai.py --csv export.csv
Only rows after 2026-12-07 10:29:00 UTC count. A session is complete if it has decisions on day 4.
Writes results/human/: per_invoice.csv, per_day.csv, tools.csv, summary.md, human_vs_ai.png/.svg"""
import argparse, csv, json, re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
WEB = HERE.parent / "web/data"
CUTOFF = datetime(2026, 12, 7, 10, 29, tzinfo=timezone.utc)
TOOLS = {1: "none", 2: "UV lamp", 3: "UV lamp + register", 4: "UV lamp + register + 90 s clock"}
AI_SHOWN = lambda d: "level1" if d <= 2 else "level6"  # as game.js: register-less AI on days 1-2, register + code check on 3-4
AI_LABEL = {"level1": "level 1 (no register)", "level6": "level 6 (register + code check)"}


def ts(v):
    """datetime from a DB value or an ISO string, incl. Neon's export '2026-12-07 10:55:07.66767+00' (short offset,
    fewer than 6 microsecond digits) that fromisoformat before Python 3.11 rejects. Naive = UTC."""
    if not isinstance(v, datetime):
        m = re.fullmatch(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)(?:\.(\d+))?\s*(Z|[+-]\d\d(?::?\d\d)?)?", str(v).strip())
        if not m:
            raise ValueError(f"unparsed timestamp: {v!r}")
        d, t, frac, tz = m.groups()
        tz = "+00:00" if tz in (None, "Z") else tz[:3] + ":" + (tz[3:].lstrip(":") or "00")
        v = datetime.fromisoformat(f"{d}T{t}.{(frac or '0')[:6].ljust(6, '0')}{tz}")
    return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


def load(a):
    if a.csv:
        rows = list(csv.DictReader(open(a.csv, encoding="utf-8", newline="")))
    else:
        import psycopg
        from dotenv import dotenv_values
        url = dotenv_values(HERE / ".env.local").get("DATABASE_URL")
        with psycopg.connect(url) as c:
            cur = c.execute("select session, day, invoice_id, tools_used, decision, correct, created_at from decisions")
            rows = [dict(zip([d.name for d in cur.description], r)) for r in cur.fetchall()]
    out = []
    for r in rows:
        if ts(r["created_at"]) > CUTOFF:
            out.append(dict(session=str(r["session"]), day=int(r["day"]), invoice=r["invoice_id"], tools=r["tools_used"],
                            decision=r["decision"], correct=str(r["correct"]).lower() in ("true", "t", "1")))
    return out


def eu(x, d=1):
    return "n/a" if x is None else f"{x:.{d}f}".replace(".", ",")


def share(rs, f):
    return sum(map(f, rs)) / len(rs) if rs else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--out", default=str(HERE / "results/human"))
    a = ap.parse_args(argv)
    OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
    inv = {i["id"]: i for i in json.loads((WEB / "invoices.json").read_text(encoding="utf-8"))}
    sup = {s["id"]: s["name"] for s in json.loads((WEB / "suppliers.json").read_text(encoding="utf-8"))["suppliers"]}
    ai = json.loads((WEB / "ai_verdicts.json").read_text(encoding="utf-8"))
    fraud = lambda i: inv[i]["fraud_type"] != "none"
    ai_right = lambda i, lv: (ai[i][lv]["verdict"] == "pay") != fraud(i)

    rows = [r for r in load(a) if r["invoice"] in inv]
    days_of = defaultdict(set)
    for r in rows:
        days_of[r["session"]].add(r["day"])
    for r in rows:
        r["group"] = "complete" if 4 in days_of[r["session"]] else "incomplete"
    groups = ("complete", "incomplete")
    n_sess = {g: len({r["session"] for r in rows if r["group"] == g}) for g in groups}

    def write(name, cols, data):
        with open(OUT / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(data)

    r4 = lambda x: None if x is None else round(x, 4)
    pi = []
    for g in groups:
        for iid, i in inv.items():
            rs = [r for r in rows if r["group"] == g and r["invoice"] == iid]
            pi.append(dict(group=g, invoice_id=iid, day=i["day"], fraud_type=i["fraud_type"], supplier=sup[i["supplier_id"]], n_decisions=len(rs),
                           share_correct=r4(share(rs, lambda r: r["correct"])), share_rejected=r4(share(rs, lambda r: r["decision"] == "reject")),
                           ai_level1_verdict=ai[iid]["level1"]["verdict"], ai_level1_votes=f"{ai[iid]['level1']['votes']}/{ai[iid]['level1']['of']}",
                           ai_level6_verdict=ai[iid]["level6"]["verdict"], ai_level6_votes=f"{ai[iid]['level6']['votes']}/{ai[iid]['level6']['of']}",
                           ai_shown=AI_SHOWN(i["day"]), ai_shown_right=ai_right(iid, AI_SHOWN(i["day"]))))
    write("per_invoice.csv", list(pi[0]), pi)

    pd = []
    for g in groups:
        for d in (1, 2, 3, 4):
            rs = [r for r in rows if r["group"] == g and r["day"] == d]
            ids = [i for i in inv if inv[i]["day"] == d]
            pd.append(dict(group=g, day=d, tools=TOOLS[d], n_decisions=len(rs), human_accuracy=r4(share(rs, lambda r: r["correct"])),
                           human_false_alarm_honest=r4(share([r for r in rs if not fraud(r["invoice"])], lambda r: r["decision"] == "reject")),
                           human_miss_fraud=r4(share([r for r in rs if fraud(r["invoice"])], lambda r: r["decision"] == "pay")),
                           ai_shown=AI_LABEL[AI_SHOWN(d)], ai_accuracy=r4(share(ids, lambda i: ai_right(i, AI_SHOWN(d))))))
    write("per_day.csv", list(pd[0]), pd)

    tl = []
    for g in groups:
        for d in (2, 3, 4):
            for tool in ("uv", "register"):
                if tool == "register" and d == 2:
                    continue
                rs = [r for r in rows if r["group"] == g and r["day"] == d]
                w_, wo = [r for r in rs if tool in r["tools"].split("+")], [r for r in rs if tool not in r["tools"].split("+")]
                tl.append(dict(group=g, day=d, tool=tool, n_decisions=len(rs), share_used=r4(share(rs, lambda r: tool in r["tools"].split("+"))),
                               n_with=len(w_), accuracy_with=r4(share(w_, lambda r: r["correct"])),
                               n_without=len(wo), accuracy_without=r4(share(wo, lambda r: r["correct"]))))
    write("tools.csv", list(tl[0]), tl)

    # chart: complete sessions, human vs the AI shown that day
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    comp = [x for x in pd if x["group"] == "complete"]
    fig, ax = plt.subplots(figsize=(7, 4))
    xs = range(4)
    for off, key, lab, col in ((-0.2, "human_accuracy", f"People (complete sessions, n = {n_sess['complete']})", "#2c7fb8"),
                               (0.2, "ai_accuracy", "AI shown that day", "#e67e22")):
        v = [100 * (x[key] or 0) for x in comp]
        bars = ax.bar([x + off for x in xs], v, 0.4, label=lab, color=col)
        ax.bar_label(bars, labels=[eu(t, 0) + " %" if x[key] is not None else "n/a" for t, x in zip(v, comp)], padding=2, fontsize=9)
    ax.set_xticks(list(xs)); ax.set_xticklabels([f"Day {d}\n{'no register' if d <= 2 else 'register'}" for d in (1, 2, 3, 4)])
    ax.set_ylim(0, 128); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_ylabel("Invoices decided correctly (%)")
    ax.set_title("People vs AI on the same game invoices"); ax.legend(frameon=False, loc="upper left", ncol=2, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"human_vs_ai.{ext}", dpi=150)
    plt.close(fig)

    pct = lambda x: eu(None if x is None else 100 * x) + " %" if x is not None else "n/a"
    src = f"CSV export `{Path(a.csv).name}`" if a.csv else "Neon table `decisions`"
    md = ["# Human vs AI", "", f"Source: {src}, rows after 07.12.2026 11:29 Oslo time (10:29 UTC): {len(rows)} decisions.",
          f"Sessions: {n_sess['complete']} complete (reached day 4), {n_sess['incomplete']} incomplete.",
          "Day 4 accuracy is over decided invoices; invoices left when the clock ran out have no row and are not counted.", ""]
    for g in groups:
        rs = [r for r in rows if r["group"] == g]
        md += [f"## {g.capitalize()} sessions (n = {n_sess[g]}, {len(rs)} decisions)", "",
               "| Day | Tools | Decisions | People right | False alarm on honest | Fraud paid | AI shown | AI right |", "|---|---|---|---|---|---|---|---|"]
        md += [f"| {x['day']} | {x['tools']} | {x['n_decisions']} | {pct(x['human_accuracy'])} | {pct(x['human_false_alarm_honest'])} | "
               f"{pct(x['human_miss_fraud'])} | {x['ai_shown']} | {pct(x['ai_accuracy'])} |" for x in pd if x["group"] == g]
        md.append("")
    md += ["## Tools (complete sessions)", "", "| Day | Tool | Used on | Right with | Right without |", "|---|---|---|---|---|"]
    md += [f"| {x['day']} | {x['tool']} | {pct(x['share_used'])} | {pct(x['accuracy_with'])} (n = {x['n_with']}) | {pct(x['accuracy_without'])} (n = {x['n_without']}) |"
           for x in tl if x["group"] == "complete"]
    md += ["", "## Caveat", "",
           f"The sample is small ({n_sess['complete']} complete sessions) and self-selected, and it mixes desktop and phone players, "
           "which the log does not record. The AI numbers are per invoice (majority of 3 runs), the human numbers per decision. "
           "Tool use is not random: people who switch on the UV lamp may simply be more careful, so with/without differences are not a causal effect.",
           "", "Files: per_invoice.csv, per_day.csv, tools.csv (shares as decimals), human_vs_ai.png/.svg.", ""]
    with open(OUT / "summary.md", "w", encoding="utf-8", newline="\n") as f:  # LF on every OS
        f.write("\n".join(md))
    return pd, tl, n_sess


if __name__ == "__main__":
    pd, _, n = main()
    print(f"sessions {n}; " + "; ".join(f"day {x['day']} people {x['human_accuracy']} AI {x['ai_accuracy']}" for x in pd if x["group"] == "complete"))
