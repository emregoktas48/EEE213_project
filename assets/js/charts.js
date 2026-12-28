/* Animated 2D charts for the one-page story on index.md.
   No libraries: each <figure class="chart" data-chart="…" data-src="…json"> gets an SVG drawn
   from the JSON that code/numerical.py or code/model.py writes. When the chart scrolls into view
   its lines draw from left to right, points appear one by one and bars grow from zero (once).
   With "reduce motion" switched on in the system, everything is shown at once instead. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const css = getComputedStyle(document.documentElement);
  const C = (name, fallback) => (css.getPropertyValue(name).trim() || fallback);
  const COL = {
    ink: C("--ink", "#e4e8ea"), muted: C("--muted", "#9aa4ab"), rule: C("--rule", "#444b51"),
    ch1: C("--ch1", "#f2c230"), ch2: C("--ch2", "#2ec4b6"), ch3: C("--ch3", "#e45c9c"),
    euler: "#f08a3c", grey: "#6b757c", tp: ["#3aa59b", "#2ec4b6", "#a8ece5"],
  };
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // the page's text size grows on large screens (site.css); distances in the charts grow with it
  const unit = () => parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 * 1.1;
  let k = unit();

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  // "v_C" -> v with a real subscript C (no underscores on screen)
  function label(t, s) {
    String(s).split(/_(\w+)/).forEach((part, i) => {
      if (!part) return;
      if (i % 2) { const ts = el("tspan", { "baseline-shift": "sub", "font-size": "75%" }, t); ts.textContent = part; }
      else t.appendChild(document.createTextNode(part));
    });
    return t;
  }
  const sup = (n) => String(n).replace(/-/g, "\u207b").replace(/\d/g, (d) => "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079"[d]);

  /* How tall the chart may be so that its whole panel (heading, text, chart, caption)
     fits on one screen below the top bar. */
  function roomFor(fig) {
    const panel = fig.closest(".panel");
    if (!panel || window.innerWidth <= 860) return Infinity;
    const bar = document.querySelector(".topbar")?.offsetHeight || 0;
    const ps = getComputedStyle(panel), fs = getComputedStyle(fig);
    let used = parseFloat(ps.paddingTop) + parseFloat(ps.paddingBottom)
      + parseFloat(fs.paddingTop) + parseFloat(fs.paddingBottom) + parseFloat(fs.marginTop) + 2;
    [...panel.children].forEach((c) => {
      if (c === fig) return;
      const cs = getComputedStyle(c);
      used += c.offsetHeight + parseFloat(cs.marginTop) + parseFloat(cs.marginBottom);
    });
    const cap = fig.querySelector("figcaption");
    if (cap) used += cap.offsetHeight + parseFloat(getComputedStyle(cap).marginTop);
    return window.innerHeight - bar - used - 8;
  }

  /* ---------- a plot frame: scales, grid, axes, labels ---------- */
  function frame(fig, o) {
    const W = Math.max(280, fig.clientWidth - 2 * parseFloat(getComputedStyle(fig).paddingLeft || 0));
    const H = Math.round(Math.max(220, Math.min(W * 0.56, 560 * k, roomFor(fig))));
    const m = { l: (o.ml || 62) * k, r: (o.mr || 24) * k, t: 22 * k, b: 52 * k };
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", "aria-label": o.label });
    const scale = (lo, hi, a, b, log) => log
      ? (v) => a + (Math.log10(v) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo)) * (b - a)
      : (v) => a + (v - lo) / (hi - lo) * (b - a);
    const x = scale(o.x[0], o.x[1], m.l, W - m.r, o.xlog);
    const y = scale(o.y[0], o.y[1], H - m.b, m.t, o.ylog);
    const g = el("g", { class: "axes" }, svg);
    (o.xticks || []).forEach(([v, s]) => {
      if (o.xgrid !== false) el("line", { x1: x(v), x2: x(v), y1: m.t, y2: H - m.b, class: "grid" }, g);
      el("text", { x: x(v), y: H - m.b + 18 * k, "text-anchor": "middle", class: "tick" }, g).textContent = s;
    });
    (o.yticks || []).forEach(([v, s]) => {
      el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: "grid" }, g);
      el("text", { x: m.l - 8, y: y(v) + 4 * k, "text-anchor": "end", class: "tick" }, g).textContent = s;
    });
    el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, class: "axis" }, g);
    if (o.xlabel) label(el("text", { x: (m.l + W - m.r) / 2, y: H - 8 * k, "text-anchor": "middle", class: "label" }, g), o.xlabel);
    if (o.ylabel) label(el("text", { x: 14 * k, y: (m.t + H - m.b) / 2, "text-anchor": "middle", class: "label",
      transform: `rotate(-90 ${14 * k} ${(m.t + H - m.b) / 2})` }, g), o.ylabel);
    fig.insertBefore(svg, fig.firstChild);
    return { svg, x, y, W, H, m, plot: el("g", { class: "plot" }, svg) };
  }

  /* ---------- marks; each gets a start delay (ms) for the animation ---------- */
  function line(f, xs, ys, color, opt = {}) {
    const d = xs.map((v, i) => `${i ? "L" : "M"}${f.x(v).toFixed(1)},${f.y(ys[i]).toFixed(1)}`).join("");
    const p = el("path", { d, fill: "none", stroke: color, "stroke-width": (opt.w || 2.2) * k, class: "draw",
      "stroke-linejoin": "round", "stroke-linecap": "round" }, f.plot);
    if (opt.dash) p.setAttribute("data-dash", opt.dash);
    p.style.setProperty("--delay", `${opt.delay || 0}ms`);
    p.style.setProperty("--dur", `${opt.dur || 1400}ms`);
    return p;
  }
  function points(f, xs, ys, color, opt = {}) {
    const step = opt.step || 45;
    xs.forEach((v, i) => {
      const cx = f.x(v), cy = f.y(ys[i]), r = (opt.r || 4.2) * k;
      const s = opt.shape === "square"
        ? el("rect", { x: cx - r, y: cy - r, width: 2 * r, height: 2 * r }, f.plot)
        : el("circle", { cx, cy, r }, f.plot);
      s.setAttribute("class", "pop");
      s.setAttribute(opt.hollow ? "stroke" : "fill", color);
      if (opt.hollow) { s.setAttribute("fill", "none"); s.setAttribute("stroke-width", 1.8); }
      s.style.setProperty("--delay", `${(opt.delay || 0) + i * step}ms`);
    });
  }
  function text(f, s, x, y, color, opt = {}) {
    const t = el("text", { x, y, fill: color, "text-anchor": opt.anchor || "start", class: "note pop" }, f.plot);
    label(t, s);
    t.style.setProperty("--delay", `${opt.delay || 0}ms`);
    return t;
  }
  function vline(f, xv, opt = {}) {
    const p = el("line", { x1: f.x(xv), x2: f.x(xv), y1: f.m.t, y2: f.H - f.m.b, class: "marker pop" }, f.plot);
    p.style.setProperty("--delay", `${opt.delay || 0}ms`);
  }
  function legend(f, items, pos) {
    const g = el("g", { class: "legend" }, f.svg);
    let yy = pos === "bottom" ? f.H - f.m.b - (14 + 20 * (items.length - 1)) * k : f.m.t + 10 * k;
    items.forEach(([label, color, kind]) => {
      const xx = f.W - f.m.r - 165 * k;
      if (kind === "circle") el("circle", { cx: xx + 9 * k, cy: yy - 4 * k, r: 4 * k, fill: color }, g);
      else if (kind === "square") el("rect", { x: xx + 5 * k, y: yy - 8 * k, width: 8 * k, height: 8 * k, fill: "none", stroke: color, "stroke-width": 1.8 }, g);
      else if (kind === "box") el("rect", { x: xx + 2 * k, y: yy - 9 * k, width: 14 * k, height: 10 * k, fill: color, opacity: 0.85 }, g);
      else el("line", { x1: xx, x2: xx + 18 * k, y1: yy - 4 * k, y2: yy - 4 * k, stroke: color, "stroke-width": 2.4 }, g);
      el("text", { x: xx + 26 * k, y: yy, class: "tick legend-text" }, g).textContent = label;
      yy += 20 * k;
    });
  }
  function hbars(f, rows, opt = {}) {
    const show = opt.format || ((v) => v.toFixed(3));
    // rows: [label, value, color, yOffset]; bars grow from zero
    rows.forEach(([label, v, color, yc, h], i) => {
      const r = el("rect", { x: f.x(0), y: yc - h / 2, width: Math.max(0, f.x(v) - f.x(0)), height: h, fill: color, rx: 2, class: "grow" }, f.plot);
      r.style.setProperty("--delay", `${(opt.delay || 0) + i * (opt.step || 160)}ms`);
      const t = text(f, show(v), f.x(v) + 8 * k, yc + 4 * k, COL.ink, { delay: (opt.delay || 0) + i * (opt.step || 160) + 700 });
      t.classList.add("value");
      if (label) el("text", { x: f.m.l - 10, y: yc + 4 * k, "text-anchor": "end", class: "tick bar-label" }, f.plot).textContent = label;
    });
  }

  /* ---------- the six charts ---------- */
  const tAxis = { x: [0, 0.5], xticks: [0, 0.1, 0.2, 0.3, 0.4, 0.5].map((v) => [v, v.toFixed(1)]), xlabel: "time t (s)",
    y: [0, 5.2], yticks: [0, 1, 2, 3, 4, 5].map((v) => [v, String(v)]), ylabel: "capacitor voltage v_C (V)" };
  const NAMES = { "Dummy (median)": "Dummy (median)", "Linear (path-loss power law)": "Linear path loss", "k-NN": "k-NN", "SVR": "SVR", "Random forest": "Random forest", "Gradient boosting": "Gradient boosting" };

  const CHARTS = {
    "rc-curve"(fig, d) {
      const f = frame(fig, { ...tAxis, label: "Exact, Euler and RK4 capacitor voltage against time" });
      vline(f, d.t_question_s, { delay: 0 });
      text(f, "t = \u03c4", f.x(d.t_question_s) + 6 * k, f.m.t + 12 * k, COL.muted, { delay: 0 });
      line(f, d.t_exact, d.v_exact, COL.ink, { w: 2, dur: 1600 });
      points(f, d.t_euler, d.v_euler, COL.euler, { delay: 1500, step: 55 });
      points(f, d.t_rk4, d.v_rk4, COL.ch1, { shape: "square", hollow: true, r: 5.2, delay: 1500 + 26 * 55, step: 45 });
      legend(f, [["exact", COL.ink, "line"], ["Euler, h = 0.02 s", COL.euler, "circle"], ["RK4, h = 0.02 s", COL.ch1, "square"]], "bottom");
    },
    "rc-error"(fig, d) {
      const f = frame(fig, { label: "Error against step size for Euler and RK4, log scales", xlog: true, ylog: true, ml: 70,
        x: [0.002, 0.026], xticks: d.h.map((v) => [v, String(v)]), xlabel: "step size h (s)",
        y: [2e-10, 0.6], yticks: [-8, -6, -4, -2, 0].map((p) => [10 ** p, "10" + sup(p)]), ylabel: "|error| in v_C at t = 0.1 s (V)" });
      line(f, d.h, d.err_euler, COL.euler, { dur: 1100 });
      points(f, d.h, d.err_euler, COL.euler, { delay: 200, step: 250 });
      line(f, d.h, d.err_rk4, COL.ch1, { dur: 1100, delay: 1200 });
      points(f, d.h, d.err_rk4, COL.ch1, { shape: "square", hollow: true, r: 5, delay: 1400, step: 250 });
      const last = d.h.length - 1;
      text(f, `Euler, order ${d.order[0].toFixed(2)}`, f.x(d.h[0]) - 10 * k, f.y(d.err_euler[0]) - 12 * k, COL.euler, { anchor: "end", delay: 1000 });
      text(f, `RK4, order ${d.order[1].toFixed(2)}`, f.x(d.h[last]) + 12 * k, f.y(d.err_rk4[last]) + 18 * k, COL.ch1, { delay: 2300 });
    },
    "rc-band"(fig, d) {
      const f = frame(fig, { ...tAxis, label: "Capacitor voltage for the nominal capacitor and the plus or minus 20 percent tolerance band" });
      const t = d.t_exact, up = d.v_c_minus20, lo = d.v_c_plus20;
      const area = t.map((v, i) => `${i ? "L" : "M"}${f.x(v).toFixed(1)},${f.y(up[i]).toFixed(1)}`).join("") +
        t.slice().reverse().map((v, i) => `L${f.x(v).toFixed(1)},${f.y(lo[t.length - 1 - i]).toFixed(1)}`).join("") + "Z";
      const a = el("path", { d: area, fill: COL.ch3, opacity: 0.22, class: "wipe" }, f.plot);
      a.style.setProperty("--delay", "900ms");
      line(f, t, up, COL.ch3, { w: 1.4, delay: 900, dur: 1300 });
      line(f, t, lo, COL.ch3, { w: 1.4, delay: 900, dur: 1300 });
      line(f, t, d.v_exact, COL.ch1, { w: 2.6, dur: 1300 });
      vline(f, d.t_question_s, { delay: 2100 });
      const tx = f.x(d.t_question_s);
      // labels sit in the empty areas: above the band on the left, and below it on the right with thin leaders
      const wide = f.W > 640 * k;
      [[d.band_v[1], COL.ch3, `${d.band_v[1].toFixed(3)} V${wide ? " (C \u2212 20 %)" : ""}`, null],
       [d.result_v, COL.ch1, `${d.result_v.toFixed(5)} V${wide ? " (nominal C)" : ""}`, 2.2],
       [d.band_v[0], COL.ch3, `${d.band_v[0].toFixed(3)} V (C + 20 %)`, 1.4]].forEach(([v, c, s, at], i) => {
        const delay = 2300 + i * 250;
        if (at === null) text(f, s, tx - 12 * k, f.y(v) - 8 * k, c, { anchor: "end", delay });
        else {
          const lx = tx + (i === 1 ? 74 : 40) * k;
          const lead = el("line", { x1: tx, y1: f.y(v), x2: lx - 5 * k, y2: f.y(at), stroke: c, "stroke-width": 1.2 * k, class: "pop" }, f.plot);
          lead.style.setProperty("--delay", `${delay}ms`);
          text(f, s, lx, f.y(at) + 5 * k, c, { delay });
        }
        points(f, [d.t_question_s], [v], c, { r: 5, delay });
      });
    },
    "lora-lines"(fig, d) {
      const f = frame(fig, { label: "Mean received power in nanowatts against distance for three transmit powers", xlog: true, ylog: true, ml: 70,
        x: [5.5, 115], xticks: [6.25, 12.5, 25, 50, 100].map((v) => [v, String(v)]), xlabel: "distance (m), log scale",
        y: [0.01, 200], yticks: [0.01, 0.1, 1, 10, 100].map((v) => [v, String(v)]), ylabel: "received power (nW), log scale", mr: 96 });
      d.power_by_tp_nw.slice().reverse().forEach(({ tp, nw: ys }, i) => {
        const col = COL.tp[2 - i];
        line(f, d.distance_m, ys, col, { delay: i * 500, dur: 1500 });
        points(f, d.distance_m, ys, col, { r: 3.4, delay: i * 500, step: 90 });
        text(f, `sent: ${tp}`, f.x(d.distance_m.at(-1)) + 8 * k, f.y(ys.at(-1)) + 4 * k, col, { delay: i * 500 + 1500 });
      });
      const dip = d.distance_m.indexOf(56.25);
      if (dip >= 0) {
        vline(f, 56.25, { delay: 3000 });
        text(f, "56.25 m", f.x(56.25), f.m.t + 8 * k, COL.muted, { anchor: "middle", delay: 3000 });
      }
    },
    "lora-mae"(fig, d) {
      const names = Object.keys(d.test_mae);
      const f = frame(fig, { label: "Test MAE of the dummy and the five models", ml: 130, mr: 70, x: [0, 4],
        xticks: [0, 1, 2, 3, 4].map((v) => [v, String(v)]), xlabel: "test MAE (nW)", y: [0, 1] });
      const top = f.m.t + 14, gap = (f.H - f.m.b - top) / names.length;
      hbars(f, names.map((n, i) => [NAMES[n] || n, d.test_mae[n], n === d.chosen ? COL.ch2 : COL.grey, top + gap * (i + 0.5), Math.min(46 * k, gap * 0.6)]),
        { step: 260 });
    },
    "lora-unseen"(fig, d) {
      const names = Object.keys(d.test_mae).filter((n) => !/dummy/i.test(n));
      const f = frame(fig, { label: "Typical relative error at measured and at held-out distances", ml: 130, mr: 70, x: [0, 90],
        xticks: [0, 20, 40, 60, 80].map((v) => [v, String(v)]), xlabel: "typical (median) error, % of the true power", y: [0, 1] });
      const top = f.m.t + 6 * k, gap = (f.H - f.m.b - top) / names.length, h = Math.min(26 * k, gap * 0.34);
      const rows = [];
      names.forEach((n, i) => {
        const yc = top + gap * (i + 0.5);
        rows.push([NAMES[n] || n, d.cv_rel[n], COL.ch2, yc - h * 0.6, h]);
        rows.push(["", d.unseen_distance_rel[n], COL.ch3, yc + h * 0.6, h]);
      });
      hbars(f, rows, { step: 200, format: (v) => `${v.toFixed(1)} %` });
      legend(f, [["measured distance", COL.ch2, "box"], ["held-out distance", COL.ch3, "box"]]);
    },
  };

  /* ---------- set up: draw, measure path lengths, play when visible ---------- */
  function prepare(svg) {
    svg.querySelectorAll("path.draw").forEach((p) => {
      const L = Math.ceil(p.getTotalLength());
      p.style.setProperty("--len", L);
      if (p.dataset.dash) p.style.strokeDasharray = p.dataset.dash;
    });
  }
  function build(fig, data, played) {
    fig.querySelector(":scope > svg")?.remove();
    k = unit();
    try { CHARTS[fig.dataset.chart](fig, data); } catch (e) { console.error(e); return; }
    const svg = fig.querySelector("svg");
    prepare(svg);
    if (played || reduce) svg.classList.add("play", "instant");
  }

  const cache = {};
  const load = (src) => (cache[src] = cache[src] || fetch(src).then((r) => { if (!r.ok) throw new Error(src); return r.json(); }));

  const io = "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      const svg = e.target.querySelector("svg");
      if (svg) { requestAnimationFrame(() => svg.classList.add("play")); e.target.dataset.played = "1"; io.unobserve(e.target); }
    });
  }, { threshold: 0.6 }) : null;

  document.querySelectorAll("figure.chart[data-chart]").forEach((fig) => {
    load(fig.dataset.src).then((data) => {
      build(fig, data, !io);
      if (io) io.observe(fig);
      let w = fig.clientWidth, h = window.innerHeight, timer;
      const rebuild = () => { clearTimeout(timer); timer = setTimeout(() => build(fig, data, fig.dataset.played === "1"), 150); };
      new ResizeObserver(() => {
        if (Math.abs(fig.clientWidth - w) < 8) return;
        w = fig.clientWidth; rebuild();
      }).observe(fig);
      window.addEventListener("resize", () => { if (Math.abs(window.innerHeight - h) > 20) { h = window.innerHeight; rebuild(); } });
      // the formulas around the chart change height once KaTeX and the fonts are ready
      if (document.fonts) document.fonts.ready.then(() => { if (fig.dataset.played !== "1") build(fig, data, false); });
    }).catch(() => {
      const p = document.createElement("p");
      p.className = "chart-error";
      p.textContent = "The chart data could not be loaded. The same numbers are on the detail pages.";
      fig.insertBefore(p, fig.firstChild);
    });
  });

  // text blocks fade in once as they scroll into view
  const blocks = document.querySelectorAll(".reveal");
  if (reduce || !("IntersectionObserver" in window)) blocks.forEach((b) => b.classList.add("shown"));
  else {
    const ro = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("shown"); ro.unobserve(e.target); }
    }), { threshold: 0.12 });
    blocks.forEach((b) => ro.observe(b));
  }
})();
