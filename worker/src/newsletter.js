// Weekly newsletter: double opt-in, one-click unsubscribe, outbox-only
// sending (Himalaya dispatch, like follow.js alerts). No spam rules:
// consent:true to subscribe, nothing before the confirmation click, at
// most one issue per ISO week, no issue at all in a week with zero
// verified changes, confirmation re-sends throttled, unsubscribe
// deletes the row. Only verified published changes (dataset CHANGES,
// type != flagged, official source) ever appear in an issue.
// Self-contained: parent wires handleNewsletter() into index.js routes
// (see data/NEWSLETTER-CLAIM.md). Tables are created lazily.
import { SERVICES, CHANGES } from "./dataset.js";
import { isAlertableChange } from "./follow.js";
import { timingSafeEqualStr, validateEmail } from "./lib.js";

export const NEWSLETTER_FREQUENCY = "weekly";
export const NEWSLETTER_CATEGORIES = [...new Set(SERVICES.map(s => s.category))].sort();
export const CONFIRM_RESEND_MIN_MS = 15 * 60e3; // anti mail-bomb throttle
export const PENDING_TTL_MS = 30 * 86400e3; // unconfirmed rows are pruned
export const MAX_ISSUE_CHANGES = 50;
const SERVICE_IDS = new Set(SERVICES.map(s => s.id));
const SERVICE_BY_ID = new Map(SERVICES.map(s => [s.id, s]));
const WORKER_ORIGIN = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
const SITE = "https://freequota.pages.dev";

const CORS = { "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret" };
const json = (o, s = 200) => new Response(JSON.stringify(o),
  { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...CORS } });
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
  `<h1>${title}</h1><p>${text}</p><p><a href="${SITE}/">FreeQuota</a></p></body></html>`,
  { headers: { "Content-Type": "text/html; charset=utf-8", ...CORS } });

// ---- Pure validation / issue building (no I/O) ----
export function validateSubscribe(body) {
  if (!body || typeof body !== "object") return { error: "JSON body required" };
  if (body.website) return { error: "invalid submission" }; // honeypot
  if (body.consent !== true)
    return { error: "consent: true required (one weekly email, unsubscribe in every issue)" };
  if (body.frequency != null && body.frequency !== NEWSLETTER_FREQUENCY)
    return { error: "frequency is weekly only" };
  const v = validateEmail(body.email);
  if (v.error) return { error: v.error };
  const email = v.email;
  let categories = [];
  if (body.categories != null) {
    if (!Array.isArray(body.categories))
      return { error: "categories must be an array of category ids" };
    categories = [...new Set(body.categories.map(c => String(c)))];
    // All 59 categories are selectable; selecting every one means "all"
    // (empty filter), not an error at an arbitrary 20 cap.
    if (categories.length > NEWSLETTER_CATEGORIES.length)
      return { error: `categories must be at most ${NEWSLETTER_CATEGORIES.length} category ids` };
    // Validate before the all-categories collapse: 58 valid + 1 bogus
    // must not silently become "all".
    const bad = categories.filter(c => !NEWSLETTER_CATEGORIES.includes(c));
    if (bad.length) return { error: "unknown categories: " + bad.join(", ") };
    if (categories.length === NEWSLETTER_CATEGORIES.length) categories = [];
  }
  const locale = body.locale == null ? "en" : String(body.locale);
  if (!["en", "es"].includes(locale)) return { error: "locale must be en or es" };
  return { ok: true, email, categories, locale };
}

// ISO-8601 week (Mon-Sun) containing `ms`, plus the previous completed
// week: the only week an issue is ever built for, so a mid-week cron
// can never send a partial issue and later changes are never lost.
export function isoWeek(ms) {
  const d = new Date(ms);
  const day = (d.getUTCDay() + 6) % 7; // Mon=0
  const monday = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - day);
  const thursday = new Date(monday + 3 * 86400e3);
  const yearStart = Date.UTC(thursday.getUTCFullYear(), 0, 1);
  const week = Math.ceil(((thursday - yearStart) / 86400e3 + 1) / 7);
  return { key: `${thursday.getUTCFullYear()}-W${String(week).padStart(2, "0")}`,
    start: monday, end: monday + 7 * 86400e3 - 1 };
}
export function previousIsoWeek(now) { return isoWeek(now - 7 * 86400e3); }

// Verified changes of one week, optionally narrowed to categories.
// Flagged/unverified entries never appear, even if one leaks in.
export function weeklyChanges(changes, week, categories = []) {
  const from = dayOf(week.start), to = dayOf(week.end);
  const seen = new Set();
  return (changes || [])
    .filter(c => isAlertableChange(c, SERVICE_IDS) && c.date >= from && c.date <= to)
    .filter(c => { const k = `${c.service_id}|${c.date}|${c.summary}`;
      if (seen.has(k)) return false; seen.add(k); return true; })
    .filter(c => !categories.length ||
      categories.includes(c.category || SERVICE_BY_ID.get(c.service_id)?.category))
    .sort((a, b) => a.date.localeCompare(b.date) ||
      String(a.service || a.service_id).localeCompare(String(b.service || b.service_id)) ||
      String(a.summary).localeCompare(String(b.summary)));
}

export function issueEmail(week, changes, unsubscribeUrl, locale = "en") {
  const es = locale === "es";
  const shown = changes.slice(0, MAX_ISSUE_CHANGES);
  const subject = es
    ? `FreeQuota semanal ${week.key}: ${changes.length} cambio(s) verificado(s) de planes gratuitos`
    : `FreeQuota weekly ${week.key}: ${changes.length} verified free-tier change(s)`;
  const lines = [
    es ? `Cambios verificados de planes gratuitos, ${dayOf(week.start)} a ${dayOf(week.end)}.`
       : `Verified free-tier changes, ${dayOf(week.start)} to ${dayOf(week.end)}.`,
    es ? "Cada entrada enlaza su fuente oficial. Sin anuncios ni posiciones pagadas."
       : "Every entry links its official source. No ads, no paid placement.",
    "",
  ];
  for (const c of shown) {
    lines.push(`- ${c.date} ${c.service || SERVICE_BY_ID.get(c.service_id)?.name || c.service_id}: ${c.summary}`);
    lines.push(`  ${es ? "Fuente" : "Source"}: ${c.source_url}`);
    lines.push(`  ${SITE}/services/${c.service_id}/`);
  }
  if (changes.length > shown.length)
    lines.push("", es ? `...y ${changes.length - shown.length} más: ${SITE}/changes/`
                      : `...and ${changes.length - shown.length} more: ${SITE}/changes/`);
  lines.push("", es
    ? "Recibes esto solo porque confirmaste la suscripción semanal de FreeQuota."
    : "You get this only because you confirmed the FreeQuota weekly subscription.",
    `${es ? "Cancelar suscripción (un clic, inmediato)" : "Unsubscribe (one click, immediate)"}: ${unsubscribeUrl}`,
    "", "— zorvanx, FreeQuota");
  return { subject, body: lines.join("\n") };
}

export function confirmEmail(confirmUrl, unsubscribeUrl, locale = "en") {
  const es = locale === "es";
  return {
    subject: es ? "Confirma tu suscripción semanal a FreeQuota"
                : "Confirm your FreeQuota weekly subscription",
    body: [
      es ? "Pediste el resumen semanal de cambios verificados de planes gratuitos (un correo por semana, solo si hubo cambios verificados)."
         : "You asked for the weekly digest of verified free-tier changes (one email a week, only when verified changes were published).",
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

// ---- Storage (lazy DDL, same style as follows) ----
const ready = new WeakSet();
export async function ensureNewsletter(env) {
  if (ready.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS newsletter_subscribers(
    id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'pending', -- pending|active
    token_hash TEXT NOT NULL, categories TEXT NOT NULL DEFAULT '[]',
    locale TEXT NOT NULL DEFAULT 'en',
    consent_at INTEGER NOT NULL, confirmed_at INTEGER,
    created_at INTEGER NOT NULL, last_confirm_sent_at INTEGER)`).run();
  const cols = new Set(((await env.DB.prepare(
    "PRAGMA table_info(newsletter_subscribers)").all()).results || []).map(r => r.name));
  for (const [n, ddl] of [["pending_categories", "TEXT"], ["pending_locale", "TEXT"],
      ["confirm_token_hash", "TEXT"], ["confirm_expires_at", "INTEGER"]])
    if (!cols.has(n))
      await env.DB.prepare(`ALTER TABLE newsletter_subscribers ADD COLUMN ${n} ${ddl}`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS newsletter_outbox(
    id INTEGER PRIMARY KEY, subscriber_id INTEGER NOT NULL,
    kind TEXT NOT NULL, -- confirm|issue
    issue_key TEXT, payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued', -- queued|sent
    created_at INTEGER NOT NULL, sent_at INTEGER,
    UNIQUE(subscriber_id, issue_key))`).run();
  ready.add(env.DB);
}
export const NEWSLETTER_DDL = `-- optional migration (Worker also creates lazily)
CREATE TABLE IF NOT EXISTS newsletter_subscribers(
  id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'pending', token_hash TEXT NOT NULL,
  categories TEXT NOT NULL DEFAULT '[]', locale TEXT NOT NULL DEFAULT 'en',
  consent_at INTEGER NOT NULL, confirmed_at INTEGER,
  created_at INTEGER NOT NULL, last_confirm_sent_at INTEGER);
CREATE TABLE IF NOT EXISTS newsletter_outbox(
  id INTEGER PRIMARY KEY, subscriber_id INTEGER NOT NULL, kind TEXT NOT NULL,
  issue_key TEXT, payload TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued', created_at INTEGER NOT NULL,
  sent_at INTEGER, UNIQUE(subscriber_id, issue_key));`;

const buckets = new Map();
async function rateLimited(req, env, scope, limit) {
  const ip = req.headers.get("CF-Connecting-IP") || "?";
  const key = scope + ":" + (await sha("ip:" + (env.ANALYTICS_SALT || env.IP_SALT || "freequota") +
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
  const sig = await sha("nl-unsub:" + (env.ANALYTICS_SALT || "freequota") +
    ":" + row.id + ":" + row.token_hash);
  return `${WORKER_ORIGIN}/api/newsletter/unsubscribe?d=${row.id}.${sig}`;
}

async function subscribe(req, env, now) {
  const body = await req.json().catch(() => null);
  const v = validateSubscribe(body);
  if (v.error) return json({ error: v.error }, 400);
  if (await rateLimited(req, env, "newsletter", 10))
    return json({ error: "rate limited" }, 429);
  await ensureNewsletter(env);
  const existing = await env.DB.prepare(
    "SELECT * FROM newsletter_subscribers WHERE email=?").bind(v.email).first();
  if (existing?.status === "active") {
    // Resubscribe with new preferences: do not ignore them, and do not
    // apply them pre-auth either. Queue a confirmation; prefs apply
    // only when the inbox owner clicks (confirm token, 7-day expiry).
    const curCats = JSON.parse(existing.categories || "[]");
    const same = JSON.stringify([...curCats].sort()) ===
        JSON.stringify([...v.categories].sort()) &&
      (existing.locale || "en") === v.locale;
    if (same) return json({ ok: true, status: "active", already: true,
      note: v.locale==="es"?"Ya estás suscrito; máximo un correo semanal, solo con cambios verificados.":"Already subscribed; one issue a week at most, only with verified changes." });
    if (existing.last_confirm_sent_at &&
        now - existing.last_confirm_sent_at < CONFIRM_RESEND_MIN_MS) {
      // Newest preferences win even while the email is throttled:
      // silently keeping the older pending prefs lost the change.
      await env.DB.prepare(`UPDATE newsletter_subscribers SET
        pending_categories=?, pending_locale=?, confirm_expires_at=? WHERE id=?`)
        .bind(JSON.stringify(v.categories), v.locale, now + 7 * 86400e3, existing.id).run();
      return json({ ok: true, status: "active", throttled: true,
        note: v.locale==="es"?"Ya se envió un correo de confirmación hace poco; tus preferencias nuevas están guardadas y se aplican al abrir ese enlace.":"A preference-confirmation email was already queued recently; your newest preferences are saved and apply when you click that link." });
    }
    const token = newToken();
    await env.DB.prepare(`UPDATE newsletter_subscribers SET pending_categories=?,
      pending_locale=?, confirm_token_hash=?, confirm_expires_at=?,
      last_confirm_sent_at=? WHERE id=?`)
      .bind(JSON.stringify(v.categories), v.locale, await sha(token),
        now + 7 * 86400e3, now, existing.id).run();
    const origin = new URL(req.url).origin;
    const confirmUrl = `${origin}/api/newsletter/confirm?token=${token}`;
    const unsubUrl = await signedUnsub(env, existing);
    await env.DB.prepare(`INSERT INTO newsletter_outbox(subscriber_id,kind,payload,created_at)
      VALUES(?,'confirm',?,?)`).bind(existing.id, JSON.stringify({
        to: v.email, ...confirmEmail(confirmUrl, unsubUrl, v.locale),
        confirm_url: confirmUrl, unsubscribe_url: unsubUrl,
        list_unsubscribe_post: true,
      }), now).run();
    return json({ ok: true, status: "pending_confirmation",
      note: v.locale==="es"?"Cambio de preferencias pendiente de confirmación; las actuales siguen hasta que abras el enlace.":"Preference change queued for confirmation; current preferences stay until you click the link." });
  }
  if (existing && existing.last_confirm_sent_at &&
      now - existing.last_confirm_sent_at < CONFIRM_RESEND_MIN_MS) {
    await env.DB.prepare(`UPDATE newsletter_subscribers SET pending_categories=?,
      pending_locale=?, consent_at=?, confirm_expires_at=? WHERE id=?`)
      .bind(JSON.stringify(v.categories), v.locale, now, now + 7 * 86400e3, existing.id).run();
    return json({ ok: true, status: "pending_confirmation", throttled: true,
      note: v.locale==="es"?"Ya se envió un correo de confirmación hace poco; tus preferencias nuevas están guardadas. Revisa tu bandeja (y spam) antes de reintentar.":"A confirmation email was already queued recently; your newest preferences are saved. Check the inbox (and spam) before retrying." });
  }
  const token = newToken();
  let id;
  if (existing) {
    await env.DB.prepare(`UPDATE newsletter_subscribers SET token_hash=?,
      consent_at=?, last_confirm_sent_at=?, confirm_token_hash=?,
      confirm_expires_at=?, pending_categories=?, pending_locale=? WHERE id=?`)
      .bind(await sha(token), now, now,
        await sha(token), now + 7 * 86400e3,
        JSON.stringify(v.categories), v.locale, existing.id).run();
    id = existing.id;
  } else {
    const ins = await env.DB.prepare(`INSERT INTO newsletter_subscribers
      (email,status,token_hash,categories,locale,consent_at,created_at,last_confirm_sent_at,
       confirm_token_hash,confirm_expires_at)
      VALUES(?,'pending',?,?,?,?,?,?,?,?)`)
      .bind(v.email, await sha(token), JSON.stringify(v.categories), v.locale, now, now, now,
        await sha(token), now + 7 * 86400e3).run();
    id = ins.meta.last_row_id;
  }
  const origin = new URL(req.url).origin;
  const confirmUrl = `${origin}/api/newsletter/confirm?token=${token}`;
  const unsubUrl = `${origin}/api/newsletter/unsubscribe?token=${token}`;
  await env.DB.prepare(`INSERT INTO newsletter_outbox(subscriber_id,kind,payload,created_at)
    VALUES(?,'confirm',?,?)`).bind(id, JSON.stringify({
      to: v.email, ...confirmEmail(confirmUrl, unsubUrl, v.locale),
      confirm_url: confirmUrl, unsubscribe_url: unsubUrl,
      list_unsubscribe_post: true,
    }), now).run();
  return json({ ok: true, status: "pending_confirmation",
    note: v.locale==="es"?"Correo de confirmación enviado; el resumen semanal empieza solo cuando abras el enlace.":"Confirmation email queued; the weekly digest starts only after you click the link in it." });
}

async function byToken(env, token) {
  if (!/^[0-9a-f]{64}$/.test(token || "")) return null;
  await ensureNewsletter(env);
  return env.DB.prepare("SELECT * FROM newsletter_subscribers WHERE token_hash=?")
    .bind(await sha(token)).first();
}

async function confirm(req, env, now) {
  let token = new URL(req.url).searchParams.get("token");
  if (req.method === "POST") {
    const form = await req.formData().catch(() => null);
    token = String(form?.get("token") || token || "");
  }
  await ensureNewsletter(env);
  let row = null;
  if (/^[0-9a-f]{64}$/.test(token || ""))
    row = await env.DB.prepare(
      "SELECT * FROM newsletter_subscribers WHERE confirm_token_hash=?")
      .bind(await sha(token)).first();
  const es = (row?.pending_locale || row?.locale) === "es";
  if (!row) return page("Link not valid",
    "This confirmation link is unknown, expired, or was already used to unsubscribe.");
  const expires = row.confirm_expires_at ??
    (row.last_confirm_sent_at ? row.last_confirm_sent_at + 7 * 86400e3 : null);
  if (expires != null && now > expires)
    return page(es ? "Enlace vencido" : "Link expired",
      es ? "Este enlace de confirmación venció (7 días). Suscríbete otra vez para recibir uno nuevo."
         : "This confirmation link expired (7 days). Subscribe again to get a fresh one.");
  if (req.method === "GET")
    return page(es ? "Confirmar suscripción" : "Confirm subscription",
      `<form method="POST" action="/api/newsletter/confirm">` +
      `<input type="hidden" name="token" value="${token}">` +
      `<button type="submit">${es ? "Confirmar" : "Confirm"}</button></form>`);
  await env.DB.prepare(`UPDATE newsletter_subscribers SET status='active',
    confirmed_at=COALESCE(confirmed_at,?),
    categories=COALESCE(pending_categories,categories),
    locale=COALESCE(pending_locale,locale),
    pending_categories=NULL, pending_locale=NULL,
    confirm_token_hash=NULL, confirm_expires_at=NULL WHERE id=?`)
    .bind(now, row.id).run();
  return page(es ? "Suscripción confirmada" : "Subscribed",
    es ? "Máximo un correo semanal, solo cuando haya cambios verificados de niveles gratuitos, cada uno con su fuente oficial. Cada correo tiene baja en un clic que borra tu dirección."
       : "One email a week at most, only when verified free-tier changes were published, each with its official source. Every issue has a one-click unsubscribe that deletes your address.");
}

async function unsubscribe(req, env) {
  const url = new URL(req.url);
  let token = url.searchParams.get("token");
  if (!token && req.method === "POST")
    token = (await req.json().catch(() => ({}))).token || null;
  let row = await byToken(env, token);
  const d = url.searchParams.get("d") || "";
  if (!row && /^\d+\.[0-9a-f]{64}$/.test(d)) { // signed issue link
    await ensureNewsletter(env);
    const cand = await env.DB.prepare(
      "SELECT * FROM newsletter_subscribers WHERE id=?")
      .bind(Number(d.split(".")[0])).first();
    if (cand && timingSafeEqualStr(d.split(".")[1],
        await sha("nl-unsub:" + (env.ANALYTICS_SALT || "freequota") +
          ":" + cand.id + ":" + cand.token_hash))) row = cand;
  }
  if (row && req.method === "GET") {
    // Mail scanners prefetch GET links: never delete on GET. Show a
    // button; POST (incl. List-Unsubscribe-Post) deletes.
    const keep = d ? `d=${encodeURIComponent(d)}` :
      `token=${encodeURIComponent(token || "")}`;
    const es = (row.pending_locale || row.locale) === "es";
    return page(es ? "¿Cancelar la suscripción?" : "Unsubscribe?",
      `<form method="POST" action="/api/newsletter/unsubscribe?${keep}">` +
      `<button type="submit">${es ? "Cancelar y borrar mi dirección" : "Unsubscribe and delete my address"}</button></form>`);
  }
  if (row) {
    await env.DB.prepare("DELETE FROM newsletter_outbox WHERE subscriber_id=?")
      .bind(row.id).run();
    await env.DB.prepare("DELETE FROM newsletter_subscribers WHERE id=?")
      .bind(row.id).run();
  }
  // One-click POST (List-Unsubscribe-Post) and plain GET both land here;
  // unknown tokens also succeed so links never leak who is subscribed.
  if (req.method === "POST") return json({ ok: true, unsubscribed: !!row });
  return page("Unsubscribed",
    "Done. Your address was deleted; no more weekly issues.");
}

// Queue last completed ISO week's issue for every active subscriber who
// confirmed before that week ended (no stale backfill for new joiners)
// and whose category filter matches at least one change. Zero verified
// changes = zero email. Dedupe: UNIQUE(subscriber_id, issue_key), so
// running this from every cron tick is safe and sends at most once.
export async function queueWeeklyIssue(env, { now = Date.now(), changes = CHANGES } = {}) {
  await ensureNewsletter(env);
  // Prune by last confirmation attempt, not row creation: a pending
  // row re-requested yesterday is not 30 days stale.
  await env.DB.prepare(`DELETE FROM newsletter_outbox WHERE subscriber_id IN
    (SELECT id FROM newsletter_subscribers WHERE status='pending'
     AND COALESCE(last_confirm_sent_at, created_at)<?)`)
    .bind(now - PENDING_TTL_MS).run();
  await env.DB.prepare(
    `DELETE FROM newsletter_subscribers WHERE status='pending'
     AND COALESCE(last_confirm_sent_at, created_at)<?`)
    .bind(now - PENDING_TTL_MS).run();
  // Queue the last EIGHT completed weeks, oldest first: with the
  // one-issue-per-7-days guard, newest-first starved older catch-up
  // weeks until they fell out of the window and were lost. Oldest
  // first drains the backlog one issue per week per subscriber.
  // UNIQUE(subscriber_id, issue_key) dedupes every re-run.
  const issues = [];
  let totalQueued = 0;
  for (let back = 8; back >= 1; back--) {
    const week = isoWeek(now - back * 7 * 86400e3);
    const all = weeklyChanges(changes, week);
    if (!all.length) { issues.push({ issue_key: week.key, changes: 0, queued: 0,
      skipped: "no verified changes" }); continue; }
    const subs = (await env.DB.prepare(
      "SELECT * FROM newsletter_subscribers WHERE status='active' AND confirmed_at<=?")
      .bind(week.end).all()).results;
    let queued = 0;
    for (const s of subs) {
      // Catch-up never sends 4 issues at once: at most one issue
      // queued per subscriber in any 7-day window.
      const recentIssue = await env.DB.prepare(
        "SELECT id FROM newsletter_outbox WHERE subscriber_id=? AND kind='issue' AND created_at>? LIMIT 1")
        .bind(s.id, now - 7 * 86400e3).first();
      if (recentIssue) continue;
      const cats = JSON.parse(s.categories || "[]");
      const mine = weeklyChanges(changes, week, cats);
      if (!mine.length) continue;
      const unsub = await signedUnsub(env, s);
      const ins = await env.DB.prepare(`INSERT OR IGNORE INTO newsletter_outbox
        (subscriber_id,kind,issue_key,payload,created_at) VALUES(?,'issue',?,?,?)`)
        .bind(s.id, week.key, JSON.stringify({
          to: s.email, issue_key: week.key, change_count: mine.length,
          ...issueEmail(week, mine, unsub, s.locale || "en"),
          unsubscribe_url: unsub, list_unsubscribe_post: true,
        }), now).run();
      queued += ins.meta.changes;
    }
    totalQueued += queued;
    issues.push({ issue_key: week.key, changes: all.length,
      subscribers: subs.length, queued });
  }
  const latest = issues[issues.length - 1];
  return { ...latest, queued: totalQueued, issues };
}

async function outbox(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureNewsletter(env);
  if (req.method === "GET") {
    const rows = (await env.DB.prepare(
      "SELECT id,kind,issue_key,payload FROM newsletter_outbox WHERE status='queued' ORDER BY id LIMIT 100")
      .all()).results;
    return json({ outbox: rows.map(r => ({ id: r.id, kind: r.kind,
      issue_key: r.issue_key, ...JSON.parse(r.payload) })) });
  }
  const body = await req.json().catch(() => ({}));
  let marked = 0;
  for (const id of (body.sent_ids || []).filter(Number.isInteger)) {
    const upd = await env.DB.prepare(
      "UPDATE newsletter_outbox SET status='sent', sent_at=?, payload='{}' WHERE id=? AND status='queued'")
      .bind(Date.now(), id).run();
    marked += upd.meta.changes;
  }
  return json({ ok: true, marked });
}

async function stats(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureNewsletter(env);
  const rows = (await env.DB.prepare(
    "SELECT status,COUNT(*) c FROM newsletter_subscribers GROUP BY status").all()).results;
  const queued = await env.DB.prepare(
    "SELECT COUNT(*) c FROM newsletter_outbox WHERE status='queued'").first();
  return json({ subscribers: Object.fromEntries(rows.map(r => [r.status, r.c])),
    outbox_queued: queued.c }); // counts only, never an address list
}

// Router: returns a Response for /api/newsletter/*, else null.
export async function handleNewsletter(req, env, { now = Date.now() } = {}) {
  const url = new URL(req.url);
  const p = url.pathname;
  if (!p.startsWith("/api/newsletter/")) return null;
  if (p === "/api/newsletter/subscribe" && req.method === "POST") return subscribe(req, env, now);
  if (p === "/api/newsletter/confirm" && ["GET", "POST"].includes(req.method)) return confirm(req, env, now);
  if (p === "/api/newsletter/unsubscribe" && ["GET", "POST"].includes(req.method))
    return unsubscribe(req, env);
  if (p === "/api/newsletter/outbox" && ["GET", "POST"].includes(req.method))
    return outbox(req, env);
  if (p === "/api/newsletter/queue-weekly" && req.method === "POST") {
    const gate = adminGate(req, env); if (gate) return gate;
    return json({ ok: true, ...(await queueWeeklyIssue(env, { now })) });
  }
  if (p === "/api/newsletter/stats" && req.method === "GET") return stats(req, env);
  return json({ error: "unknown newsletter endpoint" }, 404);
}
