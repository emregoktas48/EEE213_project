// Interactive 3D views drawn on a plain <canvas>, no libraries.
//
// How it works, in three steps:
//   1. Every data point is scaled into a cube from -1 to 1 on each axis (x right, y up, z depth).
//   2. To draw a frame, each point is rotated by two angles (yaw about the vertical axis,
//      pitch about the horizontal axis) and then projected onto the screen with a simple
//      perspective division: screen size = scale * d / (d - depth).
//   3. Dragging changes the two angles and the frame is drawn again.
// The data come from figures/data/rc_surface.json (python code/numerical.py)
// and figures/data/lora_configs.json (python code/model.py).

(function () {
  "use strict";

  const COL = {
    ch1: "#f2c230", ch2: "#2ec4b6", ch3: "#e45c9c",
    ink: "#e4e8ea", muted: "#8e989f",
    grid: "rgba(228,232,234,0.09)", axis: "rgba(228,232,234,0.42)",
  };
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const START = { yaw: -0.62, pitch: 0.42 };

  // ---------- small helpers ----------
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const toUnit = (v, lo, hi) => ((v - lo) / (hi - lo)) * 2 - 1;
  function mix(a, b, t) { const A = rgb(a), B = rgb(b); return A.map((v, i) => Math.round(v + (B[i] - v) * t)); }
  function rgb(hex) { const h = hex.replace("#", ""); return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)); }
  const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  const fmt = (v, d) => v.toFixed(d).replace("-", "\u2212");

  // ---------- scene builders: turn the JSON into lines, points and axes ----------

  // RC charging: exact v_C(t) for each capacitance, as a wireframe surface.
  function rcSurface(d) {
    const T = d.t_s, Cs = d.c_uf, V = d.v_c;
    const tMax = T[T.length - 1], cLo = Cs[0], cHi = Cs[Cs.length - 1];
    const P = (t, c, v) => [toUnit(t, 0, tMax), toUnit(v, 0, 5), toUnit(c, cLo, cHi)];
    const yellow = rgb(COL.ch1);
    const lines = [], points = [], marks = [];

    Cs.forEach((c, i) => lines.push({ pts: T.map((t, j) => P(t, c, V[i][j])), color: yellow, alpha: 0.55, width: 1 }));
    T.forEach((t, j) => {
      if (j % 5 === 0) lines.push({ pts: Cs.map((c, i) => P(t, c, V[i][j])), color: yellow, alpha: 0.3, width: 1 });
    });
    const jq = T.findIndex((t) => Math.abs(t - d.t_question_s) < 1e-9);
    lines.push({ pts: Cs.map((c, i) => P(d.t_question_s, c, V[i][jq])), color: yellow, alpha: 1, width: 3 });

    Cs.forEach((c, i) => T.forEach((t, j) => points.push({
      p: P(t, c, V[i][j]), r: 0, tip: `t = ${fmt(t, 2)} s<br>C = ${fmt(c, 0)} \u00b5F<br>v<sub>C</sub> = ${fmt(V[i][j], 4)} V`,
    })));
    const iNom = Cs.findIndex((c) => Math.abs(c - 100) < 1e-9);
    marks.push({ p: P(d.t_question_s, Cs[0], d.band_v[1]), color: COL.ch3, label: `${fmt(d.band_v[1], 3)} V`, at: [0, -20, "center"] });
    marks.push({ p: P(d.t_question_s, Cs[Cs.length - 1], d.band_v[0]), color: COL.ch3, label: `${fmt(d.band_v[0], 3)} V`, at: [-12, -8, "right"] });
    if (iNom >= 0) marks.push({ p: P(d.t_question_s, 100, d.result_v), color: COL.ch1, label: `${fmt(d.result_v, 5)} V`, at: [-13, -11, "right"], big: true });

    return {
      lines, points, marks,
      axes: {
        x: { label: "t (s)", ticks: [0, 0.1, 0.2, 0.3, 0.4, 0.5].map((v) => [toUnit(v, 0, tMax), fmt(v, 1)]) },
        y: { label: "voltage (V)", ticks: [0, 1, 2, 3, 4, 5].map((v) => [toUnit(v, 0, 5), String(v)]) },
        z: { label: "C (\u00b5F)", ticks: [cLo, 100, cHi].map((v) => [toUnit(v, cLo, cHi), fmt(v, 0)]) },
      },
    };
  }

  // LoRa: one point per measured configuration; x = distance (log), z = transmit power (log), y = mean received power (log).
  function loraCloud(d) {
    const col = Object.fromEntries(d.columns.map((n, i) => [n, i]));
    const lo = Math.log10(6.25), hi = Math.log10(100);
    const yLo = -2, yHi = 2.4;                    // log10 of the power in nW: 0.01 to 250 nW
    const zLo = Math.log10(1.585), zHi = 2;       // log10 of the transmit power in mW
    const ramp = (sf) => {
      const t = (sf - 7) / 5;
      return t < 0.5 ? mix("#127a71", COL.ch2, t / 0.5) : mix(COL.ch2, "#d2f6f1", (t - 0.5) / 0.5);
    };
    const points = d.rows.map((r) => {
      const dist = r[col.distance_m], sf = r[col.sf], bw = r[col.bw_khz], tp = r[col.tp_mw], y = r[col.rx_power_nw];
      return {
        p: [toUnit(Math.log10(dist), lo, hi), toUnit(Math.log10(y), yLo, yHi), toUnit(Math.log10(tp), zLo, zHi)],
        r: 2.4, color: ramp(sf),
        tip: `${fmt(dist, 2)} m, SF${sf}, ${bw} kHz<br>sent ${tp === 1.585 ? 1.58 : tp} mW<br>received ${Number(y.toPrecision(3))} nW`,
      };
    });
    return {
      lines: [], points, marks: [],
      legend: { title: "SF", items: [7, 8, 9, 10, 11, 12].map((sf) => [String(sf), ramp(sf)]) },
      axes: {
        x: { label: "distance (m)", ticks: [6.25, 12.5, 25, 50, 100].map((v) => [toUnit(Math.log10(v), lo, hi), String(v)]) },
        y: { label: "received (nW)", ticks: [0.01, 0.1, 1, 10, 100].map((v) => [toUnit(Math.log10(v), yLo, yHi), String(v)]) },
        z: { label: "sent (mW)", ticks: [1.58, 15.85, 100].map((v) => [toUnit(Math.log10(v), zLo, zHi), String(v)]) },
      },
    };
  }

  const BUILDERS = { surface: rcSurface, cloud: loraCloud };

  // ---------- the view ----------
  function View(el, scene) {
    const canvas = document.createElement("canvas");
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", (el.getAttribute("aria-label") || "3D view") + ". Drag or use the arrow keys to rotate.");
    el.prepend(canvas);
    const ctx = canvas.getContext("2d");

    const tag = document.createElement("div");
    tag.className = "tag";
    tag.innerHTML = `<b>CH${el.dataset.ch}</b><span>${el.dataset.title || ""}</span>`;
    const reset = document.createElement("button");
    reset.type = "button"; reset.className = "reset"; reset.textContent = "Reset view";
    const tip = document.createElement("div");
    tip.className = "tip"; tip.hidden = true;
    el.append(tag, reset, tip);

    let yaw = START.yaw, pitch = START.pitch, touched = false, visible = false;
    let W = 0, H = 0, dpr = 1, unit = 1, projected = [];
    const small = el.closest(".channel") !== null;

    if (el.querySelector(".readout")) el.classList.add("has-readout");

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = canvas.clientWidth; H = canvas.clientHeight;
      unit = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 * 1.1;
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      draw();
    }

    // rotate (yaw about y, then pitch about x) and project with perspective
    function project(p) {
      const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
      const x1 = p[0] * cy + p[2] * sy;
      const z1 = -p[0] * sy + p[2] * cy;
      const y2 = p[1] * cp - z1 * sp;
      const z2 = p[1] * sp + z1 * cp;
      // seen from above, the box reaches about 2.3 scale units below its centre (front corner and
      // labels) but under 1 unit above it, so the centre sits above the middle of the screen
      const dist = 5.5, scale = Math.min(W * 0.22, H * 0.245);
      const f = dist / (dist - z2);
      return [W / 2 + x1 * f * scale, H * 0.4 - y2 * f * scale, z2];
    }

    function line(a, b, color, width) {
      ctx.strokeStyle = color; ctx.lineWidth = width;
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
    }

    // text grows with the page's text size; "halo" puts a dark edge around labels that sit on the data
    function text(str, at, color, align, size, halo) {
      ctx.fillStyle = color; ctx.textAlign = align || "center"; ctx.textBaseline = "middle";
      ctx.font = `${halo ? 650 : 400} ${(size || 11) * unit}px Archivo, system-ui, sans-serif`;
      if (halo) {
        ctx.strokeStyle = "#1d2124"; ctx.lineWidth = 5 * unit; ctx.lineJoin = "round";
        ctx.strokeText(str, at[0], at[1]);
      }
      ctx.fillText(str, at[0], at[1]);
    }

    function drawAxes() {
      const A = scene.axes;
      // floor grid at y = -1
      A.x.ticks.forEach(([u]) => line(project([u, -1, -1]), project([u, -1, 1]), COL.grid, 1));
      A.z.ticks.forEach(([u]) => line(project([-1, -1, u]), project([1, -1, u]), COL.grid, 1));
      // back wall grid at z = -1 for the vertical axis
      A.y.ticks.forEach(([u]) => line(project([-1, u, -1]), project([1, u, -1]), COL.grid, 1));
      // axis lines
      line(project([-1, -1, 1]), project([1, -1, 1]), COL.axis, 1.2);    // x along the front edge
      line(project([1, -1, -1]), project([1, -1, 1]), COL.axis, 1.2);    // z along the right edge
      line(project([-1, -1, -1]), project([-1, 1, -1]), COL.axis, 1.2);  // y at the back-left corner
      const fs = small ? 10 : 11;
      A.x.ticks.forEach(([u, s]) => text(s, project([u, -1.13, 1.1]), COL.muted, "center", fs));
      A.z.ticks.forEach(([u, s]) => text(s, project([1.3, -1.1, u]), COL.muted, "center", fs));
      A.y.ticks.forEach(([u, s]) => text(s, project([-1.12, u, -1.04]), COL.muted, "right", fs));
      text(A.x.label, project([0, -1.32, 1.3]), COL.ink, "center", fs + 1);
      text(A.z.label, project([1.55, -1.3, 0]), COL.ink, "center", fs + 1);
      text(A.y.label, project([-1, 1.18, -1]), COL.ink, "center", fs + 1);
    }

    function draw() {
      if (!W) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      drawAxes();

      // lines: depth-faded
      scene.lines.forEach((l) => {
        ctx.lineWidth = l.width; ctx.lineJoin = "round";
        for (let k = 1; k < l.pts.length; k++) {
          const a = project(l.pts[k - 1]), b = project(l.pts[k]);
          const fade = 0.55 + 0.45 * clamp((a[2] + 1.6) / 3.2, 0, 1);
          ctx.strokeStyle = rgba(l.color, l.alpha * fade);
          ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
        }
      });

      // points: far ones first, so near ones are drawn on top
      projected = scene.points.map((pt) => ({ pt, s: project(pt.p) }));
      const visiblePts = projected.filter((q) => q.pt.r > 0).sort((a, b) => a.s[2] - b.s[2]);
      visiblePts.forEach(({ pt, s }) => {
        const fade = 0.45 + 0.55 * clamp((s[2] + 1.6) / 3.2, 0, 1);
        ctx.fillStyle = rgba(pt.color, fade);
        ctx.beginPath(); ctx.arc(s[0], s[1], pt.r * (small ? 0.85 : 1), 0, Math.PI * 2); ctx.fill();
      });

      // marked values (result and tolerance band)
      scene.marks.forEach((m) => {
        const s = project(m.p);
        ctx.fillStyle = m.color; ctx.strokeStyle = "#1d2124"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(s[0], s[1], m.big ? 6 : 4.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
              });
      // labels last, so that no line or point covers them; each sits on the empty side of its point
      if (!small) scene.marks.forEach((m) => {
        const s = project(m.p), [dx, dy, align] = m.at;
        text(m.label, [s[0] + dx * unit, s[1] + dy * unit], m.color, align, m.big ? 14 : 12, true);
      });

      if (scene.legend && !small) {
        const items = scene.legend.items, gap = 32 * unit, x0 = W - 12 - items.length * gap, y0 = H - 22;
        text(scene.legend.title, [x0 - 14, y0], COL.muted, "right", 11);
        items.forEach(([label, c], i) => {
          ctx.fillStyle = rgba(c, 1);
          ctx.beginPath(); ctx.arc(x0 + i * gap, y0, 4.5, 0, Math.PI * 2); ctx.fill();
          text(label, [x0 + i * gap + 10, y0], COL.muted, "left", 10);
        });
      }
    }

    // ---------- interaction ----------
    let drag = null;
    canvas.addEventListener("pointerdown", (e) => {
      drag = { x: e.clientX, y: e.clientY, yaw, pitch };
      touched = true; tip.hidden = true;
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove", (e) => {
      if (drag) {
        yaw = drag.yaw + (e.clientX - drag.x) * 0.008;
        if (e.pointerType !== "touch") pitch = clamp(drag.pitch + (e.clientY - drag.y) * 0.006, 0.05, 1.25);
        draw();
        return;
      }
      if (e.pointerType === "touch") return;
      const r = canvas.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
      let best = null, bestD = 100;      // squared pixel distance: 10 px
      projected.forEach((q) => {
        const dx = q.s[0] - mx, dy = q.s[1] - my, d2 = dx * dx + dy * dy;
        if (d2 < bestD) { bestD = d2; best = q; }
      });
      if (best) {
        tip.innerHTML = best.pt.tip; tip.hidden = false;
        tip.style.left = `${best.s[0]}px`; tip.style.top = `${best.s[1]}px`;
        if (best.s[0] > W - 190) tip.style.transform = "translate(calc(-100% - 12px), -50%)";
        else tip.style.transform = "";
      } else tip.hidden = true;
    });
    const end = () => { drag = null; };
    canvas.addEventListener("pointerup", end);
    canvas.addEventListener("pointercancel", end);
    canvas.addEventListener("pointerleave", () => { tip.hidden = true; });
    canvas.addEventListener("dblclick", () => { yaw = START.yaw; pitch = START.pitch; draw(); });
    canvas.addEventListener("keydown", (e) => {
      const step = 0.08;
      if (e.key === "ArrowLeft") yaw -= step;
      else if (e.key === "ArrowRight") yaw += step;
      else if (e.key === "ArrowUp") pitch = clamp(pitch - step, 0.05, 1.25);
      else if (e.key === "ArrowDown") pitch = clamp(pitch + step, 0.05, 1.25);
      else return;
      e.preventDefault(); touched = true; draw();
    });
    reset.addEventListener("click", () => { yaw = START.yaw; pitch = START.pitch; draw(); });

    // one gentle sway until the visitor takes over; off for reduced motion
    let t0 = null;
    function sway(t) {
      if (touched || !visible) { t0 = null; return; }
      if (t0 === null) t0 = t;
      yaw = START.yaw + 0.38 * Math.sin((t - t0) / 3200);
      draw();
      requestAnimationFrame(sway);
    }
    new IntersectionObserver((entries) => {
      visible = entries[0].isIntersecting;
      if (visible && !touched && !reduceMotion) requestAnimationFrame(sway);
    }).observe(el);
    new ResizeObserver(resize).observe(el);
    resize();
  }

  // ---------- start every .scope on the page ----------
  document.querySelectorAll(".scope[data-viz]").forEach((el) => {
    const build = BUILDERS[el.dataset.viz];
    if (!build) return;
    fetch(el.dataset.src)
      .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then((d) => { const run = () => View(el, build(d)); document.fonts ? document.fonts.ready.then(run) : run(); })
      .catch(() => {
        el.classList.add("failed");
        const p = document.createElement("p");
        p.className = "tag";
        p.textContent = "The 3D view could not load its data file. The figures below show the same results.";
        el.append(p);
      });
  });
})();
