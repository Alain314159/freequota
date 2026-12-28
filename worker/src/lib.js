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
export const EVENT_TYPES = new Set(["pageview", "search", "search_zero",
  // Conversion funnel (key = path, like pageview): support/sponsor entry,
  // address/amount copy, pledge created, claim done, GitHub star click.
  "support_click", "sponsor_click", "copy_address", "copy_amount",
  "pledge_created", "claim_done", "star_click"]);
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
// Returns {type, key} to count, or {error}. key = path for pageview and
// conversion events, query for search*.
export function validateEvent(body) {
  if (!body || !EVENT_TYPES.has(body.type)) return { error: "unknown event type" };
  if (body.type !== "search" && body.type !== "search_zero")
    return { type: body.type, key: normalizePath(body.path) };
  const q = normalizeQuery(body.query);
  if (!q) return { error: "query required (normalized, max 60 chars, no PII)" };
  return { type: body.type, key: q };
}

// ---- Badge SVG (shields-style, no external deps) ----
const escXml = s => String(s).replace(/[<>&"']/g, c => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;", "'": "&apos;" }[c]));
export function badgeSvg(label, value, color = "#2ea44f") {
  const lw = 10 + label.length * 6.5, vw = 10 + value.length * 6.5, w = lw + vw;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="20" role="img" aria-label="${escXml(label)}: ${escXml(value)}">`
    + `<title>${escXml(label)}: ${escXml(value)}</title>`
    + `<rect width="${lw}" height="20" fill="#555"/><rect x="${lw}" width="${vw}" height="20" fill="${color}"/>`
    + `<g fill="#fff" font-family="Verdana,Geneva,sans-serif" font-size="11" text-anchor="middle">`
    + `<text x="${lw / 2}" y="14">${escXml(label)}</text><text x="${lw + vw / 2}" y="14">${escXml(value)}</text></g></svg>`;
}
export function serviceBadge(entry) { // entry: {name, free, verified_at} | undefined
  if (!entry) return { status: 404, svg: badgeSvg("free tier", "unknown service", "#999") };
  return entry.free
    ? { status: 200, svg: badgeSvg("free tier", `verified ${entry.verified_at || ""}`.trim(), "#2ea44f") }
    : { status: 200, svg: badgeSvg("free tier", "none", "#c0392b") };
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
export function sponsorPaymentCheck(transfers) {
  if (!transfers || transfers.length !== 1)
    return { ok: false, error: "sponsor payment must be a single USDT transfer" };
  if (transfers[0].amount_micro !== SPONSOR_AMOUNT_MICRO)
    return { ok: false, error: "sponsor payment must be exactly 29 USDT" };
  return { ok: true, transfer: transfers[0] };
}

// Copy is accepted manually before registration; this only enforces the
// published shape (name <= 40, tagline <= 90, one https link).
export function validateSponsorCopy({ name, tagline, link } = {}) {
  const f = filterName(name);
  if (!f.ok || !f.name) return { ok: false, error: f.error || "sponsor name required" };
  const t = String(tagline ?? "").normalize("NFKC").trim().replace(/\s+/g, " ");
  if (!t || t.length > 90) return { ok: false, error: "tagline required (max 90)" };
  if (/https?:|www\.|@|<|>|\b[a-z0-9-]+\.(com|net|org|io|xyz|top|example|dev|app|co)\b/i.test(t)) return { ok: false, error: "links not allowed in tagline" };
  let url;
  try { url = new URL(String(link ?? "")); } catch { return { ok: false, error: "link must be a valid https URL" }; }
  if (url.protocol !== "https:" || url.username || url.password)
    return { ok: false, error: "link must be a valid https URL" };
  return { ok: true, name: f.name, tagline: t, link: url.href };
}

// Effective sponsor state at `now`: an unpaid reservation past its 48 h
// hold and a live period past its end no longer block the slot.
export function sponsorEffectiveStatus(row, now) {
  if (!row) return null;
  if (row.status === "accepted" && row.reserved_until != null && now > row.reserved_until)
    return "reservation_expired";
  if (row.status === "live" && row.ends_at != null && now > row.ends_at) return "ended";
  return row.status;
}
export function sponsorBlocksSlot(row, now) {
  return ["accepted", "paid", "live"].includes(sponsorEffectiveStatus(row, now));
}

export function timingSafeEqualStr(a, b) {
  const x = String(a ?? ""), y = String(b ?? "");
  let diff = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++)
    diff |= (x.charCodeAt(i) || 0) ^ (y.charCodeAt(i) || 0);
  return diff === 0 && x.length > 0;
}
