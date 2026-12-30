// Retention tools (account sync, Stack-0, quiz). Pure helpers are
// exported for tests; browser wiring runs only when a page opts in via
// [data-retention]. Recommendations use verified fields only:
// has_free_tier, card_required (null = unknown, never guessed),
// category, use_cases, access_type, trains_on_data_free, verified_at.
export const WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
export const LS_STACK = "freequota.stack.v1", LS_SESSION = "freequota.session.v1";

export function stack0(services, categories, { noCardOnly = false } = {}) {
  const picks = [], missing = [];
  for (const cat of categories) {
    const pool = services.filter(s => s.category === cat && s.has_free_tier &&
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

  if (kind === "stack0" || kind === "quiz") {
    const form = root.querySelector("form"), out = root.querySelector("[data-out]");
    if (kind === "stack0") {
      const cats = [...new Set(services.filter(s => s.has_free_tier).map(s => s.category))].sort();
      form.querySelector("[data-cats]").innerHTML = cats.map(c =>
        `<label style="display:inline-block;margin:2px 10px 2px 0"><input type="checkbox" name="cat" value="${esc(c)}"> ${esc(c)}</label>`).join("");
    } else {
      const uses = [...new Set(services.flatMap(s => s.use_cases || []))].sort();
      form.querySelector("[data-uses]").innerHTML = uses.map(u => `<option>${esc(u)}</option>`).join("");
    }
    form.addEventListener("submit", e => {
      e.preventDefault();
      const fd = new FormData(form);
      if (kind === "stack0") {
        const cats = fd.getAll("cat");
        if (!cats.length) { status.textContent = t("Pick at least one category.", "Elige al menos una categoría."); return; }
        const r = stack0(services, cats, { noCardOnly: fd.get("nocard") === "on" });
        out.innerHTML = `<h2>${t("Your $0/month stack", "Tu stack de 0 USD/mes")}</h2><ul>` +
          r.picks.map(p => row(p.service)).join("") + "</ul>" +
          (r.missing.length ? `<p>${t("No verified free option for", "Sin opción gratuita verificada para")}: ${r.missing.map(esc).join(", ")}</p>` : "") +
          `<p><small>${t("$0 while you stay inside each stated quota. Over-limit behaviour is shown on each service page when the official source states it; unknown is never guessed.", "0 USD mientras te mantengas dentro de cada cuota indicada. El comportamiento al superar el límite se muestra en cada ficha cuando la fuente oficial lo dice; lo desconocido nunca se inventa.")}</small></p>`;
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
