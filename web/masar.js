/* Masar for JavaScript: the same shaping and layout as the Python tool.
 *
 *   const masar = createMasar(data);            // data = fonts/masar.json
 *   const {strokes, width, height} = masar.layout("سلام", {size: 10});
 *   // strokes: [{path: [["M",x,y],["L",x,y],["C",x1,y1,x2,y2,x,y]...], kind, line}] in mm
 *   const svg = masar.svg("سلام", {size: 10});
 */
function createMasar(font) {
  "use strict";
  const { glyphs: G, marks: M, letters: L, borrow, lamalef, harakat, others, mirror, clear: CLEAR } = font;
  const ASC = font.alefHeight, LINE = 1500, TATWEEL = "\u0640", ZWNJ = "\u200c", ZWJ = "\u200d";
  const IGNORED = new Set([ZWNJ, ZWJ, "\u200e", "\u200f", "\ufeff", "\u061c"]);
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

  const normalise = (t) =>
    Array.from(t, (c) => (/[\ufb50-\ufdff\ufe70-\ufefe]/.test(c) ? c.normalize("NFKC") : c)).join("").normalize("NFC");
  const missing = (t) => [...new Set(normalise(t))].filter(
    (c) => !(has(L, c) || has(harakat, c) || has(others, c) || IGNORED.has(c) || c === TATWEEL || /[\n\t\r]/.test(c))).sort();
  const form = (fam, f) => borrow[fam + "." + f] || fam + "." + f;
  const joining = (c) => (has(L, c) ? L[c][1] : c === TATWEEL || c === ZWJ ? "C" : "U");
  const first = { hamzaabove: 0, hamzabelow: 0, maddah: 0, shadda: 1 };
  const order = (ms) => ms.slice().sort((a, b) => (first[a] ?? 2) - (first[b] ?? 2));

  function shape(chars) {
    const base = [], marks = {};
    chars.forEach((c, i) => {
      if (!has(harakat, c)) { base.push(i); marks[i] = []; }
      else if (base.length) marks[base[base.length - 1]].push(harakat[c]);
    });
    const items = [];
    for (let k = 0; k < base.length; k++) {
      const i = base[k], c = chars[i], jt = joining(c);
      const before = k ? joining(chars[base[k - 1]]) : "U";
      const after = k + 1 < base.length ? joining(chars[base[k + 1]]) : "U";
      const right = "DRC".includes(jt) && "DC".includes(before);
      const left = "DC".includes(jt) && "DRC".includes(after);
      const own = order(marks[i]).map((m) => [m, 0]);
      const it = { index: i, marks: own, joinsRight: right, joinsLeft: left };
      if (has(L, c)) {
        const next = k + 1 < base.length ? chars[base[k + 1]] : "";
        if (c === "\u0644" && has(lamalef, next)) {
          it.glyph = lamalef[next] + (right ? ".fina" : ".isol");
          it.marks = own.concat(order(marks[base[k + 1]]).map((m) => [m, 1]));
          it.joinsLeft = false;
          k++;
        } else {
          const fam = L[c][0];
          it.glyph = fam === "hamza" ? "hamza" : form(fam, right ? (left ? "medi" : "fina") : left ? "init" : "isol");
        }
      } else if (c === TATWEEL) it.glyph = "tatweel";
      else if (has(others, c)) { it.glyph = others[c]; it.joinsRight = it.joinsLeft = false; }
      else continue;
      items.push(it);
    }
    return items;
  }

  // Bidi classes of the characters this font has, for a right-to-left line.
  const bidiClass = (c) => {
    if (/[0-9\u06f0-\u06f9]/.test(c)) return "EN";
    if (/[\u0660-\u0669\u066b\u066c]/.test(c)) return "AN";
    if (/[+\-\u2212]/.test(c)) return "ES";
    if (/[,.\/:\u060c\u00a0]/.test(c)) return "CS";
    if (/[%\u066a#$\u00b0]/.test(c)) return "ET";
    if (has(harakat, c)) return "NSM";
    if (/[\u0608\u060b\u060d\u061b-\u064a\u066d-\u06d5\u06e5\u06e6\u06ee\u06ef\u06fa-\u06ff\ufb50-\ufdff\ufe70-\ufefc]/.test(c)) return "AL";
    if (c === "\u200f") return "R";
    if (c === "\u200e") return "L";
    if (c === ZWNJ || c === ZWJ || c === "\ufeff") return "BN";
    return /\p{L}/u.test(c) ? "L" : "ON";
  };
  function levels(chars) {
    const cls = [];
    let strong = "R";
    for (const c of chars) {
      let t = bidiClass(c);
      if (t === "NSM") t = cls.length ? cls[cls.length - 1] : "R";
      else if (t === "AL" || t === "R" || t === "L") { strong = t; t = t === "L" ? "L" : "R"; }
      else if (t === "EN" && strong === "AL") t = "AN";
      cls.push(t);
    }
    for (let i = 1; i < cls.length - 1; i++) {
      const a = cls[i - 1];
      if (a === cls[i + 1] && ((cls[i] === "ES" && a === "EN") || (cls[i] === "CS" && (a === "EN" || a === "AN")))) cls[i] = a;
    }
    for (let i = 0; i < cls.length; i++) {
      if (cls[i] !== "ET") continue;
      let j = i;
      while (j < cls.length && cls[j] === "ET") j++;
      if ((i && cls[i - 1] === "EN") || (j < cls.length && cls[j] === "EN")) cls.fill("EN", i, j);
      i = j - 1;
    }
    strong = "R";
    cls.forEach((t, i) => {
      if (t === "L" || t === "R") strong = t;
      else if (t === "EN" && strong === "L") cls[i] = "L";
    });
    const side = { L: "L", R: "R", EN: "R", AN: "R" }, close = { "(": ")", "[": "]" };
    const stack = [], pairs = [];
    chars.forEach((c, i) => {
      if (side[cls[i]]) return;
      if (close[c]) stack.push([close[c], i]);
      else if (c === ")" || c === "]") for (let k = stack.length - 1; k >= 0; k--) {
        if (stack[k][0] === c) { pairs.push([stack[k][1], i]); stack.length = k; break; }
      }
    });
    for (const [a, b] of pairs.sort((p, q) => p[0] - q[0])) {
      const inside = cls.slice(a + 1, b).map((t) => side[t]).filter(Boolean);
      if (inside.includes("R")) cls[a] = cls[b] = "R";
      else if (inside.length) cls[a] = cls[b] = cls.slice(0, a).map((t) => side[t]).filter(Boolean).pop() || "R";
    }
    for (let i = 0; i < cls.length; i++) {
      if (side[cls[i]]) continue;
      let j = i;
      while (j < cls.length && !side[cls[j]]) j++;
      const a = i ? side[cls[i - 1]] : "R", b = j < cls.length ? side[cls[j]] : "R";
      cls.fill(a === b ? a : "R", i, j);
      i = j - 1;
    }
    return cls.map((t) => (t === "R" ? 1 : 2));
  }
  function shapeLine(text) {
    const chars = Array.from(normalise(text).replace(/^[ \t\r\n]+|[ \t\r\n]+$/g, "").replace(/\t/g, " "));
    const lv = levels(chars);
    const items = shape(chars.map((c, i) => (lv[i] === 1 && has(mirror, c) ? mirror[c] : c)));
    const out = [];
    let run = [];
    for (const it of items.reverse()) {
      if (lv[it.index] === 2) run.push(it);
      else { out.push(...run.reverse(), it); run = []; }
    }
    return out.concat(run.reverse());
  }

  // ---- paths
  const move = (p, k, dx, dy, flip) => p.map((c) => [c[0], ...c.slice(1).map((v, i) => (i % 2 ? (flip ? -k : k) * v + dy : k * v + dx))]);
  const last = (p) => p[p.length - 1].slice(-2);
  const near = (a, b) => Math.abs(a[0] - b[0]) < 0.01 && Math.abs(a[1] - b[1]) < 0.01;
  function dotPath(x, y, style) {
    const h = font.dot / 2;
    if (style === "dash") return [["M", x + h, y], ["L", x - h, y]];
    return [["M", x + h, y + h], ["L", x - h, y + h], ["L", x - h, y - h], ["L", x + h, y - h], ["L", x + h, y + h]];
  }
  function append(path, more) {
    more = more.slice(1);
    if (path[path.length - 1][0] === "L" && more.length && more[0][0] === "L" && path.length > 1) {
      const [x0, y0] = path[path.length - 2].slice(-2), [x1, y1] = last(path), [x2, y2] = more[0].slice(-2);
      const cross = (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1);
      if (Math.abs(cross) < 1e-6 && (x1 - x0) * (x2 - x1) + (y1 - y0) * (y2 - y1) > 0) path.pop();
    }
    path.push(...more);
  }
  function markStrokes(it) {
    const g = G[it.glyph], up = {}, down = {}, out = [];
    for (const [name, comp] of it.marks) {
      const m = M[name];
      let x, y;
      if (m.below) {
        const a = g.feet ? g.feet[comp] : g.bottom;
        x = a[0]; y = comp in down ? down[comp] : a[1] - CLEAR;
        down[comp] = y - m.height - CLEAR * 0.7;
      } else {
        const a = g.arms ? g.arms[comp] : g.top;
        x = a[0]; y = comp in up ? up[comp] : a[1] + CLEAR;
        up[comp] = y + m.height + CLEAR * 0.7;
      }
      for (const p of m.strokes) out.push(move(p, 1, x, y));
    }
    return out;
  }
  const advance = (items) => items.reduce((s, i) => s + G[i.glyph].adv, 0);

  function lineStrokes(items, { dots = "square", stretch = new Map(), spaces = 0, stitch = true } = {}) {
    let x = 0;
    const placed = items.map((it) => {
      x += stretch.get(it) || 0;
      const at = x;
      x += G[it.glyph].adv + (it.glyph === "space" ? spaces : 0);
      return [it, at];
    });
    const out = [];
    let word = { letter: [], dot: [], haraka: [] }, open = null;
    const flush = () => { out.push(...word.letter, ...word.dot, ...word.haraka); word = { letter: [], dot: [], haraka: [] }; };
    for (const [it, gx] of placed.reverse()) {
      if (it.glyph === "space") { flush(); open = null; continue; }
      const g = G[it.glyph];
      let tail = null;
      g.strokes.forEach((raw, n) => {
        const p = move(raw, 1, gx, 0);
        let s;
        if (!n && open && it.joinsRight && near(p[0].slice(1), last(open.path))) { append(open.path, p); s = open; }
        else { s = { path: p, kind: "letter" }; word.letter.push(s); }
        if (it.joinsLeft && near(last(p), [gx, 0])) tail = s;
      });
      const k = stretch.get(it) || 0;
      if (k && tail) append(tail.path, [["M", gx, 0], ["L", gx - k, 0]]);
      open = stitch ? tail : null;
      for (const [dx, dy] of g.dots) word.dot.push({ path: dotPath(gx + dx, dy, dots), kind: "dot" });
      for (const p of markStrokes(it)) word.haraka.push({ path: move(p, 1, gx, 0), kind: "haraka" });
    }
    flush();
    return [out, x];
  }

  function kashidaSlots(items) {
    const slots = [];
    let word = [];
    const pick = () => {
      let best = null;
      for (const it of word) {
        if (!it.joinsLeft) continue;
        const score = ["seen", "sheen", "sad", "dad"].includes(it.glyph.split(".")[0]) ? 2 : 1;
        if (!best || score >= best[0]) best = [score, it];
      }
      if (best && word.length > 1) slots.push(best[1]);
      word = [];
    };
    for (const it of items.slice().reverse()) it.glyph === "space" ? pick() : word.push(it);
    pick();
    return slots;
  }
  function wrap(text, width) {
    const lines = [];
    for (const para of text.split("\n")) {
      const words = para.split(/\s+/).filter(Boolean);
      let cur = words[0] || "", wrapped = !words.length;
      for (const w of words.slice(1)) {
        if (width && advance(shapeLine(cur + " " + w)) > width) { lines.push([cur, false]); cur = w; wrapped = true; }
        else cur += " " + w;
      }
      lines.push([cur, wrapped]);
    }
    return lines;
  }

  /** Text -> pen strokes in mm, y down. Same options as the command line. */
  function layout(text, { size = 10, width = null, align = "right", leading = null, dots = "square", kashida = false, stitch = true } = {}) {
    const k = size / ASC, step = leading ? leading / k : LINE, limit = width ? width / k : null;
    const rows = wrap(text, limit).map(([t, l]) => [shapeLine(t), l]);
    const full = limit || Math.max(1, ...rows.map(([r]) => advance(r)));
    const placed = [];
    rows.forEach(([items, isLast], n) => {
      const stretch = new Map(), room = full - advance(items);
      let spaces = 0;
      if (align === "justify" && room > 0 && !isLast) {
        const slots = kashida ? kashidaSlots(items) : [], gaps = items.filter((i) => i.glyph === "space").length;
        if (slots.length) slots.forEach((i) => stretch.set(i, room / slots.length));
        else if (gaps) spaces = room / gaps;
      }
      const [strokes, w] = lineStrokes(items, { dots, stretch, spaces, stitch });
      const dx = { right: full - w, justify: full - w, center: (full - w) / 2, left: 0 }[align];
      for (const s of strokes) placed.push({ path: move(s.path, 1, dx, -n * step), kind: s.kind, line: n });
    });
    if (!placed.length) return { strokes: [], width: 0, height: 0 };
    let top = -Infinity, bottom = Infinity, left = 0, right = full;
    for (const s of placed) for (const c of s.path) for (let i = 1; i < c.length; i += 2) {
      left = Math.min(left, c[i]); right = Math.max(right, c[i]);
      top = Math.max(top, c[i + 1]); bottom = Math.min(bottom, c[i + 1]);
    }
    for (const s of placed) s.path = move(s.path, k, -left * k, top * k, true);
    return { strokes: placed, width: (right - left) * k, height: (top - bottom) * k };
  }

  const num = (v) => String(+v.toFixed(3));
  const toD = (p) => p.map((c) => c[0] + c.slice(1).map(num).join(" ")).join("");
  const LAYERS = { letter: ["1 letters", "#000000"], dot: ["2 dots", "#c8102e"], haraka: ["3 harakat", "#0057b8"] };
  function svg(text, options = {}) {
    const { margin = 10, pen = 0.3, layers = false } = options;
    const { strokes, width, height } = layout(text, options);
    const w = num(width + 2 * margin), h = num(height + 2 * margin);
    const out = [`<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="${w}mm" height="${h}mm" viewBox="0 0 ${w} ${h}">`];
    for (const kind of layers ? ["letter", "dot", "haraka"] : [null]) {
      const chosen = strokes.filter((s) => !kind || s.kind === kind);
      if (!chosen.length) continue;
      const [label, colour] = kind ? LAYERS[kind] : ["1 text", "#000000"];
      out.push(`<g inkscape:groupmode="layer" inkscape:label="${label}" fill="none" stroke="${colour}" stroke-width="${num(pen)}" stroke-linecap="round" stroke-linejoin="round" transform="translate(${num(margin)} ${num(margin)})">`);
      for (const s of chosen) out.push(`<path d="${toD(s.path)}"/>`);
      out.push("</g>");
    }
    return out.concat("</svg>").join("\n") + "\n";
  }
  return { layout, svg, missing, shapeLine };
}
if (typeof module !== "undefined") module.exports = createMasar;
