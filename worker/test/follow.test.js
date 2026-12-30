import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import worker, { dispatchFollowAlerts } from "../src/index.js";
import { validateFollow, isAlertableChange, alertPayload, alertEmail } from "../src/follow.js";
import { SERVICES, CHANGES } from "../src/dataset.js";

const IDS = new Set(SERVICES.map(s => s.id));
const SVC = SERVICES.find(s => CHANGES.some(c => c.service_id === s.id &&
  c.type !== "flagged" && c.source_url));
const CHANGE = CHANGES.find(c => c.service_id === SVC.id && c.type !== "flagged");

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
let env, webhookHits;
beforeEach(() => {
  env = { DB: makeDb(), SPONSOR_ADMIN_SECRET: "test-secret", ANALYTICS_SALT: "salt" };
  webhookHits = [];
  globalThis.fetch = async (url, opts) => {
    webhookHits.push({ url, body: JSON.parse(opts.body) });
    return { ok: true, status: 200 };
  };
});
const post = (path, body, headers = {}) => worker.fetch(new Request(
  "https://w.example" + path, { method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body) }), env);
const get = path => worker.fetch(new Request("https://w.example" + path), env);

test("validateFollow: consent, channel, target rules", () => {
  assert.ok(validateFollow({ service_id: SVC.id, target: "a@b.co" }, IDS).error); // no consent
  assert.ok(validateFollow({ service_id: "nope", target: "a@b.co", consent: true }, IDS).error);
  assert.ok(validateFollow({ service_id: SVC.id, channel: "webhook",
    target: "http://x.example/h", consent: true }, IDS).error); // https only
  assert.ok(validateFollow({ service_id: SVC.id, channel: "webhook",
    target: "https://127.0.0.1/h", consent: true }, IDS).error); // private
  assert.equal(validateFollow({ service_id: SVC.id, target: "A@B.co", consent: true }, IDS).target, "a@b.co");
});

test("only verified published changes alert; payload honest before/after", () => {
  assert.equal(isAlertableChange(CHANGE, IDS), true);
  assert.equal(isAlertableChange({ ...CHANGE, type: "flagged" }, IDS), false);
  assert.equal(isAlertableChange({ ...CHANGE, source_url: "" }, IDS), false);
  const p = alertPayload(CHANGE, SVC, "https://w.example/u");
  assert.equal(p.before, null); // not stated -> null, never invented
  assert.equal(p.current_verified.card_required, SVC.card_required);
  const mail = alertEmail(p);
  assert.match(mail.body, /Unsubscribe \(immediate/);
  assert.match(mail.body, new RegExp(CHANGE.date));
});

test("email follow: pending until confirm link, then alert queued once, unsubscribe deletes", async () => {
  let r = await post("/api/follow", { service_id: SVC.id, target: "a@b.co", consent: true });
  assert.equal((await r.json()).status, "pending_confirmation");
  // No alerts before confirmation.
  await dispatchFollowAlerts(env);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM follow_outbox WHERE kind='alert'").get().c, 0);
  // Confirmation is in the admin outbox only.
  r = await get("/api/follow/outbox");
  assert.equal(r.status, 401);
  r = await worker.fetch(new Request("https://w.example/api/follow/outbox",
    { headers: { "X-Admin-Secret": "test-secret" } }), env);
  const out = (await r.json()).outbox;
  assert.equal(out.length, 1); assert.equal(out[0].kind, "confirm");
  const token = new URL(out[0].confirm_url).searchParams.get("token");
  // Backdate creation so the known verified change is after it.
  env.DB.sqlite.prepare("UPDATE follows SET created_at=?")
    .run(Date.parse(CHANGE.date) - 86400e3);
  r = await get("/api/follow/confirm?token=" + token);
  assert.match(await r.text(), /Following/);
  const d1 = await dispatchFollowAlerts(env);
  assert.ok(d1.queued >= 1);
  const d2 = await dispatchFollowAlerts(env);
  assert.equal(d2.queued, 0); // dedupe: never twice
  r = await get("/api/follow/unsubscribe?token=" + token);
  assert.match(await r.text(), /Unsubscribed/);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM follows").get().c, 0);
});

test("webhook follow: verification ping gates activation, alert POSTed once", async () => {
  const r = await post("/api/follow", { service_id: SVC.id, channel: "webhook",
    target: "https://hooks.example.com/fq", consent: true });
  const body = await r.json();
  assert.equal(body.status, "active");
  assert.equal(webhookHits[0].body.type, "freequota.follow_verify");
  env.DB.sqlite.prepare("UPDATE follows SET created_at=?")
    .run(Date.parse(CHANGE.date) - 86400e3);
  const d = await dispatchFollowAlerts(env);
  assert.ok(d.sent >= 1);
  const alert = webhookHits.find(h => h.body.type === "freequota.verified_change");
  assert.equal(alert.body.service_id, SVC.id);
  assert.match(alert.body.unsubscribe_url, /unsubscribe\?d=/);
  const d2 = await dispatchFollowAlerts(env);
  assert.equal(d2.sent, 0);
  // Signed unsubscribe link works without the raw token.
  const unsub = new URL(alert.body.unsubscribe_url);
  const r2 = await get(unsub.pathname + unsub.search);
  assert.match(await r2.text(), /Unsubscribed/);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM follows").get().c, 0);
});

test("webhook that refuses the ping is not activated", async () => {
  globalThis.fetch = async () => ({ ok: false, status: 500 });
  const r = await post("/api/follow", { service_id: SVC.id, channel: "webhook",
    target: "https://hooks.example.com/fq", consent: true });
  assert.equal(r.status, 502);
  assert.equal(env.DB.sqlite.prepare(
    "SELECT COUNT(*) c FROM follows WHERE status='active'").get().c, 0);
});
