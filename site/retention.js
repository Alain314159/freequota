// Retention tools (account sync, Stack-0, quiz). Pure helpers are
// exported for tests; browser wiring runs only when a page opts in via
// [data-retention]. Recommendations use verified fields only:
// has_free_tier, card_required (null = unknown, never guessed),
// category, use_cases, access_type, trains_on_data_free, verified_at.
export const WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
export const LS_STACK = "freequota.stack.v1", LS_SESSION = "freequota.session.v1";

const TRIAL_RE = /trial|one-time|one time|valid (for )?(\d+|three|two|one) (day|week|month)|expires? (on|after)|winding down|ended \d{4}|does not reset|no reset|total [^.]*limit|lifetime (total|cap|credit)|until [^.]*used|no free tier for (the )?api|free app (plan|only)|app[- ]only/i;
export function isSustainableFree(s) {
  // A $0/month stack needs a recurring free tier: trials, one-time
  // credits and dated expiries are excluded, never relabelled.
  if (!s.has_free_tier) return false;
  const exp = String(s.expires || "");
  if (/\d{4}-\d{2}-\d{2}/.test(exp) && !/never/i.test(exp)) return false;
  return !TRIAL_RE.test(exp) && !TRIAL_RE.test(String(s.free_tier || ""));
}
const CAT_LABELS={ai:"AI",ci:"CI/CD",cms:"CMS",ocr:"OCR","tts-stt":"TTS/STT","llm-api":"LLM API","llm-chat":"LLM chat"};
export const categoryLabel = c => CAT_LABELS[c] || String(c).replace(/-/g," ").replace(/\b(ai|api|llm|cms|ocr|tts|stt|ci)\b/gi,m=>m.toUpperCase()).replace(/^./,ch=>ch.toUpperCase());
export function stack0(services, categories, { noCardOnly = false } = {}) {
  const picks = [], missing = [];
  for (const cat of categories) {
    const pool = services.filter(s => s.category === cat && isSustainableFree(s) &&
      (!noCardOnly || s.card_required === false))
      .sort((a, b) =>
        (a.card_required === false ? 0 : a.card_required === null ? 1 : 2) -
        (b.card_required === false ? 0 : b.card_required === null ? 1 : 2) ||
        String(b.verified_at).localeCompare(String(a.verified_at)) ||
        a.name.localeCompare(b.name));
    if (pool.length) picks.push({ category: cat, service: pool[0], alternatives: pool.slice(1, 4) });
    else missing.push(cat);
  }
  // $0 only while each pick stays inside its stated free quota; the
  // quota text itself is shown, over-limit behaviour is not invented.
  return { picks, missing, monthly_usd: 0 };
}
export function quiz(services, { useCase = "", noCardOnly = false, accessType = "", noTrain = false, limit = 8 } = {}) {
  return services.filter(s => s.has_free_tier &&
      (!useCase || (s.use_cases || []).includes(useCase)) &&
      (!noCardOnly || s.card_required === false) &&
      (!accessType || s.access_type === accessType) &&
      (!noTrain || s.trains_on_data_free === false))
    .map(s => ({ service: s, why: [
      useCase && `use case: ${useCase}`,
      s.card_required === false ? "no card required (verified)" :
        s.card_required === null ? "card requirement unknown (official page silent)" : "card required",
      `free tier verified ${s.verified_at}`,
    ].filter(Boolean) }))
    .sort((a, b) =>
      (a.service.card_required === false ? 0 : 1) - (b.service.card_required === false ? 0 : 1) ||
      String(b.service.verified_at).localeCompare(String(a.service.verified_at)))
    .slice(0, limit);
}
// Ceiling calculator: a need (category + amount + unit) is covered only
// by an explicit number in the verified free_tier text. Storage is never
// confused with RAM/bandwidth, MAU never with seats, and a need no
// verified ceiling reaches is reported as a gap, never rounded up.
export const CEILING_UNITS = ["storage-gb", "bandwidth-gb-month",
  "requests-day", "requests-month", "tokens-day", "tokens-month",
  "emails-day", "emails-month", "users", "mau", "projects"];
const NUM = String.raw`(\d[\d,]*(?:\.\d+)?)\s*(million|billion|[KM])?`;
const numVal = (n, suf) => parseFloat(String(n).replace(/,/g, "")) *
  ({ K: 1e3, M: 1e6, million: 1e6, billion: 1e9 }[suf] || 1);

export function parseCeilings(text) {
  const t = String(text || ""), out = [];
  const add = (unit, amount, raw) => {
    if (amount > 0) out.push({ unit, amount, raw: raw.trim() });
  };
  // GB-family: classify by the nearest keyword, so RAM/egress figures
  // never pose as storage (and vice versa).
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*(TB|TiB|GB|GiB|MB|MiB)\b`, "gi"))) {
    const gb = numVal(m[1], m[2]) *
      (/^T/i.test(m[3]) ? 1024 : /^M/i.test(m[3]) ? 1 / 1024 : 1);
    const after = t.slice(m.index + m[0].length, m.index + m[0].length + 45);
    if (/^-hours?\b/i.test(after)) continue; // GB-hours is compute, not storage
    const before = t.slice(Math.max(0, m.index - 30), m.index);
    const kw = /storage|disk|stored|ssd|\bblock\b|volume|database|data size|\bfiles?\b|bucket|\brows?\b|columnar|egress|bandwidth|transfer|traffic|ram|memory|sync/i;
    const am = after.match(kw);
    // The keyword must label this figure, not a later clause's.
    const a = am && !/[;,\d]/.test(after.slice(0, am.index)) ? am : null;
    // A keyword before the number counts only when it directly labels it
    // ("storage: 5 GB"), not when it belongs to an earlier clause.
    const b = [...before.matchAll(new RegExp(kw, "gi"))].pop();
    const bOk = b && !/[;,\d]/.test(before.slice(b.index + b[0].length));
    const word = (a ? a[0] : bOk ? b[0] : "").toLowerCase();
    if (/egress|bandwidth|transfer|traffic/.test(word)) {
      if (/month|\/mo\b/i.test(after + before)) add("bandwidth-gb-month", gb, m[0] + after.split(/[;,]/)[0]);
    } else if (word && !/ram|memory|sync/.test(word)) {
      add("storage-gb", gb, m[0] + after.split(/[;,]/)[0]);
    }
  }
  const period = [
    ["requests", String.raw`(?:CDN\s+|API\s+)?requests?`],
    ["tokens", String.raw`tokens?`],
    ["emails", String.raw`emails?(?:\s+sends?)?`],
  ];
  for (const [base, word] of period) {
    for (const m of t.matchAll(new RegExp(
        NUM + String.raw`\s*` + word + String.raw`\s*(?:/|per\s+)(day|month)\b`, "gi")))
      add(`${base}-${m[3].toLowerCase()}`, numVal(m[1], m[2]), m[0]);
    for (const m of t.matchAll(new RegExp(
        NUM + String.raw`\s+(monthly|daily)\s+` + word + String.raw`\b`, "gi")))
      add(`${base}-${m[3].toLowerCase() === "monthly" ? "month" : "day"}`,
        numVal(m[1], m[2]), m[0]);
  }
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*(?:monthly active users|MAU)\b`, "gi")))
    add("mau", numVal(m[1], m[2]), m[0]);
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*(?:user\s+)?(?:users|seats|members)(?![\w/])`, "gi"))) {
    if (/active\s*$/i.test(t.slice(Math.max(0, m.index - 8), m.index))) continue;
    add("users", numVal(m[1], m[2]), m[0]);
  }
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*projects?(?![\w-])`, "gi")))
    add("projects", numVal(m[1], m[2]), m[0]);
  for (const m of t.matchAll(
      /unlimited\s+(users|seats|members|projects|storage|requests|emails)\b/gi)) {
    const w = m[1].toLowerCase();
    if (w === "requests" || w === "emails")
      for (const p of ["day", "month"]) add(`${w}-${p}`, Infinity, m[0]);
    else add(w === "storage" ? "storage-gb" :
      w === "projects" ? "projects" : "users", Infinity, m[0]);
  }
  return out;
}

export function ceiling(services, needs, { noCardOnly = false } = {}) {
  const results = (needs || []).map(need => {
    const amount = Number(need?.amount);
    if (!need?.category || !CEILING_UNITS.includes(need.unit) ||
        !(amount > 0) || !isFinite(amount))
      return { need, status: "invalid" };
    const pool = services.filter(s => s.category === need.category &&
      s.has_free_tier && (!noCardOnly || s.card_required === false));
    const entries = pool.map(service => {
      const hits = parseCeilings(service.free_tier)
        .filter(c => c.unit === need.unit)
        .sort((a, b) => b.amount - a.amount);
      return hits.length ? { service, ceiling: hits[0] } : null;
    }).filter(Boolean).sort((a, b) =>
      (a.service.card_required === false ? 0 : a.service.card_required === null ? 1 : 2) -
      (b.service.card_required === false ? 0 : b.service.card_required === null ? 1 : 2) ||
      b.ceiling.amount - a.ceiling.amount ||
      String(b.service.verified_at).localeCompare(String(a.service.verified_at)));
    const covering = entries.filter(e => e.ceiling.amount >= amount)
      .map(e => ({ ...e, headroom: e.ceiling.amount - amount }));
    if (covering.length)
      return { need: { ...need, amount }, status: "covered",
        checked: pool.length, pick: covering[0],
        alternatives: covering.slice(1, 4) };
    const best = entries.slice().sort((a, b) =>
      b.ceiling.amount - a.ceiling.amount)[0] || null;
    return { need: { ...need, amount }, status: "gap", checked: pool.length,
      best, shortfall: best ? amount - best.ceiling.amount : null,
      reason: best ? "below-need" : "no-verified-ceiling" };
  });
  const covered = results.filter(r => r.status === "covered").length;
  const all = results.length > 0 && covered === results.length;
  // $0 is claimed only when every need is covered by a verified ceiling.
  return { results, covered, total: results.length,
    all_covered: all, monthly_usd: all ? 0 : null };
}
export function mergeFavorites(local, remote, max = 200) {
  return [...new Set([...(remote || []), ...(local || [])])].slice(0, max);
}

if (typeof document !== "undefined") {
  const root = document.querySelector("[data-retention]");
  if (root) init(root).catch(e => { root.querySelector("[data-status]").textContent = String(e.message || e); });
}
async function init(root) {
  const es = document.documentElement.lang === "es";
  const t = (en, esText) => es ? esText : en;
  const status = root.querySelector("[data-status]");
  const services = await (await fetch("/data/services.json")).json();
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const card = s => s.card_required === false ? t("no card", "sin tarjeta") :
    s.card_required === null ? t("card unknown", "tarjeta desconocida") : t("card required", "tarjeta requerida");
  const row = s => `<li><a href="/services/${esc(s.id)}/">${esc(s.name)}</a> — ${esc(s.free_tier)} <small>(${card(s)} · ${t("verified", "verificado")} ${esc(s.verified_at)} · <a href="${esc(s.source_url)}" rel="noopener">${t("official source", "fuente oficial")}</a>)</small></li>`;
  const kind = root.dataset.retention;

  if (kind === "ceiling") {
    const form = root.querySelector("form"), out = root.querySelector("[data-out]");
    const cats = [...new Set(services.filter(s => s.has_free_tier)
      .map(s => s.category))].sort();
    const unitLabel = {
      "storage-gb": t("GB storage", "GB de almacenamiento"),
      "bandwidth-gb-month": t("GB bandwidth/month", "GB de ancho de banda/mes"),
      "requests-day": t("requests/day", "peticiones/día"),
      "requests-month": t("requests/month", "peticiones/mes"),
      "tokens-day": t("tokens/day", "tokens/día"),
      "tokens-month": t("tokens/month", "tokens/mes"),
      "emails-day": t("emails/day", "correos/día"),
      "emails-month": t("emails/month", "correos/mes"),
      users: t("users/seats", "usuarios/asientos"),
      mau: t("monthly active users", "usuarios activos/mes"),
      projects: t("projects", "proyectos"),
    };
    const fmt = n => n === Infinity ? t("unlimited", "ilimitado") :
      Math.round(n * 100) / 100 >= 1000
        ? Math.round(n).toLocaleString(es ? "es" : "en")
        : String(Math.round(n * 100) / 100);
    const addRow = () => {
      const div = document.createElement("div");
      div.innerHTML =
        `<label>${t("Category", "Categoría")} <select name="cat">` +
        cats.map(c => `<option>${esc(c)}</option>`).join("") + `</select></label> ` +
        `<label>${t("I need", "Necesito")} <input name="amount" type="number" min="0" step="any" required style="width:7em"></label> ` +
        `<select name="unit" aria-label="${t("Unit", "Unidad")}">` +
        CEILING_UNITS.map(u => `<option value="${u}">${esc(unitLabel[u])}</option>`).join("") +
        `</select> <button type="button" data-del aria-label="${t("Remove need", "Quitar necesidad")}">×</button>`;
      div.querySelector("[data-del]").addEventListener("click", () => div.remove());
      form.querySelector("[data-needs]").append(div);
    };
    addRow(); addRow();
    form.querySelector("[data-add]").addEventListener("click", addRow);
    out.addEventListener("click", async e => {
      if (!e.target.closest("[data-copy-stack0]")) return;
      const st = out.querySelector("[data-copy-status]");
      try { await navigator.clipboard.writeText(location.href); if (st) st.textContent = t("Link copied.", "Enlace copiado."); }
      catch { if (st) st.textContent = location.href; }
    });
    form.addEventListener("submit", e => {
      e.preventDefault();
      const fd = new FormData(form);
      const needs = fd.getAll("cat").map((category, i) => ({
        category, amount: fd.getAll("amount")[i], unit: fd.getAll("unit")[i] }));
      if (!needs.length) { status.textContent = t("Add at least one need.", "Añade al menos una necesidad."); return; }
      const r = ceiling(services, needs, { noCardOnly: fd.get("nocard") === "on" });
      const ceilLine = e =>
        `${t("verified ceiling", "techo verificado")}: <strong>${fmt(e.ceiling.amount)} ${esc(unitLabel[e.ceiling.unit])}</strong> ` +
        `<small>(“${esc(e.ceiling.raw)}”)</small>`;
      out.innerHTML = `<h2>${r.all_covered
        ? t("Covered at $0/month", "Cubierto por 0 USD/mes")
        : t(`Covered ${r.covered}/${r.total} — the rest is an honest gap, not $0`,
            `Cubierto ${r.covered}/${r.total}: el resto es un hueco honesto, no 0 USD`)}</h2>` +
        r.results.map(x => {
          const head = `<h3>${esc(x.need.category)} · ${fmt(x.need.amount)} ${esc(unitLabel[x.need.unit] || x.need.unit)}</h3>`;
          if (x.status === "invalid")
            return head + `<p>${t("Enter an amount above zero.", "Escribe una cantidad mayor que cero.")}</p>`;
          if (x.status === "covered")
            return head + `<ul>${row(x.pick.service)}</ul><p>${ceilLine(x.pick)} · ` +
              `${t("headroom", "margen")}: ${fmt(x.pick.headroom)}</p>` +
              (x.alternatives.length ? `<p><small>${t("Also covers", "También cubre")}: ` +
                x.alternatives.map(a => `${esc(a.service.name)} (${fmt(a.ceiling.amount)})`).join(", ") +
                `</small></p>` : "");
          return head + (x.best
            ? `<p>${t("Gap", "Hueco")}: ${t("best verified ceiling checked", "mejor techo verificado revisado")} ` +
              `(${x.checked} ${t("free services", "servicios gratuitos")}) ${t("is", "es")} ` +
              `<strong>${fmt(x.best.ceiling.amount)} ${esc(unitLabel[x.need.unit])}</strong> ` +
              `${t("from", "de")} ${esc(x.best.service.name)} — ${t("short by", "faltan")} ${fmt(x.shortfall)}. ` +
              `${t("No verified free tier in this category covers this need; paying, splitting or lowering the need are the real options.",
                  "Ningún nivel gratuito verificado de esta categoría cubre esta necesidad; pagar, repartir o bajar la necesidad son las opciones reales.")}</p>`
            : `<p>${t("Gap", "Hueco")}: ${t("none of the", "ninguno de los")} ${x.checked} ` +
              `${t("verified free services in this category states a comparable ceiling in its official quota text, so coverage cannot be verified — check the service pages before assuming $0.",
                  "servicios gratuitos verificados de esta categoría indica un techo comparable en su cuota oficial, así que la cobertura no se puede verificar: revisa las fichas antes de asumir 0 USD.")}</p>`);
        }).join("") +
        `<p><small>${t("Only explicit numbers in the verified free-quota text count; storage, bandwidth, RAM, seats and monthly active users are never mixed. $0 holds inside the stated quota.",
          "Solo cuentan cifras explícitas del texto verificado de la cuota gratuita; almacenamiento, ancho de banda, RAM, asientos y usuarios activos nunca se mezclan. 0 USD vale dentro de la cuota indicada.")}</small></p>`;
      status.textContent = "";
    });
    return;
  }

  if (kind === "stack0" || kind === "quiz") {
    const form = root.querySelector("form"), out = root.querySelector("[data-out]");
    if (kind === "stack0") {
      const cats = [...new Set(services.filter(s => s.has_free_tier).map(s => s.category))].sort();
      form.querySelector("[data-cats]").innerHTML = cats.map(c =>
        `<label style="display:inline-block;margin:2px 10px 2px 0"><input type="checkbox" name="cat" value="${esc(c)}"> ${esc(categoryLabel(c))}</label>`).join("");
      // Shareable state: ?cats=llm-api,database&nocard=1 rebuilds the stack.
      const qp = new URLSearchParams(location.search);
      const asked = [...new Set((qp.get("cats") || "").split(",").map(c => c.trim()).filter(Boolean))];
      const wanted = asked.filter(c => cats.includes(c));
      const rejected = asked.filter(c => !cats.includes(c));
      wanted.forEach(c => { const box = form.querySelector(`input[name="cat"][value="${CSS.escape(c)}"]`); if (box) box.checked = true; });
      if (qp.get("nocard") === "1" && form.nocard) form.nocard.checked = true;
      if (rejected.length) {
        const warn = document.createElement("p");
        warn.setAttribute("role", "alert");
        warn.textContent = t("Unknown category in the link (ignored, no verified free tier there): ",
          "Categoría desconocida en el enlace (ignorada, sin nivel gratuito verificado ahí): ") + rejected.join(", ");
        form.before(warn);
      }
      if (wanted.length) setTimeout(() => form.requestSubmit(), 0);
    } else {
      const uses = [...new Set(services.flatMap(s => s.use_cases || []))].sort();
      form.querySelector("[data-uses]").innerHTML = uses.map(u => `<option>${esc(u)}</option>`).join("");
    }
    form.addEventListener("submit", e => {
      e.preventDefault();
      const fd = new FormData(form);
      if (kind === "stack0") {
        const cats = fd.getAll("cat");
        if (!cats.length) { const m=t("Pick at least one category first.","Elige al menos una categoría primero."); out.innerHTML=`<p role="alert">${esc(m)}</p>`; if(status)status.textContent=""; return; }
        const share = new URL(location.href);
        share.search = ""; share.searchParams.set("cats", cats.join(","));
        if (fd.get("nocard") === "on") share.searchParams.set("nocard", "1");
        history.replaceState(null, "", share);
        const r = stack0(services, cats, { noCardOnly: fd.get("nocard") === "on" });
        out.innerHTML = `<h2>${t("Your $0/month stack", "Tu stack de 0 USD/mes")}</h2><ul>` +
          r.picks.map(p => `<li><strong>${esc(categoryLabel(p.category))}:</strong> ${row(p.service).replace(/^<li>|<\/li>$/g,"")}</li>`).join("") + "</ul>" +
          (r.missing.length ? `<p>${t("No verified free option for", "Sin opción gratuita verificada para")}: ${r.missing.map(c => esc(categoryLabel(c))).join(", ")}</p>` : "") +
          `<p><button type="button" data-copy-stack0>${t("Copy share link", "Copiar enlace")}</button> <span data-copy-status role="status"></span></p>` +
          `<p><small>${t("Recurring free tiers only — trials and one-time credits are excluded. $0 while you stay inside each stated quota. Over-limit behaviour is shown on each service page when the official source states it; unknown is never guessed.", "0 USD mientras te mantengas dentro de cada cuota indicada. El comportamiento al superar el límite se muestra en cada ficha cuando la fuente oficial lo dice; lo desconocido nunca se inventa.")}</small></p>`;
      } else {
        const r = quiz(services, { useCase: fd.get("use"), noCardOnly: fd.get("nocard") === "on",
          accessType: fd.get("access"), noTrain: fd.get("notrain") === "on" });
        out.innerHTML = r.length ? `<h2>${t("Matches (verified fields only)", "Coincidencias (solo campos verificados)")}</h2><ul>` +
          r.map(x => row(x.service) + `<br><small>${x.why.map(esc).join(" · ")}</small>`).join("") + "</ul>"
          : `<p>${t("No verified match. Loosen a filter.", "Sin coincidencia verificada. Afloja un filtro.")}</p>`;
      }
      status.textContent = "";
    });
    return;
  }

  // Account page.
  const api = async (path, opts = {}) => {
    const session = localStorage.getItem(LS_SESSION);
    const r = await fetch(WORKER + path, { ...opts, headers: { "Content-Type": "application/json",
      ...(session ? { Authorization: "Bearer " + session } : {}), ...(opts.headers || {}) } });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || ("HTTP " + r.status));
    return d;
  };
  const localFavs = () => { try { return JSON.parse(localStorage.getItem(LS_STACK) || "[]"); } catch { return []; } };
  const params = new URLSearchParams(location.search);
  if (params.get("stack")) { // public stack view (opt-in only server-side)
    const d = await api("/api/account/stack/" + encodeURIComponent(params.get("stack")));
    root.querySelector("[data-out]").innerHTML = `<h2>${esc(d.stack.title)}</h2><ul>` +
      d.stack.services.map(s => row(s)).join("") + `</ul><p><small>${t("Public stack shared by its owner. Quotas verified on the dates shown.", "Stack público compartido por su dueño. Cuotas verificadas en las fechas mostradas.")}</small></p>`;
    return;
  }
  if (params.get("token")) {
    const d = await api("/api/account/session", { method: "POST", body: JSON.stringify({ token: params.get("token") }) });
    localStorage.setItem(LS_SESSION, d.session_token);
    history.replaceState(null, "", location.pathname);
    const merged = mergeFavorites(localFavs(), d.favorites);
    const synced = await api("/api/account/favorites", { method: "PUT", body: JSON.stringify({ favorites: merged }) });
    localStorage.setItem(LS_STACK, JSON.stringify(synced.favorites));
    status.textContent = t(`Signed in as ${d.email}. ${synced.favorites.length} favorites synced.`,
      `Sesión iniciada como ${d.email}. ${synced.favorites.length} favoritos sincronizados.`);
  }
  root.querySelector("[data-request]").addEventListener("submit", async e => {
    e.preventDefault(); const f = e.target;
    try {
      const d = await api("/api/account/request", { method: "POST", body: JSON.stringify({
        email: f.email.value, consent: f.consent.checked, favorites: localFavs(),
        locale: es ? "es" : "en", website: f.website.value }) });
      status.textContent = d.note;
    } catch (err) { status.textContent = err.message; }
  });
  root.querySelector("[data-sync]").addEventListener("click", async () => {
    try {
      const me = await api("/api/account/me");
      const merged = mergeFavorites(localFavs(), me.favorites);
      const synced = await api("/api/account/favorites", { method: "PUT", body: JSON.stringify({ favorites: merged }) });
      localStorage.setItem(LS_STACK, JSON.stringify(synced.favorites));
      status.textContent = t(`${synced.favorites.length} favorites synced for ${me.email}.`,
        `${synced.favorites.length} favoritos sincronizados para ${me.email}.`);
    } catch (err) { status.textContent = err.message; }
  });
  root.querySelector("[data-public]").addEventListener("submit", async e => {
    e.preventDefault(); const f = e.target;
    try {
      const d = await api("/api/account/public-stack", { method: "PUT", body: JSON.stringify({
        slug: f.slug.value, title: f.title.value, public: f.public.checked }) });
      root.querySelector("[data-readme]").value = d.stack.readme_markdown;
      status.textContent = d.stack.public
        ? t("Public stack is live. README card below.", "Stack público activo. Tarjeta README abajo.")
        : t("Stack saved as private.", "Stack guardado como privado.");
    } catch (err) { status.textContent = err.message; }
  });
  root.querySelector("[data-delete]").addEventListener("click", async () => {
    if (!confirm(t("Delete your account, favorites sync and public stack?", "¿Borrar tu cuenta, sincronización y stack público?"))) return;
    try { await api("/api/account", { method: "DELETE" }); localStorage.removeItem(LS_SESSION);
      status.textContent = t("Account deleted.", "Cuenta borrada."); }
    catch (err) { status.textContent = err.message; }
  });
}
