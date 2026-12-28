import { ADDR, USDT, TRANSFER, filterName, pledgeAmountMicro, formatMicro, matchesPledge, parseTransferLog,
  validateEvent, serviceBadge, MIN_CONFIRMATIONS, RPC_QUORUM, SPONSOR_AMOUNT_MICRO, SPONSOR_PERIOD_DAYS, SPONSOR_RESERVE_MS,
  decideQuorum, sponsorPaymentCheck, validateSponsorCopy, sponsorEffectiveStatus, sponsorBlocksSlot,
  timingSafeEqualStr } from "./lib.js";
import { BADGE_SERVICES } from "./services-badge.js";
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
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET,POST,OPTIONS", "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret" };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", ...CORS } });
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
    confirm_token_hash TEXT)`).run();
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

export async function poll(env) {
  await ensureSponsors(env);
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
        if (sponsor.status === "accepted" && sponsorPaymentCheck([p]).ok) {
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
        "SELECT * FROM pledges WHERE status='active' AND expires_at>? ORDER BY created_at").bind(Date.now() - 72 * 3600e3).all()).results;
      const match = pledges.find(pl => matchesPledge(p.amount_micro, pl.amount_micro));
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
  const base = Number(body.amount);
  if (!Number.isInteger(base) || base < 1 || base > 10000) return json({ error: "amount must be whole USDT >= 1" }, 400);
  const ipHash = await sha((req.headers.get("CF-Connecting-IP") || "?") + (env.IP_SALT || "ftr"));
  const now = Date.now();
  const recent = await env.DB.prepare("SELECT COUNT(*) c FROM pledges WHERE ip_hash=? AND created_at>?").bind(ipHash, now - 3600e3).first();
  const today = await env.DB.prepare("SELECT COUNT(*) c FROM pledges WHERE created_at>?").bind(now - 86400e3).first();
  if (recent.c >= 5 || today.c >= 200) return json({ error: "rate limited, try later" }, 429);
  for (let i = 0; i < 20; i++) {
    const code = 1000 + Math.floor(Math.random() * 9000);
    const amountMicro = pledgeAmountMicro(base, code);
    const clash = await env.DB.prepare("SELECT id FROM pledges WHERE amount_micro=? AND status='active' AND expires_at>?")
      .bind(amountMicro, now - 30 * 86400e3).first(); // 30d quarantine
    if (clash) continue;
    await env.DB.prepare("INSERT INTO pledges(code,base_usdt,amount_micro,name,ip_hash,created_at,expires_at) VALUES(?,?,?,?,?,?,?)")
      .bind(code, base, amountMicro, f.name, ipHash, now, now + 24 * 3600e3).run();
    return json({ address: ADDR, network: "BNB Smart Chain (BEP-20)", token: "USDT",
      exact_amount: formatMicro(amountMicro), name: f.name, expires_at: new Date(now + 24 * 3600e3).toISOString(),
      note: "Send exactly this amount; the decimals identify your name on the public wall." });
  }
  return json({ error: "could not allocate code, retry" }, 503);
}

async function claim(req, env) {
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
  let claimed = 0;
  for (const p of v.transfers) {
    const existing = await env.DB.prepare("SELECT id,name FROM donations WHERE tx_hash=? AND log_index=?").bind(p.tx_hash, p.log_index).first();
    if (existing?.name) continue; // already claimed/matched; suffix wins
    if (existing) { await env.DB.prepare("UPDATE donations SET name=? WHERE id=?").bind(f.name, existing.id).run(); claimed++; }
    else { const ins = await env.DB.prepare("INSERT OR IGNORE INTO donations(tx_hash,log_index,block_number,from_addr,amount_micro,name,created_at) VALUES(?,?,?,?,?,?,?)")
      .bind(p.tx_hash, p.log_index, p.block_number, p.from_addr, p.amount_micro, f.name, Date.now()).run();
      claimed += ins.meta.changes; }
  }
  return json({ ok: claimed > 0, claimed, name: f.name,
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
  let txHash = null;
  if (body.tx_hash != null && body.tx_hash !== "") {
    if (!/^0x[0-9a-fA-F]{64}$/.test(body.tx_hash)) return json({ error: "bad tx hash" }, 400);
    txHash = body.tx_hash.toLowerCase();
  }
  await ensureSponsors(env);
  const now = Date.now();
  const rows = (await env.DB.prepare("SELECT * FROM sponsors ORDER BY id").all()).results;
  const blocking = rows.find(r => sponsorBlocksSlot(r, now));
  if (blocking) return json({ error: "slot already taken", status: sponsorEffectiveStatus(blocking, now),
    sponsor_id: blocking.id }, 409);
  if (txHash && rows.some(r => r.tx_hash === txHash))
    return json({ error: "tx hash already registered to another sponsor" }, 409);
  const token = [...crypto.getRandomValues(new Uint8Array(32))]
    .map(x => x.toString(16).padStart(2, "0")).join("");
  const ins = await env.DB.prepare(`INSERT INTO sponsors(name,tagline,link,amount_micro,period_days,
    status,copy_approved_at,accepted_at,reserved_until,tx_hash,confirm_token_hash)
    VALUES(?,?,?,?,?,'accepted',?,?,?,?,?)`)
    .bind(copy.name, copy.tagline, copy.link, SPONSOR_AMOUNT_MICRO, SPONSOR_PERIOD_DAYS,
      now, now, now + SPONSOR_RESERVE_MS, txHash, await sha(token)).run();
  return json({ ok: true, sponsor_id: ins.meta.last_row_id, status: "accepted",
    amount_usdt: "29.000000", period_days: SPONSOR_PERIOD_DAYS, address: ADDR,
    network: "BNB Smart Chain (BEP-20)", token: "USDT",
    reserved_until: new Date(now + SPONSOR_RESERVE_MS).toISOString(),
    confirm_token: token,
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
  if (!isAdmin(req, env) && !tokenOk && sponsor.tx_hash !== txHash)
    return json({ error: "confirm token or admin secret required" }, 401);
  const clash = await env.DB.prepare("SELECT id FROM sponsors WHERE tx_hash=? AND id<>?")
    .bind(txHash, sponsor.id).first();
  if (clash) return json({ error: "tx hash already registered to another sponsor" }, 409);
  const v = await verifyTransferTx(txHash);
  if (!v.ok) return verificationError(v);
  const check = sponsorPaymentCheck(v.transfers);
  if (!check.ok) return json({ error: check.error }, 400);
  const p = check.transfer, now = Date.now();
  await env.DB.prepare(`UPDATE sponsors SET status='paid', tx_hash=?, log_index=?, block_number=?,
    from_addr=?, paid_confirmed_at=?, confirm_token_hash=NULL WHERE id=? AND status='accepted'`)
    .bind(txHash, p.log_index, p.block_number, p.from_addr, now, sponsor.id).run();
  // Exclusion: if the poller recorded this transfer as a donation before
  // the hash was attached, remove it from the wall and the total.
  const removed = await env.DB.prepare("DELETE FROM donations WHERE lower(tx_hash)=?").bind(txHash).run();
  return json({ ok: true, sponsor_id: sponsor.id, status: "paid",
    amount_usdt: "29.000000", confirmations: v.confirmations, block_number: v.block_number,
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
  if (!Number.isFinite(starts)) return json({ error: "bad starts_at" }, 400);
  const ends = starts + sponsor.period_days * 86400e3;
  await env.DB.prepare("UPDATE sponsors SET status='live', starts_at=?, ends_at=? WHERE id=?")
    .bind(starts, ends, sponsor.id).run();
  return json({ ok: true, sponsor_id: sponsor.id, status: "live",
    starts_at: new Date(starts).toISOString(), ends_at: new Date(ends).toISOString() });
}

async function sponsorCancel(req, env) {
  const gate = adminGate(req, env); if (gate) return gate;
  const body = await req.json().catch(() => ({}));
  await ensureSponsors(env);
  const sponsor = await env.DB.prepare("SELECT * FROM sponsors WHERE id=?").bind(body.sponsor_id).first();
  if (!sponsor) return json({ error: "sponsor not found" }, 404);
  if (!["accepted", "paid"].includes(sponsor.status))
    return json({ error: "only an accepted/paid sponsor can be cancelled", status: sponsor.status }, 409);
  await env.DB.prepare("UPDATE sponsors SET status='cancelled', confirm_token_hash=NULL WHERE id=?")
    .bind(sponsor.id).run();
  return json({ ok: true, sponsor_id: sponsor.id, status: "cancelled",
    note: "Slot freed. Any refund is sent manually to the paying address." });
}

async function sponsorStatus(env) {
  await ensureSponsors(env);
  const now = Date.now();
  const rows = (await env.DB.prepare("SELECT * FROM sponsors ORDER BY id").all()).results;
  const eff = rows.map(r => ({ ...r, effective: sponsorEffectiveStatus(r, now) }));
  const current = eff.find(r => r.effective === "live");
  const blocking = eff.find(r => sponsorBlocksSlot(r, now));
  const pub = r => ({ name: r.name, link: r.link,
    starts_at: r.starts_at ? new Date(r.starts_at).toISOString() : null,
    ends_at: r.ends_at ? new Date(r.ends_at).toISOString() : null });
  return json({
    slot_available: !blocking,
    slot_status: current ? "live" : blocking
      ? (blocking.effective === "paid" ? "paid_pending_live" : "reserved") : "available",
    // Copy is only public once the card is live (or in the archive).
    current: current ? pub(current) : null,
    archive: eff.filter(r => r.effective === "live" || r.effective === "ended").map(pub),
  });
}

// ---- Analytics: aggregate counters in D1. No cookies/IP/PII stored;
// rate limiting is in-memory per isolate (hashed IP, minute buckets, pruned).
const rateBuckets = new Map();
let analyticsReady = false;
async function ensureAnalytics(env) {
  if (analyticsReady) return;
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS analytics_counters(
    day TEXT NOT NULL, type TEXT NOT NULL, key TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, type, key))`).run();
  analyticsReady = true;
}
async function event(req, env) {
  const body = await req.json().catch(() => null); // accepts text/plain JSON (CORS-simple)
  const v = validateEvent(body);
  if (v.error) return json({ error: v.error }, 400);
  const minute = Math.floor(Date.now() / 60000);
  const bucketKey = (await sha((req.headers.get("CF-Connecting-IP") || "?") + (env.IP_SALT || "ftr"))) + ":" + minute;
  const n = (rateBuckets.get(bucketKey) || 0) + 1;
  if (rateBuckets.size > 5000) for (const k of rateBuckets.keys()) if (!k.endsWith(":" + minute)) rateBuckets.delete(k);
  rateBuckets.set(bucketKey, n);
  if (n > 60) return json({ error: "rate limited" }, 429);
  await ensureAnalytics(env);
  const day = new Date().toISOString().slice(0, 10);
  await env.DB.prepare(`INSERT INTO analytics_counters(day,type,key,count) VALUES(?,?,?,1)
    ON CONFLICT(day,type,key) DO UPDATE SET count=count+1`).bind(day, v.type, v.key).run();
  return json({ ok: true });
}
async function stats(env) {
  await ensureAnalytics(env);
  const today = new Date().toISOString().slice(0, 10);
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
  const byType = rows => Object.fromEntries(rows.map(r => [r.type, r.c]));
  return json({ totals: byType(totals), today: { day: today, ...byType(todayRows) },
    top_paths: await top("pageview"), top_searches: await top("search"),
    top_zero_searches: await top("search_zero"), daily_pageviews_30d: daily,
    privacy: "aggregate counters only; no cookies, IPs or PII stored" });
}
function badge(id) {
  const b = serviceBadge(BADGE_SERVICES[id]);
  return new Response(b.svg, { status: b.status, headers: { "Content-Type": "image/svg+xml",
    "Cache-Control": "public, max-age=3600", ...CORS } });
}

export default {
  async scheduled(_e, env, ctx) { ctx.waitUntil(poll(env).catch(e => console.error("poll", e.message))); },
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    try {
      if (url.pathname === "/api/pledge" && req.method === "POST") return pledge(req, env);
      if (url.pathname === "/api/claim" && req.method === "POST") return claim(req, env);
      if (url.pathname === "/api/sponsor/register" && req.method === "POST") return sponsorRegister(req, env);
      if (url.pathname === "/api/sponsor/confirm" && req.method === "POST") return sponsorConfirm(req, env);
      if (url.pathname === "/api/sponsor/live" && req.method === "POST") return sponsorLive(req, env);
      if (url.pathname === "/api/sponsor/cancel" && req.method === "POST") return sponsorCancel(req, env);
      if (url.pathname === "/api/sponsor/status" && req.method === "GET") return sponsorStatus(env);
      if (url.pathname === "/api/donors") {
        await ensureSponsors(env);
        // Sponsor payments never count as donations, even if a row for
        // the transfer exists (defense in depth behind poll/confirm).
        const notSponsor = "NOT EXISTS (SELECT 1 FROM sponsors sp WHERE sp.tx_hash=lower(donations.tx_hash))";
        const rows = (await env.DB.prepare(
          `SELECT name,amount_micro,tx_hash,created_at FROM donations WHERE name IS NOT NULL AND amount_micro>=1000000 AND ${notSponsor} ORDER BY created_at DESC LIMIT 100`).all()).results;
        const total = await env.DB.prepare(
          `SELECT COALESCE(SUM(amount_micro),0) s,COUNT(*) c FROM donations WHERE ${notSponsor}`).first();
        return json({ donors: rows.map(r => ({ name: r.name, amount_usdt: formatMicro(r.amount_micro),
          tx: "https://bscscan.com/tx/" + r.tx_hash, date: new Date(r.created_at).toISOString() })),
          total_usdt: formatMicro(total.s), donations: total.c });
      }
      if (url.pathname === "/api/event" && req.method === "POST") return event(req, env);
      if (url.pathname === "/api/stats" && req.method === "GET") return stats(env);
      const bm = url.pathname.match(/^\/badge\/([a-z0-9][a-z0-9-]*)\.svg$/);
      if (bm && req.method === "GET") return badge(bm[1]);
      if (url.pathname === "/api/health") {
        const st = (await env.DB.prepare("SELECT key,value FROM state").all()).results;
        return json({ ok: true, state: Object.fromEntries(st.map(r => [r.key, r.value])) });
      }
      return json({ service: "free-tier-radar-donations", address: ADDR, endpoints: ["/api/pledge", "/api/claim", "/api/donors", "/api/health", "/api/event", "/api/stats", "/api/sponsor/status", "/badge/<service-id>.svg"] });
    } catch (e) { return json({ error: e.message }, 500); }
  }
};
