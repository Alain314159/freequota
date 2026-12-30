// Integration: real SQL (node:sqlite behind a D1-shaped wrapper) and a
// stubbed RPC layer, so claim/sponsor/poll run exactly as in the Worker
// with honest, lying, lagging and down endpoints. No network, no real tx.
import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import worker, { poll } from "../src/index.js";
import { ADDR, USDT, TRANSFER } from "../src/lib.js";

const ENDPOINTS = ["https://bsc-dataseed.bnbchain.org",
  "https://bsc-rpc.publicnode.com", "https://bsc.rpc.blxrbdn.com"];
const pad = a => "0x" + "0".repeat(24) + a.slice(2).toLowerCase();
const FROM = "0x2222222222222222222222222222222222222222";
const BLOCK_HASH = "0x" + "cd".repeat(32);
const txHash = n => "0x" + n.toString(16).padStart(64, "0");

function makeDb() {
  const sqlite = new DatabaseSync(":memory:");
  sqlite.exec(readFileSync(new URL("../migrations/0001_init.sql", import.meta.url), "utf8"));
  const wrap = (sql, args = []) => ({
    bind: (...a) => wrap(sql, a),
    first: async () => sqlite.prepare(sql).get(...args) ?? null,
    all: async () => ({ results: sqlite.prepare(sql).all(...args) }),
    run: async () => {
      const r = sqlite.prepare(sql).run(...args);
      return { meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } };
    },
  });
  return { sqlite, prepare: sql => wrap(sql) };
}

// chain: heads per endpoint, receipts visible per endpoint, canonical
// block hashes, optional per-endpoint getLogs answers, down endpoints.
let chain;
function logFor(tx, block, amountMicro, logIndex = 0) {
  return { address: USDT, topics: [TRANSFER, pad(FROM), pad(ADDR)],
    data: "0x" + (BigInt(amountMicro) * 1000000000000n).toString(16),
    transactionHash: tx, logIndex: "0x" + logIndex.toString(16),
    blockNumber: "0x" + block.toString(16) };
}
function addTx(tx, { block = 900, amount = 5000000, visibleOn = [0, 1, 2], transfers } = {}) {
  const logs = (transfers || [amount]).map((a, i) => logFor(tx, block, a, i));
  chain.receipts.set(tx.toLowerCase(), { visibleOn,
    receipt: { status: "0x1", blockNumber: "0x" + block.toString(16),
      blockHash: BLOCK_HASH, logs } });
  return logs;
}
beforeEach(() => {
  chain = { heads: [1000, 1000, 1000], down: new Set(), receipts: new Map(),
    canonical: new Map(), logsByEndpoint: null };
  globalThis.fetch = async (url, opts) => {
    const i = ENDPOINTS.indexOf(url);
    if (i < 0 || chain.down.has(i)) throw new Error("endpoint down");
    const { method, params } = JSON.parse(opts.body);
    let result = null;
    if (method === "eth_blockNumber") result = "0x" + chain.heads[i].toString(16);
    else if (method === "eth_getTransactionReceipt") {
      const e = chain.receipts.get(String(params[0]).toLowerCase());
      result = e && e.visibleOn.includes(i) ? e.receipt : null;
    } else if (method === "eth_getBlockByNumber") {
      const h = parseInt(params[0], 16);
      result = { hash: chain.canonical.get(h) ?? BLOCK_HASH };
    } else if (method === "eth_getLogs") {
      result = chain.logsByEndpoint ? chain.logsByEndpoint[i] : [];
    }
    return { ok: true, json: async () => ({ jsonrpc: "2.0", id: 1, result }) };
  };
});

const env = (extra = {}) => ({ DB: makeDb(), SPONSOR_ADMIN_SECRET: "test-secret", ...extra });
async function call(e, path, body, headers = {}) {
  const res = await worker.fetch(new Request("https://w.example" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body) }), e);
  return { status: res.status, data: await res.json() };
}
const admin = { "X-Admin-Secret": "test-secret" };
const register = (e, extra = {}) => call(e, "/api/sponsor/register",
  { name: "Acme", tagline: "Free tier for X", link: "https://acme.example",
    copy_approved: true, ...extra }, admin);

test("claim waits for 30 confirmations, then succeeds", async () => {
  const e = env(); const tx = txHash(1);
  addTx(tx, { block: 985 }); // 15 confirmations at head 1000
  let r = await call(e, "/api/claim", { name: "Ana", tx_hash: tx });
  assert.equal(r.status, 409); assert.equal(r.data.confirmations, 15); assert.ok(r.data.retry);
  assert.equal((await call(e, "/api/donors")).data.donations, 0);
  chain.heads = [1020, 1015, 1000]; // quorum depth = 30
  r = await call(e, "/api/claim", { name: "Ana", tx_hash: tx });
  assert.equal(r.status, 200); assert.equal(r.data.claimed, 1);
  assert.equal(r.data.confirmations, 30);
  const donors = (await call(e, "/api/donors")).data;
  assert.equal(donors.donors[0].name, "Ana"); assert.equal(donors.total_usdt, "5.000000");
});

test("claim: one lying RPC creates no false positive; one down RPC is fine", async () => {
  const e = env(); const tx = txHash(2);
  addTx(tx, { visibleOn: [0] }); // only endpoint 0 claims it exists
  let r = await call(e, "/api/claim", { name: "Eve", tx_hash: tx });
  assert.equal(r.status, 503);
  assert.equal((await call(e, "/api/donors")).data.donations, 0);
  addTx(tx, { visibleOn: [0, 1, 2] }); chain.down.add(2); // backup covers
  r = await call(e, "/api/claim", { name: "Eve", tx_hash: tx });
  assert.equal(r.status, 200);
});

test("claim: forked receipt (canonical hash differs) does not verify", async () => {
  const e = env(); const tx = txHash(3);
  addTx(tx, { block: 900 });
  chain.canonical.set(900, "0x" + "ef".repeat(32));
  const r = await call(e, "/api/claim", { name: "Eve", tx_hash: tx });
  assert.equal(r.status, 503);
  assert.equal((await call(e, "/api/donors")).data.donations, 0);
});

test("sponsor: manual acceptance gates registration", async () => {
  const noSecret = env({ SPONSOR_ADMIN_SECRET: undefined });
  assert.equal((await register(noSecret)).status, 503); // fail closed
  const e = env();
  assert.equal((await call(e, "/api/sponsor/register",
    { name: "Acme", tagline: "x", link: "https://acme.example", copy_approved: true })).status, 401);
  assert.equal((await call(e, "/api/sponsor/register",
    { name: "Acme", tagline: "x", link: "https://acme.example" }, admin)).status, 400); // copy not approved
  const ok = await register(e);
  assert.equal(ok.status, 200); assert.ok(ok.data.confirm_token);
  assert.equal(ok.data.founding, true); assert.equal(ok.data.click_guarantee, 50);
  assert.ok(ok.data.price_locked_until);
  // 3 rotating slots: two more fit, the fourth is refused.
  assert.equal((await register(e, { name: "Other" })).status, 200);
  assert.equal((await register(e, { name: "Third" })).status, 200);
  assert.equal((await register(e, { name: "Fourth" })).status, 409);
  const st = (await call(e, "/api/sponsor/status")).data;
  assert.equal(st.slots_total, 3); assert.equal(st.slots_available, 0);
  assert.equal(st.slot_available, false); assert.equal(st.slot_status, "reserved");
  assert.equal(st.current, null); // copy unpublished before live
});

test("sponsor: automatic payment confirmation, excluded from donations", async () => {
  const e = env();
  const reg = await register(e);
  const tx = txHash(4);
  // Poller saw the transfer first and recorded it as an unnamed donation.
  e.DB.sqlite.prepare(`INSERT INTO donations(tx_hash,log_index,block_number,from_addr,amount_micro,name,created_at)
    VALUES(?,0,900,?,29000000,NULL,?)`).run(tx, FROM, Date.now());
  addTx(tx, { amount: 29000000 });
  assert.equal((await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: tx, confirm_token: "wrong" })).status, 401);
  const ok = await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: tx, confirm_token: reg.data.confirm_token });
  assert.equal(ok.status, 200); assert.equal(ok.data.status, "paid");
  assert.equal(ok.data.donation_rows_removed, 1);
  const donors = (await call(e, "/api/donors")).data;
  assert.equal(donors.total_usdt, "0.000000"); assert.equal(donors.donations, 0);
  // The sponsor tx cannot be claimed as a donation afterwards.
  assert.equal((await call(e, "/api/claim", { name: "Acme", tx_hash: tx })).status, 409);
  // Idempotent re-confirm; then manual go-live starts the 30 days.
  assert.ok((await call(e, "/api/sponsor/confirm", { tx_hash: tx })).data.already_confirmed);
  const live = await call(e, "/api/sponsor/live",
    { sponsor_id: reg.data.sponsor_id, starts_at: "2026-12-01T00:00:00Z" }, admin);
  assert.equal(live.data.ends_at, "2026-12-31T00:00:00.000Z");
  const st = (await call(e, "/api/sponsor/status")).data;
  assert.equal(st.slot_status, "live"); assert.equal(st.current.name, "Acme");
  assert.equal(st.currents.length, 1); assert.equal(st.slots_available, 2);
  assert.equal(st.current.guarantee.target, 50);
  assert.equal(st.currents.length, 1); assert.equal(st.archive.length, 0); // cycle23 archive=ended only
});

test("sponsor: wrong amount or unconfirmed payment does not confirm", async () => {
  const e = env(); const reg = await register(e);
  const short = txHash(5); addTx(short, { amount: 28999999 });
  let r = await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: short, confirm_token: reg.data.confirm_token });
  assert.equal(r.status, 400);
  const fresh = txHash(6); addTx(fresh, { block: 990, amount: 29000000 }); // 10 conf
  r = await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: fresh, confirm_token: reg.data.confirm_token });
  assert.equal(r.status, 409); assert.ok(r.data.retry);
  assert.equal((await call(e, "/api/sponsor/status")).data.slot_status, "reserved");
});

test("sponsor: expired 48h reservation frees the slot and cannot confirm", async () => {
  const e = env(); const reg = await register(e);
  e.DB.sqlite.prepare("UPDATE sponsors SET reserved_until=? WHERE id=?")
    .run(Date.now() - 1000, reg.data.sponsor_id);
  const tx = txHash(7); addTx(tx, { amount: 29000000 });
  assert.equal((await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: tx, confirm_token: reg.data.confirm_token })).status, 409);
  assert.equal((await register(e, { name: "Next" })).status, 200);
});

test("poll: pre-registered sponsor hash auto-confirms and is not a donation", async () => {
  const e = env(); const tx = txHash(8);
  await register(e, { tx_hash: tx });
  const sponsorLog = logFor(tx, 900, 29000000);
  const donationLog = logFor(txHash(9), 901, 3000000);
  addTx(tx, { amount: 29000000 });
  addTx(txHash(9), { block: 901, amount: 3000000 });
  // Log source also invents a 999 USDT transfer: receipt quorum kills it.
  const fakeLog = logFor(txHash(10), 902, 999000000);
  chain.logsByEndpoint = [[], [sponsorLog, donationLog, fakeLog], []];
  e.DB.sqlite.prepare("INSERT INTO state(key,value) VALUES('cursor','800')").run();
  const r = await poll(e);
  assert.equal(r.sponsorsPaid, 1);
  const donors = (await call(e, "/api/donors")).data;
  assert.equal(donors.total_usdt, "3.000000"); assert.equal(donors.donations, 1);
  const pst = (await call(e, "/api/sponsor/status")).data;
  assert.equal(pst.slot_status, "reserved"); assert.equal(pst.slots_used, 1);
});

test("poll: unverifiable transfer aborts without advancing the cursor", async () => {
  const e = env(); const tx = txHash(11);
  addTx(tx, { visibleOn: [0] }); // only one endpoint sees the receipt
  chain.logsByEndpoint = [[], [logFor(tx, 900, 1000000)], []];
  e.DB.sqlite.prepare("INSERT INTO state(key,value) VALUES('cursor','800')").run();
  await assert.rejects(() => poll(e), /quorum/);
  const cursor = e.DB.sqlite.prepare("SELECT value FROM state WHERE key='cursor'").get();
  assert.equal(cursor.value, "800");
  assert.equal((await call(e, "/api/donors")).data.donations, 0);
  // Once a second endpoint sees it, the same poll records it.
  addTx(tx, { amount: 1000000 });
  await poll(e);
  assert.equal((await call(e, "/api/donors")).data.total_usdt, "1.000000");
});


test("sponsor: click guarantee dedupes and auto-extends under 50", async () => {
  const e = env(); const reg = await register(e);
  const tx = txHash(20); addTx(tx, { amount: 29000000 });
  await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: tx, confirm_token: reg.data.confirm_token });
  const starts = new Date(Date.now() - 31 * 86400e3).toISOString();
  await call(e, "/api/sponsor/live", { sponsor_id: reg.data.sponsor_id, starts_at: starts }, admin);
  // Period already ended with 0 clicks: status grants the free month.
  let st = (await call(e, "/api/sponsor/status")).data;
  assert.equal(st.current.guarantee.status, "extension_active");
  assert.ok(st.current.extension_ends_at > new Date().toISOString());
  // Clicks dedupe per visitor per day; DNT clicks count anonymously once.
  const click = (extra, headers = {}) => worker.fetch(new Request("https://w/api/event", {
    method: "POST", headers: { "Content-Type": "text/plain", ...headers },
    body: JSON.stringify({ type: "sponsor_card_click",
      sponsor_id: reg.data.sponsor_id, ...extra }) }), e)
    .then(async r => ({ status: r.status, data: await r.json() }));
  const vid = "11111111-2222-4333-8444-555555555555";
  assert.equal((await click({ consent: true, visitor_id: vid })).data.counted, true);
  assert.equal((await click({ consent: true, visitor_id: vid })).data.counted, false);
  assert.equal((await click({ dnt: true }, { "CF-Connecting-IP": "198.51.100.7" })).data.counted, true);
  assert.equal((await click({ dnt: true }, { "CF-Connecting-IP": "198.51.100.7" })).data.counted, false);
  const report = await call(e, `/api/sponsor/report?sponsor_id=${reg.data.sponsor_id}`,
    undefined, admin);
  assert.equal(report.status, 200);
  assert.equal(report.data.metrics_daily.filter(m => m.kind === "click")
    .reduce((a, m) => a + m.count, 0), 2);
  assert.equal((await call(e, `/api/sponsor/report?sponsor_id=${reg.data.sponsor_id}`)).status, 401);
});

test("sponsor: 50 clicks met means no extension", async () => {
  const e = env(); const reg = await register(e);
  const tx = txHash(21); addTx(tx, { amount: 29000000 });
  await call(e, "/api/sponsor/confirm",
    { sponsor_id: reg.data.sponsor_id, tx_hash: tx, confirm_token: reg.data.confirm_token });
  const startsMs = Date.now() - 31 * 86400e3;
  await call(e, "/api/sponsor/live",
    { sponsor_id: reg.data.sponsor_id, starts_at: new Date(startsMs).toISOString() }, admin);
  e.DB.sqlite.prepare(`INSERT INTO sponsor_metrics_daily(sponsor_id,day,kind,count)
    VALUES(?,?,?,50)`).run(reg.data.sponsor_id,
    new Date(startsMs + 86400e3).toISOString().slice(0, 10), "click");
  const st = (await call(e, "/api/sponsor/status")).data;
  // Founding bonus (+30d) keeps it live past the paid period; guarantee
  // met means no further click-guarantee extension on top.
  assert.ok(st.current); assert.ok(st.current.bonus_ends_at);
  assert.equal(st.currents[0].guarantee.status, "met");
});
