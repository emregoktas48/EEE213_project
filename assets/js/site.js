// Small layout helpers: formulas, the top bar, and some structure around the Markdown pages.
(function () {
  "use strict";
  const main = document.querySelector("main.page");
  if (!main) return;

  // 0. formulas: KaTeX turns \( … \) (in a sentence) and \[ … \] (on its own line) into typeset maths
  if (window.renderMathInElement) {
    renderMathInElement(main, {
      delimiters: [{ left: "\\[", right: "\\]", display: true }, { left: "\\(", right: "\\)", display: false }],
      throwOnError: false,
    });
  }

  // top bar height, so that each panel of the one-page story fills exactly one screen below it
  const bar = document.querySelector(".topbar");
  const setBar = () => document.documentElement.style.setProperty("--bar", `${bar.offsetHeight}px`);
  if (bar) { setBar(); window.addEventListener("resize", setBar); }

  // 1. top bar: on the one-page story, light up the section being read; elsewhere, nothing is "current"
  const links = [...document.querySelectorAll(".topbar nav a")];
  const sections = links.map((a) => document.getElementById(new URL(a.href).hash.slice(1))).filter(Boolean);
  if (sections.length && "IntersectionObserver" in window) {
    const so = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      links.forEach((a) => {
        if (new URL(a.href).hash === "#" + e.target.id) a.setAttribute("aria-current", "true");
        else a.removeAttribute("aria-current");
      });
    }), { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach((s) => so.observe(s));
  }

  // Page Down / Space and Page Up / Shift+Space move exactly one panel, like slides (large screens only).
  // A panel taller than the screen scrolls normally first.
  const panels = [...document.querySelectorAll("main > .panel, .story > .panel")];
  const slides = window.matchMedia("(min-width: 861px) and (min-height: 560px)");
  if (panels.length > 1) {
    let target = -1, until = 0;
    const barH = () => (bar ? bar.offsetHeight : 0);
    const nearest = () => {
      let best = 0, d = Infinity;
      panels.forEach((p, i) => { const q = Math.abs(p.getBoundingClientRect().top - barH()); if (q < d) { d = q; best = i; } });
      return best;
    };
    document.addEventListener("keydown", (e) => {
      if (!slides.matches || e.ctrlKey || e.altKey || e.metaKey) return;
      const space = e.key === " ";
      if (!space && e.key !== "PageDown" && e.key !== "PageUp") return;
      if (space && e.target.closest && e.target.closest("button, a, input, select, textarea")) return;
      const dir = e.key === "PageUp" || (space && e.shiftKey) ? -1 : 1;
      const now = performance.now(), at = now < until ? target : nearest();
      const box = panels[at].getBoundingClientRect();
      if (now >= until && dir > 0 && box.bottom > window.innerHeight + 12) return;
      if (now >= until && dir < 0 && box.top < barH() - 12) return;
      const next = at + dir;
      if (next < 0 || next >= panels.length) return;
      e.preventDefault();
      target = next; until = now + 700;
      const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.scrollTo({ top: panels[next].getBoundingClientRect().top + window.scrollY - barH(), behavior: calm ? "auto" : "smooth" });
    });
  }

  // 2. "Back to home" lines: the top bar already does this
  main.querySelectorAll(":scope > p").forEach((p) => {
    const a = p.querySelector("a");
    if (a && p.children.length === 1 && /home/i.test(p.textContent) && p.textContent.trim().length < 20) {
      p.remove();
    }
  });

  // 3. wide tables scroll sideways on small screens
  main.querySelectorAll("table").forEach((t) => {
    if (t.parentElement.classList.contains("table-scroll")) return;
    const wrap = document.createElement("div");
    wrap.className = "table-scroll";
    t.replaceWith(wrap);
    wrap.appendChild(t);
  });

  // 4. a paragraph holding only an image, followed by an italic caption, becomes a figure
  main.querySelectorAll("p > img").forEach((img) => {
    const p = img.parentElement;
    if (p.children.length !== 1 || p.textContent.trim() !== "") return;
    const fig = document.createElement("figure");
    const paper = document.createElement("div");
    paper.className = "paper";
    paper.appendChild(img);
    fig.appendChild(paper);
    const next = p.nextElementSibling;
    if (next && next.tagName === "P" && next.children.length === 1 && next.firstElementChild.tagName === "EM"
        && next.textContent.trim() === next.firstElementChild.textContent.trim()) {
      const cap = document.createElement("figcaption");
      cap.innerHTML = next.innerHTML;
      fig.appendChild(cap);
      next.remove();
    }
    p.replaceWith(fig);
  });

  // 5. limitation paragraphs and list items get the CH3 marker
  main.querySelectorAll("p, li").forEach((el) => {
    const first = el.firstElementChild;
    if (first && first.tagName === "STRONG" && /^limitation/i.test(first.textContent.trim())
        && el.textContent.trim().startsWith(first.textContent.trim())) {
      el.classList.add("limitation");
    }
  });
})();
