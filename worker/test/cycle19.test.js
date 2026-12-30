import { test } from "node:test";
import assert from "node:assert";
import { FQSearch } from "../src/search-core.js";
import { SERVICES, CHANGES } from "../src/dataset.js";
import { handleApi } from "../src/agent-api.js";
import { validateSubscribe, NEWSLETTER_CATEGORIES } from "../src/newsletter.js";
import { stackCardSvg } from "../src/account.js";
import { parseCeilings, isSustainableFree, stack0 } from "../../site/retention.js";

const run = (q, f = {}) => FQSearch.coreSearch(SERVICES, { q, ...f });

test("cycle19 negations: no quiero tarjeta/anuncios/marca, sin creditos", () => {
  const card = run("no quiero tarjeta");
  assert.ok(card.list.length > 0 && card.list.every(s => s.card_required === false));
  assert.ok(run("no quiero anuncios").list.every(s => s.ads_free_tier === false));
  assert.ok(run("no quiero marca de agua").list.every(s => s.watermark_free === false));
  const cred = run("sin creditos");
  assert.ok(cred.list.length > 0 && cred.list.every(s => s.has_free_tier === true));
  assert.ok(run("inversion").list.length > 0);
});

test("cycle19 hidden unknown partition sums to total (decision + noexpire)", () => {
  for (const f of [{ noexpire: true }, { commercial: true, noexpire: true },
                   { nocard: true, commercial: true, nowatermark: true }]) {
    const r = run("", f);
    assert.equal(Object.values(r.hiddenUnknown).reduce((a, b) => a + b, 0),
      r.hiddenUnknownTotal, JSON.stringify(f));
    assert.ok(r.hiddenUnknownTotal > 0);
  }
});

test("cycle19 Make exact, Muse Free, ES taxonomy, trial bare, relevance", () => {
  assert.deepEqual(run("Make").list.map(s => s.id), ["make"]);
  assert.equal(run("crear").list.length, 0);
  assert.equal(run("Muse free").list[0].id, "github-copilot-free");
  for (const q of ["educacion", "productividad", "inmobiliaria", "ventas",
                   "observabilidad", "formularios", "colas", "seguridad", "calendario"])
    assert.ok(run(q).list.length > 0, q);
  const trial = run("trial");
  assert.ok(trial.list.length > 0 && trial.list.every(s => s.has_free_tier === false));
  assert.equal(run("sms").list[0].id, "twilio");
  assert.equal(run("pagos").list[0].category, "payments");
  assert.ok(!/text-to-speech/i.test(run("escribir textos").list[0].tagline));
  assert.ok(/pdf/i.test(run("resumir pdf").list[0].tagline + run("resumir pdf").list[0].free_tier));
  // Within-query contradiction is reported, not silently overwritten.
  assert.equal(run("sin anuncios con anuncios").contradiction, "ads");
  // Category chip: no rescue under a selected category.
  const chip = run("resumir pdf", { cat: "sms" });
  assert.equal(chip.rescued, false);
});

test("cycle19 card nulls, sustainable, ceiling, stack0", () => {
  for (const id of ["claap", "fellow", "saner-ai", "sembly-ai", "datocms",
                    "loops", "fillout", "hubspot-crm", "ngrok"])
    assert.equal(SERVICES.find(s => s.id === id).card_required, null, id);
  for (const id of ["amazon-polly", "deno-deploy", "daytona", "mixedbread", "cohere"])
    assert.equal(isSustainableFree(SERVICES.find(s => s.id === id)), false, id);
  const ceil = parseCeilings("Free: 2 projects; Pro: 100 projects, paid plans get 100 GB storage, 10 GB storage per project, 5 GB storage");
  assert.ok(ceil.every(c => c.amount <= 5), JSON.stringify(ceil));
  const st = stack0(SERVICES, ["database", "sms"], { noCardOnly: true });
  assert.equal(st.complete, false);
  assert.equal(st.monthly_usd, null);
  assert.equal(st.missing_no_card_only, true);
});

test("cycle19 newsletter bogus category, API limit clamp, changes ids, stack svg", () => {
  const cats = NEWSLETTER_CATEGORIES.slice(0, -1).concat(["bogus-cat"]);
  assert.ok(validateSubscribe({ email: "a@b.co", consent: true, categories: cats }).error);
  assert.equal(validateSubscribe({ email: "a@b.co", consent: true,
    categories: NEWSLETTER_CATEGORIES }).categories.length, 0);
  const r = handleApi("/api/v1/services", new URLSearchParams("limit=0"));
  assert.equal(r.status, 200);
  assert.equal(r.body.limit, 1);
  assert.equal(r.body.limit_clamped, true);
  assert.ok(CHANGES.every(c => typeof c.service_id === "string" && c.service_id));
  const svg = stackCardSvg({ title: "T", updated_at: "2026-12-30T00:00:00Z",
    services: [{ name: "A", has_free_tier: true, offer_type: "recurring_free", service_status: "open" }, { name: "B", has_free_tier: false }] });
  assert.ok(svg.includes("1 of 2 with a real recurring free tier"));
});
