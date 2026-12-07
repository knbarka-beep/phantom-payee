"""Start screen: practice (not recorded), free play and PRESS START. Serves web/ locally, desktop and 390x844 phone.
Recorded run must send its 24 log calls (intercepted); a full practice run and 10 free-play invoices must send 0.
Run: py experiment/tests/test_practice.py [screenshot dir]"""
import functools, http.server, sys, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/screenshots"))
from shoot import DEVICES, open_page, stamp, memo_and_begin
from playwright.sync_api import sync_playwright

SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "web")))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"


def four_days(page, tag):
    for d in (1, 2, 3, 4):
        memo_and_begin(page)
        assert page.is_visible("#freeTag") == bool(tag) and (not tag or tag in page.inner_text("#freeTag")), d
        while page.evaluate("state") != "summary":
            stamp(page)
        page.click("#go")
    page.wait_for_selector("#freeGo")


with sync_playwright() as p:
    b = p.chromium.launch()
    for dev in DEVICES:
        page, n = open_page(b, dev, URL)
        if SHOTS:
            page.wait_for_timeout(500); page.screenshot(path=SHOTS / f"{dev}_start.png")
        # practice: the normal four days, debrief, then free play still works; nothing logged
        page.click("#practiceBtn")
        assert page.evaluate("practice") and page.evaluate("day") == 1
        page.evaluate("restart()"); assert page.evaluate("practice")  # Restart (Esc menu) and Play again stay practice
        four_days(page, "PRACTICE - NOT RECORDED")
        assert "What just happened" in page.inner_text("#modal") and page.evaluate("results.length") == 24
        page.click("#freeGo"); page.wait_for_function("state === 'memo'"); page.evaluate("$('modal').click()")
        for _ in range(3):
            stamp(page)
        assert "FREE PLAY" in page.inner_text("#freeTag")
        assert n["aborted"] == 0 and n["reached"] == 0, f"practice sent log requests: {n}"
        page.evaluate("leaveFree()"); page.wait_for_function("state === 'start'")
        assert not page.is_visible("#freeTag") and not page.evaluate("practice")
        # free play straight from the start screen: 10 invoices, nothing logged
        page.click("#freeBtn"); page.wait_for_function("state === 'memo'"); page.evaluate("$('modal').click()")
        for _ in range(10):
            stamp(page)
        assert n["aborted"] == 0 and n["reached"] == 0, f"free play sent log requests: {n}"
        page.click("#freeExit"); page.wait_for_function("state === 'start'")
        # PRESS START: the recorded game, unchanged
        page.click("#go")
        assert not page.evaluate("practice || free")
        four_days(page, None)
        assert n["aborted"] == 24 and n["reached"] == 0, n
        print(f"{dev}: practice + 3 free 0 log calls, start-screen free play 10 invoices 0, recorded run 24 (intercepted)")
        page.context.close()
    b.close()
print("ok")
