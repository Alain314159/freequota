"use strict";
const FQSearch = (() => {
/* FreeQuota shared search core: ONE implementation for the web UI
   (site/app.js, classic script global FQSearch), Node tests
   (CommonJS) and the Worker API/MCP (worker/src/search-core.js is a
   generated ESM mirror of this file; scripts/sync_search_core.py).
   Task phrases ES/EN ("crear fotos", "quitar fondo", "estudiar",
   "hacer una app", "no entrena"), synonyms, hard intent filters on
   CONFIRMED values, weighted ranking and hidden-unknown counting
   live here only, so web and API/MCP cannot drift apart. */

/* A-Z sort: locale collation, accents/case-insensitive, numeric-aware
   ("Model 2" < "Model 10"), id as the deterministic tiebreak. */
const NAME_COLLATOR = new Intl.Collator("en", { sensitivity: "base", numeric: true });
const compareName = (a, b) =>
  NAME_COLLATOR.compare(String(a.name || ""), String(b.name || "")) ||
  (String(a.id || "") < String(b.id || "") ? -1 : String(a.id || "") > String(b.id || "") ? 1 : 0);

const accessLabel = (s) => ({ api: "API", app: "App / web", both: "API + app" }[s.access_type] || "unknown");
/* Human category label; word-wise so "email" never becomes "emAIl". */
const ACRONYMS = { ai: "AI", llm: "LLM", api: "API", ci: "CI", ocr: "OCR", cms: "CMS", sms: "SMS" };
const CATEGORY_LABELS_ES = {
  "ai-agents":"Agentes de IA","ai-app":"Apps de IA","ai-audio":"Audio con IA",
  "ai-coding":"Programación con IA","ai-data":"Datos con IA","ai-design":"Diseño con IA",
  "ai-ecommerce":"Comercio electrónico con IA","ai-education":"Educación con IA",
  "ai-finance":"Finanzas con IA","ai-health":"Salud con IA",
  "ai-image-editing":"Edición de imágenes con IA","ai-infra":"Infraestructura de IA",
  "ai-legal":"Legal con IA","ai-marketing":"Marketing con IA",
  "ai-presentations":"Presentaciones con IA","ai-productivity":"Productividad con IA",
  "ai-real-estate":"Inmobiliaria con IA","ai-resume":"Currículums con IA",
  "ai-support":"Soporte con IA","ai-translation":"Traducción con IA",
  "ai-video":"Vídeo con IA","ai-writing":"Escritura con IA",analytics:"Analítica",
  auth:"Autenticación",chat:"Chat",ci:"CI/CD",cms:"CMS",database:"Bases de datos",
  design:"Diseño",docs:"Documentos",email:"Correo",embeddings:"Embeddings",
  "error-tracking":"Seguimiento de errores","feature-flags":"Feature flags",
  forms:"Formularios",hosting:"Alojamiento web",image:"Imágenes",
  "llm-api":"API de LLM",maps:"Mapas",monitoring:"Monitorización",
  "music-audio":"Música y audio",observability:"Observabilidad",ocr:"OCR",
  "other-dev":"Otras herramientas de desarrollo",payments:"Pagos",queues:"Colas",
  scheduling:"Citas y horarios",scraping:"Extracción web",
  "search-api":"API de búsqueda",secrets:"Gestión de secretos",
  security:"Seguridad",sms:"SMS",speech:"Voz",storage:"Almacenamiento",
  testing:"Pruebas",translation:"Traducción",
  uptime:"Monitorización de disponibilidad",video:"Vídeo",
  "workflow-automation":"Automatización de flujos"};
const USE_LABELS_ES = {agents:"Agentes",analytics:"Analítica",auth:"Autenticación",
  automation:"Automatización",career:"Carrera profesional",chat:"Chat",ci:"CI/CD",
  cms:"CMS",code:"Programación",data:"Datos",database:"Bases de datos",
  design:"Diseño",docs:"Documentos",ecommerce:"Comercio electrónico",email:"Correo",
  finance:"Finanzas",forms:"Formularios",health:"Salud",hosting:"Alojamiento web",
  images:"Imágenes",legal:"Legal",maps:"Mapas",marketing:"Marketing",
  meetings:"Reuniones",monitoring:"Monitorización",music:"Música",payments:"Pagos",
  presentations:"Presentaciones",productivity:"Productividad",queues:"Colas",
  "real-estate":"Inmobiliaria",realtime:"Tiempo real",research:"Investigación",
  scheduling:"Citas y horarios",security:"Seguridad",storage:"Almacenamiento",
  study:"Estudio",support:"Soporte",testing:"Pruebas",translate:"Traducción",
  video:"Vídeo",voice:"Voz",write:"Escritura"};
const CATEGORY_LABELS_EN = {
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
  auth:"Authentication",chat:"Chat",ci:"CI/CD",cms:"CMS",database:"Databases",
  design:"Design",docs:"Documents",email:"Email",embeddings:"Embeddings",
  "error-tracking":"Error tracking","feature-flags":"Feature flags",
  forms:"Forms",hosting:"Hosting",image:"Images","llm-api":"LLM APIs",
  maps:"Maps",monitoring:"Monitoring","music-audio":"Music & audio",
  observability:"Observability",ocr:"OCR","other-dev":"Other developer tools",
  payments:"Payments",queues:"Queues",scheduling:"Scheduling",
  scraping:"Web scraping","search-api":"Search APIs",secrets:"Secrets management",
  security:"Security",sms:"SMS",speech:"Speech",storage:"Storage",
  testing:"Testing",translation:"Translation",uptime:"Uptime monitoring",
  video:"Video","workflow-automation":"Workflow automation"};
const USE_LABELS_EN = {agents:"Agents",analytics:"Analytics",auth:"Authentication",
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
const humanLabel = (x) => String(x || "").split("-")
  .map((w) => ACRONYMS[w] || (w ? w[0].toUpperCase() + w.slice(1) : w)).join(" ");
const categoryLabel = (c, lang) =>
  (lang === "es" ? CATEGORY_LABELS_ES[c] : CATEGORY_LABELS_EN[c]) ||
  CATEGORY_LABELS_EN[c] || humanLabel(c || "service");
const useCaseLabel = (u, lang) =>
  (lang === "es" ? USE_LABELS_ES[u] : USE_LABELS_EN[u]) ||
  USE_LABELS_EN[u] || humanLabel(u);
/* ES/EN taxonomy labels are searchable as the taxonomy itself:
   "edición de imágenes con IA", "bases de datos", "API de LLM",
   "comercio electrónico", "citas y horarios" = that category/use,
   never a bag of words. Category labels match category only, use
   labels use-case only (chat the category != chat the use case). */
const TAXONOMY_LABELS = (() => {
  const m = new Map();
  const normKey = (x) => String(x || "").toLowerCase().normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "").replace(/&/g, " y ").replace(/[^a-z0-9]+/g, " ").trim();
  const add = (label, slug, kind) => {
    const k = normKey(label);
    if (k && !m.has(k)) m.set(k, { slug, kind });
  };
  // ES and EN labels for the same slug mean the same thing: when a
  // slug is both a category and a use case, its label in EITHER
  // language is category-or-use ("diseno" = "design", "correo" =
  // "email"); a category-only ES label beside a both EN slug made
  // the same search return different counts per language.
  const kindOf = (slug) => CATEGORY_LABELS_EN[slug] && USE_LABELS_EN[slug]
    ? "both" : CATEGORY_LABELS_EN[slug] ? "category" : "use";
  for (const [slug, label] of Object.entries(CATEGORY_LABELS_ES)) add(label, slug, kindOf(slug));
  for (const [slug, label] of Object.entries(CATEGORY_LABELS_EN)) add(label, slug, kindOf(slug));
  for (const [slug, label] of Object.entries(USE_LABELS_ES)) add(label, slug, kindOf(slug));
  for (const [slug, label] of Object.entries(USE_LABELS_EN)) add(label, slug, kindOf(slug));
  for (const slug of Object.keys(CATEGORY_LABELS_EN)) {
    add(slug, slug, "category"); add(slug.replace(/-/g, " "), slug, "category");
  }
  for (const slug of Object.keys(USE_LABELS_EN)) {
    add(slug, slug, "use"); add(slug.replace(/-/g, " "), slug, "use");
  }
  // Ambiguous bare words keep the historic category-or-use meaning.
  for (const slug of ["chat", "database", "design", "email", "hosting",
      "maps", "payments", "security", "storage", "testing", "translation",
      "video", "analytics", "auth", "cms", "docs", "forms", "legal",
      "marketing", "monitoring", "queues", "scheduling", "support"])
    if (CATEGORY_LABELS_EN[slug] && USE_LABELS_EN[slug])
      m.set(normKey(slug), { slug, kind: "both" });
  m.set("soporte", { slug: "ai-support", kind: "category" });
  m.set("support", { slug: "ai-support", kind: "category" });
  // Label spellings people type that normalization alone misses:
  // "&" / "and" / "y" in Music & audio, the slash in CI/CD, the
  // singular "base de datos", and voz = the voice use case (the
  // speech category alone hid every voice use-case service).
  m.set("music and audio", { slug: "music-audio", kind: "category" });
  m.set("music audio", { slug: "music-audio", kind: "category" });
  m.set("musica audio", { slug: "music-audio", kind: "category" });
  m.set("ci cd", { slug: "ci", kind: "both" });
  m.set("base de datos", { slug: "database", kind: "both" });
  m.set("voz", { slug: "voice", kind: "use" });
  m.set("imagenes", { slug: "images", kind: "use" });
  // Bare "codigo"/"videos" are the code use case / video taxonomy,
  // exactly like "code"/"video" -- a synonym bag returned a different,
  // larger set for the Spanish/plural spelling of the same intent.
  m.set("codigo", { slug: "code", kind: "use" });
  m.set("videos", { slug: "video", kind: "both" });
  m.set("images", { slug: "images", kind: "use" });
  return [...m.entries()].sort((a, b) => b[0].length - a[0].length);
})();

/* One-time trial/credit/package is not a recurring free tier: label it as
   such instead of a bare "No free tier" beside "1M free tokens". */
/* Positive trial/one-time evidence only. Negated mentions ("no free
   trial", "no signup credits", "without a trial") are stripped first,
   and paid/prepaid/purchase credits never count: a service that says
   it has NO trial must not be labelled or searched as a trial. A
   "No free tier; 14-day free trial" text IS a trial offer. */
const isTrialOffer = (s) => {
  if (s.has_free_tier !== false) return false;
  if (/trial|one[-_ ]?(time|off)|package/.test(String(s.offer_type || "").toLowerCase()))
    return true;
  let t = String(s.free_tier || "").toLowerCase();
  // Strip negated offer mentions (clause-bounded, so "free trial, no
  // credit card" keeps its positive trial and "no credit card; 14-day
  // trial" keeps the trial after the semicolon).
  t = t.replace(/\b(no|not|without|never|none|n't)\b[^.;,]{0,50}?\b(trial|credits?|promo|package|one[- ]time|one[- ]off|signup|sign-up)\b/g, " ");
  t = t.replace(/\b(paid|prepaid|purchase|purchased|buy|buying)\b[^.;,]{0,30}?\b(credits?|trial)\b/g, " ");
  t = t.replace(/\bcredits?\b[^.;,]{0,20}?\b(purchase|prepaid|paid)\b/g, " ");
  return /\b(trial|one[- ]time|one[- ]off|signup credits?|sign-up credits?|welcome credits?|new[- ]user credits?|starter credits?|free credits?|trial credits?|promo|one[- ]time package|credits? package)\b/.test(t) ||
    /\b\d+[- ]day (free )?trial\b/.test(t) ||
    /\bfree starter (access|points)\b|\bstarter points\b/.test(t);
};

/* ---------- text normalization + stemming-lite (ES/EN) ---------- */
const norm = (t) => String(t ?? "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const tokenize = (t) => norm(t).split(/[^a-z0-9]+/).filter(Boolean);

function stem(w) {
  if (w.length <= 3) return w;
  let s = w;
  s = s.replace(/ces$/, "z"); // voces->voz, luces->luz (ES plural)
  s = s.replace(/(aciones|acion|amiento|amientos)$/, "");
  s = s.replace(/(ando|iendo|ados|adas|ado|ada|idos|idas|ido|ida)$/, "");
  s = s.replace(/mente$/, "");
  if (/ies$/.test(s) && s.length > 4) s = s.slice(0, -3) + "y";
  s = s.replace(/(ingly|edly|ing|ed)$/, "");
  // ES infinitives only: stripping -er turned the name Hostinger into
  // the stem "hosting", so a hosting search ranked a no-free website
  // builder first on a name-stem accident.
  if (s.length > 5) s = s.replace(/(ar|ir)$/, ""); // resumir->resum, transcribir->transcrib, estudiar->estudi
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
  arte: ["art"], art: ["art", "images"],
  video: ["video", "videos"], videos: ["video", "videos"],
  musica: ["music", "song", "songs"], music: ["music", "song", "songs"],
  cancion: ["music", "song", "songs"], canciones: ["music", "song", "songs"], song: ["music", "song"], songs: ["music", "song"],
  voz: ["voice", "speech", "tts"], voces: ["voice", "speech", "tts"], voice: ["voice", "speech"], voices: ["voice", "speech"], hablar: ["voice", "speech", "chat"], speak: ["voice", "speech"],
  audio: ["audio", "voice", "speech"],
  codigo: ["code", "coding", "programming"], code: ["code", "coding"], programar: ["code", "coding", "programming"],
  programacion: ["code", "coding", "programming"], programming: ["code", "coding"],
  desarrollar: ["code", "developer"], desarrollo: ["code", "developer", "coding"], desarrollador: ["code", "developer"],
  desarrolladores: ["code", "developer"], developer: ["code", "developer"], developers: ["code", "developer"],
  escribir: ["write", "writing", "text"], write: ["write", "writing"], writing: ["write", "writing"],
  redactar: ["write", "writing"], texto: ["write", "text", "writing"], text: ["text", "write"],
  ensayo: ["essay", "essays", "academic writing", "ai-writing", "ai-education"], ensayos: ["essay", "essays", "academic writing", "ai-writing", "ai-education"], essay: ["essay", "essays", "academic writing", "ai-writing", "ai-education"], essays: ["essay", "essays", "academic writing", "ai-writing", "ai-education"],
  escritura: ["write", "writing"], redaccion: ["write", "writing"], textos: ["write", "text", "writing"],
  chat: ["chat", "chatbot", "assistant"], conversar: ["chat", "assistant"], chatbot: ["chatbot", "ai-support", "chat", "support"], chatbots: ["chatbot", "ai-support", "chat"],
  asistente: ["assistant"], assistant: ["assistant", "chat"],
  investigar: ["research", "search"], investigacion: ["research"], investigaciones: ["research"],
  research: ["research"], buscar: ["search"], busqueda: ["search", "research"], search: ["search", "research"],
  estudiar: ["study", "education", "learning", "tutor"], study: ["study", "education", "learning"],
  aprender: ["study", "learning", "education"], learn: ["study", "learning", "education"], learning: ["study", "learning"],
  escuela: ["study", "education"], colegio: ["study", "education"], universidad: ["study", "education", "research"],
  ingles: ["language learning", "english"], english: ["language learning", "english"],
  idioma: ["language", "translation"], idiomas: ["language", "translation"],
  language: ["language", "translation"], languages: ["language", "translation"],
  traducir: ["translate", "translation", "translator"], translate: ["translate", "translation"],
  traduccion: ["translation", "translate"], translation: ["translation", "translate"],
  diseno: ["design"], design: ["design"], disenador: ["design"],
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
  datos: ["data", "database"], data: ["data", "database"],
  database: ["database", "postgres", "sql"], bases: ["database"], sql: ["database", "sql", "postgres"],
  alojar: ["hosting", "deploy"], hosting: ["hosting", "deploy"], desplegar: ["hosting", "deploy", "deployment"],
  deploy: ["hosting", "deploy", "deployment"],
  web: ["website builder", "website", "web builder"], website: ["website builder", "website", "web builder"],
  websites: ["website builder", "website", "web builder"],
  pagina: ["website builder", "website", "web builder"], sitio: ["website builder", "website", "web builder"],
  paginas: ["website builder", "website", "web builder"], sitios: ["website builder", "website", "web builder"],
  // No UI-language field exists in the dataset: Spanish queries map
  // to language/translation tools, never a confirmed Spanish UI.
  espanol: ["translation", "language learning", "spanish"],
  spanish: ["translation", "language learning", "spanish"],
  registrarse: ["no signup", "sin registro", "no registration"],
  autohospedado: ["self hosted", "open source", "codigo abierto"],
  autohospedar: ["self hosted", "open source", "codigo abierto"],
  autoalojado: ["self hosted", "open source", "codigo abierto"],
  correo: ["email", "mail"], email: ["email", "mail"], mail: ["email", "mail"],
  mensajes: ["messaging", "chat"], messages: ["messaging", "chat"],
  salud: ["health", "medical"], health: ["health", "medical"],
  legal: ["legal", "law"], abogado: ["legal", "law"], lawyer: ["legal", "law"],
  finanzas: ["finance"], finance: ["finance", "payments"],
  dinero: ["finance", "payments"], pagos: ["payments", "finance"], payments: ["payments", "finance"],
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
  soporte: ["support", "ai-support", "customer support"], support: ["support", "ai-support", "customer support"],
  cliente: ["customer", "support"], clientes: ["customer", "support"],
  redes: ["social"], social: ["social"],
  ruido: ["noise cancellation", "noise", "cleanup"], noise: ["noise cancellation", "noise"],
  retrato: ["portrait", "headshot", "photo"], perfil: ["headshot", "portrait", "photo"],
  headshot: ["headshot", "headshots", "portrait"], headshots: ["headshot", "headshots", "portrait"],
  cara: ["face", "portrait", "photo"], face: ["face", "portrait"],
  doblar: ["dubbing", "voice cloning", "translation"], dubbing: ["dubbing", "lip-sync"],
  podcast: ["podcast", "podcasts"],
  ocr: ["ocr"], raspado: ["scraping", "web scraping"], scraping: ["scraping", "web scraping"],
  extraccion: ["scraping", "extraction"], incrustaciones: ["embeddings", "embedding"],
  vectores: ["embeddings", "vector"], vectorial: ["embeddings", "vector"],
  disponibilidad: ["uptime", "monitoring"], monitoreo: ["monitoring", "uptime", "observability"],
  monitorizacion: ["monitoring", "uptime"], creditos: ["credits", "credit"], credito: ["credits", "credit"],
  credits: ["credits", "credit"], indefinidamente: ["never expires", "permanent"],
  indefinitely: ["never expires", "permanent"], permanente: ["never expires", "permanent"],
  permanent: ["never expires", "permanent"], clausurado: ["closed", "shut down"],
  clausurada: ["closed", "shut down"], cerro: ["closed", "shut down"],
  cerraron: ["closed", "shut down"],
  mapas: ["maps", "map"], maps: ["maps", "map"], map: ["maps", "map"],
  autenticacion: ["auth", "authentication"], auth: ["auth", "authentication"],
  almacenamiento: ["storage"], storage: ["storage"],
  analitica: ["analytics"], analytics: ["analytics"],
  alojamiento: ["hosting", "deploy"], hospedaje: ["hosting"],
  ilimitado: ["unlimited"], ilimitada: ["unlimited"], ilimitados: ["unlimited"],
  unlimited: ["unlimited"],
  prueba: ["trial"], pruebas: ["testing"], testing: ["testing"], test: ["testing"], tests: ["testing"], trial: ["trial"],
  watermark: ["watermark", "no watermark"],
  cerrado: ["closed"], cerrada: ["closed"], cerrados: ["closed"],
  cierre: ["closed", "winding down"], closed: ["closed"],
  nube: ["cloud"], cloud: ["cloud"],
  educacion: ["education", "study", "learning"], productividad: ["productivity"],
  inmobiliaria: ["real-estate", "real estate"], ventas: ["ecommerce", "sales"],
  observabilidad: ["observability", "monitoring"], formularios: ["forms", "form"],
  formulario: ["forms", "form"], colas: ["queues", "queue"], cola: ["queues", "queue"],
  seguridad: ["security"], calendario: ["scheduling", "calendar"],
  inversion: ["finance", "investing", "stocks"], inversiones: ["finance", "investing", "stocks"],
  invertir: ["finance", "investing"], sms: ["sms"],
  ventas_online: ["ecommerce"],
  citas: ["scheduling", "calendar", "booking"], cita: ["scheduling", "calendar"],
  secretos: ["secrets"], secreto: ["secrets"], errores: ["error-tracking", "errors"],
  comercio: ["ecommerce"], electronico: ["ecommerce"],
  infraestructura: ["ai-infra", "infrastructure"], edicion: ["ai-image-editing", "editing"],
  seguimiento: ["monitoring", "tracking"], horarios: ["scheduling"],
  agentes_ia: ["ai-agents"],
};

/* Stem-keyed synonym lookup: Spanish nouns/plurals (investigación,
   desarrollo, ensayos, voces) stem to the same key as the verb/singular
   already in SYN, instead of matching nothing. */
const SYN_STEM = {};
for (const [k, v] of Object.entries(SYN)) {
  const sk = stem(k);
  if (!SYN_STEM[sk]) SYN_STEM[sk] = v;
}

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
  { re: /\b(crear|hacer|generar|create|make|generate) (videos|video|clips)\b|\bvideo (generator|generation)\b|\bgenerador de videos\b/,
    alts: ["ai-video", "video generator", "video", "videos"] },
  { re: /\bgenerador de imagenes\b|\bcrear imagenes con ia\b/,
    alts: ["image generator", "images", "image", "photo", "art"] },
  { re: /\b(raspado|extraccion) (web|de datos|de paginas)\b|\bweb scraping\b|\bscraper\b/,
    alts: ["scraping", "web scraping", "scraper"] },
  { re: /\b(monitorizacion|monitoreo) de (disponibilidad|uptime)\b|\btiempo de actividad\b|\buptime monitoring\b/,
    alts: ["uptime", "uptime monitoring", "monitoring"] },
  { re: /\b(base|bases) de datos\b|\bdatabase\b/, alts: ["database", "postgres", "sql"] },
  { re: /\bmarca de agua\b|\bwatermark(ed|s)?\b/, alts: ["no watermark", "watermark", "watermarked"] },
  { re: /\bsin anuncios\b|\bno ads\b|\bad free\b/, alts: ["no ads", "ads", "advertising"] },
  { re: /\buso comercial\b|\bcommercial use\b/, alts: ["commercial use", "commercial"] },
  { re: /\bbase de datos\b/, alts: ["database", "postgres", "sql"] },
  { re: /\binteligencia artificial\b|\bartificial intelligence\b/, alts: ["ai", "llm", "chat"] },
  { re: /\bredes sociales\b|\bsocial media\b/, alts: ["social media", "social"] },
  { re: /\b(atencion|soporte) (al|de) cliente\b|\bcustomer (support|service)\b/, alts: ["ai-support", "customer support"] },
  { re: /\bbuscar en (internet|la web)\b|\bweb search\b/, alts: ["search", "research"] },
  { re: /\b(quitar|eliminar) (el )?ruido\b|\bnoise (cancellation|removal)\b/, alts: ["noise cancellation", "noise", "cleanup"] },
  { re: /\bseparar (voces|instrumentos|pistas)\b|\bstem separation\b|\bvocal removal\b/,
    alts: ["stem separation", "vocal removal", "stems"] },
  { re: /\b(mejorar|enhance|upscale) (una |la |a )?(foto|imagen|photo|image)\b|\bphoto (enhancer|upscaler)\b/,
    alts: ["enhancer", "upscaler", "enhance", "restoration", "photo editor"] },
  { re: /\bfoto (de )?perfil\b|\bfotos (de )?perfil\b|\bheadshots?\b|\bprofile (photo|picture)\b/, alts: ["headshot", "headshots", "portrait"] },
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
    alts: ["ai writing", "email writing", "writing"] },
];

const STOP = new Set(("crear crea hacer haz generar genera disenar disena make create generate para con de del la el los las una uno unos unas que como quiero necesito buscar busca busco " +
  "the for with and herramienta herramientas tool tools servicio servicios service services such gratis gratuito gratuita free sin no online barato barata cheap economico economica " +
  "mejor mejores best top cual cuales donde puedo usar use using get find dame muestrame un al en y o e es se su mi mis tu tus sus lo le por sobre entre hasta desde cuando quien esto eso an of to in on at by is are i me my you it this that what which how can do does or from into about " +
  "please favor gracias thanks thing things stuff algo alguna alguno algunos algunas hay existe existen tiene tienen ofrece ofrecen muy mas menos tambien really very just solo solamente " +
  "neutral encuentra encontrar show muestra lista listado directory directorio catalogo todo toda todos todas any cualquier vs versus pero ni que quiero but neither nor realmente totalmente completamente completely totally fully libre" ).split(" "));
/* Generic tokens may narrow an AND search but must never, on their own,
   rescue a zero-result query into "closest matches" (zzzqqq-no-such-service
   must return 0, not every service mentioning a generic word). */
const GENERIC = new Set(["app", "apps", "aplicacion", "aplicaciones", "ai", "ia",
  "platform", "plataforma", "plataformas", "software", "programa", "programas"]);
const CREATION = /\b(crear|hacer|generar|disenar|diseno|create|make|generate|design|build|construir)\b/;

/* Negation/decision intents are hard filters on CONFIRMED dataset values,
   never text matches: "no entrenan" must not return services that train.
   [pattern, field, required value]; field null = the no-card filter.
   Unknown values are hidden and counted in the UI note (see render). */
const INTENT_FILTERS = [
  // "con o sin X" / "sin o con X" / "with or without X" / "without
  // or with X" rewritten to a neutral marker in parseQueryCore
  // (cycle29): NO filter, and the noun never becomes positive.
  [/\bneutral (tarjeta(?: de credito)?|credit cards?|cards?|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|signup|sign up|registration|cuenta|account|vencimiento|caducidad|expiry|expiration|cerrado|cerrada|closed)\b/, "neutral", true],
  // Neutral postposed/preposed: "tarjeta no importa", "no importa la
  // tarjeta", "card does not matter" apply NO filter (never no-card).
  [/\b(tarjeta( de credito)?|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits) no (me )?importa\b/, "neutral", true],
  [/\bno (me )?importa (la |el |los |las )?(tarjeta( de credito)?|credit card|card|anuncios|publicidad|ads|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b/, "neutral", true],
  [/\b(credit card|card|ads|advertising|watermark|commercial use|training|credits) (does ?n['’]?t|does not|do not) matter\b/, "neutral", true],
  [/\b(tarjeta|anuncios|publicidad|marca de agua|uso comercial|entrenamiento|creditos) (me )?da igual\b/, "neutral", true],
  // Postposed "tarjeta no quiero" = I do not want a card (never the
  // bare-tarjeta card-required filter). Same for other decision nouns.
  [/\b(tarjeta( de credito)?|credit card|card) no (quiero|necesito|busco)\b/, null, null],
  [/\b(anuncios|publicidad|ads|advertising) no (quiero|necesito|busco)\b/, "ads_free_tier", false],
  [/\b(marca de agua|watermark) no (quiero|necesito|busco)\b/, "watermark_free", false],
  [/\b(creditos|credits) no (quiero|necesito|busco)\b/, "noCredits", true],
  // Decision-unknown is a hard null filter on that field, not a text
  // search and not commercial=true + card unknown.
  [/\b(uso comercial|commercial use|comercial|commercial) (desconocid\w+|unknown|no consta|not stated)\b/, "commercial_use_free", null],
  [/\b(entrenamiento|training|entrena con datos) (desconocid\w+|unknown|no consta|not stated)\b/, "trains_on_data_free", null],
  [/\b(anuncios|publicidad|ads|advertising) (desconocid\w+|unknown|no consta|not stated)\b/, "ads_free_tier", null],
  [/\b(marca de agua|watermark) (desconocid\w+|unknown|no consta|not stated)\b/, "watermark_free", null],
  // Postposed negation (ES/EN word order people actually type):
  // "tarjeta no", "anuncios no", "marca de agua no", "uso comercial
  // no", "card no" mean the same hard negation as "sin tarjeta".
  [/\b(tarjeta( de credito)?|credit card|card) no\b(?!\s+(quiero|necesito|busco|me importa|tiene|hay|es|son|tarjeta|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b)/, null, null],
  [/\b(anuncios|publicidad|ads|advertising) no\b(?!\s+(quiero|necesito|busco|me importa|tiene|hay|es|son|tarjeta|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b)/, "ads_free_tier", false],
  [/\b(marca de agua|watermark) no\b(?!\s+(quiero|necesito|busco|me importa|tiene|hay|es|son|tarjeta|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b)/, "watermark_free", false],
  [/\b(uso comercial|commercial use|comercial|commercial) no\b(?!\s+(quiero|necesito|busco|me importa|tiene|hay|es|son|tarjeta|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b)/, "commercial_use_free", false],
  [/\b(entrenamiento|training) no\b(?!\s+(quiero|necesito|busco|me importa|tiene|hay|es|son|tarjeta|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b)/, "trains_on_data_free", false],
  [/\b(creditos|credits) no\b(?!\s+(quiero|necesito|busco|me importa|tiene|hay|es|son|tarjeta|credit card|card|anuncios|publicidad|ads|advertising|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)\b)/, "noCredits", true],
  // "con o sin X" / "no me importa X" / "me da igual X" / "with or
  // without X" is NEUTRAL: consume the phrase, apply no filter at all
  // (the bare noun must not become a positive requirement).
  [/\b(con o sin|with or without|no me importa( la| el| los| las)?|me da igual( la| el| los| las)?|da igual( la| el)?|i don['’]?t care( about)?( the)?|either way)\s+(tarjeta( de credito)?|credit card|card|anuncios|publicidad|ads|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits)?\b/, "neutral", true],
  // Negations before the positive phrases they contain ("sin uso
  // comercial" must not become commercial_use_free=true, "card not
  // required" must not become card_required=true).
  [/\b(sin uso comercial|uso no comercial|no comercial|sin fines comerciales|non[- ]?commercial|not for commercial use|no commercial use|no commercial|sin commercial|not commercial|commercial( use)? not (allowed|permitted)|uso comercial no (permitido|autorizado)|comercial no permitido)\b/, "commercial_use_free", false],
  [/\b(card not required|no card required|credit card not required|tarjeta no requerida|no requiere tarjeta|sin tarjeta requerida)\b/, null, null],
  [/\b(sin marca de agua|sin watermark|no watermark|without( a)? watermark|watermark[- ]free)\b/, "watermark_free", false],
  [/\b(sin anuncios|sin publicidad|sin ads|no ads|without ads|without advertising|without advertisements|without adverts|no advertisements|no adverts|ad[- ]free)\b/, "ads_free_tier", false],
  [/\b(no entren\w+|sin entrenar|sin entrenamiento|que no entren\w+|sin que entren\w+|no (usa|usen|utiliza|utilicen) (mis|tus|sus|los) datos( para entrenar)?|does ?n['’]?t train|doesnt train|does not train|do not train|never trains?|not train|no training|sin training|without training|no train)( con (mis|tus|sus|los )?datos| on (my|your) data| (my|your) data)?\b/, "trains_on_data_free", false],
  // "no quiero/necesito/busco X", "nada de X", "evitar X" are the same
  // hard negation as "sin X" for decision nouns: "no quiero tarjeta"
  // must never become the bare-tarjeta card-required filter below.
  [/\b(no quiero|no necesito|no busco|nada de|evitar|quiero evitar)\s+(una?\s+)?(tarjeta( de credito)?|credit card|card)\b/, null, null],
  [/\b(no quiero|no necesito|no busco|nada de|evitar|sin|no|without)\s+(anuncios|publicidad|ads|advertising)\b/, "ads_free_tier", false],
  [/\b(no quiero|no necesito|no busco|nada de|evitar|sin)\s+(marca( de agua)?|watermark)\b/, "watermark_free", false],
  [/\b(no quiero|no necesito|no busco|nada de|evitar|sin|no)\s+(creditos|credits|credito)\b/, "noCredits", true],
  // Positive "con/with X" is the opposite intent, never a text match
  // for "no X": con marca de agua -> watermark_free=true, etc.
  [/\b(con marca de agua|con watermark|with( a)? watermark|watermarked exports?)\b/, "watermark_free", true],
  [/\b(con anuncios|con publicidad|with ads|ads on( the)? free tier)\b/, "ads_free_tier", true],
  [/\b(entrena(n)? con (mis|tus|sus|los )?datos|trains on (my|your) data|training on (my|your) data)\b/, "trains_on_data_free", true],
  [/\b(con entrenamiento|que entren\w+|entren\w+ con (mis|tus|sus|los )?datos|usa(n)? (mis|tus|sus|los) datos para entrenar|trains on data|training on data|train on data|with training)\b/, "trains_on_data_free", true],
  // Bare decision nouns ask who HAS the thing (confirmed value only),
  // never a text search that matches every unknown-labelled service.
  [/\b(anuncios|publicidad|ads|advertising)\b/, "ads_free_tier", true],
  [/\b(marca de agua|watermark)\b/, "watermark_free", true],
  [/\b(entrenamiento|training)\b/, "trains_on_data_free", true],
  [/\b(uso comercial( permitido)?|commercial use( allowed)?|comercial|commercial)\b/, "commercial_use_free", true],
  [/\b(card unknown|card requirement (unknown|not stated)|tarjeta desconocida|requisito de tarjeta (desconocido|no consta))\b/, "card_required", null],
  [/\b(without( a| an| any)?( credit)? cards?|no( credit)? cards?( required| needed)?|sin( credit)? card|sin( necesidad de)? tarjeta( de credito)?)\b/, null, null],
  [/\b((credit )?card (required|needed)|requiere( una)? tarjeta|tarjeta (requerida|necesaria|de credito requerida))\b/, "card_required", true],
  // Bare "credit card" / "tarjeta de credito" asks who requires one;
  // it is never a search for credits (negated forms consumed above).
  [/\b(credit card|tarjeta de credito)\b/, "card_required", true],
  [/\b(never expires?|expires never|does not expire|do not expire|no expiry|without expiry|without expiration|sin vencimiento|sin caducidad|que no (caduque|venza|expire)|no (vence|caduca|expira|caduque|venza)|nunca (vence|caduca|expira)|permanente|permanent( free)?( tier)?|indefinidamente|indefinitely|para siempre|forever)\b/, "noExpire", true],
  // Opposite expiry intent: a stated, finite expiry (never-expiring
  // and unknown-expiry both excluded, unknown counted).
  [/\b(con vencimiento|con caducidad|con expiry|con expiration|que (caduque|venza|expire)|with expiry|with expiration|expires soon|expiring)\b/, "hasExpire", true],
  [/\b(con creditos|con credits|with credits)\b/, "creditOnly", true],
  [/\b(con cards?|with cards?)\b/, "card_required", true],
];
const INTENT_LABELS = {
  card_required: "card required",
  watermark_free: "watermark on free tier",
  ads_free_tier: "ads on free tier",
  trains_on_data_free: "trains on free-tier data",
  commercial_use_free: "commercial use on free tier",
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
  [/\bmake\.com\b/g, "make"],
  [/\beleven labs\b/g, "elevenlabs"],
  [/\bx\.ai\b/g, "grok"],
  [/\bmid journey\b/g, "midjourney"],
  [/\brunwayml\b/g, "runway"],
  [/\bchat gpt\b/g, "chatgpt"],
  [/\bopen ai\b/g, "openai"],
];
function parseQueryCore(q) {
  let raw = norm(q || "").trim();
  for (const [re, to] of ALIAS_REWRITE) raw = raw.replace(re, to);
  // "-free" compounds are negations, not a free-tier request:
  // ads-free / credit-card-free must not invert into ads/card services
  // (the word "free" inside them never sets freeOnly).
  // Noun-phrase variants people type inside negations: the adjective
  // is part of the decision noun, never a separate text group that
  // zeroes the search ("sin anuncios publicitarios", "sin tarjeta
  // bancaria", "without training data", "sin uso comercial permitido").
  // Cycle29 verbal/plural/quantifier/postposed/neutral forms. All
  // rewrite to the canonical sin/con forms BEFORE connector
  // propagation and union detection, so "no tiene anuncios ni
  // tarjeta", "cero anuncios o tarjeta" and "con o sin registro"
  // can never invert into the positive noun or a union.
  const N29 = "(tarjeta(?: de credito)?|credit cards?|cards?|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|registrarse|signup|sign up|registration|cuenta|account|vencimiento|caducidad|expiry|expiration|cerrado|cerrada|closed)";
  const A29 = "(?:una? |un |la |el |los |las |a |an |the |any )?";
  raw = raw.replace(/\b(no|sin|not|without|never) (requiriendo|exigiendo|solicitando|pidiendo|mostrando|poniendo|incluyendo|requiring|asking for|needing|showing|displaying|containing|offering|training on (my |your )?data|entrenando( con (mis|tus|sus|los )?datos)?|caducando|expirando|venciendo|expiring|siendo|ser|dar|usando (mis|tus|sus|los) datos( para entrenar)?|usar (mis|tus|sus|los) datos)\b/g,
             (m,neg,verb)=>/entren|train|usando|usar/.test(verb)?"sin entrenamiento":/caduc|expir|venc/.test(verb)?"sin vencimiento":/siendo|ser/.test(verb)?"sin":"sin")
           .replace(/\b(tarjeta innecesaria|card unnecessary|sin login|anuncios cero|ads none|vencimiento ninguno|expiry none)\b/g,
             m=>/tarjeta|card|login/.test(m)?(/login/.test(m)?"sin registro":"sin tarjeta"):/anuncios|ads/.test(m)?"sin anuncios":"sin vencimiento")
           .replace(/\bsin (a|an|una|un) (card|tarjeta|anuncios|ads)\b/g, "sin $2")
           .replace(/\bno entrena\b/g, "sin entrenamiento")
           .replace(/\b(expiry|expiration|expiracion|caducidad|caducidades)\b/g, "vencimiento")
           .replace(/\b(expiry|expiration) date\b/g, "vencimiento")
           .replace(/\bfecha de expiracion\b/g, "fecha de vencimiento");
  raw = raw
    // Plurals of decision nouns (bare "tarjetas" stays flashcards:
    // only decision contexts and "tarjetas de credito" rewrite).
    .replace(/\btarjetas de credito\b/g, "tarjeta de credito")
    .replace(/\bmarcas de agua\b/g, "marca de agua")
    .replace(/\busos comerciales\b/g, "uso comercial")
    .replace(/\bentrenamientos\b/g, "entrenamiento")
    .replace(/\bpruebas gratuitas\b/g, "prueba gratuita")
    .replace(/\bwatermarks\b/g, "watermark")
    .replace(/\bsignups\b/g, "signup")
    .replace(/\bregistrations\b/g, "registration")
    .replace(/\bexpiries\b/g, "expiry")
    .replace(/\b(nunca|no|que no) (caducan|expiran|vencen|caduquen|expiren|venzan|caduca|expira|vence)\b/g, "sin vencimiento")
    .replace(/\b(que )?(caducan|expiran|vencen|caduca|expira|vence|caducando|por vencer|por caducar)\b/g, "con vencimiento")
    .replace(/\b(not expiring|no expiration)\b/g, "sin vencimiento")
    .replace(/\bsin (caducar|vencer|expirar)\b/g, "sin vencimiento")
    .replace(/\bexpiring soon\b/g, "con vencimiento")
    .replace(/^vencimientos$/, "con vencimiento")
    .replace(/^(caducidad|expiration|expirations|expiry)$/, "con vencimiento")
    .replace(/\bsin expiry\b/g, "sin vencimiento")
    .replace(/^vencimiento$/, "con vencimiento")
    .replace(/(^|,\s*| y | and )vencimiento(?=\s*(,| y | and |$))/g, "$1con vencimiento")
    .replace(/\btrials\b/g, "trial")
    .replace(new RegExp("\\b(sin|con|no|quiero|necesito|busco|evita|evitar|cero|nunca|without|with|zero|never|avoid)\\s+" + A29 + "(tarjetas|registros|vencimientos|caducidades|pruebas|publicidades|cuentas)\\b", "g"),
      (m, neg, noun) => neg + " " + ({tarjetas:"tarjeta",registros:"registro",vencimientos:"vencimiento",caducidades:"caducidad",pruebas:"prueba",publicidades:"publicidad",cuentas:"cuenta"})[noun])
    .replace(/\b(tarjetas|registros|vencimientos|pruebas) (no|si|yes)\b/g,
      (m, noun, tail) => ({tarjetas:"tarjeta",registros:"registro",vencimientos:"vencimiento",pruebas:"prueba"})[noun] + " " + tail)
    // "con X o sin X" / "X o sin X" / "with X or without X": same
    // noun both sides = neutral, never a union excluding unknowns.
    .replace(new RegExp("\\b(?:con|with)?\\s*" + A29 + N29 + "\\s+(?:o|or)\\s+(?:sin|without)\\s+" + A29 + N29 + "\\b", "g"),
      (m,a,b)=>{const canon=x=>x.replace(/s$/,''); return canon(a)===canon(b)?"neutral "+a:m;})
    .replace(new RegExp("\\b(?:sin|without)\\s+" + A29 + N29 + "\\s+(?:o|or)\\s+(?:con|with)\\s+" + A29 + N29 + "\\b", "g"),
      (m,a,b)=>{const canon=x=>x.replace(/s$/,''); return canon(a)===canon(b)?"neutral "+a:m;})
    // Neutral + list: "con o sin tarjeta ni anuncios" = neutral card,
    // no ads (ni/y propagates sin); "o tarjeta" after neutral is not
    // a positive union side.
    .replace(new RegExp("\\b(con o sin|sin o con|with or without|without or with)\\s+" + A29 + N29 + "\\s+(ni|y|and)\\s+" + A29 + N29 + "\\b", "g"), "neutral $2 sin $4")
    .replace(new RegExp("\\b(con o sin|sin o con|with or without|without or with)\\s+" + A29 + N29 + "\\s+(o|or)\\s+" + A29 + N29 + "\\b", "g"), "neutral $2 neutral $4")
    .replace(new RegExp("\\b(con/sin|sin/con)\\s+" + A29 + N29 + "\\b", "g"), "neutral $2")
    .replace(new RegExp("\\b" + N29 + "\\s+(con o sin|with or without)\\b", "g"), "neutral $1")
    // Neutral both-ways, every decision noun, both orders/languages.
    .replace(new RegExp("\\b(con o sin|sin o con|with or without|without or with)\\s+" + A29 + N29 + "\\b", "g"), "neutral $2")
    .replace(/\b(con o sin|sin o con|with or without|without or with)\b/g, "neutral")
    // Double negation: "no es sin anuncios" / "isn't ad-free" HAS ads.
    .replace(new RegExp("\\b(no es|no son|isn['’]?t|is not|aren['’]?t|are not)\\s+sin\\s+" + A29 + N29 + "\\b", "g"), "con $2")
    .replace(/\b(no es|isn['’]?t|is not) (ads?[- ]free)\b/g, "con anuncios")
    .replace(/\b(no es|isn['’]?t|is not) ((credit[- ]card|card)[- ]free)\b/g, "con tarjeta")
    .replace(/\b(no es|isn['’]?t|is not) (watermark[- ]free)\b/g, "con marca de agua")
    .replace(/\b(no es|isn['’]?t|is not) (training[- ]free)\b/g, "con entrenamiento")
    // "no es una prueba gratuita" is no-trial, never trialOnly;
    // "no es cerrado/comercial" negates that adjective.
    .replace(/\b(no es|no son|isn['’]?t|is not|aren['’]?t|are not) (una? |a |an )?(prueba gratuita|prueba|trial)\b/g, "sin prueba")
    .replace(/\b(no es|no esta|no son|no estan|isn['’]?t|is not|aren['’]?t|are not) (cerrado|cerrada|cerrados|cerradas|closed)\b/g, "sin cerrado")
    .replace(/\b(no es|isn['’]?t|is not) (comercial|commercial)\b/g, "sin uso comercial")
    // Verbal negation ES: no tiene/pide/hace falta/requiere/exige X.
    .replace(new RegExp("\\b(no|nunca|jamas)\\s+(tiene|tienen|tenga|tengan|hay|pide|piden|pida|pidan|requiere|requieren|exige|exigen|necesita|necesitan|incluye|incluyen|muestra|muestran|pone|ponen|usa|usan|solicita|solicitan|permite|permiten|acepta|aceptan|ofrece|ofrecen|trae|traen|lleva|llevan|contiene|contienen|presenta|presentan|te pide|te solicita)\\s+" + A29 + N29 + "\\b", "g"), "sin $3")
    .replace(new RegExp("\\b(no hace falta|no es necesario|no es necesaria|no necesitas|no necesito|sin necesidad de|sin que (?:pida|tenga|requiera|exija)|que no (?:tenga|pida|requiera|exija))\\s+" + A29 + N29 + "\\b", "g"), "sin $2")
    .replace(/\bno hace falta (registrarse|registro)\b/g, "sin registro")
    // Verbal negation EN: isn't/doesn't (have/require/need) X.
    .replace(new RegExp("\\b(doesn['’]?t|does not|don['’]?t|do not|isn['’]?t|is not|aren['’]?t|are not|has no|have no|never)\\s+(?:have |require |need |include |show |use |ask for |allow |accept |offer |display |contain |feature |bring |carry |present |run )?" + A29 + N29 + "\\b", "g"), "sin $2")
    .replace(/\b(doesn['’]?t|does not|don['’]?t|do not|never) train( on (my |your )?data)?\b/g, "sin entrenamiento")
    .replace(new RegExp("\\bnever\\s+(?:has|have|requires|needs|includes|shows|offers|displays|contains|features|brings|carries|presents|runs|allows|accepts)\\s+" + A29 + N29 + "\\b", "g"), "sin $1")
    // Quantifiers: cero/0/nunca/evita/zero/never/avoid X = sin X.
    .replace(new RegExp("\\b(cero|0|nunca|jamas|evita|evitar|evitando|evito|quiero evitar|zero|never|avoid|avoiding)\\s+" + A29 + N29 + "\\b", "g"), "sin $2")
    .replace(/\b(cero|zero) (coste|costo|cost|charge)\b/g, "gratis")
    // Positive verbal requirement: hace falta / pide / exige X.
    .replace(new RegExp("\\b(hace falta|es necesario|es necesaria|se requiere|requiere|requieren|pide|piden|exige|exigen|solicita|solicitan|permite|permiten|acepta|aceptan|muestra|muestran|incluye|incluyen|pone|ponen|ofrece|ofrecen|necesita|necesitan|usa|usan|trae|traen|lleva|llevan|contiene|contienen|presenta|presentan|tiene|tienen|hay)\\s+" + A29 + N29 + "\\b", "g"), "con $2")
    .replace(new RegExp("\\b(requires?|needs?|shows?|allows?|accepts?|asks for|has|have|includes?|displays?|contains?|offers?|brings?|carr(?:y|ies)|presents?|features?|runs?|uses?)\\s+" + A29 + N29 + "\\b", "g"), "con $2")
    .replace(/\b(si|yes) con\b/g, "con")
    .replace(/\bnever asks for\b/g, "sin")
    .replace(/\bno te (pide|solicita|requiere)\b/g, "sin")
    // Expiry positive forms, never inverted to no-expire.
    .replace(/\b(sin|no tiene|no hay) fecha de (vencimiento|caducidad)\b/g, "sin vencimiento")
    .replace(/\bcon fecha de (vencimiento|caducidad)\b/g, "con vencimiento")
    .replace(/\bfecha de (vencimiento|caducidad)\b/g, "con vencimiento")
    .replace(/\b(caduca|expira|vence) (si|yes)\b/g, "con vencimiento")
    .replace(/\b(si|yes) (caduca|expira|vence)\b/g, "con vencimiento")
    .replace(/\bque (caduca|expira|vence)\b/g, "con vencimiento")
    .replace(/\bdoesn['’]?t expire\b/g, "never expires")
    .replace(/\bdoesnt expire\b/g, "never expires")
    .replace(/\b(entrena|entrenan) (si|yes)\b/g, "con entrenamiento")
    .replace(/\b(si|yes) (entrena|entrenan)\b/g, "con entrenamiento")
    // Singular anuncio, registro/cuenta postposed no, tarjeta obligatoria
    .replace(/\bcon anuncio\b/g, "con anuncios")
    .replace(/\banuncio (si|yes)\b/g, "con anuncios")
    .replace(/\b(registro|cuenta|account|signup) no\b/g, "sin registro")
    .replace(/\btarjeta (no requerida|no necesaria)\b/g, "sin tarjeta")
    .replace(/\btarjeta (obligatoria|requerida|necesaria)\b/g, "con tarjeta")
    .replace(/\bapto para uso comercial\b/g, "uso comercial")
    .replace(/\bsin periodo de prueba\b/g, "sin prueba")
    .replace(/\bsin periodo\b/g, "sin prueba")
    // not a trial inversion
    .replace(/\b(not a|not an|no es una?) (trial|prueba)\b/g, "sin prueba")
    // Postposed si/yes: "anuncios si" / "ads yes" = con anuncios;
    // "gratis si" / "free yes" is just gratis/free.
    .replace(new RegExp("\\b" + N29 + "\\s+(si|yes)\\b", "g"), "con $1")
    .replace(/\b(gratis|gratuito|gratuita|free) (si|yes)\b/g, "$1")
    // General EN plurals of decision nouns (tarjetas/pruebas keep
    // their flashcard/testing meaning outside decision contexts).
    .replace(/\bcredit cards\b/g, "credit card")
    .replace(/\baccounts\b/g, "account")
    .replace(/\bexpirations\b/g, "expiration")
    .replace(/\badvertisements\b/g, "advertising")
    .replace(/\badverts\b/g, "ads")
    // Postposed no quiero / not needed for every decision noun.
    .replace(new RegExp("\\b" + N29 + "\\s+no (quiero|necesito|busco)\\b", "g"), "sin $1")
    .replace(new RegExp("\\b" + N29 + "\\s+not (needed|required|wanted)\\b", "g"), "sin $1")
    // Anteposed si/yes and "pero si X": consume, intent is con X.
    .replace(new RegExp("\\b(?:pero |but )?(?:si|yes)\\s+" + A29 + N29 + "\\b", "g"), "con $1");
  raw = raw.replace(/\bpdfs\b/g, "pdf").replace(/\baud\b/g,"audio")
           .replace(/\baudios\b/g, "audio").replace(/\bfondos\b/g, "fondo")
           .replace(/\banuncios publicitarios\b/g, "anuncios")
           .replace(/\btarjeta (bancaria|de debito|de pago)\b/g, "tarjeta")
           .replace(/\b(entrenamiento con datos|training data|data training)\b/g, "entrenamiento")
           .replace(/\b(uso comercial|commercial use|commercial usage) (permitido|autorizado|allowed|permitted)\b/g, "$1")
           .replace(/\bcommercial usage\b/g, "commercial use");
  raw = raw.replace(/\b(ads|ad)[- ]free\b/g, "sin anuncios")
           .replace(/\b(credit[- ]card|card)[- ]free\b/g, "sin tarjeta")
           .replace(/\bwatermark[- ]free\b/g, "sin marca de agua")
           // training-free negates training; it is not a free-tier
           // request plus a bare positive "training" noun.
           .replace(/\btraining[- ]free\b/g, "sin entrenamiento")
           // signup-free / registro libre = no signup, never freeOnly
           // plus a "signup" text group.
           .replace(/\b(sign[- ]?up|registration|account)[- ]free\b/g, "sin registro")
           .replace(/\bexpiry[- ]free\b/g, "sin vencimiento")
           .replace(/\bregistro libre\b/g, "sin registro")
           // "free of/from charge/cost", "sin coste" = free, full stop.
           .replace(/\bfree (of|from) (charge|cost)\b/g, "gratis")
           .replace(/\b(cost|charge)[- ]free\b/g, "gratis")
           .replace(/\b(sin|libre de) (coste|costo)\b/g, "gratis")
           // "libre de anuncios/tarjeta/..." = free OF that thing.
           .replace(/\blibre de (una? |un |la |el |los |las )?(tarjeta( de credito)?|credit card|card|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|registrarse|signup|sign up|registration|cuenta|account|vencimiento|caducidad|expiry|expiration|cerrado|cerrada|closed)\b/g, "sin $2")
           // "free of/from ads/card/training/..." is the same negation
           // in English; it must never invert into the positive noun
           // ("free of ads" returned services WITH ads).
           .replace(/\bfree (of|from) (a |an |any |the )?(tarjeta( de credito)?|credit cards?|cards?|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|signup|sign up|registration|account|vencimiento|expiry|expiration|cerrado|closed)\b/g, "sin $3")
           // Quantifiers: "ningun anuncio", "sin ninguna tarjeta",
           // "not any ads", "without any card" negate the noun.
           .replace(/\b(sin |no )?(ningun|ninguna|ninguno) (anuncio|anuncios|tarjeta|marca de agua|uso comercial|entrenamiento|creditos|prueba|registro|vencimiento|caducidad)\b/g, "sin $3")
           .replace(/\b(not|no|without|never) any (ads|advertising|advertisements|adverts|credit cards?|cards?|watermark|training|credits|trial|signup|registration|expiry)\b/g, "sin $2")
           // tampoco/either, verbal forms: "tampoco quiero anuncios",
           // "anuncios tampoco", "don't want a card either",
           // "no quiero anuncios tampoco" (trailing tampoco/either
           // after a negation is emphasis, never a text group).
           .replace(/\btampoco (quiero |necesito |busco )?(una? |un )?(tarjeta( de credito)?|anuncios|publicidad|marca de agua|uso comercial|entrenamiento|creditos|prueba|registro|vencimiento|cerrado)\b/g, "sin $3")
           .replace(/\b(tarjeta( de credito)?|anuncios|publicidad|marca de agua|uso comercial|entrenamiento|creditos|prueba|registro|vencimiento|cerrado) tampoco\b/g, "sin $1")
           .replace(/\b(i )?(do not|don't|does not|doesn't|never) (want|need) (a |an |any )?(credit cards?|cards?|ads|advertising|advertisements|watermark|training|credits|trial|signup|registration)( either)?\b/g, "sin $5")
           .replace(/\b(sin|no quiero|no necesito|no busco|no|without|not|never)\b([^.;]*?)\b(tampoco|either)\b(?!\s+way\b)/g, "$1$2")
           .replace(/\bsin anuncio\b/g, "sin anuncios")
           // Hyphen/colon right after the negator: "no-ads",
           // "sin: anuncios", "no: ads" are the plain negation.
           .replace(/\b(sin|no|without|not)\s*[-:]\s*/g, "$1 ")
           // "but" is a plain connector like "pero", never a text group
           // ("ads-free but commercial", "free but no card").
           .replace(/\bbut\b/g, " ");
  // Connector propagation: "sin tarjeta ni anuncios", "no quiero
  // anuncios ni tarjeta", "sin tarjeta o anuncios" negate BOTH nouns;
  // "pero" is a plain connector ("sin tarjeta pero con anuncios").
  // Registro/vencimiento/cerrado are decision nouns too: "sin
  // registro ni tarjeta", "sin vencimiento, tarjeta, anuncios" and
  // "no cerrado ni tarjeta" negate every noun in the list.
  const DECISION_NOUN = "(tarjeta(?: de credito)?|credit cards?|cards?|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|registrarse|signup|sign up|registration|cuenta|account|vencimiento|caducidad|expiry|expiration|cerrado|cerrada|closed|closing)";
  // Slash lists: "no watermark/ads/training" negates all three nouns,
  // never just the first (the rest read as bare positive nouns).
  raw = raw.replace(new RegExp(
    "\\b(sin|no quiero|no necesito|no busco|nada de|evitar|without|no|not)\\s+(?:a\\s+|an\\s+|una?\\s+|the\\s+)?" +
    DECISION_NOUN + "((?:\\s*/\\s*" + DECISION_NOUN + ")+)\\b", "g"),
    (m, neg, a, rest) => neg + " " + a + rest.replace(/\s*\/\s*/g, " " + neg + " "));
  // Loop: a triple list ("sin tarjeta ni anuncios ni entrenamiento")
  // needs the propagation applied again to the rewritten text.
  let negatedOrScope = false;
  for (let i = 0; i < 6; i++) {
    // Connectors: ni/nor/o/or/and/y, comma lists, Oxford ", and/y/&",
    // and the ; & + : - separators people type ("sin tarjeta;
    // anuncios; entrenamiento", "no card & ads", "sin tarjeta +
    // anuncios", "sin tarjeta: anuncios", "sin tarjeta - anuncios")
    // negate every noun in the list, never just the first. "neither
    // A nor B", a leading "ni A ni B" and "not closed nor ads" are
    // the same negation (rewritten to "sin" for both nouns).
    const next = raw.replace(new RegExp(
      "\\b(sin|no quiero|no necesito|no busco|nada de|evitar|without|no|not|neither|ni)\\s+(?:a\\s+|an\\s+|una?\\s+|the\\s+)?" +
      DECISION_NOUN + "(?:\\s*,\\s*(?:and\\s+|y\\s+|&\\s*)?|\\s*[;:&+]\\s*|\\s+-\\s+|\\s+(?:ni|nor|o|or|and|y)\\s+)(?:a\\s+|an\\s+|una?\\s+|the\\s+)?" + DECISION_NOUN + "\\b", "g"),
      (m, neg, a, b) => { const n = ["neither", "ni", "not"].includes(neg) ? "sin" : neg;
        if (/\s(o|or)\s/.test(m)) negatedOrScope = true;
        return `${n} ${a} ${n} ${b}`; });
    if (next === raw) break;
    raw = next;
  }
  // "no + Spanish noun" and the remaining without-forms are the same
  // hard negation as "sin X": "no tarjeta" must not invert into
  // card-required, "without commercial/credits/expiry" must not read
  // as the positive noun plus a "without" text group.
  raw = raw.replace(/\bno (tarjeta( de credito)?|marca de agua|uso comercial|registro|vencimiento|caducidad|cerrado|cerrada|anuncios|publicidad|entrenamiento|creditos|prueba)\b/g, "sin $1")
           .replace(/\bwithout (a |an |any |the )?(credit cards|cards)\b/g, "sin tarjeta")
           .replace(/\bwithout (advertisements|adverts)\b/g, "sin anuncios")
           .replace(/\bwithout commercial( use)?\b/g, "sin uso comercial")
           .replace(/\bwithout credits\b/g, "sin creditos")
           .replace(/\bwithout (expiry|expiration)\b/g, "sin vencimiento")
           .replace(/\bno (advertisements|adverts)\b/g, "sin anuncios")
           .replace(/\bno commercial usage\b/g, "sin uso comercial")
           .replace(/\bwithout (entrenamiento|training)\b/g, "sin entrenamiento")
           .replace(/\bwithout (marca de agua|watermark)\b/g, "sin marca de agua")
           .replace(/\bwithout (uso comercial|commercial use)\b/g, "sin uso comercial")
           .replace(/\bwithout (anuncios|publicidad|ads|advertising)\b/g, "sin anuncios")
           .replace(/\bwithout (tarjeta( de credito)?|credit card|card)\b/g, "sin tarjeta")
           .replace(/\bwithout (registro|signup|sign up|registration|cuenta|account)\b/g, "sin registro")
           .replace(/\bwithout (vencimiento|caducidad)\b/g, "sin vencimiento")
           .replace(/\bwithout (cerrado|cerrada|closed|closing)\b/g, "sin cerrado")
           .replace(/\bwithout (prueba gratuita|prueba|trial)\b/g, "sin prueba");
  raw = raw.replace(/\bpero\b/g, " ");
  const parsed = { groups: [], freeOnly: false, noFreeOnly: false, noCard: false, noExpire: false, hasExpire: false, trialOnly: false, noTrial: false, excludeClosed: false, require: {}, creation: CREATION.test(raw), raw, noMatch: false, contradiction: null, neutral: false, accessExact: null, country: "", countries: [], creditOnly: false, sortFreeFirst: false, freeApi: false, taxonomy: "", taxonomyKind: "", union: null, access: null, excludedCountries: [], openSource: false, noSignup: false, closedOnly: false, signupRequired: false, negatedOrScope, neutralNouns: [] };
  parsed.neutralNouns = [...raw.matchAll(/\bneutral (tarjeta(?: de credito)?|credit cards?|cards?|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|signup|sign up|registration|cuenta|account|vencimiento|caducidad|expiry|expiration|cerrado|cerrada|closed)\b/g)].map((m) => m[1]);
  if (parsed.neutralNouns.length || /\bneutral\b/.test(raw)) parsed.neutral = true;
  // The neutral noun itself is consumed: "con o sin prueba" must not
  // leak trialOnly, "con o sin cerrado" must not leak closedOnly.
  raw = raw.replace(/\bneutral (tarjeta(?: de credito)?|credit cards?|cards?|anuncios|publicidad|ads|advertising|advertisements|adverts|marca de agua|watermark|uso comercial|commercial use|entrenamiento|training|creditos|credits|prueba gratuita|prueba|trial|registro|signup|sign up|registration|cuenta|account|vencimiento|caducidad|expiry|expiration|cerrado|cerrada|closed)\b/g, "neutral");
  // "fotos o videos" / "images or videos" is a UNION, not an AND that
  // only services doing both survive. Decision connectors were already
  // propagated above ("sin tarjeta o anuncios"); neutral "con o sin"
  // is not a union either.
  if (!/\b(con o sin|with or without)\b/.test(raw)) {
    const parts = raw.split(/\s+(?:o|or)\s+/).map((x) => x.trim()).filter(Boolean);
    if (parts.length > 1 && parts.every((x) => x.length >= 2)) {
      parsed.union = parts;
      return parsed;
    }
  }
  if (!raw) return parsed;
  // Exact-access / country / credit / ordering phrases are filters or
  // sort intents, never bags of words: "solo app" is app-only (not
  // app+both), "disponible en Cuba" is the CU not-known-excluded
  // filter (not services mentioning Cuba), "free credits" is a
  // one-time credit offer, "gratis primero" is free-first ordering.
  const consume = (re, fn) => { if (re.test(raw)) { fn(); raw = raw.replace(new RegExp(re.source, "g"), " ").replace(/\s+/g, " ").trim(); } };
  // Two different exact accesses in one query ("solo api solo app")
  // contradict; the second must never silently overwrite the first.
  const setAccessExact = (v) => {
    if (parsed.accessExact && parsed.accessExact !== v)
      parsed.contradiction = "access";
    else parsed.accessExact = v;
  };
  consume(/\b(api only|only api|solo api|solamente api|unicamente api)\b/, () => setAccessExact("api"));
  consume(/\b(app only|only app|solo app|solamente app|unicamente app|solo web|web only)\b/, () => setAccessExact("app"));
  consume(/\b(api \+ app|api and app|api y app|ambos accesos)\b/, () => setAccessExact("both"));
  const COUNTRY_NAMES = { cuba: "CU", espana: "ES", spain: "ES", mexico: "MX",
    colombia: "CO", argentina: "AR", chile: "CL", peru: "PE", brasil: "BR",
    brazil: "BR", "estados unidos": "US", "united states": "US", usa: "US",
    canada: "CA", "reino unido": "GB", "united kingdom": "GB", alemania: "DE",
    germany: "DE", francia: "FR", france: "FR", india: "IN", indonesia: "ID",
    nigeria: "NG", pakistan: "PK", bangladesh: "BD", filipinas: "PH",
    philippines: "PH", vietnam: "VN", turquia: "TR", turkey: "TR",
    ucrania: "UA", ukraine: "UA", rusia: "RU", russia: "RU", china: "CN",
    japon: "JP", japan: "JP", corea: "KR", korea: "KR", australia: "AU",
    sudafrica: "ZA", "south africa": "ZA", egipto: "EG", egypt: "EG",
    kenia: "KE", kenya: "KE", venezuela: "VE", ecuador: "EC", bolivia: "BO",
    paraguay: "PY", uruguay: "UY", guatemala: "GT", honduras: "HN",
    nicaragua: "NI", panama: "PA", "costa rica": "CR", "republica dominicana": "DO",
    "dominican republic": "DO", portugal: "PT", italia: "IT", italy: "IT",
    holanda: "NL", netherlands: "NL", polonia: "PL", poland: "PL",
    iran: "IR", bielorrusia: "BY", belarus: "BY", siria: "SY", syria: "SY",
    myanmar: "MM", sudan: "SD", "hong kong": "HK", taiwan: "TW",
    tailandia: "TH", thailand: "TH", malasia: "MY", malaysia: "MY",
    singapur: "SG", singapore: "SG", israel: "IL", "emiratos arabes unidos": "AE", emiratos: "AE", "united arab emirates": "AE", uae: "AE", afganistan: "AF", afghanistan: "AF", yemen: "YE",
    "arabia saudita": "SA", "saudi arabia": "SA", qatar: "QA", catar: "QA",
    marruecos: "MA", morocco: "MA", argelia: "DZ", algeria: "DZ",
    etiopia: "ET", ethiopia: "ET", ghana: "GH", angola: "AO" };
  // Negated country is the opposite filter (known-excluded only),
  // never the availability filter: "no disponible en Cuba", "Cuba no".
  for (const [name, code] of Object.entries(COUNTRY_NAMES)) {
    const nm = name.replace(/ /g, "\\s+");
    const neg = new RegExp("\\b(?:no disponible en|no funciona en|not available in|unavailable in|not in|no en|fuera de|excluido en|excluded in)\\s+(?:the\\s+|los\\s+|las\\s+|el\\s+|la\\s+)?" + nm + "\\b|\\b" + nm + "\\s+(?:no disponible|not available|no|excluido|excluded)\\b|^no\\s+" + nm + "$");
    if (neg.test(raw)) {
      if (!parsed.excludedCountries.includes(code)) parsed.excludedCountries.push(code);
      raw = raw.replace(new RegExp(neg.source, "g"), " ").replace(/\s+/g, " ").trim();
    }
  }
  for (const [name, code] of Object.entries(COUNTRY_NAMES)) {
    const re = new RegExp("\\b(?:disponible en |available in |funciona en |works in |desde |in |en )?(?:the |los |las |el |la )?" +
      name.replace(/ /g, "\\s+") + "(?:\\s+(?:disponible|available))?\\b");
    // Bare country name only when it is the whole query or follows an
    // availability preposition, so "china" the model origin in a longer
    // query is not silently a country filter.
    if (raw === name || raw === "the " + name ||
        new RegExp("\\b(disponible en|available in|funciona en|works in|desde|en|in)\\s+(?:the\\s+|los\\s+|las\\s+|el\\s+|la\\s+)?" +
        name.replace(/ /g, "\\s+") + "\\b").test(raw) ||
        new RegExp("\\b" + name.replace(/ /g, "\\s+") + "\\s+(disponible|available)\\b").test(raw)) {
      if (!parsed.countries.includes(code)) parsed.countries.push(code);
      raw = raw.replace(re, " ").replace(/\s+/g, " ").trim();
    }
  }
  if (parsed.countries.length) parsed.country = parsed.countries[0];
  // Available AND known-excluded in the same country is a
  // contradiction with an explanation, never a silent empty list.
  if (parsed.countries.some((c) => parsed.excludedCountries.includes(c)))
    parsed.contradiction = "country";
  consume(/\b(free api|api gratis|api gratuita|api gratuito|free api tier|api free tier)\b/,
    () => { parsed.freeApi = true; parsed.freeOnly = true; });
  // Taxonomy label/slug + intent: "database sin tarjeta",
  // "bases de datos gratis", "sin tarjeta chat" is the taxonomy
  // filter AND the intent (monotone subset), not a text search.
  {
    const INTENT_WORDS = /^(neutral|sin|con|no|gratis|gratuito|gratuita|free|de|pago|paid|tarjeta|card|anuncios|ads|marca|agua|watermark|uso|comercial|commercial|use|entrenamiento|training|prueba|trial|creditos|credits|vencimiento|expiry|never|nunca|vence|pero|but|y|and|only|solo|disponible|available|en|in|the|los|las|el|la|credito|requerida|required|desconocida|unknown|importa|igual|quiero|necesito|busco|evitar|without|not|o|or|ni|nor|neither|me|da|hace|que|para|una|un|a|an|realmente|totalmente|completamente|completely|totally|fully|libre|100|%)$/;
    const normRaw = raw.replace(/&/g, " y ").replace(/[-/]/g, " ").replace(/\s+/g, " ").trim();
    for (const [label, hit] of TAXONOMY_LABELS) {
      if (normRaw === label) {
        parsed.taxonomy = hit.slug; parsed.taxonomyKind = hit.kind; raw = ""; break;
      }
      for (const [part, rest] of [
          [normRaw.startsWith(label + " ") ? label : null, normRaw.slice(label.length + 1)],
          [normRaw.endsWith(" " + label) ? label : null, normRaw.slice(0, -(label.length + 1))]]) {
        if (part && rest && rest.split(" ").every((w) => INTENT_WORDS.test(w))) {
          parsed.taxonomy = hit.slug; parsed.taxonomyKind = hit.kind;
          raw = rest; break;
        }
      }
      if (parsed.taxonomy) break;
    }
    // Multi-word label inside a longer query is one AND-group on the
    // slug, so the ES label is searchable mid-sentence too.
    if (!parsed.taxonomy && raw) {
      const padded = " " + raw.replace(/-/g, " ") + " ";
      for (const [label, hit] of TAXONOMY_LABELS) {
        if (!label.includes(" ") || label.length < 8) continue;
        if (padded.includes(" " + label + " ")) {
          parsed.groups.push({ alts: [hit.slug], phrase: false, taxonomySlug: hit.slug });
          raw = padded.replace(" " + label + " ", " ").replace(/\s+/g, " ").trim();
          break;
        }
      }
    }
  }
  // Bare "api"/"app" is the access filter (api+both / app+both),
  // not a text match on every tagline mentioning the word.
  if (raw === "api" || raw === "app") { parsed.access = raw; raw = ""; }
  // "gratis de pago" asks for both at once: a contradiction, never
  // free services about payments.
  if (/^(gratis|gratuito|gratuita|free|de|pago|paid|pero|but|y|and| )+$/.test(raw) &&
      /\b(gratis|gratuito|gratuita|free)\b/.test(raw) && /\b(de pago|paid|pago)\b/.test(raw)) {
    parsed.contradiction = "free"; raw = "";
  }
  consume(/\b(free credits?|creditos gratis|creditos gratuitos|credito gratis|signup credits?|creditos de registro)\b/, () => { parsed.creditOnly = true; });
  // Bare "creditos"/"credits" asks for credit offers, not every service
  // whose text mentions credits (and never credit-card services).
  if (/^(creditos|credito|credits|credit)$/.test(raw)) {
    parsed.creditOnly = true; raw = "";
  }
  consume(/\b(free first|gratis primero|gratuito primero|free tiers first|niveles gratuitos primero)\b/, () => { parsed.sortFreeFirst = true; });
  // "codigo abierto" is open source, not "abierto" = not closed.
  if (/\b(codigo abierto|open source|open-source|fuente abierta)\b/.test(raw)) {
    parsed.openSource = true; parsed.groups.push({ alts: ["open source", "codigo abierto"], phrase: true });
    raw = raw.replace(/\b(codigo abierto|open source|open-source|fuente abierta)\b/g, " ").trim();
  }
  if (/\b(sin registrarse|sin registrar|no registrarse|sin registro|sin signup|sin sign up|sin registration|sin account|sin necesidad de registro|no hace falta registrarse|no hace falta registro|no signup|no sign up|without signup|without signing up|without registering|without registration|no registration|no need to sign up|no need to register|sin cuenta|no account|without an account|sin crear cuenta)\b/.test(raw)) {
    parsed.noSignup = true; parsed.groups.push({ alts: ["no signup", "sin registro", "no registration", "no account"], phrase: true });
    raw = raw.replace(/\b(sin registrarse|sin registrar|no registrarse|sin registro|sin signup|sin sign up|sin registration|sin account|sin necesidad de registro|no hace falta registrarse|no hace falta registro|no signup|no sign up|without signup|without signing up|without registering|without registration|no registration|no need to sign up|no need to register|sin cuenta|no account|without an account|sin crear cuenta)\b/g, " ").trim();
  }
  // Positive signup beside no-signup contradicts ("sin registro con
  // registro", "registro sin registro"): never a silent list that
  // honours only one side.
  if (/\b(con registro|con signup|con sign up|con registration|con account|signup requerido|registro requerido|registro obligatorio|con cuenta|cuenta requerida|signup required|sign up required|registration required|account required|with signup|with registration)\b/.test(raw) ||
      (parsed.noSignup && /\b(registro|signup|sign up|registration)\b/.test(raw))) {
    parsed.signupRequired = true;
    if (parsed.noSignup) parsed.contradiction = "signup";
    raw = raw.replace(/\b(con registro|con signup|con sign up|con registration|con account|signup requerido|registro requerido|registro obligatorio|con cuenta|cuenta requerida|signup required|sign up required|registration required|account required|with signup|with registration|registro|signup|sign up|registration)\b/g, " ").trim();
  }
  // Self-hosted (autohospedado): evidence keyword group, not hosting.
  if (/\b(autohospedad\w*|autohospedar|autoalojad\w*|self[- ]host\w*)\b/.test(raw)) {
    parsed.groups.push({ alts: ["self hosted", "open source", "codigo abierto"], phrase: true });
    raw = raw.replace(/\b(autohospedad\w*|autohospedar|autoalojad\w*|self[- ]host\w*)\b/g, " ").trim();
  }
  // Model versions stay one token: claude 3.5 -> claude + v3x5.
  if (/\b\d+\.\d+\b|\b[a-z]+-\d+[a-z]*\b/.test(raw)) parsed.hasVersion = true;
  raw = raw.replace(/\b(\d+)\.(\d+)\b/g, "v$1x$2")
           // Model compound "gpt-4o" = base + version (rescue to base
           // when that exact version is not in the dataset).
           .replace(/\b([a-z]{2,})-(\d+[a-z]*)\b/g, "$1 $2");
  // Negated free ("no free", "sin gratis", "paid only") is a hard
  // has_free_tier=false intent, never freeOnly: the word "free" inside
  // the negation must not invert the request.
  const NO_FREE_RE = /\b(no (recurring )?free tier|without (a )?free tier|sin nivel gratuito|sin tier gratuito|no tiene (nivel )?gratuito|paid only|only paid|solo de pago|de pago solamente|es de pago|son de pago|pagado|pagada|planes? de pago|servicios? de pago|no free|not free|sin gratis|no gratis|no es gratis|no es gratuito|no es gratuita|no son gratuitos|no son gratuitas|sin gratuito|sin gratuita|isn['’]?t free|is not free|aren['’]?t free|are not free|no tiene nivel gratuito|no tienen nivel gratuito|gratuito no|gratuita no|gratis no|free no|no gratuito|no gratuita|no tiene plan gratuito|no tienen plan gratuito|no hay plan gratuito|doesn['’]?t have a free tier|does not have a free tier|doesnt have a free tier|no tiene free tier)\b/;
  parsed.noFreeOnly = NO_FREE_RE.test(raw) || raw === "de pago";
  let rawFree = raw.replace(new RegExp(NO_FREE_RE.source, "g"), " ");
  if (raw === "de pago") rawFree = " ";
  // Negated trial/closed are opposite intents, never positive matches:
  // "sin prueba gratuita" wants a recurring tier, "sin cerrado" wants
  // open services. Consume them before the positive detectors run.
  const NO_TRIAL_RE = /\b(sin|no|not|without|nunca)\s+(prueba gratuita|prueba gratis|trial gratuito|free trial|trial|prueba)\b|\b(no trial|sin trial)\b|\b(prueba gratuita|prueba gratis|free trial|trial|prueba) no (quiero|necesito|busco)\b|\b(prueba|trial) no\b(?!\s+(quiero|necesito|busco|importa|me importa|tarjeta|credit card|card|anuncios|ads|marca de agua|watermark|uso comercial|commercial|entrenamiento|training|creditos|credits)\b)|\b(no quiero|no necesito|no busco|nada de|evitar)\s+(una?\s+)?(prueba gratuita|prueba|trial)\b|\btrial[- ]free\b/;
  if (NO_TRIAL_RE.test(rawFree)) {
    parsed.noTrial = true;
    rawFree = rawFree.replace(new RegExp(NO_TRIAL_RE.source, "g"), " ");
  }
  const NOT_CLOSED_RE = /\b(sin|no|not|without)\s+(cerrad\w*|cerrar|cerrando|closed|closing|cierre|winding down)\b|\b(abierto|abierta|open only|only open|solo abiertos?)\b/;
  if (NOT_CLOSED_RE.test(rawFree)) {
    parsed.excludeClosed = true;
    rawFree = rawFree.replace(new RegExp(NOT_CLOSED_RE.source, "g"), " ");
  }
  // Positive closed beside exclude-closed contradicts in BOTH orders
  // ("cerrado sin cerrado" / "sin cerrado cerrado"), never a silent
  // empty list honouring only the exclusion.
  if (/\b(cerrad\w*|clausurad\w*|closed|shut down)\b/.test(rawFree)) {
    parsed.closedOnly = true;
    if (parsed.excludeClosed) parsed.contradiction = "closed";
  }
  // "gratis de verdad" / "truly free" / "real free tier" ask for a
  // real (recurring, open) free tier: consume the phrase as freeOnly
  // so verdad/truly/real never become text groups (0 results, or
  // real-estate listings for "real"). "real estate" is untouched:
  // the phrase needs "free" right after "real".
  const REAL_FREE_RE = /\b(gratis|gratuito|gratuita) de verdad\b|\bde verdad (gratis|gratuito|gratuita)\b|\b(nivel|plan) gratuito de verdad\b|\b(truly|genuinely|really|completely|totally|fully) free( tier| plan)?\b|\b(realmente|totalmente|completamente) (gratis|gratuito|gratuita)\b|\b100\s*%\s*(free|gratis|gratuito|gratuita)\b|\b(free|gratis|gratuito|gratuita)\s*100\s*%\b|\breal free( tier| plan)?\b|\bfree for real\b/;
  if (REAL_FREE_RE.test(rawFree) &&
      !/\b(prueba gratuita|prueba gratis|free trial|trial gratuito)\b/.test(rawFree)) {
    parsed.freeOnly = true;
    rawFree = rawFree.replace(new RegExp(REAL_FREE_RE.source, "g"), " gratuito ");
  }
  // "prueba gratuita" / "free trial" asks for trials, not free tiers:
  // it must not set freeOnly (which hid every trial) nor match nothing.
  if (/\b(prueba gratuita|prueba gratis|free trial|trial gratuito)\b/.test(rawFree)) {
    parsed.trialOnly = true;
  } else if (/\b(trial|prueba)\b/.test(rawFree)) {
    // Bare "trial"/"prueba" asks for trial offers, same as "free trial":
    // a text group would admit negated mentions and hide one-time credits.
    // Beside a negated trial ("sin prueba prueba") both flags stand
    // and coreSearch reports the trial contradiction, both orders.
    parsed.trialOnly = true;
  }
  if (parsed.trialOnly && /\b(gratis|gratuito|gratuita|free)\b/.test(rawFree.replace(/\b(prueba gratuita|prueba gratis|free trial|trial gratuito)\b/g, " ")))
    parsed.freeOnly = false;
  if (!parsed.trialOnly && (/\b(nivel gratuito|plan gratuito|gratis|gratuito|gratuita|gratuits|free|barato|barata|cheap|economico|economica)\b/.test(rawFree))) parsed.freeOnly = true;
  // "nivel gratuito" is the free-tier intent itself, not a text group.
  rawFree = rawFree.replace(/\b(nivel|plan|tier) gratuito\b/g, " gratuito ");
  let rest = ` ${rawFree} `;
  // Intent filters first: they consume phrases ("sin marca de agua",
  // "uso comercial") that PHRASES would otherwise turn into text groups.
  for (const [re, key, val] of INTENT_FILTERS) {
    if (re.test(rest)) {
      if (key === "neutral") parsed.neutral = true; // con o sin / no me importa: no filter
      else if (key === "noExpire") {
        if (parsed.hasExpire) parsed.contradiction = "expiry";
        parsed.noExpire = true;
      }
      else if (key === "hasExpire") {
        if (parsed.noExpire) parsed.contradiction = "expiry";
        parsed.hasExpire = true;
      }
      else if (key === "noCredits") { parsed.noTrial = true; if (!parsed.noFreeOnly) parsed.freeOnly = true; }
      else if (key === "creditOnly") parsed.creditOnly = true;
      else if (key) {
        // Same field required both ways in one query ("sin anuncios con
        // anuncios") is a contradiction, never a silent overwrite.
        if (key in parsed.require && parsed.require[key] !== val)
          parsed.contradiction = { ads_free_tier: "ads", watermark_free: "watermark",
            trains_on_data_free: "train", commercial_use_free: "commercial",
            card_required: "card" }[key] || "card";
        else parsed.require[key] = val;
      }
      else parsed.noCard = true;
      rest = rest.replace(new RegExp(re.source, "g"), " ");
    }
  }
  if (parsed.closedOnly)
    rest = rest.replace(/\b(con )?(cerrad\w*|clausurad\w*|closed|shut down)\b/g, " ");
  // Bare expiry noun beside never-expires contradicts both orders
  // ("sin vencimiento vencimiento"): the remaining noun is the
  // positive expiry intent, never a text group beside the negation.
  if (parsed.noExpire && /\b(vencimiento|caducidad|expiry|expiration)\b/.test(rest)) {
    parsed.hasExpire = true;
    parsed.contradiction = "expiry";
    rest = rest.replace(/\b(vencimiento|caducidad|expiry|expiration)\b/g, " ");
  }
  if (parsed.trialOnly)
    // The trialOnly filter itself defines the set (incl. one-time
    // credits with no "trial" word in the text); leaving a "trial"
    // text group would hide those and admit negated mentions.
    rest = rest.replace(/\b(prueba gratuita|prueba gratis|free trial|trial gratuito|trial|prueba)\b/g, " ");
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
    if (parsed.noCard) parsed.contradiction = "card";
    parsed.require.card_required = true;
    rest = rest.replace(/\btarjeta\b/g, " ");
  }
  if (/\bunknown\b/.test(rest)) {
    parsed.require.card_required = null;
    rest = rest.replace(/\bunknown\b/g, " ");
  }
  if (/\bdesconocid[oa]s?\b/.test(rest) && !Object.keys(parsed.require).length) {
    parsed.require.card_required = null;
    rest = rest.replace(/\bdesconocid[oa]s?\b/g, " ");
  }
  if (/\bcard\b/.test(rest)) {
    if (parsed.noCard) parsed.contradiction = "card";
    parsed.require.card_required = true;
    rest = rest.replace(/\bcard\b/g, " ");
  }
  const tokens = tokenize(rest).filter((t) => t.length >= 2 && !STOP.has(t));
  // "ai"/"ia" is filler in an AI directory when anything else is present
  // ("agentes ia" must not also require an AI match); alone it still searches.
  const kept = tokens.length > 1 ? tokens.filter((t) => t !== "ai" && t !== "ia") : tokens;
  for (const tok of kept) {
    const syn = SYN[tok] || SYN_STEM[stem(tok)];
    // A synonym-mapped token does not also match itself: "resumir"
    // stems to "resum", the CV "resume" stem, and topped the list
    // with resume builders. The synonyms are the intended meaning.
    const alts = syn ? [...new Set(syn)] : [tok];
    parsed.groups.push({ alts, phrase: false, generic: GENERIC.has(tok) });
  }
  // A non-empty query with no searchable term and no intent ("crear", "x",
  // "!!!") matches nothing — never silently list the whole directory.
  parsed.noMatch = !parsed.neutral && !parsed.groups.length && !parsed.freeOnly && !parsed.noFreeOnly && !parsed.trialOnly && !parsed.noCard &&
    !parsed.noExpire && !parsed.hasExpire && !parsed.noTrial && !parsed.excludeClosed && !parsed.accessExact &&
    !parsed.country && !parsed.excludedCountries.length && !parsed.access && !parsed.creditOnly && !parsed.sortFreeFirst && !parsed.freeApi &&
    !parsed.taxonomy && !parsed.noSignup && !parsed.closedOnly &&
    !parsed.signupRequired && !Object.keys(parsed.require).length;
  return parsed;
}

/* Intent signature + parser spans (cycle29): removing a chip must
   remove exactly the tokens that created that intent and must never
   invert the rest ("sin tarjeta o anuncios" minus no-card is "sin
   anuncios", never bare positive "anuncios"). Spans are found by
   re-parsing every token-span removal (with an optional "sin"/
   "without" repair for negated lists) and keeping the removal that
   drops the target intent, introduces no opposite/new intent, and
   preserves the most other intents. */
function intentKeys(parsed) {
  const keys = new Set();
  for (const k of ["freeOnly","noFreeOnly","noCard","noExpire","hasExpire",
      "trialOnly","noTrial","excludeClosed","closedOnly","noSignup",
      "signupRequired","creditOnly","freeApi","openSource","sortFreeFirst",
      "neutral","negatedOrScope"])
    if (parsed[k]) keys.add(k);
  if (parsed.access) keys.add("access:" + parsed.access);
  if (parsed.accessExact) keys.add("accessExact:" + parsed.accessExact);
  if (parsed.taxonomy) keys.add("taxonomy:" + parsed.taxonomy);
  if (parsed.union) {
    keys.add("union");
    parsed.union.forEach((side, i) => keys.add("unionSide:" + i + ":" + side));
  }
  for (const c of parsed.countries || []) keys.add("country:" + c);
  for (const c of parsed.excludedCountries || []) keys.add("excluded:" + c);
  for (const [k, v] of Object.entries(parsed.require || {}))
    keys.add("req:" + k + ":" + v);
  for (const g of parsed.groups || [])
    keys.add("group:" + (g.alts || []).join("|"));
  if (parsed.contradiction) keys.add("contradiction:" + parsed.contradiction);
  return keys;
}
const OPPOSITE_KEYS = {
  freeOnly: ["noFreeOnly"], noFreeOnly: ["freeOnly"],
  noCard: ["req:card_required:true"],
  "req:card_required:true": ["noCard", "req:card_required:false"],
  "req:card_required:false": ["req:card_required:true"],
  noExpire: ["hasExpire"], hasExpire: ["noExpire"],
  trialOnly: ["noTrial"], noTrial: ["trialOnly"],
  excludeClosed: ["closedOnly"], closedOnly: ["excludeClosed"],
  noSignup: ["signupRequired"], signupRequired: ["noSignup"],
};
function oppositeKeys(key) {
  const out = [...(OPPOSITE_KEYS[key] || [])];
  const m = key.match(/^req:([^:]+):(true|false)$/);
  if (m) out.push("req:" + m[1] + ":" + (m[2] === "true" ? "false" : "true"));
  return out;
}
function computeSpans(q, parsed, onlyKey) {
  const tokens = norm(q || "").trim().split(/\s+/).filter(Boolean);
  const base = intentKeys(parsed);
  const spans = {};
  // Union sides: explicit token ranges between o/or connectors.
  if (parsed.union) {
    const cuts = [];
    tokens.forEach((t, i) => { if (t === "o" || t === "or") cuts.push(i); });
    if (cuts.length === parsed.union.length - 1) {
      let start = 0;
      parsed.union.forEach((side, i) => {
        const end = i < cuts.length ? cuts[i] : tokens.length;
        spans["unionSide:" + i] = { start, end, replacement: "",
          text: tokens.slice(start, end).join(" ") };
        start = end + 1;
      });
    }
    spans.union = { start: 0, end: tokens.length, replacement: "",
      text: tokens.join(" ") };
  }
  for (const key of base) {
    if (onlyKey && key !== onlyKey) continue;
    if (key === "union" || key.startsWith("unionSide:") ||
        key.startsWith("group:") || key.startsWith("contradiction:"))
      continue;
    let best = null;
    for (let start = 0; start < tokens.length; start++)
      for (let end = start + 1; end <= tokens.length; end++)
        for (const replacement of (/\b(without|or|ads|card|watermark|training|commercial|free|yes)\b/.test(tokens.join(" "))
              ? ["", "without", "sin"] : ["", "sin", "without"])) {
          const cand = [...tokens.slice(0, start),
            ...(replacement ? [replacement] : []),
            ...tokens.slice(end)].join(" ");
          const cp = parseQueryCore(cand);
          const ck = intentKeys(cp);
          if (ck.has(key)) continue;
          if (oppositeKeys(key).some((o) => ck.has(o) && !base.has(o)))
            continue;
          if (cp.contradiction && !parsed.contradiction) continue;
          // Taxonomy and its text group are the same intent:
          // "chat con o sin tarjeta" minus neutral is "chat"
          // (taxonomy), not a lost group plus a new taxonomy.
          const equiv = (k, set) => set.has(k) ||
            (k.startsWith("group:") &&
             set.has("taxonomy:" + k.slice(6).split("|")[0])) ||
            (k.startsWith("taxonomy:") &&
             [...set].some((x) => x.startsWith("group:") &&
               x.slice(6).split("|").includes(k.slice(9))));
          let preserved = 0, lost = 0, added = 0;
          for (const k of base) {
            if (k === key) continue;
            if (equiv(k, ck)) preserved++; else lost++;
          }
          for (const k of ck) if (!equiv(k, base)) added++;
          const candToks = cand.split(/\s+/).filter(Boolean);
          const DANGLING = new Set(["sin","no","ni","o","or","con","without",
            "with","and","y","pero","but","de","la","el","los","las","una",
            "un","a","an","the","que","hace","falta","tiene","pide"]);
          let dangling = 0;
          if (candToks.length && DANGLING.has(candToks[candToks.length - 1]))
            dangling++;
          if (candToks.length > 1 && DANGLING.has(candToks[0]) &&
              !["sin","without","con","with","no"].includes(candToks[0]))
            dangling++;
          // Prefer removing the whole intent phrase over leaving its
          // negator/verb behind ("no tiene anuncios" -> "", never
          // "no tiene"), as long as other intents/groups survive.
          const score = preserved * 10 - lost * 3 - added * 8
            + (end - start) * 0.1 - dangling * 5
            - (replacement ? 0.05 : 0);
          if (!best || score > best.score)
            best = { start, end, replacement, score,
              text: tokens.slice(start, end).join(" ") };
        }
    if (best) spans[key] = best;
  }
  return spans;
}
function parseQuery(q, opts) {
  const parsed = parseQueryCore(q);
  if (opts && opts.spans) parsed.spans = computeSpans(q, parsed, typeof opts.spans === 'string' ? opts.spans : null);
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
    kw.push("tarjeta desconocida requisito no consta");
  // Unknown decision values add NO bare-noun keyword: "anuncios" must
  // not match all 628 services via an "ads unknown" label. Unknown
  // intents are hard filters in parseQuery, never text matches.
  const verifiedText = `${s.tagline || ""} ${s.free_tier || ""} ${s.notes || ""} ${s.decision_notes || ""}`;
  if (/\bopen[- ]source\b|codigo abierto/i.test(verifiedText))
    kw.push("open source codigo abierto");
  if (/\bself[- ]host/i.test(verifiedText))
    kw.push("self hosted autohospedado autoalojado");
  if (/\b(no (sign[- ]?up|registration|account)( required| needed)?|without (signing up|registration|an account)|sin registro|no requiere registro)\b/i.test(verifiedText))
    kw.push("no signup sin registro no registration no account");
  if (s.benchmark) kw.push("benchmark");
  if (s.has_free_tier === false) kw.push("no free tier paid only");
  else kw.push("free tier");
  if (s.service_status === "closed") kw.push("closed shut down cerrado cerrada service closed");
  else if (s.service_status === "winding_down") kw.push("winding down closing cerrando cierre");
  // Strict never: a monthly-reset plan with a never-expiring bonus
  // (Exa) is not a never-expires offer.
  if (isNeverExpires(s))
    kw.push("never expires no expiry permanent sin vencimiento");
  else if (/trial/i.test(s.expires || "")) kw.push("expires expiry trial");
  else if (s.expires) kw.push("expires expiry");
  kw.push(categoryLabel(s.category), categoryLabel(s.category, "es"),
    ...(s.use_cases || []).map((u) => useCaseLabel(u)),
    ...(s.use_cases || []).map((u) => useCaseLabel(u, "es")), accessLabel(s));
  if (s.offer_type === "unknown" && s.has_free_tier === false)
    kw.push("no free tier definitive unknown offer");
  if (s.offer_type === "finite_free") kw.push("finite free quota no renewals");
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
      // Model versions as single tokens: "3.5" -> v3x5, "gpt-4o" -> gpt4o,
      // so a version query cannot match a different version's digits.
      ...[...`${s.name || ""} ${s.free_tier || ""} ${s.free_models || ""} ${s.paid_models || ""} ${s.notes || ""}`
        .matchAll(/\b(\d+)\.(\d+)\b/g)].map(m => `v${m[1]}x${m[2]}`),
      ...[...`${s.name || ""} ${s.free_models || ""} ${s.free_tier || ""} ${s.notes || ""}`
        .matchAll(/\b([a-z]+)-?(\d+[a-z]*)\b/gi)].map(m => `${m[1].toLowerCase()}${m[2].toLowerCase()}`),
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

function altScore(idx, alt, exactNameStems = null) {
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
    // No fuzzy rescue when the query stem is itself an exact service
    // name stem somewhere in the corpus: "cloud" is a real word/name,
    // it must not fuzzy-match Claude (claud), and vice versa.
    if (a.length >= 5 && !(exactNameStems && exactNameStems.has(a)) &&
        (field === "name" || field === "tagline" || field === "use") &&
        f.list.some((t) => edit1(a, t))) best = Math.max(best, w * 0.5);
  }
  return best;
}
function groupScore(idx, group, exactNameStems = null) {
  let best = 0;
  group.alts.forEach((alt, i) => {
    const decay = 1 - Math.min(i, 6) * 0.06; // earlier alternatives are the intended meaning
    best = Math.max(best, altScore(idx, alt, exactNameStems) * decay);
  });
  return best;
}

/* Score one service against a parsed query; matched = AND-groups satisfied. */
function scoreService(s, parsed, exactNameStems = null) {
  const idx = indexService(s);
  let score = 0, matched = 0;
  const groupScores = [];
  for (const g of parsed.groups) {
    const gs = groupScore(idx, g, exactNameStems);
    groupScores.push(gs);
    if (gs > 0) matched++;
    score += gs;
  }
  // Exact category/use-case slug match ("sms", "payments", "forms")
  // outranks a tagline mention in another category.
  for (const g of parsed.groups) {
    if (g.alts.some((a) => a === s.category)) score += 150;
    else if (g.alts.some((a) => (s.use_cases || []).includes(a))) score += 60;
  }
  let nameBonus = 0;
  if (parsed.raw) {
    const nameNorm = norm(s.name || "");
    const qNorm = parsed.raw.replace(/\b(no free|not free|sin gratis|no gratis|gratis|free)\b/g, "").trim();
    // Word-boundary name bonus: "hosting" must not claim the name
    // bonus of "Hostinger ..." (next char is a letter, not a boundary).
    const escRe = qNorm.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (qNorm && nameNorm === qNorm) nameBonus = 1000;
    else if (qNorm.length >= 3 && new RegExp("^" + escRe + "(\\s|$)").test(nameNorm)) nameBonus = 500;
    else if (qNorm.length >= 3 && new RegExp("(^|\\s)" + escRe + "(\\s|$)").test(nameNorm)) nameBonus = 300;
    // Full-phrase name match incl. "free" ("Muse Free" the product)
    // outranks a stripped exact name ("Muse" + free-tier filter).
    const fullQ = parsed.raw.trim();
    if (fullQ && fullQ !== qNorm && nameNorm !== fullQ &&
        new RegExp("(^|\\s)" + fullQ.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(\\s|$)").test(nameNorm))
      nameBonus = Math.max(nameBonus, 1100);
    if (fullQ && nameNorm === fullQ) nameBonus = Math.max(nameBonus, 1200);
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
  if (/(crear|hacer|generar|create|make|generate) (fotos|imagenes|images|photos|pictures|dibujos)|image (generator|generation)|generador de imagenes/.test(parsed.raw) &&
      ["video", "ai-video"].includes(s.category)) score -= 70;
  if (/(crear|hacer|generar|create|make|generate) (videos|video|clips)|video (generator|generation)|generador de videos/.test(parsed.raw) &&
      ["image", "ai-image-editing"].includes(s.category)) score -= 70;
  // Writing text is not text-to-speech; summarizing a PDF is not a
  // meeting notetaker that merely summarizes calls.
  if (/\b(escribir|redactar|escritura|writing|write)\b/.test(parsed.raw) &&
      /text-to-speech|\btts\b/.test(tag)) score -= 160;
  if (/\b(resumir|resumen|summarize|summary)\b/.test(parsed.raw) && /\bpdf\b/.test(parsed.raw) &&
      !/pdf/.test(tag) && /meeting|transcri|notetaker|notes/.test(tag)) score -= 90;
  // "chat ia" is an AI chatbot, not realtime chat infrastructure:
  // ai-app/llm-api chat use outranks category-chat realtime services.
  if (/\bchat\b/.test(parsed.raw) && /\b(ia|ai)\b/.test(parsed.raw)) {
    if (["ai-app", "llm-api"].includes(s.category) &&
        (s.use_cases || []).includes("chat")) score += 90;
    if (s.category === "chat" && (s.use_cases || []).includes("realtime") &&
        !(s.use_cases || []).includes("chat")) score -= 90;
  }
  if (/\b(ensayo|ensayos|essay|essays)\b/.test(parsed.raw)) {
    if (["ai-writing", "ai-education"].includes(s.category)) score += 120;
    else if (s.category === "ai-resume") score -= 120;
  }
  if (/\b(atencion|soporte) (al|de) cliente\b|\bcustomer (support|service)\b/.test(parsed.raw)) {
    if (s.category === "ai-support") score += 160;
    else if (!(s.use_cases || []).includes("support")) score -= 80;
  }
  if (parsed.taxonomy) {
    if (parsed.taxonomyKind !== "use" && s.category === parsed.taxonomy) score += 150;
    else if (parsed.taxonomyKind !== "category" &&
        (s.use_cases || []).includes(parsed.taxonomy)) score += 60;
  }
  if (s.has_free_tier !== false) score += 6;          // small nudge within the free bucket
  return { score, matched, nameBonus, groupScores };
}


/* ISO 3166-1 alpha-2 country codes, shared by web/API/MCP so a country
   filter means the same everywhere: the web canonicalizes an invalid
   ?country= away, the API answers 400, MCP warns and ignores it.
   "ZZ"/"XX" are not countries and never silently filter. */
const ISO_COUNTRIES = new Set("AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW".split(" "));
const isIsoCountry = (c) => ISO_COUNTRIES.has(String(c || "").toUpperCase());
const normalizeCountry = (c) => {
  const v = String(c || "").trim().toUpperCase();
  return isIsoCountry(v) ? v : "";
};

/* ---------- filtering ---------- */
const NEVER_RE = /^\s*(never|never expires|does not expire|do not expire|no expiry|permanent( free)?( tier)?)\s*[.;]?\s*$/i;
const isNeverExpires = s => {
  const e = String(s.expires || "").trim();
  if (NEVER_RE.test(e)) return true;
  // "never (after 7-day trial)", "Never (open source)": still never.
  return /^never\b/i.test(e) && !/reset|bonus|monthly/i.test(e);
};

/* ---------- filtering + search (pure; UI state arrives as opts) ---------- */
/* opts: {q, cat, card ("any"|"true"|"false"|"unknown"), nocard,
   noexpire, free ("all"|"yes"|"no"), access, use, commercial, notrain,
   noads, nowatermark, country, includeUnknown, sort, stackIds} */
/* Real free tier = recurring + open. Finite quotas, trials and
   closed/winding-down offers are labelled, never counted or
   filtered as "gratis/free" (430 has_free_tier vs 417 real). */
const isRealFree = (s) => s.has_free_tier === true &&
  s.offer_type === "recurring_free" &&
  (!s.service_status || s.service_status === "open");
function passesFilters(s, parsed, f, { ignoreNocard = false, ignoreRequire = false,
    ignoreNoExpire = false, ignoreCat = false, includeUnknown = f.includeUnknown } = {}) {
  // Decision value check: confirmed required value passes; unknown passes
  // only with include_unknown=1; a confirmed opposite never passes.
  // Unknown is explicit null only (lite ships decision nulls): a missing
  // key is absent data, never an unknown that include_unknown lets pass.
  const decisionOk = (value, required) =>
    value === required || (includeUnknown && value === null);
  if (f.stackIds && !f.stackIds.includes(s.id)) return false;
  if (!ignoreCat && f.cat && f.cat !== "all" && s.category !== f.cat) return false;
  if (!ignoreNocard && (f.nocard || parsed.noCard) && !decisionOk(s.card_required, false)) return false;
  if (!ignoreNocard && f.card === "false" && !decisionOk(s.card_required, false)) return false;
  if (!ignoreNocard && f.card === "true" && s.card_required !== true) return false;
  if (!ignoreNocard && f.card === "unknown" && s.card_required !== null) return false;
  // "free api" needs a free API: api_free_tier=false (free app only)
  // never passes, whatever access_type says.
  if (parsed.freeApi && !(isRealFree(s) &&
      ["api", "both"].includes(s.access_type) && s.api_free_tier !== false))
    return false;
  if (parsed.taxonomy && !(
      (parsed.taxonomyKind !== "use" && s.category === parsed.taxonomy) ||
      (parsed.taxonomyKind !== "category" &&
        (s.use_cases || []).includes(parsed.taxonomy)))) return false;
  for (const c of parsed.excludedCountries || [])
    if (!(s.excluded_countries || []).includes(c)) return false;
  // "creditos" = credit offers (trial/one-time/finite), never a
  // recurring tier that merely denominates its quota in credits.
  if (parsed.creditOnly && !(["trial_credit", "one_time_package", "finite_free"]
      .includes(s.offer_type) ||
      (s.has_free_tier === false && isTrialOffer(s) &&
       s.offer_type !== "paid_only" && s.offer_type !== "unknown"))) return false;
  // "prueba/trial" = trial_credit only: one-time packages are
  // credits, paid-only/unknown text mentions are not trials.
  if (parsed.trialOnly && s.offer_type !== "trial_credit") return false;
  // offer_type scope applies inside the core so hidden_unknown counts
  // are bounded by it (API post-filtering counted unknowns outside
  // the requested offer class).
  if (f.offerType && s.offer_type !== f.offerType) return false;
  if (parsed.noTrial && s.has_free_tier === false && isTrialOffer(s)) return false;
  if (parsed.excludeClosed &&
      (s.service_status === "closed" || s.service_status === "winding_down")) return false;
  if (parsed.closedOnly &&
      !(s.service_status === "closed" || s.service_status === "winding_down")) return false;
  // Hard intent filters: only the confirmed required value passes;
  // the opposite value and unknown are both excluded (unknowns counted).
  if (!ignoreRequire) {
    for (const [k, v] of Object.entries(parsed.require || {})) if (!decisionOk(s[k], v)) return false;
  }
  if (!ignoreNoExpire && (f.noexpire || parsed.noExpire) &&
      !isNeverExpires(s) && !(includeUnknown && !s.expires)) return false;
  if (!ignoreNoExpire && parsed.hasExpire &&
      !(s.expires && !isNeverExpires(s)) &&
      !(includeUnknown && !s.expires)) return false;
  if (f.free === "yes" && !isRealFree(s)) return false;
  if (f.free === "no" && s.has_free_tier !== false) return false;
  if (parsed.freeOnly && !isRealFree(s)) return false;
  if (parsed.noFreeOnly && s.has_free_tier !== false) return false;
  const access = s.access_type || "unknown";
  if (f.access === "api" && !(access === "api" || access === "both")) return false; // API = api + both
  if (f.access === "app" && !(access === "app" || access === "both")) return false; // app = app + both (symmetric)
  if (f.access === "both" && access !== "both") return false;
  if (parsed.accessExact && access !== parsed.accessExact) return false;
  if (parsed.access === "api" && !(access === "api" || access === "both")) return false;
  if (parsed.access === "app" && !(access === "app" || access === "both")) return false;
  if (f.use && f.use !== "all" && !(s.use_cases || []).includes(f.use)) return false;
  // Decision filters: only confirmed values pass, unknown excluded
  // (unless include_unknown=1, which lets unknown through, labelled).
  if (f.commercial && !decisionOk(s.commercial_use_free, true)) return false;
  if (f.notrain && !decisionOk(s.trains_on_data_free, false)) return false;
  if (f.noads && !decisionOk(s.ads_free_tier, false)) return false;
  if (f.nowatermark && !decisionOk(s.watermark_free, false)) return false;
  // Country filter excludes only known-excluded; unknown region stays
  // and is disclosed, never presented as confirmed availability.
  // Query country and selector country BOTH apply: neither silently
  // overrides the other.
  const countries = [...new Set([f.country, ...(parsed.countries || []),
    parsed.country].filter(Boolean))];
  for (const country of countries)
    if ((s.excluded_countries || []).includes(country)) return false;
  return true;
}

/* Returns { list, rescued, base, parsed, hiddenUnknown,
   hiddenUnknownTotal, contradiction } — base ignores the no-card
   filter so the hidden unknown-card count can be reported honestly;
   hiddenUnknown counts services hidden only because a hard intent
   value (no-card / require) is unknown, per field. */
/* Offer rank for free-first ordering: real recurring > finite >
   trial/no-free > closed/winding-down (closed never sorts as free). */
const offerRank = (s) =>
  (s.service_status === "closed" || s.service_status === "winding_down") ? 0
  : isRealFree(s) ? 3
  : s.offer_type === "finite_free" ? 2 : 1;
const _exactStemsCache = new WeakMap();
function coreSearch(services, f = {}) {
  const parsed = parseQuery(f.q || "");
  // Union query: merge each side's own search (filters apply to both),
  // dedupe by id, keep the best (earliest) rank across sides.
  if (parsed.union) {
    const sides = parsed.union.map((part) =>
      coreSearch(services, { ...f, q: part }));
    const best = new Map();
    sides.forEach((side, si) => side.list.forEach((svc, i) => {
      const rank = i * sides.length + si;
      if (!best.has(svc.id) || rank < best.get(svc.id).rank)
        best.set(svc.id, { svc, rank });
    }));
    let list = [...best.values()].sort((a, b) => a.rank - b.rank)
      .map((x) => x.svc);
    // An explicit sort orders the merged union too, never the
    // interleave: sort=name/verified/free means what it says.
    if (f.sort === "name") list = [...list].sort(compareName);
    else if (f.sort === "verified") list = [...list].sort((a, b) =>
      String(b.verified_at || "").localeCompare(String(a.verified_at || "")) || compareName(a, b));
    else if (f.sort === "free") list = [...list].sort((a, b) =>
      (offerRank(b) - offerRank(a)) || compareName(a, b));
    const hiddenUnknown = {};
    let hiddenUnknownTotal = 0;
    for (const side of sides) {
      hiddenUnknownTotal = Math.max(hiddenUnknownTotal, side.hiddenUnknownTotal);
      for (const [k, n] of Object.entries(side.hiddenUnknown))
        hiddenUnknown[k] = Math.max(hiddenUnknown[k] || 0, n);
    }
    return { list, rescued: sides.some((x) => x.rescued),
      base: list, parsed, hiddenUnknown, hiddenUnknownTotal,
      contradiction: list.length ? null :
        (sides.find((x) => x.contradiction) || {}).contradiction || null };
  }
  // Exact service slug ("planner-5d") is that service, never a model
  // version rewrite that matches nothing.
  const exactSlug = services.find((x) => x.id === parsed.raw);
  if (exactSlug) {
    const list = passesFilters(exactSlug, parsed, f,
      { ignoreCat: !!f.ignoreCat }) ? [exactSlug] : [];
    return { list, rescued: false, base: list, parsed,
      hiddenUnknown: {}, hiddenUnknownTotal: 0, contradiction: null };
  }
  // Exact taxonomy slug (single word or hyphenated) is a category OR
  // use-case filter, not a bag of words: "support" = use-case support,
  // "database" = category/use database, "ai-video" = that category.
  if (!parsed.taxonomy && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(parsed.raw) &&
      services.some((x) => x.category === parsed.raw ||
        (x.use_cases || []).includes(parsed.raw))) {
    parsed.taxonomy = parsed.raw;
    parsed.taxonomyKind = "both";
    parsed.groups = [];
    parsed.noMatch = false;
  }
  // Exact category slug ("ai-video", "llm-api") is a category filter,
  // not a bag of words matching neighbouring categories.
  const slugCat = (parsed.taxonomy && parsed.taxonomyKind === "category"
      ? parsed.taxonomy
      : /^[a-z0-9]+(-[a-z0-9]+)+$/.test(parsed.raw) &&
        services.some((s) => s.category === parsed.raw) ? parsed.raw : null);
  let slugContradiction = null;
  if (slugCat) {
    if (f.cat && f.cat !== "all" && f.cat !== slugCat) slugContradiction = "category";
    else if (!parsed.taxonomy) f = { ...f, cat: slugCat };
    if (!parsed.taxonomy) parsed.groups = [];
    parsed.noMatch = false;
  }
  let _cached = _exactStemsCache.get(services);
  if (!_cached || _cached.n !== services.length) {
    const stems = new Set();
    for (const s of services)
      for (const tok of stemTokens(`${s.name || ""} ${String(s.id || "").replace(/-/g, " ")}`))
        stems.add(tok);
    _cached = { n: services.length, stems };
    _exactStemsCache.set(services, _cached);
  }
  const exactNameStems = _cached.stems;
  const scored = [];
  for (const s of services) {
    const { score, matched, nameBonus, groupScores } = scoreService(s, parsed, exactNameStems);
    scored.push({ s, score, matched, nameBonus, groupScores });
  }
  // Contradictory hard filters can never match; say so instead of a bare 0.
  const contradiction = parsed.contradiction || slugContradiction ||
    // Selector country vs query known-excluded country contradicts
    // exactly like both phrases inside the query.
    ((f.country && (parsed.excludedCountries || []).includes(f.country))
      ? "country" : null) ||
    (((f.nocard || parsed.noCard) && parsed.require.card_required === true) ? "card"
    : ((f.card === "unknown" && (f.nocard || parsed.noCard)) ||
       (f.card === "true" && parsed.noCard) ||
       (f.card === "false" && parsed.require.card_required === true) ||
       (parsed.require.card_required === null && (f.nocard || parsed.noCard)) ||
       (parsed.require.card_required === null && f.card === "true") ||
       (parsed.require.card_required === true && f.card === "unknown") ||
       (parsed.require.card_required === null && f.card === "false") ||
       (parsed.require.card_required === false && f.card === "unknown")) ? "card"
    : ((f.free === "no" && parsed.freeOnly) ||
       (f.free === "yes" && parsed.noFreeOnly) ||
       (f.free === "yes" && parsed.trialOnly) ||
       (parsed.noFreeOnly && parsed.freeOnly)) ? "free"
    : (parsed.trialOnly && parsed.noTrial) ? "trial"
    : (f.commercial && parsed.require.commercial_use_free !== undefined &&
       parsed.require.commercial_use_free !== true) ? "commercial"
    : (f.notrain && parsed.require.trains_on_data_free !== undefined &&
       parsed.require.trains_on_data_free !== false) ? "train"
    : (f.noads && parsed.require.ads_free_tier !== undefined &&
       parsed.require.ads_free_tier !== false) ? "ads"
    : (f.nowatermark && parsed.require.watermark_free !== undefined &&
       parsed.require.watermark_free !== false) ? "watermark"
    : (f.commercial && parsed.require.commercial_use_free === false) ? "commercial"
    : (f.notrain && parsed.require.trains_on_data_free === true) ? "train"
    : (f.noads && parsed.require.ads_free_tier === true) ? "ads"
    : (f.nowatermark && parsed.require.watermark_free === true) ? "watermark"
    : (parsed.accessExact && f.access && f.access !== "all" &&
       !((f.access === "api" && ["api","both"].includes(parsed.accessExact)) ||
         (f.access === "app" && ["app","both"].includes(parsed.accessExact)) ||
         f.access === parsed.accessExact)) ? "access"
    : ((f.noexpire || parsed.noExpire) && parsed.trialOnly) ? "expiry"
    : ((f.noexpire || parsed.noExpire) && parsed.hasExpire) ? "expiry" : null);
  // Contradictory hard filters match NOTHING on every surface (web,
  // API, MCP): never a list beside a contradiction message.
  if (contradiction)
    return { list: [], rescued: false, base: [], parsed,
      hiddenUnknown: {}, hiddenUnknownTotal: 0, contradiction };
  if (parsed.noMatch) {
    // A stop-word query that is exactly a service name/id ("Make")
    // finds that service; other content-free queries still match 0.
    const exact = scored.filter((r) => norm(r.s.name || "") === parsed.raw ||
      String(r.s.id || "").replace(/-/g, " ") === parsed.raw);
    const list = exact.filter((r) => passesFilters(r.s, parsed, f, { ignoreCat: !!f.ignoreCat }))
      .map((r) => r.s);
    return { list, rescued: false, base: list, parsed, hiddenUnknown: {}, hiddenUnknownTotal: 0, contradiction };
  }
  const total = parsed.groups.length;
  const andMatch = (r) => total === 0 || r.matched === total;
  // Rescue (AND -> OR) requires a SPECIFIC matched group: a generic token
  // alone ("app", "ai", "platform"...) never manufactures closest matches.
  const specificMatch = (r) => parsed.groups.some((g, i) => !g.generic && r.groupScores[i] > 0);
  let rescued = false;
  let pool = scored.filter((r) => andMatch(r) && passesFilters(r.s, parsed, f, { ignoreCat: !!f.ignoreCat }));
  if (!pool.length && total > 1 && !f.noRescue) { // zero-result rescue: relax AND -> OR, also under a category chip (the category map counts the rescued pool, so a pill count is exactly what the click lists). Model-version queries rescue to the base model, labelled closest matches.
    pool = scored.filter((r) => r.matched > 0 && specificMatch(r) && passesFilters(r.s, parsed, f, { ignoreCat: !!f.ignoreCat }));
    rescued = pool.length > 0;
  }
  const inPool = (r) => (rescued ? (r.matched > 0 && specificMatch(r)) : andMatch(r));
  const basePool = scored.filter((r) =>
    inPool(r) && passesFilters(r.s, parsed, f, { ignoreNocard: true, ignoreCat: !!f.ignoreCat }));
  const requireEntries = Object.entries(parsed.require || {});
  const nocardActive = f.nocard || parsed.noCard;
  const decisionActive = f.commercial || f.notrain || f.noads || f.nowatermark;
  const hiddenUnknown = {};
  let hiddenUnknownTotal = 0;
  if (!f.includeUnknown && (requireEntries.length || nocardActive ||
      parsed.noExpire || parsed.hasExpire || f.noexpire || decisionActive)) {
    // Distinct services hidden ONLY because a decision value is unknown:
    // they fail now but would pass with include_unknown=1 (a confirmed
    // opposite value still fails that simulation, so it is never counted).
    // Per-field counts PARTITION that total (first unknown field in a
    // fixed order), so decision + no-expire counts always sum to the
    // distinct total instead of contradicting it.
    const fields = [];
    if (nocardActive) fields.push("card_required");
    for (const [k, v] of requireEntries) if (v !== null && !fields.includes(k)) fields.push(k);
    for (const [k, on] of [["commercial_use_free", f.commercial],
        ["trains_on_data_free", f.notrain], ["ads_free_tier", f.noads],
        ["watermark_free", f.nowatermark]])
      if (on && !fields.includes(k)) fields.push(k);
    if (parsed.noExpire || parsed.hasExpire || f.noexpire) fields.push("expires");
    for (const r of scored) {
      if (!inPool(r) || passesFilters(r.s, parsed, f, { ignoreCat: !!f.ignoreCat }) ||
          !passesFilters(r.s, parsed, f, { includeUnknown: true, ignoreCat: !!f.ignoreCat }))
        continue;
      hiddenUnknownTotal++;
      const k = fields.find((x) => x === "expires" ? !r.s.expires : r.s[x] === null);
      if (k) hiddenUnknown[k] = (hiddenUnknown[k] || 0) + 1;
    }
  }
  // Free tiers first: no-free services stay listed but below every free
  // match, unless the query is the service's own name (exact/starts-with),
  // so searching "midjourney" still finds Midjourney first.
  // Closed/winding-down listings sink below every open one (exact-name
  // search still finds them first); no-free open listings sit between.
  const wantsClosed = !parsed.excludeClosed &&
    /\b(cerrad\w*|clausurad\w*|cerro|cerraron|closed|shut down|winding|cierre)\b/.test(parsed.raw);
  const bucket = (r) => (r.nameBonus >= 500 || wantsClosed ? 3
    : offerRank(r.s) === 0 ? -1 : offerRank(r.s));
  // Bucket is a nudge, not a wall: a category/use-case match (75) in a
  // no-free listing (all ai-legal today) must outrank a body-text word
  // match (14) in a free listing, or "legal" buries every legal service.
  // Closed listings still sink hard unless searched by name/closed intent.
  const bucketW = (r) => bucket(r) === -1 ? -10000 : bucket(r) * 30;
  const rank = (a, b) =>
    (rescued ? (b.matched - a.matched) * 10000 : 0) +
    (bucketW(b) - bucketW(a)) +
    b.score - a.score;
  // Frontier quality is a tiebreak only: it never outranks a better
  // textual/category match, it only orders equal matches.
  pool.sort((a, b) => rank(a, b) ||
    ((b.s.quality_tier === "frontier" ? 1 : 0) - (a.s.quality_tier === "frontier" ? 1 : 0)) ||
    compareName(a.s, b.s));
  if (parsed.sortFreeFirst && (!f.sort || f.sort === "relevance"))
    pool.sort((a, b) => (bucket(b) - bucket(a)) || rank(a, b) || compareName(a.s, b.s));
  else if (f.sort === "name") pool.sort((a, b) => compareName(a.s, b.s));
  else if (f.sort === "verified") pool.sort((a,b)=>String(b.s.verified_at||"").localeCompare(String(a.s.verified_at||"")) || rank(a,b) || compareName(a.s, b.s));
  else if (f.sort === "free") {
    pool.sort((a,b)=>((wantsClosed ? 0 : offerRank(b.s) - offerRank(a.s))) || compareName(a.s, b.s));
  }
  return { list: pool.map((r) => r.s), rescued, base: basePool.map((r) => r.s), parsed, hiddenUnknown, hiddenUnknownTotal, contradiction };
}

return { norm, tokenize, stem, stemTokens, SYN, PHRASES, STOP, GENERIC,
  INTENT_FILTERS, INTENT_LABELS, parseQuery, decisionKeywords, indexService,
  scoreService, isNeverExpires, isTrialOffer, categoryLabel, useCaseLabel,
  CATEGORY_LABELS_ES, USE_LABELS_ES, CATEGORY_LABELS_EN, USE_LABELS_EN, accessLabel, TAXONOMY_LABELS,
  compareName, NAME_COLLATOR, passesFilters, coreSearch, isRealFree, offerRank, intentKeys,
  ISO_COUNTRIES, isIsoCountry, normalizeCountry };
})();
if (typeof module !== "undefined" && module.exports) module.exports = FQSearch;
if (typeof globalThis !== "undefined") globalThis.FQSearch = FQSearch;
