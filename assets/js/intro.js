/* Las Rosas: the scroll rose.
 * Scrubs the Blender render (200 frames) with the scroll position.
 * Petals fly in and assemble, the rose spins, the neon sign flickers on,
 * then the rose drops straight down and the homepage lands.
 */
(() => {
  const intro = document.querySelector("[data-intro]");
  if (!intro) return;
  const stage = intro.querySelector(".intro__stage");
  const canvas = intro.querySelector("canvas");
  const ctx = canvas.getContext("2d", { alpha: false });
  const hero = intro.querySelector(".hero");
  const loader = intro.querySelector(".loader");
  const bar = intro.querySelector(".loader__bar i");
  const cue = intro.querySelector(".scroll-cue");
  const skip = intro.querySelector(".skip-intro");
  const header = document.querySelector(".site-header");
  const poster = intro.querySelector(".intro__poster");
  const copies = [...intro.querySelectorAll("[data-frames]")].map((el) => ({
    el,
    f: el.dataset.frames.split(",").map(Number) // fade in f0→f1, out f2→f3
  }));

  const N = 200;
  const P_END = 0.9;                 // the last 10% of the scroll holds the final frame
  const HERO_IN = [178, 196];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  let set = null, frames = [], loadedCount = 0, generation = 0;
  let lastDrawn = -1, target = 0, needs = true, cw = 0, ch = 0;

  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

  function pickSet() {
    const w = stage.clientWidth, h = stage.clientHeight;
    const px = w * Math.min(window.devicePixelRatio || 1, 2);
    if (w / h < 0.9) return px > 1200 ? "m1440" : "m1080";
    return px > 2000 ? "d2560" : "d1920";
  }

  // coarse-to-fine: every 32nd frame first, then fill in, so scrubbing works right away
  function order() {
    const seen = new Set(), out = [];
    const add = (i) => { if (i >= 0 && i < N && !seen.has(i)) { seen.add(i); out.push(i); } };
    add(0); add(N - 1);
    for (const step of [32, 16, 8, 4, 2, 1]) for (let i = 0; i < N; i += step) add(i);
    return out;
  }

  function load(newSet) {
    set = newSet;
    const gen = ++generation;
    frames = new Array(N).fill(null);
    loadedCount = 0;
    lastDrawn = -1;
    const queue = order();
    let active = 0;
    const MAX = 6;
    const next = () => {
      if (gen !== generation) return;
      while (active < MAX && queue.length) {
        const i = queue.shift();
        const img = new Image();
        img.decoding = "async";
        active++;
        img.onload = () => {
          const done = () => {
            if (gen !== generation) return;
            frames[i] = img; loadedCount++; active--;
            progress(); needs = true; next();
          };
          img.decode ? img.decode().then(done, done) : done();
        };
        img.onerror = () => { active--; next(); };
        img.src = `assets/frames/${set}/f_${String(i + 1).padStart(4, "0")}.webp`;
      }
    };
    next();
  }

  let loaderTimer = null;
  function progress() {
    if (bar) bar.style.width = `${Math.round((loadedCount / N) * 100)}%`;
    const ready = frames[0] && (loadedCount >= 14 || loadedCount === N);
    if (ready && loader && !loader.classList.contains("is-done")) loader.classList.add("is-done");
    if (frames[0] && !loaderTimer) loaderTimer = setTimeout(() => loader && loader.classList.add("is-done"), 2500);
  }

  function size() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = stage.clientWidth, h = stage.clientHeight;
    if (Math.round(w * dpr) !== cw || Math.round(h * dpr) !== ch) {
      cw = canvas.width = Math.round(w * dpr);
      ch = canvas.height = Math.round(h * dpr);
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = "high";
      lastDrawn = -1;
    }
    const want = pickSet();
    if (want !== set && !reduce) load(want);
  }

  function nearest(i) {
    if (frames[i]) return i;
    for (let d = 1; d < N; d++) {
      if (i - d >= 0 && frames[i - d]) return i - d;
      if (i + d < N && frames[i + d]) return i + d;
    }
    return -1;
  }

  function draw() {
    const i = nearest(target);
    if (i < 0 || i === lastDrawn) return;
    const img = frames[i];
    const iw = img.naturalWidth, ih = img.naturalHeight;
    const s = Math.max(cw / iw, ch / ih);
    const dw = iw * s, dh = ih * s;
    ctx.drawImage(img, (cw - dw) / 2, (ch - dh) / 2, dw, dh);
    lastDrawn = i;
  }

  function update() {
    const r = intro.getBoundingClientRect();
    const span = r.height - stage.clientHeight;
    const p = span > 0 ? clamp(-r.top / span) : 1;
    const fFloat = 1 + clamp(p / P_END) * (N - 1); // 1..200
    target = Math.round(fFloat) - 1;

    for (const c of copies) {
      const [a, b, d, e] = c.f;
      const o = Math.min(smooth(a, b, fFloat), 1 - smooth(d, e, fFloat));
      c.el.style.opacity = o.toFixed(3);
      c.el.style.transform = `translateY(${((1 - o) * 16).toFixed(1)}px)`;
    }
    const h = smooth(HERO_IN[0], HERO_IN[1], fFloat);
    hero.style.opacity = h.toFixed(3);
    hero.classList.toggle("is-live", h > 0.5);
    hero.querySelectorAll(".hero__word").forEach((el, k) => {
      el.style.transform = `translateY(${((1 - h) * (k ? 40 : 60)).toFixed(1)}px)`;
    });
    if (cue) cue.style.opacity = (1 - smooth(4, 14, fFloat)).toFixed(3);
    if (skip) { const so = 1 - smooth(170, 182, fFloat); skip.style.opacity = so.toFixed(3); skip.style.pointerEvents = so < 0.1 ? "none" : "auto"; }
    if (header) {
      header.style.opacity = (0.55 + 0.45 * h).toFixed(3);
      header.classList.toggle("is-solid", r.bottom < 80);
    }
  }

  function tick() {
    if (needs) { update(); draw(); needs = false; }
    requestAnimationFrame(tick);
  }

  if (reduce) {
    // no scrubbing: show the final frame as a still and the homepage hero
    const portrait = stage.clientWidth / stage.clientHeight < 0.9;
    poster.style.backgroundImage = `url(assets/img/${portrait ? "hero-mobile" : "hero-desktop"}.jpg)`;
    poster.style.opacity = 1;
    hero.style.opacity = 1; hero.classList.add("is-live");
    copies.forEach((c) => (c.el.style.display = "none"));
    loader && loader.classList.add("is-done");
    cue && (cue.style.display = "none");
    skip && (skip.style.display = "none");
    return;
  }

  skip && skip.addEventListener("click", () => {
    const r = intro.getBoundingClientRect();
    const end = window.scrollY + r.top + (r.height - stage.clientHeight) * P_END + 4;
    window.scrollTo({ top: end, behavior: "auto" });
  });

  addEventListener("scroll", () => (needs = true), { passive: true });
  addEventListener("resize", () => { size(); needs = true; });
  addEventListener("orientationchange", () => setTimeout(() => { size(); needs = true; }, 250));
  size();
  requestAnimationFrame(tick);
})();
