// Trust endpoints (Worker only):
//  * Provider seal: a badge a claimed listing may embed ONLY while its
//    claim passed domain proof AND carries a reconfirmation timestamp
//    inside the reconfirm window. It reads "provider-confirmed <date>"
//    (the reconfirmation date) and never uses the word reserved for
//    FreeQuota's own free-tier check of the official page. A seal buys
//    no ranking, order or score, exactly like the claim itself.
//  * Waze-style quick reports: one-tap options ("free tier gone",
//    "card now required", ...) stored for HUMAN review. A report never
//    edits the dataset, badges or ranking by itself; an admin accepts
//    or dismisses it in the queue, and any data change still goes
//    through the normal official-source check.
//  * Verifiable badge records: /badge/<id>/verify.json (and the seal's
//    verify.json) serve a canonical record plus its SHA-256 hash, so
//    anyone can recompute the hash over the exact canonical string and
//    confirm the record they were shown is the record that was hashed.
//    It is an integrity hash record, not a signature: no secret exists.
import { SERVICES } from "./dataset.js";
import { BADGE_SERVICES } from "./services-badge.js";
import { badgeSvg, timingSafeEqualStr } from "./lib.js";
import { claimState, currentClaim, domainMatchesService,
  ensureClaims, RECONFIRM_PERIOD_MS } from "./claim.js";

const WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
const SITE = "https://freequota.pages.dev";
const SERVICE_BY_ID = new Map(SERVICES.map(s => [s.id, s]));
const CORS = { "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret" };
const json = (o, s = 200, cache = false) => new Response(JSON.stringify(o),
  { status: s, headers: { "Content-Type": "application/json",
    ...(cache ? { "Cache-Control": "public, max-age=3600" } : {}), ...CORS } });
const svg = (body, status = 200) => new Response(body, { status, headers: {
  "Content-Type": "image/svg+xml",
  "Cache-Control": status >= 400 ? "no-store" : "public, max-age=3600", ...CORS } });
const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
async function sha(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}

// ---- Canonical hash record (pure) ----
// Stable stringify: object keys sorted at every depth, arrays in order,
// no whitespace. The served `canonical` string is exactly what was
// hashed, so verification needs no knowledge of this code.
export function canonicalJson(value) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map(canonicalJson).join(",") + "]";
  return "{" + Object.keys(value).sort()
    .map(k => JSON.stringify(k) + ":" + canonicalJson(value[k])).join(",") + "}";
}
export async function hashRecord(record) {
  const canonical = canonicalJson(record);
  return { algorithm: "sha-256", canonical, hash: await sha(canonical),
    how: "SHA-256 hex of the canonical string (UTF-8); recompute and compare with hash." };
}

// ---- Provider seal (pure core) ----
// Eligible only when ALL hold: claim status passed domain proof, a
// reconfirmation timestamp exists (set at activation, refreshed by the
// 1-click reconfirm), the claim is inside its reconfirm window (not
// stale/revoked/pending), and the claimed domain still matches the
// listing's current official domain.
export function providerSeal(service, claimRow, now = Date.now()) {
  if (!service) return { status: 404, eligible: false, state: "unknown",
    date: null, svg: badgeSvg("FreeQuota", "unknown service", "#999") };
  const state = claimState(claimRow, now);
  const eligible = !!claimRow && claimRow.status === "verified" &&
    Number.isFinite(claimRow.verified_at) &&
    Number.isFinite(claimRow.reconfirmed_at) &&
    claimRow.reconfirmed_at >= claimRow.verified_at &&
    claimRow.reconfirmed_at <= now + 5 * 60e3 &&
    ["verified", "reconfirm_due"].includes(state) &&
    !!claimRow.domain && domainMatchesService(claimRow.domain, service);
  if (eligible) {
    const date = dayOf(claimRow.reconfirmed_at);
    return { status: 200, eligible: true, state, date,
      domain: claimRow.domain, method: claimRow.method,
      reconfirm_due_at: new Date(claimRow.reconfirmed_at + RECONFIRM_PERIOD_MS).toISOString(),
      svg: badgeSvg("FreeQuota", `provider-confirmed ${date}`, "#2ea44f") };
  }
  const stale = state === "stale";
  return { status: 200, eligible: false, state, date: null, domain: null,
    method: null, reconfirm_due_at: null,
    svg: stale
      ? badgeSvg("FreeQuota", "provider confirmation stale", "#d4a017")
      : badgeSvg("FreeQuota", "not provider-confirmed", "#999") };
}
export function providerSealEmbed(serviceId) {
  const img = `${WORKER}/api/provider-seal/${serviceId}.svg`;
  return {
    html: `<a href="${SITE}/services/${serviceId}/"><img src="${img}" alt="FreeQuota provider-confirmed seal" height="20"></a>`,
    markdown: `[![FreeQuota provider-confirmed](${img})](${SITE}/services/${serviceId}/)`,
  };
}
async function sealRecord(service, claimRow, now) {
  const seal = providerSeal(service, claimRow, now);
  const record = { schema: "freequota.provider-seal/v1",
    service_id: service.id, service: service.name,
    provider_confirmed: seal.eligible,
    provider_confirmed_date: seal.date,
    domain: seal.domain, method: seal.method,
    reconfirm_due_at: seal.reconfirm_due_at,
    badge_url: `${WORKER}/api/provider-seal/${service.id}.svg`,
    verify_url: `${WORKER}/api/provider-seal/${service.id}/verify.json` };
  return { seal, record, hash_record: await hashRecord(record) };
}

// ---- Free-tier badge verify.json (pure core) ----
export async function badgeVerifyRecord(serviceId) {
  if (serviceId === "free-tier-verified" || serviceId === "free-tier-unknown") {
    const record = { schema: "freequota.badge-verify/v1", service_id: serviceId,
      service: null, has_free_tier: null, generic: true,
      badge_text: "free tier: unknown", checked_at: null, source_url: null,
      listing_url: SITE + "/", badge_url: `${WORKER}/badge/${serviceId}.svg`,
      verify_url: `${WORKER}/badge/${serviceId}/verify.json`,
      note: "Generic badge: it names no service and verifies nothing; use /badge/<service-id>.svg." };
    return { record, hash_record: await hashRecord(record) };
  }
  const entry = BADGE_SERVICES[serviceId];
  const service = SERVICE_BY_ID.get(serviceId);
  if (!entry || !service) return null;
  const record = { schema: "freequota.badge-verify/v1",
    service_id: serviceId, service: entry.name,
    has_free_tier: !!entry.free,
    badge_text: (entry.service_status === "closed" || entry.service_status === "winding_down")
      ? `free tier: ${entry.service_status.replace("_", " ")} · verified ${entry.verified_at || ""}`.trim()
      : entry.offer_type === "finite_free"
      ? `free tier: finite quota · verified ${entry.verified_at || ""}`.trim()
      : entry.free && entry.offer_type === "recurring_free"
      ? `free tier: verified ${entry.verified_at || ""}`.trim()
      : `free tier: none · verified ${entry.verified_at || ""}`.trim(),
    checked_at: entry.verified_at || null,
    source_url: service.source_url || null,
    listing_url: `${SITE}/services/${serviceId}/`,
    badge_url: `${WORKER}/badge/${serviceId}.svg`,
    verify_url: `${WORKER}/badge/${serviceId}/verify.json` };
  return { record, hash_record: await hashRecord(record) };
}

// ---- Waze-style quick reports ----
export const REPORT_OPTIONS = [
  { id: "still_correct", label: "Still correct" },
  { id: "free_tier_gone", label: "Free tier gone" },
  { id: "limits_changed", label: "Limits changed" },
  { id: "card_now_required", label: "Card now required" },
  { id: "price_changed", label: "Price changed" },
  { id: "link_broken", label: "Link broken" },
  { id: "other", label: "Something else" },
];
const REPORT_OPTION_IDS = new Set(REPORT_OPTIONS.map(o => o.id));
export const REPORT_RATE_LIMIT = 5; // per reporter per hour
export const REPORT_DAILY_CAP = 500; // stored reports per UTC day, all reporters
export const REPORT_DEDUPE_MS = 24 * 3600e3; // same reporter+service+option

export function validateReport(body, services = SERVICE_BY_ID) {
  if (!body || typeof body !== "object") return { error: "JSON body required" };
  // Honeypot (same trap-field convention as the site forms): a filled
  // trap means a bot; the handler answers ok and stores nothing.
  if (body.website != null && String(body.website).trim() !== "")
    return { honeypot: true };
  const service = services.get(String(body.service_id || ""));
  if (!service) return { error: "unknown service_id" };
  const option = String(body.option || "");
  if (!REPORT_OPTION_IDS.has(option))
    return { error: "option must be one of: " + [...REPORT_OPTION_IDS].join(", ") };
  const note = String(body.note ?? "").replace(/[\u0000-\u001f\u007f]/g, " ")
    .trim().replace(/\s+/g, " ");
  if (note.length > 280) return { error: "note too long (max 280 chars)" };
  let sourceUrl = null;
  if (body.source_url != null && String(body.source_url).trim() !== "") {
    let u;
    try { u = new URL(String(body.source_url)); } catch {
      return { error: "source_url must be an https URL" }; }
    if (u.protocol !== "https:" || u.username || u.password)
      return { error: "source_url must be an https URL without credentials" };
    sourceUrl = u.toString();
    if (sourceUrl.length > 500) return { error: "source_url too long" };
  }
  return { ok: true, service_id: service.id, option,
    note: note || null, source_url: sourceUrl };
}

const reportsReady = new WeakSet();
export async function ensureReports(env) {
  if (reportsReady.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS service_reports(
    id INTEGER PRIMARY KEY, service_id TEXT NOT NULL, option TEXT NOT NULL,
    note TEXT, source_url TEXT,
    status TEXT NOT NULL DEFAULT 'pending_review',
    reporter_hash TEXT NOT NULL, created_at INTEGER NOT NULL,
    reviewed_at INTEGER, review_note TEXT)`).run();
  await env.DB.prepare(`CREATE INDEX IF NOT EXISTS idx_service_reports_queue
    ON service_reports(status, created_at)`).run();
  await env.DB.prepare(`CREATE INDEX IF NOT EXISTS idx_service_reports_reporter
    ON service_reports(reporter_hash, created_at)`).run();
  reportsReady.add(env.DB);
}
export const REPORT_DDL = `-- optional migration (Worker also creates lazily)
CREATE TABLE IF NOT EXISTS service_reports(
  id INTEGER PRIMARY KEY, service_id TEXT NOT NULL, option TEXT NOT NULL,
  note TEXT, source_url TEXT,
  status TEXT NOT NULL DEFAULT 'pending_review', -- pending_review|accepted|dismissed
  reporter_hash TEXT NOT NULL, created_at INTEGER NOT NULL,
  reviewed_at INTEGER, review_note TEXT);
CREATE INDEX IF NOT EXISTS idx_service_reports_queue
  ON service_reports(status, created_at);
CREATE INDEX IF NOT EXISTS idx_service_reports_reporter
  ON service_reports(reporter_hash, created_at);`;

function isAdmin(req, env) {
  return !!env.SPONSOR_ADMIN_SECRET &&
    timingSafeEqualStr(req.headers.get("X-Admin-Secret") || "", env.SPONSOR_ADMIN_SECRET);
}
const adminGate = (req, env) => !env.SPONSOR_ADMIN_SECRET
  ? json({ error: "admin not configured" }, 503)
  : isAdmin(req, env) ? null : json({ error: "admin secret required" }, 401);

async function reportCreate(req, env, now) {
  const body = await req.json().catch(() => null);
  const v = validateReport(body);
  if (v.honeypot) return json({ ok: true, status: "pending_review" });
  if (v.error) return json({ error: v.error }, 400);
  await ensureReports(env);
  // Retention: reports (and their reporter hashes) live at most 395
  // days, the same ceiling as the analytics counters.
  await env.DB.prepare("DELETE FROM service_reports WHERE created_at<?")
    .bind(now - 395 * 86400e3).run();
  // Reporter identity is a salted hash whose salt rotates daily; the
  // raw IP is never stored. It exists only for rate limit + dedupe.
  const ip = req.headers.get("CF-Connecting-IP") || "?";
  const reporterHash = await sha("report:" +
    (env.ANALYTICS_SALT || env.IP_SALT || "freequota") + ":" + dayOf(now) + ":" + ip);
  const dupe = await env.DB.prepare(`SELECT id FROM service_reports
    WHERE reporter_hash=? AND service_id=? AND option=? AND created_at>?`)
    .bind(reporterHash, v.service_id, v.option, now - REPORT_DEDUPE_MS).first();
  if (dupe) return json({ ok: true, duplicate: true, status: "pending_review",
    note: "Already reported; it is in the human review queue." });
  const recent = await env.DB.prepare(
    "SELECT COUNT(*) c FROM service_reports WHERE reporter_hash=? AND created_at>?")
    .bind(reporterHash, now - 3600e3).first();
  if (recent.c >= REPORT_RATE_LIMIT)
    return json({ error: "rate limited, try later" }, 429);
  const today = await env.DB.prepare(
    "SELECT COUNT(*) c FROM service_reports WHERE created_at>=?")
    .bind(Date.parse(dayOf(now) + "T00:00:00Z")).first();
  if (today.c >= REPORT_DAILY_CAP)
    return json({ error: "daily report capacity reached, try tomorrow" }, 429);
  const ins = await env.DB.prepare(`INSERT INTO service_reports
    (service_id,option,note,source_url,status,reporter_hash,created_at)
    VALUES(?,?,?,?,'pending_review',?,?)`)
    .bind(v.service_id, v.option, v.note, v.source_url, reporterHash, now).run();
  return json({ ok: true, report_id: ins.meta.last_row_id,
    service_id: v.service_id, option: v.option, status: "pending_review",
    note: "Stored for human review against the official source; nothing changes automatically." }, 201);
}

export function reputationTier(accepted, dismissed) {
  const reviewed = accepted + dismissed;
  const score = reviewed ? Math.round(100 * accepted / reviewed) : null;
  const tier = reviewed < 3 ? "new" : score >= 80 ? "trusted" : score >= 50 ? "mixed" : "low";
  return { accepted, dismissed, reviewed, score, tier,
    note: "Reputation only orders the human review queue; it never edits data, ranking or badges by itself." };
}
export async function reporterReputation(env, reporterHash) {
  await ensureReports(env);
  const rows = (await env.DB.prepare(`SELECT status,COUNT(*) c FROM service_reports
    WHERE reporter_hash=? AND status IN ('accepted','dismissed') GROUP BY status`)
    .bind(reporterHash).all()).results;
  const m = Object.fromEntries(rows.map(r => [r.status, r.c]));
  return reputationTier(m.accepted || 0, m.dismissed || 0);
}
export const BADGE_UNDER_REVIEW_MIN_REPORTERS = 3;
export async function badgeReviewState(env, serviceId) {
  if (!env?.DB) return { service_id: serviceId, under_review: false, pending_reporters: 0 };
  try {
    await ensureReports(env);
    const row = await env.DB.prepare(`SELECT COUNT(DISTINCT reporter_hash) c
      FROM service_reports WHERE service_id=? AND status='pending_review'`)
      .bind(serviceId).first();
    const n = row?.c || 0;
    return { service_id: serviceId, under_review: n >= BADGE_UNDER_REVIEW_MIN_REPORTERS,
      pending_reporters: n, threshold: BADGE_UNDER_REVIEW_MIN_REPORTERS,
      note: "Under review means several independent reports await human checking against the official source; the verified badge text does not change until a human accepts a change." };
  } catch { return { service_id: serviceId, under_review: false, pending_reporters: 0 }; }
}
async function reportQueue(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureReports(env);
  const status = new URL(req.url).searchParams.get("status") || "pending_review";
  if (!["pending_review", "accepted", "dismissed"].includes(status))
    return json({ error: "status must be pending_review, accepted or dismissed" }, 400);
  const rows = (await env.DB.prepare(`SELECT id,service_id,option,note,source_url,
    status,created_at,reviewed_at,review_note,reporter_hash FROM service_reports
    WHERE status=? ORDER BY created_at,id LIMIT 100`).bind(status).all()).results;
  const reps = {};
  for (const r of rows) if (!(r.reporter_hash in reps))
    reps[r.reporter_hash] = await reporterReputation(env, r.reporter_hash);
  const sorted = [...rows].sort((a,b) => (reps[b.reporter_hash].score ?? 50) - (reps[a.reporter_hash].score ?? 50) || a.created_at - b.created_at);
  return json({ status, reports: sorted.map(r => ({ ...r, reporter_hash: undefined,
    reporter_reputation: reps[r.reporter_hash],
    service: SERVICE_BY_ID.get(r.service_id)?.name || r.service_id,
    created_at: new Date(r.created_at).toISOString(),
    reviewed_at: r.reviewed_at ? new Date(r.reviewed_at).toISOString() : null })) });
}

async function reportReview(req, env, now) {
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  const decision = String(body.decision || "");
  if (!["accepted", "dismissed"].includes(decision))
    return json({ error: "decision must be accepted or dismissed" }, 400);
  const note = String(body.review_note ?? "").trim().slice(0, 280) || null;
  await ensureReports(env);
  const upd = await env.DB.prepare(`UPDATE service_reports
    SET status=?, reviewed_at=?, review_note=?
    WHERE id=? AND status='pending_review'`)
    .bind(decision, now, note, Number(body.report_id)).run();
  if (!upd.meta.changes)
    return json({ error: "pending report not found" }, 404);
  return json({ ok: true, report_id: Number(body.report_id), status: decision,
    note: "Decision recorded. Accepting a report does not edit the dataset; any change still goes through the official-source check." });
}

// Router: returns a Response for the trust routes, else null.
export async function handleTrust(req, env, { now = Date.now() } = {}) {
  const url = new URL(req.url);
  const p = url.pathname;

  const sealSvg = p.match(/^\/api\/provider-seal\/([a-z0-9][a-z0-9-]*)\.svg$/);
  if (sealSvg && ["GET", "HEAD"].includes(req.method)) {
    const service = SERVICE_BY_ID.get(sealSvg[1]);
    const r = !service ? svg(providerSeal(null, null, now).svg, 404)
      : svg(...(await (async () => { await ensureClaims(env);
          const seal = providerSeal(service, await currentClaim(env, service.id), now);
          return [seal.svg, seal.status]; })()));
    return req.method === "HEAD"
      ? new Response(null, { status: r.status, headers: r.headers }) : r;
  }
  const sealJson = p.match(/^\/api\/provider-seal\/([a-z0-9][a-z0-9-]*)(?:\.json|\/verify\.json)$/);
  if (sealJson && req.method === "GET") {
    const service = SERVICE_BY_ID.get(sealJson[1]);
    if (!service) return json({ error: "unknown service_id" }, 404);
    await ensureClaims(env);
    const { seal, record, hash_record } =
      await sealRecord(service, await currentClaim(env, service.id), now);
    // Public state wording stays provider-confirmed language only.
    const publicState = seal.eligible
      ? (seal.state === "reconfirm_due" ? "provider_confirmed_reconfirm_due" : "provider_confirmed")
      : seal.state === "verified" ? "not_provider_confirmed" : seal.state;
    return json({ ...record, state: publicState,
      embed: providerSealEmbed(service.id), record, hash_record,
      note: "Provider-confirmed means the listing owner proved control of the service domain and reconfirmed it on that date. It is free, does not change ranking, and is not FreeQuota's own free-tier check." },
      200, true);
  }
  const badgeVerify = p.match(/^\/badge\/([a-z0-9][a-z0-9-]*)\/verify\.json$/);
  if (badgeVerify && req.method === "GET") {
    const out = await badgeVerifyRecord(badgeVerify[1]);
    if (!out) return json({ error: "unknown service_id" }, 404);
    return json({ ...out.record, record: out.record, hash_record: out.hash_record,
      note: "Recompute the SHA-256 of hash_record.canonical and compare with hash_record.hash to confirm this badge record is untampered." },
      200, true);
  }
  if (p === "/api/report/options" && req.method === "GET")
    return json({ options: REPORT_OPTIONS,
      note: "One-tap reports are stored for human review; nothing changes automatically." }, 200, true);
  if (p === "/api/report" && req.method === "POST") return reportCreate(req, env, now);
  const badgeStatus = p.match(/^\/badge\/([a-z0-9][a-z0-9-]*)\/status\.json$/);
  if (badgeStatus && req.method === "GET") {
    if (badgeStatus[1] === "free-tier-verified" || badgeStatus[1] === "free-tier-unknown")
      return json({ service_id: badgeStatus[1], generic: true, under_review: false,
        note: "Generic badge: it names no service and verifies nothing." }, 200, true);
    if (!BADGE_SERVICES[badgeStatus[1]]) return json({ error: "unknown service_id" }, 404);
    return json(await badgeReviewState(env, badgeStatus[1]), 200, true);
  }
  if (p === "/api/report/queue" && req.method === "GET") return reportQueue(req, env);
  if (p === "/api/report/review" && req.method === "POST") return reportReview(req, env, now);
  if (p.startsWith("/api/provider-seal/") || p.startsWith("/api/report"))
    return json({ error: "unknown trust endpoint" }, 404);
  return null;
}
