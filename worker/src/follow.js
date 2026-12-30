// Follow-a-service alerts: pure validation + payload logic (no I/O).
// Alerts fire ONLY for verified, published changes (data/changes.json
// via dataset.js CHANGES): never for pending flags or page noise.
import { validateEmail } from "./lib.js";
export const FOLLOW_CHANNELS = ["email", "webhook"];
const PRIVATE_HOST = /^(localhost|.*\.local|.*\.internal|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.|0\.|\[::1\])/i;

export function validateFollow(body, serviceIds) {
  if (!body || typeof body !== "object") return { error: "JSON body required" };
  const service_id = String(body.service_id || "");
  if (!serviceIds.has(service_id)) return { error: "unknown service_id" };
  const channel = String(body.channel || "email");
  if (!FOLLOW_CHANNELS.includes(channel)) return { error: "channel must be email or webhook" };
  if (body.consent !== true)
    return { error: "consent: true required (alerts only, unsubscribe in every message)" };
  const target = String(body.target || "").trim();
  if (channel === "email") {
    const v = validateEmail(target);
    if (v.error) return { error: v.error };
    return { ok: true, service_id, channel, target: v.email };
  }
  let u;
  try { u = new URL(target); } catch { return { error: "valid webhook URL required" }; }
  if (u.protocol !== "https:") return { error: "webhook must be https" };
  if (u.username || u.password) return { error: "webhook URL must not embed credentials" };
  if (PRIVATE_HOST.test(u.hostname)) return { error: "webhook host must be public" };
  if (target.length > 500) return { error: "webhook URL too long" };
  return { ok: true, service_id, channel, target: u.toString() };
}

// A change is alertable only when it is a verified published entry for
// a known service, with date and official source. Flagged/unverified
// entries never alert, even if one leaks into the dataset.
export function isAlertableChange(c, serviceIds, now = Date.now()) {
  if (!c || c.type === "flagged" || c.type === "correction" ||
      !serviceIds.has(c.service_id) ||
      !/^\d{4}-\d{2}-\d{2}$/.test(c.date || "") ||
      typeof c.summary !== "string" || !c.summary.length ||
      !/^https:\/\//.test(c.source_url || "")) return false;
  const d = new Date(c.date + "T00:00:00Z");
  // Real calendar date, not future-dated: corrections and future or
  // invalid dates never alert as provider changes.
  return !Number.isNaN(d.getTime()) &&
    d.toISOString().slice(0, 10) === c.date &&
    c.date <= new Date(now).toISOString().slice(0, 10);
}
export function changeKey(c) {
  return [c.service_id, c.date, c.summary].join("|");
}

// Before/after is passed through only when the verified record states
// it; otherwise the summary (which states what changed) plus the
// current verified facts. Nothing is invented.
export function alertPayload(c, service, unsubscribeUrl) {
  return {
    type: "freequota.verified_change",
    service_id: c.service_id,
    service: service?.name || c.service || c.service_id,
    date: c.date,
    summary: c.summary,
    before: c.before ?? null,
    after: c.after ?? null,
    current_verified: service ? {
      has_free_tier: service.has_free_tier,
      free_tier: service.free_tier,
      card_required: service.card_required, // true | false | null=unknown
      verified_at: service.verified_at,
    } : null,
    source_url: c.source_url,
    page_url: `https://freequota.pages.dev/services/${c.service_id}/`,
    unsubscribe_url: unsubscribeUrl,
  };
}
export function alertEmail(payload) {
  const subject = `FreeQuota: verified change — ${payload.service} (${payload.date})`;
  const cur = payload.current_verified;
  const lines = [
    `${payload.service}: a verified free-tier change was published on ${payload.date}.`,
    "",
    payload.summary,
    "",
  ];
  if (payload.before || payload.after) {
    if (payload.before) lines.push(`Before: ${payload.before}`);
    if (payload.after) lines.push(`After: ${payload.after}`);
    lines.push("");
  }
  if (cur) lines.push(
    `Now verified (${cur.verified_at}): ${cur.has_free_tier ? cur.free_tier : "no free tier"}`,
    `Card required: ${cur.card_required === null ? "unknown (official page silent)" : cur.card_required ? "yes" : "no"}`,
    "");
  lines.push(`Official source: ${payload.source_url}`,
    `Service page: ${payload.page_url}`, "",
    "You get this only because you followed this service on FreeQuota.",
    `Unsubscribe (one click, immediate): ${payload.unsubscribe_url}`,
    "", "— zorvanx, FreeQuota");
  return { subject, body: lines.join("\n") };
}
