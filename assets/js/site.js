/* Las Rosas: shared behavior (menu, open-now status, hours board, events, reveals). */
(() => {
  const LR = window.LR;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const DAYS_LONG = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

  /* ---------- time in Miami ---------- */
  function miamiNow() {
    const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
      timeZone: LR.timezone, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23", weekday: "short"
    }).formatToParts(new Date()).map((p) => [p.type, p.value]));
    const y = +parts.year, m = +parts.month, d = +parts.day;
    return { y, m, d, dow: DAYS.indexOf(parts.weekday), h: +parts.hour + +parts.minute / 60, iso: `${parts.year}-${parts.month}-${parts.day}` };
  }
  const fmtHour = (h) => {
    const hh = ((Math.floor(h) % 24) + 24) % 24, mm = Math.round((h % 1) * 60);
    const ap = hh < 12 ? "AM" : "PM", h12 = hh % 12 || 12;
    return mm ? `${h12}:${String(mm).padStart(2, "0")} ${ap}` : `${h12} ${ap}`;
  };
  const range = (r) => `${fmtHour(r[0])} – ${fmtHour(r[1])}`;

  function status() {
    const now = miamiNow();
    const today = LR.hours[now.dow];
    const yest = LR.hours[(now.dow + 6) % 7];
    // still open from last night (after midnight)?
    if (yest && yest[1] > 24 && now.h < yest[1] - 24) return { open: true, text: `Open now · till ${fmtHour(yest[1])}` };
    if (today && now.h >= today[0] && now.h < today[1]) return { open: true, text: `Open now · till ${fmtHour(today[1])}` };
    if (today && now.h < today[0]) return { open: false, text: `Open tonight · ${range(today)}` };
    for (let k = 1; k <= 7; k++) {
      const d = (now.dow + k) % 7;
      if (LR.hours[d]) return { open: false, text: `Closed · opens ${k === 1 ? "tomorrow" : DAYS_LONG[d]} ${fmtHour(LR.hours[d][0])}` };
    }
    return { open: false, text: "Closed" };
  }
  function paintStatus() {
    const s = status();
    $$("[data-open-status]").forEach((el) => {
      el.classList.toggle("is-open", s.open);
      const t = $("[data-open-text]", el) || el;
      t.textContent = s.text;
    });
  }

  /* ---------- hours board ---------- */
  function paintBoard() {
    const now = miamiNow();
    $$("[data-hours-board]").forEach((board) => {
      const order = [1, 2, 3, 4, 5, 6, 0];
      board.innerHTML = order.map((d) => {
        const r = LR.hours[d];
        const today = d === now.dow;
        return `<div class="board__row${r ? "" : " is-closed"}${today ? " is-today" : ""}">
          <span class="d">${DAYS[d]}</span>
          <span class="t">${r ? range(r) : "Closed"}</span>
          <span class="s">${today ? "Tonight" : ""}</span>
        </div>`;
      }).join("");
    });
  }

  /* ---------- events ---------- */
  function isoOf(dt) { return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`; }
  function resolveEvents() {
    const now = miamiNow();
    const base = new Date(now.y, now.m - 1, now.d);
    return LR.events.map((e) => {
      if (e.date) return { ...e };
      // week 0 = this Mon–Sun week, week 1 = next week… anything already past rolls forward a week
      const monday = (now.dow + 6) % 7;
      let delta = ((e.dow + 6) % 7) - monday + 7 * (e.week || 0);
      if (delta < 0) delta += 7;
      const dt = new Date(base); dt.setDate(base.getDate() + delta);
      return { ...e, date: isoOf(dt) };
    }).map((e) => {
      const [y, m, d] = e.date.split("-").map(Number);
      const dt = new Date(y, m - 1, d);
      return { ...e, y, m, d, dow: dt.getDay(), past: e.date < now.iso, tonight: e.date === now.iso };
    }).sort((a, b) => (a.date < b.date ? -1 : 1));
  }
  const KIND = { live: "Live", dj: "DJ night", special: "Special", bar: "Bar night" };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function stub(e) {
    const tags = [`<span class="tag tag--kind">${e.tonight ? "Tonight" : KIND[e.kind] || e.kind}</span>`]
      .concat(e.past ? [`<span class="tag">Past</span>`] : []).join("");
    const meta = [
      e.doors && `<span>Doors <b>${esc(e.doors)}</b></span>`,
      e.price && `<span><b>${esc(e.price)}</b></span>`,
      e.past ? `<span>${MONTHS[e.m - 1]} ${e.d}, ${e.y}</span>` : ""
    ].filter(Boolean).join("");
    return `<article class="stub${e.past ? " stub--past" : ""}" data-kind="${e.kind}">
      <div class="stub__date" aria-hidden="true"><span class="dow">${DAYS[e.dow].toUpperCase()}</span><span class="day">${String(e.d).padStart(2, "0")}</span><span class="mon">${MONTHS[e.m - 1].toUpperCase()}</span></div>
      <div class="stub__body">
        <div class="stub__tags">${tags}</div>
        <h3>${esc(e.title)}</h3>
        <div class="stub__lineup">${e.lineup.map(esc).join(" · ")}</div>
        <p class="sr-only">${DAYS_LONG[e.dow]}, ${MONTHS_LONG[e.m - 1]} ${e.d}.</p>
        ${e.blurb ? `<p class="stub__blurb">${esc(e.blurb)}</p>` : ""}
        <div class="stub__meta">${meta}</div>
      </div>
    </article>`;
  }
  function paintEvents() {
    const all = resolveEvents();
    $$("[data-events]").forEach((box) => {
      const mode = box.dataset.events;
      const limit = +box.dataset.limit || 999;
      let list = mode === "past" ? all.filter((e) => e.past).reverse() : all.filter((e) => !e.past);
      list = list.slice(0, limit);
      if (box.hasAttribute("data-group")) {
        let html = "", cur = "";
        list.forEach((e) => {
          const key = `${MONTHS_LONG[e.m - 1]} ${e.y}`;
          if (key !== cur) { if (cur) html += "</div>"; html += `<h3 class="month" data-month>${key}</h3><div class="stubs stubs--grid">`; cur = key; }
          html += stub(e);
        });
        box.innerHTML = html + (cur ? "</div>" : "");
      } else {
        box.innerHTML = list.map(stub).join("");
      }
    });
    // filters (events page)
    const chips = $$("[data-filter]");
    chips.forEach((c) => c.addEventListener("click", () => {
      chips.forEach((x) => x.setAttribute("aria-pressed", String(x === c)));
      const f = c.dataset.filter;
      $$("[data-events='upcoming'] .stub").forEach((s) => (s.hidden = !(f === "all" || s.dataset.kind === f)));
      $$("[data-events='upcoming'] .stubs").forEach((g) => {
        const any = $$(".stub", g).some((s) => !s.hidden);
        g.hidden = !any;
        const h = g.previousElementSibling; if (h && h.matches("[data-month]")) h.hidden = !any;
      });
    }));
  }

  /* ---------- menu ---------- */
  const btn = $(".menu-btn");
  if (btn) {
    const set = (open) => { document.body.classList.toggle("menu-open", open); btn.setAttribute("aria-expanded", String(open)); };
    btn.addEventListener("click", () => set(!document.body.classList.contains("menu-open")));
    $$(".mobile-menu a").forEach((a) => a.addEventListener("click", () => set(false)));
    addEventListener("keydown", (e) => e.key === "Escape" && set(false));
  }

  /* ---------- header on plain pages ---------- */
  const header = $(".site-header");
  if (header && !$("[data-intro]")) {
    const onScroll = () => header.classList.toggle("is-solid", scrollY > 24);
    addEventListener("scroll", onScroll, { passive: true }); onScroll();
  }

  /* ---------- phones get the tall video, so give them its still too ---------- */
  if (matchMedia("(max-aspect-ratio: 4/5), (max-width: 900px)").matches) $$("video[data-poster-tall]").forEach((v) => (v.poster = v.dataset.posterTall));

  /* ---------- reveals + videos only play when seen ---------- */
  const io = new IntersectionObserver((entries) => entries.forEach((en) => {
    if (en.target.tagName === "VIDEO") { en.isIntersecting ? en.target.play().catch(() => {}) : en.target.pause(); return; }
    if (en.isIntersecting) { en.target.classList.add("is-in"); io.unobserve(en.target); }
  }), { rootMargin: "0px 0px -8% 0px" });
  $$(".reveal, video[data-autoplay]").forEach((el) => io.observe(el));

  /* ---------- fill shared facts ---------- */
  $$("[data-year]").forEach((el) => (el.textContent = new Date().getFullYear()));

  paintStatus(); paintBoard(); paintEvents();
  setInterval(paintStatus, 60 * 1000);
})();
