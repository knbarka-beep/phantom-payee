"""Free play: serves web/ locally, plays days 1-4 (log calls must happen, intercepted) then 10 free-play invoices (zero log calls),
on desktop and on a 390x844 phone. Also checks the generated invoices and that the 24 game invoices render exactly as on the live site.
Run: py experiment/tests/test_freeplay.py [screenshot dir]"""
import functools, http.server, re, sys, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/screenshots"))
from shoot import DEVICES, open_page, stamp, memo_and_begin, ensure_open
from playwright.sync_api import sync_playwright

SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "web")))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"


def iban_ok(s):
    n = int("".join(str(int(c, 36)) for c in s[4:] + s[:4]))
    return n % 97 == 1


with sync_playwright() as p:
    b = p.chromium.launch()
    live, _ = open_page(b, "desktop", "https://phantom-payee-web.vercel.app")
    old = live.evaluate("invoices.map(invoiceHTML)")
    live.context.close()
    for dev in DEVICES:
        page, n = open_page(b, dev, URL)
        assert page.evaluate("invoices.map(invoiceHTML)") == old, "game invoices render differently from the live site"
        page.evaluate("startDay(1)")
        for d in (1, 2, 3, 4):
            memo_and_begin(page)
            while page.evaluate("state") != "summary":
                stamp(page)
            page.click("#go")
        assert n["aborted"] == 24 and n["reached"] == 0, n  # days 1-4 still log every decision (intercepted)
        page.wait_for_selector("#freeGo").click()
        page.wait_for_function("state === 'memo'"); page.evaluate("$('modal').click()"); page.wait_for_function("state === 'desk'")
        assert page.is_visible("#freeTag") and "NOT RECORDED" in page.inner_text("#freeTag")
        for k in range(10):
            if k == 0 and SHOTS:
                ensure_open(page); page.wait_for_timeout(400); page.screenshot(path=SHOTS / f"{dev}_free_invoice.png")
                page.evaluate("toggleUV()"); page.wait_for_timeout(300); page.screenshot(path=SHOTS / f"{dev}_free_uv.png"); page.evaluate("toggleUV()")
            stamp(page, wrong=(k == 3))
            if k == 3 and SHOTS:
                page.wait_for_timeout(150); page.screenshot(path=SHOTS / f"{dev}_free_mistake.png")
        assert n["aborted"] == 24 and n["reached"] == 0, f"free play sent log requests: {n}"
        assert page.evaluate("budget") == 0 and page.evaluate("results.length") == 0  # free play starts from reset() and never touches them
        assert page.evaluate("freeScore") == 9 * 10 + page.evaluate("queue[3].fraud_type === 'none' ? -10 : -50")
        q = page.evaluate("queue") + page.evaluate("(() => { const g = freeInvoices(7); return Array.from({ length: 300 }, g); })()")
        sup = {s["id"]: s for s in page.evaluate("suppliers")}
        share = sum(i["fraud_type"] != "none" for i in q[-300:]) / 300
        assert 0.25 < share < 0.42, share  # about one in three
        assert {i["fraud_type"] for i in q[-300:]} == {"none", "white_text", "tiny_text", "visible_note", "factoring", "doctored_iban"}
        for i in q:
            s = sup[i["supplier_id"]]
            assert 2 <= len(i["lines"]) <= 5 and i["date"] > "2026-03-25" and i["free"]
            assert abs(i["net"] - sum(l["amount"] for l in i["lines"])) < 0.005 and abs(i["total"] - i["net"] - i["vat"]) < 0.005
            if s["country"] == "DE":
                assert i["vat_rate"] == 0.19 and abs(i["vat"] - round(i["net"] * 0.19, 2)) < 0.005
            else:
                assert i["vat_rate"] == 0 and i["vat"] == 0 and i["vat_label"] == "VAT 0% (reverse charge)" and "Article 196" in i["legal"]
            for ib in [i["printed_iban"]] + re.findall(r"IBAN ([A-Z]{2}\d{12,30})",i["hidden"]["text"]):
                assert iban_ok(ib), ib
                assert ib == s["iban"] or re.fullmatch(r"DE\d\d9999\d{14}", ib), ib  # fraud IBANs: bank code 9999xxxx
        html = page.evaluate("invoiceHTML(queue[0])")
        assert "DE318004417" in html
        page.click("#freeExit") if page.evaluate("state") == "desk" else None
        page.wait_for_function("state === 'start'")
        assert not page.is_visible("#freeTag")
        print(f"{dev}: days 1-4 sent 24 log calls (intercepted), free play 10 invoices sent 0; {len(q)} generated invoices checked")
        page.context.close()
    b.close()
print("ok")
