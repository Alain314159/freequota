import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { handleAccount, validateFavorites, validatePublicStack, stackCardSvg } from "../src/account.js";
import { stack0, quiz, mergeFavorites } from "../../site/retention.js";
import { SERVICES } from "../src/dataset.js";

function makeDb() {
  const sqlite = new DatabaseSync(":memory:");
  const wrap = (sql, args = []) => ({ bind: (...a) => wrap(sql, a),
    first: async () => sqlite.prepare(sql).get(...args) ?? null,
    all: async () => ({ results: sqlite.prepare(sql).all(...args) }),
    run: async () => { const r = sqlite.prepare(sql).run(...args);
      return { meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } }; } });
  return { sqlite, prepare: sql => wrap(sql) };
}
let env;
beforeEach(() => { env = { DB: makeDb(), SPONSOR_ADMIN_SECRET: "test-secret", ANALYTICS_SALT: "salt" }; });
const call = (path, body, headers = {}, method) => handleAccount(new Request("https://w.example" + path,
  body === undefined && !method ? { headers } : { method: method || "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body) }), env, { now: 1767045600000 });

test("validation: favorites known ids only, slug rules", () => {
  assert.equal(validateFavorites(["nope"]).removed_unknown, 1);
  assert.deepEqual(validateFavorites(["clerk", "clerk"]).favorites, ["clerk"]);
  assert.ok(validatePublicStack({ slug: "Bad Slug", title: "x", public: true }).error);
  assert.ok(validatePublicStack({ slug: "ok-slug", title: "x" }).error); // explicit opt-in
  assert.equal(validatePublicStack({ slug: "ok-slug", title: "x", public: false }).ok, true);
});

test("magic link -> session -> favorites sync -> public stack -> card -> delete", async () => {
  let r = await call("/api/account/request", { email: "a@b.co", consent: true, favorites: ["clerk"] });
  assert.equal((await r.json()).status, "magic_link_queued");
  r = await call("/api/account/outbox", undefined, { "X-Admin-Secret": "test-secret" });
  const out = (await r.json()).outbox;
  assert.equal(out.length, 1);
  const token = new URL(out[0].magic_url).searchParams.get("token");
  r = await call("/api/account/session", { token });
  const s = await r.json();
  assert.equal(s.email, "a@b.co"); assert.deepEqual(s.favorites, []); // cycle24: pre-auth favorites never plant/merge
  // Magic token is single-use.
  r = await call("/api/account/session", { token }); assert.equal(r.status, 401);
  const auth = { Authorization: "Bearer " + s.session_token };
  r = await call("/api/account/favorites", { favorites: ["sentry"], merge: true }, auth, "PUT");
  assert.deepEqual((await r.json()).favorites, ["sentry"]);
  // Private by default: not reachable until public:true.
  r = await call("/api/account/public-stack", { slug: "my-stack", title: "My $0 stack", public: false }, auth, "PUT");
  assert.equal((await r.json()).stack.public, false);
  r = await call("/api/account/stack/my-stack"); assert.equal(r.status, 404);
  r = await call("/api/account/public-stack", { slug: "my-stack", title: "My $0 stack", public: true }, auth, "PUT");
  const stack = (await r.json()).stack;
  assert.equal(stack.services.length, 1);
  assert.match(stack.readme_markdown, /card\.svg/);
  r = await call("/api/account/stack/my-stack/card.svg");
  assert.match(r.headers.get("Content-Type"), /svg/);
  assert.match(await r.text(), /My \$0 stack/);
  r = await call("/api/account", undefined, auth, "DELETE");
  assert.equal((await r.json()).deleted, true);
  r = await call("/api/account/stack/my-stack"); assert.equal(r.status, 404);
});

test("stack0 + quiz use verified fields only, unknown never guessed", () => {
  const r = stack0(SERVICES, ["auth", "database"], { noCardOnly: true });
  assert.equal(r.monthly_usd, 0);
  for (const p of r.picks) { assert.equal(p.service.has_free_tier, true); assert.equal(p.service.card_required, false); }
  const q = quiz(SERVICES, { useCase: "code", noCardOnly: true });
  assert.ok(q.length > 0 && q.length <= 8);
  for (const x of q) { assert.ok(x.service.use_cases.includes("code")); assert.equal(x.service.card_required, false); }
  assert.deepEqual(mergeFavorites(["a"], ["b", "a"]), ["b", "a"]);
  assert.match(stackCardSvg({ title: "<x>", services: [], updated_at: "2026-12-29" }), /&lt;x&gt;/);
});

test("stack0 excludes trials/one-time credits (sustainable $0 only)", async () => {
  const { isSustainableFree, categoryLabel } = await import("../../site/retention.js");
  assert.equal(isSustainableFree({ has_free_tier: true, free_tier: "$10 free trial credit, valid 3 months", expires: "$10 credit, three months" }), false);
  assert.equal(isSustainableFree({ has_free_tier: true, free_tier: "100 req/day", expires: "daily reset" }), true);
  assert.equal(isSustainableFree({ has_free_tier: true, free_tier: "free tokens", expires: "ended 2026-12-28" }), false);
  assert.equal(categoryLabel("llm-api"), "LLM APIs");
});
