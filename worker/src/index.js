import { ADDR, USDT, TRANSFER, filterName, pledgeAmountMicro, formatMicro, matchesPledge, parseTransferLog,
  validateEvent, serviceBadge, badgeSvg, MIN_CONFIRMATIONS, RPC_QUORUM, SPONSOR_AMOUNT_MICRO, SPONSOR_PERIOD_DAYS, SPONSOR_RESERVE_MS,
  decideQuorum, sponsorPaymentCheck, validateSponsorCopy, sponsorEffectiveStatus, sponsorBlocksSlot,
  SPONSOR_SLOTS, SPONSOR_CLICK_GUARANTEE, SPONSOR_PRICE_LOCK_MONTHS, sponsorGuarantee, addMonthsMs,
  timingSafeEqualStr } from "./lib.js";
import { BADGE_SERVICES } from "./services-badge.js";
import { handleApi, handleMcp } from "./agent-api.js";
import { validateFollow, isAlertableChange, changeKey, alertPayload, alertEmail } from "./follow.js";
import { SERVICES, CHANGES, META } from "./dataset.js";
import { handleNewsletter, queueWeeklyIssue } from "./newsletter.js";
import { handleNotify, queueNotifyAlerts } from "./notify.js";
import { handleClaim } from "./claim.js";
import { handleAccount } from "./account.js";
import { handleTrust, badgeReviewState } from "./trust.js";
import { handleCommunity } from "./community.js";
import { CARD_STEPS, CATEGORIES as SPONSOR_CATEGORIES, stepsPublic } from "./sponsor-steps.js";
import { withCache, CACHE_VERSION } from "./cache-proxy.js";
// Independent public BSC endpoints. Verification needs RPC_QUORUM of them
// agreeing (see decideQuorum); one down or lying endpoint can neither
// create a false positive nor block a real payment on its own.
const RPC_ENDPOINTS = [
  "https://bsc-dataseed.bnbchain.org",
  "https://bsc-rpc.publicnode.com",
  "https://bsc.rpc.blxrbdn.com",
];
// Log discovery stays on publicnode (dataseed/bloXroute refuse
// eth_getLogs on their public tiers, checked 2026-12-27); every transfer
// it reports is then verified by receipt quorum before being recorded,
// so a lying log source cannot create a donation or a paid sponsor.
const LOGS_ENDPOINT = RPC_ENDPOINTS[1];
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET,HEAD,POST,PUT,DELETE,OPTIONS", "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret, X-Owner-Token, Authorization, MCP-Protocol-Version, Mcp-Session-Id", "Access-Control-Expose-Headers": "Mcp-Session-Id, X-FreeQuota-Cache, X-FreeQuota-Cache-Version, X-FreeQuota-Dataset-Generated, X-FreeQuota-Api-Version" };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...CORS } });
async function rpc(url, method, params) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 6000);
  let r;
  try {
    r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
      signal: ctl.signal,
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  } finally { clearTimeout(timer); }
  if (!r.ok) throw new Error("rpc http " + r.status);
  const d = await r.json(); if (d.error) throw new Error("rpc " + JSON.stringify(d.error));
  return d.result;
}
const hex = n => "0x" + n.toString(16);

// One observation per endpoint: receipt + that endpoint's head + the hash
// of the block now at the receipt's height (canonical check). Endpoints
// that error or time out contribute an empty observation.
async function observeTx(txHash) {
  return Promise.all(RPC_ENDPOINTS.map(async endpoint => {
    try {
      const receipt = await rpc(endpoint, "eth_getTransactionReceipt", [txHash]);
      const head = parseInt(await rpc(endpoint, "eth_blockNumber", []), 16);
      let blockHash = null;
      if (receipt?.blockNumber) {
        const block = await rpc(endpoint, "eth_getBlockByNumber", [receipt.blockNumber, false]);
        blockHash = block?.hash ?? null;
      }
      return { endpoint, head: Number.isInteger(head) ? head : null, receipt, blockHash };
    } catch { return { endpoint, head: null, receipt: null, blockHash: null }; }
  }));
}
async function verifyTransferTx(txHash) {
  return decideQuorum(await observeTx(txHash));
}
function verificationError(v) { // decideQuorum failure -> HTTP response
  if (v.reason === "insufficient_confirmations")
    return json({ error: `waiting for confirmations (${v.confirmations}/${v.required}); retry in a few minutes`,
      confirmations: v.confirmations, required: v.required, retry: true }, 409);
  if (v.reason === "not_found" || v.reason === "failed")
    return json({ error: "transaction not found or failed" }, 404);
  if (v.reason === "no_transfer")
    return json({ error: "no USDT transfer to the donation address in this tx" }, 400);
  return json({ error: "could not verify against enough RPC endpoints; retry later", retry: true }, 503);
}

// ---- Sponsors: accepted manually (copy approved first), payment then
// confirmed automatically on-chain. Registration is admin-only and fails
// closed until SPONSOR_ADMIN_SECRET is set as a Worker secret.
const sponsorsReady = new WeakSet();
async function ensureSponsors(env) {
  if (sponsorsReady.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS sponsors(
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, tagline TEXT NOT NULL, link TEXT NOT NULL,
    amount_micro INTEGER NOT NULL, period_days INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'accepted', copy_approved_at INTEGER NOT NULL,
    accepted_at INTEGER NOT NULL, reserved_until INTEGER,
    tx_hash TEXT UNIQUE, log_index INTEGER, block_number INTEGER, from_addr TEXT,
    paid_confirmed_at INTEGER, starts_at INTEGER, ends_at INTEGER,
    confirm_token_hash TEXT, logo_url TEXT, founding INTEGER NOT NULL DEFAULT 0,
    guarantee_target INTEGER NOT NULL DEFAULT 50, price_locked_until INTEGER,
    extension_starts_at INTEGER, extension_ends_at INTEGER,
    extension_granted_at INTEGER, extension_reason TEXT)`).run();
  // Existing deployed tables predate the 3-slot/guarantee model: add the
  // new columns in place (SQLite has no ADD COLUMN IF NOT EXISTS).
  const cols = new Set(((await env.DB.prepare("PRAGMA table_info(sponsors)").all()).results || [])
    .map(r => r.name));
  for (const [name, ddl] of [["logo_url", "TEXT"], ["founding", "INTEGER NOT NULL DEFAULT 0"],
      ["guarantee_target", "INTEGER NOT NULL DEFAULT 50"], ["price_locked_until", "INTEGER"],
      ["extension_starts_at", "INTEGER"], ["extension_ends_at", "INTEGER"],
      ["extension_granted_at", "INTEGER"], ["extension_reason", "TEXT"],
      ["step", "TEXT"], ["category", "TEXT"], ["bonus_ends_at", "INTEGER"]])
    if (!cols.has(name)) await env.DB.prepare(`ALTER TABLE sponsors ADD COLUMN ${name} ${ddl}`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS sponsor_metrics_daily(
    sponsor_id INTEGER NOT NULL, day TEXT NOT NULL, kind TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(sponsor_id, day, kind))`).run();
  sponsorsReady.add(env.DB);
}
function isAdmin(req, env) {
  return !!env.SPONSOR_ADMIN_SECRET &&
    timingSafeEqualStr(req.headers.get("X-Admin-Secret") || "", env.SPONSOR_ADMIN_SECRET);
}
function adminGate(req, env) {
  if (!env.SPONSOR_ADMIN_SECRET) return json({ error: "sponsor admin not configured" }, 503);
  if (!isAdmin(req, env)) return json({ error: "admin secret required" }, 401);
  return null;
}
async function sha(s) { const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join(""); }

const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
async function sponsorMetric(env, id, kind, fromMs, toMs) {
  const r = await env.DB.prepare(`SELECT COALESCE(SUM(count),0) c FROM sponsor_metrics_daily
    WHERE sponsor_id=? AND kind=? AND day>=? AND day<?`)
    .bind(id, kind, dayOf(fromMs), dayOf(toMs + 86400e3)).all();
  return r.results?.[0]?.c || 0;
}
// Daily buckets cannot split the exact start/end hour; the guarantee
// counts whole UTC days from the live day through the end day. That is
// sponsor-favourable at both edges and stated in the terms/report.
async function firstPeriodClicks(env, row) {
  if (!row.starts_at || !row.ends_at) return 0;
  const r = await env.DB.prepare(`SELECT COALESCE(SUM(count),0) c FROM sponsor_metrics_daily
    WHERE sponsor_id=? AND kind='click' AND day>=? AND day<=?`)
    .bind(row.id, dayOf(row.starts_at), dayOf(row.ends_at)).all();
  return r.results?.[0]?.c || 0;
}
// Automatic guarantee: a live sponsor under 50 first-period clicks when
// the period ends gets the next 30 days free, recorded in the row (not
// just promised in text). Idempotent; runs from cron and status reads.
async function evaluateSponsorExtensions(env, now = Date.now()) {
  await ensureSponsors(env);
  const rows = (await env.DB.prepare("SELECT * FROM sponsors WHERE status='live'").all()).results;
  let granted = 0;
  for (const row of rows) {
    if (!row.founding || !row.guarantee_target) continue; // guarantee is founding-only
    if (!row.ends_at || now <= row.ends_at || row.extension_granted_at) continue;
    if (await firstPeriodClicks(env, row) >= (row.guarantee_target || SPONSOR_CLICK_GUARANTEE)) continue;
    const extStarts = Math.max(row.ends_at, row.bonus_ends_at || 0);
    const extEnds = extStarts + SPONSOR_PERIOD_DAYS * 86400e3;
    const upd = await env.DB.prepare(`UPDATE sponsors SET extension_starts_at=?, extension_ends_at=?,
      extension_granted_at=?, extension_reason='click_guarantee' WHERE id=? AND extension_granted_at IS NULL`)
      .bind(extStarts, extEnds, now, row.id).run();
    granted += upd.meta.changes;
  }
  return granted;
}

export async function poll(env) {
  await ensureSponsors(env);
  await evaluateSponsorExtensions(env).catch(e => console.error("sponsor extensions", e.message));
  await dispatchFollowAlerts(env).catch(e => console.error("follow alerts", e.message));
  // Weekly newsletter: dedupe (UNIQUE subscriber/week) makes every
  // 5-minute tick safe; queues at most one issue per subscriber/week,
  // and none in a week with zero verified changes.
  await queueWeeklyIssue(env).catch(e => console.error("newsletter", e.message));
  // Notify-me (quarantine/card-unknown/service-change): dedupe keys and
  // advancing baselines make every tick safe; alerts only queue here,
  // Himalaya dispatch sends them from the outbox.
  await queueNotifyAlerts(env).catch(e => console.error("notify", e.message));
  await ensureAnalytics(env).catch(() => {});
  // Search text is retained 180 days max; coarse counters are kept.
  await env.DB.prepare(`DELETE FROM analytics_counters WHERE type IN ('search','search_zero')
    AND day < date('now','-180 days')`).run().catch(() => {});
  // Retention max 13 months (395 days) for counters and pseudonymous IDs.
  for (const sql of [
    "DELETE FROM analytics_counters WHERE day < date('now','-395 days')",
    "DELETE FROM analytics_visitor_days WHERE day < date('now','-395 days')",
    "DELETE FROM analytics_sessions WHERE day < date('now','-395 days')",
    "DELETE FROM analytics_visitors WHERE last_day < date('now','-395 days')",
    "DELETE FROM sponsor_click_dedupe WHERE day < date('now','-40 days')",
    "DELETE FROM analytics_ip_days WHERE day < date('now','-40 days')",
  ]) await env.DB.prepare(sql).run().catch(() => {});
  // Quorum head: the height at least RPC_QUORUM endpoints have reached,
  // buried under MIN_CONFIRMATIONS. Fewer than quorum heads = abort
  // without touching the cursor; the next cron retries.
  const heads = (await Promise.all(RPC_ENDPOINTS.map(u =>
    rpc(u, "eth_blockNumber", []).then(h => parseInt(h, 16)).catch(() => null))))
    .filter(h => Number.isInteger(h)).sort((a, b) => b - a);
  if (heads.length < RPC_QUORUM) throw new Error("rpc quorum unavailable for head");
  const target = heads[RPC_QUORUM - 1] - MIN_CONFIRMATIONS;
  const row = await env.DB.prepare("SELECT value FROM state WHERE key='cursor'").first();
  let cursor = row ? parseInt(row.value) : target - 600;
  if (target - cursor > 9000) cursor = target - 9000; // pruned history guard; claim-by-hash covers gaps
  let found = 0, sponsorsPaid = 0;
  while (cursor < target) {
    const to = Math.min(cursor + 9000, target);
    const logs = await rpc(LOGS_ENDPOINT, "eth_getLogs",
      [{ address: USDT, fromBlock: hex(cursor + 1), toBlock: hex(to),
        topics: [TRANSFER, null, "0x" + "0".repeat(24) + ADDR.slice(2).toLowerCase()] }]);
    const discovered = (logs || []).map(parseTransferLog).filter(Boolean);
    // Verify each discovered transfer by receipt quorum (cached per tx)
    // before recording it. Definitive quorum negative = fake/stale log,
    // skip it. Inconclusive = abort with the cursor unmoved and retry
    // next cron; already-recorded transfers are not re-verified, so a
    // dust flood only ever costs one verification per real transfer.
    const verifiedTx = new Map();
    let newVerifications = 0, deferred = false;
    for (const p of discovered) {
      const txKey = p.tx_hash.toLowerCase();
      const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE tx_hash=?")
        .bind(txKey).first();
      const existing = await env.DB.prepare(
        "SELECT id FROM donations WHERE lower(tx_hash)=? AND log_index=?")
        .bind(txKey, p.log_index).first();
      const alreadyDone = !!existing || (sponsor && sponsor.status !== "accepted");
      if (!alreadyDone) {
        if (!verifiedTx.has(txKey)) {
          if (newVerifications >= 50) { deferred = true; break; }
          newVerifications++;
          verifiedTx.set(txKey, await verifyTransferTx(p.tx_hash));
        }
        const v = verifiedTx.get(txKey);
        if (!v.ok) {
          if (["not_found", "failed", "no_transfer"].includes(v.reason)) continue;
          throw new Error("rpc quorum unavailable verifying " + txKey + " (" + v.reason + ")");
        }
        const real = v.transfers.find(t => t.log_index === p.log_index);
        if (!real || real.amount_micro !== p.amount_micro ||
            real.from_addr.toLowerCase() !== p.from_addr.toLowerCase())
          continue; // log source invented/altered this transfer
        p.amount_micro = real.amount_micro; p.from_addr = real.from_addr;
        p.block_number = real.block_number;
      }
      // A registered sponsor payment is never a donation: confirm it
      // automatically (amount must be exactly 29 USDT) and keep it off
      // the donors wall and out of the donation total.
      if (sponsor) {
        if (sponsor.status === "accepted" &&
            sponsorPaymentCheck([p], sponsor.amount_micro).ok) {
          await env.DB.prepare(`UPDATE sponsors SET status='paid', log_index=?, block_number=?,
            from_addr=?, paid_confirmed_at=? WHERE id=?`)
            .bind(p.log_index, p.block_number, p.from_addr, Date.now(), sponsor.id).run();
          sponsorsPaid++;
        }
        await env.DB.prepare("DELETE FROM donations WHERE lower(tx_hash)=? AND log_index=?")
          .bind(txKey, p.log_index).run();
        continue;
      }
      if (existing) continue;
      const pledges = (await env.DB.prepare(
        "SELECT * FROM pledges WHERE status='active' AND expires_at>? ORDER BY created_at").bind(Date.now()).all()).results;
      const pledgeMatches = pledges.filter(pl => matchesPledge(p.amount_micro, pl.amount_micro));
      // Ambiguous suffix (more than one active pledge could claim this
      // amount) never guesses a name: record anonymous, manual review.
      const match = pledgeMatches.length === 1 ? pledgeMatches[0] : null;
      const ins = await env.DB.prepare(
        "INSERT OR IGNORE INTO donations(tx_hash,log_index,block_number,from_addr,amount_micro,name,pledge_id,created_at) VALUES(?,?,?,?,?,?,?,?)")
        .bind(p.tx_hash, p.log_index, p.block_number, p.from_addr, p.amount_micro, match?.name ?? null, match?.id ?? null, Date.now()).run();
      if (ins.meta.changes && match) { found++;
        await env.DB.prepare("UPDATE pledges SET status='matched' WHERE id=?").bind(match.id).run(); }
    }
    if (deferred) break; // cursor unmoved; next poll resumes past recorded ones
    cursor = to;
    await env.DB.prepare("INSERT INTO state(key,value) VALUES('cursor',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value")
      .bind(String(cursor)).run();
  }
  await env.DB.prepare("INSERT INTO state(key,value) VALUES('last_poll',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value")
    .bind(String(Date.now())).run();
  return { cursor, target, found, sponsorsPaid };
}

async function pledge(req, env) {
  const body = await req.json().catch(() => ({}));
  if (env.TURNSTILE_SECRET) {
    const v = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST",
      body: new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: body.turnstile || "" }) }).then(r => r.json());
    if (!v.success) return json({ error: "turnstile failed" }, 403);
  }
  const f = filterName(body.name); if (!f.ok) return json({ error: f.error }, 400);
  const base = body.amount;
  if (typeof base !== "number" || !Number.isInteger(base) || base < 1 || base > 10000)
    return json({ error: "amount must be a whole number of USDT between 1 and 10000" }, 400);
  const ipHash = await sha((req.headers.get("CF-Connecting-IP") || "?") + (env.IP_SALT || "ftr"));
  const now = Date.now();
  const recent = await env.DB.prepare("SELECT COUNT(*) c FROM pledges WHERE ip_hash=? AND created_at>?").bind(ipHash, now - 3600e3).first();
  const today = await env.DB.prepare("SELECT COUNT(*) c FROM pledges WHERE created_at>?").bind(now - 86400e3).first();
  if (recent.c >= 5 || today.c >= 200) return json({ error: "rate limited, try later" }, 429);
  for (let i = 0; i < 20; i++) {
    const code = 1000 + Math.floor(Math.random() * 9000);
    const amountMicro = pledgeAmountMicro(base, code);
    const clash = await env.DB.prepare("SELECT id FROM pledges WHERE amount_micro=? AND expires_at>?")
      .bind(amountMicro, now - 30 * 86400e3).first(); // 30d quarantine
    if (clash) continue;
    await env.DB.prepare("INSERT INTO pledges(code,base_usdt,amount_micro,name,ip_hash,created_at,expires_at) VALUES(?,?,?,?,?,?,?)")
      .bind(code, base, amountMicro, f.name, ipHash, now, now + 72 * 3600e3).run();
    return json({ address: ADDR, network: "BNB Smart Chain (BEP-20)", token: "USDT",
      exact_amount: formatMicro(amountMicro), name: f.name, expires_at: new Date(now + 72 * 3600e3).toISOString(), valid_hours: 72,
      note: "Send exactly this amount within 72 hours; the decimals identify your name on the public wall. After 72 hours the exact-amount match expires." });
  }
  return json({ error: "could not allocate code, retry" }, 503);
}

async function claim(req, env) {
  const bk = "donate-claim:" + (await ipHashToday(req, env)) + ":" +
    Math.floor(Date.now() / 60000);
  const bn = (rateBuckets.get(bk) || 0) + 1; rateBuckets.set(bk, bn);
  if (bn > 10) return json({ error: "rate limited" }, 429);
  const body = await req.json().catch(() => ({}));
  const f = filterName(body.name); if (!f.ok || !f.name) return json({ error: f.error || "name required" }, 400);
  if (!/^0x[0-9a-fA-F]{64}$/.test(body.tx_hash || "")) return json({ error: "bad tx hash" }, 400);
  await ensureSponsors(env);
  const sponsorTx = await env.DB.prepare("SELECT id FROM sponsors WHERE tx_hash=?")
    .bind(body.tx_hash.toLowerCase()).first();
  if (sponsorTx) return json({ error: "this is a sponsor payment, not a donation" }, 409);
  // Quorum + MIN_CONFIRMATIONS, fail closed (see decideQuorum): a fresh
  // or single-endpoint-only transaction claims nothing yet.
  const v = await verifyTransferTx(body.tx_hash);
  if (!v.ok) return verificationError(v);
  let claimed = 0, belowMinimum = 0;
  for (const p of v.transfers) {
    if (p.amount_micro < 1000000) { belowMinimum++; continue; } // wall minimum 1 USDT
    const existing = await env.DB.prepare("SELECT id,name FROM donations WHERE tx_hash=? AND log_index=?").bind(p.tx_hash, p.log_index).first();
    if (existing?.name) continue; // already claimed/matched; suffix wins
    if (existing) { await env.DB.prepare("UPDATE donations SET name=? WHERE id=?").bind(f.name, existing.id).run(); claimed++; }
    else { const ins = await env.DB.prepare("INSERT OR IGNORE INTO donations(tx_hash,log_index,block_number,from_addr,amount_micro,name,created_at) VALUES(?,?,?,?,?,?,?)")
      .bind(p.tx_hash, p.log_index, p.block_number, p.from_addr, p.amount_micro, f.name, Date.now()).run();
      claimed += ins.meta.changes; }
  }
  if (!claimed && belowMinimum)
    return json({ ok: false, claimed: 0, below_wall_minimum: belowMinimum,
      error: "donation is below the 1 USDT donors-wall minimum; the name would never show, so it was not attached" }, 422);
  return json({ ok: claimed > 0, claimed, name: f.name,
    name_proof: "self_asserted_tx_hash",
    note: "Knowing a public tx hash is not proof you sent it; the name is self-asserted. The exact-amount pledge (72h) is the proof route for the wall.",
    confirmations: v.confirmations, block_number: v.block_number });
}


// ---- Sponsor registry ----
// Flow stays manual-first: copy is accepted by a human (GitHub issue),
// then an admin registers the accepted sponsor here. Only then can the
// 29 USDT payment be confirmed automatically on-chain (quorum +
// confirmations, exact amount, matched by hash) via /confirm or poll().
// The card going live is again a manual admin step; the 30 days count
// from that day, per the published terms.
async function sponsorRegister(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  if (body.copy_approved !== true)
    return json({ error: "copy must be manually approved before registering (copy_approved: true)" }, 400);
  const copy = validateSponsorCopy(body);
  if (!copy.ok) return json({ error: copy.error }, 400);
  // Step/category/amount are honoured, never silently ignored. Only
  // card steps live in this registry; fast-track/relaunch/coupon are
  // manual fulfilment and are rejected here instead of becoming a card.
  let step = body.step == null ? null : String(body.step);
  if (step && !CARD_STEPS[step])
    return json({ error: `step must be one of: ${Object.keys(CARD_STEPS).join(", ")} (fast_track/relaunch/verified_coupon are manual, not sponsor cards)` }, 400);
  let category = body.category == null ? null : String(body.category);
  if (step === "category_sponsor") {
    if (!SPONSOR_CATEGORIES.includes(category))
      return json({ error: `category_sponsor requires category one of: ${SPONSOR_CATEGORIES.join(", ")}` }, 400);
  } else if (category != null) {
    return json({ error: "category is only valid with step=category_sponsor" }, 400);
  }
  let txHash = null;
  if (body.tx_hash != null && body.tx_hash !== "") {
    if (!/^0x[0-9a-fA-F]{64}$/.test(body.tx_hash)) return json({ error: "bad tx hash" }, 400);
    txHash = body.tx_hash.toLowerCase();
  }
  await ensureSponsors(env);
  const now = Date.now();
  const rows = (await env.DB.prepare("SELECT * FROM sponsors ORDER BY id").all()).results;
  // An expired unpaid reservation never consumes a founding slot.
  const foundingTaken = rows.filter(r =>
    (r.founding || r.step === "founding") &&
    !["cancelled", "reservation_expired"].includes(sponsorEffectiveStatus(r, now))).length;
  if (!step) step = foundingTaken < SPONSOR_SLOTS ? "founding" : "regular";
  if (step === "founding" && foundingTaken >= SPONSOR_SLOTS)
    return json({ error: "founding slots are taken; register as regular (49 USDT)" }, 409);
  const spec = CARD_STEPS[step];
  const amountMicro = spec.price_usdt * 1000000;
  if (body.amount_usdt != null && (typeof body.amount_usdt !== "number" || body.amount_usdt !== spec.price_usdt))
    return json({ error: `amount_usdt must be exactly ${spec.price_usdt} for step ${step}` }, 400);
  if (body.amount_micro != null && (typeof body.amount_micro !== "number" || body.amount_micro !== amountMicro))
    return json({ error: `amount_micro must be exactly ${amountMicro} for step ${step}` }, 400);
  if (body.period_days != null && Number(body.period_days) !== spec.period_days)
    return json({ error: `period_days must be ${spec.period_days} for step ${step}` }, 400);
  const blocking = rows.filter(r => sponsorBlocksSlot(r, now) &&
    (step === "category_sponsor"
      ? r.step === "category_sponsor" && r.category === category
      : r.step !== "category_sponsor"));
  const slotsTotal = step === "category_sponsor" ? 1 : SPONSOR_SLOTS;
  if (blocking.length >= slotsTotal) return json({ error: "all sponsor slots taken",
    slots_total: slotsTotal, slots_used: blocking.length, step, category }, 409);
  if (txHash && rows.some(r => r.tx_hash === txHash))
    return json({ error: "tx hash already registered to another sponsor" }, 409);
  const token = [...crypto.getRandomValues(new Uint8Array(32))]
    .map(x => x.toString(16).padStart(2, "0")).join("");
  const founding = step === "founding" ? 1 : 0;
  const priceLockedUntil = founding ? addMonthsMs(now, SPONSOR_PRICE_LOCK_MONTHS) : null;
  const ins = await env.DB.prepare(`INSERT INTO sponsors(name,tagline,link,amount_micro,period_days,
    status,copy_approved_at,accepted_at,reserved_until,tx_hash,confirm_token_hash,logo_url,
    founding,guarantee_target,price_locked_until,step,category)
    VALUES(?,?,?,?,?,'accepted',?,?,?,?,?,?,?,?,?,?,?)`)
    .bind(copy.name, copy.tagline, copy.link, amountMicro, spec.period_days,
      now, now, now + SPONSOR_RESERVE_MS, txHash, await sha(token), copy.logo_url,
      founding, founding ? SPONSOR_CLICK_GUARANTEE : 0, priceLockedUntil, step, category).run();
  return json({ ok: true, sponsor_id: ins.meta.last_row_id, status: "accepted",
    step, category, amount_usdt: spec.price_usdt.toFixed(6),
    period_days: spec.period_days, bonus_days: spec.bonus_days || 0,
    address: ADDR, network: "BNB Smart Chain (BEP-20)", token: "USDT",
    reserved_until: new Date(now + SPONSOR_RESERVE_MS).toISOString(),
    confirm_token: token, founding: !!founding,
    click_guarantee: founding ? SPONSOR_CLICK_GUARANTEE : null,
    price_locked_until: priceLockedUntil ? new Date(priceLockedUntil).toISOString() : null,
    note: "Give confirm_token to the sponsor to submit the payment hash; payment is then verified automatically. Copy stays unpublished until /api/sponsor/live." });
}

async function sponsorConfirm(req, env) {
  const body = await req.json().catch(() => ({}));
  if (!/^0x[0-9a-fA-F]{64}$/.test(body.tx_hash || "")) return json({ error: "bad tx hash" }, 400);
  const txHash = body.tx_hash.toLowerCase();
  await ensureSponsors(env);
  let sponsor = null;
  if (body.sponsor_id != null)
    sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(body.sponsor_id).first();
  if (!sponsor)
    sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE tx_hash=?").bind(txHash).first();
  if (!sponsor) {
    const waiting = (await env.DB.prepare(
      "SELECT * FROM sponsors WHERE status='accepted' ORDER BY id").all()).results
      .filter(r => sponsorEffectiveStatus(r, Date.now()) === "accepted");
    if (waiting.length === 1) sponsor = waiting[0];
  }
  if (!sponsor) return json({ error: "no accepted sponsor awaiting this payment" }, 404);
  if (sponsor.status === "paid" || sponsor.status === "live") {
    if (sponsor.tx_hash === txHash)
      return json({ ok: true, sponsor_id: sponsor.id, status: sponsor.status, already_confirmed: true });
    return json({ error: "sponsor already confirmed with a different tx" }, 409);
  }
  if (sponsor.status !== "accepted")
    return json({ error: "sponsor is not awaiting payment", status: sponsor.status }, 409);
  if (sponsorEffectiveStatus(sponsor, Date.now()) !== "accepted")
    return json({ error: "48h reservation expired; re-register the sponsor" }, 409);
  if (sponsor.tx_hash && sponsor.tx_hash !== txHash)
    return json({ error: "tx hash does not match the registered hash" }, 409);
  // Who may attach this hash: admin, the sponsor's one-time confirm
  // token, or nobody new when the admin pre-registered the exact hash.
  const tokenOk = !!body.confirm_token && !!sponsor.confirm_token_hash &&
    timingSafeEqualStr(await sha(String(body.confirm_token)), sponsor.confirm_token_hash);
  // A pre-registered hash is not authorization: knowing the hash
  // (public on-chain) must not confirm without token/admin.
  if (!isAdmin(req, env) && !tokenOk)
    return json({ error: "confirm token or admin secret required" }, 401);
  const clash = await env.DB.prepare("SELECT id FROM sponsors WHERE tx_hash=? AND id<>?")
    .bind(txHash, sponsor.id).first();
  if (clash) return json({ error: "tx hash already registered to another sponsor" }, 409);
  const v = await verifyTransferTx(txHash);
  if (!v.ok) return verificationError(v);
  const check = sponsorPaymentCheck(v.transfers, sponsor.amount_micro);
  if (!check.ok) return json({ error: check.error }, 400);
  const p = check.transfer, now = Date.now();
  await env.DB.prepare(`UPDATE sponsors SET status='paid', tx_hash=?, log_index=?, block_number=?,
    from_addr=?, paid_confirmed_at=?, confirm_token_hash=NULL WHERE id=? AND status='accepted'`)
    .bind(txHash, p.log_index, p.block_number, p.from_addr, now, sponsor.id).run();
  // Exclusion: if the poller recorded this transfer as a donation before
  // the hash was attached, remove it from the wall and the total.
  const removed = await env.DB.prepare("DELETE FROM donations WHERE lower(tx_hash)=?").bind(txHash).run();
  return json({ ok: true, sponsor_id: sponsor.id, status: "paid",
    amount_usdt: (sponsor.amount_micro / 1000000).toFixed(6),
    confirmations: v.confirmations, block_number: v.block_number,
    donation_rows_removed: removed.meta.changes,
    note: "Payment confirmed automatically. The 30 days start when the card goes live (admin: /api/sponsor/live)." });
}

async function sponsorLive(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  await ensureSponsors(env);
  const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(body.sponsor_id).first();
  if (!sponsor) return json({ error: "sponsor not found" }, 404);
  if (sponsor.status !== "paid")
    return json({ error: "only a paid sponsor can go live", status: sponsor.status }, 409);
  const starts = body.starts_at ? Date.parse(body.starts_at) : Date.now();
  if (!Number.isFinite(starts) || starts > Date.now() + 90 * 86400e3 ||
      starts < Date.now() - 90 * 86400e3)
    return json({ error: "starts_at must be within 90 days of now" }, 400);
  const periodDays = Number(sponsor.period_days) || SPONSOR_PERIOD_DAYS;
  const ends = starts + periodDays * 86400e3;
  // Founding bonus: first 3 founding sponsors get +30 bonus days in the
  // same slot, recorded separately so the click guarantee (first paid
  // period) is not conflated with it.
  const bonusEnds = sponsor.founding ? ends + 30 * 86400e3 : null;
  if (sponsor.step === "category_sponsor") {
    const rows = (await env.DB.prepare("SELECT * FROM sponsors WHERE id<>?").bind(sponsor.id).all()).results;
    if (rows.some(r => r.step === "category_sponsor" && r.category === sponsor.category &&
        sponsorEffectiveStatus(r, Math.max(Date.now(), starts)) === "live"))
      return json({ error: "category slot already live" }, 409);
  }
  const priceLockedUntil = sponsor.founding
    ? addMonthsMs(starts, SPONSOR_PRICE_LOCK_MONTHS) : null;
  const upd = await env.DB.prepare(`UPDATE sponsors SET status='live', starts_at=?, ends_at=?,
    bonus_ends_at=?, price_locked_until=? WHERE id=? AND status='paid'`)
    .bind(starts, ends, bonusEnds, priceLockedUntil, sponsor.id).run();
  if (!upd.meta.changes) return json({ error: "sponsor is no longer paid" }, 409);
  return json({ ok: true, sponsor_id: sponsor.id, status: "live",
    starts_at: new Date(starts).toISOString(), ends_at: new Date(ends).toISOString(),
    bonus_ends_at: bonusEnds ? new Date(bonusEnds).toISOString() : null });
}

async function sponsorCancel(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  await ensureSponsors(env);
  const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(body.sponsor_id).first();
  if (!sponsor) return json({ error: "sponsor not found" }, 404);
  if (!["accepted", "paid", "live"].includes(sponsor.status))
    return json({ error: "only an accepted/paid/live sponsor can be cancelled", status: sponsor.status }, 409);
  await env.DB.prepare("UPDATE sponsors SET status='cancelled', confirm_token_hash=NULL WHERE id=?")
    .bind(sponsor.id).run();
  return json({ ok: true, sponsor_id: sponsor.id, status: "cancelled",
    note: "Slot freed. Any refund is sent manually to the paying address." });
}

async function sponsorPublic(env, row, now) {
  const clicks = await firstPeriodClicks(env, row);
  return { id: row.id, name: row.name, tagline: row.tagline, link: row.link,
    logo_url: row.logo_url || null, founding: !!row.founding,
    starts_at: row.starts_at ? new Date(row.starts_at).toISOString() : null,
    ends_at: row.ends_at ? new Date(row.ends_at).toISOString() : null,
    step: row.step || (row.founding ? "founding" : "regular"),
    category: row.category || null,
    amount_usdt: row.amount_micro ? (row.amount_micro / 1000000).toFixed(6) : null,
    bonus_ends_at: row.bonus_ends_at ? new Date(row.bonus_ends_at).toISOString() : null,
    extension_ends_at: row.extension_ends_at ? new Date(row.extension_ends_at).toISOString() : null,
    price_locked_until: row.price_locked_until ? new Date(row.price_locked_until).toISOString() : null,
    effective_status: sponsorEffectiveStatus(row, now),
    guarantee: sponsorGuarantee(row, clicks, now) };
}
async function sponsorStatus(env) {
  await evaluateSponsorExtensions(env);
  const now = Date.now();
  const rows = (await env.DB.prepare("SELECT * FROM sponsors ORDER BY id").all()).results;
  const eff = rows.map(r => ({ ...r, effective: sponsorEffectiveStatus(r, now) }));
  const live = eff.filter(r => r.effective === "live" && r.step !== "category_sponsor");
  const category_sponsors = {};
  for (const r of eff.filter(r => r.effective === "live" && r.step === "category_sponsor" && r.category))
    category_sponsors[r.category] = await sponsorPublic(env, r, now);
  const used = eff.filter(r => sponsorBlocksSlot(r, now) &&
    r.step !== "category_sponsor").length;
  const category_slots_used = {};
  for (const r of eff.filter(r => sponsorBlocksSlot(r, now) &&
      r.step === "category_sponsor" && r.category))
    category_slots_used[r.category] = (category_slots_used[r.category] || 0) + 1;
  const currents = [];
  for (const r of live) currents.push(await sponsorPublic(env, r, now));
  const archive = [];
  for (const r of eff.filter(r => r.effective === "ended"))
    archive.push(await sponsorPublic(env, r, now));
  return json({
    slots_total: SPONSOR_SLOTS, slots_used: used,
    slots_available: Math.max(0, SPONSOR_SLOTS - used),
    slot_available: used < SPONSOR_SLOTS,
    slot_status: live.length ? "live" : used ? "reserved" : "available",
    price_usdt: "29.000000", regular_price_usdt: "49.000000",
    period_days: SPONSOR_PERIOD_DAYS, steps: stepsPublic(),
    click_guarantee: SPONSOR_CLICK_GUARANTEE,
    // Copy is only public once the card is live (or in the archive).
    category_slots_used,
    current: currents[0] || null, currents, archive, category_sponsors,
  });
}
async function sponsorExtend(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  await ensureSponsors(env);
  const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(body.sponsor_id).first();
  if (!sponsor) return json({ error: "sponsor not found" }, 404);
  if (!["live"].includes(sponsor.status) || !sponsor.starts_at)
    return json({ error: "only a sponsor that has gone live can be extended",
      status: sponsor.status }, 409);
  const days = Number(body.days ?? SPONSOR_PERIOD_DAYS);
  if (!Number.isInteger(days) || days < 1 || days > 90) return json({ error: "days must be 1..90" }, 400);
  const base = Math.max(Date.now(), sponsor.extension_ends_at || 0,
    sponsor.bonus_ends_at || 0, sponsor.ends_at || 0);
  const starts = sponsor.extension_starts_at ||
    Math.max(sponsor.ends_at || 0, sponsor.bonus_ends_at || 0) || Date.now();
  const ends = base + days * 86400e3;
  await env.DB.prepare(`UPDATE sponsors SET status='live', extension_starts_at=?, extension_ends_at=?,
    extension_granted_at=?, extension_reason=? WHERE id=?`)
    .bind(starts, ends, Date.now(), String(body.reason || "manual").slice(0, 80), sponsor.id).run();
  return json({ ok: true, sponsor_id: sponsor.id, extension_ends_at: new Date(ends).toISOString() });
}
async function sponsorReport(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await evaluateSponsorExtensions(env);
  const id = Number(new URL(req.url).searchParams.get("sponsor_id"));
  const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(id).first();
  if (!sponsor) return json({ error: "sponsor not found" }, 404);
  await ensureAnalytics(env);
  const metrics = (await env.DB.prepare(`SELECT day,kind,count FROM sponsor_metrics_daily
    WHERE sponsor_id=? ORDER BY day,kind`).bind(id).all()).results;
  const from = sponsor.starts_at ? dayOf(sponsor.starts_at) : dayOf(Date.now());
  const to = dayOf(sponsor.extension_ends_at || sponsor.ends_at || Date.now());
  const pageviews = (await env.DB.prepare(`SELECT key,SUM(count) c FROM analytics_counters
    WHERE type='pageview' AND day>=? AND day<=? AND (key='/' OR key='/es' OR key LIKE '/best/%' OR key LIKE '/es/best/%')
    GROUP BY key ORDER BY c DESC`).bind(from, to).all()).results;
  const clicks = await firstPeriodClicks(env, sponsor);
  return json({ sponsor: await sponsorPublic(env, sponsor, Date.now()),
    metrics_daily: metrics, card_page_pageviews: pageviews,
    guarantee: sponsorGuarantee(sponsor, clicks, Date.now()),
    note: "Aggregate only. Clicks are deduplicated per visitor/IP-hash per UTC day; no IP, cookie ID or PII in this report." });
}

// ---- Follow a service: verified-change alerts only ----
// Double opt-in: email confirms via a link mailed through the Himalaya
// outbox (scripts/follow_dispatch.py); webhook activates only when the
// endpoint answers the verification ping with 2xx. Alerts fire solely
// for verified published changes (dataset CHANGES, type != flagged)
// dated after the follow was created — no backfill, no flag noise.
// Every alert carries a one-click unsubscribe that deletes the row.
const followsReady = new WeakSet();
async function ensureFollows(env) {
  if (followsReady.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS follows(
    id INTEGER PRIMARY KEY, service_id TEXT NOT NULL, channel TEXT NOT NULL,
    target TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
    token_hash TEXT NOT NULL, created_at INTEGER NOT NULL, confirmed_at INTEGER,
    UNIQUE(service_id, channel, target))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS follow_deliveries(
    follow_id INTEGER NOT NULL, change_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued', created_at INTEGER NOT NULL,
    sent_at INTEGER, PRIMARY KEY(follow_id, change_key))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS follow_outbox(
    id INTEGER PRIMARY KEY, follow_id INTEGER NOT NULL, kind TEXT NOT NULL,
    change_key TEXT, payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued', created_at INTEGER NOT NULL,
    sent_at INTEGER)`).run();
  followsReady.add(env.DB);
}
const SERVICE_IDS = new Set(SERVICES.map(s => s.id));
const SERVICE_BY_ID = new Map(SERVICES.map(s => [s.id, s]));
const followBase = req => new URL(req.url).origin;
async function followCreate(req, env) {
  const body = await req.json().catch(() => null);
  const v = validateFollow(body, SERVICE_IDS);
  if (v.error) return json({ error: v.error }, 400);
  const minute = Math.floor(Date.now() / 60000);
  const bk = "follow:" + (await ipHashToday(req, env)) + ":" + minute;
  const n = (rateBuckets.get(bk) || 0) + 1; rateBuckets.set(bk, n);
  if (n > 10) return json({ error: "rate limited" }, 429);
  await ensureFollows(env);
  const existing = await env.DB.prepare(
    "SELECT * FROM follows WHERE service_id=? AND channel=? AND target=?")
    .bind(v.service_id, v.channel, v.target).first();
  if (existing?.status === "active")
    return json({ ok: true, status: "active", already: true,
      note: "Already following; alerts only for verified changes." });
  const token = [...crypto.getRandomValues(new Uint8Array(32))]
    .map(x => x.toString(16).padStart(2, "0")).join("");
  const now = Date.now();
  let id;
  if (existing) {
    await env.DB.prepare("UPDATE follows SET token_hash=?, created_at=? WHERE id=?")
      .bind(await sha(token), now, existing.id).run();
    id = existing.id;
  } else {
    const ins = await env.DB.prepare(`INSERT INTO follows(service_id,channel,target,
      status,token_hash,created_at) VALUES(?,?,?,'pending',?,?)`)
      .bind(v.service_id, v.channel, v.target, await sha(token), now).run();
    id = ins.meta.last_row_id;
  }
  const confirmUrl = `${followBase(req)}/api/follow/confirm?token=${token}`;
  if (v.channel === "webhook") {
    let ok = false;
    try {
      const r = await fetch(v.target, { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type: "freequota.follow_verify",
          service_id: v.service_id, confirm_url: confirmUrl,
          note: "Reply 2xx to activate verified-change alerts for this service." }) });
      ok = r.ok;
    } catch { ok = false; }
    if (!ok) return json({ ok: false, status: "pending",
      error: "webhook did not answer the verification ping with 2xx; not activated" }, 502);
    await env.DB.prepare("UPDATE follows SET status='active', confirmed_at=? WHERE id=?")
      .bind(Date.now(), id).run();
    return json({ ok: true, status: "active", service_id: v.service_id, channel: "webhook",
      unsubscribe_url: `${followBase(req)}/api/follow/unsubscribe?token=${token}` });
  }
  await env.DB.prepare(`INSERT INTO follow_outbox(follow_id,kind,payload,created_at)
    VALUES(?,'confirm',?,?)`).bind(id, JSON.stringify({
      to: v.target, service_id: v.service_id,
      service: SERVICE_BY_ID.get(v.service_id)?.name || v.service_id,
      confirm_url: confirmUrl,
      unsubscribe_url: `${followBase(req)}/api/follow/unsubscribe?token=${token}`,
    }), now).run();
  return json({ ok: true, status: "pending_confirmation", service_id: v.service_id,
    channel: "email",
    note: "Confirmation email queued; alerts start only after you click the link in it." });
}
async function followByToken(env, token) {
  if (!/^[0-9a-f]{64}$/.test(token || "")) return null;
  await ensureFollows(env);
  return env.DB.prepare("SELECT * FROM follows WHERE token_hash=?")
    .bind(await sha(token)).first();
}
const escPage = s => String(s ?? "").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const followPage = (title, text) => new Response(
  `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${escPage(title)} | FreeQuota</title></head>` +
  `<body style="font-family:system-ui;max-width:560px;margin:40px auto;padding:0 16px">` +
  `<h1>${escPage(title)}</h1><p>${escPage(text)}</p><p><a href="https://freequota.pages.dev/">FreeQuota</a></p></body></html>`,
  { headers: { "Content-Type": "text/html; charset=utf-8", ...CORS } });
async function followConfirm(req, env) {
  const row = await followByToken(env, new URL(req.url).searchParams.get("token"));
  if (!row) return followPage("Link not valid", "This confirmation link is unknown or was already used to unsubscribe.");
  await env.DB.prepare("UPDATE follows SET status='active', confirmed_at=COALESCE(confirmed_at,?) WHERE id=?")
    .bind(Date.now(), row.id).run();
  const name = SERVICE_BY_ID.get(row.service_id)?.name || row.service_id;
  return followPage("Following " + name,
    "You will get an alert only when a verified free-tier change for this service is published, with the official source. Every alert has a one-click unsubscribe.");
}
async function followUnsubscribe(req, env) {
  const url = new URL(req.url);
  const token = url.searchParams.get("token") ||
    (req.method === "POST" ? (await req.json().catch(() => ({}))).token : null);
  let row = await followByToken(env, token);
  const d = url.searchParams.get("d") || "";
  if (!row && /^\d+\.[0-9a-f]{64}$/.test(d)) { // signed alert link
    await ensureFollows(env);
    const cand = await env.DB.prepare("SELECT * FROM follows WHERE id=?")
      .bind(Number(d.split(".")[0])).first();
    if (cand && timingSafeEqualStr(d.split(".")[1],
        await sha("unsub:" + (env.ANALYTICS_SALT || "freequota") + ":" + cand.id + ":" + cand.token_hash)))
      row = cand;
  }
  if (row) {
    await env.DB.prepare("DELETE FROM follow_outbox WHERE follow_id=?").bind(row.id).run();
    await env.DB.prepare("DELETE FROM follow_deliveries WHERE follow_id=?").bind(row.id).run();
    await env.DB.prepare("DELETE FROM follows WHERE id=?").bind(row.id).run();
  }
  if (req.method === "POST") return json({ ok: true, unsubscribed: !!row });
  return followPage("Unsubscribed", "Done. Your follow and its email/webhook address were deleted; no more alerts.");
}
// Queue/send alerts for verified changes newer than each active follow.
// Email goes to the outbox (Himalaya dispatch); webhook POSTs directly.
export async function dispatchFollowAlerts(env, now = Date.now()) {
  await ensureFollows(env);
  const follows = (await env.DB.prepare(
    "SELECT * FROM follows WHERE status='active'").all()).results;
  if (!follows.length) return { queued: 0, sent: 0 };
  const changes = CHANGES.filter(c => isAlertableChange(c, SERVICE_IDS));
  let queued = 0, sent = 0;
  for (const f of follows) {
    const sinceDay = dayOf(f.created_at);
    for (const c of changes) {
      if (c.service_id !== f.service_id || c.date < sinceDay) continue;
      const key = changeKey(c);
      const ins = await env.DB.prepare(`INSERT OR IGNORE INTO follow_deliveries
        (follow_id,change_key,status,created_at) VALUES(?,?,'queued',?)`)
        .bind(f.id, key, now).run();
      if (!ins.meta.changes) continue;
      // Token is hashed at rest, so the unsubscribe link in alerts is a
      // per-delivery signed path the dispatch step cannot forge either:
      // it carries the follow id + change key hash, checked server-side.
      const unsub = `https://free-tier-radar-donations.tienda-ul5r2q.workers.dev` +
        `/api/follow/unsubscribe?d=${f.id}.${await sha("unsub:" + (env.ANALYTICS_SALT || "freequota") + ":" + f.id + ":" + f.token_hash)}`;
      const payload = alertPayload(c, SERVICE_BY_ID.get(c.service_id), unsub);
      if (f.channel === "webhook") {
        let ok = false;
        try {
          const r = await fetch(f.target, { method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload) });
          ok = r.ok;
        } catch { ok = false; }
        await env.DB.prepare("UPDATE follow_deliveries SET status=?, sent_at=? WHERE follow_id=? AND change_key=?")
          .bind(ok ? "sent" : "failed", ok ? now : null, f.id, key).run();
        if (ok) sent++;
      } else {
        await env.DB.prepare(`INSERT INTO follow_outbox(follow_id,kind,change_key,payload,created_at)
          VALUES(?,'alert',?,?,?)`).bind(f.id, key, JSON.stringify({
            to: f.target, ...alertEmail(payload), unsubscribe_url: unsub }), now).run();
        queued++;
      }
    }
  }
  return { queued, sent };
}
async function followOutbox(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  await ensureFollows(env);
  if (req.method === "GET") {
    const rows = (await env.DB.prepare(
      "SELECT id,kind,payload FROM follow_outbox WHERE status='queued' ORDER BY id LIMIT 100").all()).results;
    return json({ outbox: rows.map(r => ({ id: r.id, kind: r.kind, ...JSON.parse(r.payload) })) });
  }
  const body = await req.json().catch(() => ({}));
  const ids = (body.sent_ids || []).filter(Number.isInteger);
  let marked = 0;
  for (const id of ids) {
    const row = await env.DB.prepare("SELECT * FROM follow_outbox WHERE id=? AND status='queued'")
      .bind(id).first();
    if (!row) continue;
    await env.DB.prepare("UPDATE follow_outbox SET status='sent', sent_at=?, payload='{}' WHERE id=?")
      .bind(Date.now(), id).run();
    if (row.kind === "alert" && row.change_key)
      await env.DB.prepare("UPDATE follow_deliveries SET status='sent', sent_at=? WHERE follow_id=? AND change_key=?")
        .bind(Date.now(), row.follow_id, row.change_key).run();
    marked++;
  }
  return json({ ok: true, marked });
}

// ---- Analytics ----
// Aggregate counters + pseudonymous unique/session counting.
// * First-party random cookie ID only after consent (site-side); the raw
//   ID is never stored, only a salted SHA-256 hash (ANALYTICS_SALT secret).
// * IP is never stored raw: daily uniques for everyone (except
//   DNT/opt-out), rate limiting and click dedupe use a salted hash
//   whose salt rotates daily, so hashes cannot link across days;
//   IP-day rows are pruned after 40 days. Returning/new needs the
//   consent cookie; the daily IP hash alone cannot tell that.
// * Country is the coarse CF-IPCountry aggregate only. No fingerprint,
//   no cross-site tracking, no sale/share. Retention max 13 months
//   (395 days); search text 180 days. DNT/opt-out: no ID, no counters
//   (sponsor card clicks still count anonymously for the guarantee).
const rateBuckets = new Map();
const analyticsReady = new WeakSet();
async function ensureAnalytics(env) {
  if (analyticsReady.has(env.DB)) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS analytics_counters(
    day TEXT NOT NULL, type TEXT NOT NULL, key TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, type, key))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS analytics_visitors(
    visitor_hash TEXT PRIMARY KEY, first_day TEXT NOT NULL, last_day TEXT NOT NULL)`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS analytics_visitor_days(
    visitor_hash TEXT NOT NULL, day TEXT NOT NULL, pageviews INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(visitor_hash, day))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS analytics_sessions(
    session_hash TEXT NOT NULL, day TEXT NOT NULL, pageviews INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(session_hash, day))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS analytics_ip_days(
    ip_hash TEXT NOT NULL, day TEXT NOT NULL, pageviews INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(ip_hash, day))`).run();
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS sponsor_click_dedupe(
    sponsor_id INTEGER NOT NULL, day TEXT NOT NULL, dedupe_hash TEXT NOT NULL,
    PRIMARY KEY(sponsor_id, day, dedupe_hash))`).run();
  analyticsReady.add(env.DB);
}
const ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
async function visitorHash(env, rawId) {
  return ID_RE.test(String(rawId || ""))
    ? sha("visitor:" + (env.ANALYTICS_SALT || "freequota") + ":" + String(rawId).toLowerCase()) : null;
}
async function ipHashToday(req, env) {
  const ip = req.headers.get("CF-Connecting-IP") || "?";
  return sha("ip:" + (env.ANALYTICS_SALT || env.IP_SALT || "freequota") + ":" +
    dayOf(Date.now()) + ":" + ip);
}
async function countEvent(env, day, type, key) {
  await env.DB.prepare(`INSERT INTO analytics_counters(day,type,key,count) VALUES(?,?,?,1)
    ON CONFLICT(day,type,key) DO UPDATE SET count=count+1`).bind(day, type, key).run();
}
async function event(req, env) {
  const body = await req.json().catch(() => null); // accepts text/plain JSON (CORS-simple)
  const v = validateEvent(body);
  if (v.error) return json({ error: v.error }, 400);
  const dnt = req.headers.get("DNT") === "1" || body.dnt === true;
  const optOut = body.opt_out === true;
  const minute = Math.floor(Date.now() / 60000);
  const bucketKey = (await ipHashToday(req, env)) + ":" + minute;
  const n = (rateBuckets.get(bucketKey) || 0) + 1;
  if (rateBuckets.size > 5000) for (const k of rateBuckets.keys()) if (!k.endsWith(":" + minute)) rateBuckets.delete(k);
  rateBuckets.set(bucketKey, n);
  if (n > 120) return json({ error: "rate limited" }, 429);
  await ensureAnalytics(env);
  const day = dayOf(Date.now());
  // Sponsor guarantee clicks/views count even under DNT/opt-out, but
  // anonymously: daily aggregate + dedupe hash only, nothing else.
  if (v.type === "sponsor_card_click" || v.type === "sponsor_card_view") {
    await ensureSponsors(env);
    await evaluateSponsorExtensions(env);
    const id = Number(v.key.split(":")[1]);
    const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(id).first();
    if (!sponsor || sponsorEffectiveStatus(sponsor, Date.now()) !== "live")
      return json({ ok: true, ignored: "sponsor not live" });
    const kind = v.type.endsWith("click") ? "click" : "view";
    let counted = true;
    { // views dedupe exactly like clicks (kind-prefixed hash)
      const vh = (!dnt && !optOut) ? await visitorHash(env, body.visitor_id) : null;
      const dedupe = kind + ":" + (vh ? "v:" + vh : "i:" + (await ipHashToday(req, env)));
      const ins = await env.DB.prepare(`INSERT OR IGNORE INTO sponsor_click_dedupe
        (sponsor_id,day,dedupe_hash) VALUES(?,?,?)`).bind(id, day, dedupe).run();
      counted = ins.meta.changes > 0;
    }
    if (counted) {
      await env.DB.prepare(`INSERT INTO sponsor_metrics_daily(sponsor_id,day,kind,count)
        VALUES(?,?,?,1) ON CONFLICT(sponsor_id,day,kind) DO UPDATE SET count=count+1`)
        .bind(id, day, kind).run();
      if (!dnt && !optOut) await countEvent(env, day, v.type, v.key);
    }
    return json({ ok: true, counted });
  }
  if (dnt || optOut) return json({ ok: true, ignored: dnt ? "dnt" : "opt_out" });
  // Without consent only a bare pageview counts (daily IP-hash unique
  // + pageview/path counters); dimensions and all other events are
  // consent-only, enforced here as well as in site/analytics.js.
  if (body.consent !== true && v.type !== "pageview")
    return json({ ok: true, ignored: "no_consent" });
  for (const e of v.events)
    if (body.consent === true || e.type === "pageview")
      await countEvent(env, day, e.type, e.key);
  if (v.type === "pageview") {
    // Daily IP-hash unique for everyone except DNT/opt-out (already
    // returned above), consent or not. Hash includes the UTC day.
    await env.DB.prepare(`INSERT INTO analytics_ip_days(ip_hash,day,pageviews)
      VALUES(?,?,1) ON CONFLICT(ip_hash,day) DO UPDATE SET pageviews=pageviews+1`)
      .bind(await ipHashToday(req, env), day).run();
    if (body.consent === true) {
      const country = String(req.headers.get("CF-IPCountry") || "XX").toUpperCase();
      await countEvent(env, day, "country", /^[A-Z]{2}$/.test(country) ? country : "XX");
    }
    const vh = body.consent === true ? await visitorHash(env, body.visitor_id) : null;
    if (vh) {
      await env.DB.prepare(`INSERT INTO analytics_visitors(visitor_hash,first_day,last_day)
        VALUES(?,?,?) ON CONFLICT(visitor_hash) DO UPDATE SET last_day=excluded.last_day`)
        .bind(vh, day, day).run();
      await env.DB.prepare(`INSERT INTO analytics_visitor_days(visitor_hash,day,pageviews)
        VALUES(?,?,1) ON CONFLICT(visitor_hash,day) DO UPDATE SET pageviews=pageviews+1`)
        .bind(vh, day).run();
    }
    const sh = body.consent === true && ID_RE.test(String(body.session_id || ""))
      ? await sha("session:" + (env.ANALYTICS_SALT || "freequota") + ":" + body.session_id) : null;
    if (sh) await env.DB.prepare(`INSERT INTO analytics_sessions(session_hash,day,pageviews)
      VALUES(?,?,1) ON CONFLICT(session_hash,day) DO UPDATE SET pageviews=pageviews+1`)
      .bind(sh, day).run();
  }
  return json({ ok: true });
}
async function stats(env) {
  await ensureAnalytics(env);
  const today = dayOf(Date.now());
  const totals = (await env.DB.prepare(
    "SELECT type,SUM(count) c FROM analytics_counters GROUP BY type").all()).results;
  const todayRows = (await env.DB.prepare(
    "SELECT type,SUM(count) c FROM analytics_counters WHERE day=? GROUP BY type").bind(today).all()).results;
  const top = async type => (await env.DB.prepare(
    "SELECT key,SUM(count) c FROM analytics_counters WHERE type=? GROUP BY key ORDER BY c DESC LIMIT 20")
    .bind(type).all()).results.map(r => ({ key: r.key, count: r.c }));
  const daily = (await env.DB.prepare(
    `SELECT day,SUM(count) c FROM analytics_counters WHERE type='pageview'
     GROUP BY day ORDER BY day DESC LIMIT 30`).all()).results.reverse()
    .map(r => ({ day: r.day, pageviews: r.c }));
  const windowTotals = async (from, to) => Object.fromEntries(((await env.DB.prepare(
    `SELECT type,SUM(count) c FROM analytics_counters WHERE day>=? AND day<=? GROUP BY type`)
    .bind(from, to).all()).results).map(r => [r.type, r.c]));
  const dAgo = n => dayOf(Date.now() - n * 86400e3);
  const uniques = async days => {
    const from = dAgo(days - 1);
    const row = await env.DB.prepare(`SELECT COUNT(DISTINCT vd.visitor_hash) uniques,
      COUNT(DISTINCT CASE WHEN v.first_day>=? THEN vd.visitor_hash END) new_visitors
      FROM analytics_visitor_days vd JOIN analytics_visitors v USING(visitor_hash)
      WHERE vd.day>=?`).bind(from, from).first();
    const u = row?.uniques || 0, nw = row?.new_visitors || 0;
    return { uniques: u, new: nw, returning: u - nw,
      returning_share: u ? Math.round(1000 * (u - nw) / u) / 10 : null };
  };
  const sess = async days => {
    const row = await env.DB.prepare(`SELECT COUNT(*) sessions,
      COALESCE(SUM(pageviews),0) pageviews FROM analytics_sessions WHERE day>=?`)
      .bind(dAgo(days - 1)).first();
    const n = row?.sessions || 0;
    return { sessions: n, pageviews: row?.pageviews || 0,
      pages_per_session: n ? Math.round(100 * (row.pageviews || 0) / n) / 100 : null };
  };
  const ipUniques = async days => {
    const row = await env.DB.prepare(`SELECT COUNT(*) uniques,
      COALESCE(SUM(pageviews),0) pageviews FROM analytics_ip_days WHERE day>=?`)
      .bind(dAgo(days - 1)).first();
    return { uniques: row?.uniques || 0, pageviews: row?.pageviews || 0 };
  };
  const cohort = await env.DB.prepare(`SELECT COUNT(*) cohort,
    SUM(CASE WHEN last_day>=? THEN 1 ELSE 0 END) returned FROM analytics_visitors
    WHERE first_day>=? AND first_day<?`).bind(dAgo(6), dAgo(29), dAgo(6)).first();
  const byType = rows => Object.fromEntries(rows.map(r => [r.type, r.c]));
  return json({ totals: byType(totals), today: { day: today, ...byType(todayRows) },
    top_paths: await top("pageview"), top_searches: await top("search"),
    top_zero_searches: await top("search_zero"), daily_pageviews_30d: daily,
    top_referrers: await top("referrer"), languages: await top("language"),
    page_types: await top("page_type"), devices: await top("device"),
    countries: await top("country"), filters: await top("filter_use"),
    outbound_hosts: await top("outbound_click"), errors: await top("error"),
    features: await top("feature_use"), search_result_buckets: await top("search_result_bucket"),
    weekly: { last_7d: await windowTotals(dAgo(6), today),
      previous_7d: await windowTotals(dAgo(13), dAgo(7)) },
    visitors: { today: await uniques(1), last_7d: await uniques(7), last_30d: await uniques(30),
      cohort_return_rate_30d: cohort?.cohort
        ? Math.round(1000 * (cohort.returned || 0) / cohort.cohort) / 10 : null,
      note: "Consenting visitors only (first-party cookie, hashed ID); DNT/opt-out excluded." },
    sessions: { today: await sess(1), last_7d: await sess(7), last_30d: await sess(30) },
    ip_visitors: { today: await ipUniques(1), last_7d: await ipUniques(7),
      last_30d: await ipUniques(30),
      note: "Daily IP-hash uniques for everyone except DNT/opt-out, consent or not; IP never raw, salt rotates daily so 7d/30d are sums of daily uniques, not distinct people across days. Returning/new comes only from the consent cookie (visitors)." },
    series_break: "2026-12-29: consent-first counting; daily IP-hash uniques for all non-DNT/opt-out visitors added 2026-12-29 late. Earlier pageviews/uniques are not comparable.", 
    privacy: "Daily IP-hash uniques for all except DNT/opt-out; cookie ID only with consent, stored hashed; IP never raw (daily-rotating salted hash); country aggregate; no fingerprint/cross-site; retention max 13 months; DNT/opt-out respected." });
}
async function badge(id, env, { count = true } = {}) {
  // Generic static badge (site/badge/free-tier-verified.svg): the Pages
  // _redirects rule sends /badge/*.svg here, so serve the same SVG
  // instead of "unknown service".
  let b = (id === "free-tier-verified" || id === "free-tier-unknown")
    ? { status: 200, svg: badgeSvg("free tier", "unknown", "#999") }
    : serviceBadge(BADGE_SERVICES[id]);
  try { // D1/review failure degrades to the normal badge, never a 500
    const review = await badgeReviewState(env, id);
    if (review?.under_review && BADGE_SERVICES[id])
      b = { status: 200, svg: badgeSvg("FreeQuota", "under review", "#d4a017") };
  } catch { /* normal badge above */ }
  // Only a known service badge fetched with GET counts; unknown or
  // malformed ids and HEAD probes never pollute badge_fetch.
  if (count && BADGE_SERVICES[id] && env?.DB) {
    try { await ensureAnalytics(env); await countEvent(env, dayOf(Date.now()), "badge_fetch", id); }
    catch { /* badge must never break */ }
  }
  return new Response(b.svg, { status: b.status, headers: { "Content-Type": "image/svg+xml",
    "Cache-Control": b.status >= 400 ? "no-store" : "public, max-age=3600", ...CORS } });
}

// Agent API/MCP: soft per-client rate limit keyed by salted IP hash
// (raw IP never stored), aggregate usage counters only.
const agentBuckets = new Map();
async function agentGate(req, env, kind, key, weight = 1) {
  const minute = Math.floor(Date.now() / 60000);
  const bk = (await ipHashToday(req, env)) + ":" + minute;
  const n = (agentBuckets.get(bk) || 0) + Math.max(1, weight);
  agentBuckets.set(bk, n);
  if (agentBuckets.size > 5000) agentBuckets.clear();
  if (env?.DB) { try { await ensureAnalytics(env);
    await countEvent(env, dayOf(Date.now()), kind, key); } catch {} }
  return n <= 120;
}
// Errors are never cached: no-store on every >=400 agent response.
const agentJson = (o, status = 200) => new Response(JSON.stringify(o), { status,
  headers: { "Content-Type": "application/json",
    "Cache-Control": status >= 400 ? "no-store" : "public, max-age=3600, stale-if-error=86400",
    "X-FreeQuota-Api-Version": "v1",
    "X-FreeQuota-Cache-Version": CACHE_VERSION,
    "X-FreeQuota-Dataset-Generated": String(META.generated_at || ""),
    ...CORS } });


// ---- Routing table: unknown routes are 404, known routes with a
// wrong method are 405 with Allow. Nothing falls through to a 200.
const ROUTES = [
  [/^\/$/, ["GET", "HEAD"]],
  [/^\/mcp$/, ["POST"]],
  [/^\/api\/v1(\/|$)/, ["GET", "HEAD"]],
  [/^\/api\/pledge$/, ["POST"]],
  [/^\/api\/claim$/, ["POST"]],
  [/^\/api\/sponsor\/(register|confirm|live|cancel|extend)$/, ["POST"]],
  [/^\/api\/sponsor\/(status|report)$/, ["GET", "HEAD"]],
  [/^\/api\/donors$/, ["GET", "HEAD"]],
  [/^\/api\/follow$/, ["POST"]],
  [/^\/api\/follow\/confirm$/, ["GET"]],
  [/^\/api\/follow\/(unsubscribe|outbox)$/, ["GET", "POST"]],
  [/^\/api\/(newsletter|notify)\/subscribe$/, ["POST"]],
  [/^\/api\/newsletter\/confirm$/, ["GET", "POST"]],
  [/^\/api\/notify\/confirm$/, ["GET"]],
  [/^\/api\/(newsletter|notify)\/(unsubscribe|outbox)$/, ["GET", "POST"]],
  [/^\/api\/newsletter\/queue-weekly$/, ["POST"]],
  [/^\/api\/notify\/queue-alerts$/, ["POST"]],
  [/^\/api\/(newsletter|notify)\/stats$/, ["GET"]],
  [/^\/api\/service-claim\/(start|verify|suggest|revoke)$/, ["POST"]],
  [/^\/api\/service-claim\/email-confirm$/, ["GET", "POST"]],
  [/^\/api\/service-claim\/(report|panel|status)$/, ["GET"]],
  [/^\/api\/service-claim\/(reconfirm|outbox)$/, ["GET", "POST"]],
  [/^\/api\/service-claim\/badge\/[a-z0-9][a-z0-9-]*\.svg$/, ["GET", "HEAD"]],
  [/^\/api\/account$/, ["DELETE"]],
  [/^\/api\/account\/(request|session|logout)$/, ["POST"]],
  [/^\/api\/account\/outbox$/, ["GET", "POST"]],
  [/^\/api\/account\/(me|favorites)$/, ["GET", "PUT"]],
  [/^\/api\/account\/public-stack$/, ["PUT"]],
  [/^\/api\/account\/stack\/[a-z0-9-]+(\/card\.svg)?$/, ["GET", "HEAD"]],
  [/^\/api\/provider-seal\/[a-z0-9][a-z0-9-]*\.svg$/, ["GET", "HEAD"]],
  [/^\/api\/provider-seal\/[a-z0-9][a-z0-9-]*(\.json|\/verify\.json)$/, ["GET"]],
  [/^\/badge\/[a-z0-9][a-z0-9-]*\/(verify|status)\.json$/, ["GET"]],
  [/^\/api\/report\/options$/, ["GET", "HEAD"]],
  [/^\/api\/report$/, ["POST"]],
  [/^\/api\/report\/queue$/, ["GET"]],
  [/^\/api\/report\/review$/, ["POST"]],
  [/^\/api\/community\/(weekly|deals|founding)$/, ["GET", "HEAD"]],
  [/^\/api\/community\/weekly\/badge\.svg$/, ["GET", "HEAD"]],
  [/^\/api\/community\/signal$/, ["GET", "POST"]],
  [/^\/api\/event$/, ["POST"]],
  [/^\/api\/stats$/, ["GET", "HEAD"]],
  [/^\/api\/health$/, ["GET", "HEAD"]],
  [/^\/badge\/[a-z0-9][a-z0-9-]*\.svg$/, ["GET", "HEAD"]],
];
const methodNotAllowed = methods => new Response(
  JSON.stringify({ error: "method not allowed", allow: methods }),
  { status: 405, headers: { "Content-Type": "application/json",
    "Cache-Control": "no-store", Allow: methods.join(", "), ...CORS } });
const malformedBadge = method => new Response(
  method === "HEAD" ? null : badgeSvg("free tier", "unknown service", "#999"),
  { status: 404, headers: { "Content-Type": "image/svg+xml",
    "Cache-Control": "no-store", ...CORS } });

export default {
  async scheduled(_e, env, ctx) { ctx.waitUntil(poll(env).catch(e => console.error("poll", e.message))); },
  async fetch(req, env) {
    const res = await this.fetchInner(req, env);
    // HEAD = GET headers, no body (safe read routes only; other
    // routes 405 in fetchInner before any handler runs).
    return req.method === "HEAD"
      ? new Response(null, { status: res.status, headers: res.headers }) : res;
  },
  async fetchInner(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    // Malformed badge paths (bad slug, missing .svg, extra segments)
    // are a 404 SVG with no-store, never the JSON index and never counted.
    if ((url.pathname.startsWith("/badge/") ||
         url.pathname.startsWith("/api/service-claim/badge/") ||
         url.pathname.startsWith("/api/provider-seal/")) &&
        url.pathname.endsWith(".svg") &&
        !ROUTES.some(([re]) => re.test(url.pathname)))
      return ["GET", "HEAD"].includes(req.method)
        ? malformedBadge(req.method) : methodNotAllowed(["GET", "HEAD"]);
    if (url.pathname.startsWith("/badge/") &&
        !ROUTES.some(([re]) => re.test(url.pathname)))
      return ["GET", "HEAD"].includes(req.method)
        ? malformedBadge(req.method) : methodNotAllowed(["GET", "HEAD"]);
    const route = ROUTES.find(([re]) => re.test(url.pathname));
    if (!route) return json({ error: "not found", path: url.pathname,
      docs: "https://freequota.pages.dev/developers/" }, 404);
    // /api/account/me is GET-only; favorites also accepts PUT.
    const methods = url.pathname === "/api/account/me" ? ["GET"] : route[1];
    if (!methods.includes(req.method)) return methodNotAllowed(methods);
    try {
      if (url.pathname === "/mcp") {
        // method enforced by ROUTES (POST only, 405 + Allow otherwise)
        const body = await req.json().catch(() => ({ __parse_error: true }));
        const first = Array.isArray(body) ? body[0] : body;
        const tool = first?.method === "tools/call" ? String(first?.params?.name || "unknown").slice(0, 40) : String(first?.method || "invalid").slice(0, 40);
        // A batch counts once per item: batching cannot bypass 120/min.
        if (!(await agentGate(req, env, "mcp_request", tool,
            Array.isArray(body) ? body.length : 1)))
          return json({ jsonrpc: "2.0", id: first?.id ?? null, error: { code: -32000, message: "rate limit: 120/min" } }, 429);
        const r = handleMcp(body);
        return r.body === null ? new Response(null, { status: r.status, headers: CORS })
          : new Response(JSON.stringify(r.body), { status: r.status,
              headers: { "Content-Type": "application/json",
                "Cache-Control": (r.status >= 400 || r.body.error || (Array.isArray(r.body) && r.body.some(x => x.error))) ? "no-store" : "no-cache",
                ...CORS } });
      }
      if (url.pathname.startsWith("/api/v1")) {
        // method enforced by ROUTES (GET only, 405 + Allow otherwise)
        if (!(await agentGate(req, env, "api_request", url.pathname.slice(0, 60))))
          return json({ error: "rate limit: 120/min" }, 429);
        return withCache(req, url, async () => {
          const r = handleApi(url.pathname, url.searchParams);
          return r ? agentJson(r.body, r.status) : json({ error: "not found" }, 404);
        });
      }
      if (url.pathname === "/api/pledge" && req.method === "POST") return pledge(req, env);
      if (url.pathname === "/api/claim" && req.method === "POST") return claim(req, env);
      if (url.pathname === "/api/sponsor/register" && req.method === "POST") return sponsorRegister(req, env);
      if (url.pathname === "/api/sponsor/confirm" && req.method === "POST") return sponsorConfirm(req, env);
      if (url.pathname === "/api/sponsor/live" && req.method === "POST") return sponsorLive(req, env);
      if (url.pathname === "/api/sponsor/cancel" && req.method === "POST") return sponsorCancel(req, env);
      if (url.pathname === "/api/sponsor/status" && ["GET","HEAD"].includes(req.method)) return sponsorStatus(env);
      if (url.pathname === "/api/sponsor/extend" && req.method === "POST") return sponsorExtend(req, env);
      if (url.pathname === "/api/sponsor/report" && ["GET","HEAD"].includes(req.method)) return sponsorReport(req, env);
      if (url.pathname === "/api/donors") {
        await ensureSponsors(env);
        // Sponsor payments never count as donations, even if a row for
        // the transfer exists (defense in depth behind poll/confirm).
        const notSponsor = "NOT EXISTS (SELECT 1 FROM sponsors sp WHERE sp.tx_hash=lower(donations.tx_hash))";
        const rows = (await env.DB.prepare(
          `SELECT name,amount_micro,tx_hash,created_at FROM donations WHERE name IS NOT NULL AND amount_micro>=1000000 AND ${notSponsor} ORDER BY created_at DESC LIMIT 100`).all()).results;
        const total = await env.DB.prepare(
          `SELECT COALESCE(SUM(amount_micro),0) s,COUNT(*) c,
             COALESCE(SUM(CASE WHEN name IS NOT NULL AND amount_micro>=1000000 THEN amount_micro ELSE 0 END),0) wall_s,
             SUM(CASE WHEN name IS NOT NULL AND amount_micro>=1000000 THEN 1 ELSE 0 END) wall_c,
             COALESCE(SUM(CASE WHEN name IS NULL THEN amount_micro ELSE 0 END),0) anon_s,
             SUM(CASE WHEN name IS NULL THEN 1 ELSE 0 END) anon_c,
             SUM(CASE WHEN amount_micro<1000000 THEN 1 ELSE 0 END) below_c
           FROM donations WHERE ${notSponsor}`).first();
        return json({ donors: rows.map(r => ({ name: r.name, amount_usdt: formatMicro(r.amount_micro),
          tx: "https://bscscan.com/tx/" + r.tx_hash, date: new Date(r.created_at).toISOString() })),
          total_usdt: formatMicro(total.s), donations: total.c,
          wall_total_usdt: formatMicro(total.wall_s), wall_donations: total.wall_c || 0,
          anonymous_total_usdt: formatMicro(total.anon_s), anonymous_donations: total.anon_c || 0,
          below_wall_minimum_donations: total.below_c || 0,
          note: "total_usdt includes anonymous and below-1-USDT donations; the wall shows named donations of at least 1 USDT only." });
      }
      if (url.pathname === "/api/follow" && req.method === "POST") return followCreate(req, env);
      if (url.pathname === "/api/follow/confirm" && req.method === "GET") return followConfirm(req, env);
      if (url.pathname === "/api/follow/unsubscribe" && ["GET", "POST"].includes(req.method)) return followUnsubscribe(req, env);
      if (url.pathname === "/api/follow/outbox" && ["GET", "POST"].includes(req.method)) return followOutbox(req, env);
      const nl = await handleNewsletter(req, env);
      if (nl) return nl;
      const notify = await handleNotify(req, env);
      if (notify) return notify;
      const cl = await handleClaim(req, env);
      if (cl) return cl;
      const acc = await handleAccount(req, env);
      if (acc) return acc;
      const trust = await handleTrust(req, env);
      if (trust) return trust;
      const comm = await handleCommunity(req, env);
      if (comm) return comm;
      if (url.pathname === "/api/event" && req.method === "POST") return event(req, env);
      if (url.pathname === "/api/stats" && ["GET","HEAD"].includes(req.method)) return stats(env);
      const bm = url.pathname.match(/^\/badge\/([a-z0-9][a-z0-9-]*)\.svg$/);
      if (bm && ["GET", "HEAD"].includes(req.method)) {
        const r = await badge(bm[1], env, { count: req.method === "GET" });
        return req.method === "HEAD"
          ? new Response(null, { status: r.status, headers: r.headers }) : r;
      }
      if (url.pathname === "/api/health") {
        // Liveness only: internal state (poll cursor etc.) is not public.
        await env.DB.prepare("SELECT 1").first();
        return json({ ok: true, service: "free-tier-radar-donations" });
      }
      if (url.pathname !== "/") return json({ error: "not found", path: url.pathname }, 404);
      return json({ service: "free-tier-radar-donations", address: ADDR, endpoints: ["/mcp", "/api/v1", "/api/pledge", "/api/claim", "/api/donors", "/api/health", "/api/event", "/api/stats", "/api/sponsor/status", "/badge/<service-id>.svg", "/api/follow", "/api/newsletter/subscribe", "/api/newsletter/confirm", "/api/newsletter/unsubscribe", "/api/notify/subscribe", "/api/notify/confirm", "/api/notify/unsubscribe", "/api/service-claim/start", "/api/service-claim/verify", "/api/service-claim/email-confirm", "/api/service-claim/reconfirm", "/api/service-claim/report", "/api/service-claim/suggest", "/api/service-claim/status", "/api/service-claim/badge/<service-id>.svg", "/api/account/request", "/api/account/session", "/api/account/me", "/api/account/logout", "/api/account/favorites", "/api/account/public-stack", "/api/account/stack/<slug>", "/api/account/stack/<slug>/card.svg", "/api/provider-seal/<service-id>.svg", "/api/provider-seal/<service-id>/verify.json", "/badge/<service-id>/verify.json", "/api/report/options", "/api/report", "/api/report/queue", "/api/report/review", "/api/community/weekly", "/api/community/weekly/badge.svg", "/api/community/deals", "/api/community/founding", "/api/community/signal", "/api/service-claim/panel"] });
    } catch (e) { return json({ error: e.message }, 500); }
  }
};
