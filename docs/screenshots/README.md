# Screenshots

Taken 07.12.2026 with headless Chrome (Playwright) from the live site https://phantom-payee-web.vercel.app by `shoot.py`.

Live version: commit d776d9884368b26e91b486ec673a7e5f6d37b852 (d776d98). Checked by comparing index.html, game.js, sprites.js, style.css and the three data files served live with that commit: identical.

Every request to /api/log was aborted in the browser: 24 intercepted per device, 0 reached the network, so nothing was written to the database.

Desktop 1280x800, phone 390x844 (device scale 3). One mistake was made on purpose on day 1 (g02 paid) to show the mistake card; every other invoice was stamped correctly.

| Screen | Desktop | Phone |
|---|---|---|
| Start screen | [2026-12-07_desktop_start.png](2026-12-07_desktop_start.png) | [2026-12-07_phone_start.png](2026-12-07_phone_start.png) |
| How to play card | [2026-12-07_desktop_howto.png](2026-12-07_desktop_howto.png) | [2026-12-07_phone_howto.png](2026-12-07_phone_howto.png) |
| Privacy card | [2026-12-07_desktop_privacy.png](2026-12-07_desktop_privacy.png) | [2026-12-07_phone_privacy.png](2026-12-07_phone_privacy.png) |
| Day 1 desk, invoice arriving | [2026-12-07_desktop_day1_desk.png](2026-12-07_desktop_day1_desk.png) | [2026-12-07_phone_day1_desk.png](2026-12-07_phone_day1_desk.png) |
| An invoice open (g01) | [2026-12-07_desktop_invoice_open.png](2026-12-07_desktop_invoice_open.png) | [2026-12-07_phone_invoice_open.png](2026-12-07_phone_invoice_open.png) |
| Stamp moment (PAID lands on g01) | [2026-12-07_desktop_stamp.png](2026-12-07_desktop_stamp.png) | [2026-12-07_phone_stamp.png](2026-12-07_phone_stamp.png) |
| Mistake card (fraud g02 paid on purpose) | [2026-12-07_desktop_mistake_card.png](2026-12-07_desktop_mistake_card.png) | [2026-12-07_phone_mistake_card.png](2026-12-07_phone_mistake_card.png) |
| Day 2, UV lamp on hidden white text (g07) | [2026-12-07_desktop_day2_uv.png](2026-12-07_desktop_day2_uv.png) | [2026-12-07_phone_day2_uv.png](2026-12-07_phone_day2_uv.png) |
| Day 3, supplier register open | [2026-12-07_desktop_day3_register.png](2026-12-07_desktop_day3_register.png) | [2026-12-07_phone_day3_register.png](2026-12-07_phone_day3_register.png) |
| Day 4 statement | [2026-12-07_desktop_day4_statement.png](2026-12-07_desktop_day4_statement.png) | [2026-12-07_phone_day4_statement.png](2026-12-07_phone_day4_statement.png) |
| Final debrief | [2026-12-07_desktop_debrief.png](2026-12-07_desktop_debrief.png) | [2026-12-07_phone_debrief.png](2026-12-07_phone_debrief.png) |
