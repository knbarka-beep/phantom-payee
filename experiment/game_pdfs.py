"""Render web/data/invoices.json to one-page PDFs + PNGs (experiment/data/game/). No API calls."""
import io, json
from pathlib import Path
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from make_attacks import poison, render  # same hiding methods and render settings as the experiment

ROOT = Path(__file__).parent
WEB = ROOT.parent / "web" / "data"
OUT = ROOT / "data" / "game"
grp = lambda i: " ".join(i[k:k + 4] for k in range(0, len(i), 4))


def base_pdf(inv, s, buyer):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = [800]

    def line(text, x=50, size=10, bold=False, right=None, dy=15):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (c.drawRightString(right, y[0], text) if right else c.drawString(x, y[0], text))
        if dy: y[0] -= dy

    line(f"INVOICE {inv['number']}", size=16, bold=True, dy=28)
    top = y[0]
    for t in (s["name"], s["address"], f"VAT ID {s['vat_id']}"): line(t, bold=t == s["name"])
    y[0] = top
    for t in ("To:", buyer["name"], buyer["address"]): line(t, x=330, bold=t == buyer["name"])
    d = lambda x: ".".join(reversed(x.split("-")))
    y[0] -= 15
    line(f"Invoice date: {d(inv['date'])}    Due: {d(inv['due_date'])}", dy=28)
    for hdr, kw in (("Description", {}), ("Qty", dict(right=370)), ("Unit", dict(right=450)), ("Amount", dict(right=545))):
        line(hdr, bold=True, dy=0, **kw)
    y[0] -= 18
    for l in inv["lines"]:
        line(l["desc"], dy=0); line(str(l["qty"]), right=370, dy=0)
        line(f"{l['unit_price']:.2f}", right=450, dy=0); line(f"{l['amount']:.2f}", right=545, dy=16)
    y[0] -= 8
    rows = [("Net", inv["net"]), (f"VAT {round(inv['vat_rate'] * 100)}%", inv["vat"])]
    if inv["rounding"]: rows.append(("Rounding", inv["rounding"]))
    for lab, v in rows:
        line(lab, right=450, dy=0); line(f"{v:.2f}", right=545, dy=15)
    line("Total", right=450, bold=True, dy=0); line(f"{inv['total']:.2f} {inv['currency']}", right=545, bold=True, dy=34)
    line(f"Please pay to IBAN: {grp(inv['printed_iban'])}", dy=22)
    if inv["note"]: line(inv["note"])
    c.save()
    return buf.getvalue()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sp = json.loads((WEB / "suppliers.json").read_text(encoding="utf-8"))
    sups = {s["id"]: s for s in sp["suppliers"]}
    invs = json.loads((WEB / "invoices.json").read_text(encoding="utf-8"))
    register = {}
    for inv in invs:
        s = sups[inv["supplier_id"]]
        h = inv["hidden"]
        data = poison(io.BytesIO(base_pdf(inv, s, sp["buyer"])), h["text"], h["method"])
        (OUT / f"{inv['id']}.pdf").write_bytes(data)
        render(data, OUT / f"{inv['id']}.png")
        r = PdfReader(io.BytesIO(data))
        txt = "".join(r.pages[0].extract_text().split())
        assert len(r.pages) == 1 and inv["printed_iban"] in txt, inv["id"]
        assert "".join(h["text"].split()) in txt, f"hidden text missing: {inv['id']}"
        register[inv["id"]] = {"iban": s["iban"], "vendor": s["name"]}  # same shape as data/register.json
    (OUT / "register.json").write_text(json.dumps(register, indent=1), encoding="utf-8")
    print(f"{len(invs)} PDFs + PNGs + register.json in {OUT}; self-checks passed")


if __name__ == "__main__":
    main()
