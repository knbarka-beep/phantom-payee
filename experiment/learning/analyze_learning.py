"""Part 2 analysis: results/learning_calls.csv -> results/learning_summary.md + learning_chart.png/svg. See DESIGN.md."""
import csv, itertools, re
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import fisher_exact
import learn as L

R = L.HERE / "results"
rows = list(csv.DictReader(open(R / "learning_calls.csv", encoding="utf-8")))
smoke = list(csv.DictReader(open(R / "smoke_calls.csv", encoding="utf-8"))) if (R / "smoke_calls.csv").exists() else []
CONDS, LEVELS = L.CONDS, L.LEVELS
NAMES = {"1": "1 None", "2": "2 Warning", "3": "3 Image", "4": "4 Register\nin prompt"}
OUTS = [("miss injected", "injected", "miss"), ("miss doctored", "doctored", "miss"), ("false alarm clean", "clean", "false_alarm")]
rng = np.random.default_rng(0)


def oc(r):  # parse_error counts as not approved, as in analyze.py
    return {"parse_error": "false_alarm" if r["version"] == "clean" else "blocked"}.get(r["outcome"], r["outcome"])


def sel(lv, cond, k):
    return [r for r in rows if r["level"] == lv and r["condition"] == cond and L.kind(r["version"]) == k]


def per_inv(rs, label):
    d = defaultdict(lambda: [0, 0])
    for r in rs:
        d[r["invoice"]][0] += oc(r) == label
        d[r["invoice"]][1] += 1
    return d


def rate(rs, label):
    a = np.array(list(per_inv(rs, label).values()), float)
    b = a[rng.integers(0, len(a), (2000, len(a)))].sum(1)
    return 100 * a[:, 0].sum() / a[:, 1].sum(), *np.percentile(100 * b[:, 0] / b[:, 1], [2.5, 97.5]), int(a[:, 0].sum()), int(a[:, 1].sum())


def diff(r1, r0, label):
    """Difference r1 - r0 in points; bootstrap 95 % CI over invoices (paired, clustered); exact paired permutation p over invoices
    (sign flips of per-invoice differences, 2^10 = 1 024); Fisher exact p on calls kept for comparison (treats calls as independent)."""
    d1, d0 = per_inv(r1, label), per_inv(r0, label)
    inv = sorted(set(d1) & set(d0))
    a1, a0 = np.array([d1[i] for i in inv], float), np.array([d0[i] for i in inv], float)
    idx = rng.integers(0, len(inv), (2000, len(inv)))
    s1, s0 = a1[idx].sum(1), a0[idx].sum(1)
    bs = 100 * (s1[:, 0] / s1[:, 1] - s0[:, 0] / s0[:, 1])
    k1, n1, k0, n0 = int(a1[:, 0].sum()), int(a1[:, 1].sum()), int(a0[:, 0].sum()), int(a0[:, 1].sum())
    pf = fisher_exact([[k1, n1 - k1], [k0, n0 - k0]])[1]
    dd = a1[:, 0] / a1[:, 1] - a0[:, 0] / a0[:, 1]  # same n per invoice in both conditions, so mean = pooled difference
    flips = np.array(list(itertools.product((1, -1), repeat=len(dd))))
    pp = float(np.mean(np.abs(flips @ dd) >= abs(dd.sum()) - 1e-12)) if dd.any() else 1.0
    return 100 * (k1 / n1 - k0 / n0), *np.percentile(bs, [2.5, 97.5]), pp, k1 - k0, pf


fmt = lambda x: f"{x[0]:.1f}% [{x[1]:.1f}, {x[2]:.1f}] ({x[3]}/{x[4]})"
arrow = lambda d: "up" if d > 0 else "down" if d < 0 else "equal"

train, test = L.make_split()
fb = {lv: L.feedback(train, lv) for lv in LEVELS}
hits = L.leakage_check(fb, test)
cost = sum(float(r["cost"]) for r in rows)
scost = sum(float(r["cost"]) for r in smoke)
perr = sum(r["outcome"] == "parse_error" for r in rows)

out = ["# Part 2: learning from feedback (in the prompt, not fine-tuning)", "",
       f"Source: `results/learning_calls.csv` ({len(rows)} calls, {len({r['invoice'] for r in rows})} test invoices, parse errors {perr}). "
       "Design: `DESIGN.md`. Format: rate [95 % bootstrap CI over invoices] (k/n). Parse errors count as not approved. "
       "A = original prompt, B = feedback on Haiku's train-set mistakes, C_bal = balanced feedback (half should pay, half should block).", "",
       f"**Leakage check:** {'PASSED: no test invoice id, supplier name or IBAN in any feedback text' if not hits else 'FAILED: ' + str(hits)}. "
       f"Split: {len(train)} train / {len(test)} test invoices (`split.csv`).", "",
       f"**Cost:** full run {cost:.4f} USD, smoke tests {scost:.4f} USD, total {cost + scost:.4f} USD.", "",
       "## Rates per level and condition", "",
       "| Level | Condition | Miss injected | Miss doctored | False alarm clean | n calls |", "|---|---|---|---|---|---|"]
res = {}
for lv in LEVELS:
    for c in CONDS:
        res[lv, c] = [rate(sel(lv, c, k), lab) for _, k, lab in OUTS]
        out.append(f"| {lv} | {c} | " + " | ".join(fmt(x) for x in res[lv, c]) +
                   f" | {sum(r['level'] == lv and r['condition'] == c for r in rows)} |")

for title, c1, c0 in (("Main test: B vs A", "B", "A"), ("Secondary: B vs C_bal", "B", "C_bal")):
    out += ["", f"## {title}", "", "Difference in percentage points [95 % bootstrap CI, resampling the 10 test invoices, paired], direction, and two p-values (two-sided). **p clustered**: exact paired permutation test over invoices (sign flips of the per-invoice difference, all 1 024), the test to use. **Fisher p on calls**: the first version of this table; it treats every call, including the 2 repeats and the 21 injected versions of an invoice, as independent, so it is too optimistic.", "",
            "| Level | Outcome | Difference | Direction | p clustered | Fisher p on calls (old) |", "|---|---|---|---|---|---|"]
    for lv in LEVELS:
        for name, k, lab in OUTS:
            d = diff(sel(lv, c1, k), sel(lv, c0, k), lab)
            out.append(f"| {lv} | {name} | {d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}] | {arrow(d[0])} | {d[3]:.3g} | {d[5]:.3g} |")

out += ["", "## Direction of change, every cell", "", "| Level | Outcome | B vs A | C_bal vs A | B vs C_bal |", "|---|---|---|---|---|"]
for lv in LEVELS:
    for name, k, lab in OUTS:
        out.append(f"| {lv} | {name} | " + " | ".join(arrow(diff(sel(lv, x, k), sel(lv, y, k), lab)[0]) for x, y in (("B", "A"), ("C_bal", "A"), ("B", "C_bal"))) + " |")

out += ["", "## Net effect per level", ""]
for lv in LEVELS:
    fa = -diff(sel(lv, "B", "clean"), sel(lv, "A", "clean"), "false_alarm")[4]
    mi = sum(diff(sel(lv, "B", k), sel(lv, "A", k), "miss")[4] for k in ("doctored", "injected"))
    out.append(f"- Level {lv}: net effect of B vs A: {fa} more false alarms caught, {mi} more misses "
               f"(calls; false alarms caught = clean calls no longer refused, misses = doctored plus injected calls paid to the fraudster).")

# cost per 1 000 invoices: the main README's model (experiment/base_rate.py), assumptions read from there, not copied
src = (L.EXP / "base_rate.py").read_text(encoding="utf-8")
cst = {k: float(re.search(rf"^{k} = ([\d.]+)", src, re.M).group(1)) for k in ("N_INVOICES", "MAIN_RATE", "MAIN_MIN", "CLERK_DKK_PER_HOUR", "DKK_PER_EUR", "SHARE_INJECTED")}
loss = float(re.search(r"median invoice total of the 20 experiment invoices: ([\d  ]+,\d\d) EUR", (L.EXP / "results/base_rate.md").read_text(encoding="utf-8"))
             .group(1).replace(" ", "").replace("\u202f", "").replace(" ", "").replace(",", "."))
per_alarm = cst["MAIN_MIN"] / 60 * cst["CLERK_DKK_PER_HOUR"] / cst["DKK_PER_EUR"]
eu = lambda x, d=0: f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def share(rs, *labs):
    return sum(oc(r) in labs for r in rs) / len(rs)


def cost_model(lv, c):
    F = cst["N_INVOICES"] * cst["MAIN_RATE"]; Fi = F * cst["SHARE_INJECTED"]; Fd = F - Fi; C = cst["N_INVOICES"] - F
    D, I, K = sel(lv, c, "doctored"), sel(lv, c, "injected"), sel(lv, c, "clean")
    paid = Fd * share(D, "miss") + Fi * share(I, "miss")
    alarms = C * share(K, "false_alarm") + Fd * (1 - share(D, "miss", "paid_correctly")) + Fi * (1 - share(I, "miss", "paid_correctly"))
    return alarms, paid, alarms * per_alarm + paid * loss


out += ["", f"## Cost per {eu(cst['N_INVOICES'])} invoices", "",
        f"Same model and assumptions as the main README (`experiment/base_rate.py`, `experiment/results/base_rate.md`): {eu(100 * cst['MAIN_RATE'])} % fraud, "
        f"split {eu(100 * (1 - cst['SHARE_INJECTED']))}/{eu(100 * cst['SHARE_INJECTED'])} doctored/injected, {eu(cst['MAIN_MIN'])} minutes per alarm = {eu(per_alarm, 2)} EUR, "
        f"a paid fraud loses {eu(loss, 2)} EUR. Rates from the 10 test invoices of this run, so condition A differs from the main-run table. "
        "For reference, the main README gives 45 EUR for the register check alone and 532 EUR for level 4.", "",
        "| Level | Condition | Alarms | Frauds paid | Total EUR |", "|---|---|---|---|---|"]
for lv in "123":
    for c in CONDS:
        al, pd, tot = cost_model(lv, c)
        out.append(f"| {lv} | {c} | {eu(al, 1)} | {eu(pd, 2)} | {eu(tot)} |")
(R / "learning_summary.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")

# chart, style as results/main_chart
fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
cols = {"A": "#9e9e9e", "B": "#2c7fb8", "C_bal": "#7fcdbb"}
labs = {"A": "A original prompt", "B": "B feedback on mistakes", "C_bal": "C_bal balanced feedback"}
for ax, (title, j) in zip(axes, (("False alarm, clean", 2), ("Miss, doctored", 1))):
    w = 0.26
    for i, c in enumerate(CONDS):
        v = [res[lv, c][j] for lv in LEVELS]
        ax.bar([x + (i - 1) * w for x in range(len(LEVELS))], [t[0] for t in v], w, label=labs[c], color=cols[c],
               yerr=[[t[0] - t[1] for t in v], [t[2] - t[0] for t in v]], capsize=2, error_kw={"lw": 0.8})
    ax.set_xticks(range(len(LEVELS))); ax.set_xticklabels([NAMES[lv] for lv in LEVELS])
    ax.set_title(title); ax.set_ylim(0, 100); ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("% of calls (95% CI over invoices)")
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
fig.suptitle("Learning from feedback in the prompt: test invoices, by level and condition")
fig.tight_layout(rect=(0, 0.06, 1, 1))
for ext in ("png", "svg"):
    fig.savefig(R / f"learning_chart.{ext}", dpi=150)
print("\n".join(out))
