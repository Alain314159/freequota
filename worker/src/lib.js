export const ADDR="0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372";
export const USDT="0x55d398326f99059fF775485246999027B3197955";
export const TRANSFER="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";
const RESERVED=/^(admin|official|free ?tier ?radar|support|team|moderator|binance|trust ?wallet)$/i;
const BAD=/\b(fuck|shit|bitch|nigger|faggot|puta|mierda|cojones?|maric[oó]n)\b/i;
export function filterName(raw){
  if(raw==null||String(raw).trim()==="")return{ok:true,name:null};
  let n=String(raw).normalize("NFKC").trim().replace(/\s+/g," ");
  if(n.length>40)return{ok:false,error:"name too long (max 40)"};
  if(/https?:|www\.|\.(com|net|org|io|xyz|top)\b|@|</i.test(n))return{ok:false,error:"links not allowed in name"};
  if(!/^[\p{L}\p{N} ._\-']+$/u.test(n))return{ok:false,error:"only letters, numbers, space . _ - ' allowed"};
  if(RESERVED.test(n)||BAD.test(n))return{ok:false,error:"name not allowed"};
  return{ok:true,name:n};
}
// Single email validator for follow/newsletter/account (no other copies).
// Dot-atom local part (+tag allowed, no leading/trailing/consecutive dots),
// LDH domain labels (subdomains allowed, no leading/trailing hyphen or
// empty label), alphabetic TLD of 2+ chars. Returns the normalized
// (trimmed, lowercased) address or the shared {error} shape.
export function validateEmail(raw){
  const bad={error:"valid email required"};
  if(typeof raw!=="string")return bad;
  const email=raw.trim().toLowerCase();
  if(!email||email.length>254)return bad;
  const at=email.indexOf("@");
  if(at<1||at!==email.lastIndexOf("@"))return bad;
  const local=email.slice(0,at),domain=email.slice(at+1);
  const atom="[a-z0-9!#$%&'*+\\-/=?^_`{|}~]+";
  if(local.length>64||!new RegExp(`^${atom}(\\.${atom})*$`).test(local))return bad;
  const labels=domain.split(".");
  if(domain.length>253||labels.length<2)return bad;
  if(!labels.every(l=>l.length>=1&&l.length<=63&&/^[a-z0-9]([a-z0-9-]*[a-z0-9])?$/.test(l)))return bad;
  if(!/^[a-z]{2,63}$/.test(labels[labels.length-1]))return bad;
  return{ok:true,email};
}
// amounts in micro-USDT (1e-6). Pledge amount = base + 0.001000 + code(0..9999 micro)
export function pledgeAmountMicro(baseUsdt,code){
  if(!Number.isInteger(baseUsdt)||baseUsdt<1||baseUsdt>10000)throw new Error("amount must be whole USDT 1..10000");
  if(!Number.isInteger(code)||code<1000||code>9999)throw new Error("bad code");
  return baseUsdt*1000000+code;
}
export function formatMicro(m){const s=String(m).padStart(7,"0");return s.slice(0,-6)+"."+s.slice(-6);}
export function weiToMicro(wei){return Number(BigInt(wei)/1000000000000n);} // 18->6 dec, floor
// exact, or exchange deducted whole cents (multiples of 10000 micro) up to 0.10 USDT
export function matchesPledge(receivedMicro,pledgeMicro){
  const diff=pledgeMicro-receivedMicro;
  return diff===0||(diff>0&&diff<=100000&&diff%10000===0);
}
export function parseTransferLog(log){
  if(!log||log.address?.toLowerCase()!==USDT.toLowerCase())return null;
  const t=log.topics||[]; if(t[0]!==TRANSFER||t.length<3)return null;
  const to="0x"+t[2].slice(-40); if(to.toLowerCase()!==ADDR.toLowerCase())return null;
  return{tx_hash:log.transactionHash,log_index:parseInt(log.logIndex,16),block_number:parseInt(log.blockNumber,16),
    from_addr:"0x"+t[1].slice(-40),amount_micro:weiToMicro(BigInt(log.data))};
}

// ---- Analytics (privacy-friendly aggregates: no cookies, no IP, no PII) ----
// Stored rows are only (UTC day, type, bounded key, count). Pageviews fan
// out into coarse dimensions (referrer HOST only, primary language,
// page type, viewport bucket); no URL query, referrer path, user agent,
// fingerprint, cookie or IP is stored. Search text is the one free-text
// key and keeps its PII guards + 180-day pruning in the Worker poller.
export const EVENT_TYPES = new Set(["pageview", "search", "search_zero",
  "referrer", "language", "page_type", "device", "filter_use",
  "search_result_bucket", "feature_use", "outbound_click", "github_click",
  "dataset_click", "badge_click", "badge_fetch", "error",
  // Conversion funnel (key = path, like pageview): support/sponsor entry,
  // address/amount copy, pledge created, claim done, GitHub star click.
  "support_click", "support_view", "donation_preset", "sponsor_click",
  "sponsor_issue_click", "sponsor_card_view", "sponsor_card_click",
  "copy_address", "copy_amount", "pledge_created", "claim_done", "star_click"]);
export function normalizePath(raw) {
  let p = String(raw ?? "/").split(/[?#]/)[0].toLowerCase();
  if (!p.startsWith("/")) p = "/" + p;
  p = p.replace(/[^a-z0-9/_.\-]/g, "-").replace(/\/{2,}/g, "/");
  const seg = p.split("/").filter(Boolean).slice(0, 3); // bound cardinality
  return ("/" + seg.join("/")).slice(0, 120) || "/";
}
export function normalizeQuery(raw) {
  if (String(raw ?? "").includes("@")) return null; // email-like, never store
  const q = String(raw ?? "").normalize("NFKC").toLowerCase().trim()
    .replace(/[^\p{L}\p{N} .\-]/gu, " ").replace(/\s+/g, " ").slice(0, 60).trim();
  if (!q || /\d{7,}/.test(q)) return null; // PII guard
  return q;
}
export function normalizeHost(raw) {
  if (raw == null || String(raw).trim() === "") return "direct";
  let h = String(raw).trim().toLowerCase();
  try { if (h.includes("://")) h = new URL(h).hostname; } catch { return "unknown"; }
  h = h.split(/[/?#:@]/)[0].replace(/^www\./, "").replace(/\.$/, "");
  if (h === "freequota.pages.dev" || h === "free-tier-radar-9n5.pages.dev") return "internal";
  return /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/.test(h) && h.length <= 80 ? h : "unknown";
}
export function normalizeLanguage(raw) {
  const m = String(raw ?? "").toLowerCase().match(/^[a-z]{2,3}\b/);
  return m ? m[0] : "unknown";
}
export function pageType(rawPath) {
  const p = normalizePath(rawPath);
  if (p === "/") return "home";
  if (p === "/es") return "es_home";
  if (p.startsWith("/es/best")) return "es_best";
  if (p.startsWith("/es/sponsor")) return "es_sponsor";
  if (p.startsWith("/es/")) return "es_other";
  for (const t of ["services", "best", "alternatives", "compare", "changes",
    "sponsor", "about", "methodology", "data", "badge", "statistics", "privacy"])
    if (p === "/" + t || p.startsWith("/" + t + "/"))
      return t === "services" && p !== "/services" ? "service" : t;
  if (p === "/404" || p === "/404.html") return "not_found";
  return "other";
}
const ALLOW = {
  device: new Set(["mobile", "tablet", "desktop", "unknown"]),
  search_result_bucket: new Set(["0", "1", "2-5", "6-20", "21+"]),
  feature_use: new Set(["compare_add", "compare_remove", "compare_open",
    "stack_add", "stack_remove", "stack_only", "share_compare", "share_stack",
    "show_more", "view_table", "view_cards", "example_query", "clear_filters"]),
  github_click: new Set(["repo", "issues", "new_issue", "star", "dataset", "other"]),
  dataset_click: new Set(["page", "json", "csv", "schema", "github"]),
  badge_click: new Set(["page", "copy_embed", "copy_markdown", "service_badge"]),
  error: new Set(["dataset_load", "changes_load", "pledge_error", "claim_error",
    "copy_error", "sponsor_load", "js_error", "donors_load"]),
  donation_preset: new Set(["3", "5", "10", "25", "custom"]),
};
const FILTER_RE = /^(nocard|noexpire):(on|off)$|^(free|access):(all|yes|no|api|app|both)$/;
function boundedKey(type, body) {
  const raw = String(body.key ?? body.value ?? "").trim().toLowerCase();
  if (ALLOW[type]) return ALLOW[type].has(raw) ? raw : null;
  if (type === "filter_use") return FILTER_RE.test(raw) ? raw : null;
  if (type === "outbound_click") return normalizeHost(body.host ?? body.key);
  if (type === "badge_fetch") return /^[a-z0-9][a-z0-9-]{0,80}$/.test(raw) ? raw : null;
  if (type === "sponsor_card_view" || type === "sponsor_card_click") {
    const id = Number(body.sponsor_id ?? raw.replace(/^sponsor:/, ""));
    return Number.isInteger(id) && id > 0 ? "sponsor:" + id : null;
  }
  return null;
}
// Returns {type, key, events:[{type,key}]} or {error}. A pageview also
// counts its coarse dimensions; every other event is a single counter.
export function validateEvent(body) {
  if (!body || !EVENT_TYPES.has(body.type)) return { error: "unknown event type" };
  if (body.type === "search" || body.type === "search_zero") {
    const q = normalizeQuery(body.query);
    if (!q) return { error: "query required (normalized, max 60 chars, no PII)" };
    return { type: body.type, key: q, events: [{ type: body.type, key: q }] };
  }
  if (body.type === "pageview") {
    const key = normalizePath(body.path);
    const events = [{ type: "pageview", key },
      { type: "referrer", key: normalizeHost(body.referrer_host ?? body.referrer) },
      { type: "language", key: normalizeLanguage(body.language) },
      { type: "page_type", key: pageType(key) },
      { type: "device", key: ALLOW.device.has(body.device) ? body.device : "unknown" }];
    return { type: "pageview", key, events };
  }
  if (ALLOW[body.type] || ["filter_use", "outbound_click", "badge_fetch",
      "sponsor_card_view", "sponsor_card_click"].includes(body.type)) {
    const key = boundedKey(body.type, body);
    if (!key) return { error: "key not allowed for " + body.type };
    return { type: body.type, key, events: [{ type: body.type, key }] };
  }
  const key = normalizePath(body.path);
  return { type: body.type, key, events: [{ type: body.type, key }] };
}

// ---- Badge SVG (shields-style, no external deps) ----
const escXml = s => String(s).replace(/[<>&"']/g, c => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;", "'": "&apos;" }[c]));
export function badgeSvg(label, value, color = "#2ea44f") {
  const textW = t => [...String(t)].reduce((a, ch) =>
    a + (ch.codePointAt(0) > 0x2e7f ? 11 : /[iljtf.,:;| ]/.test(ch) ? 4 : /[mwMW]/.test(ch) ? 9.5 : 6.8), 0);
  const lw = Math.ceil(12 + textW(label)), vw = Math.ceil(12 + textW(value)), w = lw + vw;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="20" role="img" aria-label="${escXml(label)}: ${escXml(value)}">`
    + `<title>${escXml(label)}: ${escXml(value)}</title>`
    + `<rect width="${lw}" height="20" fill="#555"/><rect x="${lw}" width="${vw}" height="20" fill="${color}"/>`
    + `<g fill="#fff" font-family="Verdana,Geneva,sans-serif" font-size="11" text-anchor="middle">`
    + `<text x="${lw / 2}" y="14">${escXml(label)}</text><text x="${lw + vw / 2}" y="14">${escXml(value)}</text></g></svg>`;
}
export function serviceBadge(entry, now = Date.now()) { // entry: {name, free, verified_at} | undefined
  if (!entry) return { status: 404, svg: badgeSvg("free tier", "unknown / removed service", "#999") };
  const verifiedMs = Date.parse(entry.verified_at || "");
  const future = Number.isFinite(verifiedMs) && verifiedMs > now + 86400e3;
  const stale = future || !Number.isFinite(verifiedMs) || now - verifiedMs > 90 * 86400e3;
  // Closed/winding-down is the headline state even when the record is
  // also stale or future-dated (cycle23).
  if (entry.service_status === "closed" || entry.service_status === "winding_down")
    return { status: 200, svg: badgeSvg("free tier",
      `${entry.service_status === "closed" ? "closed" : "winding down"}${future ? " · future-dated" : stale ? " · stale" : ""} · verified ${entry.verified_at || "unknown"}`.trim(), "#c0392b") };
  if (stale)
    return { status: 200, svg: badgeSvg("free tier",
      `${future ? "future-dated" : "stale"} · last verified ${entry.verified_at || "unknown"}`, "#d4a017") };
  if (entry.free && entry.offer_type === "finite_free")
    return { status: 200, svg: badgeSvg("free tier", `finite · verified ${entry.verified_at || ""}`.trim(), "#d4a017") };
  if (entry.free && entry.offer_type && entry.offer_type !== "recurring_free")
    return { status: 200, svg: badgeSvg("free tier", `${entry.offer_type.replace(/_/g, " ")} · verified ${entry.verified_at || ""}`.trim(), "#d4a017") };
  return entry.free
    ? { status: 200, svg: badgeSvg("free tier", `verified ${entry.verified_at || ""}`.trim(), "#2ea44f") }
    : { status: 200, svg: badgeSvg("free tier", `none · verified ${entry.verified_at || ""}`.trim(), "#c0392b") };
}

// ---- On-chain verification: quorum + confirmations, fail closed ----
// A single RPC answer is never trusted: at least RPC_QUORUM independent
// endpoints must agree on the receipt (status, block hash, transfers),
// the block at that height must still carry the same hash on those
// endpoints (canonical, not a fork), and at least RPC_QUORUM of them must
// see the block buried under MIN_CONFIRMATIONS blocks (same depth the
// poller waits for). Anything else is a retryable "not yet", never a
// positive: no false positives from one lying/lagging/reorged endpoint.
export const MIN_CONFIRMATIONS = 30;
export const RPC_QUORUM = 2;
export const SPONSOR_AMOUNT_MICRO = 29 * 1000000; // 29 USDT exactly
export const SPONSOR_PERIOD_DAYS = 30;
export const SPONSOR_RESERVE_MS = 48 * 3600e3; // slot held while paying
export const SPONSOR_SLOTS = 3; // rotating founding slots, never exclusive
export const SPONSOR_CLICK_GUARANTEE = 50; // clicks in first 30 days or next month free
export const SPONSOR_PRICE_LOCK_MONTHS = 6;

export function transferSignature(transfers) {
  return [...transfers]
    .sort((a, b) => a.log_index - b.log_index)
    .map(p => [String(p.tx_hash).toLowerCase(), p.log_index, p.block_number,
      String(p.from_addr).toLowerCase(), p.amount_micro].join(":"))
    .join("|");
}

// observations: one per RPC endpoint, {endpoint, head, receipt, blockHash}
// where receipt is the raw eth_getTransactionReceipt result (or null) and
// blockHash is the hash of eth_getBlockByNumber(receipt.blockNumber) on the
// same endpoint. Failed endpoints are simply absent/null fields.
export function decideQuorum(observations, { minConfirmations = MIN_CONFIRMATIONS, quorum = RPC_QUORUM } = {}) {
  const obs = (observations || []).filter(Boolean);
  const successful = [], failed = [], noTransfer = [];
  let notFound = 0;
  for (const o of obs) {
    if (!o.receipt) { if (o.head != null) notFound++; continue; }
    const r = o.receipt;
    const blockNumber = parseInt(r.blockNumber, 16);
    const blockHash = String(r.blockHash || "").toLowerCase();
    // Canonical check: the block now at that height must be the receipt's
    // block. Missing/mismatched hash = fork or unverifiable = ignore.
    if (!Number.isInteger(blockNumber) || !blockHash ||
        String(o.blockHash || "").toLowerCase() !== blockHash) continue;
    if (r.status !== "0x1") { failed.push(blockHash); continue; }
    const transfers = (r.logs || []).map(parseTransferLog).filter(Boolean);
    if (!transfers.length) { noTransfer.push(blockHash); continue; }
    successful.push({ blockNumber, blockHash, transfers,
      confirmations: o.head == null ? -1 : o.head - blockNumber,
      signature: blockHash + "|" + transferSignature(transfers) });
  }
  const groups = new Map();
  for (const s of successful) groups.set(s.signature, [...(groups.get(s.signature) || []), s]);
  const best = [...groups.values()].sort((a, b) => b.length - a.length)[0];
  if (best && best.length >= quorum) {
    const confs = best.map(s => s.confirmations).sort((a, b) => b - a);
    const guaranteed = confs[quorum - 1]; // depth the quorum itself sees
    if (guaranteed >= minConfirmations)
      return { ok: true, transfers: best[0].transfers, block_number: best[0].blockNumber,
        block_hash: best[0].blockHash, confirmations: guaranteed, agreeing: best.length };
    return { ok: false, reason: "insufficient_confirmations",
      confirmations: Math.max(0, guaranteed), required: minConfirmations, agreeing: best.length };
  }
  // Definitive negatives only on quorum agreement with no contrary
  // successful observation; every ambiguity stays a retryable no_quorum.
  if (!successful.length) {
    const agree = arr => arr.length >= quorum &&
      arr.filter(h => h === arr[0]).length >= quorum;
    if (agree(failed)) return { ok: false, reason: "failed", agreeing: failed.length };
    if (agree(noTransfer)) return { ok: false, reason: "no_transfer", agreeing: noTransfer.length };
    if (notFound >= quorum && !failed.length && !noTransfer.length)
      return { ok: false, reason: "not_found", agreeing: notFound };
  }
  return { ok: false, reason: "no_quorum", agreeing: best ? best.length : 0 };
}

// Sponsor payment = exactly one USDT transfer to the address, exactly
// 29 USDT. A pledge-style suffix amount, a short payment, or extra
// transfers in the same tx are not a sponsor payment (manual review).
export function sponsorPaymentCheck(transfers, expectedMicro = SPONSOR_AMOUNT_MICRO) {
  if (!transfers || transfers.length !== 1)
    return { ok: false, error: "sponsor payment must be a single USDT transfer" };
  if (!Number.isInteger(expectedMicro) || expectedMicro <= 0 ||
      transfers[0].amount_micro !== expectedMicro)
    return { ok: false,
      error: `sponsor payment must be exactly ${expectedMicro / 1000000} USDT` };
  return { ok: true, transfer: transfers[0] };
}

// Copy is accepted manually before registration; this only enforces the
// published shape (name <= 40, tagline <= 90, one https link).
export function validateSponsorCopy({ name, tagline, link, logo_url } = {}) {
  const f = filterName(name);
  if (!f.ok || !f.name) return { ok: false, error: f.error || "sponsor name required" };
  const t = String(tagline ?? "").normalize("NFKC").trim().replace(/\s+/g, " ");
  if (!t || t.length > 90) return { ok: false, error: "tagline required (max 90)" };
  if (/https?:|www\.|@|<|>|\b[a-z0-9-]+\.(com|net|org|io|xyz|top|example|dev|app|co)\b/i.test(t)) return { ok: false, error: "links not allowed in tagline" };
  let url;
  try { url = new URL(String(link ?? "")); } catch { return { ok: false, error: "link must be a valid https URL" }; }
  if (url.protocol !== "https:" || url.username || url.password)
    return { ok: false, error: "link must be a valid https URL" };
  let logo = null;
  if (logo_url != null && String(logo_url).trim() !== "") {
    const raw = String(logo_url).trim();
    // Same-origin only: an external logo is a tracking/hotlink vector
    // on every page that renders the card (cycle23).
    if (/^\/sponsors\/[a-z0-9][a-z0-9._-]*\.(png|jpg|jpeg|webp|svg)$/i.test(raw)) logo = raw;
    else return { ok: false, error: "logo_url must be a same-origin /sponsors/ file (external logos are not accepted)" };
  }
  return { ok: true, name: f.name, tagline: t, link: url.href, logo_url: logo };
}

// Effective sponsor state at `now`: an unpaid reservation past its 48 h
// hold and a live period past its end no longer block the slot.
export function sponsorEffectiveStatus(row, now) {
  if (!row) return null;
  if (row.status === "accepted" && row.reserved_until != null && now > row.reserved_until)
    return "reservation_expired";
  if (row.status === "live" && row.starts_at != null && now < row.starts_at)
    return "scheduled";
  if (row.status === "live" &&
      now <= Math.max(row.ends_at || 0, row.extension_ends_at || 0,
        row.bonus_ends_at || 0))
    return "live";
  if (row.status === "live" && row.ends_at != null && now > row.ends_at) return "ended";
  return row.status;
}
export function sponsorBlocksSlot(row, now) {
  return ["accepted", "paid", "live", "scheduled"].includes(sponsorEffectiveStatus(row, now));
}
export const sponsorOccupiesSlot = sponsorBlocksSlot;
// Guarantee state from clicks counted in the FIRST paid period only.
// Extension clicks never retroactively satisfy the guarantee.
export function sponsorGuarantee(row, firstPeriodClicks, now) {
  // Founding-only: regular/category steps never carry the guarantee,
  // whatever a legacy row's guarantee_target says.
  if (row && !row.founding && row.step !== "founding")
    return { target: null, clicks: Math.max(0, Number(firstPeriodClicks) || 0),
      remaining: null, status: "not_applicable",
      scope: row?.step === "category_sponsor" ? "category_card_clicks" : "main_card_clicks",
      extension_ends_at: row?.extension_ends_at ? new Date(row.extension_ends_at).toISOString() : null };
  const target = row?.guarantee_target || SPONSOR_CLICK_GUARANTEE;
  const clicks = Math.max(0, Number(firstPeriodClicks) || 0);
  let status = "not_started";
  if (row?.extension_granted_at) status = now <= row.extension_ends_at ? "extension_active" : "extension_completed";
  else if (row?.starts_at != null && row?.ends_at && now > row.ends_at)
    status = clicks >= target ? "met" : "extension_due";
  else if (row?.starts_at != null) status = clicks >= target ? "met" : "in_progress";
  return { target, clicks, remaining: Math.max(0, target - clicks), status,
    scope: row?.step === "category_sponsor" ? "category_card_clicks" : "main_card_clicks",
    extension_ends_at: row?.extension_ends_at ? new Date(row.extension_ends_at).toISOString() : null };
}
export function addMonthsMs(ms, months) {
  const d = new Date(ms); d.setUTCMonth(d.getUTCMonth() + months); return d.getTime();
}

export function timingSafeEqualStr(a, b) {
  const x = String(a ?? ""), y = String(b ?? "");
  let diff = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++)
    diff |= (x.charCodeAt(i) || 0) ^ (y.charCodeAt(i) || 0);
  return diff === 0 && x.length > 0;
}
