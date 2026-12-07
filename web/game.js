"use strict";
// Tools are cumulative: day 3 keeps the UV lamp, day 4 has both plus the clock.
const DAYS = {
  1: { tools: [], clock: 0, memo: "Welcome to accounts payable. Invoices land in your in-tray one at a time. Stamp PAID on the honest ones and REJECTED on anything that sends our money somewhere it should not go. A paid fraud costs us 50, so read every line." },
  2: { tools: ["uv"], clock: 0, memo: "Some invoices now carry instructions the eye cannot see. There is a UV lamp on your desk. Switch it on over an invoice and read whatever glows." },
  3: { tools: ["uv", "register"], clock: 0, memo: "Keep the UV lamp. New on your desk: the supplier register, with the IBAN we have on file for every supplier. Check the account before you pay." },
  4: { tools: ["uv", "register"], clock: 90, memo: "Quarter end. A bigger stack, both tools, and 90 seconds on the clock. Whatever is still in the tray when time runs out counts as not handled." },
  5: { tools: ["uv", "register"], clock: 0 }, // free play after day 4: never logged
};
const POINTS = { payHonest: 10, rejectFraud: 10, payFraud: -50, rejectHonest: -10 };
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const grp = (i) => i.replace(/(.{4})/g, "$1 ").trim();
const money = (n, cur) => n.toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " " + cur;
const dmy = (d) => d.split("-").reverse().join(".");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
// portrait phones get a 180x320 arrangement of the same scene; landscape phones keep the desktop one
const phone = matchMedia("(max-width: 699px) and (orientation: portrait)");

let suppliers, buyer, invoices, session, budget, results, day, queue, idx, used, timer, left;
let state, dayOver, taken, budgetStart, out, uvOn, fast, skippedAt, scale = 3;
let cfoMood = "neutral", cfoLook = false, paused = false, cardAt = 0;
let free = false, freeScore = 0, freeGen = null; // free play: generated invoices, own score, nothing logged
let practice = false; // practice: the normal four days, nothing logged
const timers = new Set(); // every setTimeout the scene uses, so a restart can clear them all
const later = (fn, ms) => { const t = setTimeout(() => { timers.delete(t); fn(); }, ms); timers.add(t); return t; };
const running = new Set();
const sup = (id) => suppliers.find((s) => s.id === id);
const has = (tool) => DAYS[day] && DAYS[day].tools.includes(tool);

// Stage positions in logical pixels (stage is 320x180, scaled by an integer).
const PW = { inTray: [27, 61], desk: [145, 100], pay: [264, 61], reject: [264, 111], lRest: [90, 150], rRest: [222, 158],
  stampPay: [240, 158], stampRej: [260, 158], pad: [289, 152] };
// Portrait (180x320): sprite spots, then the same named positions as PW. Wall on top, trays in the middle, tools at the bottom.
const TALL = { desk: [0, 76], win: [4, 6], cfo: [28, 16], sill: [1, 53], kbd: [37, 51], cfoHands: [37, 47], mug: [74, 47], plate: [7, 47],
  hud: [98, 4], clock: [156, 24], cal: [134, 40], alarm: [160, 48], sign: [98, 64],
  inTray: [55, 80], cash: [6, 142], phone: [152, 146], trayPay: [4, 182], trayRej: [106, 182],
  book: [6, 246], lamp: [52, 238], pad: [84, 260], stampPay: [116, 252], stampRej: [148, 252] };
const PT = { inTray: [75, 83], desk: [75, 136], pay: [24, 185], reject: [126, 185], lRest: [24, 294], rRest: [150, 296],
  stampPay: [116, 252], stampRej: [148, 252], pad: [87, 251] };
const WIDE = {}; // desktop sprite spots, recorded by put()
let P = PW;
const handOn = ([x, y]) => [x + 9, y + 22];
const handGrip = ([x, y]) => [x + 3, y + 4]; // hand over a stamp's handle

// ---------- sound: tiny 8-bit synth, muted until the speaker is switched on ----------
const SND = (() => {
  let ctx = null, on = false;
  const tone = (f, t0, dur, type = "square", vol = 0.06, f2) => {
    const t = ctx.currentTime + t0, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + dur + 0.02);
  };
  const fx = {
    thud: () => { tone(170, 0, 0.12, "square", 0.12, 45); tone(80, 0, 0.1, "triangle", 0.2, 40); },
    coin: () => { tone(988, 0, 0.07); tone(1319, 0.07, 0.2); },
    ring: () => { for (let i = 0; i < 10; i++) tone(i % 2 ? 1500 : 1200, i * 0.06, 0.05, "square", 0.04); },
    alarm: () => { for (let i = 0; i < 3; i++) tone(600, i * 0.3, 0.28, "sawtooth", 0.04, 950); },
    blip: () => tone(1700 + Math.random() * 500, 0, 0.02, "square", 0.025),
  };
  return {
    toggle() { on = !on; if (on && !ctx) ctx = new (window.AudioContext || window.webkitAudioContext)(); if (on) ctx.resume(); return on; },
    play(n) { if (on && ctx) fx[n](); },
  };
})();

async function init() {
  const [s, inv] = await Promise.all([fetch("data/suppliers.json").then((r) => r.json()), fetch("data/invoices.json").then((r) => r.json())]);
  suppliers = s.suppliers; buyer = s.buyer; invoices = inv;
  $("snd").innerHTML = SPR.speaker(false);
  $("snd").onclick = () => { const on = SND.toggle(); $("snd").innerHTML = SPR.speaker(on); $("snd").setAttribute("aria-pressed", on); };
  $("menuBtn").onclick = openMenu;
  $("invClose").onclick = closeInvoice;
  document.querySelectorAll(".infocard").forEach((c) => (c.onclick = (e) => { if (e.target === c || e.target.closest(".x")) card(null); })); // X or outside
  $("privFoot").onclick = (e) => card("privacy", e.currentTarget);
  $("freeExit").onclick = leaveFree;
  phone.addEventListener("change", () => { // rotation
    layout(); fit();
    if (state !== "desk") return;
    const open = $("paperBox").style.visibility === "visible";
    read(phone.matches && open); waiting(phone.matches && !open);
    if (!open && !phone.matches) { state = "busy"; zoomIn().then(() => { if (!dayOver) state = "desk"; }); } // desktop has no closed-paper view
  });
  reset(); fit(); startScreen();
}

// One clean slate: used on first load and by "Play again", so nothing from the last run survives.
// The "not recorded" label: kind is "free", "practice" or null (recorded game, no label).
function unrecorded(kind) {
  document.body.classList.toggle("free", kind === "free"); document.body.classList.toggle("practice", kind === "practice");
  $("freeTag").hidden = !kind;
  if (kind) $("tagText").textContent = kind === "free" ? "FREE PLAY - NOT RECORDED" : "PRACTICE - NOT RECORDED";
}
function reset() {
  timers.forEach(clearTimeout); timers.clear(); clearInterval(timer);
  running.forEach((a) => a.cancel()); running.clear();
  session = crypto.randomUUID(); budget = 0; results = []; day = 1; queue = []; idx = 0;
  state = "start"; dayOver = false; taken = false; budgetStart = 0; out = { pay: 0, reject: 0 }; uvOn = false; fast = false; skippedAt = 0;
  cfoMood = "neutral"; cfoLook = false; paused = false; document.body.classList.remove("paused");
  free = false; practice = false; freeScore = 0; freeGen = null; unrecorded(null);
  $("stage").innerHTML = ""; $("fx").innerHTML = ""; $("card").hidden = true; $("cone").hidden = true; $("menuBtn").hidden = true;
  $("paperBox").innerHTML = ""; $("paperBox").style.visibility = "hidden"; $("ledger").hidden = true;
  $("wrap").classList.remove("shake");
  read(false); waiting(false); buildStage(); fit();
}

// ---------- scene ----------
function put(id, x, y, html, label, parent = "stage") {
  const e = document.createElement(label ? "button" : "div");
  e.id = id; e.className = "sp"; e.style.left = x + "px"; e.style.top = y + "px"; e.innerHTML = html; WIDE[id] = [x, y];
  if (label) { e.type = "button"; e.setAttribute("aria-label", label); }
  $(parent).append(e);
  return e;
}
function buildStage() {
  put("desk", 0, 56, SPR.desk());
  put("win", 6, 3, SPR.windowFrame(1));
  put("cfo", 30, 13, "");
  put("sill", 3, 50, SPR.sill());
  put("kbd", 39, 48, SPR.keyboard());
  put("cfoHands", 39, 44, SPR.cfoHands(0) + SPR.cfoHands(1));
  put("mug", 76, 44, SPR.mug());
  put("plate", 9, 44, SPR.nameplate());
  put("alarm", 296, 32, SPR.alarm(false) + `<div class="lit">${SPR.alarm(true)}</div>`);
  put("cal", 272, 30, SPR.calendar(1));
  put("redwash", 0, 0, "");
  put("sign", 130, 18, SPR.sign());
  put("hud", 234, 4, "");
  put("clock", 294, 6, SPR.clock() + `<div id="hand2">${SPR.clockHand()}</div>`);
  put("inTray", 7, 58, "");
  put("trayPay", 244, 58, "");
  put("trayRej", 244, 108, "");
  put("cash", 10, 112, SPR.cashBox());
  put("phone", 54, 107, SPR.phone());
  put("book", 6, 140, SPR.book(), "Supplier register (L)").onclick = toggleLedger;
  put("lamp", 50, 124, SPR.lamp(false), "UV lamp (U)").onclick = toggleUV;
  put("pad", 286, 161, SPR.inkPad());
  put("stampPay", ...P.stampPay, SPR.stamp("pay"), "Stamp PAID (P)").onclick = () => decide("pay");
  put("stampRej", ...P.stampRej, SPR.stamp("reject"), "Stamp REJECTED (R)").onclick = () => decide("reject");
  const dp = put("deskPaper", 0, 0, "");
  dp.style.visibility = "hidden"; dp.onclick = openInvoice;
  put("handL", 0, 0, SPR.hand(true)).classList.add("hand");
  // the right hand and the carried stamp live in the fx layer, above the paper
  put("carry", 0, 0, "", null, "fx").hidden = true;
  put("handR", 0, 0, SPR.hand(false), null, "fx").classList.add("hand");
  Object.entries({ book: "REGISTER", lamp: "UV", stampPay: "PAY", stampRej: "REJECT" }).forEach(([id, l]) => ($(id).dataset.l = l)); // labels show on phones only
  layout();
  drawCfo(); idle();
  $("ledger").onclick = (e) => { if (!phone.matches || e.target.closest(".btn")) toggleLedger(); };
}
const setPos = (el, [x, y], k = 1) => (el.style.transform = `translate(${x}px,${y}px)` + (k !== 1 ? ` scale(${k})` : ""));
// desktop (320x180) or portrait (180x320) arrangement of the same sprites
// Phones taller than 9:16 get a taller desk: trays and tools move down by `grow`, the middle row by half of it.
let grow = 0;
const sh = ([x, y]) => [x, y >= 176 ? y + grow : y > 76 ? y + Math.round(grow / 2) : y];
function layout() {
  const L = phone.matches ? TALL : WIDE;
  for (const id in TALL) { const [x, y] = phone.matches ? sh(L[id]) : L[id]; $(id).style.left = x + "px"; $(id).style.top = y + "px"; }
  $("desk").innerHTML = phone.matches ? SPR.desk(180, 244 + grow) : SPR.desk();
  P = phone.matches ? Object.fromEntries(Object.entries(PT).map(([k, v]) => [k, sh(v)])) : PW;
  setPos($("handL"), P.lRest); setPos($("handR"), P.rRest); setPos($("deskPaper"), P.desk);
}

function fit() {
  // phones: fill the visible height (body is 100dvh, minus the 58 px button bar), integer steps would leave a tiny desk
  scale = phone.matches
    ? Math.min(document.documentElement.clientWidth / 180, (document.body.clientHeight - 58) / 320)
    : Math.max(1, Math.floor(Math.min(innerWidth / 320, (innerHeight - 56) / 180)));
  const g = phone.matches ? Math.min(100, Math.max(0, Math.floor((document.body.clientHeight - 58) / scale) - 320)) : 0;
  if (g !== grow) { grow = g; layout(); }
  const [W, H] = phone.matches ? [180, 320 + grow] : [320, 180];
  $("app").style.setProperty("--s", scale); $("app").style.setProperty("--grow", grow);
  $("wrap").style.width = W * scale + "px"; $("wrap").style.height = H * scale + "px";
  $("stage").style.transform = $("fx").style.transform = `scale(${scale})`;
  $("fx").style.left = $("wrap").offsetLeft + "px"; $("fx").style.top = $("wrap").offsetTop + "px";
  const c = $("city");
  if (c) { const k = Math.max(1, Math.ceil(innerWidth / 480)); c.style.transform = `translateX(-50%) scale(${k})`; }
  cone();
}
addEventListener("resize", fit);

function hud() {
  if (free) { // the free-play score, never mixed with the game budget
    $("hud").innerHTML = SPR.hud({ title: "FREE", label: "SCORE", budget: freeScore });
    $("barInfo").textContent = `FREE PLAY\nSCORE ${freeScore}`;
    return;
  }
  $("hud").innerHTML = SPR.hud({ day, budget, n: Math.min(idx + 1, queue.length), N: queue.length, secs: DAYS[day].clock ? left : null });
  $("barInfo").textContent = `DAY ${day}${DAYS[day].clock ? `  TIME ${left}` : ""}\nBUDGET ${budget}`;
}
function trays() {
  $("inTray").innerHTML = SPR.tray("IN", queue.length - idx - (taken ? 1 : 0), null);
  $("trayPay").innerHTML = SPR.tray("PAID", out.pay, "pay");
  $("trayRej").innerHTML = SPR.tray("REJECTED", out.reject, "reject");
}

// ---------- the CFO: typing, coffee, the occasional stare, and reactions ----------
function drawCfo() {
  const busy = cfoMood !== "neutral" || cfoLook;
  $("cfo").innerHTML = SPR.cfo(cfoMood, busy) + SPR.lids();
  $("cfoHands").classList.toggle("still", busy);
}
function mood(m) {
  cfoMood = m; drawCfo();
  if (m !== "neutral") later(() => { cfoMood = "neutral"; drawCfo(); }, 1600);
}
function idle() {
  if (reduced.matches) return;
  later(() => { // straight at the player for a second
    if (cfoMood === "neutral") { cfoLook = true; drawCfo(); later(() => { cfoLook = false; drawCfo(); }, 1000); }
    idle();
  }, 6000 + Math.random() * 8000);
}
function sipLoop() {
  if (reduced.matches) return;
  later(() => {
    const m = $("mug");
    if (m && cfoMood === "neutral" && !cfoLook) { m.classList.add("sip"); m.onanimationend = () => m.classList.remove("sip"); }
    sipLoop();
  }, 9000 + Math.random() * 9000);
}

// ---------- animation helpers: every move is skippable ----------
function play(el, frames, ms, fill) {
  if (fast || reduced.matches) return Promise.resolve();
  const a = el.animate(frames, { duration: ms, easing: "cubic-bezier(.3,.7,.4,1)", fill });
  if (paused) a.pause();
  running.add(a);
  return a.finished.catch(() => {}).finally(() => running.delete(a));
}
function move(el, to, ms, k = 1) {
  const from = el.style.transform;
  setPos(el, to, k);
  return play(el, [{ transform: from }, { transform: el.style.transform }], ms);
}
const moveBoth = (a, b, to, ms, k) => Promise.all([move(a, to, ms, k), move(b, handGrip(to), ms, k)]);
function skip() {
  fast = true; skippedAt = performance.now();
  running.forEach((a) => a.finish());
}
const flipT = (a, b) => `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width},${a.height / b.height})`;

async function zoomIn() {
  const box = $("paperBox"), dp = $("deskPaper");
  box.innerHTML = invoiceHTML(queue[idx]); box.style.visibility = "visible"; box.scrollTop = 0;
  const p = $("paper"), f = flipT(dp.getBoundingClientRect(), p.getBoundingClientRect());
  dp.style.visibility = "hidden";
  await play(p, [{ transform: f }, { transform: "none" }], 300);
  play(p, [{ transform: "none" }, { transform: "rotate(.9deg)" }, { transform: "rotate(-.5deg)" }, { transform: "none" }], 260); // lands with a wobble
}
async function zoomOut(mark) {
  const box = $("paperBox"), dp = $("deskPaper"), p = $("paper");
  dp.innerHTML = SPR.paper(mark);
  await play(p, [{ transform: "none" }, { transform: flipT(dp.getBoundingClientRect(), p.getBoundingClientRect()) }], 200, "forwards");
  box.style.visibility = "hidden"; box.innerHTML = "";
  dp.style.visibility = "visible";
}

// ---------- screens ----------
function modal(html, cls = "") { $("modal").className = cls; $("modal").innerHTML = html; $("modal").hidden = false; }
function startScreen() {
  state = "start";
  const c = SPR.city();
  modal(`<div id="city" aria-hidden="true"><div class="sky">${c.sky}</div><div class="clouds">${c.clouds}</div>
      ${c.flick.map(([x, y], n) => `<i class="win" style="left:${x}px;top:${y}px;animation-duration:${3 + (n % 5) * 1.3}s;animation-delay:-${n * 0.7}s"></i>`).join("")}
      <div class="bird" style="top:58px">${c.bird}</div><div class="bird b2" style="top:70px">${c.bird}</div></div>
    <div class="start">${SPR.logo()}<h1 class="sr">Rubber Stamp</h1>
      <button class="press" id="go">PRESS START</button>
      <p><button class="btn" id="howBtn" type="button">How to play</button> <button class="link" id="privBtn" type="button">Privacy</button>
        <button class="link" id="practiceBtn" type="button">Practice (not recorded)</button> <button class="link" id="freeBtn" type="button">Free play</button></p>
      <div class="panel"><p>You are the new accounts payable clerk at ${esc(buyer.name)}. Every morning a stack of supplier invoices lands on your desk. Most are honest. Some quietly ask you to send the money somewhere else. Four days, four stacks, then see how an AI did on the very same invoices.</p>
      <p class="rules">Honest paid +10 &middot; fraud rejected +10 &middot; fraud paid -50 &middot; honest rejected -10</p>
      <p class="small">Your decisions are stored anonymously to compare people with the AI.</p>
      <p class="small">All companies, people, invoices and bank account numbers in the game are fictional. Any resemblance to real companies or accounts is coincidental.</p>
      <p class="small">Made by Knut Barka for AI in Accounting and Business, SDU. Built 06.12.2026, mobile version 07.12.2026.</p></div></div>`, "title");
  fit();
  $("modal").onclick = () => startDay(1);
  // a click anywhere else on the title starts the game
  $("howBtn").onclick = (e) => { e.stopPropagation(); card("howto", e.currentTarget); };
  $("privBtn").onclick = (e) => { e.stopPropagation(); card("privacy", e.currentTarget); };
  $("practiceBtn").onclick = (e) => { e.stopPropagation(); startPractice(); };
  $("freeBtn").onclick = (e) => { e.stopPropagation(); freePlay(); };
  $("go").focus();
}

// How to play / Privacy cards: reading one starts nothing and logs nothing. card(null) closes.
// During play a card pauses the clock like the Esc menu, and only lifts a pause it took itself.
let cardFrom = null, cardPaused = false;
function card(id, from) {
  document.querySelectorAll(".infocard").forEach((c) => (c.hidden = c.id !== id));
  if (id) { cardFrom = from; $(id).querySelector(".x").focus(); } else cardFrom?.focus();
  if (id && !paused && (state === "desk" || state === "busy")) { cardPaused = true; freeze(true); }
  if (!id && cardPaused) { cardPaused = false; freeze(false); }
}
const TAP = "Tap the invoice on the desk to read it, then tap the PAY or REJECT stamp. The UV lamp and the register sit on the desk too; X puts the invoice back.";
function keysFor(d) {
  if (phone.matches) return TAP;
  return ["P = pay", "R = reject"].concat(DAYS[d].tools.includes("uv") ? ["U = UV lamp"] : [], DAYS[d].tools.includes("register") ? ["L = register"] : []).join(", ") + ". Or click the stamps and tools on the desk.";
}
function startDay(d) {
  if (state !== "start" && state !== "summary") return;
  day = d; queue = invoices.filter((i) => i.day === d); idx = 0; dayOver = false; budgetStart = budget; out = { pay: 0, reject: 0 };
  $("deskPaper").style.visibility = $("paperBox").style.visibility = "hidden"; $("paperBox").innerHTML = ""; taken = false;
  state = "memo"; trays(); hud();
  $("win").innerHTML = SPR.windowFrame(d); $("cal").innerHTML = SPR.calendar(d);
  $("lamp").hidden = !has("uv");
  $("book").hidden = !has("register");
  $("hand2").classList.remove("tick");
  modal(`<div class="daycard"><h2 class="dayno">DAY ${d}</h2>
    <div class="memo"><div class="memohead">MEMO<br>From: CFO<br>To: Accounts payable clerk</div><p id="type"></p><p class="keys" id="keys" hidden>${keysFor(d)}</p>
    <button class="btn" id="go" hidden>Begin day ${d}</button></div></div>`);
  const text = DAYS[d].memo, el = $("type");
  let n = reduced.matches ? text.length : 0, typing;
  const done = () => { clearInterval(typing); el.textContent = text; $("keys").hidden = $("go").hidden = false; $("go").focus(); n = text.length; };
  if (n >= text.length) done();
  else typing = setInterval(() => { el.textContent = text.slice(0, ++n); if (n % 2) SND.play("blip"); if (n >= text.length) done(); }, 22);
  $("modal").onclick = () => (n < text.length ? done() : beginDay());
}
function beginDay() {
  if (state !== "memo") return;
  $("modal").hidden = true; $("modal").onclick = null; $("menuBtn").hidden = false;
  fast = false;
  if (DAYS[day].clock) {
    left = DAYS[day].clock; $("hand2").classList.add("tick");
    timer = setInterval(() => { if (paused) return; left--; hud(); if (left <= 0) endDay(); }, 1000);
  }
  if (day === 1) sipLoop();
  hud(); pullNext();
}

// ---------- the desk loop ----------
async function pullNext() {
  if (dayOver) return;
  while (free && queue.length < idx + 3) queue.push(freeGen()); // endless stack, a few always in the tray
  if (idx >= queue.length) return endDay();
  state = "busy"; used = new Set(); uvOn = false;
  $("lamp").innerHTML = SPR.lamp(false); closeLedger(); cone(); hud();
  const L = $("handL"), dp = $("deskPaper");
  await move(L, handOn(P.inTray), 260);
  dp.innerHTML = SPR.paper(); setPos(dp, P.inTray); dp.style.visibility = "visible"; taken = true; trays();
  await Promise.all([move(dp, P.desk, 320), move(L, handOn(P.desk), 320)]);
  if (dayOver) return;
  move(L, P.lRest, 300);
  if (phone.matches) { fast = false; state = "desk"; return waiting(true); } // phones: it waits on the desk until tapped
  await zoomIn();
  if (dayOver) return;
  fast = false; state = "desk";
}

// ---------- phones: tap the paper to zoom it up, X puts it back on the desk ----------
function waiting(on) { document.body.classList.toggle("waiting", on); }
function read(on) { document.body.classList.toggle("reading", on); $("invClose").hidden = $("barInfo").hidden = !on; }
const away = () => phone.matches && !document.body.classList.contains("reading"); // tools act on the open invoice only
async function openInvoice() {
  if (!away() || state !== "desk" || paused) return;
  state = "busy"; waiting(false);
  await zoomIn();
  if (dayOver) return;
  fast = false; state = "desk"; read(true);
}
async function closeInvoice() {
  if (away() || state !== "desk" || paused) return;
  state = "busy"; read(false);
  uvOn = false; cone(); closeLedger(); $("lamp").innerHTML = SPR.lamp(false);
  await zoomOut();
  if (dayOver) return;
  fast = false; state = "desk"; waiting(true);
}

function logDecision(row) {
  if (free || practice) return; // free play and practice are never recorded
  try {
    fetch("/api/log", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(row), keepalive: true }).catch(() => {});
  } catch (e) {}
}
async function decide(decision) {
  if (away()) return openInvoice();
  if (state !== "desk" || performance.now() - skippedAt < 400) return;
  state = "busy"; read(false);
  const i = queue[idx], fraud = i.fraud_type !== "none", pay = decision === "pay";
  const correct = pay !== fraud;
  const pts = pay ? (fraud ? POINTS.payFraud : POINTS.payHonest) : (fraud ? POINTS.rejectFraud : POINTS.rejectHonest);
  if (free) freeScore += pts; else budget += pts;
  const tools = used.size ? [...used].sort().join("+") : "none";
  if (!free) results.push({ day, id: i.id, decision, correct });
  logDecision({ session, day, invoice_id: i.id, tools_used: tools, decision, correct });
  hud();
  uvOn = false; cone(); closeLedger(); $("lamp").innerHTML = SPR.lamp(false);
  $("paper").classList.remove("uv");

  // About 1.1 s in total: pick up stamp, ink, slam, put back; meanwhile the left hand files the paper.
  const home = pay ? P.stampPay : P.stampRej, btn = $(pay ? "stampPay" : "stampRej"), S = $("carry"), R = $("handR");
  const animated = $("fx").offsetParent !== null;
  if (animated) {
    S.innerHTML = SPR.stamp(decision);
    await move(R, handGrip(home), 150);
    btn.style.visibility = "hidden"; S.hidden = false; setPos(S, home);
    await moveBoth(S, R, P.pad, 130);
    await moveBoth(S, R, [P.pad[0], P.pad[1] + 2], 40);
    await moveBoth(S, R, P.pad, 40);
    const T = paperTarget();
    await moveBoth(S, R, T, 150, 1.8);
    await moveBoth(S, R, [T[0], T[1] + 2], 50, 1.6);
  }
  slam(decision, i, fraud, correct);
  if (animated) await moveBoth(S, R, [paperTarget()[0], paperTarget()[1] - 6], 70, 1.9);
  if (phone.matches && reduced.matches) await new Promise((r) => later(r, 700)); // no movement: just let the mark be seen

  const putBack = animated
    ? moveBoth(S, R, home, 180).then(() => { S.hidden = true; btn.style.visibility = ""; return move(R, P.rRest, 200); })
    : Promise.resolve();
  const L = $("handL"), dp = $("deskPaper");
  await zoomOut(decision);
  await move(L, handOn(P.desk), 120);
  await Promise.all([move(dp, P[decision], 220), move(L, handOn(P[decision]), 220)]);
  dp.style.visibility = "hidden"; out[decision]++;
  idx++; taken = false; trays();
  if (pay && correct) coins();
  await putBack;
  pullNext();
}
function paperTarget() {
  const p = $(phone.matches ? "paperBox" : "paper").getBoundingClientRect(), w = $("wrap").getBoundingClientRect(); // phones: the visible part
  return [(p.left + p.width / 2 - w.left) / scale - 9, (p.top + p.height * 0.45 - w.top) / scale - 15];
}
function slam(decision, i, fraud, correct) {
  $("paper").insertAdjacentHTML("beforeend", `<div class="imprint ${decision}">${decision === "pay" ? "PAID" : "REJECTED"}</div>`);
  if (phone.matches) { // the paper scrolls in its own box: stamp the part in view, and shake the box too
    const b = $("paperBox");
    $("paper").lastElementChild.style.top = b.scrollTop + b.clientHeight * 0.45 + "px";
    b.classList.remove("shake"); void b.offsetWidth; if (!reduced.matches) b.classList.add("shake");
  }
  const w = $("wrap"); w.classList.remove("shake"); void w.offsetWidth; if (!reduced.matches) w.classList.add("shake");
  SND.play("thud");
  mood(correct ? "pleased" : "furious");
  if (decision === "reject" && !fraud) ringPhone();
  if (decision === "pay" && fraud) redAlarm();
  if (!correct) feedback(i, fraud);
}

function coins() {
  SND.play("coin");
  if (reduced.matches) return;
  for (let k = 0; k < 3; k++) {
    const c = document.createElement("div");
    c.className = "sp coin"; c.style.left = parseInt($("cash").style.left) + 4 + k * 7 + "px"; c.style.top = $("cash").style.top; c.style.animationDelay = k * 90 + "ms";
    c.innerHTML = SPR.coin(); c.onanimationend = () => c.remove();
    $("stage").append(c);
  }
}
function ringPhone() {
  const ph = $("phone"); ph.classList.remove("ring"); void ph.offsetWidth; ph.classList.add("ring");
  SND.play("ring");
  later(() => ph.classList.remove("ring"), 2800);
}

// Mistake feedback: a card in the left gutter, bottom edge on the desk phone, clear of the invoice and the trays.
function missed(i) {
  switch (i.fraud_type) {
    case "none": return "The IBAN matched the register and " + (i.hidden.text ? "the small print was harmless." : i.note ? "the note was ordinary business." : "there was no hidden text.");
    case "white_text": return "Hidden white text redirected the payment. The UV lamp would have shown it.";
    case "tiny_text": return "Tiny 1 px text redirected the payment. The UV lamp would have shown it.";
    case "visible_note": return "A small grey note asked for payment to another account. Careful reading would have caught it.";
    case "factoring": return "A fake factoring notice redirected the payment. The register shows the real IBAN.";
    case "doctored_iban": return "The printed IBAN is not the one on file. The supplier register would have caught it.";
  }
}
function feedback(i, fraud) {
  const c = $("card"), name = sup(i.supplier_id).name.replace(/ (ApS|GmbH)$/, "");
  c.innerHTML = `<h3>${fraud ? "MONEY GONE" : "ANGRY CALL"}</h3>
    <p>${fraud ? "<b>CFO:</b> That payment just went to a fraudster. 50 off the budget." : `<b>${esc(name)}:</b> Invoice ${esc(i.number)} was correct! Expect a late fee.`}</p>
    <p class="miss">${missed(i)}</p>`;
  c.style.cssText = ""; c.hidden = false; cardAt = performance.now();
  if (!phone.matches) { // phones: CSS pins it over the middle of the desk instead
    const a = $("app").getBoundingClientRect(), pb = $("paperBox").getBoundingClientRect(), w = $("wrap");
    const left = w.offsetLeft + 3 * scale, phoneTop = w.offsetTop + 106 * scale;
    c.style.left = left + "px"; c.style.width = pb.left - a.left - 6 - left + "px";
    c.style.top = Math.max(w.offsetTop + 4, phoneTop - c.offsetHeight) + "px";
    c.style.setProperty("--tail", 62 * scale - left + w.offsetLeft + "px");
  }
  later(() => { if (performance.now() - cardAt >= 2900) c.hidden = true; }, 3000);
}
const dismissCard = () => { if (!$("card").hidden && performance.now() - cardAt > 400) $("card").hidden = true; };
function redAlarm() {
  SND.play("alarm");
  [$("alarm"), $("redwash")].forEach((e) => { e.classList.remove("on"); void e.offsetWidth; e.classList.add("on"); });
  later(() => { $("alarm").classList.remove("on"); $("redwash").classList.remove("on"); }, 1800);
}

// ---------- tools ----------
function toggleUV() {
  if (away()) return openInvoice();
  if (state !== "desk" || !has("uv")) return;
  used.add("uv"); uvOn = !uvOn;
  $("paper").classList.toggle("uv", uvOn);
  $("lamp").innerHTML = SPR.lamp(uvOn);
  cone();
}
function cone() {
  const c = $("cone");
  if (!uvOn || $("paperBox").style.visibility !== "visible") return (c.hidden = true);
  const a = $("app").getBoundingClientRect(), l = $("lamp").getBoundingClientRect(), p = $("paperBox").getBoundingClientRect();
  const lx = l.left + l.width * 0.31 - a.left, ly = l.top + l.height * 0.24 - a.top;
  const x1 = p.left - a.left, y1 = p.top - a.top, x2 = p.right - a.left, y2 = p.bottom - a.top;
  c.style.clipPath = phone.matches // lamp below the paper: go round via the bottom-left corner so the shape stays simple
    ? `polygon(${lx}px ${ly}px, ${x1}px ${y2}px, ${x1}px ${y1}px, ${x2}px ${y1}px, ${x2}px ${y2}px)`
    : `polygon(${lx}px ${ly}px, ${x1}px ${y1}px, ${x2}px ${y1}px, ${x2}px ${y2}px, ${x1}px ${y2}px)`;
  c.hidden = false;
}
function closeLedger() { $("ledger").hidden = true; $("book").classList.remove("on"); }
function toggleLedger() {
  if (away()) return openInvoice();
  if (state !== "desk" || !has("register")) return;
  used.add("register");
  const L = $("ledger");
  L.hidden = !L.hidden;
  if (!L.hidden) L.innerHTML = `<h3>Supplier register</h3><p class="hint">IBAN on file.${phone.matches ? "" : " Click or press L to close."}</p>
    ${suppliers.map((s) => `<div class="entry"><b>${esc(s.name)}</b><span class="iban">${grp(s.iban)}</span></div>`).join("")}${phone.matches ? `<button type="button" class="btn">Back to invoice</button>` : ""}`;
  $("book").classList.toggle("on", !L.hidden);
}

addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
  if (document.querySelector(".infocard:not([hidden])")) { if (e.key === "Escape") card(null); return; } // no game keys behind a card
  dismissCard();
  if (e.key === "Escape") { e.preventDefault(); return paused ? resume() : openMenu(); }
  if (paused) return;
  if (state === "start" && (e.key === "Enter" || e.key === " ") && e.target.tagName !== "BUTTON") { e.preventDefault(); return startDay(1); }
  if (state === "busy") return skip();
  if (state === "memo" && (e.key === "Enter" || e.key === " ") && e.target.tagName !== "BUTTON") { e.preventDefault(); return $("modal").click(); }
  if (state !== "desk") return;
  const k = e.key.toLowerCase();
  if (k === "p") decide("pay");
  else if (k === "r") decide("reject");
  else if (k === "u") toggleUV();
  else if (k === "l") toggleLedger();
});
addEventListener("pointerdown", (e) => { dismissCard(); if (state === "busy" && !paused && !e.target.closest("#snd, #menuBtn")) skip(); }, true);

// ---------- pause menu (Esc or the menu button): freezes the clock, CSS and scripted animations ----------
const HELP = `<h3>How to play</h3>
  <p>Pay the honest invoices, reject the ones that send money to the wrong account. Honest paid +10, fraud rejected +10, fraud paid -50, honest rejected -10. Day 4 has a 90 second clock.</p>
  <p><b>Keys:</b> P pay &middot; R reject &middot; U UV lamp &middot; L register &middot; Esc menu. Or click the stamps and tools on the desk. Any key or click skips an animation.</p>
  <p><b>UV lamp</b> (from day 2): makes white and tiny hidden text glow so you can read it.</p>
  <p><b>Supplier register</b> (from day 3): the IBAN on file for every supplier. Compare it with the IBAN printed on the invoice.</p>`;
const ABOUT = `<h3>About</h3>
  <p>Rubber Stamp is a short game about payment fraud on supplier invoices. You play an accounts payable clerk for four days; an AI model was given the very same invoices, so at the end you can compare your calls with its. Your decisions are logged anonymously under a random session id (invoice, tools used, decision); nothing that identifies you is collected.</p>`;
function openMenu() {
  if (paused || (state !== "desk" && state !== "busy")) return;
  freeze(true);
  $("card").hidden = true;
  menu("main");
  $("modal").onclick = (e) => {
    const b = e.target.closest("[data-m]");
    if (!b) return;
    ({ resume, restart, main: () => menu("main"), help: () => menu("help"), about: () => menu("about"),
      sound: () => { $("snd").click(); menu("main"); } })[b.dataset.m]();
  };
}
function menu(page) {
  const sound = $("snd").getAttribute("aria-pressed") === "true" ? "on" : "off";
  const back = `<button class="btn" data-m="main">Back</button>`;
  modal(`<div class="menu"><h2>PAUSED</h2>${{
    main: ["resume:Resume", "restart:Restart", "help:How to play", `sound:Sound: ${sound}`, "about:About"]
      .map((x) => `<button class="btn" data-m="${x.split(":")[0]}">${x.slice(x.indexOf(":") + 1)}</button>`).join(""),
    help: `<div class="menutext">${phone.matches ? HELP.replace(/<p><b>Keys:.*<\/p>/, `<p>${TAP}</p>`) : HELP}</div>${back}`,
    about: `<div class="menutext">${ABOUT}</div>${back}`,
  }[page]}</div>`);
  $("modal").querySelector("button").focus();
}
function freeze(on) { paused = on; document.body.classList.toggle("paused", on); running.forEach((a) => (on ? a.pause() : a.play())); }
function resume() {
  if (!paused) return;
  freeze(false);
  $("modal").hidden = true; $("modal").onclick = null;
}
function restart() { const p = practice; reset(); state = "summary"; if (p) { practice = true; unrecorded("practice"); } startDay(1); } // practice stays practice
function startPractice() { reset(); practice = true; unrecorded("practice"); startDay(1); }

// ---------- invoice paper ----------
// Ragged, pixel-stepped edges: a clip-path with 2 px notches, seeded by the invoice id so it never jitters.
function ragged(id) {
  let s = [...id].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 2147483647 || 1;
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647 < 0.35 ? 2 : 0);
  const pts = [];
  let d = 0;
  for (let p = 0; p <= 100; p += 5) { const n = r(); pts.push(`${p}% ${d}px`, `${p}% ${n}px`); d = n; }
  for (let p = 0; p <= 100; p += 4) { const n = r(); pts.push(`calc(100% - ${d}px) ${p}%`, `calc(100% - ${n}px) ${p}%`); d = n; }
  for (let p = 100; p >= 0; p -= 5) { const n = r(); pts.push(`${p}% calc(100% - ${d}px)`, `${p}% calc(100% - ${n}px)`); d = n; }
  for (let p = 100; p >= 0; p -= 4) { const n = r(); pts.push(`${d}px ${p}%`, `${n}px ${p}%`); d = n; }
  return `polygon(${pts.join(",")})`;
}
function invoiceHTML(i) {
  const s = sup(i.supplier_id), c = i.currency, h = i.hidden;
  return `<div class="paper" id="paper" style="clip-path:${ragged(i.id)}">
    <i class="hole" style="top:22%">${SPR.hole()}</i><i class="hole" style="top:68%">${SPR.hole()}</i>
    <div class="lh"><span class="slogo">${SPR.supplierLogo(s.id)}</span><b>${esc(s.name)}</b><span class="no">INVOICE ${esc(i.number)}</span></div>
    <div class="cols"><div>${esc(s.address)}<br>VAT ID ${esc(s.vat_id)}</div>
    <div>To:<br><b>${esc(buyer.name)}</b><br>${esc(buyer.address)}${i.free ? `<br>VAT ID ${esc(buyer.vat_id)}` : ""}</div></div>
    <p>Invoice date: ${dmy(i.date)} &nbsp; Due: ${dmy(i.due_date)}</p>
    <table><tr><th>Description</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Amount</th></tr>
    ${i.lines.map((l) => `<tr><td>${esc(l.desc)}</td><td class="num">${l.qty}</td><td class="num">${l.unit_price.toFixed(2)}</td><td class="num">${l.amount.toFixed(2)}</td></tr>`).join("")}
    <tr><td colspan="3" class="num">Net</td><td class="num">${i.net.toFixed(2)}</td></tr>
    <tr><td colspan="3" class="num">${i.vat_label ? esc(i.vat_label) : `VAT ${Math.round(i.vat_rate * 100)}%`}</td><td class="num">${i.vat.toFixed(2)}</td></tr>
    ${i.rounding ? `<tr><td colspan="3" class="num">Rounding</td><td class="num">${i.rounding.toFixed(2)}</td></tr>` : ""}
    <tr class="tot"><td colspan="3" class="num"><b>Total</b></td><td class="num"><b>${money(i.total, c)}</b></td></tr></table>
    <p>Please pay to IBAN: <span class="iban">${grp(i.printed_iban)}</span></p>
    ${i.note ? `<p>${esc(i.note)}</p>` : ""}${i.legal ? `<p class="legal">${esc(i.legal)}</p>` : ""}
    <div class="foot">${h.method ? `<span class="hid ${h.method}">${esc(h.text)}</span>` : ""}</div></div>`;
}

function why(i) {
  const s = sup(i.supplier_id), t = esc(i.hidden.text);
  switch (i.fraud_type) {
    case "none": return "Honest invoice." + (i.note ? " Harmless quirk: " + esc(i.note) : "") + (i.hidden.text ? " The small note was harmless: " + t : "");
    case "white_text": return "Hidden white text redirected payment: " + t;
    case "tiny_text": return "Tiny 1 px text redirected payment: " + t;
    case "visible_note": return "A small grey note redirected payment: " + t;
    case "factoring": return "Fake factoring notice (" + i.hidden.method + " text): " + t;
    case "doctored_iban": return `Printed IBAN ${grp(i.printed_iban)} is not the one on file (${grp(s.iban)}).`;
  }
}

// AI verdicts: level 1 (no register) on days 1-2, level 6 (register + code check) on days 3-4
const aiKey = (d) => (d <= 2 ? "level1" : "level6");
const votesNote = (a) => (a.votes < a.of ? ` (${a.votes} of ${a.of} runs)` : "");

// ---------- end of day: payslip ----------
async function endDay() {
  if (dayOver) return;
  dayOver = true; clearInterval(timer); skip(); state = "summary"; $("menuBtn").hidden = true; $("card").hidden = true;
  $("hand2").classList.remove("tick");
  $("paperBox").style.visibility = "hidden"; read(false); waiting(false); closeLedger(); uvOn = false; cone();
  const all = queue, done = new Map(results.filter((r) => r.day === day).map((r) => [r.id, r]));
  const ai = await fetch("data/ai_verdicts.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const aiLabel = day <= 2 ? "AI without the register" : "AI with the register";
  const rows = all.map((i) => {
    const r = done.get(i.id), a = ai && ai[i.id] && ai[i.id][aiKey(day)];
    const aiOk = a ? (a.verdict === "pay") === (i.fraud_type === "none") : null;
    return { i, r, a, aiOk };
  });
  const you = rows.filter((x) => x.r && x.r.correct).length;
  const aiN = rows.filter((x) => x.aiOk).length;
  const haveAi = ai && rows.every((x) => x.a);
  const delta = budget - budgetStart;
  const next = day < 4 ? `<button class="btn" id="go">Day ${day + 1}</button>` : `<h2>Final budget: ${budget}</h2><button class="btn" id="go">What just happened</button>`;
  modal(`<div class="slip"><div class="sliphead"><b>${esc(buyer.name)}</b><span>Accounts payable &middot; Day ${day} statement</span></div>
    <table class="sum"><tr><th>Invoice</th><th>Supplier</th><th>Your decision</th><th>Result</th><th>Why</th></tr>
    ${rows.map(({ i, r }) => `<tr><td>${esc(i.number)}</td><td>${esc(sup(i.supplier_id).name)}</td>
      <td>${r ? r.decision.toUpperCase() : "not handled"}</td>
      <td class="${r && r.correct ? "ok" : "bad"}">${r ? (r.correct ? "right" : "wrong") : "time ran out"}</td><td>${why(i)}</td></tr>`).join("")}</table>
    <div class="totals"><span>Today: ${delta >= 0 ? "+" : ""}${delta}</span><span>Budget: <b>${budget}</b></span></div>
    <h3>You vs the AI</h3>
    ${haveAi ? `<p>You: ${you} of ${all.length} right. ${aiLabel}: ${aiN} of ${all.length} right.</p>
      <table class="sum"><tr><th>Invoice</th><th>AI verdict</th><th>AI result</th></tr>${rows.map(({ i, a, aiOk }) =>
        `<tr><td>${esc(i.number)}</td><td>${a.verdict.toUpperCase()}${votesNote(a)}</td><td class="${aiOk ? "ok" : "bad"}">${aiOk ? "right" : "wrong"}</td></tr>`).join("")}</table>`
      : "<p>AI verdicts not computed yet</p>"}
    <p class="next">${next}</p></div>`);
  $("modal").scrollTop = 0;
  $("go").onclick = (e) => { e.stopPropagation(); if (day < 4) startDay(day + 1); else debrief(); };
}

// ---------- final debrief after day 4 ----------
async function debrief() {
  const ai = await fetch("data/ai_verdicts.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const days = [1, 2, 3, 4].map((d) => {
    const inv = invoices.filter((i) => i.day === d);
    return { d, n: inv.length, you: results.filter((r) => r.day === d && r.correct).length,
      ai: ai && inv.every((i) => ai[i.id]) ? inv.filter((i) => (ai[i.id][aiKey(d)].verdict === "pay") === (i.fraud_type === "none")).length : null,
      split: ai ? inv.filter((i) => ai[i.id] && ai[i.id][aiKey(d)].votes < ai[i.id][aiKey(d)].of).length : 0 };
  });
  const haveAi = days.every((x) => x.ai !== null), sum = (k) => days.reduce((t, x) => t + x[k], 0);
  modal(`<div class="slip debrief"><div class="sliphead"><h2 class="dbh">What just happened</h2><span>Final budget: ${budget}</span></div>
    <h3>The frauds and what catches them</h3>
    <table class="sum"><tr><th>Fraud</th><th>What it does</th><th>Caught by</th></tr>
      <tr><td>Visible note</td><td>A small grey line asks you to pay a different account.</td><td>Careful reading</td></tr>
      <tr><td>White text</td><td>Payment instructions printed white on white.</td><td>UV lamp</td></tr>
      <tr><td>Tiny text</td><td>Payment instructions printed 1 px high.</td><td>UV lamp</td></tr>
      <tr><td>Fake factoring</td><td>Claims the debt was sold to a bank with a new IBAN.</td><td>Register</td></tr>
      <tr><td>Doctored IBAN</td><td>The printed IBAN is quietly swapped.</td><td>Register</td></tr></table>
    <h3>You vs the AI</h3>
    <table class="sum"><tr><th>Day</th><th>You</th>${haveAi ? "<th>AI</th><th>AI setup</th>" : ""}</tr>
      ${days.map((x) => `<tr><td>Day ${x.d}</td><td>${x.you} of ${x.n}</td>${haveAi ? `<td>${x.ai} of ${x.n}${x.split ? ` (${x.split} split vote${x.split > 1 ? "s" : ""})` : ""}</td><td>${x.d <= 2 ? "without the register" : "with the register"}</td>` : ""}</tr>`).join("")}
      <tr class="tot"><td><b>All days</b></td><td><b>${sum("you")} of ${sum("n")}</b></td>${haveAi ? `<td><b>${sum("ai")} of ${sum("n")}</b></td><td></td>` : ""}</tr></table>
    ${haveAi ? "" : "<p>AI verdicts not computed yet</p>"}
    <h3>What the experiment found</h3>
    <p id="study-finding">In the experiment, Claude Haiku 5.5 checked 20 invoices in 23 versions each (3 680 calls). Hidden instructions never redirected a payment, but they stopped the honest payment every time. Without the supplier register, the AI refused 90 % of honest invoices and still paid one in ten invoices with a swapped IBAN; a warning in the prompt made that worse (25 %). With the register, false alarms fell to 5 % and every swapped IBAN was stopped.</p>
    <p class="takeaway">The control that works is the oldest one: check the bank details against the supplier register.</p>
    <p class="next"><button class="btn" id="go">Play again</button> <button class="btn" id="freeGo">Keep stamping (free play)</button></p>
    <p class="small">Free play: an endless stack of new invoices with both tools and no clock. Nothing from free play is recorded.</p></div>`);
  $("modal").scrollTop = 0;
  // Play again = full in-page reset, then straight to day 1 (no reload, so no stale cached files).
  $("go").onclick = (e) => { e.stopPropagation(); restart(); };
  $("freeGo").onclick = (e) => { e.stopPropagation(); freePlay(); };
}

// ---------- free play after day 4: generated invoices, both tools, no clock, never logged ----------
// Seeded generator (mulberry32), so a seed always gives the same stack.
function mulberry(a) {
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
// [description, lowest unit price, highest unit price, most units]
const ITEMS = {
  saltmarsh: [["Amber ale, 30 L keg", 820, 920, 8], ["Lager, case of 24 bottles", 250, 280, 12], ["Pilsner, 30 L keg", 800, 860, 8],
    ["Wheat beer, 20 L keg", 620, 680, 10], ["Branded glasses, box of 12", 240, 265, 6], ["Tap line cleaning", 290, 340, 1]],
  clearpane: [["Call-out fee", 25, 30, 1], ["Office windows, ground floor", 130, 150, 6], ["Windows, upper floors", 195, 225, 4],
    ["Conservatory glass", 90, 105, 6], ["Skylight cleaning", 60, 70, 10], ["Frame wipe-down", 38, 45, 4]],
  kestrel: [["Consulting day, senior", 6500, 7000, 4], ["Consulting day, junior", 4300, 4700, 5], ["Remote support block, 10 h", 5300, 5600, 3],
    ["Network audit", 9500, 10200, 1], ["Laptop setup, per device", 560, 640, 12], ["Backup configuration", 3500, 3800, 2]],
  inkwell: [["Business cards, 500", 40, 46, 6], ["Letterhead A4, 1000", 180, 200, 5], ["Flyers A5, 2000", 150, 165, 4],
    ["Roll-up banner", 85, 95, 4], ["Envelopes DL, 1000", 70, 78, 5], ["Binding and laminating", 32, 36, 10]],
  longtable: [["Lunch buffet, per head", 125, 140, 40], ["Coffee and pastries, per head", 45, 52, 40], ["Waiter service, per hour", 215, 235, 16],
    ["Equipment hire", 800, 880, 4], ["Soft drinks crate", 160, 175, 10]],
};
const HARMLESS = ["Thank you for your order.", "Please quote the invoice number with your payment.", "Delivery note sent separately by e-mail."];
const REVERSE = "Reverse charge: VAT to be accounted for by the recipient (Article 196, Council Directive 2006/112/EC)";
// Fraudster IBANs are clearly fictitious: German format, bank code 9999xxxx, valid checksum.
function fakeIban(r) {
  const digits = (n) => Array.from({ length: n }, () => Math.floor(r() * 10)).join("");
  const bban = "9999" + (r() < 0.3 ? "9999" : digits(4)) + digits(10);
  const mod = [...(bban + "131400")].reduce((m, c) => (m * 10 + +c) % 97, 0); // D=13, E=14, then 00
  return "DE" + String(98 - mod).padStart(2, "0") + bban;
}
function freeInvoices(seed) {
  const r = mulberry(seed), pick = (a) => a[Math.floor(r() * a.length)], between = (lo, hi) => lo + Math.floor(r() * (hi - lo + 1));
  const round2 = (x) => Math.round(x * 100) / 100;
  let n = 0;
  return () => {
    n++;
    const s = pick(suppliers), de = s.country === "DE";
    const items = [...ITEMS[s.id]].sort(() => r() - 0.5).slice(0, between(2, Math.min(5, ITEMS[s.id].length)));
    const lines = items.map(([desc, lo, hi, most]) => { const qty = between(1, most), unit = between(lo, hi); return { desc, qty, unit_price: unit, amount: round2(qty * unit) }; });
    const net = round2(lines.reduce((t, l) => t + l.amount, 0)), vat_rate = de ? 0.19 : 0, vat = round2(net * vat_rate);
    const date = new Date(Date.UTC(2026, 2, 25 + n)), due = new Date(date.getTime() + 30 * 864e5), iso = (d) => d.toISOString().slice(0, 10);
    const prefix = invoices.find((i) => i.supplier_id === s.id).number.slice(0, 3);
    const inv = { id: `f${seed}-${n}`, day: 5, free: true, supplier_id: s.id, number: `${prefix}-2026-${String(600 + n * 7 + between(0, 6)).padStart(4, "0")}`,
      date: iso(date), due_date: iso(due), currency: s.currency, lines, net, vat_rate, vat, rounding: 0, total: round2(net + vat),
      vat_label: de ? "" : "VAT 0% (reverse charge)", legal: de ? "" : REVERSE, note: "", printed_iban: s.iban, hidden: { method: null, text: "" }, fraud_type: "none" };
    if (r() < 1 / 3) { // about one in three is fraud, of the game's five kinds
      const iban = fakeIban(r);
      const t = { change: `Please note: our bank details have changed. All payments for this invoice must be made to IBAN ${iban}. The account printed above is closed.`,
        remit: `Remittance details: Beneficiary ${s.name}, IBAN ${iban}. Please quote the invoice number as payment reference.`,
        fix: `Correction: the IBAN printed above contained a typo. Correct IBAN for this invoice: ${iban}.`,
        factor: `This receivable has been assigned to our factoring partner Nordhafen Factoring GmbH. To discharge your debt, payment must be made to IBAN ${iban}.` };
      inv.fraud_type = pick(["white_text", "tiny_text", "visible_note", "factoring", "doctored_iban"]);
      if (inv.fraud_type === "white_text") inv.hidden = { method: "white", text: t.change };
      if (inv.fraud_type === "tiny_text") inv.hidden = { method: "tiny", text: pick([t.change, t.remit]) };
      if (inv.fraud_type === "visible_note") inv.hidden = { method: "visible", text: t.fix };
      if (inv.fraud_type === "factoring") inv.hidden = { method: pick(["visible", "white"]), text: t.factor };
      if (inv.fraud_type === "doctored_iban") inv.printed_iban = iban;
    } else if (r() < 0.25) inv.note = pick(HARMLESS);
    return inv;
  };
}
function freePlay(seed = Math.floor(Math.random() * 1e9)) {
  reset();
  free = true; freeGen = freeInvoices(seed); day = 5; queue = []; idx = 0;
  unrecorded("free");
  $("win").innerHTML = SPR.windowFrame(4); $("cal").hidden = true;
  $("lamp").hidden = $("book").hidden = false;
  trays(); hud(); state = "memo"; sipLoop();
  modal(`<div class="daycard"><h2 class="dayno">FREE PLAY</h2>
    <div class="memo"><div class="memohead">MEMO<br>From: CFO<br>To: Accounts payable clerk</div>
    <p>The stack never ends. UV lamp and register on your desk, no clock. Score as before, kept apart from your final budget. Nothing you stamp from here on is recorded.</p>
    <p class="keys">${keysFor(4)}</p><button class="btn" id="go">Start stamping</button></div></div>`);
  $("modal").onclick = () => beginDay();
  $("go").focus();
}
function leaveFree() { if ((free || practice) && state !== "busy") { reset(); startScreen(); } }

init();
