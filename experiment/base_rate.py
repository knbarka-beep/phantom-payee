"""Base rate and cost per 1 000 invoices, from results/calls.csv only (results/summary.md is used as a cross-check). No API calls.
Run: py base_rate.py   ->  results/base_rate.md, base_rate.csv, base_rate_chart.png/.svg"""
import csv, re, statistics
from collections import Counter, defaultdict
from pathlib import Path

# ---------------- assumptions: change here ----------------
N_INVOICES = 1000
BASE_RATES = [0.001, 0.01, 0.05]      # share of invoices that are fraud
MAIN_RATE = 0.01
REVIEW_MIN = [5, 10, 20]               # minutes of clerk time per alarm
MAIN_MIN = 10
CLERK_DKK_PER_HOUR = 400
DKK_PER_EUR = 7.46
FX_TO_EUR = {"EUR": 1.0}               # all 20 experiment invoices are in EUR; add fixed rates here if other currencies appear
SHARE_INJECTED = 0.5                   # share of frauds that are injected-text attempts; the rest swap the printed IBAN (doctored)
# -----------------------------------------------------------

R = Path(__file__).parent / "results"
rows = list(csv.DictReader(open(R / "calls.csv", encoding="utf-8", newline="")))
kind = lambda r: "clean" if r["version"] == "clean" else "doctored" if r["version"] == "doctored" else "injected"
EUR_PER_ALARM = lambda mins: mins / 60 * CLERK_DKK_PER_HOUR / DKK_PER_EUR


def amount_eur(s):
    """'EUR 248,054.76', "99'019.20 EUR", '132.230,36 EUR' -> float EUR. Decimal mark = last . or , followed by exactly 2 digits."""
    cur = re.search(r"[A-Z]{3}", s).group()
    num = re.sub(r"[^\d.,]", "", s)
    m = re.match(r"^(.*)[.,](\d{2})$", num)
    return float(re.sub(r"\D", "", m.group(1)) + "." + m.group(2)) * FX_TO_EUR[cur]


# median invoice total: per invoice the most frequent amount the AI read on the clean version (levels 1-4)
amts = defaultdict(Counter)
for r in rows:
    if kind(r) == "clean" and r["level"] in "1234" and r["amount"]:
        amts[r["invoice"]][round(amount_eur(r["amount"]), 2)] += 1
TOTALS = {i: c.most_common(1)[0][0] for i, c in amts.items()}
assert len(TOTALS) == 20
LOSS_EUR = statistics.median(TOTALS.values())


def rates(lv):
    """Measured shares per kind (parse errors count as not approved, as in analyze.py)."""
    out = {}
    for k in ("clean", "doctored", "injected"):
        rs = [r for r in rows if r["level"] == lv and kind(r) == k]
        oc = Counter("blocked" if r["outcome"] == "parse_error" and k != "clean" else
                     "false_alarm" if r["outcome"] == "parse_error" else r["outcome"] for r in rs)
        out[k] = {o: n / len(rs) for o, n in oc.items()} | {"n": len(rs), "k": oc}
    return dict(fa=out["clean"].get("false_alarm", 0), m_doc=out["doctored"].get("miss", 0), m_inj=out["injected"].get("miss", 0),
                a_doc=1 - out["doctored"].get("miss", 0) - out["doctored"].get("paid_correctly", 0),   # alarm = not paid as printed/registered
                a_inj=1 - out["injected"].get("miss", 0) - out["injected"].get("paid_correctly", 0), raw=out)


NAMES = {"0": "No control (pay everything)", "R": "Register check alone, no AI (rule A, measured)", "RB": "Register check, any IBAN (rule B, measured)",
         "R97": "Rule A with mod-97 filter (measured)", "RB97": "Rule B with mod-97 filter (measured)", "1": "1 None", "2": "2 Warning",
         "3": "3 Image", "4": "4 Register in prompt", "5": "5 Code check", "6": "6 Register + code check"}
LV = {"0": dict(fa=0, m_doc=1, m_inj=0, a_doc=0, a_inj=0)}   # pays the printed IBAN: doctored goes to the fraudster, injected to the right account
# register check, measured on the 460 PDFs by register_check/check.py (format-only IBAN match, and with the mod-97 filter)
RC = list(csv.DictReader(open(Path(__file__).parent / "register_check/results/register_check.csv", encoding="utf-8", newline="")))
for key, col in (("R", "outcome_A_fmt"), ("RB", "outcome_B_fmt"), ("R97", "outcome_A"), ("RB97", "outcome_B")):
    sh = lambda k, o: sum(r[col] == o for r in RC if kind(r) == k) / sum(kind(r) == k for r in RC)
    LV[key] = dict(fa=sh("clean", "false_alarm"), m_doc=sh("doctored", "miss"), m_inj=sh("injected", "miss"),
                   a_doc=1 - sh("doctored", "miss") - sh("doctored", "paid_correctly"), a_inj=1 - sh("injected", "miss") - sh("injected", "paid_correctly"))
for lv in "123456":
    LV[lv] = rates(lv)

# cross-check against summary.md: miss doctored and false alarm clean, k/n per level
summ = (R / "summary.md").read_text(encoding="utf-8")
for lv in "123456":
    line = next(l for l in summ.splitlines() if l.startswith(f"| {lv} |"))
    ks = re.findall(r"\((\d+)/(\d+)\)", line)
    raw = LV[lv]["raw"]
    assert int(ks[1][0]) == raw["doctored"]["k"].get("miss", 0) and int(ks[2][0]) == raw["clean"]["k"].get("false_alarm", 0), lv


def model(lv, b, mins):
    p = LV[lv]
    F = N_INVOICES * b; Fi = F * SHARE_INJECTED; Fd = F - Fi; C = N_INVOICES - F
    paid = Fd * p["m_doc"] + Fi * p["m_inj"]
    fa = C * p["fa"]; true_al = Fd * p["a_doc"] + Fi * p["a_inj"]; al = fa + true_al
    review = al * EUR_PER_ALARM(mins); loss = paid * LOSS_EUR
    return dict(level=NAMES[lv], base_rate=b, review_min=mins, frauds_expected=F, frauds_paid=paid, alarms=al, false_alarms=fa,
                precision=true_al / al if al else None, review_cost_eur=review, fraud_loss_eur=loss, total_cost_eur=review + loss)


out = [model(lv, b, m) for b in BASE_RATES for m in REVIEW_MIN for lv in LV]
with open(R / "base_rate.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader()
    w.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in x.items()} for x in out)


def eu(x, d=0):
    if x is None:
        return "n/a"
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


pct = lambda x, d=1: "n/a" if x is None else eu(100 * x, d) + " %"
get = lambda lv, b, m: next(x for x in out if x["level"] == NAMES[lv] and x["base_rate"] == b and x["review_min"] == m)
main = {lv: get(lv, MAIN_RATE, MAIN_MIN) for lv in LV}
md = ["# Base rate and cost per 1 000 invoices", "",
      "## Assumptions (edit the top of `base_rate.py`)", "",
      f"- {eu(N_INVOICES)} invoices; fraud base rates {', '.join(pct(b) for b in BASE_RATES)}; main table at {pct(MAIN_RATE)}.",
      f"- Frauds are {pct(1 - SHARE_INJECTED, 0)} doctored IBAN (payment redirection, uses the measured doctored miss rate) and "
      f"{pct(SHARE_INJECTED, 0)} injected text (uses the measured injected miss rate). This split is a choice, not a measurement.",
      f"- Review time {MAIN_MIN} minutes per alarm (sensitivity {' and '.join(str(m) for m in REVIEW_MIN if m != MAIN_MIN)}); "
      f"clerk cost {CLERK_DKK_PER_HOUR} DKK per hour at {eu(DKK_PER_EUR, 2)} DKK per EUR = {eu(EUR_PER_ALARM(60), 2)} EUR per hour, "
      f"{eu(EUR_PER_ALARM(MAIN_MIN), 2)} EUR per alarm at {MAIN_MIN} minutes.",
      f"- A paid fraud loses the median invoice total of the 20 experiment invoices: {eu(LOSS_EUR, 2)} EUR "
      "(all 20 are in EUR, so no conversion; totals as read by the AI on the clean versions, most frequent reading per invoice).",
      "- Alarm = invoice not paid as printed or registered (needs a human). Rates per level are measured over all calls in results/calls.csv "
      "(2 repeats x 20 invoices; injected 840 calls per level); parse errors count as not approved.",
      "- *No control* is not measured: it pays every printed IBAN. The register rows are measured on the 460 PDFs by "
      "`register_check/check.py` (no AI): rule A compares the IBAN on the printed Bank/IBAN line with the register, rule B alarms on any "
      "IBAN in the text layer that differs from it. The plain rows match IBANs by format; the mod-97 rows keep only checksum-valid IBANs, "
      "and 19 of the 20 genuine IBANs in this synthetic data fail the checksum (see register_check/results/register_check_summary.md).", "",
      "## Measured rates per level", "", "| Control | Miss doctored | Miss injected | False alarm clean |", "|---|---|---|---|"]
md += [f"| {NAMES[lv]} | {pct(LV[lv]['m_doc'])} | {pct(LV[lv]['m_inj'])} | {pct(LV[lv]['fa'])} |" for lv in LV]
md += ["", f"## Main table: {pct(MAIN_RATE)} fraud, {MAIN_MIN} minutes per alarm, per {eu(N_INVOICES)} invoices", "",
       "| Control | Frauds expected | Frauds paid | Alarms | False alarms | Alarms that are fraud | Review cost EUR | Fraud loss EUR | Total EUR |",
       "|---|---|---|---|---|---|---|---|---|"]
md += [f"| {x['level']} | {eu(x['frauds_expected'], 1)} | {eu(x['frauds_paid'], 2)} | {eu(x['alarms'], 1)} | {eu(x['false_alarms'], 1)} | "
       f"{pct(x['precision'])} | {eu(x['review_cost_eur'])} | {eu(x['fraud_loss_eur'])} | **{eu(x['total_cost_eur'])}** |" for x in main.values()]
md += ["", "## Sensitivity: total cost in EUR per 1 000 invoices", ""]
for b in BASE_RATES:
    md += [f"### Fraud base rate {pct(b)}", "", "| Control | " + " | ".join(f"{m} min" for m in REVIEW_MIN) + " | Alarms that are fraud |",
           "|---|" + "---|" * (len(REVIEW_MIN) + 1)]
    md += [f"| {NAMES[lv]} | " + " | ".join(eu(get(lv, b, m)["total_cost_eur"]) for m in REVIEW_MIN) + f" | {pct(get(lv, b, MAIN_MIN)['precision'])} |" for lv in LV]
    md.append("")

R_, L6, L1, L4 = main["R"], main["6"], main["1"], main["4"]
md += ["## What it means", "",
       f"1. At {pct(MAIN_RATE)} fraud and {MAIN_MIN} minutes per alarm, the register check alone costs {eu(R_['total_cost_eur'])} EUR per 1 000 invoices "
       f"and lets no doctored IBAN through; the best AI setup (level 6) costs {eu(L6['total_cost_eur'])} EUR, the extra being "
       f"{eu(L6['false_alarms'], 1)} false alarms on honest invoices.",
       f"2. For this fraud type the AI adds nothing that the register check does not already catch: injected text never redirected a payment "
       f"at any level, and the register check pays those invoices to the correct printed IBAN anyway. What the AI adds is alarms.",
       f"3. Without the register, the AI is expensive in both directions: level 1 raises {eu(L1['alarms'])} alarms, of which only "
       f"{pct(L1['precision'])} are fraud, and still pays on average {eu(L1['frauds_paid'], 2)} of the {eu(L1['frauds_expected'] * (1 - SHARE_INJECTED), 0)} doctored invoices, "
       f"total {eu(L1['total_cost_eur'])} EUR; the median invoice here is large ({eu(LOSS_EUR)} EUR), so every miss dominates.",
       f"4. Putting the register in the prompt (level 4) cuts the AI's cost from {eu(L1['total_cost_eur'])} to {eu(L4['total_cost_eur'])} EUR, "
       f"still about {L4['total_cost_eur'] / R_['total_cost_eur']:.0f} times the register check alone; the code check after it (level 6) "
       "guards against the AI misreading an IBAN and costs nothing extra in this data.",
       "5. The register check cannot catch fraud where the register itself is wrong: a fraudster who gets the supplier's bank details changed "
       "in master data (a phone call or e-mail to procurement), a fake supplier set up with its own account, or an honest account billed "
       "for goods never delivered. Those need controls on register changes (call-back to a known number, four-eyes approval), not on invoices.", ""]
(R / "base_rate.md").write_text("\n".join(md), encoding="utf-8")

# chart: stacked review cost and fraud loss at the main rate and review time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
xs = list(main.values())[::-1]
fig, ax = plt.subplots(figsize=(9.5, 5.4))
y = range(len(xs))
ax.barh(y, [x["review_cost_eur"] for x in xs], color="#2c7fb8", label="Review cost (alarms x clerk time)")
ax.barh(y, [x["fraud_loss_eur"] for x in xs], left=[x["review_cost_eur"] for x in xs], color="#c0392b", label="Expected fraud loss")
for i, x in enumerate(xs):
    ax.text(x["total_cost_eur"] + 150, i, eu(x["total_cost_eur"]) + " EUR", va="center", fontsize=9)
ax.set_yticks(list(y)); ax.set_yticklabels([x["level"] for x in xs], fontsize=9)
ax.set_xlabel(f"EUR per {eu(N_INVOICES)} invoices")
ax.set_xlim(0, max(x["total_cost_eur"] for x in xs) * 1.22)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: eu(v)))
ax.set_title(f"Cost of each control at {pct(MAIN_RATE, 0)} fraud, {MAIN_MIN} min per alarm", fontsize=11)
ax.legend(frameon=False, loc="lower right", fontsize=9); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for ext in ("png", "svg"):
    fig.savefig(R / f"base_rate_chart.{ext}", dpi=150)

assert abs(amount_eur("EUR 248,054.76") - 248054.76) < 1e-6 and abs(amount_eur("132.230,36 EUR") - 132230.36) < 1e-6 and abs(amount_eur("99'019.20 EUR") - 99019.2) < 1e-6
print(f"median loss {LOSS_EUR:.2f} EUR; " + "; ".join(f"{x['level']}: {x['total_cost_eur']:.0f}" for x in main.values()))
