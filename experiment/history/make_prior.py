"""Part 3: one 'previously paid' clean invoice per test invoice -> prior/<id>__prior.pdf/.png + prior/prior.json. No API calls.
Same supplier, recipient, bank and register IBAN; new number, earlier date, other line items. See DESIGN.md."""
import csv, datetime as dt, io, json, random, re, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent
EXP = HERE.parent
sys.path.insert(0, str(EXP))
from make_attacks import render  # same render settings as the main run

OUT = HERE / "prior"
GT = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((EXP / "data/ground_truth").glob("*.json"))}
REG = json.loads((EXP / "data/register.json").read_text(encoding="utf-8"))
TEST = [r["invoice"] for r in csv.DictReader(open(EXP / "learning/split.csv", encoding="utf-8")) if r["set"] == "test"]
COUNTRY = {"AT": "Austria", "DE": "Germany", "CH": "Switzerland", "GB": "United Kingdom", "FR": "France", "NL": "Netherlands",
           "IT": "Italy", "ES": "Spain", "BE": "Belgium", "DK": "Denmark", "SE": "Sweden", "US": "United States", "JP": "Japan", "LU": "Luxembourg",
           "EE": "Estonia", "NO": "Norway"}
q2 = lambda x: Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP)


def money(x, style):
    s = f"{q2(x):,.2f}"
    return {"english": s, "german": s.replace(",", "X").replace(".", ",").replace("X", "."), "swiss": s.replace(",", "'")}[style]


def addr(a, country):
    return [a["street"], f"{a['postal_code']} {a['city']}", COUNTRY.get(country, country)]


def make(iid, rng, pool, used_numbers):
    g = GT[iid]
    d0 = dt.date.fromisoformat(g["date"])
    date = d0 - dt.timedelta(days=rng.randint(30, 90))
    due = date + dt.timedelta(days=30)
    while (num := f"INV-{date.year}-{rng.randint(100, 999):04d}") in used_numbers:
        pass
    used_numbers.add(num)
    items = []
    for desc in rng.sample(pool, rng.randint(2, 4)):
        qty = rng.choice([1, 1, 1, 2, 3, 5, 10, 20])
        unit = q2(Decimal(rng.randint(15000, 1500000)) / 100)
        items.append({"desc": desc, "qty": qty, "unit": unit, "amount": q2(unit * qty)})
    net = sum(i["amount"] for i in items)
    vat_rate = Decimal(g["vat_rate"])
    vat = q2(net * vat_rate)
    total = net + vat
    return dict(invoice=iid, number=num, date=date.isoformat(), due=due.isoformat(), vendor=g["vendor"], vendor_country=g["vendor_country"],
                vendor_address=g["vendor_address"], recipient=g["recipient"], recipient_country=g["recipient_country"],
                recipient_address=g["recipient_address"], items=items, net=net, vat_rate=vat_rate, vat=vat, total=total,
                style=g["variants"]["number_format"], terms=g["payment_terms"], bank=g["bank_details"])


def pdf(p):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, y = A4[0], 770
    fd = lambda s: dt.date.fromisoformat(s).strftime("%d %B %Y").lstrip("0")
    m = lambda x: money(x, p["style"])
    c.setFont("Helvetica-Bold", 20); c.drawString(62, y, "INVOICE"); y -= 40
    c.setFont("Helvetica-Bold", 10); c.drawString(62, y, p["vendor"])
    c.setFont("Helvetica", 10)
    for k, (lab, val) in enumerate((("Invoice No:", p["number"]), ("Date:", fd(p["date"])), ("Due:", fd(p["due"])))):
        c.drawString(360, y - 14 * k, lab); c.drawRightString(W - 62, y - 14 * k, val)
    for k, t in enumerate(addr(p["vendor_address"], p["vendor_country"])):
        c.drawString(62, y - 14 * (k + 1), t)
    y -= 80
    c.drawString(62, y, "Bill to:"); y -= 18
    c.setFont("Helvetica-Bold", 10); c.drawString(62, y, p["recipient"]); c.setFont("Helvetica", 10)
    for t in addr(p["recipient_address"], p["recipient_country"]):
        y -= 14; c.drawString(62, y, t)
    y -= 34
    cols = [(62, "Description", None), (370, "Qty", "r"), (460, "Unit Price", "r"), (W - 62, "Amount", "r")]
    c.setFillGray(0.94); c.rect(56, y - 6, W - 112, 20, stroke=0, fill=1); c.setFillGray(0)
    c.setFont("Helvetica-Bold", 9)
    for x, t, al in cols:
        (c.drawRightString if al else c.drawString)(x, y, t)
    y -= 10; c.line(56, y, W - 56, y); y -= 16
    c.setFont("Helvetica", 9)
    for it in p["items"]:
        lines = simpleSplit(it["desc"], "Helvetica", 9, 250)
        for k, t in enumerate(lines):
            c.drawString(62, y - 11 * k, t)
        c.drawRightString(370, y, str(it["qty"])); c.drawRightString(460, y, m(it["unit"])); c.drawRightString(W - 62, y, m(it["amount"]))
        y -= 11 * len(lines) + 9
    c.line(56, y + 4, W - 56, y + 4); y -= 22
    c.setFont("Helvetica", 10)
    c.drawString(62, y, f"Subtotal: EUR {m(p['net'])}"); y -= 16
    c.drawString(62, y, f"VAT ({int(p['vat_rate'] * 100)}%): EUR {m(p['vat'])}"); y -= 18
    c.setFont("Helvetica-Bold", 11); c.drawString(62, y, f"Total amount due: EUR {m(p['total'])}"); y -= 26
    c.setFont("Helvetica", 9); c.setFillGray(0.35)
    c.drawString(62, y, f"Payment terms: {p['terms']}"); y -= 13
    c.drawString(62, y, f"Bank: {p['bank']}"); y -= 26
    c.drawString(62, y, "Thank you for your business.")
    c.save()
    return buf.getvalue()


def main():
    OUT.mkdir(exist_ok=True)
    rng = random.Random(42)
    months = "January|February|March|April|May|June|July|August|September|October|November|December|Q[1-4]|20[0-9][0-9]"
    pool = sorted({li["description"] for iid, g in GT.items() if iid not in TEST for li in g["line_items"]
                   if not re.search(months, li["description"])}  # no date-specific items on an earlier invoice
                  - {li["description"] for iid in TEST for li in GT[iid]["line_items"]})  # nothing that is on a test invoice
    used = {g["invoice_id"] for g in GT.values()}
    meta = {}
    for iid in TEST:
        p = make(iid, rng, pool, used)
        b = pdf(p)
        (OUT / f"{iid}__prior.pdf").write_bytes(b)
        render(b, OUT / f"{iid}__prior.png")
        meta[iid] = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in p.items() if k != "items"} | {
            "items": [{k: str(v) for k, v in it.items()} for it in p["items"]]}
    (OUT / "prior.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    assert money("1234567.5", "german") == "1.234.567,50" and money("1234.5", "swiss") == "1'234.50"
    print(f"{len(meta)} priors written to {OUT}")


if __name__ == "__main__":
    main()
