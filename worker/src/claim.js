// Claim your listing (free): a service owner proves control of the
// service's own domain by DNS TXT, an inbox on that domain, or a badge
// embed on that domain, then gets a completeness badge, 1-click
// reconfirmation, an owner report and a correction-suggestion channel.
// Hard rules, enforced in code below:
//  * Claiming is free and buys nothing: no ranking, order, score or
//    "verified" wording is ever sold or granted by a claim. The
//    free-tier "verified <date>" badge stays tied to FreeQuota's own
//    check of the official page; a claim only ever says "owner-claimed"
//    and only after domain verification actually passed.
//  * Suggestions from owners are stored for human review; nothing an
//    owner submits edits the dataset, ranking or badges automatically.
// Self-contained: parent wires handleClaim() into index.js routes
// (see data/NEWSLETTER-CLAIM.md). Tables are created lazily.
// NOTE: /api/claim already exists (donation claim) — these routes live
// under /api/service-claim/* on purpose.
import { SERVICES, CHANGES } from "./dataset.js";
import { badgeSvg, timingSafeEqualStr } from "./lib.js";

export const CLAIM_METHODS = ["dns_txt", "email_domain", "badge_embed"];
export const CLAIM_PENDING_TTL_MS = 7 * 86400e3;
export const RECONFIRM_PERIOD_MS = 90 * 86400e3; // owner re-confirms quarterly
export const RECONFIRM_GRACE_MS = 30 * 86400e3; // then badge drops to stale
export const SUGGESTABLE_FIELDS = ["tagline", "free_tier", "card_required",
  "expires", "paid_from", "url", "source_url", "category", "access_type"];
const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]+\.[^\s@]{2,}$/;
const SERVICE_BY_ID = new Map(SERVICES.map(s => [s.id, s]));
const SITE = "https://freequota.pages.dev";
// Common multi-label public suffixes (registrable domain = suffix + 1).
// Shared-platform suffixes matter most: without github.io/pages.dev/etc.
// a service on foo.github.io would make github.io itself "acceptable"
// and every other tenant (evil.github.io) could claim the listing.
const MULTI_SUFFIX = new Set(["co.uk", "org.uk", "ac.uk", "gov.uk", "sch.uk",
  "nhs.uk", "police.uk", "com.au", "net.au", "org.au", "gov.au", "edu.au",
  "asn.au", "id.au", "co.nz", "org.nz", "net.nz", "ac.nz", "govt.nz",
  "com.br", "net.br", "org.br", "gov.br", "com.mx", "org.mx", "com.ar",
  "net.ar", "org.ar", "co.jp", "or.jp", "ne.jp", "ac.jp", "go.jp",
  "co.kr", "or.kr", "ne.kr", "com.cn", "net.cn", "org.cn", "gov.cn",
  "edu.cn", "com.tw", "org.tw", "net.tw", "com.hk", "org.hk", "net.hk",
  "com.sg", "org.sg", "net.sg", "co.in", "firm.in", "net.in", "org.in",
  "gen.in", "ind.in", "gov.in", "ac.in", "com.co", "net.co", "org.co",
  "com.pe", "org.pe", "com.ve", "co.za", "org.za", "net.za", "gov.za",
  "com.eg", "com.ng", "org.ng", "com.pk", "org.pk", "com.bd", "com.np",
  "com.lk", "co.id", "or.id", "ac.id", "co.th", "or.th", "ac.th",
  "com.my", "org.my", "net.my", "com.ph", "org.ph", "net.ph", "com.vn",
  "net.vn", "org.vn", "com.tr", "org.tr", "net.tr", "com.ua", "net.ua",
  "org.ua", "net.ru", "org.ru", "co.il", "org.il", "ac.il", "gov.il",
  "com.sa", "com.ae", "com.qa", "com.kw", "com.bh", "com.om", "com.jo",
  "com.lb", "com.ec", "com.py", "com.uy", "com.bo", "com.gt", "com.do",
  "com.cu", "com.jm", "com.tt", "co.ke", "or.ke", "co.tz", "co.ug",
  "com.gh", "com.et", "com.kh", "com.mm", "com.np", "co.cr", "com.pa",
  "com.sv", "com.ni", "com.hn", "com.pr",
  // Shared hosting / tenant platforms: control of one tenant subdomain
  // proves nothing about another tenant, or about the platform domain.
  "github.io", "gitlab.io", "pages.dev", "workers.dev", "vercel.app",
  "netlify.app", "herokuapp.com", "appspot.com", "firebaseapp.com",
  "web.app", "azurewebsites.net", "cloudfront.net", "s3.amazonaws.com",
  "blogspot.com", "wordpress.com", "typepad.com", "tumblr.com",
  "githubusercontent.com", "gitlab.io", "bitbucket.io", "surge.sh",
  "fly.dev", "railway.app", "render.com", "onrender.com", "deno.dev",
  "replit.app", "repl.co", "glitch.me", "pythonanywhere.com",
  "streamlit.app", "hf.space", "gradio.live", "ngrok.io", "ngrok-free.app",
  "trycloudflare.com", "r2.dev", "b-cdn.net", "fastly.net",
  "azureedge.net", "cloudapp.net", "trafficmanager.net"]);

const CORS = { "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret, X-Owner-Token, Authorization" };
const json = (o, s = 200) => new Response(JSON.stringify(o),
  { status: s, headers: { "Content-Type": "application/json",
    "Cache-Control": "no-store", ...CORS } });
async function sha(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}
const newToken = () => [...crypto.getRandomValues(new Uint8Array(32))]
  .map(x => x.toString(16).padStart(2, "0")).join("");
const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
const esc = s => String(s).replace(/[<>&"']/g,
  c => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;", "'": "&apos;" }[c]));
const page = (title, text) => new Response(
  `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${title} | FreeQuota</title></head>` +
  `<body style="font-family:system-ui;max-width:560px;margin:40px auto;padding:0 16px">` +
  `<h1>${title}</h1><p>${text}</p><p><a href="${SITE}/">FreeQuota</a></p></body></html>`,
  { headers: { "Content-Type": "text/html; charset=utf-8", ...CORS } });

// ---- Domains (pure) ----
export function registrableDomain(host) {
  const h = String(host || "").toLowerCase().replace(/^www\./, "").replace(/\.$/, "");
  const labels = h.split(".").filter(Boolean);
  // ASCII/punycode only (a Unicode homoglyph can never match), DNS size
  // limits, and never an IP literal: 127.0.0.1 is not a registrable
  // domain and must not collapse to a bogus "0.1" acceptable domain.
  if (labels.length < 2 || h.length > 253 ||
      labels.some(l => l.length > 63) ||
      /^\d+$/.test(labels[labels.length - 1]) ||
      !/^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/.test(h))
    return null;
  const last2 = labels.slice(-2).join(".");
  return MULTI_SUFFIX.has(last2) && labels.length >= 3
    ? labels.slice(-3).join(".") : last2;
}
function hostOf(url) { try { return new URL(url).hostname.toLowerCase(); } catch { return null; } }
// Domains whose control proves ownership of this listing: the hosts of
// the official url/source_url and their registrable domains. Nothing
// else counts — a lookalike or unrelated domain can never claim.
// Generic platforms: an inbox at github.com/google.com/... proves
// nothing about a listing whose source happens to live there. Only
// the exact host counts, never the platform registrable domain.
export const GENERIC_PLATFORM_DOMAINS = new Set([
  "github.com", "gitlab.com", "google.com", "microsoft.com",
  "amazon.com", "apple.com", "meta.com", "facebook.com",
  "notion.so", "notion.site", "wordpress.com", "blogspot.com",
  "medium.com", "substack.com", "atlassian.net", "zendesk.com",
  "intercom.io", "hubspot.com", "salesforce.com", "oracle.com",
  "ibm.com", "adobe.com", "cloudflare.com", "vercel.app",
  "netlify.app", "herokuapp.com", "firebaseapp.com", "web.app"]);
export function acceptableDomains(service) {
  const out = new Set();
  for (const u of [service?.url, service?.source_url]) {
    const h = hostOf(u || "");
    if (!h) continue;
    const reg = registrableDomain(h);
    if (reg && GENERIC_PLATFORM_DOMAINS.has(reg)) {
      if (h.replace(/^www\./, "") !== reg) out.add(h.replace(/^www\./, ""));
    } else {
      out.add(h.replace(/^www\./, ""));
      if (reg) out.add(reg);
    }
  }
  return [...out].sort();
}
export function domainMatchesService(domain, service) {
  const d = String(domain || "").toLowerCase().replace(/^www\./, "").replace(/\.$/, "");
  if (!registrableDomain(d)) return false;
  // Exact host or registrable domain only. Control of an arbitrary
  // subdomain (a tenant/user page under the service domain) does not
  // prove ownership of the service itself.
  return acceptableDomains(service).includes(d);
}

// ---- Completeness (pure): what the listing itself states ----
// "card_required: null/absent" is unknown, not a fact; a stale
// verified_at counts as incomplete until re-checked. This score is
// about listing data only and is identical claimed or not.
export function completeness(service, now = Date.now()) {
  const present = (v) => !!v && !/^(unknown|none listed|not (stated|published|disclosed|listed)|n\/?a)\b/i.test(String(v).trim());
  const checks = [
    ["tagline", present(service?.tagline)],
    ["category", present(service?.category)],
    ["free_tier", present(service?.free_tier)],
    ["card_required", typeof service?.card_required === "boolean"],
    ["expires", service?.has_free_tier === false ? null : present(service?.expires)],
    ["paid_from", present(service?.paid_from)],
    ["url", /^https:\/\//.test(service?.url || "")],
    ["source_url", /^https:\/\//.test(service?.source_url || "")],
    ["access_type", present(service?.access_type)],
    ["verified_at_fresh", /^\d{4}-\d{2}-\d{2}$/.test(service?.verified_at || "") &&
      now - Date.parse(service.verified_at) >= -86400e3 &&
      now - Date.parse(service.verified_at) <= 90 * 86400e3],
  ];
  const presentL = checks.filter(([, ok]) => ok === true).map(([f]) => f);
  const missing = checks.filter(([, ok]) => ok === false).map(([f]) => f);
  const not_applicable = checks.filter(([, ok]) => ok === null).map(([f]) => f);
  const denom = presentL.length + missing.length;
  return { percent: denom ? Math.round(100 * presentL.length / denom) : 0,
    present: presentL, missing, not_applicable,
    verified_at: service?.verified_at || null };
}

// Effective claim state: verified only inside the reconfirm window.
// Past period+grace the claim is stale and must not be shown as
// owner-claimed until the owner re-confirms (1 click).
export function claimState(row, now = Date.now()) {
  if (!row) return "unclaimed";
  if (row.status === "pending")
    return now - row.created_at > CLAIM_PENDING_TTL_MS ? "expired" : "pending";
  if (row.status !== "verified") return row.status; // revoked|superseded
  if ((row.reconfirmed_at || row.verified_at) > now + 86400e3) return "stale"; // future-dated
  const due = (row.reconfirmed_at || row.verified_at) + RECONFIRM_PERIOD_MS;
  if (now <= due) return "verified";
  if (now <= due + RECONFIRM_GRACE_MS) return "reconfirm_due";
  return "stale";
}
export function isClaimVerified(row, now = Date.now()) {
  return ["verified", "reconfirm_due"].includes(claimState(row, now));
}

// Completeness badge. "owner-claimed" appears ONLY for a claim whose
// domain verification passed and is not stale; otherwise the badge
// honestly says "unclaimed". It never says "verified": that word is
// reserved for FreeQuota's own free-tier check (existing badge).
export function completenessBadge(service, claimRow, now = Date.now()) {
  if (!service) return { status: 404, svg: badgeSvg("listing", "unknown service", "#999") };
  const c = completeness(service, now);
  const state = claimState(claimRow, now);
  // Re-check the claimed domain against the listing as it stands today:
  // if the service moved to a different domain, an old claim on the
  // previous domain no longer proves ownership of this listing.
  if (isClaimVerified(claimRow, now) &&
      (!claimRow.domain || domainMatchesService(claimRow.domain, service)))
    return { status: 200, state,
      svg: badgeSvg("listing", `owner-claimed · ${c.percent}% complete`, "#2ea44f") };
  if (state === "stale")
    return { status: 200, state,
      svg: badgeSvg("listing", `claim stale · ${c.percent}% complete`, "#d4a017") };
  return { status: 200, state: "unclaimed",
    svg: badgeSvg("listing", `unclaimed · ${c.percent}% complete`, "#999") };
}

export function badgeEmbedSnippet(serviceId, token = null) {
  // Badge is served by the Worker, not the static site (pages.dev has
  // no /api/* route); the listing link stays on the site. During a
  // pending claim the snippet is token-bound (?claim=<token> / meta):
  // a generic badge anyone can copy proves nothing.
  const img = `https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/service-claim/badge/${serviceId}.svg` +
    (token ? `?claim=${token}` : "");
  return {
    html: `<a href="${SITE}/services/${serviceId}/"><img src="${img}" alt="FreeQuota listing completeness" height="20"></a>`,
    markdown: `[![FreeQuota listing](${img})](${SITE}/services/${serviceId}/)`,
    meta: `<meta name="freequota-claim" content="${token || "TOKEN_FROM_CLAIM_START"}">`,
  };
}

// ---- Pure validation ----
export function validateClaimStart(body, services = SERVICE_BY_ID) {
  if (!body || typeof body !== "object") return { error: "JSON body required" };
  // Free means free: any attempt to buy rank/placement/verification is
  // rejected outright, not silently ignored.
  for (const k of ["payment", "amount", "boost", "rank", "ranking", "sponsored", "featured"])
    if (body[k] != null)
      return { error: "claiming is free and buys no ranking, placement or verified status" };
  const service = services.get(String(body.service_id || ""));
  if (!service) return { error: "unknown service_id" };
  const method = String(body.method || "");
  if (!CLAIM_METHODS.includes(method))
    return { error: "method must be dns_txt, email_domain or badge_embed" };
  if (body.consent !== true)
    return { error: "consent: true required (claim contact + reconfirmation mail only)" };
  const contact = String(body.contact_email || body.email || "").trim().toLowerCase();
  if (contact.length > 254 || !EMAIL_RE.test(contact))
    return { error: "valid contact_email required" };
  const domains = acceptableDomains(service);
  if (method === "email_domain") {
    const emailDomain = contact.split("@")[1].replace(/\.$/, "");
    if (!domainMatchesService(emailDomain, service))
      return { error: `email must be on the service domain (${domains.join(" or ")})` };
    return { ok: true, service, method, contact_email: contact, domain: emailDomain, page_url: null };
  }
  const domain = String(body.domain || registrableDomain(hostOf(service.url) || "") || "")
    .trim().toLowerCase().replace(/^www\./, "").replace(/\.$/, "");
  if (!domainMatchesService(domain, service))
    return { error: `domain must be the service domain (${domains.join(" or ")})` };
  let pageUrl = null;
  if (method === "badge_embed") {
    try { pageUrl = new URL(String(body.page_url || "")); } catch {
      return { error: "page_url on the service domain required" }; }
    if (pageUrl.protocol !== "https:" || pageUrl.username || pageUrl.password ||
        !domainMatchesService(pageUrl.hostname, service))
      return { error: "page_url must be https on the service domain, without credentials" };
    pageUrl = pageUrl.toString();
    if (pageUrl.length > 500) return { error: "page_url too long" };
  }
  return { ok: true, service, method, contact_email: contact, domain, page_url: pageUrl };
}

export function validateSuggestion(body) {
  if (!body || typeof body !== "object") return { error: "JSON body required" };
  const field = String(body.field || "");
  if (!SUGGESTABLE_FIELDS.includes(field))
    return { error: "field must be one of: " + SUGGESTABLE_FIELDS.join(", ") };
  const value = String(body.value ?? "").trim();
  if (!value || value.length > 500) return { error: "value required (max 500 chars)" };
  let source = null;
  try { source = new URL(String(body.source_url || "")); } catch { /* below */ }
  if (!source || source.protocol !== "https:" || source.username || source.password)
    return { error: "source_url must be an https official page proving the correction" };
  return { ok: true, field, value, source_url: source.toString() };
}

// Owner report data (pure core; handler adds aggregate counters).
export function ownerReportData(service, claimRow, { now = Date.now(), changes = CHANGES } = {}) {
  const c = completeness(service, now);
  const state = claimState(claimRow, now);
  const due = claimRow?.verified_at
    ? (claimRow.reconfirmed_at || claimRow.verified_at) + RECONFIRM_PERIOD_MS : null;
  return {
    service_id: service.id, service: service.name,
    page_url: `${SITE}/services/${service.id}/`,
    claim: { state, method: claimRow?.method || null,
      domain: claimRow?.domain || null,
      verified_at: claimRow?.verified_at ? new Date(claimRow.verified_at).toISOString() : null,
      reconfirmed_at: claimRow?.reconfirmed_at ? new Date(claimRow.reconfirmed_at).toISOString() : null,
      reconfirm_due_at: due ? new Date(due).toISOString() : null },
    completeness: c,
    missing_fixes: c.missing.map(f => ({
      field: f,
      fix: f === "verified_at_fresh"
        ? "FreeQuota re-checks the official page; keep the pricing page reachable and current."
        : `Publish ${f} on an official page, then send it via POST /api/service-claim/suggest with that source_url.`,
    })),
    listing: { has_free_tier: service.has_free_tier, free_tier: service.free_tier,
      card_required: typeof service.card_required === "boolean" ? service.card_required : null,
      expires: service.expires || null, paid_from: service.paid_from || null,
      verified_at: service.verified_at, source_url: service.source_url },
    recent_changes: changes.filter(x => x.service_id === service.id)
      .sort((a, b) => b.date.localeCompare(a.date)).slice(0, 10)
      .map(x => ({ date: x.date, summary: x.summary, source_url: x.source_url })),
    next_actions: [
      ...(c.missing.length ? [{ action: "complete_listing", detail: "Fill the missing fields from an official page via POST /api/service-claim/suggest; human review, nothing auto-edits." }] : []),
      { action: "embed_badges", detail: "Embed the verified free-tier badge and the owner-claimed completeness badge; both update live." },
      { action: "reconfirm", detail: due ? `Reconfirm ownership by ${new Date(due).toISOString().slice(0,10)} (1 click link by email) or the claim goes stale.` : "Reconfirm ownership quarterly (1 click)." },
      { action: "weekly_event", detail: "Verified changes to your listing appear in the weekly event rank and live badge; votes never decide it." },
    ],
    embeds: badgeEmbedSnippet(service.id),
    ranking_note: "Claiming is free and does not change ranking, order, scores or the verified free-tier badge. Those come only from FreeQuota's check of official pages.",
  };
}

// ---- Verification checks (injectable fetch for tests) ----
// DNS TXT via DNS-over-HTTPS, hardened: the token must be the WHOLE
// TXT value at the scoped _freequota-claim.<domain> name (apex records
// like SPF never count, substrings never count), and TWO independent
// resolvers (Cloudflare + Google) must both see it — one poisoned or
// stale resolver alone can never activate a claim. Multi-string TXT
// values are joined per RFC 1035 before the exact comparison.
export function parseTxtData(data) {
  const parts = [...String(data || "").matchAll(/"((?:[^"\\]|\\.)*)"/g)]
    .map(m => m[1].replace(/\\(.)/g, "$1"));
  return parts.length ? parts.join("") : String(data || "").trim();
}
const DOH = [
  ["cloudflare", n => `https://cloudflare-dns.com/dns-query?name=${encodeURIComponent(n)}&type=TXT`],
  ["google", n => `https://dns.google/resolve?name=${encodeURIComponent(n)}&type=TXT`],
];
export async function checkDnsTxt(domain, token, fetchImpl = fetch) {
  if (!/^[0-9a-f]{64}$/.test(token || "") || !registrableDomain(domain))
    return { ok: false, error: "invalid claim token or domain" };
  const name = `_freequota-claim.${domain}`;
  const seen = [];
  for (const [resolver, urlOf] of DOH) {
    let found = false;
    try {
      const ctl = new AbortController();
      const timer = setTimeout(() => ctl.abort(), 8000);
      let r;
      try {
        r = await fetchImpl(urlOf(name),
          { headers: { Accept: "application/dns-json" }, signal: ctl.signal });
      } finally { clearTimeout(timer); }
      if (r.ok) {
        const d = await r.json();
        // Status 0 = NOERROR; anything else (SERVFAIL/NXDOMAIN) is a no.
        if (d.Status === 0)
          found = (d.Answer || []).some(a =>
            (a.type === 16 || a.type == null) &&
            String(a.name || name).replace(/\.$/, "").toLowerCase() === name &&
            parseTxtData(a.data) === `freequota-claim=${token}`);
      }
    } catch { /* resolver down counts as not-seen, never as positive */ }
    seen.push(found);
    if (found) continue;
    // First resolver missing it may just be propagation: still ask the
    // second so the error can say whether anyone sees the record.
  }
  if (seen.every(Boolean)) return { ok: true, record: name, resolvers: DOH.map(d => d[0]) };
  return { ok: false, resolvers_seen: seen.filter(Boolean).length,
    error: seen.some(Boolean)
      ? "TXT record seen by only one resolver; wait for DNS propagation and verify again"
      : "TXT record freequota-claim=<token> not found at _freequota-claim (DNS may need minutes to propagate)" };
}
// Badge embed: the claimed page (https, service domain — enforced at
// start and re-checked on the final URL after redirects) must contain
// the FreeQuota badge for this service or the claim meta marker.
export async function checkBadgeEmbed(pageUrl, serviceId, token, service, fetchImpl = fetch) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 8000);
  let r;
  try {
    r = await fetchImpl(pageUrl, { signal: ctl.signal, redirect: "follow",
      headers: { "User-Agent": "FreeQuota claim check (+https://freequota.pages.dev)" } });
  } catch { return { ok: false, error: "page could not be fetched" }; }
  finally { clearTimeout(timer); }
  if (!r.ok) return { ok: false, error: `page returned HTTP ${r.status}` };
  const finalHost = hostOf(r.url || pageUrl);
  if (!finalHost || !domainMatchesService(finalHost, service))
    return { ok: false, error: "page redirected off the service domain" };
  // No https -> http downgrade on the way: a plaintext final page can
  // be rewritten in transit, so its badge/meta proves nothing.
  let finalProto = null;
  try { finalProto = new URL(r.url || pageUrl).protocol; } catch { /* below */ }
  if (finalProto !== "https:")
    return { ok: false, error: "page redirected to a non-https URL" };
  const html = (await r.text()).slice(0, 512 * 1024);
  // Token-bound only: the badge URL must carry this claim's token.
  const badge = html.includes(`/api/service-claim/badge/${serviceId}.svg?claim=${token}`) ||
    html.includes(`/api/service-claim/badge/${serviceId}.svg?claim=${token}&`) ||
    html.includes(`claim=${token}`) && html.includes(`/badge/${serviceId}.svg`);
  const meta = new RegExp(`freequota-claim["']?\\s+content=["']${token}["']`).test(html) ||
    html.includes(`freequota-claim=${token}`);
  return badge || meta
    ? { ok: true, via: badge ? "badge" : "meta" }
    : { ok: false, error: "token-bound FreeQuota badge (?claim=<token>) or freequota-claim meta with this token not found on that page; a generic badge proves nothing" };
}

// ---- Storage (lazy DDL, same style as follows) ----
const ready = new WeakSet();
export async function ensureClaims(env) {
  if (ready.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS service_claims(
    id INTEGER PRIMARY KEY, service_id TEXT NOT NULL, method TEXT NOT NULL,
    domain TEXT NOT NULL, contact_email TEXT NOT NULL, page_url TEXT,
    status TEXT NOT NULL DEFAULT 'pending', -- pending|verified|revoked|superseded
    token_hash TEXT NOT NULL, owner_token_hash TEXT,
    created_at INTEGER NOT NULL, verified_at INTEGER, reconfirmed_at INTEGER)`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS claim_outbox(
    id INTEGER PRIMARY KEY, claim_id INTEGER NOT NULL, kind TEXT NOT NULL,
    payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued',
    created_at INTEGER NOT NULL, sent_at INTEGER)`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS claim_suggestions(
    id INTEGER PRIMARY KEY, claim_id INTEGER NOT NULL, service_id TEXT NOT NULL,
    field TEXT NOT NULL, value TEXT NOT NULL, source_url TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_review', created_at INTEGER NOT NULL)`).run();
  ready.add(env.DB);
}
export const CLAIM_DDL = `-- optional migration (Worker also creates lazily)
CREATE TABLE IF NOT EXISTS service_claims(
  id INTEGER PRIMARY KEY, service_id TEXT NOT NULL, method TEXT NOT NULL,
  domain TEXT NOT NULL, contact_email TEXT NOT NULL, page_url TEXT,
  status TEXT NOT NULL DEFAULT 'pending', token_hash TEXT NOT NULL,
  owner_token_hash TEXT, created_at INTEGER NOT NULL,
  verified_at INTEGER, reconfirmed_at INTEGER);
CREATE TABLE IF NOT EXISTS claim_outbox(
  id INTEGER PRIMARY KEY, claim_id INTEGER NOT NULL, kind TEXT NOT NULL,
  payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued',
  created_at INTEGER NOT NULL, sent_at INTEGER);
CREATE TABLE IF NOT EXISTS claim_suggestions(
  id INTEGER PRIMARY KEY, claim_id INTEGER NOT NULL, service_id TEXT NOT NULL,
  field TEXT NOT NULL, value TEXT NOT NULL, source_url TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending_review', created_at INTEGER NOT NULL);`;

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

export async function currentClaim(env, serviceId) {
  await ensureClaims(env);
  const rows = (await env.DB.prepare(
    "SELECT * FROM service_claims WHERE service_id=? AND status='verified' ORDER BY id DESC")
    .bind(serviceId).all()).results;
  return rows[0] || null;
}
async function queueMail(env, claimId, kind, payload, now) {
  await env.DB.prepare(`INSERT INTO claim_outbox(claim_id,kind,payload,created_at)
    VALUES(?,?,?,?)`).bind(claimId, kind, JSON.stringify(payload), now).run();
}
// First verified claim wins; other pending claims for the service are
// superseded so two owners can never both hold the listing.
async function activateClaim(env, row, now, origin) {
  const ownerToken = newToken();
  const reconfirmToken = newToken();
  const upd = await env.DB.prepare(`UPDATE service_claims SET status='verified', verified_at=?,
    reconfirmed_at=?, owner_token_hash=?, token_hash=? WHERE id=? AND status='pending'`)
    .bind(now, now, await sha(ownerToken), await sha(reconfirmToken), row.id).run();
  if (!upd.meta.changes) return null; // lost a race: already activated/superseded
  // Supersede pending AND previously verified claims: the old owner
  // token must stop working when a new claim activates (cycle23).
  await env.DB.prepare(`UPDATE service_claims SET status='superseded'
    WHERE service_id=? AND status IN ('pending','verified') AND id<>?`).bind(row.service_id, row.id).run();
  const service = SERVICE_BY_ID.get(row.service_id);
  const reconfirmUrl = `${origin}/api/service-claim/reconfirm?token=${reconfirmToken}`;
  await queueMail(env, row.id, "verified", {
    to: row.contact_email,
    subject: `Listing claimed: ${service?.name || row.service_id} on FreeQuota`,
    body: [
      `Domain verification passed (${row.method}, ${row.domain}). Your listing is now owner-claimed — free, and with no effect on ranking or the verified free-tier badge.`,
      "",
      `Owner report: GET ${origin}/api/service-claim/report?service_id=${row.service_id} with header X-Owner-Token (shown once when verification completed; keep it private).`,
      `Reconfirm in 90 days with one click: ${reconfirmUrl}`,
      `Completeness badge: ${badgeEmbedSnippet(row.service_id).html}`,
      "", "— zorvanx, FreeQuota",
    ].join("\n"),
    reconfirm_url: reconfirmUrl,
  }, now);
  return { owner_token: ownerToken, reconfirm_url: reconfirmUrl };
}

async function start(req, env, now) {
  if (await rateLimited(req, env, "claim", 10))
    return json({ error: "rate limited" }, 429);
  const body = await req.json().catch(() => null);
  const v = validateClaimStart(body);
  if (v.error) return json({ error: v.error }, 400);
  await ensureClaims(env);
  const current = await currentClaim(env, v.service.id);
  if (current && isClaimVerified(current, now))
    return json({ error: "this listing is already claimed; contact FreeQuota if you are the owner and lost access",
      claimed_domain: current.domain }, 409);
  const token = newToken();
  const ins = await env.DB.prepare(`INSERT INTO service_claims
    (service_id,method,domain,contact_email,page_url,status,token_hash,created_at)
    VALUES(?,?,?,?,?,'pending',?,?)`)
    .bind(v.service.id, v.method, v.domain, v.contact_email, v.page_url,
      await sha(token), now).run();
  const id = ins.meta.last_row_id;
  const origin = new URL(req.url).origin;
  const es = body && body.locale === "es";
  const base = { ok: true, claim_id: id, service_id: v.service.id, method: v.method,
    domain: v.domain, status: "pending", free: true,
    note: es ? "Reclamar es gratis y no cambia la clasificación, el orden ni el estado verificado."
             : "Claiming is free and does not change ranking, order or verified status." };
  if (v.method === "email_domain") {
    const confirmUrl = `${origin}/api/service-claim/email-confirm?token=${token}`;
    await queueMail(env, id, "confirm", {
      to: v.contact_email,
      subject: `Confirm your claim: ${v.service.name} on FreeQuota`,
      body: [
        `You asked to claim the FreeQuota listing for ${v.service.name}.`,
        `Confirm from this ${v.domain} inbox to prove domain ownership: ${confirmUrl}`,
        "",
        "If this was not you, ignore this email: nothing changes without the click, and the request expires in 7 days.",
        "", "— zorvanx, FreeQuota",
      ].join("\n"),
      confirm_url: confirmUrl,
    }, now);
    return json({ ...base,
      next: es ? "Correo de confirmación en cola hacia el buzón de tu dominio; haz clic en el enlace para terminar."
               : "Confirmation email queued to your domain inbox; click the link in it to finish." });
  }
  if (v.method === "dns_txt")
    return json({ ...base, token,
      next: es ? `Añade el registro TXT _freequota-claim.${v.domain} con valor freequota-claim=${token} y pulsa Verificar.`
               : `Add TXT record _freequota-claim.${v.domain} with value freequota-claim=${token}, then POST /api/service-claim/verify {"claim_id":${id},"token":"..."}.` });
  return json({ ...base, token, embed: badgeEmbedSnippet(v.service.id, token),
    next: es ? `Pega la insignia (o la meta freequota-claim con este token) en ${v.page_url} y pulsa Verificar.`
             : `Embed the badge (or the freequota-claim meta with this token) on ${v.page_url}, then POST /api/service-claim/verify {"claim_id":${id},"token":"..."}.` });
}

async function verify(req, env, now, fetchImpl) {
  const body = await req.json().catch(() => ({}));
  if (await rateLimited(req, env, "claim-verify", 20))
    return json({ error: "rate limited" }, 429);
  await ensureClaims(env);
  const row = await env.DB.prepare("SELECT * FROM service_claims WHERE id=?")
    .bind(Number(body.claim_id)).first();
  if (!row || row.status !== "pending")
    return json({ error: "pending claim not found" }, 404);
  if (claimState(row, now) === "expired")
    return json({ error: "claim expired; start again" }, 410);
  const token = String(body.token || "");
  if (!/^[0-9a-f]{64}$/.test(token) ||
      !timingSafeEqualStr(await sha(token), row.token_hash))
    return json({ error: "token does not match this claim" }, 401);
  if (row.method === "email_domain")
    return json({ error: "email claims finish via the link mailed to the domain inbox" }, 400);
  const service = SERVICE_BY_ID.get(row.service_id);
  const current = await currentClaim(env, row.service_id);
  if (current && isClaimVerified(current, now))
    return json({ error: "this listing was already claimed" }, 409);
  const check = row.method === "dns_txt"
    ? await checkDnsTxt(row.domain, token, fetchImpl)
    : await checkBadgeEmbed(row.page_url, row.service_id, token, service, fetchImpl);
  if (!check.ok) return json({ ok: false, status: "pending", error: check.error }, 422);
  const done = await activateClaim(env, row, now, new URL(req.url).origin);
  if (!done) return json({ error: "claim already activated or superseded" }, 409);
  return json({ ok: true, status: "verified", claim_id: row.id,
    service_id: row.service_id, method: row.method, domain: row.domain,
    verified_via: check.record || check.via,
    owner_token: done.owner_token, reconfirm_url: done.reconfirm_url,
    completeness: completeness(service, now),
    note: body.locale === "es"
      ? "Guarda el token del propietario ahora: se muestra una vez y abre el informe del propietario. La clasificación y el estado verificado no cambian."
      : "Save owner_token now; it is shown once and unlocks the owner report. Ranking and verified status are unaffected." });
}

async function emailConfirm(req, env, now) {
  // GET never activates: mail scanners prefetch links. GET shows a
  // confirm button; only the POST proves a human click.
  let token = new URL(req.url).searchParams.get("token") || "";
  if (req.method === "POST") {
    const form = await req.formData().catch(() => null);
    token = String(form?.get("token") || token);
  }
  if (!/^[0-9a-f]{64}$/.test(token)) return page("Link not valid", "Unknown claim link.");
  await ensureClaims(env);
  const row = await env.DB.prepare(
    "SELECT * FROM service_claims WHERE token_hash=? AND method='email_domain'")
    .bind(await sha(token)).first();
  if (!row || row.status !== "pending" || claimState(row, now) === "expired")
    return page("Link not valid", "This claim link is unknown, expired, or already used.");
  const current = await currentClaim(env, row.service_id);
  if (current && isClaimVerified(current, now))
    return page("Already claimed", "This listing was already claimed by a verified owner.");
  if (req.method === "GET")
    return page("Confirm your claim",
      `Click to claim ${esc(SERVICE_BY_ID.get(row.service_id)?.name || row.service_id)} (free; ranking unaffected).` +
      `<form method="POST" action="/api/service-claim/email-confirm">` +
      `<input type="hidden" name="token" value="${esc(token)}">` +
      `<button type="submit">Confirm claim</button></form>`);
  const done = await activateClaim(env, row, now, new URL(req.url).origin);
  if (!done) return page("Already claimed", "This claim was already activated or superseded.");
  const service = SERVICE_BY_ID.get(row.service_id);
  return page("Listing claimed",
    `${esc(service?.name || row.service_id)} is now owner-claimed (free; ranking and verified status unaffected). ` +
    `Save your owner token now, it is shown once: <code>${done.owner_token}</code> ` +
    `Use it as X-Owner-Token for the owner report. Reconfirm in 90 days with one click from the email we queued.`);
}

async function reconfirm(req, env, now) {
  await ensureClaims(env);
  let row = null;
  const urlToken = new URL(req.url).searchParams.get("token") || "";
  if (req.method === "GET" && /^[0-9a-f]{64}$/.test(urlToken)) {
    // Prefetch-safe: GET only shows the button, POST reconfirms.
    const peek = await env.DB.prepare(
      "SELECT id FROM service_claims WHERE token_hash=? AND status='verified'")
      .bind(await sha(urlToken)).first();
    if (!peek) return page("Link not valid", "Unknown reconfirmation link.");
    return page("Reconfirm ownership",
      `<form method="POST" action="/api/service-claim/reconfirm">` +
      `<input type="hidden" name="token" value="${esc(urlToken)}">` +
      `<button type="submit">Reconfirm for 90 days</button></form>`);
  }
  if (req.method === "POST" &&
      (req.headers.get("Content-Type") || "").includes("form")) {
    const form = await req.formData().catch(() => null);
    const token = String(form?.get("token") || "");
    if (/^[0-9a-f]{64}$/.test(token))
      row = await env.DB.prepare(
        "SELECT * FROM service_claims WHERE token_hash=? AND status='verified'")
        .bind(await sha(token)).first();
    if (!row) return page("Link not valid", "Unknown reconfirmation link.");
  } else if (req.method === "GET") {
    row = null;
  } else {
    const body = await req.json().catch(() => ({}));
    row = await ownerRow(req, env, body.service_id);
  }
  if (!row) {
    if (req.method === "GET") return page("Link not valid", "Unknown reconfirmation link.");
    return json({ error: "owner token required" }, 401);
  }
  // Rotate the 1-click token so an old forwarded link cannot be reused.
  const next = newToken();
  await env.DB.prepare(
    "UPDATE service_claims SET reconfirmed_at=?, token_hash=? WHERE id=?")
    .bind(now, await sha(next), row.id).run();
  const origin = new URL(req.url).origin;
  const reconfirmUrl = `${origin}/api/service-claim/reconfirm?token=${next}`;
  await queueMail(env, row.id, "reconfirmed", {
    to: row.contact_email,
    subject: `Reconfirmed: ${SERVICE_BY_ID.get(row.service_id)?.name || row.service_id} on FreeQuota`,
    body: `Thanks — ownership reconfirmed. Next 1-click reconfirmation in 90 days: ${reconfirmUrl}\n\n— zorvanx, FreeQuota`,
    reconfirm_url: reconfirmUrl,
  }, now);
  if (req.method === "GET" ||
      (req.headers.get("Content-Type") || "").includes("form"))
    return page("Reconfirmed", "Ownership reconfirmed for another 90 days. A fresh reconfirmation link was queued to your contact email.");
  return json({ ok: true, service_id: row.service_id, reconfirmed_at: new Date(now).toISOString(),
    reconfirm_due_at: new Date(now + RECONFIRM_PERIOD_MS).toISOString() });
}

async function ownerRow(req, env, serviceId) {
  const token = req.headers.get("X-Owner-Token") ||
    (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  if (!/^[0-9a-f]{64}$/.test(token || "")) return null;
  await ensureClaims(env);
  const row = serviceId
    ? await env.DB.prepare(
        "SELECT * FROM service_claims WHERE service_id=? AND status='verified' ORDER BY id DESC")
        .bind(String(serviceId)).first()
    : await env.DB.prepare(
        "SELECT * FROM service_claims WHERE owner_token_hash=? AND status='verified'")
        .bind(await sha(token)).first();
  if (!row || !row.owner_token_hash ||
      !timingSafeEqualStr(await sha(token), row.owner_token_hash)) return null;
  return row;
}

async function report(req, env, now) {
  const url = new URL(req.url);
  const row = await ownerRow(req, env, url.searchParams.get("service_id"));
  if (!row) return json({ error: "owner token required" }, 401);
  const service = SERVICE_BY_ID.get(row.service_id);
  const data = ownerReportData(service, row, { now });
  // Aggregate-only counters, when the analytics/follow tables exist.
  const agg = { pageviews_30d: null, badge_fetches_30d: null, followers: null,
    note: "Aggregate counts only; no visitor, IP or email data." };
  try {
    const from = dayOf(now - 29 * 86400e3);
    const pv = await env.DB.prepare(`SELECT COALESCE(SUM(count),0) c FROM analytics_counters
      WHERE type='pageview' AND key=? AND day>=?`)
      .bind(`/services/${row.service_id}`, from).first();
    agg.pageviews_30d = pv?.c ?? 0;
    const bf = await env.DB.prepare(`SELECT COALESCE(SUM(count),0) c FROM analytics_counters
      WHERE type='badge_fetch' AND key=? AND day>=?`).bind(row.service_id, from).first();
    agg.badge_fetches_30d = bf?.c ?? 0;
  } catch { /* analytics tables absent: report still works */ }
  try {
    const f = await env.DB.prepare(
      "SELECT COUNT(*) c FROM follows WHERE service_id=? AND status='active'")
      .bind(row.service_id).first();
    agg.followers = f?.c ?? 0;
  } catch { /* follows table absent */ }
  const sugg = (await env.DB.prepare(
    "SELECT field,value,source_url,status,created_at FROM claim_suggestions WHERE claim_id=? ORDER BY id DESC LIMIT 20")
    .bind(row.id).all()).results;
  return json({ ...data, aggregates: agg,
    suggestions: sugg.map(s => ({ ...s, created_at: new Date(s.created_at).toISOString() })) });
}

async function suggest(req, env, now) {
  if (await rateLimited(req, env, "claim-suggest", 20))
    return json({ error: "rate limited" }, 429);
  const body = await req.json().catch(() => null);
  const row = await ownerRow(req, env, body?.service_id);
  if (!row) return json({ error: "owner token required" }, 401);
  const v = validateSuggestion(body);
  if (v.error) return json({ error: v.error }, 400);
  const ins = await env.DB.prepare(`INSERT INTO claim_suggestions
    (claim_id,service_id,field,value,source_url,created_at) VALUES(?,?,?,?,?,?)`)
    .bind(row.id, row.service_id, v.field, v.value, v.source_url, now).run();
  return json({ ok: true, suggestion_id: ins.meta.last_row_id, status: "pending_review",
    note: "Stored for human review against the official source; nothing changes automatically." });
}

async function status(req, env, now) {
  const id = new URL(req.url).searchParams.get("service_id") || "";
  if (!id) return json({ error: "service_id query parameter required, e.g. ?service_id=groq" }, 400);
  const service = SERVICE_BY_ID.get(id);
  if (!service) return json({ error: "unknown service_id" }, 404);
  const row = await currentClaim(env, id);
  const state = claimState(row, now);
  return json({ service_id: id, claimed: isClaimVerified(row, now), state,
    method: isClaimVerified(row, now) ? row.method : null,
    domain: isClaimVerified(row, now) ? row.domain : null,
    claimed_at: row?.verified_at ? new Date(row.verified_at).toISOString() : null,
    completeness: completeness(service, now),
    embed: badgeEmbedSnippet(id),
    note: "Claiming is free and does not affect ranking or verified status." });
}

async function outbox(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureClaims(env);
  if (req.method === "GET") {
    const rows = (await env.DB.prepare(
      "SELECT id,kind,payload FROM claim_outbox WHERE status='queued' ORDER BY id LIMIT 100")
      .all()).results;
    return json({ outbox: rows.map(r => ({ id: r.id, kind: r.kind, ...JSON.parse(r.payload) })) });
  }
  const body = await req.json().catch(() => ({}));
  let marked = 0;
  for (const id of (body.sent_ids || []).filter(Number.isInteger)) {
    const upd = await env.DB.prepare(
      "UPDATE claim_outbox SET status='sent', sent_at=?, payload='{}' WHERE id=? AND status='queued'")
      .bind(Date.now(), id).run();
    marked += upd.meta.changes;
  }
  return json({ ok: true, marked });
}

async function revoke(req, env) { // dispute path: admin only, auditable
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  await ensureClaims(env);
  const upd = await env.DB.prepare(`UPDATE service_claims SET status='revoked',
    owner_token_hash=NULL WHERE id=? AND status IN ('pending','verified')`)
    .bind(Number(body.claim_id)).run();
  return json({ ok: upd.meta.changes > 0, revoked: upd.meta.changes });
}

// Router: returns a Response for /api/service-claim/*, else null.
export async function handleClaim(req, env, { now = Date.now(), fetchImpl = fetch } = {}) {
  const url = new URL(req.url);
  const p = url.pathname;
  if (!p.startsWith("/api/service-claim/")) return null;
  if (p === "/api/service-claim/start" && req.method === "POST") return start(req, env, now);
  if (p === "/api/service-claim/verify" && req.method === "POST")
    return verify(req, env, now, fetchImpl);
  if (p === "/api/service-claim/email-confirm" && ["GET", "POST"].includes(req.method))
    return emailConfirm(req, env, now);
  if (p === "/api/service-claim/reconfirm" && ["GET", "POST"].includes(req.method))
    return reconfirm(req, env, now);
  if ((p === "/api/service-claim/report" || p === "/api/service-claim/panel") && req.method === "GET") return report(req, env, now);
  if (p === "/api/service-claim/suggest" && req.method === "POST") return suggest(req, env, now);
  if (p === "/api/service-claim/status" && req.method === "GET") return status(req, env, now);
  if (p === "/api/service-claim/outbox" && ["GET", "POST"].includes(req.method))
    return outbox(req, env);
  if (p === "/api/service-claim/revoke" && req.method === "POST") return revoke(req, env);
  const bm = p.match(/^\/api\/service-claim\/badge\/([a-z0-9][a-z0-9-]*)\.svg$/);
  if (bm && ["GET", "HEAD"].includes(req.method)) {
    const service = SERVICE_BY_ID.get(bm[1]);
    const row = service ? await currentClaim(env, bm[1]) : null;
    const b = completenessBadge(service, row, now);
    return new Response(req.method === "HEAD" ? null : b.svg,
      { status: b.status, headers: { "Content-Type": "image/svg+xml",
        "Cache-Control": b.status >= 400 ? "no-store" : "public, max-age=300",
        ...CORS } });
  }
  return json({ error: "unknown service-claim endpoint" }, 404);
}
