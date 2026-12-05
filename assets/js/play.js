/* Las Rosas: the band submission form (play.html).
 *
 * With LR.submissions.endpoint set (a form service such as Formspree or Basin, or a Google Apps Script
 * web app), the form posts there and shows "Sent." Without one, it opens the visitor's email app
 * addressed to LR.submissions.email with everything filled in, and shows the same text to copy in
 * case no email app opens.
 */
(() => {
  const form = document.querySelector("[data-submit]");
  if (!form) return;
  const LR = window.LR || {};
  const cfg = LR.submissions || {};
  const to = cfg.email || LR.booking || "";
  const done = document.querySelector("[data-done]");
  const err = form.querySelector(".sub__error");
  const btn = form.querySelector('button[type="submit"]');
  const LABELS = {
    act: "Act", type: "Type", genre: "Genre", city: "Based in", members: "Members", set: "Set length",
    music: "Music", live: "Live video", instagram: "Instagram", dates: "Dates", draw: "Usual crowd",
    bill: "Bill", name: "Name", email: "Email", phone: "Phone", note: "Notes"
  };

  const fields = () => [...form.querySelectorAll("input, select, textarea")].filter((el) => el.name && el.name !== "_gotcha");
  const mark = (el, bad) => {
    const f = el.closest(".f");
    if (f) f.classList.toggle("is-bad", bad);
    el.setAttribute("aria-invalid", String(bad));
  };

  function validate() {
    let first = null;
    fields().forEach((el) => {
      if (el.type === "radio") return;
      const bad = !el.checkValidity();
      mark(el, bad);
      if (bad && !first) first = el;
    });
    const radios = [...form.querySelectorAll('input[name="type"]')];
    const picked = radios.some((r) => r.checked);
    radios[0].closest(".f").classList.toggle("is-bad", !picked);
    if (!picked && !first) first = radios[0];
    err.hidden = !first;
    if (first) first.focus();
    return !first;
  }

  // clear the red as soon as a field is fixed
  fields().forEach((el) => el.addEventListener(el.type === "radio" ? "change" : "input", () => {
    if (el.type === "radio") el.closest(".f").classList.remove("is-bad");
    else if (el.checkValidity()) mark(el, false);
  }));

  function collect() {
    const out = {};
    for (const [k, v] of new FormData(form).entries()) {
      if (k !== "_gotcha" && String(v).trim()) out[k] = String(v).trim();
    }
    return out;
  }
  const asText = (d) => Object.keys(LABELS).filter((k) => d[k]).map((k) => `${LABELS[k]}: ${d[k]}`).join("\n");

  function finish(text, viaEmail) {
    form.hidden = true;
    done.hidden = false;
    if (viaEmail) {
      done.querySelector("h2").textContent = "Almost."; // nothing is sent until they hit send in their email app
      done.querySelector("[data-done-text]").textContent =
        "Your email app should open with everything filled in. Hit send there and it goes to the booking inbox.";
      const wrap = done.querySelector("[data-copy-wrap]");
      wrap.hidden = false;
      wrap.querySelector("[data-copy-text]").textContent = text;
    }
    done.focus({ preventScroll: true });
    done.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (form.elements._gotcha && form.elements._gotcha.value) return; // a bot filled the hidden field
    if (!validate()) return;
    const d = collect();
    const text = `${asText(d)}\n\nSent from the Las Rosas website`;

    if (cfg.endpoint) {
      btn.disabled = true;
      try {
        const r = await fetch(cfg.endpoint, { method: "POST", headers: { Accept: "application/json" }, body: new FormData(form) });
        if (!r.ok) throw new Error(String(r.status));
        finish(text, false);
        return;
      } catch (_) {
        btn.disabled = false; // the service failed: fall back to email below
      }
    }
    const subject = `Band submission: ${d.act}${d.genre ? ` (${d.genre})` : ""}`;
    location.href = `mailto:${to}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(text)}`;
    finish(text, true);
  });

  const copy = document.querySelector("[data-copy]");
  if (copy) copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(document.querySelector("[data-copy-text]").textContent);
      copy.textContent = "Copied";
    } catch (_) {
      copy.textContent = "Select the text above to copy";
    }
  });
})();
