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
  newChanges: [],         // unseen changes snapshot for this visit
};

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/* Results-UI language: ?lang=es (arriving from /es/) keeps title, counts,
   empty state and basic chips in Spanish; service data stays as verified. */
const ES = () => state.lang === "es";
const t = (en, es) => (ES() ? es : en);
/* A-Z sort: locale collation, accents/case-insensitive, numeric-aware
   ("Model 2" < "Model 10"), id as the deterministic tiebreak. */
const NAME_COLLATOR = new Intl.Collator("en", { sensitivity: "base", numeric: true });
const compareName = (a, b) =>
  NAME_COLLATOR.compare(String(a.name || ""), String(b.name || "")) ||
  (String(a.id || "") < String(b.id || "") ? -1 : String(a.id || "") > String(b.id || "") ? 1 : 0);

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
const accessLabel = (s) => ({ api: "API", app: "App / web", both: "API + app" }[s.access_type] || "unknown");
/* Human category label; word-wise so "email" never becomes "emAIl". */
const ACRONYMS = { ai: "AI", llm: "LLM", api: "API", ci: "CI", ocr: "OCR", cms: "CMS", sms: "SMS" };
const categoryLabel = (c) => String(c || "service").split("-").map((w) => ACRONYMS[w] || w).join(" ");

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

/* ---------- compare + Mi Stack: pure helpers (unit-testable) ---------- */
const ID_RE = /^[a-z0-9][a-z0-9-]*$/i;
function parseIdList(raw, max) {
  if (!raw) return [];
  const out = [];
  for (const part of String(raw).split(",")) {
    const id = part.trim();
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
function toggleStack(list, id) {
  return list.includes(id) ? list.filter((x) => x !== id) : [...list, id];
}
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

const yesNo = (v) => (v === true ? "Yes" : v === false ? "No" : "unknown");
/* One-time trial/credit/package is not a recurring free tier: label it as
   such instead of a bare "No free tier" beside "1M free tokens". */
const isTrialOffer = (s) => s.has_free_tier === false &&
  !/^no free tier/i.test(s.free_tier || "") &&
  /trial|credit|package|one-time|one-off|new-user|promo/i.test(s.free_tier || "");
/* Trial/credit label for cards/table: an explicit offer_type wins, then the
   no-recurring-tier trial text, then a trial/one-time component inside an
   otherwise recurring free tier ("includes"). Never a bare check mark. */
function trialLabel(s) {
  const offer = String(s.offer_type || "").toLowerCase();
  if (/trial|credit|one[-_ ]?(time|off)|promo|package/.test(offer))
    return s.has_free_tier === true && !/only/.test(offer) ? "includes" : "only";
  if (isTrialOffer(s)) return "only";
  const text = `${s.free_tier || ""} ${s.expires || ""}`;
  if (s.has_free_tier === true &&
      /\b(free trial|trial only|one[- ]time|one[- ]off|signup credits?|welcome credits?|new[- ]user credits?)\b/i.test(text) &&
      !/\b(not|no) (a )?(one[- ]time|trial)\b/i.test(text)) return "includes";
  return null;
}
const freeTierText = (s) => {
  const text = s.free_tier || "—";
  if (s.has_free_tier !== false) return text;
  if (/^no (recurring )?free tier/i.test(text)) return text; // never duplicate
  return isTrialOffer(s)
    ? "No recurring free tier. One-time trial/credit: " + text
    : "No recurring free tier. " + text;
};
/* Rows of the side-by-side comparison: [label, value(service)].
   Missing dataset values read "unknown"/"—", never invented. */
const COMPARE_ROWS = [
  ["Category", (s) => categoryLabel(s.category)],
  ["Use cases", (s) => (s.use_cases || []).join(", ") || "—"],
  ["Free tier", freeTierText],
  ["Free models", (s) => s.free_models || "—"],
  ["Paid models", (s) => s.paid_models || "—"],
  ["Benchmark", (s) => s.benchmark || "—"],
  ["Quality tier", (s) => s.quality_tier || "unknown"],
  ["Terms score (not quota size)", (s) => s.generosity_score == null ? "not scored" :
    `${s.generosity_score}/100${s.generosity_provisional ? " (provisional)" : ""} · coverage ${Math.round((s.generosity_coverage||0)*100)}%`],
  ["Listing completeness", (s) => s.listing_completeness_percent == null ? "unknown" :
    `${s.listing_completeness_percent}%${(s.listing_completeness_missing||[]).length ? " (missing: "+s.listing_completeness_missing.join(", ")+")" : ""}`],
  ["Best for", (s) => s.best_for || "—"],
  ["Regions", (s) => s.regions || "unknown"],
  ["Card required", (s) => yesNo(s.card_required)],
  ["Expires", (s) => s.expires || "unknown"],
  ["Paid from", (s) => s.paid_from || "unknown"],
  ["Commercial use on free", (s) => yesNo(s.commercial_use_free)],
  ["Trains on your free data", (s) => yesNo(s.trains_on_data_free)],
  ["Ads on free tier", (s) => yesNo(s.ads_free_tier)],
  ["Watermark on free exports", (s) => yesNo(s.watermark_free)],
  ["Access", (s) => accessLabel(s)],
  ["Specialty", (s) => s.specialty || "unknown"],
  ["Context window", (s) => s.context_window || "—"],
  ["Notes", (s) => s.notes || "—"],
  ["Decision notes", (s) => s.decision_notes || "—"],
  ["Verified", (s) => s.verified_at || "—"],
];
/* [{label, values:[...], differs}] — differs when not all values are equal. */
function compareRows(services) {
  return COMPARE_ROWS.map(([label, fn]) => {
    const values = services.map((s) => String(fn(s)));
    return { label, values, differs: new Set(values).size > 1 };
  });
}
function compareTableHtml(services) {
  const head = services.map((s) => {
    const fav = faviconUrl(s);
    return `<th scope="col"><div class="compare-head">
      ${fav ? `<img class="card-favicon favicon" src="${esc(fav)}" alt="" width="24" height="24" loading="lazy" referrerpolicy="no-referrer">` : ""}
      <a href="${esc(servicePath(s))}">${esc(s.name)}</a>
      <button type="button" class="icon-btn" data-compare-remove="${esc(s.id)}"
        aria-label="Remove ${esc(s.name)} from comparison" title="Remove">×</button>
    </div><div class="compare-tagline">${esc(s.tagline || "")}</div></th>`;
  }).join("");
  const rows = compareRows(services).map((r) => `
    <tr class="${r.differs ? "differs" : ""}"${state.compareDiff && !r.differs ? " hidden" : ""}>
      <th scope="row">${esc(r.label)}${r.differs ? ' <span class="diff-mark" title="Values differ">≠</span>' : ""}</th>
      ${r.values.map((v) => `<td>${esc(v)}</td>`).join("")}
    </tr>`).join("");
  return `<table class="compare-table"><thead><tr><th scope="col"><span class="sr-only">Field</span></th>${head}</tr></thead><tbody>${rows}</tbody></table>`;
}

/* ---------- text normalization + stemming-lite (ES/EN) ---------- */
const norm = (t) => String(t ?? "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const tokenize = (t) => norm(t).split(/[^a-z0-9]+/).filter(Boolean);

function stem(w) {
  if (w.length <= 3) return w;
  let s = w;
  s = s.replace(/(aciones|acion|amiento|amientos)$/, "");
  s = s.replace(/(ando|iendo|ados|adas|ado|ada|idos|idas|ido|ida)$/, "");
  s = s.replace(/mente$/, "");
  if (/ies$/.test(s) && s.length > 4) s = s.slice(0, -3) + "y";
  s = s.replace(/(ingly|edly|ing|ed)$/, "");
  if (s.length > 5) s = s.replace(/(ar|er|ir)$/, ""); // resumir->resum, transcribir->transcrib, estudiar->estudi
  if (s.length > 5) s = s.replace(/es$/, ""); // notes->note (not "not": that matched every "does not")
  if (s.length > 3) s = s.replace(/s$/, "");
  if (s.length > 4) s = s.replace(/[aeo]$/, ""); // resume->resum, image->imag, musica->music, fondo->fond
  return s.length >= 3 ? s : w;
}
const stemTokens = (t) => tokenize(t).map(stem);

/* Task synonyms: query token -> alternatives matched against
   use_cases / category / tagline / keywords, best (first) alternative first. */
const SYN = {
  foto: ["images", "image", "photo", "photos", "picture"], fotos: ["images", "image", "photo", "photos"],
  imagen: ["images", "image", "photo"], imagenes: ["images", "image", "photo"],
  picture: ["images", "image"], pictures: ["images", "image"], photo: ["images", "image", "photo"], photos: ["images", "image", "photo"],
  dibujar: ["images", "image", "art", "illustration"], dibujo: ["images", "art", "illustration"], ilustracion: ["images", "illustration", "art"],
  arte: ["art", "images"], art: ["art", "images"],
  video: ["video", "videos"], videos: ["video", "videos"],
  musica: ["music", "song", "songs"], music: ["music", "song", "songs"],
  cancion: ["music", "song", "songs"], canciones: ["music", "song", "songs"], song: ["music", "song"], songs: ["music", "song"],
  voz: ["voice", "speech", "tts"], voice: ["voice", "speech"], hablar: ["voice", "speech", "chat"], speak: ["voice", "speech"],
  audio: ["audio", "voice", "speech", "music"],
  codigo: ["code", "coding", "programming"], code: ["code", "coding"], programar: ["code", "coding", "programming"],
  programming: ["code", "coding"], desarrollar: ["code", "developer"], developer: ["code", "developer"],
  escribir: ["write", "writing", "text"], write: ["write", "writing"], writing: ["write", "writing"],
  redactar: ["write", "writing"], texto: ["write", "text", "writing"], text: ["text", "write"],
  ensayo: ["write", "essay", "writing"], essay: ["write", "essay"],
  chat: ["chat", "chatbot", "assistant"], conversar: ["chat", "assistant"], chatbot: ["chat", "chatbot"],
  asistente: ["assistant"], assistant: ["assistant", "chat"],
  investigar: ["research", "search"], research: ["research", "search"], buscar: ["search", "research"], search: ["search", "research"],
  estudiar: ["study", "education", "learning", "tutor"], study: ["study", "education", "learning"],
  aprender: ["study", "learning", "education"], learn: ["study", "learning", "education"], learning: ["study", "learning"],
  escuela: ["study", "education"], colegio: ["study", "education"], universidad: ["study", "education", "research"],
  ingles: ["language learning", "english"], english: ["language learning", "english"],
  idioma: ["language", "translation", "translate"], idiomas: ["language", "translation", "translate"],
  language: ["language", "translation"], languages: ["language", "translation"],
  traducir: ["translate", "translation", "translator"], translate: ["translate", "translation"],
  traduccion: ["translation", "translate"], translation: ["translation", "translate"],
  diseno: ["design", "images"], design: ["design", "images"], disenador: ["design"],
  logo: ["logo", "logos", "branding"], logos: ["logo", "logos", "branding"],
  marca: ["brand", "branding", "logo"], branding: ["branding", "brand", "logo"],
  agente: ["agents", "agent", "automation"], agentes: ["agents", "agent"], agent: ["agents", "agent"], agents: ["agents", "agent"],
  automatizar: ["automation", "workflow"], automation: ["automation", "workflow"],
  marketing: ["marketing"], anuncios: ["marketing", "ads", "advertising"], publicidad: ["marketing", "ads", "advertising"],
  ads: ["ads", "marketing", "advertising"],
  presentacion: ["presentations", "presentation", "slides"], presentaciones: ["presentations", "slides"],
  slides: ["presentations", "slides"], diapositivas: ["presentations", "slides"],
  reunion: ["meetings", "meeting", "transcription", "notes"], reuniones: ["meetings", "meeting", "transcription"],
  meeting: ["meetings", "meeting"], meetings: ["meetings", "meeting"],
  notas: ["notes", "notetaker"], notes: ["notes", "notetaker"],
  curriculum: ["resume", "career"], empleo: ["career", "resume", "job"], trabajo: ["career", "job", "resume"],
  job: ["career", "job", "resume"], resume: ["resume", "career"], cv: ["resume", "career"],
  tienda: ["ecommerce", "store", "shop"], vender: ["ecommerce", "store", "shop"], shop: ["ecommerce", "shop", "store"],
  store: ["ecommerce", "store"], ecommerce: ["ecommerce", "store"],
  datos: ["data", "database", "analytics"], data: ["data", "database"],
  database: ["database", "postgres", "sql"], sql: ["database", "sql", "postgres"],
  alojar: ["hosting", "deploy"], hosting: ["hosting", "deploy"], desplegar: ["hosting", "deploy", "deployment"],
  deploy: ["hosting", "deploy", "deployment"],
  web: ["website", "web", "builder"], website: ["website", "web", "builder"],
  pagina: ["website", "web", "builder"], sitio: ["website", "web", "builder"],
  correo: ["email", "mail", "inbox"], email: ["email", "mail"], mail: ["email", "mail"],
  mensajes: ["chat", "email", "messaging"], messages: ["chat", "email", "messaging"],
  salud: ["health", "medical"], health: ["health", "medical"],
  legal: ["legal", "law"], abogado: ["legal", "law"], lawyer: ["legal", "law"],
  finanzas: ["finance", "payments", "money"], finance: ["finance", "payments"],
  dinero: ["finance", "payments", "money"], pagos: ["payments", "finance"], payments: ["payments", "finance"],
  transcribir: ["transcription", "transcribe", "speech-to-text", "stt", "whisper", "transcript"],
  transcribe: ["transcription", "transcribe", "speech-to-text", "stt"],
  transcripcion: ["transcription", "transcript", "speech-to-text"], transcription: ["transcription", "transcript"],
  subtitulos: ["subtitles", "captions", "transcription"], subtitles: ["subtitles", "captions"],
  captions: ["captions", "subtitles", "transcription"],
  resumir: ["summarize", "summary", "summaries", "summarizer"], resumen: ["summary", "summarize", "summaries"],
  summarize: ["summarize", "summary", "summaries"], summary: ["summary", "summarize", "summaries"],
  clonar: ["cloning", "clone", "voice cloning"], clone: ["cloning", "clone"], cloning: ["cloning", "clone"],
  fondo: ["background", "backgrounds", "background remover"], background: ["background", "backgrounds"],
  quitar: ["remove", "remover", "removal", "erase"], remover: ["remove", "remover", "removal"],
  borrar: ["remove", "erase", "delete"], eliminar: ["remove", "erase", "delete"],
  remove: ["remove", "remover", "removal"], erase: ["erase", "remove"],
  mejorar: ["enhancer", "enhance", "upscaler", "restoration", "editor"], enhance: ["enhancer", "enhance", "upscaler"],
  upscale: ["upscaler", "upscale", "enhancer"], escalar: ["upscaler", "upscale"],
  editar: ["editor", "editing", "edit"], edit: ["editor", "editing"], editor: ["editor", "editing"],
  pdf: ["pdf", "pdfs", "document", "documents"],
  documento: ["document", "documents", "pdf", "docs"], documentos: ["documents", "document", "pdf"],
  document: ["document", "documents", "pdf"], documents: ["documents", "document"],
  flashcards: ["flashcards", "spaced repetition"], tarjetas: ["flashcards", "study"],
  matematicas: ["math", "mathematics"], math: ["math", "mathematics"],
  tareas: ["homework"], homework: ["homework", "study"],
  api: ["api"], apis: ["api"],
  ia: ["ai"], ai: ["ai"], llm: ["llm"],
  modelo: ["model", "models", "llm"], modelos: ["models", "model"], model: ["model", "models"], models: ["models", "model"],
  contexto: ["context", "context window"], context: ["context"],
  comercial: ["commercial use", "commercial"], commercial: ["commercial use", "commercial"],
  privacidad: ["privacy", "no training"], privacy: ["privacy", "no training"],
  entrenan: ["training", "trains on data"], entrenamiento: ["training", "trains on data"], training: ["training", "trains on data"],
  tarjeta: ["card"], // tarjetas (plural) = flashcards, defined above; no duplicate key
  desconocida: ["unknown", "desconocida"], desconocido: ["unknown", "desconocido"],
  unknown: ["unknown"],
  grafico: ["design", "graphic"], grafica: ["design", "graphic"], graphic: ["design", "graphic"],
  generativa: ["ai", "llm"], generative: ["ai", "llm"], app: ["app", "apps"],
  aplicacion: ["app", "apps"], aplicaciones: ["app", "apps"],
  soporte: ["support", "customer"], support: ["support", "customer"],
  cliente: ["customer", "support", "ecommerce"], clientes: ["customer", "support"],
  redes: ["social", "marketing"], social: ["social", "marketing"],
  ruido: ["noise cancellation", "noise", "cleanup"], noise: ["noise cancellation", "noise"],
  retrato: ["portrait", "headshot", "photo"], headshot: ["headshot", "headshots", "portrait"],
  cara: ["face", "portrait", "photo"], face: ["face", "portrait"],
  doblar: ["dubbing", "voice cloning", "translation"], dubbing: ["dubbing", "lip-sync"],
  podcast: ["podcast", "audio", "voice"],
  ocr: ["ocr", "document", "pdf"],
  mapas: ["maps", "map"], maps: ["maps", "map"], map: ["maps", "map"],
  autenticacion: ["auth", "authentication"], auth: ["auth", "authentication"],
  almacenamiento: ["storage"], storage: ["storage"],
  analitica: ["analytics"], analytics: ["analytics"],
  alojamiento: ["hosting", "deploy"], hospedaje: ["hosting"],
  ilimitado: ["unlimited"], ilimitada: ["unlimited"], ilimitados: ["unlimited"],
  unlimited: ["unlimited"],
  prueba: ["trial"], pruebas: ["trial"], trial: ["trial"],
  watermark: ["watermark", "no watermark"],
};

/* Whole task phrases (ES/EN). A matched phrase becomes ONE AND-group whose
   alternatives may match, so "quitar fondo" does not require both words. */
const PHRASES = [
  { re: /\b(quitar|eliminar|borrar|remover|sacar) (el |la )?fondo\b|\b(remove|erase|delete) (the )?background\b|\bbackground (remover|removal)\b/,
    // no bare "background" alt: it matched background jobs / background music
    alts: ["background remover", "background removal", "remove background", "erase bg"] },
  { re: /\b(clonar|clonacion de|clona) (mi |la )?voz\b|\bvoice (clone|cloning)\b|\bclone (my |a )?voice\b/,
    alts: ["voice cloning", "voice clone", "cloning", "clone"] },
  { re: /\b(transcribir|transcribe|transcripcion de) (un |una |el |la )?(audio|video|reunion|grabacion)\b|\b(pasar|convertir) (audio|voz) a texto\b|\bspeech to text\b|\bvoz a texto\b/,
    alts: ["transcription", "transcribe", "speech-to-text", "stt", "whisper", "transcript"] },
  { re: /\b(texto a voz|convertir texto en voz|leer (en )?voz alta)\b|\btext to speech\b/,
    alts: ["text-to-speech", "tts", "voiceover"] },
  { re: /\b(resumir|resumen de|summarize|summary of) (un |una |el |la )?(pdf|documento|texto|video|articulo)\b/,
    alts: ["pdf summarizer", "summarize pdf", "summarize", "summary", "summaries", "summarizer"] },
  { re: /\b(estudiar|aprender|practicar|study|learn|practice) (el |the )?ingles\b|\benglish (learning|lessons|practice)\b|\blearn english\b/,
    alts: ["language learning", "english lessons", "learn english", "language lessons"] },
  { re: /\b(crear|hacer|disenar|generar|make|create|design|generate) (un |una |a )?logos?\b|\blogo (maker|generator|creator)\b/,
    alts: ["logo maker", "logo generator", "logo", "logos"] },
  { re: /\b(crear|hacer|generar|create|make|generate) (fotos|imagenes|images|photos|pictures|dibujos)\b|\bimage (generator|generation)\b|\bgenerador de imagenes\b/,
    alts: ["image generator", "images", "image", "photo", "art"] },
  { re: /\bmarca de agua\b|\bwatermark(ed|s)?\b/, alts: ["no watermark", "watermark", "watermarked"] },
  { re: /\bsin anuncios\b|\bno ads\b|\bad free\b/, alts: ["no ads", "ads", "advertising"] },
  { re: /\buso comercial\b|\bcommercial use\b/, alts: ["commercial use", "commercial"] },
  { re: /\bbase de datos\b/, alts: ["database", "postgres", "sql"] },
  { re: /\binteligencia artificial\b|\bartificial intelligence\b/, alts: ["ai", "llm", "chat"] },
  { re: /\bredes sociales\b|\bsocial media\b/, alts: ["social media", "social"] },
  { re: /\b(atencion|soporte) (al|de) cliente\b|\bcustomer (support|service)\b/, alts: ["customer support", "support"] },
  { re: /\bbuscar en (internet|la web)\b|\bweb search\b/, alts: ["search", "research"] },
  { re: /\b(quitar|eliminar) (el )?ruido\b|\bnoise (cancellation|removal)\b/, alts: ["noise cancellation", "noise", "cleanup"] },
  { re: /\bseparar (voces|instrumentos|pistas)\b|\bstem separation\b|\bvocal removal\b/,
    alts: ["stem separation", "vocal removal", "stems"] },
  { re: /\b(mejorar|enhance|upscale) (una |la |a )?(foto|imagen|photo|image)\b|\bphoto (enhancer|upscaler)\b/,
    alts: ["enhancer", "upscaler", "enhance", "restoration", "photo editor"] },
  { re: /\bfoto de perfil\b|\bheadshots?\b/, alts: ["headshot", "headshots", "portrait", "photo"] },
  { re: /\b(cambiar|intercambiar) (la )?cara\b|\bface swap\b/, alts: ["face swap", "face", "photo"] },
  { re: /\b(doblar|traducir) (un |el )?video\b|\bvideo (dubbing|translation)\b/,
    alts: ["dubbing", "lip-sync", "voice cloning"] },
  { re: /\bsubtitulos automaticos\b|\bauto(matic)? (captions|subtitles)\b/,
    alts: ["captions", "subtitles", "transcription"] },
  { re: /\bhablar con (una |la )?ia\b|\bchat with ai\b/, alts: ["chat", "assistant", "llm"] },
  { re: /\b(pagina|sitio) web\b|\bweb ?(page|site)\b|\b(crear|hacer|disenar) (una |un )?(pagina|sitio|web)\b/,
    alts: ["website builder", "website", "web builder"] },
  { re: /\b(crear|hacer|construir|build|make|create) (una |un |an? )?apps?\b|\bapp (builder|maker)\b/,
    alts: ["app builder", "builder"] },
  { re: /\bdiseno grafico\b|\bgraphic design\b/, alts: ["graphic design", "design", "graphic"] },
  { re: /\bcontexto (largo|amplio)\b|\blong context\b|\bcontext window\b/,
    alts: ["context window", "context"] },
  { re: /\balojamiento (web|de sitios|de paginas)\b|\bweb hosting\b/,
    alts: ["hosting", "deploy", "website"] },
  { re: /\b(escribir|redactar|crear) (un |una )?(correo|email|mensaje de correo)\b|\bwrite (an? )?email\b|\bemail writ\w+\b/,
    alts: ["ai writing", "email writing", "email", "writing"] },
];

const STOP = new Set(("crear crea hacer haz generar genera disenar disena make create generate para con de del la el los las una uno unos unas que como quiero necesito buscar busca busco " +
  "the for with and herramienta herramientas tool tools servicio servicios service services such gratis gratuito gratuita free sin no online barato barata cheap economico economica " +
  "mejor mejores best top cual cuales donde puedo usar use using get find dame muestrame un al en y o e es se su mi mis tu tus sus lo le por sobre entre hasta desde cuando quien esto eso an of to in on at by is are i me my you it this that what which how can do does or from into about " +
  "please favor gracias thanks thing things stuff algo alguna alguno algunos algunas hay existe existen tiene tienen ofrece ofrecen muy mas menos tambien really very just solo solamente " +
  "encuentra encontrar show muestra lista listado directory directorio catalogo todo toda todos todas any cualquier vs versus").split(" "));
/* Generic tokens may narrow an AND search but must never, on their own,
   rescue a zero-result query into "closest matches" (zzzqqq-no-such-service
   must return 0, not every service mentioning a generic word). */
const GENERIC = new Set(["app", "apps", "aplicacion", "aplicaciones", "ai", "ia",
  "platform", "plataforma", "plataformas", "software", "programa", "programas"]);
const CREATION = /\b(crear|hacer|generar|disenar|create|make|generate|design|build|construir)\b/;

/* Negation/decision intents are hard filters on CONFIRMED dataset values,
   never text matches: "no entrenan" must not return services that train.
   [pattern, field, required value]; field null = the no-card filter.
   Unknown values are hidden and counted in the UI note (see render). */
const INTENT_FILTERS = [
  // Negations before the positive phrases they contain ("sin uso
  // comercial" must not become commercial_use_free=true, "card not
  // required" must not become card_required=true).
  [/\b(sin uso comercial|uso no comercial|no comercial|sin fines comerciales|non[- ]?commercial|not for commercial use|no commercial use)\b/, "commercial_use_free", false],
  [/\b(card not required|no card required|credit card not required|tarjeta no requerida|no requiere tarjeta|sin tarjeta requerida)\b/, null, null],
  [/\b(sin marca de agua|sin watermark|no watermark|without( a)? watermark|watermark[- ]free)\b/, "watermark_free", false],
  [/\b(sin anuncios|sin publicidad|no ads|without ads|ad[- ]free)\b/, "ads_free_tier", false],
  [/\b(no entren\w+|sin entrenar|sin entrenamiento|no (usa|usen|utiliza|utilicen) (mis|tus|sus) datos( para entrenar)?|does ?n['’]?t train|doesnt train|do not train|not train on|no training|without training)( con (mis|tus|sus) datos| on (my|your) data| (my|your) data)?\b/, "trains_on_data_free", false],
  [/\b(uso comercial( permitido)?|commercial use( allowed)?|comercial|commercial)\b/, "commercial_use_free", true],
  [/\b(card unknown|card requirement (unknown|not stated)|tarjeta desconocida|requisito de tarjeta (desconocido|no consta))\b/, "card_required", null],
  [/\b(without( a)?( credit)? card|no( credit)? card( required| needed)?|sin( necesidad de)? tarjeta( de credito)?)\b/, null, null],
  [/\b((credit )?card (required|needed)|requiere( una)? tarjeta|tarjeta (requerida|necesaria|de credito requerida))\b/, "card_required", true],
  [/\b(never expires?|does not expire|do not expire|no expiry|sin vencimiento|nunca (vence|caduca|expira)|no (vence|caduca|expira)|permanent( free)? tier)\b/, "noExpire", true],
];
const INTENT_LABELS = {
  card_required: "card required / unknown",
  watermark_free: "no watermark",
  ads_free_tier: "no ads",
  trains_on_data_free: "does not train on your data",
  commercial_use_free: "commercial use allowed",
};

/* Parse a raw query into AND-groups + intent filters. */
/* Seed aliases: old/one-word names people actually type, rewritten to
   the current listing name so exact-name ranking lands on it (bard is
   Gemini now, Roo Code is Roomote, ConvertKit is Kit, Freepik is
   Magnific, NotebookLM is Gemini Notebook, huggingface is Hugging Face). */
const ALIAS_REWRITE = [
  [/\bhuggingface\b/g, "hugging face"],
  [/\bbard\b/g, "gemini app"],
  [/\bnotebooklm\b/g, "gemini notebook"],
  [/\bconvertkit\b/g, "kit"],
  [/\bfreepik\b/g, "magnific"],
  [/\broo( code)?\b/g, "roomote"],
];
function parseQuery(q) {
  let raw = norm(q || "").trim();
  for (const [re, to] of ALIAS_REWRITE) raw = raw.replace(re, to);
  const parsed = { groups: [], freeOnly: false, noCard: false, noExpire: false, trialOnly: false, require: {}, creation: CREATION.test(raw), raw, noMatch: false };
  if (!raw) return parsed;
  // "prueba gratuita" / "free trial" asks for trials, not free tiers:
  // it must not set freeOnly (which hid every trial) nor match nothing.
  if (/\b(prueba gratuita|prueba gratis|free trial|trial gratuito)\b/.test(raw)) {
    parsed.trialOnly = true;
  } else if (/\b(gratis|gratuito|gratuita|gratuits|free|barato|barata|cheap|economico|economica)\b/.test(raw)) parsed.freeOnly = true;
  let rest = ` ${raw} `;
  // Intent filters first: they consume phrases ("sin marca de agua",
  // "uso comercial") that PHRASES would otherwise turn into text groups.
  for (const [re, key, val] of INTENT_FILTERS) {
    if (re.test(rest)) {
      if (key === "noExpire") parsed.noExpire = true;
      else if (key) parsed.require[key] = val;
      else parsed.noCard = true;
      rest = rest.replace(new RegExp(re.source, "g"), " ");
    }
  }
  if (parsed.trialOnly)
    rest = rest.replace(/\b(prueba gratuita|prueba gratis|free trial|trial gratuito)\b/g, " trial ");
  for (const p of PHRASES) {
    if (p.re.test(rest)) {
      if (p.alts) parsed.groups.push({ alts: p.alts, phrase: true });
      rest = rest.replace(p.re, " ");
    }
  }
  // Exact card tokens: "tarjetas" = flashcards only (never card),
  // bare "tarjeta" = card required, bare "unknown" = card unknown.
  if (/\btarjetas\b/.test(rest)) {
    parsed.groups.push({ alts: ["flashcards"], phrase: false });
    rest = rest.replace(/\btarjetas\b/g, " ");
  }
  if (/\btarjeta\b/.test(rest)) {
    parsed.require.card_required = true;
    rest = rest.replace(/\btarjeta\b/g, " ");
  }
  if (/\bunknown\b/.test(rest)) {
    parsed.require.card_required = null;
    rest = rest.replace(/\bunknown\b/g, " ");
  }
  const tokens = tokenize(rest).filter((t) => t.length >= 2 && !STOP.has(t));
  // "ai"/"ia" is filler in an AI directory when anything else is present
  // ("agentes ia" must not also require an AI match); alone it still searches.
  const kept = tokens.length > 1 ? tokens.filter((t) => t !== "ai" && t !== "ia") : tokens;
  for (const tok of kept) {
    const alts = SYN[tok] || SYN[stem(tok)] || [tok];
    parsed.groups.push({ alts: [...new Set([tok, ...alts])], phrase: false, generic: GENERIC.has(tok) });
  }
  // A non-empty query with no searchable term and no intent ("crear", "x",
  // "!!!") matches nothing — never silently list the whole directory.
  parsed.noMatch = !parsed.groups.length && !parsed.freeOnly && !parsed.trialOnly && !parsed.noCard &&
    !parsed.noExpire && !Object.keys(parsed.require).length;
  return parsed;
}

/* ---------- per-service search index (precomputed once) ---------- */
function decisionKeywords(s) {
  const kw = [];
  if (s.commercial_use_free === true) kw.push("commercial use allowed free");
  if (s.commercial_use_free === false) kw.push("noncommercial only free");
  if (s.trains_on_data_free === true) kw.push("trains on data training free");
  if (s.trains_on_data_free === false) kw.push("no training does not train on data privacy");
  if (s.ads_free_tier === true) kw.push("ads on free tier advertising");
  if (s.ads_free_tier === false) kw.push("no ads ad free");
  if (s.watermark_free === true) kw.push("watermark watermarked free exports");
  if (s.watermark_free === false) kw.push("no watermark watermark free exports");
  if (s.card_required === false) kw.push("no card required");
  if (s.card_required === true) kw.push("card required credit card");
  if (s.card_required === null || s.card_required === undefined)
    kw.push("card unknown tarjeta desconocida card requirement not stated requisito de tarjeta no consta");
  if (s.benchmark) kw.push("benchmark");
  if (s.has_free_tier === false) kw.push("no free tier paid only");
  else kw.push("free tier");
  if (/\bnever\b|does not expire|do not expire|no expiry|permanent/i.test(s.expires || ""))
    kw.push("never expires no expiry permanent sin vencimiento");
  else if (/trial/i.test(s.expires || "")) kw.push("expires expiry trial");
  else if (s.expires) kw.push("expires expiry");
  kw.push(categoryLabel(s.category), accessLabel(s));
  return kw.join(" ");
}
function fieldIndex(text) {
  const stems = stemTokens(text);
  return { str: norm(text), stemStr: ` ${stems.join(" ")} `, set: new Set(stems), list: [...new Set(stems)] };
}
function indexService(s) {
  if (s._idx) return s._idx;
  s._idx = {
    name: fieldIndex(`${s.name || ""} ${String(s.id || "").replace(/-/g, " ")}`),
    use: fieldIndex([...(s.use_cases || []), s.category || "", s.access_type || "", s.specialty || ""].join(" ")),
    tagline: fieldIndex(s.tagline || ""),
    decision: fieldIndex(decisionKeywords(s)),
    // notes/decision_notes are deliberately NOT indexed: body text made
    // "notas" match 340/628 services. They still render on cards/compare.
    text: fieldIndex([s.free_tier, s.free_models, s.paid_models,
      s.best_for, s.benchmark, s.regions, s.paid_from, s.expires, s.context_window,
      s.quality_tier].filter(Boolean).join(" ")),
  };
  return s._idx;
}

function edit1(a, b) { // typo tolerance: edit distance <= 1
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0, j = 0, diff = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) { i++; j++; }
    else { diff++; if (diff > 1) return false; if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; } }
  }
  return diff + (a.length - i) + (b.length - j) <= 1;
}

/* Field weights: exact name > use_case/category > tagline > body text. */
const FIELD_W = [["name", 120], ["use", 75], ["decision", 60], ["tagline", 50], ["text", 14]];
const PHRASE_W = [["name", 170], ["tagline", 95], ["use", 80], ["decision", 70], ["text", 26]];

function altScore(idx, alt) {
  const altStems = stemTokens(alt);
  if (!altStems.length) return 0;
  let best = 0;
  if (altStems.length > 1) { // phrase alternative
    const needle = ` ${altStems.join(" ")} `;
    for (const [field, w] of PHRASE_W) if (idx[field].stemStr.includes(needle)) best = Math.max(best, w);
    // partial: every stem present in the tagline still counts, lower.
    // Name is excluded: "face swap" must not match Hugging Face + "swap".
    if (!best && altStems.every((t) => idx.tagline.set.has(t))) best = 40;
    return best;
  }
  const a = altStems[0];
  for (const [field, w] of FIELD_W) {
    const f = idx[field];
    if (f.set.has(a)) { best = Math.max(best, w); continue; }
    // Prefix only for longer stems, and name matching only at a token start:
    // "arte" must not hit Cartesia, "mapas" must not hit LlamaParse.
    if (a.length >= 5 && f.list.some((t) => t.length > a.length && t.startsWith(a))) { best = Math.max(best, w * 0.75); continue; }
    if (field === "name" && a.length >= 4 && f.list.some((t) => t.startsWith(a))) { best = Math.max(best, w * 0.7); continue; }
    if (a.length >= 5 && (field === "name" || field === "tagline" || field === "use") &&
        f.list.some((t) => edit1(a, t))) best = Math.max(best, w * 0.5);
  }
  return best;
}
function groupScore(idx, group) {
  let best = 0;
  group.alts.forEach((alt, i) => {
    const decay = 1 - Math.min(i, 6) * 0.06; // earlier alternatives are the intended meaning
    best = Math.max(best, altScore(idx, alt) * decay);
  });
  return best;
}

/* Score one service against a parsed query; matched = AND-groups satisfied. */
function scoreService(s, parsed) {
  const idx = indexService(s);
  let score = 0, matched = 0;
  const groupScores = [];
  for (const g of parsed.groups) {
    const gs = groupScore(idx, g);
    groupScores.push(gs);
    if (gs > 0) matched++;
    score += gs;
  }
  let nameBonus = 0;
  if (parsed.raw) {
    const nameNorm = norm(s.name || "");
    const qNorm = parsed.raw.replace(/\b(gratis|free)\b/g, "").trim();
    if (qNorm && nameNorm === qNorm) nameBonus = 1000;
    else if (qNorm.length >= 3 && nameNorm.startsWith(qNorm)) nameBonus = 500;
    else if (qNorm.length >= 3 && nameNorm.includes(qNorm)) nameBonus = 300;
    score += nameBonus;
    if (parsed.creation && /\b(generat|maker|creator|builder|generador)/.test(idx.tagline.str + " " + idx.name.str)) score += 18;
  }
  // Intent guards: transcribing is not text-to-speech, creating photos
  // is not video generation -- pure TTS / video services sink below
  // real transcription / image matches instead of topping them.
  const tag = norm(`${s.name || ""} ${s.tagline || ""}`);
  const ttsAt = tag.search(/text-to-speech|\btts\b/);
  const sttAt = tag.search(/speech-to-text|transcri/);
  if (/transcri|speech to text|voz a texto/.test(parsed.raw) &&
      ttsAt >= 0 && (sttAt < 0 || ttsAt < sttAt)) score -= 90;
  if (/(crear|hacer|generar|create|make|generate) (fotos|imagenes|images|photos|pictures|dibujos)/.test(parsed.raw) &&
      ["video", "ai-video"].includes(s.category)) score -= 70;
  if (s.has_free_tier !== false) score += 6;          // small nudge within the free bucket
  if (s.quality_tier === "frontier") score += 4;      // small frontier nudge
  return { score, matched, nameBonus, groupScores };
}

/* ---------- filtering ---------- */
const NEVER_RE = /^\s*(never|never expires|does not expire|do not expire|no expiry|permanent( free)?( tier)?)\s*[.;]?\s*$/i;
const isNeverExpires = s => NEVER_RE.test(String(s.expires||"")) && !/reset|cap|bonus|credit|trial|lifetime/i.test(String(s.expires||""));
function passesFilters(s, parsed, { ignoreNocard = false, ignoreRequire = false, ignoreNoExpire = false,
    ignoreCat = false, includeUnknown = state.includeUnknown } = {}) {
  // Decision value check: confirmed required value passes; unknown passes
  // only with include_unknown=1; a confirmed opposite never passes.
  // Unknown is explicit null only (lite ships decision nulls): a missing
  // key is absent data, never an unknown that include_unknown lets pass.
  const decisionOk = (value, required) =>
    value === required || (includeUnknown && value === null);
  if (state.stackOnly && !activeStackIds().includes(s.id)) return false;
  if (!ignoreCat && state.cat !== "all" && s.category !== state.cat) return false;
  if (!ignoreNocard && (state.nocard || parsed.noCard) && !decisionOk(s.card_required, false)) return false;
  if (!ignoreNocard && state.card === "true" && s.card_required !== true) return false;
  if (!ignoreNocard && state.card === "unknown" && s.card_required !== null) return false;
  if (parsed.trialOnly && !(s.has_free_tier === false &&
      (/trial|one_time|one-time/.test(String(s.offer_type || "")) || isTrialOffer(s)))) return false;
  // Hard intent filters: only the confirmed required value passes;
  // the opposite value and unknown are both excluded (unknowns counted).
  if (!ignoreRequire) {
    for (const [k, v] of Object.entries(parsed.require || {})) if (!decisionOk(s[k], v)) return false;
  }
  if (!ignoreNoExpire && (state.noexpire || parsed.noExpire) &&
      !isNeverExpires(s) && !(includeUnknown && !s.expires)) return false;
  if (state.free === "yes" && s.has_free_tier === false) return false;
  if (state.free === "no" && s.has_free_tier !== false) return false;
  if (parsed.freeOnly && s.has_free_tier !== true) return false;
  const access = s.access_type || "unknown";
  if (state.access === "api" && !(access === "api" || access === "both")) return false; // API = api ∪ both
  if (state.access === "app" && access !== "app") return false;
  if (state.access === "both" && access !== "both") return false;
  if (state.use !== "all" && !(s.use_cases || []).includes(state.use)) return false;
  // Decision filters: only confirmed values pass, unknown excluded
  // (unless include_unknown=1, which lets unknown through, labelled).
  if (state.commercial && !decisionOk(s.commercial_use_free, true)) return false;
  if (state.notrain && !decisionOk(s.trains_on_data_free, false)) return false;
  if (state.noads && !decisionOk(s.ads_free_tier, false)) return false;
  if (state.nowatermark && !decisionOk(s.watermark_free, false)) return false;
  // Country filter excludes only known-excluded; unknown region stays
  // and is disclosed, never presented as confirmed availability.
  if (state.country && (s.excluded_countries || []).includes(state.country)) return false;
  return true;
}

/* Returns { list, rescued, base, hiddenUnknown } — base ignores the no-card
   filter so the hidden unknown-card count can be reported honestly;
   hiddenUnknown counts services hidden only because a hard intent value
   (no-card / require) is unknown, per field, for the disclosure note. */
function searchServices(opts = {}) {
  const parsed = parseQuery(state.q);
  const scored = [];
  for (const s of state.services) {
    const { score, matched, nameBonus, groupScores } = scoreService(s, parsed);
    scored.push({ s, score, matched, nameBonus, groupScores });
  }
  // Contradictory hard filters can never match; say so instead of a bare 0.
  const contradiction =
    ((state.nocard || parsed.noCard) && parsed.require.card_required === true) ? "card"
    : (state.free === "no" && parsed.freeOnly) ? "free" : null;
  if (parsed.noMatch) return { list: [], rescued: false, base: [], parsed, hiddenUnknown: {}, hiddenUnknownTotal: 0, contradiction };
  const total = parsed.groups.length;
  const andMatch = (r) => total === 0 || r.matched === total;
  // Rescue (AND -> OR) requires a SPECIFIC matched group: a generic token
  // alone ("app", "ai", "platform"...) never manufactures closest matches.
  const specificMatch = (r) => parsed.groups.some((g, i) => !g.generic && r.groupScores[i] > 0);
  let rescued = false;
  let pool = scored.filter((r) => andMatch(r) && passesFilters(r.s, parsed, opts));
  if (!pool.length && total > 1) { // zero-result rescue: relax AND -> OR
    pool = scored.filter((r) => r.matched > 0 && specificMatch(r) && passesFilters(r.s, parsed, opts));
    rescued = pool.length > 0;
  }
  const inPool = (r) => (rescued ? (r.matched > 0 && specificMatch(r)) : andMatch(r));
  const basePool = scored.filter((r) =>
    inPool(r) && passesFilters(r.s, parsed, { ...opts, ignoreNocard: true }));
  // Hidden unknowns, per field: services that pass everything else and are
  // hidden only because that one hard-intent value is unknown (a confirmed
  // opposite value, or another unknown intent, is not counted here).
  const requireEntries = Object.entries(parsed.require || {});
  const nocardActive = state.nocard || parsed.noCard;
  const decisionActive = state.commercial || state.notrain || state.noads || state.nowatermark;
  const hiddenUnknown = {};
  let hiddenUnknownTotal = 0;
  if (!state.includeUnknown && (requireEntries.length || nocardActive || parsed.noExpire || decisionActive)) {
    // Distinct services hidden ONLY because a decision value is unknown:
    // they fail now but would pass with include_unknown=1 (a confirmed
    // opposite value still fails that simulation, so it is never counted).
    hiddenUnknownTotal = scored.filter((r) => inPool(r) &&
      !passesFilters(r.s, parsed, opts) &&
      passesFilters(r.s, parsed, { ...opts, includeUnknown: true })).length;
  }
  if (requireEntries.length || nocardActive || parsed.noExpire) {
    for (const r of scored) {
      if (!inPool(r) || !passesFilters(r.s, parsed,
          { ...opts, ignoreNocard: true, ignoreRequire: true, ignoreNoExpire: true })) continue;
      for (const [k, v] of requireEntries) {
        if (v !== null && r.s[k] === null &&
            requireEntries.every(([k2, v2]) => k2 === k || r.s[k2] === v2) &&
            (!nocardActive || r.s.card_required === false)) {
          hiddenUnknown[k] = (hiddenUnknown[k] || 0) + 1;
        }
      }
      if (nocardActive && r.s.card_required === null &&
          requireEntries.every(([k, v]) => r.s[k] === v)) {
        hiddenUnknown.card_required = (hiddenUnknown.card_required || 0) + 1;
      }
      if (parsed.noExpire && !r.s.expires &&
          requireEntries.every(([k, v]) => r.s[k] === v) &&
          (!nocardActive || r.s.card_required === false)) {
        hiddenUnknown.expires = (hiddenUnknown.expires || 0) + 1;
      }
    }
  }
  // Free tiers first: no-free services stay listed but below every free
  // match, unless the query is the service's own name (exact/starts-with),
  // so searching "midjourney" still finds Midjourney first.
  const bucket = (r) => (r.s.has_free_tier === false && r.nameBonus < 500 ? 0 : 1);
  const rank = (a, b) =>
    (rescued ? (b.matched - a.matched) * 10000 : 0) +
    (bucket(b) - bucket(a)) * 10000 +
    b.score - a.score;
  pool.sort((a, b) => rank(a, b) || compareName(a.s, b.s));
  if (state.sort === "name") pool.sort((a, b) => compareName(a.s, b.s));
  else if (state.sort === "verified") pool.sort((a,b)=>String(b.s.verified_at||"").localeCompare(String(a.s.verified_at||"")) || rank(a,b) || compareName(a.s, b.s));
  else if (state.sort === "free") pool.sort((a,b)=>(bucket(b)-bucket(a)) || compareName(a.s, b.s));
  return { list: pool.map((r) => r.s), rescued, base: basePool.map((r) => r.s), parsed, hiddenUnknown, hiddenUnknownTotal, contradiction };
}

/* ---------- cards ---------- */
function qualityBadge(s) {
  if (!s.quality_tier) return "";
  if (s.is_free_model_benchmarked === true)
    return `<span class="badge quality" title="The benchmarked model is the free one">Quality: ${esc(s.quality_tier)} · free model benchmarked</span>`;
  if (s.is_free_model_benchmarked === false)
    return `<span class="badge warn quality" title="The benchmark describes a paid/flagship model, not the free tier">Quality: ${esc(s.quality_tier)} · flagship/paid benchmark</span>`;
  return `<span class="badge warn quality" title="Whether the benchmarked model is the free one is unknown">Quality: ${esc(s.quality_tier)} · benchmark: free model unknown</span>`;
}
function badges(s) {
  const b = [`<span class="badge">${esc(categoryLabel(s.category))}</span>`, `<span class="badge">${accessLabel(s)}</span>`];
  // Specialty only when it says something: generalists anywhere, specialists
  // only among LLM/app general-purpose tools (elsewhere it is the routine case).
  if (s.specialty === "generalist") b.push('<span class="badge">Generalist</span>');
  else if (s.specialty === "specialist" && (s.category === "llm-api" || s.category === "ai-app")) {
    b.push('<span class="badge">Specialist</span>');
  }
  const q = qualityBadge(s);
  if (q) b.push(q);
  const trial = trialLabel(s);
  b.push(s.has_free_tier === false
    ? `<span class="badge warn">${trial === "only" ? "Trial/credit only · no recurring free tier" : "No recurring free tier"}</span>`
    : '<span class="badge good">Free tier</span>');
  if (s.has_free_tier !== false && trial)
    b.push(`<span class="badge warn">${trial === "only" ? "Trial/credit only" : "Includes trial/credit"}</span>`);
  if (s.card_required === false) b.push('<span class="badge good">No card</span>');
  else if (s.card_required === true) b.push('<span class="badge warn">Card required</span>');
  else b.push('<span class="badge unknown">Card: unknown</span>');
  if (s.expires) {
    const never = isNeverExpires(s);
    // Long expiry prose duplicates the quota line as a giant pill: shorten.
    const date = (s.expires.match(/20\d\d-\d\d-\d\d/) || [])[0];
    const label = never ? "Never expires"
      : s.expires.length <= 32 ? s.expires
      : date ? `Expires ${date}` : "Expiry: see details";
    b.push(`<span class="badge ${never ? "good" : "warn"}" title="${esc(s.expires)}">${esc(label)}</span>`);
  } else b.push('<span class="badge unknown">Expiry: unknown</span>');
  if (s.paid_from) b.push(`<span class="badge" title="${esc(s.paid_from)}">Paid: ${esc(s.paid_from.length <= 32 ? s.paid_from : "see details")}</span>`);
  else b.push('<span class="badge unknown">Paid: unknown</span>');
  return b.join("");
}

/* Decision fields: rendered where the dataset captured them. true/false are
   stated plainly; a captured-but-null value is "unknown", never hidden or
   guessed. Fields absent from the record are not shown at all. */
const DECISION_FIELDS = [
  ["commercial_use_free", "Commercial use on free", true],
  ["trains_on_data_free", "Trains on your free data", false],
  ["ads_free_tier", "Ads on free tier", false],
  ["watermark_free", "Watermark on free exports", false],
];
function decisionLines(s) {
  const lines = [];
  for (const [key, label, goodWhenTrue] of DECISION_FIELDS) {
    if (!(key in s)) continue;
    const v = s[key];
    const value = v === true ? "yes" : v === false ? "no" : "unknown";
    const cls = v === null || v === undefined ? "unknown" : (v === goodWhenTrue ? "good" : "warn");
    lines.push(`<p class="decision-line"><strong>${esc(label)}:</strong> <span class="badge ${cls}">${value}</span></p>`);
  }
  if (s.context_window) {
    lines.push(`<p class="decision-line"><strong>Context window:</strong> ${esc(s.context_window)}</p>`);
  }
  return lines.length ? `<div class="decision">${lines.join("")}</div>` : "";
}

function cardActionsHtml(s) {
  const starred = state.stack.includes(s.id);
  const inCompare = state.compare.includes(s.id);
  const compareFull = !inCompare && state.compare.length >= MAX_COMPARE;
  return `<div class="card-actions">
      <button type="button" class="star-btn${starred ? " active" : ""}" data-star="${esc(s.id)}"
        aria-pressed="${starred}" aria-label="${starred ? "Remove" : "Add"} ${esc(s.name)} ${starred ? "from" : "to"} Mi Stack"
        title="${starred ? "In Mi Stack" : "Add to Mi Stack"}">${starred ? "★" : "☆"}</button>
      <label class="compare-check"
        title="${compareFull ? `Compare holds up to ${MAX_COMPARE} services — remove one first` : "Add to side-by-side comparison"}">
        <input type="checkbox" data-compare="${esc(s.id)}" ${inCompare ? "checked" : ""}
          aria-label="Compare ${esc(s.name)}">
        Compare</label>
    </div>`;
}

function cardHtml(s) {
  const fav = faviconUrl(s);
  const source = safeUrl(s.source_url) || safeUrl(s.url);
  const benchSource = safeUrl(s.benchmark_source_url);
  const regionsSource = safeUrl(s.regions_source_url);
  const more = [
    s.free_models ? `<p class="notes">🆓 Models: ${esc(s.free_models)}</p>` : "",
    s.paid_models ? `<p class="notes">💳 Paid unlocks: ${esc(s.paid_models)}</p>` : "",
    decisionLines(s),
    s.decision_notes ? `<p class="notes decision-notes">${esc(s.decision_notes)}</p>` : "",
    s.benchmark ? `<p class="benchmark notes"><strong>Benchmark (quality, not free quota):</strong> 📊 ${esc(s.benchmark)}${s.best_for ? " · Best for: " + esc(s.best_for) : ""}${benchSource ? ` <span class="benchmark-source">(<a href="${esc(benchSource)}" rel="noopener" target="_blank">benchmark source</a>)</span>` : ""}</p>` : "",
    s.regions ? `<p class="notes">🌍 ${esc(s.regions)}${regionsSource ? ` <span class="benchmark-source">(<a href="${esc(regionsSource)}" rel="noopener" target="_blank">regions source</a>)</span>` : ""}</p>` : "",
    // Terms score (NN/100) lives in compare/service page only, not home cards.
    s.listing_completeness_percent != null ? `<p class="notes">Listing completeness ${esc(s.listing_completeness_percent)}%${(s.listing_completeness_missing||[]).length ? " (missing: "+esc(s.listing_completeness_missing.join(", "))+")" : ""}</p>` : "",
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
      <p class="limit"><strong>${trialLabel(s) === "only" ? "One-time trial/credit (not a recurring free tier):" : s.has_free_tier === false ? "Offer:" : trialLabel(s) === "includes" ? "Free quota (incl. trial/credit):" : "Free quota:"}</strong> ${esc(s.free_tier)}</p>
      <div class="badges">${badges(s)}</div>
      ${more ? `<details class="card-more"><summary>More details</summary>${more}</details>` : ""}
      <p class="verified">Verified ${esc(s.verified_at || "—")}${source ? ` · <a href="${esc(source)}" rel="noopener" target="_blank">official source</a>` : ""} · <a class="report-error" href="${esc(reportErrorUrl(s))}" rel="noopener" target="_blank">report an error</a></p>
    </article>`;
}

function summaryLineHtml(s){
  const card = s.card_required === false ? "no card" : s.card_required === true ? "card required" : "card unknown";
  const trial = trialLabel(s);
  const offer = s.has_free_tier === false
    ? (trial === "only" ? "trial/credit only, no recurring free tier" : "no recurring free tier")
    : (trial ? "free tier incl. trial/credit" : "free tier");
  const full = `${s.name} · ${categoryLabel(s.category)} · ${offer} · ${s.free_tier || ""} · ${card} · ${s.expires || "expiry unknown"} · verified ${s.verified_at || "—"}`;
  return `<div class="summary-line" title="${esc(full)}"><a href="${esc(servicePath(s))}"><strong>${esc(s.name)}</strong></a> · ${esc(categoryLabel(s.category))} · ${esc(offer)} · ${esc(s.free_tier)} · ${card} · ${esc(s.expires || "expiry unknown")} · verified ${esc(s.verified_at || "—")}</div>`;
}
function tableRowHtml(s) {
  const benchSource = safeUrl(s.benchmark_source_url);
  return `
      <tr>
        <th scope="row"><a href="${esc(servicePath(s))}">${esc(s.name)}</a></th>
        <td>${esc(categoryLabel(s.category))}</td>
        <td>${s.has_free_tier === false
          ? (trialLabel(s) === "only" ? "⚠️ Trial/credit only · no recurring free tier: " : "❌ No recurring free tier: ")
          : (trialLabel(s) ? "✅ Free tier + trial/credit: " : "✅ Free tier: ")}${esc(s.free_tier)}</td>
        <td>${accessLabel(s)}</td>
        <td>${s.card_required === false ? "No" : s.card_required === true ? "Yes" : "unknown"}</td>
        <td>${esc(s.expires || "unknown")}</td>
        <td>${esc(s.paid_from || "unknown")}</td>
        <td>${esc(s.free_models || "—")}</td>
        <td>${esc(s.benchmark || "—")}${benchSource ? ` (<a href="${esc(benchSource)}" rel="noopener" target="_blank">source</a>)` : ""}</td>
      </tr>`;
}

const EXAMPLES = ["quitar fondo", "transcribir audio", "resumir PDF", "clonar voz",
  "estudiar inglés", "crear logo", "make music", "code for free"];
function contradictionText(kind) {
  if (kind === "card") return t(
    "These filters contradict each other: “No card required” is on, but your search asks for services that require a card. Remove one of the two.",
    "Estos filtros se contradicen: «Sin tarjeta» está activado, pero tu búsqueda pide servicios que requieren tarjeta. Quita uno de los dos.");
  if (kind === "free") return t(
    "These filters contradict each other: the free-tier filter is set to “No free tier”, but your search asks for free services. Remove one of the two.",
    "Estos filtros se contradicen: el filtro de nivel gratuito está en «Sin nivel gratuito», pero tu búsqueda pide servicios gratis. Quita uno de los dos.");
  return "";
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
  const filters = activeFilters().filter(([k]) => k !== "q" && k !== "stackonly");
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
function syncUrl(push = false) {
  try {
    const url = new URL(location.href);
    const set = (k, v) => (v ? url.searchParams.set(k, v) : url.searchParams.delete(k));
    set("q", state.q.trim());
    set("nocard", state.nocard ? "1" : ""); set("card", state.card && state.card !== "any" ? state.card : "");
    set("noexpire", state.noexpire ? "1" : "");
    set("free", state.free !== "all" ? state.free : "");
    set("access", state.access !== "all" ? state.access : "");
    set("cat", state.cat !== "all" ? state.cat : "");
    set("sort", state.sort !== "relevance" ? state.sort : ""); set("country", state.country);
    for (const k of ["commercial","notrain","noads","nowatermark"]) set(k, state[k] ? "1" : "");
    set("view", state.view && state.view!=="cards" ? state.view : "");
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
  state.sort = ["name","verified","free"].includes(params.get("sort")) ? params.get("sort") : "relevance";
  state.country = /^[A-Z]{2}$/.test(params.get("country") || "") ? params.get("country") : "";
  state.lang = params.get("lang") === "es" ? "es" : "en";
  state.includeUnknown = params.get("include_unknown") === "1";
  for (const k of ["commercial","notrain","noads","nowatermark"]) state[k] = params.get(k) === "1";
  const compare = parseIdList(params.get("compare"), MAX_COMPARE);
  state.compare = state.loaded ? compare.filter((id) => byId(id)) : compare;
  state.compareFromUrl = compare.length > 0;
  state.compareOpen = state.compare.length >= 2;
  state.compareDiff = state.compare.length > 0 && params.get("diff") === "1";
  const stack = parseIdList(params.get("stack"), 1000);
  state.sharedStack = stack.length
    ? (state.loaded ? stack.filter((id) => byId(id)) : stack) : null;
  state.stackOnly = !!state.sharedStack || params.get("mystack") === "1";
  state.shown = PAGE_SIZE;
}
/* Reflect state into the controls (load from URL + Back/Forward). */
function reflectControls() {
  const q = $("#q"); if (q && q.value !== state.q) q.value = state.q;
  const cardSel = $("#cardfilter"); if (cardSel) cardSel.value = state.card || "any";
  const noexpire = $("#noexpire"); if (noexpire) noexpire.checked = state.noexpire;
  const free = $("#freefilter"); if (free) free.value = state.free;
  const access = $("#accessfilter"); if (access) access.value = state.access;
  const sort = $("#sortfilter"); if (sort) sort.value = state.sort;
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
      `${starred ? "Remove" : "Add"} ${s.name} ${starred ? "from" : "to"} Mi Stack`);
  });
  document.querySelectorAll("[data-compare]").forEach((box) => {
    const inCompare = state.compare.includes(box.dataset.compare);
    const full = !inCompare && state.compare.length >= MAX_COMPARE;
    box.checked = inCompare;
    const label = box.closest(".compare-check");
    if (label) {
      label.title = full ? `Compare holds up to ${MAX_COMPARE} services — remove one first`
        : "Add to side-by-side comparison";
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
  const badgeCount = state.stack.length ? newStackChanges().length : state.newChanges.length;
  btn.innerHTML = `★ Mi Stack (${state.stack.length})` +
    (badgeCount ? ` <span class="stack-badge" title="Unseen changes since you last checked Mi Stack">${badgeCount} new</span>` : "");
  const ownOpen = state.stackOnly && !state.sharedStack;
  btn.classList.toggle("active", ownOpen);
  btn.setAttribute("aria-pressed", String(ownOpen));
  btn.title = state.sharedStack
    ? "A shared stack is open (not yours). Tap to open your Mi Stack."
    : "Services you starred, saved in this browser";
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
        aria-label="Remove ${esc(s ? s.name : id)} from comparison">×</button></span>`;
  }).join("");
  tray.innerHTML = `<span class="tray-label">Compare ${state.compare.length}/${MAX_COMPARE}</span>
    <button type="button" class="icon-btn tray-toggle" data-tray-toggle="1"
      aria-expanded="${!state.trayCollapsed}"
      aria-label="${state.trayCollapsed ? "Expand" : "Collapse"} comparison tray"
      title="${state.trayCollapsed ? "Expand" : "Collapse"}">${state.trayCollapsed ? "▸" : "▾"}</button>
    <span class="tray-chips">${chips}</span>
    ${state.compare.length < 2 ? '<span class="tray-label">Add one more service to compare</span>' : ""}
    <button type="button" class="btn" id="tray-compare" ${state.compare.length < 2 ? "disabled" : ""}>Compare side by side</button>
    <button type="button" class="btn btn-secondary" id="tray-copy">Copy link</button>
    <button type="button" class="btn btn-secondary" id="tray-clear">Clear</button>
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
      <h2 tabindex="-1" id="compare-title">Side-by-side comparison</h2>
      <span class="compare-actions">
        <button type="button" class="btn btn-secondary" id="compare-copy">Copy share link</button>
        <button type="button" class="btn btn-secondary" id="compare-clear">Clear comparison</button>
        <button type="button" class="btn btn-secondary" id="compare-diff" aria-pressed="${state.compareDiff}">Only differences</button><button type="button" class="btn btn-secondary" id="compare-close">Close</button>
      </span>
    </div>
    <p class="unknown-count">Rows marked ≠ differ between these services.</p>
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
    ? `<div class="stack-changes"><strong>Changed since you last checked Mi Stack:</strong><ul>${
        fresh.map((c) => `<li><strong>${esc(c.date)}</strong> — ${esc(c.service)}: ${esc(c.summary)}</li>`).join("")
      }</ul></div>`
    : (state.newChanges.length
      ? `<p class="unknown-count">${state.newChanges.length} unseen change${state.newChanges.length === 1 ? "" : "s"} elsewhere in the directory — none in this stack.</p>`
      : "");
  bar.innerHTML = `<div class="compare-head-row">
      <h2 tabindex="-1" id="stack-title">${state.sharedStack ? "Shared stack (from a link, not saved)" : "Mi Stack — saved in this browser"} (${ids.length} saved)</h2>
      <span class="compare-actions">
        ${state.sharedStack && ids.length ? '<button type="button" class="btn" id="stack-save-shared">Save to Mi Stack</button>' : ""}
        ${ids.length ? '<button type="button" class="btn btn-secondary" id="stack-copy">Copy share link</button>' : ""}
        ${!state.sharedStack && ids.length ? '<button type="button" class="btn btn-secondary" id="stack-clear">Clear Mi Stack</button>' : ""}
        <button type="button" class="btn btn-secondary" id="stack-off">Show all services</button>
      </span>
    </div>
    ${state.sharedStack ? '<p class="unknown-count">This stack came from a shared link; it is not saved in your browser and is not your Mi Stack unless you save it. Your own Mi Stack is unchanged.</p>' : '<p class="unknown-count">Your starred services, saved only in this browser.</p>'}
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
    state.access, state.commercial, state.notrain, state.noads, state.nowatermark,
    state.country, state.stackOnly, state.sharedStack, state.stack, state.includeUnknown]);
  if (catCountsCache.key === key) return catCountsCache.cats;
  const m = new Map();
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
  const shown = state.catAll ? cats : cats.slice(0, 14);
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
function activeFilters() {
  const out = [];
  if (state.q.trim()) out.push(["q", `“${state.q.trim()}”`]);
  if (state.cat !== "all") out.push(["cat", categoryLabel(state.cat)]);
  for (const k of Object.keys(FILTER_LABELS)) if (state[k])
    out.push([k, ES() ? FILTER_LABELS_ES[k] : FILTER_LABELS[k]]);
  if (state.card === "true") out.push(["card", t("Card required", "Tarjeta requerida")]);
  if (state.card === "unknown") out.push(["card", t("Card unknown", "Tarjeta no consta")]);
  if (state.free !== "all") out.push(["free", state.free === "yes"
    ? t("Has free tier", "Con nivel gratuito") : t("No free tier", "Sin nivel gratuito")]);
  if (state.access !== "all") out.push(["access", t("Access: ", "Acceso: ") + state.access]);
  if (state.country) out.push(["country", t("Not known excluded: ", "No consta excluido: ") + state.country]);
  if (state.sort !== "relevance") out.push(["sort", t("Sort: ", "Orden: ") + state.sort]);
  if (state.includeUnknown) out.push(["unknown", t("Including unknown", "Incluyendo desconocidos")]);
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
        empty.innerHTML = `<div class="rescue"><h3>Could not load the dataset</h3>
          <p>Check your connection and try again. Anything you typed in the search box is kept.</p>
          <div class="rescue-actions"><button type="button" class="chip" data-retry="1">Retry</button></div></div>`;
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
    const _f = activeFilters().filter(([k]) => k !== "q" && k !== "stackonly");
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
    for (const k of Object.keys(parsed.require || {})) {
      const n = hiddenUnknown[k] || 0;
      msgs.push(t(`“${INTENT_LABELS[k] || k}” filter: only confirmed values are shown; ${n} matching service${n === 1 ? "" : "s"} with unknown status ${n === 1 ? "is" : "are"} hidden.`,
                  `Filtro «${INTENT_LABELS[k] || k}»: solo se muestran valores confirmados; ${n} servicio${n === 1 ? "" : "s"} coincidente${n === 1 ? "" : "s"} con estado desconocido ${n === 1 ? "queda oculto" : "quedan ocultos"}.`));
    }
    if (state.nocard || parsed.noCard) {
      const n = hiddenUnknown.card_required || 0;
      msgs.push(t(`“No card required” is on: ${n} matching service${n === 1 ? "" : "s"} with unknown card status ${n === 1 ? "is" : "are"} hidden — only confirmed no-card services are shown.`,
                  `«Sin tarjeta» está activado: ${n} servicio${n === 1 ? "" : "s"} coincidente${n === 1 ? "" : "s"} sin constar si pide tarjeta ${n === 1 ? "queda oculto" : "quedan ocultos"}; solo se muestran los confirmados sin tarjeta.`));
    }
    if (parsed.noExpire) {
      const n = hiddenUnknown.expires || 0;
      msgs.push(t(`“Never expires” filter: only confirmed never-expiring tiers are shown; ${n} matching service${n === 1 ? "" : "s"} with unknown expiry ${n === 1 ? "is" : "are"} hidden.`,
                  `Filtro «Nunca vence»: solo se muestran niveles confirmados sin vencimiento; ${n} servicio${n === 1 ? "" : "s"} con vencimiento desconocido ${n === 1 ? "queda oculto" : "quedan ocultos"}.`));
    }
    if (state.country) {
      const n = base.filter((s) => !s.region_scope || s.region_scope === "unknown").length;
      msgs.push(t(`Country ${state.country}: only services known to exclude it are hidden; region is unknown for ${n} matching services, so inclusion is not confirmed availability.`,
                  `País ${state.country}: solo se ocultan los servicios que consta que lo excluyen; la región es desconocida en ${n} servicios coincidentes, así que aparecer no confirma disponibilidad.`));
    }
    if (contradiction) msgs.unshift(contradictionText(contradiction));
    // One distinct count + button for every unknown-hiding filter (no-card
    // and the decision filters): include_unknown=1 lets them through.
    let unknownBtn = "";
    if (!state.includeUnknown && hiddenUnknownTotal > 0) {
      unknownBtn = ` <button type="button" class="chip" data-include-unknown="1">${t(
        `Show ${hiddenUnknownTotal} unknown too`, `Mostrar también ${hiddenUnknownTotal} desconocidos`)}</button>`;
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
  if (state.view==="table") {
    const tbody = document.querySelector("#compare tbody");
    if (tbody) tbody.innerHTML = visible.map(tableRowHtml).join("");
  } else {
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
  for (const k of ["commercial","notrain","noads","nowatermark"])
    on("#"+k, "change", (e) => { state[k] = e.target.checked; sendEvent("filter_use", { key: k+":"+(state[k]?"on":"off") }); state.shown = PAGE_SIZE; syncUrl(true); render(); });
  document.addEventListener("click", (e) => {
    const c = e.target.closest ? e.target.closest("[data-cat],[data-cat-all],[data-remove-filter]") : null;
    if (!c) return;
    if (c.dataset.catAll) { state.catAll = !state.catAll; renderCatMap(); return; }
    if (c.dataset.cat) { state.cat = state.cat === c.dataset.cat ? "all" : c.dataset.cat; state.shown = PAGE_SIZE; syncUrl(true); render(); scrollToResults(); return; }
    const k = c.dataset.removeFilter;
    if (k === "q") { state.q = ""; const q = $("#q"); if (q) q.value = ""; }
    else if (k === "cat") state.cat = "all";
    else if (k === "free") state.free = "all";
    else if (k === "access") state.access = "all";
    else if (k === "sort") state.sort = "relevance";
    else if (k === "country") state.country = "";
    else if (k === "stackonly") { state.stackOnly=false; state.sharedStack=null; }
    else if (k === "unknown") state.includeUnknown = false;
    else if (k === "card") { state.card = "any"; state.nocard = false; }
    else if (k in FILTER_LABELS) { state[k] = false; if (k === "nocard") state.card = "any"; }
    state.shown = PAGE_SIZE; reflectControls(); syncUrl(true); render();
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
    reflectControls();
    render();
    syncCompareStackUi();
  });
  on("#show-more", "click", (e) => {
    sendEvent("feature_use", { key: "show_more" });
    state.shown += PAGE_SIZE;
    render();
    if (e.target.hidden) { // button gone: land on the last card, not <body>
      const links = document.querySelectorAll("#grid .card h3 a, #compare tbody th a");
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
        note.textContent = `Compare holds up to ${MAX_COMPARE} services — remove one from the tray below, then tick this one.`;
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
      sendEvent("feature_use", { key: state.stack.includes(t.dataset.star) ? "stack_remove" : "stack_add" });
      state.stack = toggleStack(state.stack, t.dataset.star);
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
      sendEvent("feature_use", { key: "share_compare" }); copyText(shareUrl("compare", state.compare), $("#tray-status"), "Compare link copied.");
    } else if (t.id === "compare-copy") {
      sendEvent("feature_use", { key: "share_compare" }); copyText(shareUrl("compare", state.compare), $("#compare-status"), "Compare link copied.");
    } else if (t.id === "stack-copy") {
      sendEvent("feature_use", { key: "share_stack" }); copyText(shareUrl("stack", activeStackIds()), $("#stack-status"), "Stack link copied.");
    } else if (t.id === "stack-clear") {
      if (typeof confirm !== "undefined" &&
          !confirm(`Clear Mi Stack? This removes all ${state.stack.length} starred services from this browser.`)) return;
      state.stack = [];
      lsSet(LS_STACK, "[]");
      render();
      syncCompareStackUi();
      const title = $("#stack-title"); if (title) title.focus();
    } else if (t.id === "stack-save-shared") {
      state.stack = [...new Set([...state.stack, ...(state.sharedStack || [])])];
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
        ? `Send exactly ${exactAmount} USDT within 24 hours and “${data.name}” appears on the donors wall automatically.`
        : `Send exactly ${exactAmount} USDT within 24 hours. No name given, so it stays anonymous.`);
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
  // changes.json downloads in parallel with services.json, not after it;
  // its failure is independent and never blocks the directory.
  const changesPromise = fetch("data/changes.json")
    .then((res) => (res.ok ? res.json() : null))
    .catch(() => { sendEvent("error", { key: "changes_load" }); return null; });
  try {
    const res = await fetch("data/services-lite.json").catch(()=>null);
    const fullRes = res && res.ok ? res : await fetch("data/services.json");
    if (!fullRes.ok) throw new Error(`HTTP ${fullRes.status}`);
    const data = await fullRes.json();
    if (!Array.isArray(data)) throw new Error("dataset is not a list");
    state.services = data;
    state.services.forEach(indexService);
    state.loaded = true;
    // Re-read controls: typing/filtering during the load is preserved.
    const q = $("#q"); if (q && q.value !== state.q) state.q = q.value;
    const latest = state.services.map((s) => s.verified_at).filter(Boolean).sort().at(-1);
    const free = state.services.filter((s) => s.has_free_tier !== false).length;
    const meta = $("#meta");
    if (meta) meta.textContent = t(
      `${state.services.length} services · ${free} with a free tier · last verified ${latest || "—"}`,
      `${state.services.length} servicios · ${free} con nivel gratuito · última verificación ${latest || "—"}`);
    // Drop ids that no longer exist (stale shared links / old favorites).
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
      if (support) requestAnimationFrame(() => support.scrollIntoView({ block: "start" }));
    }
    // Heavy fields (notes/benchmark/regions) arrive lazily, off first paint.
    const enrich = () => fetch("data/services.json").then(r=>r.ok?r.json():null).then(full=>{
      if (!Array.isArray(full)) return;
      const by = new Map(full.map(s=>[s.id,s]));
      for (const s of state.services) { const f = by.get(s.id);
        if (f) { Object.assign(s, f); delete s._idx; indexService(s); } }
      render();
    }).catch(()=>{});
    if (typeof requestIdleCallback !== "undefined") requestIdleCallback(enrich, {timeout: 4000});
    else setTimeout(enrich, 1500);
  } catch (err) {
    sendEvent("error", { key: "dataset_load" });
    state.loaded = false;
    state.loadError = true;
    const meta = $("#meta");
    if (meta) meta.textContent = "Could not load the dataset. Check your connection and retry below.";
    render();
    return;
  }
  try {
    const ch = await changesPromise;
    if (!Array.isArray(ch)) return;
    state.changes = ch;
    const lastVisit = lsGet(LS_LAST_VISIT);
    state.newChanges = unseenChanges(ch, lsJson(LS_SEEN_CHANGES, []), lastVisit)
      .sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")));
    if (!lastVisit) {
      // First visit: baseline, nothing counts as "new".
      lsSet(LS_SEEN_CHANGES, JSON.stringify(ch.map(changeId)));
    }
    lsSet(LS_LAST_VISIT, new Date().toISOString());
    if (ch.length && $("#changes") && $("#changes-list")) {
      $("#changes").dataset.loaded = "1";
      $("#changes").hidden = activeFilters().length > 0 || state.stackOnly;
      // Newest first BEFORE slicing (the feed file is oldest-first);
      // same-date entries keep reverse file order (later = newer).
      const sorted = ch.map((c, i) => [c, i])
        .sort((a, b) => String(b[0].date || "").localeCompare(String(a[0].date || "")) || b[1] - a[1])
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
  } catch { /* changes feed is optional */ }
}

function init() {
  state.stack = parseIdList((lsJson(LS_STACK, []) || []).join(","), 1000);
  try { readUrlState(); } catch { /* malformed URL: start clean */ }
  bindControls(); // listeners before fetch: typing during load is kept
  syncCompareStackUi();
  load();
}

if (typeof document !== "undefined") init();
if (typeof module !== "undefined" && module.exports) {
  module.exports = { state, parseQuery, scoreService, searchServices, stem, safeUrl,
    cardHtml, badges, decisionLines, qualityBadge, faviconUrl, reportErrorUrl, PAGE_SIZE,
    MAX_COMPARE, parseIdList, toggleCompare, toggleStack, changeId, unseenChanges,
    compareRows, compareTableHtml, CATEGORY_GROUPS, CATEGORY_PARENT, decisionKeywords, isTrialOffer, trialLabel, freeTierText, cardActionsHtml, COMPARE_ROWS, tableRowHtml, summaryLineHtml, emptyHtml, contradictionText, categoryCounts, activeFilters, compareName, NAME_COLLATOR };
}
