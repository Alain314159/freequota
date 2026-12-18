import { ADDR, USDT, TRANSFER, filterName, pledgeAmountMicro, formatMicro, matchesPledge, parseTransferLog,
  validateEvent, serviceBadge } from "./lib.js";
import { BADGE_SERVICES } from "./services-badge.js";
const PUBLICNODE = "https://bsc-rpc.publicnode.com";
const DATASEED = "https://bsc-dataseed.bnbchain.org";
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET,POST,OPTIONS", "Access-Control-Allow-Headers": "Content-Type" };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", ...CORS } });
async function rpc(url, method, params) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  if (!r.ok) throw new Error("rpc http " + r.status);
  const d = await r.json(); if (d.error) throw new Error("rpc " + JSON.stringify(d.error));
  return d.result;
}
const hex = n => "0x" + n.toString(16);
async function sha(s) { const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join(""); }

export async function poll(env) {
  const head = parseInt(await rpc(DATASEED, "eth_blockNumber", []), 16);
  const target = head - 30; // ~30 confirmations
  const row = await env.DB.prepare("SELECT value FROM state WHERE key='cursor'").first();
  let cursor = row ? parseInt(row.value) : target - 600;
  if (target - cursor > 9000) cursor = target - 9000; // pruned history guard; claim-by-hash covers gaps
  let found = 0;
  while (cursor < target) {
    const to = Math.min(cursor + 9000, target);
    const logs = await rpc(PUBLICNODE, "eth_getLogs", [{ address: USDT, fromBlock: hex(cursor + 1), toBlock: hex(to),
      topics: [TRANSFER, null, "0x" + "0".repeat(24) + ADDR.slice(2).toLowerCase()] }]);
    for (const log of logs) {
      const p = parseTransferLog(log); if (!p) continue;
      const pledges = (await env.DB.prepare(
        "SELECT * FROM pledges WHERE status='active' AND expires_at>? ORDER BY created_at").bind(Date.now() - 72 * 3600e3).all()).results;
      const match = pledges.find(pl => matchesPledge(p.amount_micro, pl.amount_micro));
      const ins = await env.DB.prepare(
        "INSERT OR IGNORE INTO donations(tx_hash,log_index,block_number,from_addr,amount_micro,name,pledge_id,created_at) VALUES(?,?,?,?,?,?,?,?)")
        .bind(p.tx_hash, p.log_index, p.block_number, p.from_addr, p.amount_micro, match?.name ?? null, match?.id ?? null, Date.now()).run();
      if (ins.meta.changes && match) { found++;
        await env.DB.prepare("UPDATE pledges SET status='matched' WHERE id=?").bind(match.id).run(); }
    }
    cursor = to;
    await env.DB.prepare("INSERT INTO state(key,value) VALUES('cursor',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value")
      .bind(String(cursor)).run();
  }
  await env.DB.prepare("INSERT INTO state(key,value) VALUES('last_poll',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value")
    .bind(String(Date.now())).run();
  return { cursor, target, found };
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
  const receipt = await rpc(DATASEED, "eth_getTransactionReceipt", [body.tx_hash]).catch(() => null)
    || await rpc(PUBLICNODE, "eth_getTransactionReceipt", [body.tx_hash]).catch(() => null);
  if (!receipt || receipt.status !== "0x1") return json({ error: "transaction not found or failed" }, 404);
  const transfers = (receipt.logs || []).map(parseTransferLog).filter(Boolean);
  if (!transfers.length) return json({ error: "no USDT transfer to the donation address in this tx" }, 400);
  let claimed = 0;
  for (const p of transfers) {
    const existing = await env.DB.prepare("SELECT id,name FROM donations WHERE tx_hash=? AND log_index=?").bind(p.tx_hash, p.log_index).first();
    if (existing?.name) continue; // already claimed/matched; suffix wins
    if (existing) { await env.DB.prepare("UPDATE donations SET name=? WHERE id=?").bind(f.name, existing.id).run(); claimed++; }
    else { await env.DB.prepare("INSERT OR IGNORE INTO donations(tx_hash,log_index,block_number,from_addr,amount_micro,name,created_at) VALUES(?,?,?,?,?,?,?)")
      .bind(p.tx_hash, p.log_index, p.block_number, p.from_addr, p.amount_micro, f.name, Date.now()).run(); claimed++; }
  }
  return json({ ok: claimed > 0, claimed, name: f.name });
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
      if (url.pathname === "/api/donors") {
        const rows = (await env.DB.prepare(
          "SELECT name,amount_micro,tx_hash,created_at FROM donations WHERE name IS NOT NULL AND amount_micro>=1000000 ORDER BY created_at DESC LIMIT 100").all()).results;
        const total = await env.DB.prepare("SELECT COALESCE(SUM(amount_micro),0) s,COUNT(*) c FROM donations").first();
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
      return json({ service: "free-tier-radar-donations", address: ADDR, endpoints: ["/api/pledge", "/api/claim", "/api/donors", "/api/health", "/api/event", "/api/stats", "/badge/<service-id>.svg"] });
    } catch (e) { return json({ error: e.message }, 500); }
  }
};
