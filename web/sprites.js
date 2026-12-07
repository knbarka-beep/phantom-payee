"use strict";
// Every sprite: a palette-indexed grid ('.' = transparent) rendered as SVG <rect> runs.
const SPR = (() => {
  const PAL = {
    1: "#141a2e", // deep navy
    2: "#efe6cc", // off-white paper / shirt
    3: "#4e2f1b", // dark wood
    4: "#7d4f2c", // wood
    5: "#a8703f", // light wood
    6: "#1f9d63", // emerald
    7: "#f0b429", // gold
    8: "#b52a34", // stamp red (darkened so paper text on it passes AA)
    9: "#f1c49b", // skin 1
    a: "#c48a60", // skin 2
    b: "#9aa3b5", // light grey
    c: "#3d4457", // dark grey
    d: "#9b4dff", // UV purple
    e: "#0d0d10", // black
    f: "#2a3552", // wall slate
    g: "#146b43", // dark emerald, for green text on paper
    h: "#3a6fd8", // mid blue: logo outline, daytime sky
  };
  const grid = (w, h, c = ".") => Array.from({ length: h }, () => Array(w).fill(c));
  const rows = (r) => r.map((s) => [...s]);
  const rect = (g, x, y, w, h, c) => {
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) if (g[j] && i >= 0 && i < g[j].length) g[j][i] = c;
  };
  const circle = (g, cx, cy, r, c) => {
    for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) if (i * i + j * j <= r * r + r * 0.8) rect(g, cx + i, cy + j, 1, 1, c);
  };
  const line = (g, x0, y0, x1, y1, c, t = 1) => {
    const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
    for (let i = 0; i <= n; i++) rect(g, Math.round(x0 + ((x1 - x0) * i) / n), Math.round(y0 + ((y1 - y0) * i) / n), t, t, c);
  };
  const blit = (g, src, x, y) => src.forEach((r, j) => r.forEach((c, i) => c !== "." && rect(g, x + i, y + j, 1, 1, c)));

  function svg(g, scale = 1, cls = "") {
    const h = g.length, w = g[0].length;
    let out = "";
    for (let y = 0; y < h; y++) {
      let x = 0;
      while (x < w) {
        const c = g[y][x];
        let e = x + 1;
        while (e < w && g[y][e] === c) e++;
        if (c !== ".") out += `<rect x="${x}" y="${y}" width="${e - x}" height="1" fill="${PAL[c]}"/>`;
        x = e;
      }
    }
    return `<svg class="${cls}" viewBox="0 0 ${w} ${h}" width="${w * scale}" height="${h * scale}" shape-rendering="crispEdges" aria-hidden="true">${out}</svg>`;
  }

  // 3x5 pixel font, row-major bits
  const FONT = {
    A: "010101111101101", B: "110101110101110", C: "011100100100011", D: "110101101101110", E: "111100110100111",
    G: "011100101101011", H: "101101111101101", I: "111010010010111", J: "001001001101010", L: "100100100100111",
    M: "101111101101101", N: "110101101101101", O: "010101101101010", P: "110101110100100", R: "110101110101101",
    S: "011100010001110", T: "111010010010010", U: "101101101101111", Y: "101101010010010",
    W: "101101101111101", F: "111100110100100",
    0: "111101101101111", 1: "010110010010111", 2: "110001010100111", 3: "110001010001110", 4: "101101111001001",
    5: "111100110001110", 6: "011100110101010", 7: "111001010010010", 8: "111101111101111", 9: "010101011001110",
    "-": "000000111000000", "+": "000010111010000", "/": "001001010100100", ":": "000010000010000",
  };
  const textW = (s, k = 1) => (s.length * 4 - 1) * k;
  function textInto(g, s, x, y, c, k = 1) {
    [...String(s).toUpperCase()].forEach((ch, n) => {
      const b = FONT[ch];
      if (b) for (let i = 0; i < 15; i++) if (b[i] === "1") rect(g, x + n * 4 * k + (i % 3) * k, y + Math.floor(i / 3) * k, k, k, c);
    });
  }

  // CFO: 20x20, drawn at 2x. Mouth and brows patched per mood.
  const CFO = [
    "......eeeeeeee......",
    "....eeeeeeeeeeee....",
    "...eeeeeeeeeeeeee...",
    "...ee9999999999ee...",
    "...e999999999999e...",
    "...9eeeee99eeeee9...",
    "..99e9e9eeee9e9e99..",
    "...9eeeee99eeeee9...",
    "...a99999aa99999a...",
    "...a999999999999a...",
    "...ae9a999999a9ea...",
    "....eaea8888aeae....",
    "....aeaeaeaeaeae....",
    ".....aeaeaeaeae.....",
    ".......999999.......",
    "..22222c9999c22222..",
    ".2222222c88c2222222.",
    "b222222228822222222b",
    "b222222228822222222b",
    "b222222228822222222b",
  ];
  function cfo(mood, look) {
    const g = rows(CFO);
    // at work he glances sideways at his keyboard; "look" = straight at the player
    if (!look) [[6, 6, "9"], [5, 6, "e"], [13, 6, "9"], [12, 6, "e"]].forEach(([x, y, c]) => rect(g, x, y, 1, 1, c));
    if (mood === "pleased") [[7, 10], [12, 10]].forEach(([x, y]) => rect(g, x, y, 1, 1, "8"));
    if (mood === "furious") {
      [[7, 12], [12, 12], [5, 9], [14, 9]].forEach(([x, y]) => rect(g, x, y, 1, 1, "8"));
      [[5, 3], [14, 3], [6, 4], [7, 4], [12, 4], [13, 4]].forEach(([x, y]) => rect(g, x, y, 1, 1, "e"));
    }
    return svg(g, 2);
  }
  function lids() {
    const g = grid(20, 20);
    rect(g, 5, 6, 2, 1, "9");
    rect(g, 12, 6, 2, 1, "9");
    return svg(g, 2, "lids");
  }

  // Clerk's hand (right; mirrored for left), long sleeve so it always reaches the bottom edge.
  const HAND = [
    "....a.a.a.a..",
    "....a3a3a3a..",
    "....a3a3a3a..",
    "...3aaaaaaa3.",
    ".aa3aaaaaaa3.",
    "..aaaaaaaaa3.",
    "...3aaaaaaa3.",
    "...3aaaaaaa3.",
    "....3aaaaa3..",
    "...bbbbbbbbb.",
    "...222222222.",
    "...2222c2222.",
    "...222222222.",
    "...bbbbbbbbb.",
    ...Array(300).fill("...f1111111f."), // long enough to reach the bottom of the portrait scene
  ];
  const hand = (mirror) => svg(rows(HAND.map((r) => (mirror ? [...r].reverse().join("") : r))));

  function paperGrid(mark) {
    const g = grid(30, 36, "2");
    rect(g, 29, 0, 1, 36, "b");
    rect(g, 0, 35, 30, 1, "b");
    rect(g, 3, 3, 12, 2, "c");
    rect(g, 19, 3, 8, 1, "b");
    rect(g, 19, 5, 6, 1, "b");
    for (let y = 10; y < 26; y += 3) rect(g, 3, y, ((y * 7) % 9) + 14, 1, "b");
    rect(g, 3, 29, 18, 1, "c");
    if (mark) {
      const c = mark === "pay" ? "g" : "8", t = mark === "pay" ? "PAID" : "REJ";
      rect(g, 11, 20, 17, 9, c);
      rect(g, 12, 21, 15, 7, "2");
      textInto(g, t, 12 + Math.floor((15 - textW(t)) / 2), 22, c);
    }
    return g;
  }
  const paper = (mark) => svg(paperGrid(mark));

  function tray(label, n, mark) {
    const g = grid(70, 48, "c");
    rect(g, 1, 1, 68, 46, "b");
    rect(g, 3, 3, 64, 36, "c");
    for (let i = Math.min(n, 5) - 1; i >= 0; i--) blit(g, paperGrid(mark), 20 - i * 2, 3);
    rect(g, 3, 40, 64, 7, mark === "pay" ? "6" : mark === "reject" ? "8" : "1");
    textInto(g, label, 3 + Math.floor((64 - textW(label)) / 2), 41, mark === "pay" ? "1" : "2");
    return svg(g);
  }

  function desk(W = 320, H = 124) {
    const g = grid(W, H, "4");
    let s = 7;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let y = 0; y < H; y += 16) {
      rect(g, 0, y, W, 1, "3");
      rect(g, Math.floor(rnd() * W), y + 1, 1, 15, "3");
      for (let k = 0; k < 14; k++) rect(g, Math.floor(rnd() * W), y + 2 + Math.floor(rnd() * 13), 6 + Math.floor(rnd() * 30), 1, rnd() < 0.5 ? "5" : "3");
    }
    rect(g, 0, 0, W, 2, "3");
    return svg(g);
  }

  // CFO window: skyline whose light runs from morning (day 1) to evening (day 4).
  const SKY = {
    1: [[3, 44, "h"]],
    2: [[3, 44, "h"]],
    3: [[3, 22, "h"], [25, 22, "5"]],
    4: [[3, 16, "1"], [19, 12, "d"], [31, 16, "8"]],
  };
  function windowFrame(day = 1) {
    const g = grid(88, 50, "c");
    SKY[day].forEach(([y, h, c]) => rect(g, 3, y, 82, h, c));
    if (day === 1) { circle(g, 14, 30, 4, "7"); }
    if (day === 2) { circle(g, 76, 10, 4, "7"); }
    if (day === 3) { circle(g, 74, 26, 4, "7"); }
    if (day === 4) [[10, 6], [22, 4], [64, 8], [80, 5]].forEach(([x, y]) => rect(g, x, y, 1, 1, "2"));
    let s = 11 + day;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    [[3, 8, 18], [11, 6, 26], [17, 10, 14], [27, 7, 30], [34, 9, 20], [43, 6, 24], [49, 12, 16], [61, 7, 28], [68, 9, 19], [77, 8, 23]].forEach(([x, w, h]) => {
      rect(g, x, 47 - h, w, h, day === 4 ? "e" : "f");
      for (let y = 49 - h; y < 45; y += 3) for (let i = x + 1; i < x + w - 1; i += 2) {
        const lit = day === 4 ? rnd() < 0.55 : day === 3 ? rnd() < 0.12 : false;
        rect(g, i, y, 1, 1, lit ? "7" : day === 4 ? "c" : "b");
      }
    });
    rect(g, 3, 3, 82, 1, "b"); rect(g, 3, 5, 82, 1, "b");
    return svg(g);
  }
  function nameplate() {
    const g = grid(17, 7, "5");
    rect(g, 1, 1, 15, 5, "3");
    textInto(g, "CFO", 3, 1, "7");
    return svg(g);
  }
  function keyboard() {
    const g = grid(22, 4, "c");
    for (let x = 1; x < 21; x += 2) rect(g, x, 1, 1, 1, "b");
    for (let x = 2; x < 20; x += 2) rect(g, x, 2, 1, 1, "b");
    return svg(g);
  }
  // typing hands, two frames: left/right hand alternate up and down
  function cfoHands(frame) {
    const g = grid(22, 6);
    const hand = (x, y) => { rect(g, x, y, 4, 2, "9"); rect(g, x, y + 2, 4, 1, "a"); rect(g, x, y + 3, 4, 2, "2"); };
    hand(2, frame ? 1 : 0); hand(15, frame ? 0 : 1);
    return svg(g, 1, frame ? "fb" : "fa");
  }
  const mug = () => svg(rows(["22222..", "222222.", "88888.2", "222222.", "22222..", ".222..."]));
  function phone() {
    const g = grid(22, 16);
    rect(g, 2, 6, 18, 10, "3");
    rect(g, 3, 7, 16, 8, "8");
    circle(g, 11, 11, 3, "2");
    rect(g, 11, 11, 1, 1, "8");
    rect(g, 0, 1, 22, 4, "e");
    rect(g, 0, 4, 4, 3, "e"); rect(g, 18, 4, 4, 3, "e");
    rect(g, 6, 2, 10, 1, "c");
    return svg(g);
  }
  function alarm(on) {
    const g = grid(18, 14);
    rect(g, 4, 11, 10, 3, "c");
    rect(g, 5, 5, 8, 6, "e");
    rect(g, 6, 6, 6, 5, on ? "8" : "c");
    if (on) {
      rect(g, 7, 7, 2, 1, "2");
      [[1, 3], [15, 3], [0, 8], [16, 8], [8, 0]].forEach(([x, y]) => rect(g, x, y, 2, 2, "8"));
    }
    return svg(g);
  }
  function calendar(day) {
    const g = grid(18, 20, "2");
    rect(g, 17, 0, 1, 20, "b"); rect(g, 0, 19, 18, 1, "b");
    rect(g, 0, 0, 17, 7, "8");
    textInto(g, "DAY", 3, 1, "2");
    textInto(g, String(day), 6, 8, "e", 2);
    return svg(g);
  }
  function inkPad() {
    const g = grid(24, 12, "c");
    rect(g, 2, 2, 20, 8, "1");
    rect(g, 3, 3, 5, 1, "f");
    return svg(g);
  }
  const hole = () => { const g = grid(8, 8); circle(g, 4, 4, 3, "3"); return svg(g); };

  // supplier logos, 12x12
  const LOGOS = {
    saltmarsh: rows(["............", ".2222222....", "222222222...", "37777777333.", "377777773.3.", "377777773.3.", "37777777333.", "377777773...", "377777773...", "333333333...", "............", "............"]),
    clearpane: rows(["cccccccccccc", "c2hhhcc2hhhc", "ch2hhcch2hhc", "chhhhcchhhhc", "chhhhcchhhhc", "cccccccccccc", "cccccccccccc", "c2hhhcc2hhhc", "ch2hhcch2hhc", "chhhhcchhhhc", "cccccccccccc", "............"]),
    kestrel: rows(["...b.b.b.b..", "..eeeeeeee..", "bbeccccccebb", "..ec6666ce..", "bbec6776cebb", "..ec6776ce..", "bbec6666cebb", "..ecccccce..", "bbeeeeeeeebb", "...b.b.b.b..", "............", "............"]),
    inkwell: rows(["...222222...", "...2bbbb2...", ".cccccccccc.", "cbbbbbbbbbbc", "cbbbbbbbbb6c", "cbbbbbbbbbbc", "cceeeeeeeecc", "cc22222222cc", "..22222222..", "..2bbbbbb2..", "..22222222..", "............"]),
  };
  function supplierLogo(id) {
    let g = LOGOS[id];
    if (!g) { g = grid(12, 12); circle(g, 6, 6, 5, "b"); circle(g, 6, 6, 4, "2"); circle(g, 6, 6, 2, "6"); rect(g, 7, 5, 1, 1, "8"); }
    return svg(g, 3);
  }

  function speaker(on) {
    const g = grid(13, 10);
    rect(g, 0, 3, 3, 4, "2"); rect(g, 3, 2, 1, 6, "2"); rect(g, 4, 1, 1, 8, "2"); rect(g, 5, 0, 1, 10, "2");
    if (on) { rect(g, 8, 3, 1, 4, "2"); rect(g, 10, 1, 1, 8, "2"); }
    else { line(g, 8, 2, 12, 7, "2"); line(g, 12, 2, 8, 7, "2"); }
    return svg(g, 3);
  }
  function sill() {
    const g = grid(94, 6, "5");
    rect(g, 0, 0, 94, 1, "2");
    rect(g, 0, 5, 94, 1, "3");
    return svg(g);
  }
  function sign() {
    const t = "ACCOUNTS PAYABLE", g = grid(textW(t) + 6, 11, "5");
    rect(g, 1, 1, textW(t) + 4, 9, "3");
    textInto(g, t, 3, 3, "7");
    return svg(g);
  }

  function clock() {
    const g = grid(22, 22);
    circle(g, 11, 11, 10, "c");
    circle(g, 11, 11, 8, "2");
    [[11, 3], [19, 11], [11, 19], [3, 11]].forEach(([x, y]) => rect(g, x, y, 1, 1, "e"));
    rect(g, 11, 11, 4, 1, "e");
    return svg(g);
  }
  function clockHand() {
    const g = grid(22, 22);
    rect(g, 11, 5, 1, 7, "8");
    return svg(g);
  }

  function lamp(on) {
    const g = grid(26, 34);
    circle(g, 18, 27, 6, "c");
    circle(g, 18, 27, 4, "b");
    textInto(g, "U", 17, 25, "1");
    line(g, 15, 23, 10, 12, "c", 2);
    circle(g, 8, 8, 7, "c");
    circle(g, 8, 8, 5, on ? "d" : "b");
    if (on) circle(g, 8, 8, 2, "2");
    return svg(g);
  }
  function book() {
    const g = grid(34, 26);
    rect(g, 2, 2, 32, 24, "2");
    rect(g, 2, 25, 32, 1, "b");
    rect(g, 0, 0, 31, 23, "3");
    rect(g, 1, 1, 29, 21, "6");
    rect(g, 1, 1, 3, 21, "3");
    rect(g, 11, 6, 15, 11, "7");
    rect(g, 12, 7, 13, 9, "3");
    textInto(g, "L", 17, 9, "7");
    return svg(g);
  }
  function cashBox() {
    const g = grid(28, 21, "c");
    rect(g, 2, 2, 24, 11, "e");
    [[4, 4], [9, 7], [14, 4], [19, 8], [6, 9]].forEach(([x, y]) => rect(g, x, y, 3, 2, "7"));
    rect(g, 0, 14, 28, 7, "b");
    rect(g, 13, 16, 2, 3, "e");
    return svg(g);
  }
  const coin = () => svg(rows([".777.", "77777", "77377", "77777", ".777."]));
  function stamp(kind) {
    const g = grid(18, 20), c = kind === "pay" ? "6" : "8";
    rect(g, 1, 11, 16, 9, "3");
    rect(g, 2, 12, 14, 7, c);
    textInto(g, kind === "pay" ? "P" : "R", 8, 13, kind === "pay" ? "1" : "2");
    rect(g, 7, 9, 4, 3, "3");
    circle(g, 9, 5, 5, "3");
    circle(g, 9, 5, 4, "5");
    rect(g, 7, 2, 2, 2, "2");
    return svg(g);
  }

  function hud({ day, budget, n, N, secs, title, label }) {
    const g = grid(84, 48);
    textInto(g, title || "DAY " + day, 0, 0, "2", 2);
    textInto(g, label || "BUDGET", 0, 14, "b");
    textInto(g, String(budget), 0, 21, budget < 0 ? "2" : "7", 2);
    if (N) textInto(g, `${n}/${N}`, 44, 4, "b");
    if (secs != null) textInto(g, String(secs), 0, 36, secs <= 15 ? "7" : "2", 2);
    return svg(g);
  }

  // Hand-built 7-row letters for the logo (not the HUD font scaled up).
  const BIG = {
    R: ["11111.", "11..11", "11..11", "11111.", "11.11.", "11..11", "11..11"],
    U: ["11..11", "11..11", "11..11", "11..11", "11..11", "11..11", ".1111."],
    B: ["11111.", "11..11", "11..11", "11111.", "11..11", "11..11", "11111."],
    E: ["111111", "11....", "11....", "11111.", "11....", "11....", "111111"],
    S: [".11111", "11....", "11....", ".1111.", "....11", "....11", "11111."],
    T: ["111111", "..11..", "..11..", "..11..", "..11..", "..11..", "..11.."],
    A: [".1111.", "11..11", "11..11", "111111", "11..11", "11..11", "11..11"],
    M: ["11...11", "111.111", "1111111", "11.1.11", "11...11", "11...11", "11...11"],
    P: ["11111.", "11..11", "11..11", "11111.", "11....", "11....", "11...."],
  };
  const bigW = (s) => [...s].reduce((w, ch) => w + BIG[ch][0].length + 2, -2);
  function logo() {
    const l1 = "RUBBER", l2 = "STAMP", W = Math.max(bigW(l1), bigW(l2) + 15) + 6, H = 26, mask = grid(W, H, 0);
    const put = (s, x0, y0) => { let x = x0; [...s].forEach((ch) => { BIG[ch].forEach((r, j) => [...r].forEach((b, i) => { if (b === "1") mask[y0 + j][x + i] = 1; })); x += BIG[ch][0].length + 2; }); };
    put(l1, 2, 2);
    put(l2, 2, 13);
    const g = grid(W, H), at = (x, y) => mask[y] && mask[y][x] === 1;
    const outl = (x, y) => !at(x, y) && [-1, 0, 1].some((dy) => [-1, 0, 1].some((dx) => at(x + dx, y + dy)));
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (at(x - 2, y - 2) || outl(x - 2, y - 2)) g[y][x] = "e"; // drop shadow
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { if (outl(x, y)) g[y][x] = "h"; if (at(x, y)) g[y][x] = "8"; }
    // small rubber stamp after STAMP, with its imprint
    const sx = 2 + bigW(l2) + 4;
    circle(g, sx + 4, 14, 3, "5"); rect(g, sx + 3, 12, 2, 1, "2");
    rect(g, sx + 3, 17, 3, 2, "3");
    rect(g, sx, 19, 9, 3, "8"); rect(g, sx, 22, 9, 1, "3");
    rect(g, sx - 1, 24, 11, 1, "8");
    return svg(g, 1, "logo");
  }

  // Start-screen city at dusk, 480x180. Returns the layers separately so they can move.
  function city() {
    const W = 480, H = 180, g = grid(W, H, "1");
    let s = 42;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    [[80, 25, "f"], [105, 18, "d"], [123, 7, "8"], [130, 4, "7"], [134, 46, "d"]].forEach(([y, h, c]) => rect(g, 0, y, W, h, c));
    for (let k = 0; k < 40; k++) rect(g, Math.floor(rnd() * W), Math.floor(rnd() * 70), 1, 1, rnd() < 0.7 ? "2" : "b");
    circle(g, 410, 30, 7, "2"); circle(g, 414, 27, 6, "1");
    for (let x = 0; x < W; ) { const w = 14 + Math.floor(rnd() * 22), h = 30 + Math.floor(rnd() * 28); rect(g, x, 150 - h, w, h + 30, "c"); x += w + 1; }
    const flick = [];
    for (let x = 0; x < W; ) {
      const w = 20 + Math.floor(rnd() * 22), h = 45 + Math.floor(rnd() * 45), top = 180 - h;
      if (x > 40 && x < 150) { x = 150; continue; }
      rect(g, x, top, w, h, "1");
      for (let y = top + 3; y < 172; y += 5) for (let i = x + 3; i < x + w - 3; i += 5) {
        const r = rnd();
        rect(g, i, y, 2, 2, r < 0.3 ? "7" : "c");
        if (r >= 0.3 && r < 0.36 && flick.length < 18) flick.push([i, y]);
      }
      x += w + 2 + Math.floor(rnd() * 6);
    }
    // the company tower in front
    rect(g, 56, 92, 82, 88, "e"); rect(g, 58, 94, 78, 86, "c");
    for (let y = 98; y < 176; y += 6) for (let x = 62; x < 132; x += 6) rect(g, x, y, 3, 3, rnd() < 0.45 ? "7" : "1");
    rect(g, 70, 74, 54, 18, "e"); rect(g, 71, 75, 52, 16, "1");
    textInto(g, "BRIGHTWATER", 97 - Math.floor(textW("BRIGHTWATER") / 2), 77, "7");
    textInto(g, "LOGISTICS", 97 - Math.floor(textW("LOGISTICS") / 2), 84, "7");
    rect(g, 96, 62, 1, 12, "b"); rect(g, 96, 61, 1, 1, "8");
    rect(g, 0, 176, W, 4, "e");
    // clouds: one 480-wide period drawn twice so the layer can loop
    const cg = grid(W * 2, 40);
    [[30, 10, 60], [150, 22, 44], [260, 6, 70], [380, 18, 52]].forEach(([x, y, w]) => [0, W].forEach((o) => {
      rect(cg, o + x, y, w, 4, "f"); rect(cg, o + x + 8, y - 3, w - 20, 3, "f"); rect(cg, o + x + 4, y + 4, w - 10, 2, "c");
    }));
    const bird = (f) => svg(rows(f ? [".....", "e.e.e", ".e.e."] : ["e...e", ".e.e.", "..e.."]), 1, f ? "fb" : "fa");
    return { sky: svg(g), clouds: svg(cg), flick, bird: bird(0) + bird(1) };
  }

  return { svg, cfo, lids, hand, paper, tray, desk, windowFrame, sill, sign, clock, clockHand, lamp, book, cashBox, coin, stamp, hud, logo,
    nameplate, keyboard, cfoHands, mug, phone, alarm, calendar, inkPad, hole, supplierLogo, speaker, city };
})();
