/* Small drawings for index.md: the RC circuit, one Euler and one RK4 step, and a sketch of each model.
   No libraries. The step sketches are real single steps of dv/dt = 1 - v from v = 0 with h = 1
   (the RC equation in units of V_S and tau), so Euler and RK4 land where the methods really land. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const css = getComputedStyle(document.documentElement);
  const C = (n) => css.getPropertyValue(n).trim();
  const INK = C("--ink"), MUTED = C("--muted"), RULE = "#6d767d", CH1 = C("--ch1"), CH2 = C("--ch2"), EULER = "#f08a3c";
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function svg(fig, w, h) {
    const label = fig.getAttribute("aria-label");
    const s = el("svg", { viewBox: `0 0 ${w} ${h}` });
    if (label) { s.setAttribute("role", "img"); s.setAttribute("aria-label", label); fig.removeAttribute("aria-label"); }
    else s.setAttribute("aria-hidden", "true");
    fig.insertBefore(s, fig.firstChild);
    return s;
  }
  // text with an optional subscript: "v_C" -> v with a small C
  function text(s, str, x, y, color, opt = {}) {
    const t = el("text", { x, y, fill: color, "font-size": opt.size || 15, "text-anchor": opt.anchor || "start", "font-weight": opt.weight || 500 }, s);
    str.split(/_(\w)/).forEach((part, i) => {
      if (part) el("tspan", i % 2 ? { dy: 4, "font-size": "72%" } : i ? { dy: -4 } : {}, t).textContent = part;
    });
    return t;
  }

  /* ---------- the circuit ---------- */
  function circuit(fig) {
    const s = svg(fig, 520, 370);
    const L = 80, R = 370, T = 80, B = 310, P1 = 160, P2 = 232;      // wires; capacitor plates at y = P1 and P2
    const wire = { fill: "none", stroke: INK, "stroke-width": 2.4, "stroke-linejoin": "round", "stroke-linecap": "round" };
    const zig = "l6,-11 l12,22 l12,-22 l12,22 l12,-22 l12,22 l6,-11";      // 72 wide

    const fill = el("rect", { x: R - 44, y: P2, width: 88, height: 0, fill: CH1, opacity: 0.28 }, s);
    el("path", { d: `M${L},${195 - 32}V${T}H130`, ...wire }, s);
    el("path", { d: `M178,${T}H222${zig}H${R}V${P1}`, ...wire }, s);
    el("path", { d: `M${R},${P2}V${B}H${L}V${195 + 32}`, ...wire }, s);
    el("circle", { cx: L, cy: 195, r: 32, ...wire }, s);
    text(s, "+", L, 187, INK, { anchor: "middle", size: 20 });
    text(s, "\u2212", L, 216, INK, { anchor: "middle", size: 20 });
    [P1, P2].forEach((y) => el("line", { x1: R - 48, x2: R + 48, y1: y, y2: y, stroke: INK, "stroke-width": 4.5, "stroke-linecap": "round" }, s));
    // switch: the arm turns about its left contact
    const arm = el("line", { x1: 130, x2: 178, y1: T, y2: T, stroke: INK, "stroke-width": 2.8, "stroke-linecap": "round" }, s);
    [130, 178].forEach((x) => el("circle", { cx: x, cy: T, r: 4.5, fill: C("--screen"), stroke: INK, "stroke-width": 2 }, s));

    text(s, "V_S = 5 V", L, 262, INK, { size: 17 }).setAttribute("x", L + 14);
    text(s, "R = 1 k\u03a9", 258, T - 26, INK, { anchor: "middle", size: 17 });
    text(s, "C = 100 \u00b5F", R + 60, P1 + 4, INK, { size: 17 });
    text(s, "v_C", R + 60, (P1 + P2) / 2 + 22, CH1, { size: 21, weight: 700 });
    text(s, "i", 334, T - 14, CH1, { size: 18, weight: 700 });
    el("path", { d: `M318,${T - 9}h34m-7,-5l7,5l-7,5`, fill: "none", stroke: CH1, "stroke-width": 1.8, transform: "translate(0,0)" }, s);

    // the path of the current, in two parts because no charge crosses the gap of the capacitor
    const paths = [`M${L},${195 - 32}V${T}H222${zig}H${R}V${P1}`, `M${R},${P2}V${B}H${L}V${195 + 32}`]
      .map((d) => el("path", { d, fill: "none", stroke: "none" }, s));
    const GAP = 34, dots = [];
    paths.forEach((p) => {
      const len = p.getTotalLength(), n = Math.floor(len / GAP);
      for (let k = 0; k < n; k++) dots.push({ p, len: n * GAP, at: k * GAP, c: el("circle", { r: 4.2, fill: CH1 }, s) });
    });
    const plus = [-32, -16, 0, 16, 32].map((dx) => [
      text(s, "+", R + dx, P1 + 19, CH1, { anchor: "middle", size: 17, weight: 700 }),
      text(s, "\u2212", R + dx, P2 - 7, CH1, { anchor: "middle", size: 17, weight: 700 })]);

    // x = time in units of tau (negative: switch still open)
    function show(x) {
      const open = Math.min(1, Math.max(0, -x / 0.25)), a = -open * 0.55;
      arm.setAttribute("x2", 130 + 48 * Math.cos(a)); arm.setAttribute("y2", T + 48 * Math.sin(a));
      const t = Math.max(0, x), v = 1 - Math.exp(-t), i = x > 0 ? Math.exp(-t) : 0;
      fill.setAttribute("height", (P2 - P1) * v); fill.setAttribute("y", P2 - (P2 - P1) * v);
      plus.forEach((pair, k) => { const o = Math.min(1, Math.max(0, v * 5.2 - k)); pair.forEach((q) => q.setAttribute("opacity", o)); });
      dots.forEach((d) => {
        const q = d.p.getPointAtLength((d.at + 420 * v) % d.len);      // charge moved = integral of i
        d.c.setAttribute("cx", q.x); d.c.setAttribute("cy", q.y);
        d.c.setAttribute("opacity", Math.min(1, i * 2.2));
      });
    }
    const TAU_MS = 1300;
    let run = 0;
    function play() {
      const me = ++run; let t0 = null;
      requestAnimationFrame(function step(now) {
        if (me !== run) return;
        if (t0 === null) t0 = now;
        const x = (now - t0 - 900) / TAU_MS;
        show(x);
        if (x < 6) requestAnimationFrame(step);
      });
    }
    if (reduce) { show(1); return; }
    show(-1);
    const again = document.createElement("button");
    again.type = "button"; again.className = "reset"; again.textContent = "Replay";
    again.addEventListener("click", () => { play(); again.blur(); });
    fig.appendChild(again);
    whenSeen(fig, play);
  }

  function whenSeen(node, fn) {
    if (!("IntersectionObserver" in window)) { fn(); return; }
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { io.disconnect(); fn(); } }), { threshold: 0.6 });
    io.observe(node);
  }

  /* ---------- one step of each method ---------- */
  const X = (t) => 34 + t * 330, Y = (v) => 184 - v * 160;
  const curve = (f, a, b, x, y) => Array.from({ length: 41 }, (_, k) => a + (b - a) * k / 40)
    .map((t, k) => `${k ? "L" : "M"}${x(t).toFixed(1)},${y(f(t)).toFixed(1)}`).join("");
  function stepFrame(fig) {
    const s = svg(fig, 440, 214);
    el("path", { d: `M${X(0)},${Y(1.08)}V${Y(0)}H${X(1.2)}`, fill: "none", stroke: RULE, "stroke-width": 1.2 }, s);
    el("line", { x1: X(1), x2: X(1), y1: Y(1.04), y2: Y(0), stroke: RULE, "stroke-dasharray": "3 5" }, s);
    text(s, "t", X(0), 206, MUTED, { anchor: "middle" }); text(s, "t + h", X(1), 206, MUTED, { anchor: "middle" });
    el("path", { d: curve((t) => 1 - Math.exp(-t), 0, 1.2, X, Y), fill: "none", stroke: INK, "stroke-width": 2 }, s);
    text(s, "exact", X(1.2), Y(1 - Math.exp(-1.2)) + 24, INK, { anchor: "end" });
    return s;
  }
  function eulerStep(fig) {
    const s = stepFrame(fig), end = 1, ex = 1 - Math.exp(-1);
    el("line", { x1: X(0), y1: Y(0), x2: X(1), y2: Y(end), stroke: EULER, "stroke-width": 2.6 }, s);
    el("line", { x1: X(1), x2: X(1), y1: Y(end) + 6, y2: Y(ex) - 2, stroke: EULER, "stroke-width": 2 }, s);
    el("circle", { cx: X(0), cy: Y(0), r: 5, fill: EULER }, s);
    el("circle", { cx: X(1), cy: Y(end), r: 6, fill: EULER }, s);
    text(s, "error", X(1) + 10, Y((end + ex) / 2) + 5, EULER, { weight: 650 });
  }
  function rk4Step(fig) {
    const s = stepFrame(fig), g = (v) => 1 - v, h = 1;
    const k1 = g(0), k2 = g(h / 2 * k1), k3 = g(h / 2 * k2), k4 = g(h * k3), v = h / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
    [[0, 0, k1, "k_1", -22, -8], [0.5, h / 2 * k1, k2, "k_2", -8, -16], [0.5, h / 2 * k2, k3, "k_3", 2, 26], [1, h * k3, k4, "k_4", -8, -14]].forEach(([t, y, k, name, dx, dy]) => {
      const d = 0.12;
      el("line", { x1: X(t - (t ? d : 0)), y1: Y(y - (t ? d * k : 0)), x2: X(t + d), y2: Y(y + d * k), stroke: CH1, "stroke-width": 3, "stroke-linecap": "round" }, s);
      el("circle", { cx: X(t), cy: Y(y), r: 3.6, fill: CH1 }, s);
      text(s, name, X(t) + dx, Y(y) + dy, CH1, { weight: 650 });
    });
    el("rect", { x: X(1) - 6, y: Y(v) - 6, width: 12, height: 12, fill: C("--screen"), stroke: CH1, "stroke-width": 2.4 }, s);
  }

  /* ---------- the dummy and the five models, on the same made-up points ---------- */
  const PTS = [[14, 18], [30, 15], [46, 30], [62, 22], [80, 38], [96, 36], [112, 52], [128, 74], [144, 50], [162, 60], [180, 66]];
  function model(kind) {
    return (fig) => {
      const s = svg(fig, 196, 92);
      const dots = () => PTS.forEach(([x, y]) => el("circle", { cx: x, cy: y, r: 3, fill: "#8b959c" }, s));
      const stroke = { fill: "none", stroke: CH2, "stroke-width": 2.6, "stroke-linejoin": "round", "stroke-linecap": "round" };
      if (kind === "knn") {
        const q = [104, 44];
        PTS.map((p) => [Math.hypot(p[0] - q[0], p[1] - q[1]), p]).sort((a, b) => a[0] - b[0]).slice(0, 5)
          .forEach(([, p]) => el("line", { x1: q[0], y1: q[1], x2: p[0], y2: p[1], stroke: CH2, "stroke-width": 1.8 }, s));
        dots();
        el("circle", { cx: q[0], cy: q[1], r: 5.5, fill: CH2 }, s);
        return;
      }
      dots();
      if (kind === "dummy") el("path", { d: "M6,42H190", ...stroke }, s);
      if (kind === "linear") el("path", { d: "M6,12L190,72", ...stroke }, s);
      if (kind === "svr") {
        const wave = "M6,14C40,16 60,24 88,38S118,66 136,64S164,54 190,66";
        el("path", { d: wave, fill: "none", stroke: CH2, "stroke-width": 20, opacity: 0.18 }, s);
        el("path", { d: wave, ...stroke }, s);
      }
      if (kind === "boosting") {
        el("path", { d: "M6,24H104V60H190", ...stroke, "stroke-width": 1.4, opacity: 0.5 }, s);
        el("path", { d: "M6,18H22V15H38V30H54V22H71V37H104V52H120V74H136V50H153V60H171V66H190", ...stroke }, s);
      }
      if (kind === "forest") el("path", { d: "M6,17H38V27H71V37H104V52H120V73H136V51H153V63H190", ...stroke }, s);
    };
  }

  const DRAW = { "rc-circuit": circuit, "euler-step": eulerStep, "rk4-step": rk4Step,
    "m-dummy": model("dummy"), "m-linear": model("linear"), "m-knn": model("knn"), "m-svr": model("svr"), "m-boosting": model("boosting"), "m-forest": model("forest") };
  document.querySelectorAll("figure.diagram[data-diagram]").forEach((fig) => DRAW[fig.dataset.diagram]?.(fig));
})();
