// Retention tools (account sync, Stack-0, quiz). Pure helpers are
// exported for tests; browser wiring runs only when a page opts in via
// [data-retention]. Recommendations use verified fields only:
// has_free_tier, card_required (null = unknown, never guessed),
// category, use_cases, access_type, trains_on_data_free, verified_at.
export const WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
export const LS_STACK = "freequota.stack.v1", LS_SESSION = "freequota.session.v1";

const TRIAL_RE = /trial|one-time|one time|valid (for )?(\d+|three|two|one) (day|week|month)|credit[^.]*\b(\d+|three|two|one) (day|week|month)s?\b|expires? (on|after)|winding down|ended \d{4}|no free tier for (the )?api|free app (plan|only)|app[- ]only/i;
// Finite quotas never replenish: out of Stack-0/ceiling, labelled in quiz.
const FINITE_RE = /does not reset|no reset|no renewals?|never renew|does not renew|do not renew|does not replenish|\bfinite\b|total [^.]*limit|credits? total|lifetime (total|cap|credit|allowance|quota)|until [^.]*used|in total \(not per month\)|not per month|credits? with no renewals|one-time (signup )?(allocation|grant) only|0 recurring/i;
export function hasFiniteComponent(s) {
  // A standing tier beside a finite component (Alai: unlimited
  // presentations, 300 AI credits with no renewals) is sustainable
  // for the standing part only; the finite part must be labelled.
  const t = `${s.expires || ""} ${s.free_tier || ""}`;
  return /finite|no renewals|does not renew|credits? total|one-time credits?/i.test(t) &&
    /unlimited|free forever|per month|monthly|daily/i.test(t);
}
export function isFiniteFree(s) {
  return s.offer_type === "finite_free" || s.offer_type === "trial_credit" ||
    FINITE_RE.test(String(s.expires || "")) ||
    FINITE_RE.test(String(s.free_tier || ""));
}
const RECURRING_CUE_RE = /per month|\/month|\/mo\b|monthly|per day|\/day|daily|per week|weekly|unlimited|free forever|forever free|\$0\s*\/\s*(mo|month)|free plan|free tier|reset|indefinitely|self-hosted[^.;]*\bfree\b|free and open source|free without sign-?up/i;
export function isSustainableFree(s) {
  // A $0/month stack needs a recurring free tier. A recurring tier plus
  // a one-time signup bonus stays in (the bonus is extra, the tier
  // replenishes); finite totals, trials and dated expiries are out.
  if (!s.has_free_tier) return false;
  if (s.service_status && s.service_status !== "open") return false;
  if (s.offer_type && s.offer_type !== "recurring_free") return false;
  const exp = String(s.expires || "");
  if (/\d{4}-\d{2}-\d{2}/.test(exp) && !/never/i.test(exp)) return false;
  // Dated/shutdown/trial expiries are not sustainable even when the
  // quota itself resets monthly (Polly first 12 months, Deno shutdown).
  if (/shutdown|shut down|winding down|first \d+ months/i.test(exp))
    return false;
  // Trial/finite wording about a BONUS beside a recurring tier
  // ("never (after 7-day trial)", "$5 one-time credit; $5/month plan
  // does not expire", "60 credits/month, projects expire after 3
  // days") does not kill the standing tier.
  const ft0 = String(s.free_tier || "");
  const recurring = RECURRING_CUE_RE.test(ft0) ||
    /does not expire|never/i.test(exp);
  if (/valid for|trial/i.test(exp) && !recurring) return false;
  if (isFiniteFree(s) && !recurring) return false;
  if (/finite totals|not per month|lifetime of the account|credits total|300 ai credits total/i.test(exp + " " + ft0) &&
      !/per month|\/month|monthly|per day|daily|unlimited/i.test(
        ft0.replace(/not per month/gi, ""))) return false;
  // Trial-key / one-time-credit offers with no recurring cue in the
  // quota text (Cohere trial key, Daytona/Mixedbread credits) are not
  // a standing tier; recurring + bonus (cue present) stays in.
  const ft = String(s.free_tier || "");
  if (/trial key/i.test(ft)) return false;
  // Finite credit total with no per-period quota is not recurring,
  // even beside "expires: never" (Durable/Mixedbread shape).
  if (/\b\d[\d,]* (ai )?credits? total\b|\bone-time credits?\b/i.test(ft) &&
      !/per month|\/month|monthly|per day|\/day|daily|each month|reset/i.test(ft))
    return false;
  // Development-only quotas are not a usable $0 stack pick. But a
  // no-downloads tier is still usable in-app (labelled in quiz), an
  // unpublished SECONDARY limit beside a published main quota
  // (ChatGPT unlimited text, Photoroom 100 exports) does not kill
  // the tier, and a notes-only "not for production" preview caveat
  // (SambaNova) is not the quota's own restriction.
  if (/development\/?testing only|development-environment only/i.test(ft))
    return false;
  if (/amount unpublished|unpublished (daily )?(amount|quota|limit)|quota unpublished/i.test(ft) &&
      !/unlimited|\d[\d,]*\s*(exports?|messages?|requests?|credits?|images?|prompts?)\s*(\/|per\s+)(day|month|week)/i.test(ft))
    return false;
  if (/free trial|one-time (credits?|grant)|no card for trial/i.test(ft) &&
      !recurring &&
      !/per month|\/month|monthly|per day|daily|unlimited|forever|reset/i.test(ft))
    return false;
  // Trial wording in expires excludes; trial/bonus wording in the
  // free_tier text of a recurring tier is a bonus, not the tier itself.
  return recurring || !TRIAL_RE.test(exp);
}
// Human labels for every category / use case in the dataset: raw slugs
// (ai-image-editing, real-estate, ...) are values, never visible text.
const CAT_LABELS_EN = {
  "ai-agents":"AI agents","ai-app":"AI apps","ai-audio":"AI audio",
  "ai-coding":"AI coding","ai-data":"AI data","ai-design":"AI design",
  "ai-ecommerce":"AI e-commerce","ai-education":"AI education",
  "ai-finance":"AI finance","ai-health":"AI health",
  "ai-image-editing":"AI image editing","ai-infra":"AI infrastructure",
  "ai-legal":"AI legal","ai-marketing":"AI marketing",
  "ai-presentations":"AI presentations","ai-productivity":"AI productivity",
  "ai-real-estate":"AI real estate","ai-resume":"AI resumes",
  "ai-support":"AI support","ai-translation":"AI translation",
  "ai-video":"AI video","ai-writing":"AI writing",analytics:"Analytics",
  auth:"Authentication",chat:"Chat",ci:"CI/CD",cms:"CMS",
  database:"Databases",design:"Design",docs:"Docs",email:"Email",
  embeddings:"Embeddings","error-tracking":"Error tracking",
  "feature-flags":"Feature flags",forms:"Forms",hosting:"Hosting",
  image:"Images","llm-api":"LLM APIs",maps:"Maps",monitoring:"Monitoring",
  "music-audio":"Music & audio",observability:"Observability",ocr:"OCR",
  "other-dev":"Other developer tools",payments:"Payments",queues:"Queues",
  scheduling:"Scheduling",scraping:"Web scraping","search-api":"Search APIs",
  secrets:"Secrets management",security:"Security",sms:"SMS",
  speech:"Speech",storage:"Storage",testing:"Testing",
  translation:"Translation",uptime:"Uptime monitoring",video:"Video",
  "workflow-automation":"Workflow automation",
  ai:"AI","tts-stt":"TTS/STT","llm-chat":"LLM chat"};
const CAT_LABELS_ES = {
  "ai-agents":"Agentes de IA","ai-app":"Apps de IA","ai-audio":"Audio con IA",
  "ai-coding":"Programación con IA","ai-data":"Datos con IA",
  "ai-design":"Diseño con IA","ai-ecommerce":"Comercio electrónico con IA",
  "ai-education":"Educación con IA","ai-finance":"Finanzas con IA",
  "ai-health":"Salud con IA","ai-image-editing":"Edición de imágenes con IA",
  "ai-infra":"Infraestructura de IA","ai-legal":"Legal con IA",
  "ai-marketing":"Marketing con IA","ai-presentations":"Presentaciones con IA",
  "ai-productivity":"Productividad con IA","ai-real-estate":"Inmobiliaria con IA",
  "ai-resume":"Currículums con IA","ai-support":"Soporte con IA",
  "ai-translation":"Traducción con IA","ai-video":"Vídeo con IA",
  "ai-writing":"Escritura con IA",analytics:"Analítica",
  auth:"Autenticación",chat:"Chat",ci:"CI/CD",cms:"CMS",
  database:"Bases de datos",design:"Diseño",docs:"Documentos",email:"Correo",
  embeddings:"Embeddings","error-tracking":"Seguimiento de errores",
  "feature-flags":"Feature flags",forms:"Formularios",
  hosting:"Alojamiento web",image:"Imágenes","llm-api":"API de LLM",
  maps:"Mapas",monitoring:"Monitorización","music-audio":"Música y audio",
  observability:"Observabilidad",ocr:"OCR",
  "other-dev":"Otras herramientas de desarrollo",payments:"Pagos",
  queues:"Colas",scheduling:"Citas y horarios",scraping:"Extracción web",
  "search-api":"API de búsqueda",secrets:"Gestión de secretos",
  security:"Seguridad",sms:"SMS",speech:"Voz",storage:"Almacenamiento",
  testing:"Pruebas",translation:"Traducción",
  uptime:"Monitorización de disponibilidad",video:"Vídeo",
  "workflow-automation":"Automatización de flujos"};
const humanize = slug => String(slug || "").split("-").map(w =>
  ({ai:"AI",api:"API",llm:"LLM",cms:"CMS",ocr:"OCR",tts:"TTS",stt:"STT",
    ci:"CI",sms:"SMS"}[w] || w.replace(/^./, ch => ch.toUpperCase()))).join(" ");
export const categoryLabel = (c, lang) =>
  (lang === "es" || lang === true ? CAT_LABELS_ES[c] : CAT_LABELS_EN[c]) ||
  CAT_LABELS_EN[c] || humanize(c);
const USE_LABELS_EN = {
  agents:"Agents",analytics:"Analytics",auth:"Authentication",
  automation:"Automation",career:"Career",chat:"Chat",ci:"CI/CD",cms:"CMS",
  code:"Coding",data:"Data",database:"Databases",design:"Design",
  docs:"Documents",ecommerce:"E-commerce",email:"Email",finance:"Finance",
  forms:"Forms",health:"Health",hosting:"Hosting",images:"Images",
  legal:"Legal",maps:"Maps",marketing:"Marketing",meetings:"Meetings",
  monitoring:"Monitoring",music:"Music",payments:"Payments",
  presentations:"Presentations",productivity:"Productivity",queues:"Queues",
  "real-estate":"Real estate",realtime:"Realtime",research:"Research",
  scheduling:"Scheduling",security:"Security",storage:"Storage",
  study:"Study",support:"Support",testing:"Testing",translate:"Translation",
  video:"Video",voice:"Voice",write:"Writing"};
const USE_LABELS_ES = {
  agents:"Agentes",analytics:"Analítica",auth:"Autenticación",
  automation:"Automatización",career:"Carrera profesional",chat:"Chat",
  ci:"CI/CD",cms:"CMS",code:"Programación",data:"Datos",
  database:"Bases de datos",design:"Diseño",docs:"Documentos",
  ecommerce:"Comercio electrónico",email:"Correo",finance:"Finanzas",
  forms:"Formularios",health:"Salud",hosting:"Alojamiento web",
  images:"Imágenes",legal:"Legal",maps:"Mapas",marketing:"Marketing",
  meetings:"Reuniones",monitoring:"Monitorización",music:"Música",
  payments:"Pagos",presentations:"Presentaciones",
  productivity:"Productividad",queues:"Colas",
  "real-estate":"Inmobiliaria",realtime:"Tiempo real",
  research:"Investigación",scheduling:"Citas y horarios",
  security:"Seguridad",storage:"Almacenamiento",study:"Estudio",
  support:"Soporte",testing:"Pruebas",translate:"Traducción",
  video:"Vídeo",voice:"Voz",write:"Escritura"};
export const useCaseLabel = (u, lang) =>
  (lang === "es" || lang === true ? USE_LABELS_ES[u] : USE_LABELS_EN[u]) ||
  USE_LABELS_EN[u] || humanize(u);
// All dataset categories (59 today), with the ones that have no verified
// free tier flagged so callers can show them disabled instead of hiding
// them (hiding would imply the category does not exist).
export function allCategories(services) {
  const free = new Set(services.filter(s => isSustainableFree(s)).map(s => s.category));
  return [...new Set(services.map(s => s.category))].sort()
    .map(category => ({ category, hasFree: free.has(category) }));
}
const qualityRank = s => ({ frontier: 4, strong: 3, good: 2, basic: 1 }[s.quality_tier] || 0);
export function stack0(services, categories, { noCardOnly = false } = {}) {
  categories = [...new Set(categories || [])]; // duplicates never double-count
  const picks = [], missing = [];
  for (const cat of categories) {
    const pool = services.filter(s => s.category === cat && isSustainableFree(s) &&
      (!noCardOnly || s.card_required === false))
      .sort((a, b) =>
        (a.card_required === false ? 0 : a.card_required === null ? 1 : 2) -
        (b.card_required === false ? 0 : b.card_required === null ? 1 : 2) ||
        qualityRank(b) - qualityRank(a) ||
        (b.generosity_score_min ?? b.generosity_score ?? -1) -
          (a.generosity_score_min ?? a.generosity_score ?? -1) ||
        (a.generosity_provisional ? 1 : 0) - (b.generosity_provisional ? 1 : 0) ||
        String(b.verified_at).localeCompare(String(a.verified_at)) ||
        a.name.localeCompare(b.name));
    if (pool.length) picks.push({ category: cat, service: pool[0], alternatives: pool.slice(1, 4) });
    else missing.push(cat);
  }
  // $0 only while each pick stays inside its stated free quota; the
  // quota text itself is shown, over-limit behaviour is not invented.
  // Honest title data: a stack missing categories is partial, never a
  // complete "$0 stack" -- monthly_usd is null when incomplete (like
  // the ceiling calculator), complete=false, heading says covered.
  return { picks, missing, monthly_usd: missing.length ? null : 0,
    missing_no_card_only: noCardOnly && missing.length > 0,
    complete: missing.length === 0 && picks.length > 0,
    covered: picks.length, requested: categories.length };
}
export function hasFreeApi(s) {
  if (s.api_free_tier === false) return false;
  // A free app is not a free API: Venice-style "no free tier for the API,
  // free app plan" never satisfies an API request, whatever access says.
  if (!s.has_free_tier) return false;
  if (!["api", "both"].includes(s.access_type)) return false;
  const text = `${s.free_tier || ""} ${s.notes || ""}`;
  // An explicit no-free-API statement always wins: a later "free api"
  // phrase elsewhere in the text must not override it.
  if (/no free (tier|api|usage)[^.]*\bapi\b|\bapi\b[^.]*\bno free (tier|signup credits?)\b|api itself has no|free app (plan|only)|app[- ]only|consumer app (free|only)|cloud [a-z ]*api is a separate paid|api is (a )?separate paid|paid product/i.test(text))
    return false;
  return true;
}
export function quiz(services, { useCase = "", noCardOnly = false, accessType = "", noTrain = false, limit = 8, lang = "en" } = {}) {
  const es = lang === "es";
  // access_type "both" means API + app, so it matches an app request too;
  // an API request needs a free API (hasFreeApi), not just an API product.
  const accessOk = s => !accessType ||
    (accessType === "api" ? hasFreeApi(s)
      : accessType === "both" ? (s.access_type === "both" && hasFreeApi(s))
      : s.access_type === accessType ||
        (accessType === "app" && s.access_type === "both"));
  const all = services.filter(s => s.has_free_tier &&
      (!s.service_status || s.service_status === "open") &&
      (!useCase || (s.use_cases || []).includes(useCase)) &&
      (!noCardOnly || s.card_required === false) &&
      accessOk(s) &&
      (!noTrain || s.trains_on_data_free === false))
    .map(s => ({ service: s, why: [
      useCase && (es ? `caso de uso: ${useCaseLabel(useCase, "es")}`
                     : `use case: ${useCaseLabel(useCase)}`),
      s.card_required === false
        ? (es ? "sin tarjeta (verificado)" : "no card required (verified)") :
        s.card_required === null
        ? (es ? "tarjeta desconocida (la página oficial no lo dice)"
              : "card requirement unknown (official page silent)") :
          (es ? "tarjeta requerida" : "card required"),
      es ? `nivel gratuito verificado el ${s.verified_at}`
         : `free tier verified ${s.verified_at}`,
      s.api_free_tier === false
        ? (es ? "solo app: sin nivel gratuito de API" : "app-only free tier: no free API tier") : null,
      hasFiniteComponent(s)
        ? (es ? "incluye un componente finito que no se renueva" : "includes a finite component that does not renew") : null,
      /\bno downloads?\b|\b0 download/i.test(s.free_tier || "")
        ? (es ? "sin descargas en el nivel gratuito" : "no downloads on the free tier") : null,
      isSustainableFree(s)
        ? (es ? "recurrente sostenible (se renueva)" : "sustainable recurring (replenishes)")
        : isFiniteFree(s)
          ? (es ? "cuota finita: no se renueva, no sostenible como stack 0"
                : "finite quota: does not replenish, not a sustainable $0 stack")
          : (es ? "sostenibilidad no confirmada" : "sustainability not confirmed"),
    ].filter(Boolean) }))
    // Order criterion (stated in the UI): sustainable recurring first,
    // then relevance to the use case (primary category for the use,
    // a free API where one exists -- an app-only 10-prompts/day tier
    // never tops chat/code), quality, terms floor, verified no-card,
    // most recently verified; name ties.
    .sort((a, b) => {
      const rel = (x) => {
        const c = x.service.category;
        const primary = { chat: ["ai-app", "llm-api"], code: ["ai-coding", "llm-api"],
          images: ["image", "ai-image-editing"], voice: ["speech", "ai-audio"],
          write: ["ai-writing", "ai-app"], music: ["music-audio", "ai-audio"],
          database: ["database"], hosting: ["hosting"] }[useCase] || [];
        return (primary.includes(c) ? 2 : 0) +
          (x.service.api_free_tier === false ? 0 : 1);
      };
      return (isSustainableFree(b.service) ? 1 : 0) - (isSustainableFree(a.service) ? 1 : 0) ||
        rel(b) - rel(a) ||
        qualityRank(b.service) - qualityRank(a.service) ||
        (b.service.generosity_score_min ?? b.service.generosity_score ?? -1) -
          (a.service.generosity_score_min ?? a.service.generosity_score ?? -1) ||
        (a.service.card_required === false ? 0 : 1) - (b.service.card_required === false ? 0 : 1) ||
        String(b.service.verified_at).localeCompare(String(a.service.verified_at)) ||
        a.service.name.localeCompare(b.service.name);
    });
  const shown = all.slice(0, limit);
  shown.total = all.length;   // "N match, showing 8" without a second call
  shown.limit = limit;
  return shown;
}
// Ceiling calculator: a need (category + amount + unit) is covered only
// by an explicit number in the verified free_tier text. Storage is never
// confused with RAM/bandwidth, MAU never with seats, and a need no
// verified ceiling reaches is reported as a gap, never rounded up.
export const CEILING_UNITS = ["storage-gb", "bandwidth-gb-month",
  "requests-day", "requests-month", "tokens-day", "tokens-month",
  "emails-day", "emails-month", "users", "mau", "projects"];
// Units this calculator deliberately does NOT support: quotas stated only
// in these terms are never converted or guessed into a supported unit.
export const CEILING_UNSUPPORTED_UNITS = [
  "credits", "compute/GPU hours", "RAM", "build minutes", "rows/records",
  "messages", "images or videos per month", "API calls per minute",
  "concurrent connections", "seats beyond a stated user count"];
const NUM = String.raw`(\d[\d,]*(?:[.,]\d+)?)\s*(million|billion|[KM])?`;
const numVal = (n, suf) => parseFloat(
    /^\d+,\d{1,2}$/.test(String(n)) ? String(n).replace(",", ".")
    : String(n).replace(/,/g, "")) *
  ({ k: 1e3, m: 1e6, million: 1e6, billion: 1e9 }[String(suf || "").toLowerCase()] || 1);

export function parseCeilings(text, category = "") {
  const t = String(text || ""), out = [];
  const add = (unit, amount, raw, idx = null, len = 0) => {
    if (idx != null && disqualified(idx, len, unit)) return;
    if (amount > 0) out.push({ unit, amount, raw: raw.trim() });
  };
  // Clause around a match: qualifiers in the same clause decide whether
  // a figure is a standing free ceiling at all. Per-file/per-upload is
  // a file-size limit, not storage; per-user/seat is not a total;
  // paid/pro-plan figures are not free ceilings.
  const clause = (idx, len) => {
    const a = Math.max(t.lastIndexOf(";", idx), t.lastIndexOf(".", idx),
      t.lastIndexOf(",", idx)) + 1;
    let b = t.length;
    for (const sep of [";", ".", ","]) {
      const j = t.indexOf(sep, idx + len);
      if (j >= 0) b = Math.min(b, j);
    }
    return t.slice(a, b).toLowerCase();
  };
  const disqualified = (idx, len, unit) => {
    const c = clause(idx, len);
    // Any paid-plan clause figure is not a free ceiling ("Pro: 100
    // projects", "paid plans get 100 GB"), unless the clause itself
    // is about the free plan.
    if (/\b(paid|pro|premium|business|enterprise|upgrade|growth|scale|team plan)\b/.test(c) &&
        !/\bfree\b/.test(c)) return true;
    if (/per[- ](project|app|site|workspace|team|organization|organisation|org|account|repository|repo|user|seat|member|model|type|product)\b/.test(c))
      return true; // per-project quota is not a total ceiling
    // Slash qualifiers: "500 requests/month/workspace",
    // "100k tokens/day/model" are per-unit quotas, not totals.
    if (/\/(workspace|account|user|seat|member|model|project|app|site|team|org|organization|organisation|repo|repository|type|product)\b/.test(c))
      return true;
    // One free service per type/product (Aiven): each figure belongs
    // to a different product, none is a general storage ceiling.
    if (/one free service per (type|product)|per (type|product)\b[^.]*\bfree\b/i.test(t))
      return true;
    if (/per[- ]file|per[- ]upload|max(imum)? file|file size|upload size|file uploads?/.test(c))
      return true;
    // "5 GB each" is a per-item limit, not a total ceiling.
    if (/\beach\b/.test(c)) return true;
    // Higher cap only after buying credits is a paid ceiling
    // (OpenRouter 1,000/day after buying $10), never the free one.
    if (/after (buying|purchasing|paying)|buying \$|purchase[sd]? (of )?\$|paid credits?/.test(c))
      return true;
    if (unit !== "users" && /per[- ](user|seat|member)\b/.test(c)) return true;
    if (/per[- ](organization|organisation|org|workspace|team|account)\b/.test(c) &&
        unit === "users") return true;
    return false;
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
    const kw = /storage|disk|stored|ssd|\bblock\b|volume|database|data size|\bfiles?\b|bucket|\brows?\b|columnar|egress|bandwidth|transfer|traffic|uploads?|ram|memory|sync/i;
    const am = after.match(kw);
    // The keyword must label this figure, not a later clause's.
    const a = am && !/[;,\d]/.test(after.slice(0, am.index)) ? am : null;
    // A keyword before the number counts only when it directly labels it
    // ("storage: 5 GB"), not when it belongs to an earlier clause.
    const b = [...before.matchAll(new RegExp(kw, "gi"))].pop();
    const bOk = b && !/[;,\d]/.test(before.slice(b.index + b[0].length));
    const word = (a ? a[0] : bOk ? b[0] : "").toLowerCase();
    // Product-area figures stay in their area: Firebase Hosting
    // storage is not a database ceiling and Firestore storage is
    // not a hosting ceiling.
    const segment = t.slice(Math.max(t.lastIndexOf(";", m.index), 0), m.index).toLowerCase();
    if (category && category !== "hosting" && /\bhosting\b/.test(segment) &&
        !/firestore|realtime database|database/.test(segment)) continue;
    if (category === "hosting" && /firestore|realtime database/.test(segment)) continue;
    if (/egress|bandwidth|transfer|traffic/.test(word)) {
      if (/month|\/mo\b/i.test(after + before)) add("bandwidth-gb-month", gb, m[0] + after.split(/[;,]/)[0], m.index, m[0].length);
    } else if (word && !/ram|memory|sync/.test(word)) {
      add("storage-gb", gb, m[0] + after.split(/[;,]/)[0], m.index, m[0].length);
    }
  }
  const period = [
    ["requests", String.raw`(?:CDN\s+|API\s+)?(?:requests?|req|api calls?|calls?)`],
    ["tokens", String.raw`tokens?`],
    ["emails", String.raw`emails?(?:\s+sends?)?`],
  ];
  for (const [base, word] of period) {
    for (const m of t.matchAll(new RegExp(
        NUM + String.raw`\s*` + word + String.raw`\s*(?:/|per\s+)(day|month|mo)\b`, "gi")))
      add(`${base}-${m[3].toLowerCase() === "mo" ? "month" : m[3].toLowerCase()}`, numVal(m[1], m[2]), m[0], m.index, m[0].length);
    for (const m of t.matchAll(new RegExp(
        NUM + String.raw`\s+(monthly|daily)\s+` + word + String.raw`\b`, "gi")))
      add(`${base}-${m[3].toLowerCase() === "monthly" ? "month" : "day"}`,
        numVal(m[1], m[2]), m[0], m.index, m[0].length);
  }
  for (const [base, word] of period) {
    for (const m of t.matchAll(new RegExp(
        word + String.raw`\s*(?::|limit of|up to)?\s*` + NUM +
        String.raw`\s*(?:/|per\s+)(day|month|mo)\b`, "gi")))
      add(`${base}-${m[3].toLowerCase() === "mo" ? "month" : m[3].toLowerCase()}`, numVal(m[1], m[2]), m[0], m.index, m[0].length);
  }
  // "100k Content Delivery API calls/month": words between the number
  // and calls/requests still state a requests ceiling.
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s+(?:[A-Za-z]+\s+){0,4}?(?:api\s+)?(?:calls?|requests?)\s*(?:/|per\s+)(day|month|mo)\b`, "gi")))
    add(`requests-${m[3].toLowerCase() === "mo" ? "month" : m[3].toLowerCase()}`,
      numVal(m[1], m[2]), m[0], m.index, m[0].length);
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*(?:monthly active users|MAU)\b`, "gi")))
    add("mau", numVal(m[1], m[2]), m[0], m.index, m[0].length);
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*(?:user\s+)?(?:users|seats|members)(?![\w/])`, "gi"))) {
    if (/active\s*$/i.test(t.slice(Math.max(0, m.index - 8), m.index))) continue;
    add("users", numVal(m[1], m[2]), m[0], m.index, m[0].length);
  }
  for (const m of t.matchAll(new RegExp(
      NUM + String.raw`\s*projects?(?![\w-])`, "gi")))
    add("projects", numVal(m[1], m[2]), m[0], m.index, m[0].length);
  for (const m of t.matchAll(
      /unlimited\s+(?:file\s+|monthly\s+|daily\s+)?(users|seats|members|projects|storage|requests|emails)\b/gi)) {
    const w = m[1].toLowerCase();
    if (w === "requests" || w === "emails")
      for (const p of ["day", "month"]) add(`${w}-${p}`, Infinity, m[0], m.index, m[0].length);
    else add(w === "storage" ? "storage-gb" :
      w === "projects" ? "projects" : "users", Infinity, m[0], m.index, m[0].length);
  }
  // Same figure matched by two patterns is one ceiling, not two.
  return out.filter((c, i) => out.findIndex((x) =>
    x.unit === c.unit && x.amount === c.amount && x.raw === c.raw) === i);
}

export function ceiling(services, needs, { noCardOnly = false } = {}) {
  // Duplicate needs (same category+unit) are ONE combined need: the
  // same verified ceiling must not cover each copy separately.
  const combined = [];
  for (const n of needs || []) {
    const prev = combined.find(x => x.category === n?.category && x.unit === n?.unit &&
      Number.isFinite(Number(x.amount)) && Number.isFinite(Number(n?.amount)));
    if (prev) { prev.amount = Number(prev.amount) + Number(n.amount); prev.combined = (prev.combined || 1) + 1; }
    else combined.push({ ...n });
  }
  const results = combined.map(need => {
    const amount = Number(need?.amount);
    if (!need?.category || !CEILING_UNITS.includes(need.unit) ||
        !(amount > 0) || !isFinite(amount))
      return { need, status: "invalid" };
    // Sustainability: only recurring free tiers can cover a standing
    // need; trials/one-time credits are excluded, never a $0 ceiling.
    const inCategory = services.filter(s =>
      (s.category === need.category || (s.use_cases || []).includes(need.category)) &&
      isSustainableFree(s));
    // With noCardOnly, card-unknown services are excluded (unknown is not
    // "no card"); count them so the UI can say how many were left out.
    const cardUnknownExcluded = noCardOnly
      ? inCategory.filter(s => s.card_required === null).length : 0;
    const cardRequiredExcluded = noCardOnly
      ? inCategory.filter(s => s.card_required === true).length : 0;
    const pool = inCategory.filter(s =>
      !noCardOnly || s.card_required === false);
    const entries = pool.map(service => {
      const hits = parseCeilings(service.free_tier, need.category)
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
        checked: pool.length, cardUnknownExcluded, cardRequiredExcluded,
        pick: covering[0], alternatives: covering.slice(1, 4) };
    const best = entries.slice().sort((a, b) =>
      b.ceiling.amount - a.ceiling.amount)[0] || null;
    return { need: { ...need, amount }, status: "gap", checked: pool.length,
      cardUnknownExcluded, cardRequiredExcluded,
      best, shortfall: best ? amount - best.ceiling.amount : null,
      reason: best ? "below-need" : "no-verified-ceiling" };
  });
  const covered = results.filter(r => r.status === "covered").length;
  const all = results.length > 0 && covered === results.length;
  // $0 is claimed only when every need is covered by a verified ceiling.
  return { results, covered, total: results.length,
    all_covered: all, monthly_usd: all ? 0 : null,
    unsupported_units: CEILING_UNSUPPORTED_UNITS };
}
export function mergeFavorites(local, remote, max = 200) {
  return [...new Set([...(remote || []), ...(local || [])])].slice(0, max);
}
export function mergeFavoritesReport(local, remote, max = 200) {
  const all = [...new Set([...(remote || []), ...(local || [])])];
  return { favorites: all.slice(0, max),
    truncated: Math.max(0, all.length - max) };
}

if (typeof document !== "undefined") {
  const root = document.querySelector("[data-retention]");
  if (root) init(root).catch(e => { const st = root.querySelector("[data-status]");
    if (st) st.textContent = document.documentElement.lang === "es"
      ? "Algo falló al cargar; recarga la página." : String(e.message || e); });
}
async function init(root) {
  const es = document.documentElement.lang === "es";
  const t = (en, esText) => es ? esText : en;
  const status = root.querySelector("[data-status]");
  // Account page needs the dataset only for a public-stack view;
  // signed-out / magic-link visits must not download services.json.
  const _kind0 = root.dataset.retention;
  // Public stack rows come from the API; the account page never needs
  // the full dataset download (preload was pure waste).
  const _needsServices = _kind0 !== "account";
  const services = _needsServices
    ? await (await fetch("/data/services.json")).json() : [];
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const card = s => s.card_required === false ? t("no card", "sin tarjeta") :
    s.card_required === null ? t("card unknown", "tarjeta desconocida") : t("card required", "tarjeta requerida");
  const lang = es ? "es" : "en";
  const noFreeSuffix = t(" (no verified free tier)", " (sin nivel gratuito verificado)");
  const row = s => `<li><a href="/services/${esc(s.id)}/">${esc(s.name)}</a>${s.has_free_tier === false ? ` <strong>(${t("no verified free tier", "sin nivel gratuito verificado")})</strong>` : s.offer_type === "finite_free" ? ` <strong>(${t("finite free quota, does not renew", "cuota gratuita finita, no se renueva")})</strong>` : ""}${s.service_status && s.service_status !== "open" ? ` <strong>(${esc(s.service_status.replace("_", " "))})</strong>` : ""} — ${esc(s.free_tier)} <small>(${esc(categoryLabel(s.category, lang))} · ${card(s)} · ${t("verified", "verificado")} ${esc(s.verified_at)} · <a href="${esc(s.source_url)}" rel="noopener">${t("official source", "fuente oficial")}</a>)</small></li>`;
  const kind = root.dataset.retention;

  if (kind === "ceiling") {
    const form = root.querySelector("form"), out = root.querySelector("[data-out]");
    const cats = allCategories(services); // all 59, no-free ones disabled
    const unsupportedNote = t(
      "Units not supported (never converted or guessed): credits, compute/GPU hours, RAM, build minutes, rows/records, messages, images or videos per month, API calls per minute, concurrent connections. A quota stated only in those terms cannot be checked here.",
      "Unidades no soportadas (nunca se convierten ni se inventan): créditos, horas de cómputo/GPU, RAM, minutos de build, filas/registros, mensajes, imágenes o vídeos por mes, llamadas API por minuto, conexiones simultáneas. Una cuota indicada solo en esos términos no se puede comprobar aquí.");
    const note = document.createElement("p");
    note.innerHTML = `<small>${esc(unsupportedNote)}</small>`;
    form.before(note);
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
        cats.map(({category: c, hasFree}) =>
          `<option value="${esc(c)}"${hasFree ? "" : " disabled"}>${esc(categoryLabel(c, lang))}${hasFree ? "" : esc(noFreeSuffix)}</option>`).join("") + `</select></label> ` +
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
          const head = `<h3>${esc(categoryLabel(x.need.category, lang))} · ${fmt(x.need.amount)} ${esc(unitLabel[x.need.unit] || x.need.unit)}</h3>` +
            (x.cardUnknownExcluded ? `<p><small>${t(
              `${x.cardUnknownExcluded} card-unknown free service(s) in this category were excluded by the “only verified no-card” filter — unknown is not counted as no-card.`,
              `${x.cardUnknownExcluded} servicio(s) gratuito(s) con tarjeta desconocida en esta categoría quedaron fuera por el filtro «solo sin tarjeta verificada»: lo desconocido no cuenta como sin tarjeta.`)}</small></p>` : "");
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
        `<p><small>${t("Only explicit numbers in the verified free-quota text count; storage, bandwidth, RAM, seats and monthly active users are never mixed. $0 holds inside the stated quota. Picks are ordered: verified no-card first, then card-unknown, then card-required; inside each group, larger verified ceiling and more recent verification first.",
          "Solo cuentan cifras explícitas del texto verificado de la cuota gratuita; almacenamiento, ancho de banda, RAM, asientos y usuarios activos nunca se mezclan. 0 USD vale dentro de la cuota indicada. Orden: primero sin tarjeta verificada, luego tarjeta desconocida, luego tarjeta requerida; dentro de cada grupo, techo verificado mayor y verificación más reciente primero.")}</small></p>` +
        `<p><small>${esc(unsupportedNote)}</small></p>`;
      status.textContent = "";
    });
    return;
  }

  if (kind === "stack0" || kind === "quiz") {
    const form = root.querySelector("form"), out = root.querySelector("[data-out]");
    if (kind === "stack0") {
      const allCats = allCategories(services); // all 59 categories
      const cats = allCats.filter(c => c.hasFree).map(c => c.category);
      form.querySelector("[data-cats]").innerHTML = allCats.map(({category: c, hasFree}) =>
        `<label style="display:inline-block;margin:2px 10px 2px 0${hasFree ? "" : ";opacity:.65"}"><input type="checkbox" name="cat" value="${esc(c)}"${hasFree ? "" : " disabled"}> ${esc(categoryLabel(c, lang))}${hasFree ? "" : esc(noFreeSuffix)}</label>`).join("");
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
        warn.textContent = t("Category in the link ignored (unknown, or no verified free tier there): ",
          "Categoría del enlace ignorada (desconocida o sin nivel gratuito verificado ahí): ") +
          rejected.map(c => categoryLabel(c, lang)).join(", ");
        form.before(warn);
      }
      if (wanted.length) setTimeout(() => form.requestSubmit(), 0);
    } else {
      const uses = [...new Set(services
        .filter(s => s.has_free_tier && (!s.service_status || s.service_status === "open"))
        .flatMap(s => s.use_cases || []))]
        .sort((a, b) => useCaseLabel(a, lang).localeCompare(useCaseLabel(b, lang)));
      form.querySelector("[data-uses]").innerHTML =
        `<option value="">${t("Any use case", "Cualquier caso de uso")}</option>` +
        uses.map(u => `<option value="${esc(u)}">${esc(useCaseLabel(u, lang))}</option>`).join("");
      // Access options carry human labels; API/app each include "both".
      const accessLabels = { "": t("Any", "Cualquiera"),
        api: t("API (including API + app)", "API (incluye API + app)"),
        app: t("App / web (including API + app)", "App / web (incluye API + app)"),
        both: t("API + app only", "Solo API + app") };
      form.querySelectorAll('select[name="access"] option').forEach(o => {
        if (o.value in accessLabels) o.textContent = accessLabels[o.value];
      });
    }
    out.addEventListener("click", async e => {
      if (!e.target.closest("[data-copy-stack0]")) return;
      const st = out.querySelector("[data-copy-status]");
      try { await navigator.clipboard.writeText(location.href);
        if (st) st.textContent = t("Link copied.", "Enlace copiado."); }
      catch { if (st) st.textContent = location.href; }
    });
    form.addEventListener("submit", e => {
      e.preventDefault();
      const fd = new FormData(form);
      if (kind === "stack0") {
        const cats = [...new Set(fd.getAll("cat"))];
        if (!cats.length) { const m=t("Pick at least one category first.","Elige al menos una categoría primero."); out.innerHTML=`<p role="alert">${esc(m)}</p>`; if(status)status.textContent=""; return; }
        const share = new URL(location.href);
        share.search = ""; share.searchParams.set("cats", cats.join(","));
        if (fd.get("nocard") === "on") share.searchParams.set("nocard", "1");
        history.replaceState(null, "", share);
        const r = stack0(services, cats, { noCardOnly: fd.get("nocard") === "on" });
        out.innerHTML = `<h2>${r.complete
          ? t("Your $0/month stack", "Tu stack de 0 USD/mes")
          : t(`Partial $0 stack: ${r.covered} of ${r.requested} categories covered`,
              `Stack parcial de 0 USD: ${r.covered} de ${r.requested} categorías cubiertas`)}</h2><ul>` +
          r.picks.map(p => `<li><strong>${esc(categoryLabel(p.category, lang))}:</strong> ${row(p.service).replace(/^<li>|<\/li>$/g,"")}` +
            (p.alternatives?.length ? `<br><small>${t("Alternatives", "Alternativas")}: ${p.alternatives.map(a => esc(a.name)).join(", ")}</small>` : "") + `</li>`).join("") + "</ul>" +
          (r.missing.length ? `<p>${fd.get("nocard") === "on"
            ? t("No verified no-card free option for", "Sin opción gratuita sin tarjeta verificada para")
            : t("No verified free option for", "Sin opción gratuita verificada para")}: ${r.missing.map(c => esc(categoryLabel(c, lang))).join(", ")}${fd.get("nocard") === "on" ? t(" (card-unknown services are not counted as no-card).", " (los servicios con tarjeta desconocida no cuentan como sin tarjeta).") : ""}</p>` : "") +
          `<p><button type="button" data-copy-stack0>${t("Copy share link", "Copiar enlace")}</button> <span data-copy-status role="status"></span></p>` +
          `<p><small>${t("Pick order per category: verified no-card first, then card-unknown, then card-required; inside each group, recorded quality tier, terms score, then most recently verified (name breaks ties). ", "Orden por categoría: primero sin tarjeta verificada, luego tarjeta desconocida, luego tarjeta requerida; dentro de cada grupo, calidad registrada, puntuación de términos y verificación más reciente (el nombre desempata). ")}${t("Recurring free tiers only (a signup bonus on top is fine) — trials, one-time credits and finite non-renewing quotas are excluded. $0 while you stay inside each stated quota. Over-limit behaviour is shown on each service page when the official source states it; unknown is never guessed.", "Solo niveles gratuitos recurrentes (un bono de registro encima vale): pruebas temporales, créditos únicos y cuotas finitas que no se renuevan quedan fuera. 0 USD mientras te mantengas dentro de cada cuota indicada. El comportamiento al superar el límite se muestra en cada ficha cuando la fuente oficial lo dice; lo desconocido nunca se inventa.")}</small></p>`;
      } else {
        const r = quiz(services, { useCase: fd.get("use") || "",
          noCardOnly: fd.get("nocard") === "on",
          accessType: fd.get("access") || "", noTrain: fd.get("notrain") === "on",
          lang });
        const orderNote = t(
          "Order: sustainable recurring first, then relevance to the use case, recorded quality and terms score, verified no-card, then most recently verified (name breaks ties). Only verified fields are used; card-unknown is never treated as no-card.",
          "Orden: primero recurrente sostenible, luego sin tarjeta verificada, luego verificación más reciente (el nombre desempata). Solo se usan campos verificados; tarjeta desconocida nunca cuenta como sin tarjeta.");
        out.innerHTML = r.length
          ? `<h2>${t("Matches (verified fields only)", "Coincidencias (solo campos verificados)")}</h2>` +
            `<p>${t(`${r.total} match, showing ${r.length}.`,
                    `${r.total} coinciden, mostrando ${r.length}.`)} ` +
            `<small>${esc(orderNote)}</small></p><ul>` +
            r.map(x => row(x.service) + `<br><small>${x.why.map(esc).join(" · ")}</small>`).join("") + "</ul>"
          : `<p>${t("0 match, showing 0. No verified match — loosen a filter.",
                    "0 coinciden, mostrando 0. Sin coincidencia verificada: afloja un filtro.")}</p>` +
            `<p><small>${esc(orderNote)}</small></p>`;
      }
      status.textContent = "";
    });
    return;
  }

  // Account page. Signed out: only the magic-link form + explanation.
  // Sync / public stack / delete stay hidden until a session is verified
  // (GET /api/account/me on load when a token is stored; 401 clears it).
  const api = async (path, opts = {}) => {
    const session = localStorage.getItem(LS_SESSION);
    const r = await fetch(WORKER + path, { ...opts, headers: { "Content-Type": "application/json",
      ...(session ? { Authorization: "Bearer " + session } : {}), ...(opts.headers || {}) } });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { const e = new Error(d.error || ("HTTP " + r.status));
      e.status = r.status; throw e; }
    return d;
  };
  const localFavs = () => { try { const v = JSON.parse(localStorage.getItem(LS_STACK) || "[]");
    return Array.isArray(v) ? v.filter(x => typeof x === "string") : []; } catch { return []; } };
  const requestForm = root.querySelector("[data-request]");
  const syncBtn = root.querySelector("[data-sync]");
  const publicForm = root.querySelector("[data-public]");
  const deleteBtn = root.querySelector("[data-delete]");
  const readme = root.querySelector("[data-readme]");
  // Containers around the signed-in-only controls (heading included).
  const signedInEls = [syncBtn?.closest("p"), publicForm,
    publicForm?.previousElementSibling?.tagName === "H2"
      ? publicForm.previousElementSibling : null,
    readme?.closest("p"), deleteBtn?.closest("p")].filter(Boolean);
  const signedOutNote = document.createElement("p");
  signedOutNote.dataset.signedOut = "";
  signedOutNote.textContent = t(
    "You are not signed in. There is no password: enter your email and we send a one-time sign-in link (valid 2 hours). Sync, public stack and account deletion appear here only after you sign in.",
    "No has iniciado sesión. No hay contraseña: escribe tu correo y te enviamos un enlace de acceso de un solo uso (válido 2 horas). La sincronización, el stack público y el borrado de cuenta aparecen aquí solo después de iniciar sesión.");
  const signedInBar = document.createElement("p");
  signedInBar.dataset.signedIn = "";
  signedInBar.innerHTML =
    `${t("Signed in as", "Sesión iniciada como")} <strong data-account-email></strong> ` +
    `<button type="button" data-sign-out>${t("Sign out", "Cerrar sesión")}</button>`;
  if (requestForm) { requestForm.before(signedOutNote, signedInBar); }
  else root.prepend(signedOutNote, signedInBar);
  if (status) status.setAttribute("aria-live", "polite");
  const errText = err => err?.status === 401
    ? t("Your session expired or is no longer valid. Request a new sign-in link.",
        "Tu sesión caducó o ya no es válida. Pide un enlace de acceso nuevo.")
    : es ? "Algo falló; inténtalo de nuevo."
         : (err?.message || "Something went wrong; please retry.");
  const clearChecking = () => {
    document.querySelector("[data-checking-session]")?.remove();
    document.querySelectorAll("style").forEach(s => {
      if (s.textContent.includes("[data-request]{display:none}")) s.remove(); });
  };
  function showSignedOut(message, clearToken = true) {
    clearChecking();
    if (clearToken) localStorage.removeItem(LS_SESSION);
    signedOutNote.hidden = false;
    signedInBar.hidden = true;
    if (requestForm) requestForm.hidden = false;
    signedInEls.forEach(el => { el.hidden = true; });
    if (message && status) status.textContent = message;
  }
  function showSignedIn(email, message) {
    clearChecking();
    signedOutNote.hidden = true;
    signedInBar.hidden = false;
    signedInBar.querySelector("[data-account-email]").textContent = email || "";
    if (requestForm) requestForm.hidden = true;
    signedInEls.forEach(el => { el.hidden = false; });
    if (message && status) status.textContent = message;
  }
  signedInBar.querySelector("[data-sign-out]").addEventListener("click", async () => {
    // Revoke the session server-side too: clearing localStorage alone
    // left a live 30-day token anyone holding it could reuse.
    try { await api("/api/account/logout", { method: "POST" }); } catch { /* still sign out locally */ }
    showSignedOut(t("Signed out. Your favorites stay saved locally; request a new link to sync again.",
      "Sesión cerrada. Tus favoritos quedan guardados localmente; pide un enlace nuevo para sincronizar otra vez."));
  });
  const params = new URLSearchParams(location.search);
  if (params.get("stack")) { // public stack view (opt-in only server-side)
    clearChecking();
    signedOutNote.hidden = true; signedInBar.hidden = true;
    if (requestForm) requestForm.hidden = true;
    signedInEls.forEach(el => { el.hidden = true; });
    try {
      const d = await api("/api/account/stack/" + encodeURIComponent(params.get("stack")));
      root.querySelector("[data-out]").innerHTML = `<h2>${esc(d.stack.title)}</h2>` +
        `<p>${d.stack.services.length} ${t("service(s)", "servicio(s)")}` +
        (d.stack.removed_unknown ? ` · ${d.stack.removed_unknown} ${t("saved id(s) no longer in the directory", "id(s) guardado(s) ya no están en el directorio")}` : "") +
        `</p><ul>` +
        d.stack.services.map(s => row(s)).join("") + `</ul><p><small>${t("Public stack shared by its owner. Quotas verified on the dates shown.", "Stack público compartido por su dueño. Cuotas verificadas en las fechas mostradas.")}</small></p>`;
    } catch (err) { if (status) status.textContent = errText(err); }
    return;
  }
  // Default to signed-out until a session is actually verified, so the
  // signed-in controls never flash for anonymous visitors.
  showSignedOut(null, false); // keep any stored token for the /me check
  if (params.get("token")) {
    try {
      const d = await api("/api/account/session", { method: "POST", body: JSON.stringify({ token: params.get("token") }) });
      localStorage.setItem(LS_SESSION, d.session_token);
      history.replaceState(null, "", location.pathname);
      const mergeReport = mergeFavoritesReport(localFavs(), d.favorites);
      const synced = await api("/api/account/favorites", { method: "PUT", body: JSON.stringify({ favorites: mergeReport.favorites }) });
      // Account cap is 200: extras beyond it stay local, never deleted
      // by the sync overwrite.
      const localExtras = localFavs().filter(id => !synced.favorites.includes(id));
      localStorage.setItem(LS_STACK, JSON.stringify([...synced.favorites, ...localExtras].slice(0, 1000)));
      const trunc = (d.favorites_truncated || 0) + (synced.favorites_truncated || 0) + mergeReport.truncated;
      showSignedIn(d.email, t(
        `Signed in as ${d.email}. ${synced.favorites.length} favorites synced.${trunc ? ` ${trunc} over the 200 cap were not kept.` : ""}`,
        `Sesión iniciada como ${d.email}. ${synced.favorites.length} favoritos sincronizados.${trunc ? ` ${trunc} por encima del tope de 200 no se guardaron.` : ""}`));
    } catch (err) {
      history.replaceState(null, "", location.pathname);
      showSignedOut(errText(err));
    }
  } else if (localStorage.getItem(LS_SESSION)) {
    try {
      const me = await api("/api/account/me");
      showSignedIn(me.email);
    } catch (err) {
      // 401 (or any failure): drop the stored token, back to magic link.
      showSignedOut(errText(err));
    }
  }
  requestForm?.addEventListener("submit", async e => {
    e.preventDefault(); const f = e.target;
    if (status) status.textContent = t("Sending…", "Enviando…");
    try {
      await api("/api/account/request", { method: "POST", body: JSON.stringify({
        email: f.email.value, consent: f.consent.checked, favorites: localFavs(),
        locale: es ? "es" : "en", website: f.website.value }) });
      if (status) status.textContent = t(
        "If that email can sign in, a one-time link is on its way (valid 2 hours). Check your inbox and spam folder.",
        "Si ese correo puede iniciar sesión, un enlace de un solo uso va en camino (válido 2 horas). Revisa tu bandeja de entrada y spam.");
    } catch (err) { if (status) status.textContent = errText(err); }
  });
  syncBtn?.addEventListener("click", async () => {
    try {
      const me = await api("/api/account/me");
      // Explicit sync: this device's list wins, deletions included.
      // Merging here resurrected every favorite deleted locally.
      const synced = await api("/api/account/favorites", { method: "PUT", body: JSON.stringify({ favorites: localFavs() }) });
      localStorage.setItem(LS_STACK, JSON.stringify(synced.favorites));
      showSignedIn(me.email, t(`${synced.favorites.length} favorites synced for ${me.email} (this device's list, deletions included).${synced.favorites_truncated ? ` ${synced.favorites_truncated} over the 200 cap were not kept.` : ""}`,
        `${synced.favorites.length} favoritos sincronizados para ${me.email} (lista de este dispositivo, borrados incluidos).${synced.favorites_truncated ? ` ${synced.favorites_truncated} por encima del tope de 200 no se guardaron.` : ""}`));
    } catch (err) {
      if (err?.status === 401) showSignedOut(errText(err));
      else if (status) status.textContent = errText(err);
    }
  });
  publicForm?.addEventListener("submit", async e => {
    e.preventDefault(); const f = e.target;
    try {
      const d = await api("/api/account/public-stack", { method: "PUT", body: JSON.stringify({
        slug: f.slug.value, title: f.title.value, public: f.public.checked }) });
      if (readme) readme.value = d.stack.readme_markdown;
      if (status) status.textContent = d.stack.public
        ? t("Public stack is live. README card below.", "Stack público activo. Tarjeta README abajo.")
        : t("Stack saved as private.", "Stack guardado como privado.");
    } catch (err) {
      if (err?.status === 401) showSignedOut(errText(err));
      else if (status) status.textContent = errText(err);
    }
  });
  deleteBtn?.addEventListener("click", async () => {
    if (!confirm(t("Delete your account, favorites sync, public stack and this browser's local Mi Stack?", "¿Borrar tu cuenta, sincronización, stack público y el Mi Stack local de este navegador?"))) return;
    try { await api("/api/account", { method: "DELETE" });
      localStorage.removeItem(LS_STACK);
      showSignedOut(t("Account and local Mi Stack deleted.", "Cuenta y Mi Stack local borrados.")); }
    catch (err) {
      if (err?.status === 401) showSignedOut(errText(err));
      else if (status) status.textContent = errText(err);
    }
  });
}
