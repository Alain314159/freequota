"use strict";
/* FreeQuota — search-first directory UI.
   No category buttons (product rule): one search box understands ES/EN task
   phrases ("quitar fondo", "transcribir audio", "learn english", ...),
   weighted ranking, AND->OR rescue, 60-card cap with show-more. */

const PAGE_SIZE = 24;
const MAX_COMPARE = 4;
const WORKER_URL = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
const ANALYTICS_URL = WORKER_URL + "/api/event";
const LS_STACK = "freequota.stack.v1";
const LS_LAST_VISIT = "freequota.lastVisit.v1";
const LS_SEEN_CHANGES = "freequota.seenChanges.v1";
const state = {
  services: [], loaded: false, loadError: false,
  cat: "all", q: "", nocard: false, card: "any", noexpire: false,
  free: "all", access: "all", table: false, view: "cards", use: "all", sort: "relevance",
  commercial: false, notrain: false, noads: false, nowatermark: false, catAll: false, country: "",
  lang: "en",             // ?lang=es keeps the results UI in Spanish
  includeUnknown: false,  // ?include_unknown=1: unknown decision values pass
  trayCollapsed: false,   // compare tray collapsed (mobile)
  shown: PAGE_SIZE,
  compare: [],            // service ids, max MAX_COMPARE, order = column order
  compareOpen: false,
  compareDiff: false,     // Only-differences toggle; survives rerenders, URL diff=1
  stack: [],              // favorite service ids (localStorage)
  sharedStack: null,      // ids from ?stack= (someone else's stack, not saved)
  stackOnly: false,
  changes: [],
  stackNotice: "",        // Mi Stack cap/truncation notice (never silent)
  linkNotice: "",         // unknown compare/stack ids in a shared link
  newChanges: [],         // unseen changes snapshot for this visit
};

/* Shared search core (site/search-core.js, loaded before app.js on the
   home page; required directly under Node tests). The Worker API/MCP
   runs a generated mirror of the same file, so web and API search
   cannot drift: phrases, intents, ranking, hidden unknowns. */
const FQSearch = (typeof module !== "undefined" && module.exports)
  ? require("./search-core.js") : globalThis.FQSearch;
const { parseQuery, scoreService, indexService, decisionKeywords,
  isNeverExpires, isTrialOffer, categoryLabel: coreCategoryLabel,
  useCaseLabel: coreUseCaseLabel, accessLabel, compareName,
  NAME_COLLATOR, stem, INTENT_LABELS, coreSearch } = FQSearch;

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/* Results-UI language: ?lang=es (arriving from /es/) keeps title, counts,
   empty state and basic chips in Spanish; service data stays as verified. */
const ES = () => state.lang === "es";
const t = (en, es) => (ES() ? es : en);
const categoryLabel = (c) => coreCategoryLabel(c, state.lang);
const useCaseLabel = (u) => coreUseCaseLabel(u, state.lang);

/* Only http/https URLs from the dataset may become links. */
function safeUrl(u) {
  if (!u || typeof u !== "string") return null;
  try {
    const url = new URL(u.trim());
    return url.protocol === "http:" || url.protocol === "https:" ? url.href : null;
  } catch { return null; }
}
function servicePath(s) {
  const id = String(s.id || "");
  return /^[a-z0-9][a-z0-9-]*$/i.test(id) ? `/services/${encodeURIComponent(id)}/` : "#";
}
function faviconUrl(s) {
  const u = safeUrl(s.url) || safeUrl(s.source_url);
  if (!u) return null;
  try {
    const host = new URL(u).hostname;
    return host ? `https://www.google.com/s2/favicons?domain=${encodeURIComponent(host)}&sz=64` : null;
  } catch { return null; }
}
function reportErrorUrl(s) {
  const title = `[data] Wrong info: ${s.name || s.id || "service"}`;
  const body = [
    `Service: ${s.name || ""} (${s.id || ""})`,
    `Page: https://freequota.pages.dev${servicePath(s)}`,
    "",
    "What is wrong? (free limit / card required / expiry / models / other)",
    "",
    "What should it say, and where did you see it? (link to the official page helps a lot)",
  ].join("\n");
  return `https://github.com/Alain314159/freequota/issues/new?title=${encodeURIComponent(title)}&body=${encodeURIComponent(body)}`;
}

/* ---------- analytics: aggregate only, no cookies, no PII, fail silently ---------- */
function sendEvent(type, extra) {
  try {
    // Shared analytics.js owns consent/cookie/session/DNT; without it
    // (unit tests, blocked script) events are simply not sent.
    if (typeof window !== "undefined" && window.FQTrack) window.FQTrack(type, extra);
  } catch { /* analytics must never break the page */ }
}
let searchZeroTimer = null;
let searchZeroSentFor = "";
let searchTimer = null;
let searchSentFor = "";
function noteSearch(query) {
  const q = String(query || "").trim().toLowerCase().slice(0, 80);
  if (!q || q === searchSentFor) return;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    if (state.loaded && state.q.trim().toLowerCase().slice(0, 80) === q &&
        searchServices().list.length > 0) {
      searchSentFor = q;
      sendEvent("search", { query: q });
      const n = searchServices().list.length;
      sendEvent("search_result_bucket", { key: n === 1 ? "1" : n <= 5 ? "2-5" : n <= 20 ? "6-20" : "21+" });
    }
  }, 1200);
}
function noteSearchZero(query) {
  const q = String(query || "").trim().toLowerCase().slice(0, 80);
  if (!q || q === searchZeroSentFor) return;
  clearTimeout(searchZeroTimer);
  searchZeroTimer = setTimeout(() => {
    // Re-check: only report if the query still yields nothing.
    if (state.loaded && state.q.trim().toLowerCase().slice(0, 80) === q &&
        searchServices().list.length === 0) {
      searchZeroSentFor = q;
      sendEvent("search_zero", { query: q });
      sendEvent("search_result_bucket", { key: "0" });
    }
  }, 1200);
}

/* ---------- localStorage (guarded: private mode / file:// must not throw) ---------- */
function lsGet(key) {
  try { return typeof localStorage !== "undefined" ? localStorage.getItem(key) : null; }
  catch { return null; }
}
function lsSet(key, value) {
  try { if (typeof localStorage !== "undefined") localStorage.setItem(key, value); }
  catch { /* storage full/blocked: feature degrades to session-only */ }
}
function lsJson(key, fallback) {
  try { const v = JSON.parse(lsGet(key) || "null"); return v == null ? fallback : v; }
  catch { return fallback; }
}
/* Corrupt/wrong-shape localStorage (a number, object, string from an
   older version) must never crash init: only arrays of strings pass. */
function lsJsonArray(key) {
  const v = lsJson(key, []);
  return Array.isArray(v) ? v.filter(x => typeof x === "string") : [];
}

/* ---------- compare + Mi Stack: pure helpers (unit-testable) ---------- */
const ID_RE = /^[a-z0-9][a-z0-9-]*$/i;
function parseIdList(raw, max) {
  if (!raw) return [];
  const out = [];
  for (const part of String(raw).split(",")) {
    const id = part.trim().toLowerCase();
    if (ID_RE.test(id) && !out.includes(id)) out.push(id);
    if (max && out.length >= max) break;
  }
  return out;
}
/* Toggle an id in the compare selection. Returns {list, added, full}. */
function toggleCompare(list, id) {
  if (list.includes(id)) return { list: list.filter((x) => x !== id), added: false, full: false };
  if (list.length >= MAX_COMPARE) return { list: list.slice(), added: false, full: true };
  return { list: [...list, id], added: true, full: false };
}
const MAX_STACK = 200; // same cap as account sync: local never holds
// more than the account can keep, so sync cannot silently overwrite.
function toggleStackInfo(list, id) {
  if (list.includes(id))
    return { list: list.filter((x) => x !== id), added: false, removed: true, full: false };
  if (list.length >= MAX_STACK)
    return { list: list.slice(), added: false, removed: false, full: true };
  return { list: [...list, id], added: true, removed: false, full: false };
}
function toggleStack(list, id) { return toggleStackInfo(list, id).list; }
/* Stable id for a changes.json entry (entries carry no id of their own). */
function changeId(c) {
  const raw = `${c.date || ""}|${c.service_id || c.service || ""}|${c.summary || ""}`;
  let h = 5381;
  for (let i = 0; i < raw.length; i++) h = ((h << 5) + h + raw.charCodeAt(i)) >>> 0;
  return h.toString(36);
}
/* Unseen = not in the seen set. First visit (no lastVisit) reports none:
   everything is baseline, not "new". */
function unseenChanges(changes, seenIds, lastVisit) {
  if (!lastVisit) return [];
  const seen = new Set(seenIds || []);
  return (changes || []).filter((c) => !seen.has(changeId(c)));
}
const byId = (id) => state.services.find((s) => s.id === id) || null;
const activeStackIds = () => state.sharedStack || state.stack;

const yesNo = (v) => (v === true ? t("Yes", "Sí") : v === false ? "No"
  : t("unknown", "no consta"));
const unknownText = () => t("unknown", "no consta");
/* Trial/credit label for cards/table: an explicit offer_type wins, then the
   no-recurring-tier trial text, then a trial/one-time component inside an
   otherwise recurring free tier ("includes"). Never a bare check mark. */
function trialLabel(s) {
  const offer = String(s.offer_type || "").toLowerCase();
  if (/trial|credit|one[-_ ]?(time|off)|promo|package/.test(offer))
    return s.has_free_tier === true && !/only/.test(offer) ? "includes" : "only";
  if (isTrialOffer(s)) return "only";
  let text = `${s.free_tier || ""} ${s.expires || ""}`.toLowerCase();
  text = text.replace(/\b(no|not|without|never|n't)\s+(free\s+)?(trial|credits?|one[- ]time|one[- ]off|signup credits?|welcome credits?)\b/g, " ")
             .replace(/\bno (credit )?card (required )?(for|to start)( the)? trial\b/g, " trial ");
  if (s.has_free_tier === true &&
      /\b(free trial|trial only|one[- ]time|one[- ]off|signup credits?|welcome credits?|new[- ]user credits?)\b/.test(text))
    return "includes";
  return null;
}
const freeTierText = (s) => {
  const text = s.free_tier || "—";
  if (s.has_free_tier !== false) return text;
  if (/^no (recurring )?free tier/i.test(text)) return text; // never duplicate
  return isTrialOffer(s)
    ? t("No recurring free tier. One-time trial/credit: ",
        "Sin nivel gratuito recurrente. Prueba/crédito único: ") + text
    : t("No recurring free tier. ", "Sin nivel gratuito recurrente. ") + text;
};
/* Rows of the side-by-side comparison: [label, value(service)].
   Missing dataset values read "unknown"/"—", never invented. */
const statusLabel = (s) => s.service_status === "closed"
  ? t("Closed — service shut down", "Cerrado — servicio clausurado")
  : s.service_status === "winding_down"
  ? t("Winding down / closed to new users", "Cerrando / cerrado a usuarios nuevos")
  : null;
/* Lite rows omit notes/benchmark/regions/... until enrichment lands:
   an absent key is "not loaded yet", never "—" (which reads as none)
   and never unknown. Raw dataset field names never reach the UI. */
const litePending = (s, k) => !(k in s)
  ? t("loading details…", "cargando detalles…") : null;
const FIELD_LABELS = { card_required: ["card requirement", "requisito de tarjeta"],
  expires: ["expiry", "vencimiento"], paid_from: ["paid-from price", "precio de pago"],
  free_tier: ["free tier", "nivel gratuito"], tagline: ["tagline", "descripción"],
  category: ["category", "categoría"], access_type: ["access", "acceso"],
  verified_at: ["verification date", "fecha de verificación"],
  url: ["website", "web"], source_url: ["official source", "fuente oficial"] };
const fieldLabel = (k) => { const v = FIELD_LABELS[k];
  return v ? t(v[0], v[1]) : String(k).replace(/_/g, " "); };
const COMPARE_ROWS = [
  [() => t("Service status", "Estado del servicio"),
   (s) => litePending(s, "service_status") || statusLabel(s) ||
     t("open (no closure recorded)", "abierto (sin cierre registrado)")],
  [() => t("Category", "Categoría"), (s) => categoryLabel(s.category)],
  [() => t("Use cases", "Usos"),
   (s) => (s.use_cases || []).map(useCaseLabel).join(", ") || "—"],
  [() => t("Offer type", "Tipo de oferta"), (s) => ({
      recurring_free: t("recurring free tier", "nivel gratuito recurrente"),
      finite_free: t("finite free quota (does not renew)",
                     "cuota gratuita finita (no se renueva)"),
      trial_credit: t("trial/credit only", "solo prueba/crédito"),
      one_time_package: t("one-time package only", "solo paquete único"),
      paid_only: t("paid only, no free tier",
                   "solo de pago, sin nivel gratuito"),
      unknown: s.has_free_tier === false
        ? t("no free tier (offer kind unknown)",
            "sin nivel gratuito (tipo de oferta desconocido)")
        : unknownText() }[s.offer_type] ||
      (s.offer_type ? String(s.offer_type).replace(/_/g, " ") : unknownText()))],
  [() => t("Free tier", "Nivel gratuito"), freeTierText],
  [() => t("Free models", "Modelos gratuitos"), (s) => litePending(s, "free_models") || s.free_models || "—"],
  [() => t("Paid models", "Modelos de pago"), (s) => litePending(s, "paid_models") || s.paid_models || "—"],
  [() => "Benchmark", (s) => litePending(s, "benchmark") || s.benchmark || "—"],
  [() => t("Quality tier", "Nivel de calidad"),
   (s) => s.quality_tier ? String(s.quality_tier).replace(/_/g, " ") : unknownText()],
  [() => t("Terms score (not quota size)",
           "Puntuación de condiciones (no tamaño de cuota)"),
   (s) => s.generosity_score == null ? t("not scored", "sin puntuar") :
    `${s.generosity_score}/100${s.generosity_provisional ? t(" (provisional)", " (provisional)") : ""} · ${t("coverage", "cobertura")} ${s.generosity_coverage == null ? unknownText() : Math.round(s.generosity_coverage * 100) + "%"}`],
  [() => t("Listing completeness", "Completitud de la ficha"),
   (s) => s.listing_completeness_percent == null ? unknownText() :
    `${s.listing_completeness_percent}%${(s.listing_completeness_missing||[]).length ? t(" (missing: ", " (falta: ")+(s.listing_completeness_missing||[]).map(fieldLabel).join(", ")+")" : ""}`],
  [() => t("Best for", "Ideal para"), (s) => litePending(s, "best_for") || s.best_for || "—"],
  [() => t("Regions", "Regiones"), (s) => litePending(s, "regions") || s.regions || unknownText()],
  [() => t("Card required", "Pide tarjeta"), (s) => yesNo(s.card_required)],
  [() => t("Expires", "Vencimiento"), (s) => s.expires || unknownText()],
  [() => t("Paid from", "Pago desde"), (s) => s.paid_from || unknownText()],
  [() => t("Commercial use on free", "Uso comercial en el nivel gratuito"),
   (s) => yesNo(s.commercial_use_free)],
  [() => t("Trains on your free data", "Entrena con tus datos gratuitos"),
   (s) => yesNo(s.trains_on_data_free)],
  [() => t("Ads on free tier", "Anuncios en el nivel gratuito"),
   (s) => yesNo(s.ads_free_tier)],
  [() => t("Watermark on free exports", "Marca de agua en exportaciones gratuitas"),
   (s) => yesNo(s.watermark_free)],
  [() => t("Access", "Acceso"),
   (s) => accessLabel(s) === "unknown" ? unknownText() : accessLabel(s)],
  [() => t("Specialty", "Especialidad"),
   (s) => s.specialty === "generalist" ? t("generalist", "generalista")
     : s.specialty === "specialist" ? t("specialist", "especialista")
     : s.specialty || unknownText()],
  [() => t("Context window", "Ventana de contexto"),
   (s) => litePending(s, "context_window") || s.context_window || "—"],
  [() => t("Notes", "Notas"), (s) => litePending(s, "notes") || s.notes || "—"],
  [() => t("Decision notes", "Notas de decisión"),
   (s) => litePending(s, "decision_notes") || s.decision_notes || "—"],
  [() => t("Verified", "Verificado"), (s) => s.verified_at || "—"],
];
/* [{label, values:[...], differs}] — differs when not all values are equal. */
function compareRows(services) {
  return COMPARE_ROWS.map(([label, fn]) => {
    const values = services.map((s) => String(fn(s)));
    return { label: typeof label === "function" ? label() : label,
             values, differs: new Set(values).size > 1 };
  });
}
function compareTableHtml(services) {
  const head = services.map((s) => {
    const fav = faviconUrl(s);
    return `<th scope="col"><div class="compare-head">
      ${fav ? `<img class="card-favicon favicon" src="${esc(fav)}" alt="" width="24" height="24" loading="lazy" referrerpolicy="no-referrer">` : ""}
      <a href="${esc(servicePath(s))}">${esc(s.name)}</a>
      <button type="button" class="icon-btn" data-compare-remove="${esc(s.id)}"
        aria-label="${t("Remove", "Quitar")} ${esc(s.name)} ${t("from comparison", "de la comparación")}" title="${t("Remove", "Quitar")}">×</button>
    </div><div class="compare-tagline">${esc(s.tagline || "")}</div></th>`;
  }).join("");
  const rows = compareRows(services).map((r) => `
    <tr class="${r.differs ? "differs" : ""}"${state.compareDiff && !r.differs ? " hidden" : ""}>
      <th scope="row">${esc(r.label)}${r.differs ? ` <span class="diff-mark" title="${t("Values differ", "Los valores difieren")}">≠</span>` : ""}</th>
      ${r.values.map((v) => `<td>${esc(v)}</td>`).join("")}
    </tr>`).join("");
  return `<table class="compare-table"><thead><tr><th scope="col"><span class="sr-only">${t("Field", "Campo")}</span></th>${head}</tr></thead><tbody>${rows}</tbody></table>`;
}

/* Web search = shared coreSearch over the loaded dataset with the UI
   filter state as opts (identical logic to the Worker API/MCP). */
let _searchCache = { key: null, services: null, result: null };
function searchServices(opts = {}) {
  const cacheKey = JSON.stringify([state.q, state.cat, state.card, state.nocard,
    state.noexpire, state.free, state.access, state.use, state.commercial,
    state.notrain, state.noads, state.nowatermark, state.country,
    state.includeUnknown, state.sort, state.stackOnly,
    state.stackOnly ? activeStackIds() : null, opts, state.services.length]);
  if (_searchCache.key === cacheKey && _searchCache.services === state.services)
    return _searchCache.result;
  const result = coreSearch(state.services, {
    q: state.q, cat: state.cat, card: state.card, nocard: state.nocard,
    noexpire: state.noexpire, free: state.free, access: state.access,
    use: state.use, commercial: state.commercial, notrain: state.notrain,
    noads: state.noads, nowatermark: state.nowatermark,
    country: state.country, includeUnknown: state.includeUnknown,
    sort: state.sort,
    stackIds: state.stackOnly ? activeStackIds() : null, ...opts });
  _searchCache = { key: cacheKey, services: state.services, result };
  return result;
}

/* ---------- cards ---------- */
function qualityBadge(s) {
  if (!s.quality_tier) return "";
  if (s.is_free_model_benchmarked === true)
    return `<span class="badge quality" title="${t("The benchmarked model is the free one","El modelo del benchmark es el gratuito")}">${t("Quality","Calidad")}: ${esc(s.quality_tier)} · ${t("free model benchmarked","modelo gratuito medido")}</span>`;
  if (s.is_free_model_benchmarked === false)
    return `<span class="badge warn quality" title="${t("The benchmark describes a paid/flagship model, not the free tier","El benchmark describe un modelo de pago/insignia, no el nivel gratuito")}">${t("Quality","Calidad")}: ${esc(s.quality_tier)} · ${t("flagship/paid benchmark","benchmark de pago/insignia")}</span>`;
  return `<span class="badge warn quality" title="${t("Whether the benchmarked model is the free one is unknown","No consta si el modelo del benchmark es el gratuito")}">${t("Quality","Calidad")}: ${esc(s.quality_tier)} · ${t("benchmark: free model unknown","benchmark: modelo gratuito no consta")}</span>`;
}
function badges(s) {
  const b = [];
  const st = statusLabel(s);
  if (st) b.push(`<span class="badge warn">${esc(st)}</span>`);
  b.push(`<span class="badge">${esc(categoryLabel(s.category))}</span>`, `<span class="badge">${accessLabel(s) === "unknown" ? unknownText() : accessLabel(s)}</span>`);
  // Specialty only when it says something: generalists anywhere, specialists
  // only among LLM/app general-purpose tools (elsewhere it is the routine case).
  if (s.specialty === "generalist") b.push(`<span class="badge">${t("Generalist","Generalista")}</span>`);
  else if (s.specialty === "specialist" && (s.category === "llm-api" || s.category === "ai-app")) {
    b.push(`<span class="badge">${t("Specialist","Especialista")}</span>`);
  }
  const q = qualityBadge(s);
  if (q) b.push(q);
  const trial = trialLabel(s);
  b.push(s.has_free_tier === false
    ? `<span class="badge warn">${trial === "only" ? t("Trial/credit only · no recurring free tier", "Solo prueba/crédito · sin nivel gratuito recurrente") : t("No recurring free tier", "Sin nivel gratuito recurrente")}</span>`
    : s.offer_type === "finite_free"
    ? `<span class="badge warn">${t("Finite free quota · does not renew", "Cuota gratuita finita · no se renueva")}</span>`
    : `<span class="badge good">${t("Free tier", "Nivel gratuito")}</span>`);
  if (s.has_free_tier !== false && trial)
    b.push(`<span class="badge warn">${trial === "only" ? t("Trial/credit only","Solo prueba/crédito") : t("Includes trial/credit","Incluye prueba/crédito")}</span>`);
  if (s.card_required === false) b.push(`<span class="badge good">${t("No card", "Sin tarjeta")}</span>`);
  else if (s.card_required === true) b.push(`<span class="badge warn">${t("Card required", "Tarjeta requerida")}</span>`);
  else b.push(`<span class="badge unknown">${t("Card: unknown", "Tarjeta: no consta")}</span>`);
  if (s.expires) {
    const never = isNeverExpires(s);
    // Long expiry prose duplicates the quota line as a giant pill: shorten.
    const date = (s.expires.match(/20\d\d-\d\d-\d\d/) || [])[0];
    const label = never ? t("Never expires", "Nunca vence")
      : s.expires.length <= 32 ? s.expires
      : date ? `${t("Expires", "Vence")} ${date}` : t("Expiry: see details", "Vencimiento: ver detalles");
    b.push(`<span class="badge ${never ? "good" : "warn"}" title="${esc(s.expires)}">${esc(label)}</span>`);
  } else b.push(`<span class="badge unknown">${t("Expiry: unknown", "Vencimiento: no consta")}</span>`);
  if (s.paid_from) b.push(`<span class="badge" title="${esc(s.paid_from)}">${t("Paid","Pago")}: ${esc(s.paid_from.length <= 32 ? s.paid_from : t("see details","ver detalles"))}</span>`);
  else b.push(`<span class="badge unknown">${t("Paid: unknown", "Pago: no consta")}</span>`);
  return b.join("");
}

/* Decision fields: rendered where the dataset captured them. true/false are
   stated plainly; a captured-but-null value is "unknown", never hidden or
   guessed. Fields absent from the record are not shown at all. */
const DECISION_FIELDS = [
  ["commercial_use_free", () => t("Commercial use on free",
    "Uso comercial en el nivel gratuito"), true],
  ["trains_on_data_free", () => t("Trains on your free data",
    "Entrena con tus datos gratuitos"), false],
  ["ads_free_tier", () => t("Ads on free tier",
    "Anuncios en el nivel gratuito"), false],
  ["watermark_free", () => t("Watermark on free exports",
    "Marca de agua en exportaciones gratuitas"), false],
];
function decisionLines(s) {
  const lines = [];
  for (const [key, label, goodWhenTrue] of DECISION_FIELDS) {
    if (!(key in s)) continue;
    const v = s[key];
    const value = v === true ? t("yes", "sí") : v === false ? "no"
      : unknownText();
    const cls = v === null || v === undefined ? "unknown" : (v === goodWhenTrue ? "good" : "warn");
    lines.push(`<p class="decision-line"><strong>${esc(label())}:</strong> <span class="badge ${cls}">${value}</span></p>`);
  }
  if (s.context_window) {
    lines.push(`<p class="decision-line"><strong>${t("Context window", "Ventana de contexto")}:</strong> ${esc(s.context_window)}</p>`);
  }
  return lines.length ? `<div class="decision">${lines.join("")}</div>` : "";
}

function cardActionsHtml(s) {
  const starred = state.stack.includes(s.id);
  const inCompare = state.compare.includes(s.id);
  const compareFull = !inCompare && state.compare.length >= MAX_COMPARE;
  return `<div class="card-actions">
      <button type="button" class="star-btn${starred ? " active" : ""}" data-star="${esc(s.id)}"
        aria-pressed="${starred}" aria-label="${starred ? t("Remove", "Quitar") : t("Add", "Añadir")} ${esc(s.name)} ${starred ? t("from", "de") : t("to", "a")} Mi Stack"
        title="${starred ? t("In Mi Stack", "En Mi Stack") : t("Add to Mi Stack", "Añadir a Mi Stack")}">${starred ? "★" : "☆"}</button>
      <label class="compare-check"
        title="${compareFull ? t(`Compare holds up to ${MAX_COMPARE} services — remove one first`, `El comparador admite hasta ${MAX_COMPARE} servicios: quita uno primero`) : t("Add to side-by-side comparison", "Añadir a la comparación lado a lado")}">
        <input type="checkbox" data-compare="${esc(s.id)}" ${inCompare ? "checked" : ""}
          aria-label="${t("Compare", "Comparar")} ${esc(s.name)}">
        ${t("Compare", "Comparar")}</label>
    </div>`;
}

function cardHtml(s) {
  const fav = faviconUrl(s);
  const source = safeUrl(s.source_url) || safeUrl(s.url);
  const benchSource = safeUrl(s.benchmark_source_url);
  const regionsSource = safeUrl(s.regions_source_url);
  const more = [
    s.free_models ? `<p class="notes">🆓 ${t("Models", "Modelos")}: ${esc(s.free_models)}</p>` : "",
    s.paid_models ? `<p class="notes">💳 ${t("Paid unlocks", "El pago desbloquea")}: ${esc(s.paid_models)}</p>` : "",
    decisionLines(s),
    s.decision_notes ? `<p class="notes decision-notes">${esc(s.decision_notes)}</p>` : "",
    s.benchmark ? `<p class="benchmark notes"><strong>${t("Benchmark (quality, not free quota)", "Benchmark (calidad, no cuota gratuita)")}:</strong> 📊 ${esc(s.benchmark)}${s.best_for ? " · " + t("Best for", "Ideal para") + ": " + esc(s.best_for) : ""}${benchSource ? ` <span class="benchmark-source">(<a href="${esc(benchSource)}" rel="noopener" target="_blank">${t("benchmark source", "fuente del benchmark")}</a>)</span>` : ""}</p>` : "",
    s.regions ? `<p class="notes">🌍 ${esc(s.regions)}${regionsSource ? ` <span class="benchmark-source">(<a href="${esc(regionsSource)}" rel="noopener" target="_blank">${t("regions source", "fuente de regiones")}</a>)</span>` : ""}</p>` : "",
    // Terms score (NN/100) lives in compare/service page only, not home cards.
    s.listing_completeness_percent != null ? `<p class="notes">${t("Listing completeness", "Completitud de la ficha")} ${esc(s.listing_completeness_percent)}%${(s.listing_completeness_missing||[]).length ? t(" (missing: ", " (falta: ")+esc((s.listing_completeness_missing||[]).map(fieldLabel).join(", "))+")" : ""}</p>` : "",
    s.notes ? `<p class="notes">${esc(s.notes)}</p>` : "",
  ].join("");
  return `
    <article class="card">
      <div class="card-head">
        ${fav ? `<img class="card-favicon favicon" src="${esc(fav)}" alt="" width="24" height="24" loading="lazy" referrerpolicy="no-referrer">` : ""}
        <h3><a href="${esc(servicePath(s))}">${esc(s.name)}</a></h3>
        ${cardActionsHtml(s)}
      </div>
      <p class="tagline">${esc(s.tagline)}</p>
      <p class="limit"><strong>${trialLabel(s) === "only" ? t("One-time trial/credit (not a recurring free tier):", "Prueba/crédito único (no es nivel gratuito recurrente):") : s.has_free_tier === false ? t("Offer:", "Oferta:") : trialLabel(s) === "includes" ? t("Free quota (incl. trial/credit):", "Cuota gratuita (incl. prueba/crédito):") : t("Free quota:", "Cuota gratuita:")}</strong> ${esc(s.free_tier)}</p>
      <div class="badges">${badges(s)}</div>
      ${more ? `<details class="card-more" data-service="${esc(s.id)}"><summary>${t("More details", "Más detalles")}</summary>${more}</details>` : ""}
      <p class="verified">${t("Verified", "Verificado")} ${esc(s.verified_at || "—")}${source ? ` · <a href="${esc(source)}" rel="noopener" target="_blank">${t("official source", "fuente oficial")}</a>` : ""} · <a class="report-error" href="${esc(reportErrorUrl(s))}" rel="noopener" target="_blank">${t("report an error", "reportar un error")}</a></p>
    </article>`;
}

function summaryLineHtml(s){
  const card = s.card_required === false ? t("no card", "sin tarjeta")
    : s.card_required === true ? t("card required", "tarjeta requerida")
    : t("card unknown", "tarjeta no consta");
  const trial = trialLabel(s);
  const offer = s.has_free_tier === false
    ? (trial === "only" ? t("trial/credit only, no recurring free tier", "solo prueba/crédito, sin nivel gratuito recurrente")
       : t("no recurring free tier", "sin nivel gratuito recurrente"))
    : s.offer_type === "finite_free"
    ? (/monthly reset/i.test(s.expires || "")
       ? t("finite trial quota, resets monthly, not a standing free tier", "cuota finita de prueba, se reinicia mensual, no es nivel gratuito permanente")
       : t("finite free quota, does not renew", "cuota gratuita finita, no se renueva"))
    : (trial ? t("free tier incl. trial/credit", "nivel gratuito con prueba/crédito")
       : t("free tier", "nivel gratuito"));
  const st = statusLabel(s);
  const expiry = s.expires || t("expiry unknown", "vencimiento no consta");
  const full = `${s.name} · ${st ? st + " · " : ""}${categoryLabel(s.category)} · ${offer} · ${s.free_tier || ""} · ${card} · ${expiry} · ${t("verified", "verificado")} ${s.verified_at || "—"}`;
  // Compact visible line; the full quota/expiry stay in the title.
  const short = (x, n) => { x = String(x || ""); return x.length > n ? x.slice(0, n - 1).trimEnd() + "…" : x; };
  return `<div class="summary-line" title="${esc(full)}"><a href="${esc(servicePath(s))}"><strong>${esc(s.name)}</strong></a>${cardActionsHtml(s)}${st ? ` · <strong>${esc(st)}</strong>` : ""} · ${esc(categoryLabel(s.category))} · ${esc(offer)} · ${esc(short(s.free_tier, 110))} · ${card} · ${esc(short(expiry, 42))} · ${t("verified", "verificado")} ${esc(s.verified_at || "—")}</div>`;
}
function tableRowHtml(s) {
  const benchSource = safeUrl(s.benchmark_source_url);
  return `
      <tr>
        <th scope="row"><a href="${esc(servicePath(s))}">${esc(s.name)}</a>${statusLabel(s) ? `<br><strong>${esc(statusLabel(s))}</strong>` : ""}</th>
        <td>${esc(categoryLabel(s.category))}</td>
        <td>${s.has_free_tier === false
          ? (trialLabel(s) === "only" ? t("⚠️ Trial/credit only · no recurring free tier: ", "⚠️ Solo prueba/crédito · sin nivel gratuito recurrente: ")
             : t("❌ No recurring free tier: ", "❌ Sin nivel gratuito recurrente: "))
          : s.offer_type === "finite_free"
          ? (/monthly reset/i.test(s.expires || "")
             ? t("⚠️ Finite trial quota (resets monthly, not standing): ", "⚠️ Cuota finita de prueba (reinicio mensual, no permanente): ")
             : t("⚠️ Finite free quota (does not renew): ", "⚠️ Cuota gratuita finita (no se renueva): "))
          : (trialLabel(s) ? t("✅ Free tier + trial/credit: ", "✅ Nivel gratuito + prueba/crédito: ")
             : t("✅ Free tier: ", "✅ Nivel gratuito: "))}${esc(s.free_tier)}</td>
        <td>${accessLabel(s)}</td>
        <td>${s.card_required === false ? "No" : s.card_required === true ? t("Yes", "Sí") : t("unknown", "no consta")}</td>
        <td>${esc(s.expires || t("unknown", "no consta"))}</td>
        <td>${esc(s.paid_from || t("unknown", "no consta"))}</td>
        <td>${DECISION_FIELDS.map(([key, label]) => {
          const v = s[key];
          const val = v === true ? t("yes", "sí") : v === false ? "no" : t("unknown", "no consta");
          return `${esc(t(label, {commercial_use_free:"Uso comercial",trains_on_data_free:"Entrena con datos",ads_free_tier:"Anuncios",watermark_free:"Marca de agua"}[key] || label))}: ${val}`;
        }).join("<br>")}</td>
        <td>${esc((s.use_cases || []).map(useCaseLabel).join(", ") || "—")}</td>
        <td>${esc(s.verified_at || t("unknown", "no consta"))}</td>
        <td>${esc(s.free_models || "—")}</td>
        <td>${esc(s.benchmark || "—")}${benchSource ? ` (<a href="${esc(benchSource)}" rel="noopener" target="_blank">${t("source", "fuente")}</a>)` : ""}</td>
        <td>${cardActionsHtml(s)}</td>
      </tr>`;
}

const EXAMPLES = ["quitar fondo", "transcribir audio", "resumir PDF", "clonar voz",
  "estudiar inglés", "crear logo", "make music", "code for free"];
function contradictionText(kind) {
  if (kind === "card") return t(
    "These filters contradict each other: no-card and card-required are both requested. Remove one of the two.",
    "Estos filtros se contradicen: se pide sin tarjeta y con tarjeta a la vez. Quita uno de los dos.");
  if (kind === "free") return t(
    "These filters contradict each other: free tier and no free tier are both requested. Remove one of the two.",
    "Estos filtros se contradicen: se pide nivel gratuito y sin nivel gratuito a la vez. Quita uno de los dos.");
  const generic = {
    country: ["These filters contradict each other: available and known-excluded in the same country are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide disponible y excluido confirmado en el mismo país a la vez. Quita uno de los dos."],
    category: ["These filters contradict each other: two different categories are requested. Remove one of the two.",
            "Estos filtros se contradicen: se piden dos categorías distintas. Quita uno de los dos."],
    trial: ["These filters contradict each other: trials and no-trial are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide prueba y sin prueba a la vez. Quita uno de los dos."],
    commercial: ["These filters contradict each other: commercial use and non-commercial use are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide uso comercial y sin uso comercial a la vez. Quita uno de los dos."],
    train: ["These filters contradict each other: no-training and trains-on-data are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide que no entrene y que entrene con datos a la vez. Quita uno de los dos."],
    ads: ["These filters contradict each other: no-ads and ads-on-free-tier are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide sin anuncios y con anuncios a la vez. Quita uno de los dos."],
    watermark: ["These filters contradict each other: no-watermark and watermark are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide sin marca de agua y con marca de agua a la vez. Quita uno de los dos."],
    access: ["These filters contradict each other: two different exact accesses are requested. Remove one of the two.",
             "Estos filtros se contradicen: se piden dos accesos exactos distintos. Quita uno de los dos."],
    expiry: ["These filters contradict each other: never-expires and an expiring/trial-only offer are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide que nunca venza y una oferta con vencimiento o solo de prueba a la vez. Quita uno de los dos."],
    closed: ["These filters contradict each other: closed services and open-only are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide servicios cerrados y solo abiertos a la vez. Quita uno de los dos."],
    signup: ["These filters contradict each other: no-signup and signup-required are both requested. Remove one of the two.",
            "Estos filtros se contradicen: se pide sin registro y con registro requerido a la vez. Quita uno de los dos."],
  }[kind];
  return generic ? t(generic[0], generic[1]) : "";
}
function emptyHtml(contradiction = null) {
  if (state.stackOnly && !activeStackIds().length) {
    return `<div class="rescue">
    <h3>${t("Mi Stack is empty", "Mi Stack está vacío")}</h3>
    <p>${t("Tap the ☆ star on any service to save it here. Your stack lives in this browser — no account needed — and you can share it with a link.",
            "Toca la estrella ☆ de cualquier servicio para guardarlo aquí. Tu lista vive en este navegador, sin cuenta, y puedes compartirla con un enlace.")}</p>
    <div class="rescue-actions"><button type="button" class="chip" data-stack-off="1">${t("Browse all services", "Ver todos los servicios")}</button></div>
  </div>`;
  }
  const filters = activeFilters().filter(([k]) => k !== "q" && !k.startsWith("q:") && k !== "stackonly");
  const cause = contradiction ? contradictionText(contradiction)
    : state.q.trim() && filters.length
    ? t(`No services match “${state.q.trim()}” with these filters (${filters.map(([,l])=>l).join(", ")}). The service may exist — a filter is excluding it.`,
        `Ningún servicio coincide con «${state.q.trim()}» con estos filtros (${filters.map(([,l])=>l).join(", ")}). El servicio puede existir: un filtro lo está excluyendo.`)
    : filters.length
    ? t(`No services match these filters (${filters.map(([,l])=>l).join(", ")}).`,
        `Ningún servicio coincide con estos filtros (${filters.map(([,l])=>l).join(", ")}).`)
    : state.q.trim() ? t(`No services match “${state.q.trim()}”.`, `Ningún servicio coincide con «${state.q.trim()}».`)
    : t("No services match.", "Ningún servicio coincide.");
  return `<div class="rescue">
    <h3>${t("No services match", "Sin resultados")}</h3>
    <p>${esc(cause)}${state.stackOnly ? t(` Search is limited to ${state.sharedStack ? "the shared stack" : "your Mi Stack"} right now.`,
        ` La búsqueda está limitada a ${state.sharedStack ? "la lista compartida" : "tu Mi Stack"} ahora mismo.`) : ""} ${t("Remove a filter chip above, or clear the search and filters.", "Quita una etiqueta de filtro de arriba, o limpia la búsqueda y los filtros.")}</p>
    <div class="rescue-actions">
      ${!filters.length ? EXAMPLES.map((e) => `<button type="button" class="chip" data-query="${esc(e)}">${esc(e)}</button>`).join("") : ""}
      ${state.stackOnly ? `<button type="button" class="chip" data-stack-off="1">${t("Show all services", "Mostrar todos los servicios")}</button>` : ""}
      <button type="button" class="chip" data-clear="1">${t("Clear search &amp; filters", "Limpiar búsqueda y filtros")}</button>
    </div>
  </div>`;
}

/* ---------- compare / Mi Stack UI sync ---------- */
/* Search + filter state lives in the URL (?q=&nocard=1&free=yes&...) so a
   search can be shared, refreshed and restored with Back/Forward.
   Typing uses replaceState (no history spam per keystroke); discrete
   changes (filters, view, clear, example chips) push a history entry. */
/* Duplicate query params canonicalize to the first occurrence
   (?q=a&q=b -> ?q=a), for known and unknown keys alike; the API is
   stricter and rejects duplicates with a 400. */
function canonicalSearch(search) {
  const seen = new Set(); const out = new URLSearchParams();
  for (const [k, v] of new URLSearchParams(search || "")) {
    if (seen.has(k)) continue;
    seen.add(k); out.append(k, v);
  }
  const s = out.toString();
  return s ? "?" + s : "";
}
function syncUrl(push = false) {
  try {
    const url = new URL(location.href);
    url.search = canonicalSearch(url.search);
    const set = (k, v) => (v ? url.searchParams.set(k, v) : url.searchParams.delete(k));
    set("q", state.q.trim());
    set("nocard", state.nocard ? "1" : ""); set("card", state.card && state.card !== "any" ? state.card : "");
    set("noexpire", state.noexpire ? "1" : "");
    set("free", state.free !== "all" ? state.free : "");
    set("access", state.access !== "all" ? state.access : "");
    set("cat", state.cat !== "all" ? state.cat : ""); set("use", state.use !== "all" ? state.use : "");
    set("sort", state.sort !== "relevance" ? state.sort : ""); set("country", state.country);
    for (const k of ["commercial","notrain","noads","nowatermark"]) set(k, state[k] ? "1" : "");
    set("view", state.view && state.view!=="cards" ? state.view : "");
    set("cats", state.catAll ? "1" : "");
    set("lang", state.lang === "es" ? "es" : "");
    set("include_unknown", state.includeUnknown ? "1" : "");
    set("compare", state.compare.length ? state.compare.join(",") : "");
    set("diff", state.compare.length && state.compareDiff ? "1" : "");
    set("stack", state.sharedStack ? state.sharedStack.join(",") : "");
    set("mystack", state.stackOnly && !state.sharedStack ? "1" : "");
    if (push) history.pushState(null, "", url);
    else history.replaceState(null, "", url);
  } catch { /* URL sync is best-effort */ }
}
/* Read search/filter/compare/stack state from the URL (load + popstate). */
function readUrlState() {
  const params = new URLSearchParams(location.search);
  state.q = params.get("q") || "";
  state.card = ["false", "true", "unknown"].includes(params.get("card"))
    ? params.get("card") : (params.get("nocard") === "1" ? "false" : "any");
  state.nocard = state.card === "false";
  state.noexpire = params.get("noexpire") === "1";
  state.free = ["yes", "no"].includes(params.get("free")) ? params.get("free") : "all";
  state.access = ["api", "app", "both"].includes(params.get("access")) ? params.get("access") : "all";
  state.view = ["table","summary"].includes(params.get("view")) ? params.get("view") : "cards"; state.table = state.view==="table";
  state.cat = params.get("cat") || "all";
  state.catAll = params.get("cats") === "1";
  state.use = params.get("use") || "all";
  state.sort = ["name","verified","free"].includes(params.get("sort")) ? params.get("sort") : "relevance";
  // Shared ISO validation: ?country=ZZ is not a country, canonicalize away.
  state.country = FQSearch.normalizeCountry(params.get("country") || "");
  state.lang = params.get("lang") === "es" ? "es" : "en";
  state.includeUnknown = params.get("include_unknown") === "1";
  for (const k of ["commercial","notrain","noads","nowatermark"]) state[k] = params.get(k) === "1";
  if (state.loaded && state.cat !== "all" &&
      !state.services.some((s) => s.category === state.cat)) state.cat = "all";
  if (state.loaded && state.use !== "all" &&
      !state.services.some((s) => (s.use_cases || []).includes(state.use))) state.use = "all";
  const compareRaw = (params.get("compare") || "").split(",").filter(Boolean);
  const compare = parseIdList(params.get("compare"), MAX_COMPARE);
  state.compareTruncated = Math.max(0,
    new Set(compareRaw.map(x => x.trim().toLowerCase())).size - compare.length);
  state.compare = state.loaded ? compare.filter((id) => byId(id)) : compare;
  const unknownCompare = state.loaded ? compare.filter((id) => !byId(id)) : [];
  state.compareFromUrl = compare.length > 0;
  state.compareOpen = state.compare.length >= 2;
  state.compareDiff = state.compare.length > 0 && params.get("diff") === "1";
  const stackRaw = (params.get("stack") || "").split(",").filter(Boolean);
  const stack = parseIdList(params.get("stack"), 1000);
  state.stackTruncated = Math.max(0, new Set(stackRaw.map(x => x.trim().toLowerCase())).size - stack.length);
  state.sharedStack = stack.length
    ? (state.loaded ? stack.filter((id) => byId(id)) : stack) : null;
  const unknownStack = state.loaded ? stack.filter((id) => !byId(id)) : [];
  // Unknown ids in a shared link are dropped WITH a visible notice
  // (load + popstate both land here), never silently.
  const unknownIds = [...new Set([...unknownCompare, ...unknownStack])];
  state.linkNotice = unknownIds.length
    ? t(`${unknownIds.length} service${unknownIds.length === 1 ? "" : "s"} in this link ${unknownIds.length === 1 ? "is" : "are"} not in the directory and ${unknownIds.length === 1 ? "was" : "were"} not loaded: ${unknownIds.join(", ")}.`,
        `${unknownIds.length} servicio${unknownIds.length === 1 ? "" : "s"} de este enlace no ${unknownIds.length === 1 ? "está" : "están"} en el directorio y no se ${unknownIds.length === 1 ? "cargó" : "cargaron"}: ${unknownIds.join(", ")}.`)
    : "";
  state.stackOnly = !!state.sharedStack || params.get("mystack") === "1";
  state.shown = PAGE_SIZE;
}
/* Country selector: every ISO code the core accepts (249), curated
   countries first (the static markup order), the rest by display name.
   Without this a valid ?country=AD filtered the list while the selector
   showed "any" — state and control disagreed. */
function countryOptions() {
  const curated = ["CU","MX","ES","CO","AR","CL","PE","BR","US","CA","GB","DE","FR","IN","ID","NG","PK","BD","PH","VN","TR","UA","RU","CN","JP","KR","AU","ZA","EG","KE"];
  let names = null;
  try { names = new Intl.DisplayNames([ES() ? "es" : "en"], { type: "region" }); } catch { names = null; }
  const label = (c) => { try { return names ? names.of(c) : c; } catch { return c; } };
  const rest = [...FQSearch.ISO_COUNTRIES].filter((c) => !curated.includes(c))
    .sort((a, b) => NAME_COLLATOR.compare(label(a), label(b)) || (a < b ? -1 : 1));
  return [...curated, ...rest].map((c) => [c, label(c)]);
}
function populateCountryFilter() {
  const sel = $("#countryfilter");
  if (!sel || sel.dataset.populated === state.lang) return;
  const current = state.country || sel.value;
  sel.innerHTML = `<option value="">${t("Country: any", "País: cualquiera")}</option>` +
    countryOptions().map(([c, name]) =>
      `<option value="${c}">${esc(name)} (${c}) — ${t("not known excluded", "no consta excluido")}</option>`).join("");
  sel.dataset.populated = state.lang;
  sel.value = current;
}
function populateUseFilter() {
  const sel = $("#usefilter");
  if (!sel) return;
  if (!state.services.length) {
    // Fresh page before the dataset lands: the control must say it is
    // loading, not look dead with a single "all" option.
    sel.innerHTML = `<option value="all">${t("Use case: loading…", "Caso de uso: cargando…")}</option>`;
    sel.disabled = true;
    return;
  }
  sel.disabled = false;
  const uses = [...new Set(state.services.flatMap((s) => s.use_cases || []))]
    .sort((a, b) => useCaseLabel(a).localeCompare(useCaseLabel(b)));
  const key = state.lang + ":" + uses.join(",");
  if (sel.dataset.populated === key) {
    if (!uses.includes(state.use)) state.use = "all"; // invalid ?use= canonicalizes
    sel.value = state.use; return;
  }
  sel.innerHTML = `<option value="all">${t("Use case: all", "Caso de uso: todos")}</option>` +
    uses.map((u) => `<option value="${esc(u)}">${esc(useCaseLabel(u))}</option>`).join("");
  sel.dataset.populated = key;
  sel.value = uses.includes(state.use) ? state.use : "all";
  if (sel.value === "all") state.use = "all";
}
/* Static controls follow ?lang=es too, not just the results text. */
function translateControls() {
  const q = $("#q");
  if (q) { q.placeholder = t("Search services…", "Buscar servicios…");
    q.setAttribute("aria-label", t("Search services", "Buscar servicios")); }
  const help = $("#search-help");
  if (help) help.textContent = t("Try: crear fotos, code, DeepSeek, no card…",
    "Prueba: crear fotos, código, DeepSeek, sin tarjeta…");
  const opt = (sel, map) => { const el = $(sel); if (!el) return;
    el.setAttribute("aria-label", map._label || el.getAttribute("aria-label"));
    el.querySelectorAll("option").forEach((o) => { if (map[o.value]) o.textContent = map[o.value]; }); };
  opt("#cardfilter", { _label: t("Card requirement", "Requisito de tarjeta"),
    any: t("any", "cualquiera"), false: t("no card required", "sin tarjeta"),
    true: t("card required", "tarjeta requerida"), unknown: t("card unknown", "tarjeta no consta") });
  const cardLabel = $("#cardfilter")?.closest("label");
  if (cardLabel && cardLabel.firstChild) cardLabel.firstChild.textContent = t("Card ", "Tarjeta ");
  opt("#freefilter", { _label: t("Free tier filter", "Filtro de nivel gratuito"),
    all: t("Free tier: all", "Nivel gratuito: todos"),
    yes: t("Real free tier (recurring, open)", "Nivel gratuito real (recurrente, abierto)"), no: t("No free tier", "Sin nivel gratuito") });
  opt("#accessfilter", { _label: t("Access filter", "Filtro de acceso"),
    all: t("Access: all", "Acceso: todo"), api: "API (incl. API + app)",
    app: t("App / web (incl. API + app)", "App / web (incl. API + app)"), both: "API + app" });
  opt("#sortfilter", { _label: t("Sort services", "Ordenar servicios"),
    relevance: t("Sort: relevance", "Orden: relevancia"),
    free: t("Sort: free first, A–Z", "Orden: gratis primero, A–Z"),
    name: t("Sort: name A–Z", "Orden: nombre A–Z"),
    verified: t("Sort: recently verified", "Orden: verificación reciente") });
  for (const [id, en, es] of [["noexpire", " Never expires", " Nunca vence"],
      ["commercial", " Commercial use OK", " Uso comercial OK"],
      ["notrain", " Doesn't train on data", " No entrena con datos"],
      ["noads", " No ads", " Sin anuncios"],
      ["nowatermark", " No watermark", " Sin marca de agua"]]) {
    const el = $("#" + id)?.closest("label");
    if (el && el.lastChild) el.lastChild.textContent = t(en, es);
  }
  document.querySelectorAll("#compare thead th").forEach((th, i) => {
    const labels = [["Service","Servicio"],["Topic","Tema"],["Free tier","Nivel gratuito"],
      ["Access","Acceso"],["Card?","¿Tarjeta?"],["Expires","Vence"],
      ["Paid from","De pago desde"],["Decision fields","Campos de decisión"],
      ["Use cases","Casos de uso"],["Verified","Verificado"],
      ["Free models","Modelos gratuitos"],["Benchmark","Benchmark"],
      ["Save / compare","Guardar / comparar"]];
    if (labels[i]) th.textContent = t(labels[i][0], labels[i][1]);
  });
  const catmap = $("#catmap");
  if (catmap) catmap.setAttribute("aria-label", t("Category map", "Mapa de categorías"));
  const af = $("#active-filters");
  if (af) af.setAttribute("aria-label", t("Active filters", "Filtros activos"));
}
/* Reflect state into the controls (load from URL + Back/Forward). */
function reflectControls() {
  translateControls();
  populateUseFilter();
  const q = $("#q"); if (q && q.value !== state.q) q.value = state.q;
  const cardSel = $("#cardfilter"); if (cardSel) cardSel.value = state.card || "any";
  const noexpire = $("#noexpire"); if (noexpire) noexpire.checked = state.noexpire;
  const free = $("#freefilter"); if (free) free.value = state.free;
  const access = $("#accessfilter"); if (access) access.value = state.access;
  const sort = $("#sortfilter"); if (sort) sort.value = state.sort;
  const useSel = $("#usefilter"); if (useSel) useSel.value = state.use;
  populateCountryFilter();
  const country = $("#countryfilter"); if (country) country.value = state.country;
  for (const k of ["commercial","notrain","noads","nowatermark"]) { const el = $("#"+k); if (el) el.checked = state[k]; }
  // Segmented view control: three destination-labelled buttons, one pressed.
  (document.querySelectorAll ? document.querySelectorAll("[data-view]") : []).forEach((btn) => {
    const active = btn.dataset.view === state.view;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-pressed", String(active));
    btn.textContent = { cards: t("Cards", "Tarjetas"), table: t("Table", "Tabla"),
      summary: t("Summary", "Resumen") }[btn.dataset.view] || btn.textContent;
  });
  const seg = $("#viewtoggle");
  if (seg) seg.setAttribute("aria-label", t("View", "Vista"));
  if (typeof document !== "undefined" && document.documentElement)
    document.documentElement.lang = state.lang;
  const back = $("#es-back");
  if (back) back.hidden = !ES();
}
function shareUrl(param, ids) {
  const url = new URL(location.href);
  url.search = "";
  url.hash = "";
  url.searchParams.set(param, ids.join(","));
  if (state.lang === "es") url.searchParams.set("lang", "es");
  if (param === "compare" && state.compareDiff) url.searchParams.set("diff", "1");
  return url.href;
}
async function copyText(text, statusEl, okMsg) {
  try {
    await navigator.clipboard.writeText(text);
    if (statusEl) statusEl.textContent = okMsg;
  } catch {
    if (statusEl) statusEl.textContent = `Copy failed — the link is in the address bar: ${text}`;
  }
}
/* Refresh star/compare controls already on screen without a full re-render
   (keeps scroll position and keyboard focus). */
function refreshCardActions() {
  document.querySelectorAll("[data-star]").forEach((btn) => {
    const s = byId(btn.dataset.star);
    const starred = state.stack.includes(btn.dataset.star);
    btn.classList.toggle("active", starred);
    btn.setAttribute("aria-pressed", String(starred));
    btn.textContent = starred ? "★" : "☆";
    if (s) btn.setAttribute("aria-label",
      `${starred ? t("Remove", "Quitar") : t("Add", "Añadir")} ${s.name} ${starred ? t("from", "de") : t("to", "a")} Mi Stack`);
  });
  document.querySelectorAll("[data-compare]").forEach((box) => {
    const inCompare = state.compare.includes(box.dataset.compare);
    const full = !inCompare && state.compare.length >= MAX_COMPARE;
    box.checked = inCompare;
    const label = box.closest(".compare-check");
    if (label) {
      label.title = full
        ? t(`Compare holds up to ${MAX_COMPARE} services — remove one first`,
            `El comparador admite hasta ${MAX_COMPARE} servicios: quita uno primero`)
        : t("Add to side-by-side comparison", "Añadir a la comparación lado a lado");
    }
  });
}
function newStackChanges() {
  const ids = new Set(activeStackIds());
  return state.newChanges.filter((c) => ids.has(c.service_id));
}
function renderStackButton() {
  const btn = $("#stacktoggle");
  if (!btn) return;
  const badgeCount = state.stack.length ? newStackChanges().length : 0;
  btn.innerHTML = `★ Mi Stack (${state.stack.length})` +
    (badgeCount ? ` <span class="stack-badge" title="${t("Unseen changes since you last checked Mi Stack", "Cambios sin ver desde tu última visita a Mi Stack")}">${badgeCount} ${t("new", "nuevos")}</span>` : "");
  const ownOpen = state.stackOnly && !state.sharedStack;
  btn.classList.toggle("active", ownOpen);
  btn.setAttribute("aria-pressed", String(ownOpen));
  btn.title = state.sharedStack
    ? t("A shared stack is open (not yours). Tap to open your Mi Stack.",
        "Hay una lista compartida abierta (no es tuya). Toca para abrir tu Mi Stack.")
    : t("Services you starred, saved in this browser",
        "Servicios marcados con estrella, guardados en este navegador");
}
let trayObserver = null;
function setTrayHeight() {
  const tray = $("#compare-tray");
  try {
    document.body.style.setProperty("--tray-h",
      !tray || tray.hidden ? "0px" : (tray.offsetHeight + 32) + "px");
  } catch { /* body may not exist in tests */ }
}
function observeTray() {
  const tray = $("#compare-tray");
  if (!tray || trayObserver || typeof ResizeObserver === "undefined") return;
  // Keep --tray-h exact as chips wrap / tray collapses / viewport rotates;
  // the consent banner stacks above it via the same variable.
  trayObserver = new ResizeObserver(setTrayHeight);
  trayObserver.observe(tray);
}
function renderTray() {
  const tray = $("#compare-tray");
  if (!tray) return;
  observeTray();
  tray.hidden = state.compare.length === 0 || state.compareOpen;
  if (!state.compare.length) { tray.innerHTML = ""; setTrayHeight(); return; }
  tray.classList.toggle("collapsed", state.trayCollapsed);
  const chips = state.compare.map((id) => {
    const s = byId(id);
    return `<span class="tray-chip">${esc(s ? s.name : id)}
      <button type="button" class="icon-btn" data-compare-remove="${esc(id)}"
        aria-label="${t("Remove", "Quitar")} ${esc(s ? s.name : id)} ${t("from comparison", "de la comparación")}">×</button></span>`;
  }).join("");
  tray.innerHTML = `${state.linkNotice ? `<span class="tray-label" role="status">${esc(state.linkNotice)}</span>` : ""}<span class="tray-label">${t("Compare", "Comparar")} ${state.compare.length}/${MAX_COMPARE}${state.compareTruncated ? " (" + state.compareTruncated + t(" more in the link were not loaded", " más del enlace no se cargaron") + ")" : ""}</span>
    <button type="button" class="icon-btn tray-toggle" data-tray-toggle="1"
      aria-expanded="${!state.trayCollapsed}"
      aria-label="${state.trayCollapsed ? t("Expand comparison tray", "Expandir bandeja del comparador") : t("Collapse comparison tray", "Contraer bandeja del comparador")}"
      title="${state.trayCollapsed ? t("Expand", "Expandir") : t("Collapse", "Contraer")}">${state.trayCollapsed ? "▸" : "▾"}</button>
    <span class="tray-chips">${chips}</span>
    ${state.compare.length < 2 ? `<span class="tray-label">${t("Add one more service to compare", "Añade un servicio más para comparar")}</span>` : ""}
    <button type="button" class="btn" id="tray-compare" ${state.compare.length < 2 ? "disabled" : ""}>${t("Compare side by side", "Comparar lado a lado")}</button>
    <button type="button" class="btn btn-secondary" id="tray-copy">${t("Copy link", "Copiar enlace")}</button>
    <button type="button" class="btn btn-secondary" id="tray-clear">${t("Clear", "Vaciar")}</button>
    <span class="tray-status" id="tray-status" role="status" aria-live="polite"></span>`;
  // Reserve exact tray height so it never covers empty-state actions;
  // hidden tray (incl. compare section open) resets the reserve to 0.
  setTrayHeight();
}
function renderCompareSection() {
  const section = $("#compare-section");
  if (!section) return;
  renderTray();
  const services = state.compare.map(byId).filter(Boolean);
  const show = state.compareOpen && services.length >= 2;
  section.hidden = !show;
  if (!show) { section.innerHTML = ""; return; }
  section.innerHTML = `<div class="compare-head-row">
      <h2 tabindex="-1" id="compare-title">${t("Side-by-side comparison", "Comparación lado a lado")}</h2>
      <span class="compare-actions">
        <button type="button" class="btn btn-secondary" id="compare-copy">${t("Copy share link", "Copiar enlace para compartir")}</button>
        <button type="button" class="btn btn-secondary" id="compare-clear">${t("Clear comparison", "Vaciar comparación")}</button>
        <button type="button" class="btn btn-secondary" id="compare-diff" aria-pressed="${state.compareDiff}">${t("Only differences", "Solo diferencias")}</button><button type="button" class="btn btn-secondary" id="compare-close">${t("Close", "Cerrar")}</button>
      </span>
    </div>
    ${state.linkNotice ? `<p class="unknown-count" role="status">${esc(state.linkNotice)}</p>` : ""}
    <p class="unknown-count">${t("Rows marked ≠ differ between these services.", "Las filas marcadas ≠ difieren entre estos servicios.")}</p>
    <div class="compare-scroll">${compareTableHtml(services)}</div>
    <p class="copy-status" id="compare-status" role="status" aria-live="polite"></p>`;
}
function renderStackBar() {
  const bar = $("#stack-bar");
  if (!bar) return;
  bar.hidden = !state.stackOnly;
  if (!state.stackOnly) { bar.innerHTML = ""; return; }
  const ids = activeStackIds();
  const fresh = newStackChanges();
  const freshHtml = fresh.length
    ? `<div class="stack-changes"><strong>${t("Changed since you last checked Mi Stack:", "Cambios desde tu última visita a Mi Stack:")}</strong><ul>${
        fresh.map((c) => `<li><strong>${esc(c.date)}</strong> — ${esc(c.service)}: ${esc(c.summary)}</li>`).join("")
      }</ul></div>`
    : (state.newChanges.length
      ? `<p class="unknown-count">${t(`${state.newChanges.length} unseen change${state.newChanges.length === 1 ? "" : "s"} elsewhere in the directory — none in this stack.`, `${state.newChanges.length} cambio${state.newChanges.length === 1 ? "" : "s"} sin ver en el resto del directorio: ninguno en esta lista.`)}</p>`
      : "");
  bar.innerHTML = `<div class="compare-head-row">
      <h2 tabindex="-1" id="stack-title">${state.sharedStack ? t("Shared stack (from a link, not saved)", "Lista compartida (de un enlace, sin guardar)") : t("Mi Stack — saved in this browser", "Mi Stack: guardado en este navegador")} (${ids.length} ${t("saved", "guardados")})</h2>
      <span class="compare-actions">
        ${state.sharedStack && ids.length ? `<button type="button" class="btn" id="stack-save-shared">${t("Save to Mi Stack", "Guardar en Mi Stack")}</button>` : ""}
        ${ids.length ? `<button type="button" class="btn btn-secondary" id="stack-copy">${t("Copy share link", "Copiar enlace para compartir")}</button>` : ""}
        ${!state.sharedStack && ids.length ? `<button type="button" class="btn btn-secondary" id="stack-clear">${t("Clear Mi Stack", "Vaciar Mi Stack")}</button>` : ""}
        <button type="button" class="btn btn-secondary" id="stack-off">${t("Show all services", "Mostrar todos los servicios")}</button>
      </span>
    </div>
    ${state.stackNotice ? `<p class="unknown-count" role="status">${esc(state.stackNotice)}</p>` : ""}
    ${state.linkNotice ? `<p class="unknown-count" role="status">${esc(state.linkNotice)}</p>` : ""}
    ${state.sharedStack ? `<p class="unknown-count">${t("This stack came from a shared link; it is not saved in your browser and is not your Mi Stack unless you save it. Your own Mi Stack is unchanged.", "Esta lista viene de un enlace compartido: no está guardada en tu navegador ni es tu Mi Stack hasta que la guardes. Tu Mi Stack no cambia.")}</p>` : `<p class="unknown-count">${t("Your starred services, saved only in this browser.", "Tus servicios con estrella, guardados solo en este navegador.")}</p>`}
    ${state.stackTruncated ? `<p class="unknown-count">${t(`This shared link listed more than 1000 services; ${state.stackTruncated} were not loaded.`, `Este enlace compartido listaba más de 1000 servicios; ${state.stackTruncated} no se cargaron.`)}</p>` : ""}
    ${freshHtml}
    <p class="copy-status" id="stack-status" role="status" aria-live="polite"></p>`;
}
function syncCompareStackUi() {
  refreshCardActions();
  renderTray();
  renderCompareSection();
  renderStackBar();
  renderStackButton();
}
function setCompare(ids, { open = null } = {}) {
  state.compare = parseIdList(ids.join(","), MAX_COMPARE)
    .filter((id) => !state.loaded || byId(id));
  if (open !== null) state.compareOpen = open;
  if (state.compare.length < 2) state.compareOpen = false;
  if (!state.compare.length) {
    state.compareDiff = false;
    const note = $("#search-note");
    if (note && note.textContent.startsWith("Compare holds")) { note.textContent = ""; note.hidden = true; }
  }
  syncUrl();
  syncCompareStackUi();
}
function setStackOnly(on) {
  state.stackOnly = on;
  state.shown = PAGE_SIZE;
  if (!on) state.sharedStack = null;
  syncUrl();
  render();
  syncCompareStackUi();
  if (on) { const bar = $("#stack-bar"); if (bar && !bar.hidden)
    bar.scrollIntoView({ block: "start" }); }
  if (on && state.newChanges.length) {
    // Opening Mi Stack acknowledges the changes: badge clears next visit,
    // the snapshot above stays visible for this one.
    lsSet(LS_SEEN_CHANGES, JSON.stringify(state.changes.map(changeId)));
  }
}

/* ---------- category map + active filter chips ---------- */
let catCountsCache = { key: null, cats: [] };
function categoryCounts() {
  // Same semantics as the results list (search incl. rescue, every filter,
  // Mi Stack, include_unknown) except the category itself, so a pill count
  // is exactly what selecting that category would list right now.
  // Cached by the filter/search key: the lazy enrich re-render (same key)
  // must not move counts or pill order under the user.
  const key = JSON.stringify([state.q, state.nocard, state.card, state.noexpire, state.free,
    state.access, state.use, state.lang, state.commercial, state.notrain, state.noads, state.nowatermark,
    state.country, state.stackOnly, state.sharedStack, state.stack, state.includeUnknown,
    state.services.length]);
  if (catCountsCache.key === key) return catCountsCache.cats;
  const m = new Map();
  // Rescue counts too: selecting a category keeps the rescued
  // closest matches, so the pill count is exactly what the click
  // lists (an AND-only count made the whole map vanish on rescue).
  for (const s of searchServices({ ignoreCat: true }).list)
    m.set(s.category, (m.get(s.category) || 0) + 1);
  // Stable pill order: count desc, then label collation, then category id.
  const cats = [...m.entries()].sort((a, b) => b[1] - a[1] ||
    NAME_COLLATOR.compare(categoryLabel(a[0]), categoryLabel(b[0])) ||
    (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  catCountsCache = { key, cats };
  return cats;
}
/* Parent navigation groups over the 59 category slugs. Display only:
   slugs, URLs and filters are unchanged; a category belongs to exactly
   one parent (asserted in scripts/test_app.js). */
const CATEGORY_GROUPS = [
  ["AI models & agents", "Modelos y agentes de IA",
   ["llm-api", "ai-agents", "ai-app", "chat", "embeddings", "search-api"]],
  ["AI creation", "Creación con IA",
   ["ai-image-editing", "image", "ai-video", "video", "ai-audio", "speech",
    "music-audio", "ai-design", "design", "ai-presentations", "ai-writing"]],
  ["AI work", "Trabajo con IA",
   ["ai-coding", "ai-productivity", "ai-marketing", "ai-support", "ai-data",
    "ai-education", "ai-resume", "ai-translation", "translation",
    "ai-ecommerce", "ocr", "ai-finance", "ai-health", "ai-legal", "ai-real-estate"]],
  ["Developer infrastructure", "Infraestructura para desarrolladores",
   ["hosting", "database", "storage", "auth", "ci", "testing", "ai-infra",
    "observability", "monitoring", "error-tracking", "uptime", "queues",
    "secrets", "security", "feature-flags", "scraping", "other-dev"]],
  ["Business & web", "Negocio y web",
   ["analytics", "cms", "docs", "email", "forms", "maps", "payments",
    "scheduling", "sms", "workflow-automation"]],
];
const CATEGORY_PARENT = Object.fromEntries(
  CATEGORY_GROUPS.flatMap(([en, es, cats]) => cats.map(c => [c, [en, es]])));
function renderCatMap() {
  const el = $("#catmap"); if (!el || !state.loaded) return;
  const cats = categoryCounts();
  let shown = state.catAll ? cats : cats.slice(0, 14);
  // A selected category outside the top 14 still shows its chip (active),
  // instead of looking like no category is selected.
  if (!state.catAll && state.cat !== "all" && !shown.some(([c]) => c === state.cat)) {
    const sel = cats.find(([c]) => c === state.cat) || [state.cat, 0];
    shown = [sel, ...shown.slice(0, 13)];
  }
  const chip = ([c,n])=>`<button type="button" class="cat-chip${state.cat===c?" active":""}" data-cat="${esc(c)}" aria-pressed="${state.cat===c}">${esc(categoryLabel(c))} <span>${n}</span></button>`;
  // Expanded view groups chips under parent headings (slugs unchanged);
  // collapsed view keeps the flat top-14 by count.
  const chipsHtml = state.catAll
    ? CATEGORY_GROUPS.map(([en, es, cats]) => {
        const inGroup = shown.filter(([c]) => cats.includes(c));
        return inGroup.length
          ? `<span class="catmap-group">${esc(t(en, es))}:</span>` + inGroup.map(chip).join("")
          : "";
      }).join("") + shown.filter(([c]) => !CATEGORY_PARENT[c]).map(chip).join("")
    : shown.map(chip).join("");
  el.innerHTML = `<span class="catmap-label">${t("Categories (matching current search &amp; filters):", "Categorías (según búsqueda y filtros actuales):")}</span>` +
    chipsHtml +
    (cats.length>14 ? `<button type="button" class="cat-chip" data-cat-all="1">${state.catAll ? t("Show fewer", "Mostrar menos") : t("All " + cats.length + " categories", "Todas las categorías (" + cats.length + ")")}</button>` : "");
}
const FILTER_LABELS = { nocard:"No card", noexpire:"Never expires", commercial:"Commercial use OK",
  notrain:"Doesn't train on data", noads:"No ads", nowatermark:"No watermark" };
const FILTER_LABELS_ES = { nocard:"Sin tarjeta", noexpire:"Nunca vence", commercial:"Uso comercial OK",
  notrain:"No entrena con datos", noads:"Sin anuncios", nowatermark:"Sin marca de agua" };
/* Removing a search-intent chip removes ONLY that intent's phrase
   from the query ("chat sin tarjeta" -> "chat"; "sin tarjeta ni
   anuncios" minus no-card -> "sin anuncios"), never the whole
   search text the user typed. Token-based so the remaining words
   keep their original spelling/accents. */
const INTENT_STRIP = {
  freeOnly: [/\b(gratis|gratuito|gratuita|free|nivel gratuito|plan gratuito|free tier|realmente gratis|totalmente gratis|completamente gratis|completely free|totally free|fully free|truly free|real free|gratis de verdad|100\s*%\s*(free|gratis)|free of charge|free of cost|sin coste|sin costo)\b/g],
  noFreeOnly: [/\b(no free tier|without a free tier|sin nivel gratuito|paid only|only paid|solo de pago|de pago|no free|not free|sin gratis|no gratis|no es gratis|pagado|pagada)\b/g],
  noExpire: [/\b(sin vencimiento|sin caducidad|no vencimiento|without expiry|without expiration|no expiry|never expires?|does not expire|no vence|no caduca|nunca vence|permanente|permanent|indefinidamente|indefinitely|para siempre|forever|expiry-free|libre de vencimiento|free of expiry)\b/g],
  hasExpire: [/\b(con vencimiento|con caducidad|with expiry|expires soon|expiring|vencimiento|caducidad|expiry|expiration)\b/g],
  excludeClosed: [/\b(sin cerrado|sin cerrada|no cerrado|not closed|without closed|sin cierre|abierto|abierta|open only|only open|solo abiertos?|free of closed|libre de cerrado)\b/g],
  closedOnly: [/\b(cerrado|cerrada|cerrados|closed|shut down|clausurado|clausurada)\b/g],
  noCard: [/\b(ni|nor|and|y)\s+(tarjeta( de credito)?|credit cards?|cards?)\b/g, /\b(sin tarjeta( de credito)?|no tarjeta( de credito)?|without( a| an| any)?( credit)? cards?|no( credit)? cards?( required| needed)?|card not required|tarjeta no requerida|no requiere tarjeta|libre de tarjeta|free (of|from) (a |any )?(credit )?cards?|card-free|credit-card-free|ninguna tarjeta|tampoco tarjeta|tarjeta tampoco|tarjeta no quiero|no quiero( una)? tarjeta)\b/g],
  trialOnly: [/\b(prueba gratuita|prueba gratis|free trial|trial gratuito|trial|prueba)\b/g],
  noTrial: [/\b(sin prueba gratuita|sin prueba|no prueba|without trial|no trial|not trial|trial-free|libre de prueba|free of trial|no quiero( una)? prueba)\b/g],
  creditOnly: [/\b(free credits?|creditos gratis|creditos gratuitos|credito gratis|signup credits?|creditos de registro|creditos|credits)\b/g],
  freeApi: [/\b(free api|api gratis|api gratuita|api gratuito|free api tier|api free tier)\b/g],
  openSource: [/\b(codigo abierto|open source|open-source|fuente abierta)\b/g],
  noSignup: [/\b(sin registrarse|sin registrar|no registrarse|sin registro|sin necesidad de registro|no hace falta registrarse|no signup|no sign up|without signup|without signing up|without registering|without registration|no registration|no need to sign up|sin cuenta|no account|sin crear cuenta|registro libre|libre de registro|signup-free|sign-up-free|registration-free|account-free|free (of|from) (signup|registration|account))\b/g],
  signupRequired: [/\b(con registro|registro requerido|registro obligatorio|con cuenta|cuenta requerida|signup required|sign up required|registration required|account required|with signup|with registration)\b/g],
  sortFreeFirst: [/\b(free first|gratis primero|gratuito primero|free tiers first|niveles gratuitos primero)\b/g],
  accessExact: [/\b(api only|only api|solo api|solamente api|unicamente api|app only|only app|solo app|solamente app|unicamente app|solo web|web only|api \+ app|api and app|api y app|ambos accesos)\b/g],
  access: [/^(api|app)$/g],
  neutral: [/\b(con o sin|with or without|no me importa|me da igual|da igual|either way|tarjeta no importa|anuncios no importa|card does not matter|ads do not matter)\b[^,;]*/g],
};
const REQUIRE_STRIP = {
  "card_required:true": [/\b(tarjeta requerida|tarjeta necesaria|card required|credit card required|requiere( una)? tarjeta|credit card|tarjeta de credito|tarjeta|card)\b/g],
  "card_required:false": INTENT_STRIP.noCard,
  "card_required:null": [/\b(tarjeta desconocida|requisito de tarjeta desconocido|card unknown|card requirement unknown|unknown|desconocida|desconocido)\b/g],
  "ads_free_tier:false": [/\b(ni|nor|and|y)\s+(anuncios|publicidad|ads|advertising)\b/g, /\b(sin anuncios|sin publicidad|no anuncios|no ads|without ads|without advertising|without advertisements|without adverts|libre de anuncios|free (of|from) ads|ads-free|ad-free|ningun anuncio|tampoco anuncios|anuncios tampoco|no quiero anuncios)\b/g],
  "ads_free_tier:true": [/\b(con anuncios|con publicidad|with ads|anuncios|publicidad|ads|advertising)\b/g],
  "watermark_free:false": [/\b(ni|nor|and|y)\s+(marca de agua|watermark)\b/g, /\b(sin marca de agua|no marca de agua|no watermark|without( a)? watermark|libre de marca de agua|free (of|from) watermark|watermark-free)\b/g],
  "watermark_free:true": [/\b(con marca de agua|with( a)? watermark|marca de agua|watermark)\b/g],
  "trains_on_data_free:false": [/\b(ni|nor|and|y)\s+(entrenamiento|training)\b/g, /\b(sin entrenamiento|no entrenamiento|no entrena|sin entrenar|que no entrena|no training|without training|libre de entrenamiento|free (of|from) training|training-free|does not train|doesn't train|no entrenan)\b/g],
  "trains_on_data_free:true": [/\b(con entrenamiento|entrena con datos|entrenan con datos|trains on data|training on data|with training|entrenamiento|training)\b/g],
  "commercial_use_free:false": [/\b(ni|nor|and|y)\s+(uso comercial|commercial use)\b/g, /\b(sin uso comercial|uso no comercial|no comercial|no uso comercial|non-commercial|not commercial|no commercial( use)?|without commercial( use)?|commercial not allowed|uso comercial no permitido|libre de uso comercial)\b/g],
  "commercial_use_free:true": [/\b(con uso comercial|uso comercial( permitido)?|commercial use( allowed)?|comercial|commercial)\b/g],
};
function removeIntentFromQuery(q, intentKey) {
  // Parser spans first (cycle29): the span is the exact token range
  // that created the intent, verified by re-parsing in search-core,
  // so removal can never invert what remains ("sin tarjeta o
  // anuncios" minus no-card -> "sin anuncios", never "anuncios";
  // union minus a side keeps the other side, never AND).
  try {
    const parsed = parseQuery(q, { spans: intentKey });
    const span = parsed.spans && parsed.spans[intentKey];
    if (span) {
      const toks = String(q || "").trim().split(/\s+/).filter(Boolean);
      if (toks.length) {
        let out = [...toks.slice(0, span.start),
          ...(span.replacement ? [span.replacement] : []),
          ...toks.slice(span.end)];
        // Removing a union side also removes its o/or connector.
        if (intentKey.startsWith("unionSide:")) {
          const idx = Number(intentKey.split(":")[1]);
          const normTok = (w) => String(w).toLowerCase().normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "");
          if (idx === 0 && out.length && ["o", "or"].includes(normTok(out[0])))
            out = out.slice(1);
          else if (out.length && ["o", "or"].includes(normTok(out[out.length - 1])))
            out = out.slice(0, -1);
        }
        return out.join(" ").replace(/\s*[,;:&+]\s*$/g, "").trim();
      }
    }
  } catch (e) { /* fall through to the regex strip below */ }
  const normWord = (w) => String(w || "").toLowerCase().normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
  // Work on a normalized copy but keep a map back to original tokens:
  // patterns match normalized text, removal drops whole tokens.
  const tokens = String(q || "").split(/(\s+|[,;:&+])/).filter((x) => x !== "");
  const norm = tokens.map(normWord).join("");
  let patterns = INTENT_STRIP[intentKey] || [];
  if (intentKey.startsWith("req:")) patterns = REQUIRE_STRIP[intentKey.slice(4)] || [];
  if (intentKey.startsWith("country:") || intentKey.startsWith("excluded:") ||
      intentKey === "taxonomy" || intentKey === "union") {
    // Country/taxonomy/union phrases are the query's own words; the
    // chip removal clears those words via the parsed labels below.
    patterns = [];
  }
  let out = norm;
  for (const re of patterns) out = out.replace(re, " ");
  if (!patterns.length) {
    // Fallback for country/taxonomy: drop the label words the parser
    // consumed (country names / taxonomy label), keep the rest.
    const parsed = parseQuery(q);
    const drop = new Set();
    if (intentKey === "taxonomy" && parsed.taxonomy)
      for (const w of parsed.taxonomy.split("-")) drop.add(w);
    out = out.split(/\s+/).filter((w) => !drop.has(w)).join(" ");
    if (intentKey.startsWith("country:") || intentKey.startsWith("excluded:"))
      out = out.replace(/\b(disponible en|available in|funciona en|works in|no disponible en|not available in|en|in|desde)\b/g, " ");
  }
  // List repair: a dangling connector before a decision noun keeps
  // the negation ("sin tarjeta ni anuncios" - noCard -> the leftover
  // "ni anuncios" means "sin anuncios"); other dangling connectors go.
  out = out.replace(/^\s*(ni|nor)\s+(?=(anuncios|publicidad|ads|tarjeta|card|marca de agua|watermark|uso comercial|commercial|entrenamiento|training|creditos|credits|prueba|trial|registro|signup|vencimiento|expiry|cerrado|closed)\b)/, "sin ")
           .replace(/\b(sin|no|without)\s+(ni|nor|and|y|o|or)\b/g, "$1")
           .replace(/(^|\s)(ni|nor|and|y|o|or|pero|but)(?=\s|$)/g, " ")
           .replace(/\s*[,;:&+]\s*/g, " ")
           .replace(/\s+/g, " ").trim();
  // Restore original spelling for surviving tokens (match by norm).
  const originals = new Map();
  for (const tok of tokens)
    if (/[^\s,;:&+]/.test(tok) && !originals.has(normWord(tok)))
      originals.set(normWord(tok), tok);
  return out.split(" ").filter(Boolean)
    .map((w) => originals.get(w) || w).join(" ");
}
function activeFilters() {
  const out = [];
  if (state.q.trim()) out.push(["q", `“${state.q.trim()}”`]);
  // Parsed query intents are visible too: a hard filter hiding in the
  // search text must never be invisible (country, trial, exact access,
  // decision values, free API, union). Chip keys name the intent so
  // removing one chip strips only that intent from the query.
  if (state.q.trim()) {
    const parsed = parseQuery(state.q);
    const intent = (key, label) => out.push(["q:" + key, label]);
    if (parsed.union) {
      intent("union", t("any of: ", "cualquiera de: ") + parsed.union.join(" / "));
      // Each side is its own visible, removable chip: the o/or scope
      // is never hidden inside the union label alone.
      parsed.union.forEach((side, i) =>
        intent("unionSide:" + i, t("any of: ", "cualquiera de: ") + side));
    }
    if (parsed.negatedOrScope)
      intent("negatedOrScope", t("\u201cor\u201d after a negation = neither (both excluded, from search)",
        "\u00abo\u00bb tras negaci\u00f3n = ninguno (ambos excluidos, de la b\u00fasqueda)"));
    for (const c of parsed.countries || [])
      intent("country:" + c, t("Not known excluded: ", "No consta excluido: ") + c);
    for (const c of parsed.excludedCountries || [])
      intent("excluded:" + c, t("Known excluded: ", "Excluido confirmado: ") + c);
    if (parsed.freeOnly) intent("freeOnly", t("Free tier (from search)", "Nivel gratuito (de la búsqueda)"));
    if (parsed.noFreeOnly) intent("noFreeOnly", t("No free tier (from search)", "Sin nivel gratuito (de la búsqueda)"));
    if (parsed.noExpire) intent("noExpire", t("Never expires (from search)", "Nunca vence (de la búsqueda)"));
    if (parsed.hasExpire) intent("hasExpire", t("Has expiry (from search)", "Con vencimiento (de la búsqueda)"));
    if (parsed.excludeClosed) intent("excludeClosed", t("Open only (from search)", "Solo abiertos (de la búsqueda)"));
    if (parsed.closedOnly) intent("closedOnly", t("Closed (from search)", "Cerrado (de la búsqueda)"));
    if (parsed.access) intent("access", t("Access: ", "Acceso: ") + parsed.access + t(" (incl. API + app)", " (incl. API + app)"));
    if (parsed.neutral) intent("neutral",
      t("No preference", "Sin preferencia") +
      ((parsed.neutralNouns || []).length
        ? t(" on: ", " sobre: ") + parsed.neutralNouns.join(", ") : "") +
      t(" (from search)", " (de la búsqueda)"));
    if (parsed.noCard) intent("noCard", t("No card (from search)", "Sin tarjeta (de la búsqueda)"));
    if (parsed.trialOnly) intent("trialOnly", t("Trial/credit only (from search)", "Solo prueba/crédito (de la búsqueda)"));
    if (parsed.noTrial) intent("noTrial", t("No trial (from search)", "Sin prueba (de la búsqueda)"));
    if (parsed.creditOnly) intent("creditOnly", t("Credit offers (from search)", "Ofertas con créditos (de la búsqueda)"));
    if (parsed.freeApi) intent("freeApi", t("Free API (from search)", "API gratuita (de la búsqueda)"));
    if (parsed.openSource) intent("openSource", t("Open source (from search)", "Código abierto (de la búsqueda)"));
    if (parsed.noSignup) intent("noSignup", t("No signup (from search)", "Sin registro (de la búsqueda)"));
    if (parsed.signupRequired) intent("signupRequired", t("Signup required (from search)", "Registro requerido (de la búsqueda)"));
    if (parsed.sortFreeFirst) intent("sortFreeFirst", t("Free first ordering (from search)", "Orden gratis primero (de la búsqueda)"));
    if (parsed.accessExact) intent("accessExact", t("Access exactly: ", "Acceso exacto: ") + parsed.accessExact);
    if (parsed.taxonomy) intent("taxonomy", t("Category/use: ", "Categoría/uso: ") +
      (parsed.taxonomyKind === "use" ? useCaseLabel(parsed.taxonomy)
        : categoryLabel(parsed.taxonomy)));
    const REQUIRE_LABELS = {
      card_required: [t("Card required", "Tarjeta requerida"), t("No card required", "Sin tarjeta"), t("Card requirement unknown", "Requisito de tarjeta desconocido")],
      watermark_free: [t("Watermark on free tier", "Marca de agua en el nivel gratuito"), t("No watermark", "Sin marca de agua")],
      ads_free_tier: [t("Ads on free tier", "Anuncios en el nivel gratuito"), t("No ads", "Sin anuncios")],
      trains_on_data_free: [t("Trains on free-tier data", "Entrena con datos del nivel gratuito"), t("Does not train on free-tier data", "No entrena con datos del nivel gratuito")],
      commercial_use_free: [t("Commercial use allowed", "Uso comercial permitido"), t("No commercial use", "Sin uso comercial")],
    };
    for (const [k, v] of Object.entries(parsed.require || {})) {
      const pair = REQUIRE_LABELS[k];
      // Unknown chip names the REQUIREMENT as unknown ("Card
      // requirement unknown"), never the positive value + unknown;
      // every search-intent chip says it came from the search, and
      // removing it strips only that intent phrase from the query.
      intent("req:" + k + ":" + v, (pair ? (v === null ? (pair[2] ||
          `${pair[0]}: ${t("unknown", "no consta")}`) : pair[v ? 0 : 1])
        : `${INTENT_LABELS[k] || k}: ${v === null ? t("unknown", "no consta") : v}`)
        + t(" (from search)", " (de la búsqueda)"));
    }
  }
  if (state.cat !== "all") out.push(["cat", categoryLabel(state.cat)]);
  if (state.use !== "all") out.push(["use", t("Use case: ", "Caso de uso: ") + useCaseLabel(state.use)]);
  for (const k of Object.keys(FILTER_LABELS)) if (state[k])
    out.push([k, ES() ? FILTER_LABELS_ES[k] : FILTER_LABELS[k]]);
  if (state.card === "true") out.push(["card", t("Card required", "Tarjeta requerida")]);
  if (state.card === "unknown") out.push(["card", t("Card unknown", "Tarjeta no consta")]);
  if (state.free !== "all") out.push(["free", state.free === "yes"
    ? t("Real free tier (recurring, open)", "Nivel gratuito real (recurrente, abierto)") : t("No free tier", "Sin nivel gratuito")]);
  if (state.access !== "all") out.push(["access", t("Access: ", "Acceso: ") +
    ({ api: "API (incl. API + app)", app: t("App / web (incl. API + app)", "App / web (incl. API + app)"), both: "API + app" }[state.access] || state.access)]);
  if (state.country) out.push(["country", t("Not known excluded: ", "No consta excluido: ") + state.country]);
  // Sort order and include-unknown are display options, not filters:
  // they must not hide the changes section or pose as the empty cause.
  if (state.stackOnly) out.push(["stackonly", (state.sharedStack
    ? t("Shared stack", "Lista compartida") : "Mi Stack") + t(" only", " solamente")]);
  return out;
}
function renderActiveFilters() {
  const el = $("#active-filters"); if (!el) return;
  const act = activeFilters();
  el.hidden = !act.length;
  el.innerHTML = act.length ? act.map(([k,label])=>
    `<button type="button" class="active-chip" data-remove-filter="${k}" aria-label="${t("Remove filter", "Quitar filtro")} ${esc(label)}">${esc(label)} ×</button>`).join("") +
    `<button type="button" class="active-chip clear-all" data-clear="1">${t("Clear all", "Limpiar todo")}</button>` : "";
}

/* ---------- rendering ---------- */
function ensureAux() {
  // Unknown-card count line (present in index.html; create if missing).
  let unknown = $("#unknown-count");
  if (!unknown && $("#results-title")) {
    unknown = document.createElement("p");
    unknown.id = "unknown-count";
    unknown.className = "unknown-count";
    $("#results-title").insertAdjacentElement("afterend", unknown);
  }
  let note = $("#search-note");
  if (!note && unknown) {
    note = document.createElement("p");
    note.id = "search-note";
    note.className = "unknown-count";
    note.setAttribute("role", "status");
    unknown.insertAdjacentElement("afterend", note);
  }
  // #empty ships as a <p>; the rescue panel needs block content.
  let empty = $("#empty");
  if (empty && empty.tagName !== "DIV") {
    const div = document.createElement("div");
    div.id = "empty";
    div.className = empty.className || "empty-state";
    div.hidden = empty.hidden;
    empty.replaceWith(div);
    empty = div;
  }
  let more = $("#show-more");
  if (!more && $("#grid")) {
    const wrap = document.createElement("div");
    wrap.className = "rescue-actions show-more-wrap";
    wrap.innerHTML = '<button type="button" class="btn btn-secondary" id="show-more" hidden>Show more</button>';
    ($("#tablewrap") || $("#grid")).insertAdjacentElement("afterend", wrap);
    more = $("#show-more");
  }
  return { unknown, note, empty, more };
}

function render() {
  const grid = $("#grid");
  if (!grid) return;
  const { unknown, note, empty, more } = ensureAux();
  if (!state.loaded) {
    if ($("#results-title")) $("#results-title").textContent = state.loadError
      ? t("Services", "Servicios") : t("Loading services…", "Cargando servicios…");
    if (empty) {
      empty.hidden = !state.loadError;
      if (state.loadError) {
        empty.innerHTML = `<div class="rescue"><h3>${t("Could not load the dataset", "No se pudieron cargar los datos")}</h3>
          <p>${t("Check your connection and try again. Anything you typed in the search box is kept.", "Revisa tu conexión e inténtalo de nuevo. Lo que escribiste en el buscador se conserva.")}</p>
          <div class="rescue-actions"><button type="button" class="chip" data-retry="1">${t("Retry", "Reintentar")}</button></div></div>`;
      }
    }
    if (more) more.hidden = true;
    return;
  }
  renderCatMap(); renderActiveFilters();
  const chEl = $("#changes");
  if (chEl && chEl.dataset.loaded) chEl.hidden = activeFilters().length > 0 || state.stackOnly;
  const { list, rescued, base, parsed, hiddenUnknown, hiddenUnknownTotal, contradiction } = searchServices();
  const visible = list.slice(0, state.shown);
  if ($("#results-title")) {
    $("#results-title").textContent = state.stackOnly
      ? t(`Matching services (${list.length} of ${activeStackIds().length} in ${state.sharedStack ? "the shared stack" : "your Mi Stack"})`,
          `Servicios coincidentes (${list.length} de ${activeStackIds().length} en ${state.sharedStack ? "la lista compartida" : "tu Mi Stack"})`)
      : rescued ? t(`Closest matches (${list.length}) — no exact match`,
                    `Coincidencias más cercanas (${list.length}) — sin coincidencia exacta`)
      : t(`Services (${list.length})`, `Servicios (${list.length})`);
  }
  const status = $("#results-status");
  if (status) {
    const _f = activeFilters().filter(([k]) => k !== "q" && !k.startsWith("q:") && k !== "stackonly");
    const msg = contradiction ? contradictionText(contradiction)
      : rescued
      ? t(`No exact match for “${state.q.trim()}”; showing ${list.length} closest match${list.length === 1 ? "" : "es"} (any word).`,
          `Sin coincidencia exacta para «${state.q.trim()}»; mostrando ${list.length} coincidencia${list.length === 1 ? "" : "s"} cercana${list.length === 1 ? "" : "s"} (cualquier palabra).`)
      : list.length
      ? t(`${list.length} service${list.length === 1 ? "" : "s"} found${state.q.trim() ? ` for “${state.q.trim()}”` : ""}.`,
          `${list.length} servicio${list.length === 1 ? "" : "s"} encontrado${list.length === 1 ? "" : "s"}${state.q.trim() ? ` para «${state.q.trim()}»` : ""}.`)
      : state.q.trim() && _f.length
        ? t(`No services match “${state.q.trim()}” with these filters (${_f.map(([,l])=>l).join(", ")}).`,
            `Ningún servicio coincide con «${state.q.trim()}» con estos filtros (${_f.map(([,l])=>l).join(", ")}).`)
        : _f.length ? t(`No services match these filters (${_f.map(([,l])=>l).join(", ")}).`,
                        `Ningún servicio coincide con estos filtros (${_f.map(([,l])=>l).join(", ")}).`)
        : t(`No services found${state.q.trim() ? ` for “${state.q.trim()}”` : ""}.`,
            `Sin servicios${state.q.trim() ? ` para «${state.q.trim()}»` : ""}.`);
    if (status.textContent !== msg) status.textContent = msg;
  }
  if (!list.length && state.q.trim() && !state.stackOnly) noteSearchZero(state.q);
  if (list.length && state.q.trim() && !state.stackOnly) noteSearch(state.q);

  // Unknown counts, always visible once loaded. Hard intent filters show
  // only confirmed values, so the hidden unknowns are disclosed by name.
  if (unknown) {
    const unknownCount = base.filter((s) => s.card_required !== true && s.card_required !== false).length;
    const msgs = [];
    const INTENT_LABELS_ES = { card_required: "tarjeta",
      watermark_free: "marca de agua", ads_free_tier: "anuncios",
      trains_on_data_free: "entrenamiento",
      commercial_use_free: "uso comercial", expires: "vencimiento" };
    const intentLabel = (k) => ES() ? (INTENT_LABELS_ES[k] || k)
      : (INTENT_LABELS[k] || k);
    const partitionParts = Object.entries(hiddenUnknown)
      .filter(([, n]) => n > 0)
      .map(([k, n]) => `${intentLabel(k)}: ${n}`);
    const partitionShown = !state.includeUnknown && hiddenUnknownTotal > 0 && partitionParts.length > 1;
    if (partitionShown)
      msgs.push(t(`Hidden for unknown data: ${hiddenUnknownTotal} (${partitionParts.join(", ")}; each counted once).`,
                  `Ocultos por dato desconocido: ${hiddenUnknownTotal} (${partitionParts.join(", ")}; cada uno contado una vez).`));
    for (const k of partitionShown ? [] : Object.keys(parsed.require || {})) {
      const n = hiddenUnknown[k] || 0;
      msgs.push(t(`“${intentLabel(k)}” filter: only confirmed values are shown; ${n} matching service${n === 1 ? "" : "s"} with unknown status ${n === 1 ? "is" : "are"} hidden.`,
                  `Filtro «${intentLabel(k)}»: solo valores confirmados; ${n} servicio${n === 1 ? "" : "s"} con dato desconocido ${n === 1 ? "queda oculto" : "quedan ocultos"}.`));
    }
    if (!partitionShown && (state.nocard || parsed.noCard)) {
      const n = hiddenUnknown.card_required || 0;
      msgs.push(t(`“No card required” is on: ${n} matching service${n === 1 ? "" : "s"} with unknown card status ${n === 1 ? "is" : "are"} hidden — only confirmed no-card services are shown.`,
                  `«Sin tarjeta» está activado: ${n} servicio${n === 1 ? "" : "s"} coincidente${n === 1 ? "" : "s"} sin constar si pide tarjeta ${n === 1 ? "queda oculto" : "quedan ocultos"}; solo se muestran los confirmados sin tarjeta.`));
    }
    if (!partitionShown && parsed.noExpire) {
      const n = hiddenUnknown.expires || 0;
      msgs.push(t(`“Never expires” filter: only confirmed never-expiring tiers are shown; ${n} matching service${n === 1 ? "" : "s"} with unknown expiry ${n === 1 ? "is" : "are"} hidden.`,
                  `Filtro «Nunca vence»: solo se muestran niveles confirmados sin vencimiento; ${n} servicio${n === 1 ? "" : "s"} con vencimiento desconocido ${n === 1 ? "queda oculto" : "quedan ocultos"}.`));
    }
    for (const [on, field, label] of [
        [state.commercial, "commercial_use_free", t("Commercial use OK", "Uso comercial OK")],
        [state.notrain, "trains_on_data_free", t("Doesn't train on data", "No entrena con datos")],
        [state.noads, "ads_free_tier", t("No ads", "Sin anuncios")],
        [state.nowatermark, "watermark_free", t("No watermark", "Sin marca de agua")]]) {
      if (partitionShown || !on || parsed.require[field] !== undefined) continue;
      const n = hiddenUnknown[field] || 0;
      msgs.push(t(`“${label}” is on: only confirmed values are shown; ${n} matching service${n === 1 ? "" : "s"} with unknown status ${n === 1 ? "is" : "are"} hidden.`,
                  `«${label}» está activado: solo se muestran valores confirmados; ${n} servicio${n === 1 ? "" : "s"} coincidente${n === 1 ? "" : "s"} con estado desconocido ${n === 1 ? "queda oculto" : "quedan ocultos"}.`));
    }
    if (!partitionShown && state.noexpire && !parsed.noExpire) {
      const n = hiddenUnknown.expires || 0;
      msgs.push(t(`“Never expires” is on: only confirmed never-expiring tiers are shown; ${n} matching service${n === 1 ? "" : "s"} with unknown expiry ${n === 1 ? "is" : "are"} hidden.`,
                  `«Nunca vence» está activado: solo se muestran niveles confirmados sin vencimiento; ${n} servicio${n === 1 ? "" : "s"} con vencimiento desconocido ${n === 1 ? "queda oculto" : "quedan ocultos"}.`));
    }
    const queryCountry = (parsed.countries || [])[0] || "";
    if (state.country || queryCountry) {
      const shownCountry = state.country || queryCountry;
      const n = list.filter((s) => !s.region_scope || s.region_scope === "unknown").length;
      const termsN = list.filter((s) => s.region_scope === "terms-restricted" || s.region_scope === "supported-list").length;
      msgs.push(t(`Country ${shownCountry}: only services known to exclude it are hidden; region is unknown for ${n} matching service${n===1?"":"s"} and ${termsN} ${termsN===1?"carries":"carry"} terms/supported-list restrictions without a recorded exclusion for ${shownCountry}, so inclusion is not confirmed availability.`,
                  `País ${shownCountry}: solo se ocultan los servicios que consta que lo excluyen; la región es desconocida en ${n} servicio${n===1?"":"s"} coincidente${n===1?"":"s"} y ${termsN} ${termsN===1?"tiene":"tienen"} restricciones en términos o lista de países sin exclusión registrada para ${shownCountry}, así que aparecer no confirma disponibilidad.`));
    }
    // One distinct count + button for every unknown-hiding filter (no-card
    // and the decision filters): include_unknown=1 lets them through.
    let unknownBtn = "";
    if (!state.includeUnknown && hiddenUnknownTotal > 0) {
      unknownBtn = ` <button type="button" class="chip" data-include-unknown="1">${t(
        `Show ${hiddenUnknownTotal} unknown too`, `Mostrar también ${hiddenUnknownTotal} desconocido${hiddenUnknownTotal===1?"":"s"}`)}</button>`;
    } else if (state.includeUnknown) {
      msgs.push(t("Services with unknown status for these filters are included (labelled unknown on each card).",
                  "Los servicios con estado desconocido para estos filtros están incluidos (marcados como desconocido en cada tarjeta)."));
      unknownBtn = ` <button type="button" class="chip" data-include-unknown="0">${t(
        "Hide unknown again", "Ocultar desconocidos")}</button>`;
    }
    if (msgs.length || unknownBtn) {
      unknown.innerHTML = esc(msgs.join(" ")) + unknownBtn;
      unknown.hidden = false;
    } else if (base.length) {
      unknown.textContent = t(
        `Card requirement is unknown for ${unknownCount} of the ${base.length} matching services.`,
        `No consta si pide tarjeta en ${unknownCount} de los ${base.length} servicios coincidentes.`);
      unknown.hidden = false;
    } else unknown.hidden = true;
  }
  if (note) {
    if (rescued) {
      note.innerHTML = t(
        `No service matches every word of “${esc(state.q)}”, so these are the closest matches (any word).`,
        `Ningún servicio coincide con todas las palabras de «${esc(state.q)}»; estas son las coincidencias más cercanas (cualquier palabra).`) +
        ` <button type="button" class="chip" data-clear="1">${t("Clear search &amp; filters", "Limpiar búsqueda y filtros")}</button>`;
      note.hidden = false;
    } else if (list.length > visible.length) {
      note.textContent = t(`Showing ${visible.length} of ${list.length} services.`,
                           `Mostrando ${visible.length} de ${list.length} servicios.`);
      note.hidden = false;
    } else note.hidden = true;
  }

  if (empty) {
    empty.hidden = list.length > 0;
    if (!list.length) empty.innerHTML = emptyHtml(contradiction);
  }
  grid.hidden = state.view==="table"; grid.classList.toggle("summary-list", state.view==="summary");
  const tablewrap = $("#tablewrap");
  if (tablewrap) tablewrap.hidden = state.view!=="table";
  const tbody = document.querySelector("#compare tbody");
  if (state.view==="table") {
    grid.innerHTML = ""; // no previous cards left in the DOM
    if (tbody) tbody.innerHTML = visible.map(tableRowHtml).join("");
  } else {
    if (tbody) tbody.innerHTML = ""; // no previous table left in the DOM
    grid.innerHTML = visible.map(state.view==="summary"?summaryLineHtml:cardHtml).join("");
  }
  if (more) {
    const remaining = list.length - visible.length;
    more.hidden = remaining <= 0;
    if (remaining > 0) more.textContent = t(
      `Show more services (${remaining} remaining)`,
      `Mostrar más servicios (quedan ${remaining})`);
  }
}

function scrollToResults(){const el=$("#results-title");if(el)el.scrollIntoView({block:"start"});}
function clearAll() {
  // Clear search & filters only: compare selection and Mi Stack/shared
  // view are separate state and must not silently disappear.
  state.q = ""; state.nocard = false; state.card = "any"; state.noexpire = false;
  state.free = "all"; state.access = "all"; state.cat = "all"; state.use = "all"; state.sort = "relevance";
  state.commercial = state.notrain = state.noads = state.nowatermark = false; state.country = "";
  state.includeUnknown = false;
  state.shown = PAGE_SIZE;
  reflectControls();
  syncUrl(true);
  render();
  syncCompareStackUi();
}
function setQuery(value) {
  state.q = value;
  state.shown = PAGE_SIZE;
  const q = $("#q"); if (q) q.value = value;
  syncUrl(true);
  render();
}

/* ---------- wiring: listeners first, fetch second ---------- */
let bound = false;
function bindControls() {
  if (bound) return;
  bound = true;
  ensureAux();
  const accessSel = $("#accessfilter");
  if (accessSel) { // make the api∪both semantics visible in the label
    const opt = accessSel.querySelector('option[value="api"]');
    if (opt) opt.textContent = "API (incl. API + app)";
  }
  reflectControls(); // URL state (init/readUrlState) wins over markup defaults
  let timer = null;
  let urlTimer = null;
  const q = $("#q");
  if (q) {
    if (!state.q) state.q = q.value || ""; // keep anything typed before/without JS data
    q.addEventListener("input", (e) => {
      state.q = e.target.value; // recorded immediately, even while loading
      state.shown = PAGE_SIZE;
      clearTimeout(timer);
      timer = setTimeout(render, 150); // debounce re-render
      clearTimeout(urlTimer);
      syncUrl(); // immediate replaceState: URL never stale
    });
    q.addEventListener("keydown",(e)=>{if(e.key==="Enter"){e.preventDefault();clearTimeout(timer);render();scrollToResults();}});
  }
  const on = (sel, ev, fn) => { const el = $(sel); if (el) el.addEventListener(ev, fn); };
  on("#cardfilter", "change", (e) => { state.card = e.target.value; state.nocard = state.card === "false"; sendEvent("filter_use", { key: "card:" + state.card }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  on("#noexpire", "change", (e) => { state.noexpire = e.target.checked; sendEvent("filter_use", { key: "noexpire:" + (state.noexpire ? "on" : "off") }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  on("#freefilter", "change", (e) => { state.free = e.target.value; sendEvent("filter_use", { key: "free:" + state.free }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  on("#accessfilter", "change", (e) => { state.access = e.target.value; sendEvent("filter_use", { key: "access:" + state.access }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  on("#countryfilter", "change", (e) => { state.country = e.target.value; sendEvent("filter_use", { key: "country:" + (state.country || "any") }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  on("#sortfilter", "change", (e) => { state.sort = e.target.value; state.shown = PAGE_SIZE; syncUrl(true); render(); });
  on("#usefilter", "change", (e) => { state.use = e.target.value; sendEvent("filter_use", { key: "use:" + state.use }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  for (const k of ["commercial","notrain","noads","nowatermark"])
    on("#"+k, "change", (e) => { state[k] = e.target.checked; sendEvent("filter_use", { key: k+":"+(state[k]?"on":"off") }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  document.addEventListener("click", (e) => {
    const c = e.target.closest ? e.target.closest("[data-cat],[data-cat-all],[data-remove-filter]") : null;
    if (!c) return;
    if (c.dataset.catAll) { state.catAll = !state.catAll; syncUrl(true); renderCatMap();
      const b = document.querySelector("[data-cat-all]"); if (b) b.focus({ preventScroll: true }); return; }
    if (c.dataset.cat) { const cat = c.dataset.cat;
      state.cat = state.cat === cat ? "all" : cat; state.shown = PAGE_SIZE;
      syncUrl(true); render();
      const b = document.querySelector(`[data-cat="${CSS.escape(cat)}"]`);
      if (b) b.focus({ preventScroll: true }); return; }
    const k = c.dataset.removeFilter;
    if (k === "q") { state.q = ""; const q = $("#q"); if (q) q.value = ""; }
    else if (k.startsWith("q:")) { state.q = removeIntentFromQuery(state.q, k.slice(2)); const q = $("#q"); if (q) q.value = state.q; }
    else if (k === "cat") state.cat = "all";
    else if (k === "use") state.use = "all";
    else if (k === "free") state.free = "all";
    else if (k === "access") state.access = "all";
    else if (k === "sort") state.sort = "relevance";
    else if (k === "country") state.country = "";
    else if (k === "stackonly") { state.stackOnly=false; state.sharedStack=null; }
    else if (k === "unknown") state.includeUnknown = false;
    else if (k === "card") { state.card = "any"; state.nocard = false; }
    else if (k in FILTER_LABELS) { state[k] = false; if (k === "nocard") state.card = "any"; }
    state.shown = PAGE_SIZE; reflectControls(); syncUrl(true); render();
    const next = document.querySelector("[data-remove-filter]") || $("#q");
    if (next) next.focus({ preventScroll: true });
  });
  document.addEventListener("click", (e) => {
    const btn = e.target.closest ? e.target.closest("[data-view]") : null;
    if (!btn || !["cards", "table", "summary"].includes(btn.dataset.view)) return;
    if (state.view === btn.dataset.view) return;
    state.view = btn.dataset.view; state.table = state.view === "table";
    state.shown = PAGE_SIZE; // a new view starts from the first page
    sendEvent("feature_use", { key: "view_" + state.view }); reflectControls();
    syncUrl(true);
    render();
  });
  // Back/Forward: restore search, filters, compare and shared stack.
  window.addEventListener("popstate", () => {
    try { readUrlState(); } catch { return; }
    syncUrl(); // canonicalize duplicate params in the restored URL
    reflectControls();
    render();
    syncCompareStackUi();
  });
  on("#show-more", "click", (e) => {
    sendEvent("feature_use", { key: "show_more" });
    state.shown += PAGE_SIZE;
    render();
    if (e.target.hidden) { // button gone: land on the last card, not <body>
      const links = document.querySelectorAll("#grid .card h3 a, #grid .summary-line > a, #compare tbody th a");
      if (links.length) links[links.length - 1].focus();
    }
  });
  on("#stacktoggle", "click", () => { sendEvent("feature_use", { key: "stack_only" });
    if (state.sharedStack) { state.sharedStack = null; setStackOnly(true); }
    else setStackOnly(!state.stackOnly); });
  // Compare checkbox on cards (change bubbles; cards are re-rendered).
  document.addEventListener("change", (e) => {
    const box = e.target.closest ? e.target.closest("[data-compare]") : null;
    if (!box) return;
    const { list, added, full } = toggleCompare(state.compare, box.dataset.compare);
    if (!full) sendEvent("feature_use", { key: added ? "compare_add" : "compare_remove" });
    if (full) {
      box.checked = false;
      const note = $("#search-note");
      if (note) {
        note.textContent = t(`Compare holds up to ${MAX_COMPARE} services — remove one from the tray below, then tick this one.`,
          `El comparador admite hasta ${MAX_COMPARE} servicios: quita uno de la bandeja de abajo y marca este.`);
        note.hidden = false;
      }
      return;
    }
    setCompare(list);
  });
  // Star / tray / compare-section / stack-bar actions (all re-rendered nodes).
  document.addEventListener("click", (e) => {
    const t = e.target.closest
      ? e.target.closest("[data-star],[data-compare-remove],[data-stack-off]," +
          "#tray-compare,#tray-clear,#tray-copy,#compare-clear,#compare-close,#compare-copy,#compare-diff," +
          "#stack-copy,#stack-clear,#stack-off,#stack-save-shared")
      : null;
    if (!t) return;
    if (t.dataset.star) {
      const res = toggleStackInfo(state.stack, t.dataset.star);
      if (!res.full)
        sendEvent("feature_use", { key: res.removed ? "stack_remove" : "stack_add" });
      state.stack = res.list;
      state.stackNotice = res.full
        ? (ES() ? `Mi Stack está lleno (${MAX_STACK} servicios): quita uno antes de añadir otro. No se añadió nada.`
                : `Mi Stack is full (${MAX_STACK} services): remove one before adding another. Nothing was added.`)
        : "";
      if (res.full) {
        const note = $("#search-note");
        if (note) { note.textContent = state.stackNotice; note.hidden = false; }
      }
      lsSet(LS_STACK, JSON.stringify(state.stack));
      if (state.stackOnly && !state.sharedStack) {
        render(); // card may leave the view; keep keyboard focus somewhere sane
        const btn = $("#stacktoggle"); if (btn) btn.focus();
      }
      syncCompareStackUi();
    } else if (t.dataset.compareRemove) {
      setCompare(state.compare.filter((id) => id !== t.dataset.compareRemove));
      const next = $("#compare-title") || $("#tray-compare") || $("#q");
      if (next) next.focus();
    } else if (t.dataset.stackOff || t.id === "stack-off") {
      setStackOnly(false);
      const btn = $("#stacktoggle"); if (btn) btn.focus();
    } else if (t.id === "tray-compare") {
      state.compareOpen = true;
      renderCompareSection();
      const section = $("#compare-section");
      const reduce = typeof matchMedia !== "undefined" &&
        matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (section) section.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
      const title = $("#compare-title"); if (title) title.focus({ preventScroll: true });
    } else if (t.id === "tray-clear" || t.id === "compare-clear") {
      setCompare([], { open: false });
      const q = $("#q"); if (q) q.focus();
    } else if (t.id === "compare-close") {
      state.compareOpen = false;
      renderCompareSection();
      const btn = $("#tray-compare"); if (btn) btn.focus();
    } else if (t.id === "compare-diff") {
      state.compareDiff = !state.compareDiff;
      syncUrl();
      renderCompareSection();
      const b = $("#compare-diff"); if (b) b.focus();
    } else if (t.id === "tray-copy") {
      sendEvent("feature_use", { key: "share_compare" }); copyText(shareUrl("compare", state.compare), $("#tray-status"), ES() ? "Enlace de comparación copiado." : "Compare link copied.");
    } else if (t.id === "compare-copy") {
      sendEvent("feature_use", { key: "share_compare" }); copyText(shareUrl("compare", state.compare), $("#compare-status"), ES() ? "Enlace de comparación copiado." : "Compare link copied.");
    } else if (t.id === "stack-copy") {
      sendEvent("feature_use", { key: "share_stack" }); copyText(shareUrl("stack", activeStackIds()), $("#stack-status"), ES() ? "Enlace de la lista copiado." : "Stack link copied.");
    } else if (t.id === "stack-clear") {
      if (typeof confirm !== "undefined" &&
          !confirm(ES() ? `¿Vaciar Mi Stack? Se quita${state.stack.length===1?"":"n"} ${state.stack.length===1?"el":"los"} ${state.stack.length} servicio${state.stack.length===1?"":"s"} con estrella de este navegador.`
                        : `Clear Mi Stack? This removes all ${state.stack.length} starred services from this browser.`)) return;
      state.stack = [];
      lsSet(LS_STACK, "[]");
      render();
      syncCompareStackUi();
      const title = $("#stack-title"); if (title) title.focus();
    } else if (t.id === "stack-save-shared") {
      const merged = [...new Set([...state.stack, ...(state.sharedStack || [])])];
      const dropped = Math.max(0, merged.length - MAX_STACK);
      state.stack = merged.slice(0, MAX_STACK);
      state.stackNotice = dropped
        ? (ES() ? `Mi Stack admite ${MAX_STACK} servicios: se guardaron ${state.stack.length} y ${dropped} no cupieron.`
                : `Mi Stack holds ${MAX_STACK} services: ${state.stack.length} were saved and ${dropped} did not fit.`)
        : "";
      lsSet(LS_STACK, JSON.stringify(state.stack));
      state.sharedStack = null;
      syncUrl();
      render();
      syncCompareStackUi();
    }
  });
  // Rescue / empty / note actions (event delegation; elements are re-rendered).
  document.addEventListener("click", (e) => {
    const t = e.target.closest ? e.target.closest("[data-query],[data-clear],[data-retry],[data-include-unknown],[data-tray-toggle]") : null;
    if (!t) return;
    if (t.dataset.trayToggle) {
      state.trayCollapsed = !state.trayCollapsed;
      renderTray();
      const b = $("[data-tray-toggle]"); if (b) b.focus();
      return;
    }
    if (t.dataset.includeUnknown !== undefined) {
      state.includeUnknown = t.dataset.includeUnknown === "1";
      state.shown = PAGE_SIZE;
      sendEvent("feature_use", { key: "include_unknown_" + (state.includeUnknown ? "on" : "off") });
      syncUrl(true);
      render();
      return;
    }
    if (t.dataset.query) { sendEvent("feature_use", { key: "example_query" }); setQuery(t.dataset.query); const q = $("#q"); if (q) q.focus(); }
    else if (t.dataset.clear) { sendEvent("feature_use", { key: "clear_filters" }); clearAll(); const q = $("#q"); if (q) q.focus(); }
    else if (t.dataset.retry) load();
  });
  // Favicon fallback: hide broken logos (capture phase; error does not bubble).
  document.addEventListener("error", (e) => {
    const t = e.target;
    if (t && t.classList && t.classList.contains("favicon")) t.remove();
  }, true);
  bindSupport();
}

/* Support block: presets/custom, pledge exact amount, claim, donors wall. */
function bindSupport() {
  const addr = $("#addr");
  const amountOut = $("#support-amount");
  const status = $("#copy-status");
  const nameIn = $("#donor-name");
  const customIn = $("#donor-custom");
  let amount = "5";
  let exactAmount = null;
  const say = (m) => { if (status) status.textContent = m; };
  const chosen = () => {
    const c = customIn && customIn.value.trim();
    return c ? c : amount;
  };
  const named = () => !!(nameIn && nameIn.value.trim());
  const validAmount = () => { const n = Number(chosen()); return Number.isInteger(n) && n >= 1 && n <= 10000; };
  const showAmount = () => {
    const ok = validAmount() || !!exactAmount;
    const pledge = $("#pledge-btn"); if (pledge) pledge.disabled = !ok;
    document.querySelectorAll('[data-copy="amount"]').forEach(b => { b.disabled = !ok; });
    if (customIn) customIn.setAttribute("aria-invalid", String(!!customIn.value.trim() && !validAmount()));
    if (!amountOut) return;
    if (!ok) { amountOut.textContent = "a whole amount of 1 USDT or more"; return; }
    // A named donor must never see the round amount as the final amount:
    // only the pledged exact amount (with identifying decimals) is final.
    amountOut.textContent = exactAmount
      ? exactAmount + " USDT"
      : named() ? chosen() + " USDT + your identifying decimals" : chosen() + " USDT";
  };
  if (nameIn) nameIn.addEventListener("input", () => { exactAmount = null; showAmount(); });
  document.querySelectorAll(".preset[data-amount]").forEach((btn) => {
    btn.addEventListener("click", () => {
      amount = btn.dataset.amount; exactAmount = null;
      sendEvent("donation_preset", { key: amount });
      if (customIn) customIn.value = "";
      document.querySelectorAll(".preset[data-amount]").forEach((b) =>
        b.setAttribute("aria-pressed", b === btn ? "true" : "false"));
      showAmount(); say("");
    });
  });
  if (customIn) customIn.addEventListener("input", () => {
    exactAmount = null;
    document.querySelectorAll(".preset[data-amount]").forEach(b => b.setAttribute("aria-pressed", "false"));
    showAmount();
    if (customIn.value.trim() && !validAmount()) say("Enter a whole USDT amount of 1 or more.");
    else say("");
  });
  if (customIn) customIn.addEventListener("change", () => sendEvent("donation_preset", { key: "custom" }));
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (btn.dataset.copy === "amount" && !exactAmount && !validAmount()) {
        say("Enter a whole USDT amount of 1 or more."); return;
      }
      if (btn.dataset.copy === "amount" && named() && !exactAmount) {
        say("Tap “Get my exact amount” first — sending the round amount will not put your name on the donors wall automatically.");
        return;
      }
      const text = btn.dataset.copy === "amount" ? (exactAmount || chosen()) : (addr ? addr.textContent.trim() : "");
      if (!text) { say("Nothing to copy."); return; }
      try {
        await navigator.clipboard.writeText(text);
        sendEvent(btn.dataset.copy === "amount" ? "copy_amount" : "copy_address");
        say(btn.dataset.copy === "amount"
          ? `Copied ${text} — paste it exactly as the amount in your wallet.`
          : "Address copied. Send only USDT on BNB Smart Chain (BEP-20).");
      } catch { sendEvent("error", { key: "copy_error" }); say("Copy failed in this browser — select the text and copy it manually."); }
    });
  });
  const pledgeBtn = $("#pledge-btn");
  if (pledgeBtn) pledgeBtn.addEventListener("click", async () => {
    const base = Number(chosen());
    if (!Number.isInteger(base) || base < 1 || base > 10000) {
      say("Amount must be a whole number of USDT, at least 1."); return;
    }
    pledgeBtn.disabled = true; say("Getting your exact amount…");
    try {
      const res = await fetch(WORKER_URL + "/api/pledge", {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ name: nameIn ? nameIn.value.trim() : "", amount: base }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || ("HTTP " + res.status));
      exactAmount = data.exact_amount;
      sendEvent("pledge_created");
      if (addr && data.address) addr.textContent = data.address;
      showAmount();
      say(data.name
        ? `Send exactly ${exactAmount} USDT within 72 hours and “${data.name}” appears on the donors wall automatically.`
        : `Send exactly ${exactAmount} USDT within 72 hours. No name given, so it stays anonymous.`);
    } catch (e) {
      sendEvent("error", { key: "pledge_error" });
      say("Could not get an exact amount (" + e.message + "). You can still donate any amount to the address below; use the transaction-hash claim to add your name after.");
    } finally { showAmount(); }
  });
  showAmount();
  const claimBtn = $("#claim-btn");
  if (claimBtn) claimBtn.addEventListener("click", async () => {
    const name = ($("#claim-name") || {}).value || "";
    const tx = (($("#claim-tx") || {}).value || "").trim();
    if (!name.trim()) { say("Enter the public name for the claim."); return; }
    if (!/^0x[0-9a-fA-F]{64}$/.test(tx)) { say("Transaction hash must be 0x followed by 64 hex characters."); return; }
    claimBtn.disabled = true; say("Checking the transaction on-chain…");
    try {
      const res = await fetch(WORKER_URL + "/api/claim", {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ name: name.trim(), tx_hash: tx }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) throw new Error(data.error || "not claimed (already named?)");
      sendEvent("claim_done");
      say(`Claimed — “${data.name}” is on the donors wall. Thank you!`);
      loadDonors();
    } catch (e) { sendEvent("error", { key: "claim_error" }); say("Claim failed: " + e.message); }
    finally { claimBtn.disabled = false; }
  });
  // Donors wall is below the fold: fetch only when support nears viewport,
  // saving a Worker request on every homepage load that never scrolls there.
  const support = $("#support");
  if (support && typeof IntersectionObserver !== "undefined") {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((en) => en.isIntersecting)) { io.disconnect(); sendEvent("support_view"); loadDonors(); }
    }, { rootMargin: "400px" });
    io.observe(support);
  } else {
    loadDonors();
  }
}

async function loadDonors() {
  const wall = $("#donors-wall");
  const list = $("#donors-list");
  if (!wall || !list) return;
  try {
    const res = await fetch(WORKER_URL + "/api/donors");
    if (!res.ok) return;
    const data = await res.json();
    const donors = Array.isArray(data.donors) ? data.donors : [];
    if (!donors.length) { wall.hidden = true; return; }
    list.innerHTML = donors.map((d) => {
      const tx = safeUrl(d.tx);
      const amt = esc(d.amount_usdt) + " USDT";
      return `<li><span>${esc(d.name)}</span><span>${tx ? `<a href="${esc(tx)}" rel="noopener">${amt}</a>` : amt}</span></li>`;
    }).join("");
    const total = $("#donors-total");
    if (total && data.total_usdt) total.textContent = `Total received: ${data.total_usdt} USDT in ${data.donations} donation(s). Thank you!`;
    wall.hidden = false;
  } catch { sendEvent("error", { key: "donors_load" }); /* wall stays hidden */ }
}

async function load() {
  state.loadError = false;
  render();
  const idle = (fn) => (typeof requestIdleCallback !== "undefined")
    ? requestIdleCallback(fn, { timeout: 4000 }) : setTimeout(fn, 1500);
  try {
    let data = null;
    const res = await fetch("data/services-lite.json").catch(()=>null);
    if (res && res.ok) {
      // Invalid lite JSON falls back to the full dataset, never dead-ends.
      try { const lite = await res.json(); if (Array.isArray(lite)) data = lite; } catch { data = null; }
    }
    if (!data) {
      const fullRes = await fetch("data/services.json");
      if (!fullRes.ok) throw new Error(`HTTP ${fullRes.status}`);
      data = await fullRes.json();
    }
    if (!Array.isArray(data)) throw new Error("dataset is not a list");
    state.services = data;
    state.services.forEach(indexService);
    state.loaded = true;
    // Re-read controls: typing/filtering during the load is preserved.
    const q = $("#q"); if (q && q.value !== state.q) state.q = q.value;
    const latest = state.services.map((s) => s.verified_at).filter(Boolean).sort().at(-1);
    const free = state.services.filter((s) => s.offer_type === "recurring_free" &&
      (!s.service_status || s.service_status === "open")).length;
    const finite = state.services.filter((s) => s.offer_type === "finite_free" &&
      (!s.service_status || s.service_status === "open")).length;
    const meta = $("#meta");
    if (meta) meta.textContent = t(
      `${state.services.length} services · ${free} with a real free tier (+${finite} finite) · last verified ${latest || "—"}`,
      `${state.services.length} servicios · ${free} con nivel gratuito real (+${finite} finitos) · última verificación ${latest || "—"}`);
    // Invalid ?cat= canonicalizes to all instead of a silent 0 with an
    // invented category chip.
    if (state.cat !== "all" &&
        !state.services.some((s) => s.category === state.cat)) state.cat = "all";
    if (state.use !== "all" &&
        !state.services.some((s) => (s.use_cases || []).includes(state.use))) state.use = "all";
    // Drop ids that no longer exist (stale shared links / old favorites),
    // with the same visible notice readUrlState gives on popstate.
    const droppedIds = [...new Set([
      ...state.compare.filter((id) => !byId(id)),
      ...(state.sharedStack || []).filter((id) => !byId(id))])];
    if (droppedIds.length && !state.linkNotice)
      state.linkNotice = t(
        `${droppedIds.length} service${droppedIds.length === 1 ? "" : "s"} in this link ${droppedIds.length === 1 ? "is" : "are"} not in the directory and ${droppedIds.length === 1 ? "was" : "were"} not loaded: ${droppedIds.join(", ")}.`,
        `${droppedIds.length} servicio${droppedIds.length === 1 ? "" : "s"} de este enlace no ${droppedIds.length === 1 ? "está" : "están"} en el directorio y no se ${droppedIds.length === 1 ? "cargó" : "cargaron"}: ${droppedIds.join(", ")}.`);
    state.compare = state.compare.filter((id) => byId(id));
    state.stack = state.stack.filter((id) => byId(id));
    if (state.sharedStack) {
      state.sharedStack = state.sharedStack.filter((id) => byId(id));
      if (!state.sharedStack.length) { state.sharedStack = null; state.stackOnly = false; }
    }
    // Invalid shared slugs may leave 1 valid: tray must show, not dead state.
    state.compareOpen = state.compare.length >= 2 && state.compareFromUrl;
    syncUrl();
    render();
    syncCompareStackUi();
    // First render shifts layout (cards above #support): if the visitor
    // arrived on #support, land on it now that the page has its height.
    if (typeof location !== "undefined" && location.hash === "#support") {
      const support = $("#support");
      if (support) requestAnimationFrame(() => {
        support.scrollIntoView({ block: "start" });
        const title = $("#support-title");
        if (title) { title.setAttribute("tabindex", "-1");
          title.focus({ preventScroll: true }); }
      });
    }
    // Heavy fields (notes/benchmark/regions) arrive lazily, off first
    // paint, as a DELTA (services-enrich.json: only fields the lite
    // file omitted or truncated), not the full services.json again.
    const enrich = () => fetch("data/services-enrich.json")
      .then(r => (r.ok ? r.json() : fetch("data/services.json").then(r2 => r2.ok ? r2.json() : null)))
      .then(full => {
        if (!Array.isArray(full)) return;
        const by = new Map(full.map(s=>[s.id,s]));
        // Enrichment must not change search results under the user:
        // only display fields merge, the search index built from the
        // lite file stays frozen, and compare/stack UI re-syncs.
        const ENRICH_FIELDS = ["notes", "decision_notes", "benchmark",
          "benchmark_source_url", "regions", "regions_source_url",
          "check_url", "free_models", "paid_models", "best_for",
          "context_window", "quality_tier"];
        for (const s of state.services) { const f = by.get(s.id);
          if (f) for (const k of ENRICH_FIELDS)
            if (k in f) s[k] = f[k]; }
        // Enrichment re-render must not steal focus or close details.
        const active = document.activeElement;
        const focusKey = active && active.dataset
          ? (active.dataset.star || active.dataset.compare || null) : null;
        const openIds = [...document.querySelectorAll("details.card-more[open]")]
          .map(d => d.dataset.service).filter(Boolean);
        render();
        for (const id of openIds) {
          const d = document.querySelector(`details.card-more[data-service="${CSS.escape(id)}"]`);
          if (d) d.open = true;
        }
        if (focusKey) {
          const el = document.querySelector(
            `[data-star="${CSS.escape(focusKey)}"],[data-compare="${CSS.escape(focusKey)}"]`);
          if (el) el.focus({ preventScroll: true });
        }
        syncCompareStackUi();
      }).catch(()=>{});
    idle(enrich);
  } catch (err) {
    sendEvent("error", { key: "dataset_load" });
    state.loaded = false;
    state.loadError = true;
    const meta = $("#meta");
    if (meta) meta.textContent = t("Could not load the dataset. Check your connection and retry below.", "No se pudieron cargar los datos. Revisa tu conexión y reintenta abajo.");
    render();
    return;
  }
  // changes.json is deferred to idle time: it must not compete with
  // the dataset for bandwidth on first paint. Its failure is
  // independent and never blocks the directory.
  idle(async () => { try {
    const ch = await fetch("data/changes.json")
      .then((res) => (res.ok ? res.json() : null))
      .catch(() => { sendEvent("error", { key: "changes_load" }); return null; });
    if (!Array.isArray(ch)) return;
    state.changes = ch;
    const lastVisit = lsGet(LS_LAST_VISIT);
    state.newChanges = unseenChanges(ch, lsJsonArray(LS_SEEN_CHANGES), lastVisit)
      .sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")));
    if (!lastVisit) {
      // First visit: baseline, nothing counts as "new".
      lsSet(LS_SEEN_CHANGES, JSON.stringify(ch.map(changeId)));
    }
    lsSet(LS_LAST_VISIT, new Date().toISOString());
    if (ch.length && $("#changes") && $("#changes-list")) {
      $("#changes").dataset.loaded = "1";
      $("#changes").hidden = activeFilters().length > 0 || state.stackOnly;
      // Newest first BEFORE slicing; the feed file is newest-first,
      // so same-date entries keep file order.
      const sorted = ch.map((c, i) => [c, i])
        .sort((a, b) => String(b[0].date || "").localeCompare(String(a[0].date || ""))
          || String(a[0].service_id || a[0].service || "").localeCompare(String(b[0].service_id || b[0].service || ""))
          || String(a[0].summary || "").localeCompare(String(b[0].summary || "")) || a[1] - b[1])
        .map(([c]) => c);
      state.changes = sorted;
      const heading = $("#changes h2");
      if (heading) heading.textContent = t("Recent changes", "Cambios recientes");
      const meta = $("#changes-meta");
      if (meta) meta.innerHTML = t(`Last change: ${esc(sorted[0].date || "—")}`,
                                   `Último cambio: ${esc(sorted[0].date || "—")}`) +
        ` · <a href="${ES() ? "/es/changes/" : "/changes/"}">${t("All changes", "Todos los cambios")} →</a>`;
      $("#changes-list").innerHTML = sorted.slice(0, 10).map((c) =>
        `<li><strong>${esc(c.date)}</strong> — ${esc(c.service)}: ${esc(c.summary)}</li>`).join("");
    }
    renderStackButton();
    renderStackBar();
  } catch { /* changes feed is optional */ } });
}

function init() {
  state.stack = parseIdList(lsJsonArray(LS_STACK).join(","), MAX_STACK);
  try { readUrlState(); } catch { /* malformed URL: start clean */ }
  syncUrl(); // canonicalize duplicate params before anything renders
  bindControls(); // listeners before fetch: typing during load is kept
  syncCompareStackUi();
  load();
}

if (typeof document !== "undefined") init();
if (typeof module !== "undefined" && module.exports) {
  module.exports = { state, parseQuery, scoreService, searchServices, stem, safeUrl,
    cardHtml, badges, decisionLines, qualityBadge, faviconUrl, reportErrorUrl, PAGE_SIZE,
    MAX_COMPARE, MAX_STACK, parseIdList, toggleCompare, toggleStack, toggleStackInfo, changeId, unseenChanges,
    lsJsonArray, compareRows, compareTableHtml, CATEGORY_GROUPS, CATEGORY_PARENT, decisionKeywords, isTrialOffer, trialLabel, freeTierText, cardActionsHtml, COMPARE_ROWS, tableRowHtml, summaryLineHtml, emptyHtml, contradictionText, categoryCounts, activeFilters, removeIntentFromQuery, compareName, NAME_COLLATOR, canonicalSearch, statusLabel, countryOptions, populateCountryFilter, categoryLabel, useCaseLabel, fieldLabel, litePending, readUrlState };
}
