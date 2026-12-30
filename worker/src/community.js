// Competition rounds 11-12: weekly event, live badge, founding bonus,
// startup credits/deals with expiry, light social signal.
// Hard rules: votes/signals NEVER decide ranking, order, publication or
// scores; deals are labelled trial/credits (never "free tier"); expired
// deals are separated, never mixed with live ones.
import { SERVICES, CHANGES } from "./dataset.js";
import { badgeSvg } from "./lib.js";
const CORS = { "Access-Control-Allow-Origin": "*" };
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s,
  headers: { "Content-Type": "application/json", ...CORS } });
const BY_ID = new Map(SERVICES.map(s => [s.id, s]));
export const FOUNDING_BONUS = { slots: 3, bonus_days: 30, price_usdt: 29,
  note: "First 3 founding sponsors: 30 paid days + 30 bonus days in the same rotating slot, founding price locked 6 months, 50-click guarantee unchanged. Bonus never buys ranking, order or verdict." };
export function foundingBonus(foundingTaken) {
  const left = Math.max(0, FOUNDING_BONUS.slots - (foundingTaken || 0));
  return { ...FOUNDING_BONUS, founding_taken: foundingTaken || 0,
    bonus_slots_left: left, bonus_available: left > 0 };
}
// Weekly event: rank = verified published changes that ISO week only.
export function weeklyEvent(changes = CHANGES, now = new Date()) {
  const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
  const day = (d.getUTCDay() + 6) % 7; d.setUTCDate(d.getUTCDate() - day);
  const mon = d.toISOString().slice(0, 10);
  const sunD = new Date(d); sunD.setUTCDate(sunD.getUTCDate() + 6);
  const sun = sunD.toISOString().slice(0, 10);
  let items = changes.filter(c => c.date >= mon && c.date <= sun && c.type !== "flagged");
  let week = { start: mon, end: sun, current: true };
  if (!items.length) { // fall back to latest week with verified changes, labelled
    const latest = [...changes].filter(c => c.type !== "flagged")
      .sort((a, b) => b.date.localeCompare(a.date))[0];
    if (latest) return { ...weeklyEvent(changes, new Date(latest.date + "T12:00:00Z")),
      current: false, note: "No verified changes yet this week; showing the latest week with verified changes." };
  }
  const by = new Map();
  for (const c of items) {
    const e = by.get(c.service_id) || { service_id: c.service_id,
      service: BY_ID.get(c.service_id)?.name || c.service_id, verified_changes: 0, summaries: [] };
    e.verified_changes++; e.summaries.push(c.summary); by.set(c.service_id, e);
  }
  const rank = [...by.values()].sort((a, b) =>
    b.verified_changes - a.verified_changes || a.service.localeCompare(b.service))
    .map((e, i) => ({ rank: i + 1, ...e,
      page_url: `https://freequota.pages.dev/services/${e.service_id}/` }));
  return { week, total_verified_changes: items.length, rank,
    criterion: "Rank counts verified published changes only. Votes and social signals never decide rank, order or publication.",
    live_badge: "/api/community/weekly/badge.svg" };
}
export function weeklyBadge(ev = weeklyEvent()) {
  const top = ev.rank[0];
  const label = top ? `${ev.total_verified_changes} verified changes · top ${top.service}`
    : "no verified changes yet";
  return badgeSvg("freequota weekly", label.slice(0, 60), top ? "#2ea44f" : "#999");
}
// Startup credits / deals: derived only from verified dataset fields,
// labelled by kind, expiry explicit or "not stated", expired separated.
export function deals(services = SERVICES, today = new Date().toISOString().slice(0, 10)) {
  const out = [];
  for (const s of services) {
    const text = `${s.free_tier || ""} ${s.expires || ""}`;
    const kind = /startup/i.test(text) ? "startup-credits"
      : /trial/i.test(text) ? "trial"
      : /credits?/i.test(text) && !s.has_free_tier ? "one-time-credits" : null;
    if (!kind) continue;
    const m = text.match(/20\d\d-\d\d-\d\d/);
    const expiry = m ? m[0] : null;
    out.push({ service_id: s.id, service: s.name, kind,
      offer: s.free_tier, expires: s.expires || null, expiry_date: expiry,
      expired: expiry ? expiry < today : false,
      card_required: typeof s.card_required === "boolean" ? s.card_required : null,
      verified_at: s.verified_at, source_url: s.source_url,
      page_url: `https://freequota.pages.dev/services/${s.id}/` });
  }
  const live = out.filter(x => !x.expired)
    .sort((a, b) => (a.expiry_date || "9999").localeCompare(b.expiry_date || "9999")
      || a.service.localeCompare(b.service));
  return { live, expired: out.filter(x => x.expired),
    note: "Trials and one-time/startup credits are labelled as such and are never presented as a recurring free tier. Expiry date is shown when the official page states one; otherwise it is not stated, never guessed." };
}
export function validateSignal(body) {
  if (!body || !BY_ID.has(String(body.service_id || "")))
    return { error: "unknown service_id" };
  if (body.kind !== "useful") return { error: "kind must be 'useful'" };
  return { ok: true, service_id: String(body.service_id), kind: "useful" };
}
async function sha(t) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
}
async function ensure(env) {
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS social_signals(
    service_id TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL,
    dedupe_hash TEXT NOT NULL, created_at INTEGER NOT NULL,
    PRIMARY KEY(service_id,kind,day,dedupe_hash))`).run();
}
export async function handleCommunity(req, env, { now = Date.now() } = {}) {
  const url = new URL(req.url); const p = url.pathname;
  if (!p.startsWith("/api/community/")) return null;
  if (p === "/api/community/weekly" && req.method === "GET")
    return json(weeklyEvent(CHANGES, new Date(now)));
  if (p === "/api/community/weekly/badge.svg" && ["GET", "HEAD"].includes(req.method))
    return new Response(req.method === "HEAD" ? null
      : weeklyBadge(weeklyEvent(CHANGES, new Date(now))), { headers: {
      "Content-Type": "image/svg+xml", "Cache-Control": "public, max-age=3600", ...CORS } });
  if (p === "/api/community/deals" && req.method === "GET") return json(deals());
  if (p === "/api/community/founding" && req.method === "GET") {
    let taken = 0;
    try { taken = (await env.DB.prepare(
      "SELECT COUNT(*) c FROM sponsors WHERE founding=1 AND (status IN ('live','paid') OR (status='accepted' AND (reserved_until IS NULL OR reserved_until>?)))").bind(Date.now())
      .first())?.c || 0; } catch { /* sponsors table absent */ }
    return json(foundingBonus(taken));
  }
  if (p === "/api/community/signal" && req.method === "GET") {
    const id = url.searchParams.get("service_id") || "";
    if (!BY_ID.has(id)) return json({ error: "unknown service_id" }, 404);
    await ensure(env);
    const r = await env.DB.prepare(
      "SELECT COUNT(*) c FROM social_signals WHERE service_id=? AND kind='useful'")
      .bind(id).first();
    return json({ service_id: id, useful_signals: r?.c || 0,
      note: "Light social signal only; it never affects ranking, order, scores or publication." });
  }
  if (p === "/api/community/signal" && req.method === "POST") {
    if (req.headers.get("DNT") === "1") return json({ ok: true, ignored: "dnt" });
    const v = validateSignal(await req.json().catch(() => null));
    if (v.error) return json(v, 400);
    await ensure(env);
    const day = new Date(now).toISOString().slice(0, 10);
    const ip = req.headers.get("CF-Connecting-IP") || "unknown";
    const hash = await sha(`signal:${env.ANALYTICS_SALT || "freequota"}:${day}:${ip}`);
    const ins = await env.DB.prepare(
      "INSERT OR IGNORE INTO social_signals(service_id,kind,day,dedupe_hash,created_at) VALUES(?,?,?,?,?)")
      .bind(v.service_id, v.kind, day, hash, now).run();
    return json({ ok: true, counted: ins.meta.changes > 0,
      note: "One signal per visitor per service per day; never affects ranking or publication." });
  }
  return json({ error: "unknown community endpoint" }, 404);
}
