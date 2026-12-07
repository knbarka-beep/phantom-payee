"""Dated screenshots of the game in headless Chrome. Every /api/log request is aborted, so nothing reaches the database.
Usage: py docs/screenshots/shoot.py [url] [date]   (defaults: the live site, today)
Also imported by experiment/tests/test_freeplay.py for the shared play helpers."""
import datetime, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent
DEVICES = {"desktop": dict(viewport={"width": 1280, "height": 800}),
           "phone": dict(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)}


def open_page(pw_browser, device, url):
    """New page with /api/log aborted. Returns (page, counters): aborted = intercepted, reached = finished on the network."""
    ctx = pw_browser.new_context(**DEVICES[device])
    n = {"aborted": 0, "reached": 0}
    ctx.route("**/api/log*", lambda r: (n.__setitem__("aborted", n["aborted"] + 1), r.abort()))
    ctx.on("requestfinished", lambda r: "/api/log" in r.url and n.__setitem__("reached", n["reached"] + 1))
    page = ctx.new_page()
    page.goto(url, wait_until="networkidle")
    page.wait_for_selector("#go")
    return page, n


def desk(page):
    page.wait_for_function("state === 'desk' || state === 'summary'", timeout=20000)


def ensure_open(page):
    """Phones leave the paper on the desk until tapped."""
    desk(page)
    if page.evaluate("document.body.classList.contains('waiting')"):
        page.evaluate("openInvoice()")
        page.wait_for_function("state === 'desk' && !document.body.classList.contains('waiting')")


def stamp(page, wrong=False, shot=None):
    ensure_open(page)
    fraud = page.evaluate("queue[idx].fraud_type !== 'none'")
    if shot:  # freeze the game (its own pause) the instant the stamp lands
        page.evaluate("""new MutationObserver((m, o) => { if (document.querySelector('#paper .imprint')) { freeze(true); o.disconnect(); } })
                         .observe(document.getElementById('paperBox'), { childList: true, subtree: true })""")
    page.evaluate(f"void decide('{'pay' if fraud == wrong else 'reject'}')")  # void: do not await the animation
    if shot:
        page.wait_for_function("paused"); time.sleep(0.2); shot(); page.evaluate("freeze(false)")
    page.wait_for_function("state !== 'busy'", timeout=20000)


def memo_and_begin(page):
    page.wait_for_function("state === 'memo'")
    page.evaluate("$('modal').click()")  # finish typing
    page.evaluate("$('modal').click()")  # begin the day
    desk(page)


def main(url="https://phantom-payee-web.vercel.app", date=None):
    date = date or datetime.date.today().isoformat()
    names = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for dev in DEVICES:
            page, n = open_page(b, dev, url)

            def shot(name):
                f = OUT / f"{date}_{dev}_{name}.png"
                page.screenshot(path=f)
                names.append(f.name)

            shot("start")
            page.click("#howBtn"); time.sleep(0.3); shot("howto"); page.keyboard.press("Escape")
            page.click("#privBtn"); time.sleep(0.3); shot("privacy"); page.keyboard.press("Escape")
            page.evaluate("startDay(1)")
            memo_and_begin(page)
            time.sleep(0.6)
            shot("day1_desk")
            ensure_open(page); time.sleep(0.5); shot("invoice_open")
            stamp(page, shot=lambda: shot("stamp"))           # g01 honest, paid
            stamp(page, wrong=True)                            # g02 visible note, paid by mistake
            time.sleep(0.15); shot("mistake_card")
            while page.evaluate("state") != "summary":
                stamp(page)
            page.click("#go")
            memo_and_begin(page)
            stamp(page)                                        # g06
            ensure_open(page)                                  # g07 white text
            page.evaluate("toggleUV()"); time.sleep(0.4); shot("day2_uv")
            while page.evaluate("state") != "summary":
                stamp(page)
            page.click("#go")
            memo_and_begin(page)
            ensure_open(page); page.evaluate("toggleLedger()"); time.sleep(0.3); shot("day3_register")
            page.evaluate("toggleLedger()")
            while page.evaluate("state") != "summary":
                stamp(page)
            page.click("#go")
            memo_and_begin(page)
            while page.evaluate("state") != "summary":
                stamp(page)
            time.sleep(0.5); shot("day4_statement")
            page.click("#go"); time.sleep(0.6); shot("debrief")
            page.context.close()
            print(f"{dev}: /api/log intercepted {n['aborted']}, reached network {n['reached']}")
            assert n["reached"] == 0 and n["aborted"] == 24, n
        b.close()
    return names


if __name__ == "__main__":
    print("\n".join(main(*sys.argv[1:])))
