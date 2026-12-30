// Notify-me email: double opt-in, outbox-only sending (Himalaya
// dispatch, like newsletter.js). One subscription = one service + one
// topic:
//   quarantine_resolution — the record's uncertain/dead/expired/stale
//     flags (snapshot at confirmation) have all cleared, or the
//     service left the dataset;
//   card_unknown — card_required was unknown (official page silent)
//     at confirmation and is now known (true or false);
//   service_change — a verified published change for the service.
// Nothing before the confirmation click, confirmation re-sends
// throttled, unconfirmed rows pruned after 30 days, unsubscribe
// deletes the row, alerts deduped by UNIQUE(subscriber, dedupe_key)
// so the cron poll can run queueNotifyAlerts() every tick safely.
// Only verified published changes alert (follow.js isAlertableChange);
// flagged/unverified entries never do. Tables are created lazily.
import { SERVICES, CHANGES } from "./dataset.js";
import { isAlertableChange, changeKey } from "./follow.js";
import { timingSafeEqualStr } from "./lib.js";

export const NOTIFY_TOPICS = ["quarantine_resolution", "card_unknown",
  "service_change"];
export const CONFIRM_RESEND_MIN_MS = 15 * 60e3; // anti mail-bomb throttle
export const PENDING_TTL_MS = 30 * 86400e3; // unconfirmed rows are pruned
export const STALE_DAYS = 90; // same threshold as scripts/quarantine.py
const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]+\.[^\s@]{2,}$/;
const SERVICE_IDS = new Set(SERVICES.map(s => s.id));
const SERVICE_BY_ID = new Map(SERVICES.map(s => [s.id, s]));
const WORKER_ORIGIN = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
const SITE = "https://freequota.pages.dev";
const DEAD_RE = /\b(shuts?\s+down|shutdown|retired|sunset|winding down|service end|discontinued|end of life)\b/i;

const CORS = { "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret" };
const json = (o, s = 200) => new Response(JSON.stringify(o),
  { status: s, headers: { "Content-Type": "application/json", ...CORS } });
async function sha(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}
const newToken = () => [...crypto.getRandomValues(new Uint8Array(32))]
  .map(x => x.toString(16).padStart(2, "0")).join("");
const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
const page = (title, text) => new Response(
  `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${title} | FreeQuota</title></head>` +
  `<body style="font-family:system-ui;max-width:560px;margin:40px auto;padding:0 16px">` +
  `<h1>${title}</h1><p>${text}</p><p><a href="${SITE}/quarantine/">FreeQuota quarantine</a></p></body></html>`,
  { headers: { "Content-Type": "text/html; charset=utf-8", ...CORS } });

// ---- Pure validation / state (no I/O) ----
export function validateNotify(body, serviceIds = SERVICE_IDS) {
  if (!body || typeof body !== "object") return { error: "JSON body required" };
  if (body.website) return { error: "invalid submission" }; // honeypot
  if (body.consent !== true)
    return { error: "consent: true required (notify-me email only, unsubscribe in every message)" };
  const email = String(body.email || "").trim().toLowerCase();
  if (email.length > 254 || !EMAIL_RE.test(email)) return { error: "valid email required" };
  const service_id = String(body.service_id || "");
  if (!serviceIds.has(service_id)) return { error: "unknown service_id" };
  const topic = String(body.topic || "quarantine_resolution");
  if (!NOTIFY_TOPICS.includes(topic))
    return { error: "topic must be one of: " + NOTIFY_TOPICS.join(", ") };
  const locale = body.locale == null ? "en" : String(body.locale);
  if (!["en", "es"].includes(locale)) return { error: "locale must be en or es" };
  return { ok: true, email, service_id, topic, locale };
}

// The quarantine flags a record carries, mirroring scripts/quarantine.py
// (minus conflicts/flagged changes, which the Worker dataset does not
// carry — those resolve via a verified service_change instead).
export function quarantineFlags(service, now = Date.now()) {
  if (!service) return ["removed"];
  const flags = [];
  const expires = typeof service.expires === "string" ? service.expires : "";
  if (DEAD_RE.test(expires)) flags.push("dead_or_ending");
  const verified = Date.parse(service.verified_at || "");
  if (!Number.isFinite(verified) || now - verified > STALE_DAYS * 86400e3)
    flags.push("stale");
  if (service.has_free_tier) {
    if (service.card_required == null) flags.push("card_unknown");
    if (service.expires == null) flags.push("expiry_unknown");
  }
  return flags;
}
export function snapshotOf(service, now = Date.now()) {
  return service ? {
    card_required: service.card_required ?? null,
    has_free_tier: !!service.has_free_tier,
    expires: service.expires ?? null,
    verified_at: service.verified_at || null,
    flags: quarantineFlags(service, now),
  } : { removed: true, flags: ["removed"] };
}

const TOPIC_TEXT = {
  en: { quarantine_resolution: "its quarantine status resolves",
    card_unknown: "its card requirement becomes known",
    service_change: "a verified change for it is published" },
  es: { quarantine_resolution: "se resuelva su estado de cuarentena",
    card_unknown: "se sepa si pide tarjeta",
    service_change: "se publique un cambio verificado suyo" },
};

export function confirmEmail(service, topic, confirmUrl, unsubscribeUrl, locale = "en") {
  const es = locale === "es";
  const name = service?.name || service?.id || "";
  const what = TOPIC_TEXT[es ? "es" : "en"][topic];
  return {
    subject: es ? `Confirma: avísame de ${name} en FreeQuota`
                : `Confirm: notify me about ${name} on FreeQuota`,
    body: [
      es ? `Pediste un aviso por correo cuando ${what} (${name}).`
         : `You asked for an email when ${what} (${name}).`,
      "",
      `${es ? "Confirmar" : "Confirm"}: ${confirmUrl}`,
      "",
      es ? "Si no fuiste tú, ignora este correo: sin confirmar no se envía nada y la solicitud se borra en 30 días."
         : "If this was not you, ignore this email: nothing is sent without confirmation and the request is deleted within 30 days.",
      `${es ? "Cancelar" : "Unsubscribe"}: ${unsubscribeUrl}`,
      "", "— zorvanx, FreeQuota",
    ].join("\n"),
  };
}

export function alertEmail({ service, topic, detail, unsubscribeUrl, locale = "en" }) {
  const es = locale === "es";
  const name = service?.name || service?.id || "";
  const lines = [detail, ""];
  if (service) {
    lines.push(es
      ? `Ahora verificado (${service.verified_at}): ${service.has_free_tier ? service.free_tier : "sin nivel gratuito"}`
      : `Now verified (${service.verified_at}): ${service.has_free_tier ? service.free_tier : "no free tier"}`);
    lines.push(es
      ? `Tarjeta: ${service.card_required == null ? "desconocida (la página oficial no dice nada)" : service.card_required ? "sí" : "no"}`
      : `Card required: ${service.card_required == null ? "unknown (official page silent)" : service.card_required ? "yes" : "no"}`);
    if (service.source_url)
      lines.push(`${es ? "Fuente oficial" : "Official source"}: ${service.source_url}`);
    lines.push(`${es ? "Ficha" : "Service page"}: ${SITE}/services/${service.id}/`, "");
  }
  lines.push(es
    ? "Recibes esto solo porque confirmaste este aviso en FreeQuota."
    : "You get this only because you confirmed this notification on FreeQuota.",
    `${es ? "Cancelar (un clic, inmediato)" : "Unsubscribe (one click, immediate)"}: ${unsubscribeUrl}`,
    "", "— zorvanx, FreeQuota");
  const subjects = {
    quarantine_resolution: es ? `FreeQuota: ${name} salió de cuarentena`
                              : `FreeQuota: ${name} left quarantine`,
    card_unknown: es ? `FreeQuota: ya se sabe si ${name} pide tarjeta`
                     : `FreeQuota: ${name} card requirement now known`,
    service_change: es ? `FreeQuota: cambio verificado en ${name}`
                       : `FreeQuota: verified change — ${name}`,
  };
  return { subject: subjects[topic], body: lines.join("\n") };
}

// ---- Storage (lazy DDL, same style as newsletter) ----
const ready = new WeakSet();
export async function ensureNotify(env) {
  if (ready.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS notify_subscribers(
    id INTEGER PRIMARY KEY, email TEXT NOT NULL,
    service_id TEXT NOT NULL, topic TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- pending|active
    token_hash TEXT NOT NULL, locale TEXT NOT NULL DEFAULT 'en',
    baseline TEXT, consent_at INTEGER NOT NULL, confirmed_at INTEGER,
    created_at INTEGER NOT NULL, last_confirm_sent_at INTEGER,
    UNIQUE(email, service_id, topic))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS notify_outbox(
    id INTEGER PRIMARY KEY, subscriber_id INTEGER NOT NULL,
    kind TEXT NOT NULL, -- confirm|alert
    dedupe_key TEXT, payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued', -- queued|sent
    created_at INTEGER NOT NULL, sent_at INTEGER,
    UNIQUE(subscriber_id, dedupe_key))`).run();
  ready.add(env.DB);
}
export const NOTIFY_DDL = `-- optional migration (Worker also creates lazily)
CREATE TABLE IF NOT EXISTS notify_subscribers(
  id INTEGER PRIMARY KEY, email TEXT NOT NULL, service_id TEXT NOT NULL,
  topic TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
  token_hash TEXT NOT NULL, locale TEXT NOT NULL DEFAULT 'en',
  baseline TEXT, consent_at INTEGER NOT NULL, confirmed_at INTEGER,
  created_at INTEGER NOT NULL, last_confirm_sent_at INTEGER,
  UNIQUE(email, service_id, topic));
CREATE TABLE IF NOT EXISTS notify_outbox(
  id INTEGER PRIMARY KEY, subscriber_id INTEGER NOT NULL, kind TEXT NOT NULL,
  dedupe_key TEXT, payload TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued', created_at INTEGER NOT NULL,
  sent_at INTEGER, UNIQUE(subscriber_id, dedupe_key));`;

const buckets = new Map();
async function rateLimited(req, env, limit) {
  const ip = req.headers.get("CF-Connecting-IP") || "?";
  const key = "notify:" + (await sha("ip:" + (env.ANALYTICS_SALT || env.IP_SALT || "freequota") +
    ":" + dayOf(Date.now()) + ":" + ip)) + ":" + Math.floor(Date.now() / 60000);
  const n = (buckets.get(key) || 0) + 1;
  if (buckets.size > 5000) buckets.clear();
  buckets.set(key, n);
  return n > limit;
}
function isAdmin(req, env) {
  return !!env.SPONSOR_ADMIN_SECRET &&
    timingSafeEqualStr(req.headers.get("X-Admin-Secret") || "", env.SPONSOR_ADMIN_SECRET);
}
const adminGate = (req, env) => !env.SPONSOR_ADMIN_SECRET
  ? json({ error: "admin not configured" }, 503)
  : isAdmin(req, env) ? null : json({ error: "admin secret required" }, 401);

async function signedUnsub(env, row) {
  const sig = await sha("notify-unsub:" + (env.ANALYTICS_SALT || "freequota") +
    ":" + row.id + ":" + row.token_hash);
  return `${WORKER_ORIGIN}/api/notify/unsubscribe?d=${row.id}.${sig}`;
}

async function subscribe(req, env, now) {
  const body = await req.json().catch(() => null);
  const v = validateNotify(body);
  if (v.error) return json({ error: v.error }, 400);
  if (await rateLimited(req, env, 10))
    return json({ error: "rate limited" }, 429);
  await ensureNotify(env);
  const existing = await env.DB.prepare(
    "SELECT * FROM notify_subscribers WHERE email=? AND service_id=? AND topic=?")
    .bind(v.email, v.service_id, v.topic).first();
  if (existing?.status === "active")
    return json({ ok: true, status: "active", already: true,
      note: "Already subscribed to this notification; unsubscribe is in every email." });
  if (existing && existing.last_confirm_sent_at &&
      now - existing.last_confirm_sent_at < CONFIRM_RESEND_MIN_MS)
    return json({ ok: true, status: "pending_confirmation", throttled: true,
      note: "A confirmation email was already queued recently; check the inbox (and spam) before retrying." });
  const token = newToken();
  let id;
  if (existing) {
    await env.DB.prepare(`UPDATE notify_subscribers SET token_hash=?, locale=?,
      consent_at=?, last_confirm_sent_at=? WHERE id=?`)
      .bind(await sha(token), v.locale, now, now, existing.id).run();
    id = existing.id;
  } else {
    const ins = await env.DB.prepare(`INSERT INTO notify_subscribers
      (email,service_id,topic,status,token_hash,locale,consent_at,created_at,last_confirm_sent_at)
      VALUES(?,?,?,'pending',?,?,?,?,?)`)
      .bind(v.email, v.service_id, v.topic, await sha(token), v.locale, now, now, now).run();
    id = ins.meta.last_row_id;
  }
  const origin = new URL(req.url).origin;
  const confirmUrl = `${origin}/api/notify/confirm?token=${token}`;
  const unsubUrl = `${origin}/api/notify/unsubscribe?token=${token}`;
  const service = SERVICE_BY_ID.get(v.service_id);
  await env.DB.prepare(`INSERT INTO notify_outbox(subscriber_id,kind,payload,created_at)
    VALUES(?,'confirm',?,?)`).bind(id, JSON.stringify({
      to: v.email, service_id: v.service_id, topic: v.topic,
      ...confirmEmail(service, v.topic, confirmUrl, unsubUrl, v.locale),
      confirm_url: confirmUrl, unsubscribe_url: unsubUrl,
      list_unsubscribe_post: true,
    }), now).run();
  return json({ ok: true, status: "pending_confirmation",
    note: "Confirmation email queued; notifications start only after you click the link in it." });
}

async function byToken(env, token) {
  if (!/^[0-9a-f]{64}$/.test(token || "")) return null;
  await ensureNotify(env);
  return env.DB.prepare("SELECT * FROM notify_subscribers WHERE token_hash=?")
    .bind(await sha(token)).first();
}

async function confirm(req, env, now) {
  const row = await byToken(env, new URL(req.url).searchParams.get("token"));
  if (!row) return page("Link not valid",
    "This confirmation link is unknown, expired, or was already used to unsubscribe.");
  // Baseline is taken at confirmation: alerts compare against the
  // record as it stood when the reader opted in, never before.
  const baseline = snapshotOf(SERVICE_BY_ID.get(row.service_id), now);
  await env.DB.prepare(`UPDATE notify_subscribers SET status='active',
    confirmed_at=COALESCE(confirmed_at,?), baseline=COALESCE(baseline,?)
    WHERE id=?`).bind(now, JSON.stringify(baseline), row.id).run();
  const service = SERVICE_BY_ID.get(row.service_id);
  return page("Notification confirmed",
    `We will email you when ${TOPIC_TEXT.en[row.topic]} (${service?.name || row.service_id}). ` +
    "Every email has a one-click unsubscribe that deletes your address.");
}

async function unsubscribe(req, env) {
  const url = new URL(req.url);
  let token = url.searchParams.get("token");
  if (!token && req.method === "POST")
    token = (await req.json().catch(() => ({}))).token || null;
  let row = await byToken(env, token);
  const d = url.searchParams.get("d") || "";
  if (!row && /^\d+\.[0-9a-f]{64}$/.test(d)) { // signed alert link
    await ensureNotify(env);
    const cand = await env.DB.prepare(
      "SELECT * FROM notify_subscribers WHERE id=?")
      .bind(Number(d.split(".")[0])).first();
    if (cand && timingSafeEqualStr(d.split(".")[1],
        await sha("notify-unsub:" + (env.ANALYTICS_SALT || "freequota") +
          ":" + cand.id + ":" + cand.token_hash))) row = cand;
  }
  if (row) {
    await env.DB.prepare("DELETE FROM notify_outbox WHERE subscriber_id=?")
      .bind(row.id).run();
    await env.DB.prepare("DELETE FROM notify_subscribers WHERE id=?")
      .bind(row.id).run();
  }
  if (req.method === "POST") return json({ ok: true, unsubscribed: !!row });
  return page("Unsubscribed", "Done. Your address was deleted; no more notifications.");
}

// Queue alerts for active subscribers. Idempotent: dedupe_key UNIQUE
// per subscriber, baselines advance after a resolution/card alert, and
// service_change only fires for verified changes dated on/after the
// confirmation day. Safe to call from every cron tick.
export async function queueNotifyAlerts(env,
    { now = Date.now(), changes = CHANGES, services = SERVICES } = {}) {
  await ensureNotify(env);
  await env.DB.prepare(`DELETE FROM notify_outbox WHERE subscriber_id IN
    (SELECT id FROM notify_subscribers WHERE status='pending' AND COALESCE(last_confirm_sent_at, created_at)<?)`)
    .bind(now - PENDING_TTL_MS).run();
  await env.DB.prepare(
    "DELETE FROM notify_subscribers WHERE status='pending' AND COALESCE(last_confirm_sent_at, created_at)<?")
    .bind(now - PENDING_TTL_MS).run();
  const byId = new Map(services.map(s => [s.id, s]));
  const ids = new Set(byId.keys());
  const subs = (await env.DB.prepare(
    "SELECT * FROM notify_subscribers WHERE status='active'").all()).results;
  let queued = 0;
  const queue = async (sub, dedupe, detail, service) => {
    const unsub = await signedUnsub(env, sub);
    const ins = await env.DB.prepare(`INSERT OR IGNORE INTO notify_outbox
      (subscriber_id,kind,dedupe_key,payload,created_at)
      VALUES(?,'alert',?,?,?)`).bind(sub.id, dedupe, JSON.stringify({
        to: sub.email, service_id: sub.service_id, topic: sub.topic,
        ...alertEmail({ service, topic: sub.topic, detail,
          unsubscribeUrl: unsub, locale: sub.locale || "en" }),
        unsubscribe_url: unsub, list_unsubscribe_post: true,
      }), now).run();
    queued += ins.meta.changes;
    return ins.meta.changes > 0;
  };
  for (const sub of subs) {
    const service = byId.get(sub.service_id) || null;
    const es = sub.locale === "es";
    const name = service?.name || sub.service_id;
    if (sub.topic === "service_change") {
      const since = dayOf(sub.confirmed_at || sub.created_at);
      for (const c of changes || []) {
        if (c.service_id !== sub.service_id || c.date < since ||
            !isAlertableChange(c, ids)) continue;
        const detail = es
          ? `${name}: se publicó un cambio verificado el ${c.date}. ${c.summary} Fuente: ${c.source_url}`
          : `${name}: a verified free-tier change was published on ${c.date}. ${c.summary} Source: ${c.source_url}`;
        await queue(sub, "change:" + changeKey(c), detail, service);
      }
      continue;
    }
    const baseline = JSON.parse(sub.baseline || "null") ||
      snapshotOf(service, now);
    if (sub.topic === "card_unknown") {
      if (baseline.card_required == null && service &&
          service.card_required != null) {
        const detail = es
          ? `${name}: la página oficial ya dice si pide tarjeta: ${service.card_required ? "sí pide tarjeta" : "no pide tarjeta"} (verificado el ${service.verified_at}).`
          : `${name}: the official page now states the card requirement: ${service.card_required ? "a card is required" : "no card required"} (verified ${service.verified_at}).`;
        if (await queue(sub,
            `card:${sub.service_id}:${service.card_required}:${service.verified_at}`,
            detail, service))
          await env.DB.prepare("UPDATE notify_subscribers SET baseline=? WHERE id=?")
            .bind(JSON.stringify(snapshotOf(service, now)), sub.id).run();
      }
      continue;
    }
    // quarantine_resolution
    const before = baseline.flags || [];
    const after = quarantineFlags(service, now);
    if (before.length && !after.length) {
      const detail = es
        ? `${name}: su ficha ya no lleva marcas de cuarentena (antes: ${before.join(", ")}; verificado el ${service.verified_at}).`
        : `${name}: its record no longer carries quarantine flags (was: ${before.join(", ")}; verified ${service.verified_at}).`;
      if (await queue(sub,
          `resolved:${sub.service_id}:${service.verified_at}`, detail, service))
        await env.DB.prepare("UPDATE notify_subscribers SET baseline=? WHERE id=?")
          .bind(JSON.stringify(snapshotOf(service, now)), sub.id).run();
    } else if (!service && !baseline.removed) {
      const detail = es
        ? `${sub.service_id}: el servicio salió del directorio de FreeQuota.`
        : `${sub.service_id}: the service was removed from the FreeQuota directory.`;
      if (await queue(sub, `removed:${sub.service_id}`, detail, null))
        await env.DB.prepare("UPDATE notify_subscribers SET baseline=? WHERE id=?")
          .bind(JSON.stringify(snapshotOf(null, now)), sub.id).run();
    }
  }
  return { subscribers: subs.length, queued };
}

async function outbox(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureNotify(env);
  if (req.method === "GET") {
    const rows = (await env.DB.prepare(
      "SELECT id,kind,dedupe_key,payload FROM notify_outbox WHERE status='queued' ORDER BY id LIMIT 100")
      .all()).results;
    return json({ outbox: rows.map(r => ({ id: r.id, kind: r.kind,
      dedupe_key: r.dedupe_key, ...JSON.parse(r.payload) })) });
  }
  const body = await req.json().catch(() => ({}));
  let marked = 0;
  for (const id of (body.sent_ids || []).filter(Number.isInteger)) {
    const upd = await env.DB.prepare(
      "UPDATE notify_outbox SET status='sent', sent_at=?, payload='{}' WHERE id=? AND status='queued'")
      .bind(Date.now(), id).run();
    marked += upd.meta.changes;
  }
  return json({ ok: true, marked });
}

async function stats(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureNotify(env);
  const rows = (await env.DB.prepare(
    "SELECT status,topic,COUNT(*) c FROM notify_subscribers GROUP BY status,topic").all()).results;
  const queued = await env.DB.prepare(
    "SELECT COUNT(*) c FROM notify_outbox WHERE status='queued'").first();
  return json({ subscribers: rows, outbox_queued: queued.c }); // counts only
}

// Router: returns a Response for /api/notify/*, else null.
export async function handleNotify(req, env, { now = Date.now() } = {}) {
  const url = new URL(req.url);
  const p = url.pathname;
  if (!p.startsWith("/api/notify/")) return null;
  if (p === "/api/notify/subscribe" && req.method === "POST") return subscribe(req, env, now);
  if (p === "/api/notify/confirm" && req.method === "GET") return confirm(req, env, now);
  if (p === "/api/notify/unsubscribe" && ["GET", "POST"].includes(req.method))
    return unsubscribe(req, env);
  if (p === "/api/notify/outbox" && ["GET", "POST"].includes(req.method))
    return outbox(req, env);
  if (p === "/api/notify/queue-alerts" && req.method === "POST") {
    const gate = adminGate(req, env); if (gate) return gate;
    return json({ ok: true, ...(await queueNotifyAlerts(env, { now })) });
  }
  if (p === "/api/notify/stats" && req.method === "GET") return stats(req, env);
  return json({ error: "unknown notify endpoint" }, 404);
}
