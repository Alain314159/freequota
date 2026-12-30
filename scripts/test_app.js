"use strict";
/* FreeQuota homepage UI tests: search, comparator, Mi Stack, static a11y.
   Run: node scripts/test_app.js   (no dependencies, uses the real dataset) */
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const root = path.join(__dirname, "..");
const app = require(path.join(root, "site", "app.js"));
const data = JSON.parse(fs.readFileSync(path.join(root, "site", "data", "services.json"), "utf8"));
app.state.services = data;
app.state.loaded = true;

let passed = 0;
function check(name, fn) { fn(); passed++; console.log("ok -", name); }
function search(q, opts = {}) {
  Object.assign(app.state, {
    q, nocard: false, noexpire: false, free: "all", access: "all",
    cat: "all", use: "all", sort: "relevance", commercial:false, notrain:false, noads:false, nowatermark:false, stackOnly: false, sharedStack: null, stack: [], compare: [],
  }, opts);
  return app.searchServices();
}
const names = (r, n = 8) => r.list.slice(0, n).map((s) => s.name);

/* ---------- search: task phrases ES/EN ---------- */
check("placeholder examples all find relevant services", () => {
  assert.ok(names(search("crear fotos")).some((n) => /image|leonardo|recraft/i.test(n)));
  assert.strictEqual(names(search("make music"), 1)[0], "Suno");
  assert.ok(search("code for free").list.every((s) => s.has_free_tier === true));
  assert.strictEqual(names(search("DeepSeek"), 1)[0], "DeepSeek Chat");
  assert.ok(search("quitar fondo").list.length >= 5);
  assert.ok(search("quitar fondo").list.every((s) => /background|erase|photoroom|pixelcut|clipdrop|snapedit|picwish|fal/i.test(s.name + s.tagline)));
  assert.ok(search("transcribir audio").list.some(s=>s.id==="deepgram")); // one-time credit now, sinks below recurring
  assert.ok(search("clonar voz").list.length >= 5);
  assert.deepStrictEqual(names(search("estudiar inglés"), 2), ["Duolingo", "Memrise"]);
  assert.ok(search("crear logo").list.length <= 20, "logo search stays focused");
  assert.ok(names(search("crear logo")).includes("Tailor Brands"));
});
check("exact name search wins, typo tolerated", () => {
  assert.strictEqual(names(search("groq"), 1)[0], "Groq");
  assert.strictEqual(names(search("midjourney"), 1)[0], "Midjourney");
  assert.ok(names(search("deepsek")).some((n) => /deepseek/i.test(n)));
});
check("generic alternatives no longer flood phrase searches", () => {
  assert.ok(search("subtitulos automaticos").list.length < 40);
  assert.ok(search("doblar video").list.length < 25);
  assert.ok(search("mejorar foto").list.length < 40);
  assert.ok(search("quitar ruido").list.length < 20);
  assert.ok(search("redes sociales").list.length < 40);
  assert.ok(search("analitica").list.length < 60);
  assert.ok(search("pagina web gratis").list.length < 60);
  assert.ok(names(search("pagina web gratis")).some((n) => /framer|webflow|durable|10web/i.test(n)));
  assert.ok(names(search("hacer una app")).some((n) => /v0|bolt|lovable/i.test(n)));
  assert.ok(search("asistente ia").list.length < 80, "ai/ia is filler next to a real term");
});

/* ---------- search: hard intent filters ---------- */
check("no-card intent only shows confirmed no-card", () => {
  const r = search("llm api gratis sin tarjeta");
  assert.ok(r.list.length > 0 && r.list.every((s) => s.card_required === false && s.has_free_tier === true));
  assert.ok(r.hiddenUnknown.card_required > 0, "hidden unknowns disclosed");
});
check("card-required intent is the opposite filter, not a text match", () => {
  const r = search("card required");
  assert.ok(r.list.length > 0 && r.list.every((s) => s.card_required === true));
  assert.ok(search("tarjeta").list.length > 0, "tarjeta alone finds card-known services");
});
check("never-expires intent ES/EN only shows confirmed never", () => {
  for (const q of ["never expires", "nunca vence", "sin vencimiento"]) {
    const r = search(q);
    assert.ok(r.list.length > 100, q);
    assert.ok(r.list.every((s) => /never|does not expire|do not expire|no expiry|permanent/i.test(s.expires || "")), q);
    assert.ok(r.hiddenUnknown.expires > 0, q + " discloses unknown expiry");
  }
});
check("negation intents: watermark, ads, training, commercial", () => {
  assert.ok(search("imagenes sin marca de agua").list.every((s) => s.watermark_free === false));
  assert.ok(search("video sin anuncios").list.every((s) => s.ads_free_tier === false));
  for (const q of ["que no entrene con mis datos", "sin entrenar con mis datos", "does not train on my data"]) {
    const r = search(q);
    assert.ok(r.list.length > 0 && r.list.every((s) => s.trains_on_data_free === false), q);
  }
  assert.ok(search("uso comercial").list.every((s) => s.commercial_use_free === true));
  const r = search("imagen comercial sin tarjeta");
  assert.ok(r.list.every((s) => s.commercial_use_free === true && s.card_required === false));
});
check("barato/cheap means free tiers, not the whole directory", () => {
  assert.ok(search("barato").list.every((s) => s.has_free_tier === true));
  assert.ok(search("cheap api").list.length < data.length);
});
check("content-free queries match nothing instead of everything", () => {
  for (const q of ["crear", "x", "!!!"]) {
    assert.strictEqual(search(q).list.length, 0, q);
    assert.strictEqual(app.parseQuery(q).noMatch, true, q);
  }
  assert.strictEqual(search("").list.length, data.length, "empty query lists all");
  assert.ok(search("gratis").list.length > 100, "gratis alone still lists free tiers");
  assert.strictEqual(search("xyzzy nonexistent").list.length, 0);
  // Cycle19: "Make" is a service name, not a content-free query.
  assert.deepStrictEqual(search("Make").list.map(s => s.id), ["make"]);
});
check("filters combine with search", () => {
  const r = search("llm", { nocard: true, access: "api" });
  assert.ok(r.list.every((s) => s.card_required === false && ["api", "both"].includes(s.access_type)));
  const stack = search("", { stackOnly: true, stack: ["groq", "cerebras"] });
  assert.deepStrictEqual(stack.list.map((s) => s.id).sort(), ["cerebras", "groq"]);
});

/* ---------- comparator ---------- */
check("compare selection caps at MAX_COMPARE and toggles", () => {
  let list = [];
  for (const id of ["a", "b", "c", "d"]) list = app.toggleCompare(list, id).list;
  const full = app.toggleCompare(list, "e");
  assert.strictEqual(full.full, true);
  assert.deepStrictEqual(full.list, ["a", "b", "c", "d"]);
  assert.deepStrictEqual(app.toggleCompare(list, "b").list, ["a", "c", "d"]);
});
check("compare rows mark differing values and never invent data", () => {
  const [a, b] = [data.find((s) => s.id === "groq"), data.find((s) => s.id === "cerebras")];
  const rows = app.compareRows([a, b]);
  assert.strictEqual(rows.length, app.COMPARE_ROWS.length);
  assert.ok(rows.some((r) => r.differs));
  assert.ok(rows.every((r) => r.values.length === 2 && r.values.every((v) => typeof v === "string" && v.length)));
  const html = app.compareTableHtml([a, b]);
  assert.ok(html.includes('scope="col"') && html.includes('scope="row"'));
  assert.ok(html.includes('aria-label="Remove Groq from comparison"'));
});
check("compare checkbox stays focusable when compare is full", () => {
  app.state.compare = ["a", "b", "c", "d"];
  const html = app.cardActionsHtml(data.find((s) => s.id === "groq"));
  assert.ok(!html.includes("disabled"), "no disabled compare checkbox");
  assert.ok(html.includes('aria-label="Compare Groq"'));
  app.state.compare = [];
});
check("table row links to the internal service page with row header", () => {
  const html = app.tableRowHtml(data.find((s) => s.id === "groq"));
  assert.ok(html.includes('<th scope="row"><a href="/services/groq/">Groq</a></th>'));
});

/* ---------- Mi Stack ---------- */
check("stack toggle and id-list parsing (dedupe, validate, cap)", () => {
  assert.deepStrictEqual(app.toggleStack(["groq"], "groq"), []);
  assert.deepStrictEqual(app.toggleStack([], "groq"), ["groq"]);
  assert.deepStrictEqual(app.parseIdList("groq, groq, BAD ID!, cerebras,,x"), ["groq", "cerebras", "x"]);
  assert.strictEqual(app.parseIdList(Array.from({ length: 50 }, (_, i) => "s" + i).join(","), 4).length, 4);
  assert.deepStrictEqual(app.parseIdList(""), []);
  assert.deepStrictEqual(app.parseIdList(null), []);
});
check("unseen changes: first visit is baseline", () => {
  const ch = [{ date: "2026-12-24", service_id: "groq", service: "Groq", summary: "cut" }];
  assert.deepStrictEqual(app.unseenChanges(ch, [], null), []);
  assert.strictEqual(app.unseenChanges(ch, [], "2026-12-23").length, 1);
  assert.deepStrictEqual(app.unseenChanges(ch, [app.changeId(ch[0])], "2026-12-23"), []);
});
check("empty state inside a stack offers the way out", () => {
  Object.assign(app.state, { stackOnly: true, sharedStack: null, stack: ["groq"], q: "zzz" });
  assert.ok(app.emptyHtml().includes("data-stack-off"));
  Object.assign(app.state, { stackOnly: true, stack: [] });
  assert.ok(app.emptyHtml().includes("Mi Stack is empty"));
  app.state.stackOnly = false;
});

/* ---------- rendering safety ---------- */
check("card HTML escapes dataset text and only links http(s)", () => {
  const evil = { ...data[0], name: '<script>alert(1)</script>', tagline: '"><img src=x>',
    url: "javascript:alert(1)", source_url: "javascript:alert(1)" };
  const html = app.cardHtml(evil);
  assert.ok(!html.includes("<script>alert"));
  assert.ok(!html.includes("javascript:"));
  assert.strictEqual(app.safeUrl("javascript:alert(1)"), null);
  assert.strictEqual(app.safeUrl("https://example.com"), "https://example.com/");
});

/* ---------- static page: mobile + a11y structure ---------- */
check("index.html: skip link, sticky search outside header, live region, scopes", () => {
  const html = fs.readFileSync(path.join(root, "site", "index.html"), "utf8");
  assert.ok(html.includes('class="skip-link" href="#main"'));
  assert.ok(html.includes('id="main"'));
  const headerEnd = html.indexOf("</header>");
  assert.ok(html.indexOf('id="q"') > headerEnd, "search is not inside <header> (sticky would stop)");
  assert.ok(html.includes('class="wrap search-sticky"'));
  assert.ok(html.includes('id="results-status"') && html.includes('role="status"'));
  assert.ok((html.match(/scope="col"/g) || []).length >= 9);
  // Ciclo11 segmented view control replaces the single toggle button.
  assert.ok(html.includes('id="viewtoggle"') && html.includes('data-view="cards"')
    && html.includes('data-view="table"') && html.includes('data-view="summary"')
    && !html.includes("Compare as table"));
});
check("styles.css: AA contrast vars, table scroll, sticky compare labels, targets", () => {
  const css = fs.readFileSync(path.join(root, "site", "styles.css"), "utf8");
  assert.ok(css.includes("--g500:hsl(222,14%,36%)"), "small gray text reaches 4.5:1");
  assert.ok(css.includes("--warn:hsl(32,90%,32%)") && css.includes("--good:hsl(152,60%,30%)"));
  assert.ok(css.includes("#tablewrap{overflow-x:auto"));
  assert.ok(css.includes('.compare-table th[scope="row"]') && css.includes("position:sticky"));
  assert.ok(css.includes(".search-sticky{position:sticky"));
  assert.ok(css.includes("prefers-reduced-motion:reduce"));
  assert.ok(/\.site-nav a\{[^}]*min-height:44px/.test(css));
});

check("org: category map counts, decision filters, sort, active chips", () => {
  search(""); app.state.country = "";
  const cats = app.categoryCounts();
  assert.strictEqual(cats.reduce((a,c)=>a+c[1],0), data.length);
  assert.ok(cats.length >= 50);
  assert.ok(search("", {commercial:true}).list.every(s=>s.commercial_use_free===true));
  assert.ok(search("", {notrain:true}).list.every(s=>s.trains_on_data_free===false));
  assert.ok(search("", {cat:"hosting"}).list.every(s=>s.category==="hosting"));
  assert.ok(search("", {country:"CU"}).list.every(s=>!(s.excluded_countries||[]).includes("CU")));
  assert.ok(!search("", {country:"CU"}).list.some(s=>s.id==="cohere"));
  const byName = search("", {sort:"name"}).list.map(s=>s.name);
  assert.deepStrictEqual(byName, [...byName].sort((a,b)=>a.localeCompare(b)));
  Object.assign(app.state,{q:"",cat:"hosting",commercial:true,sort:"name",nocard:false,noexpire:false,notrain:false,noads:false,nowatermark:false,free:"all",access:"all",country:""});
  assert.deepStrictEqual(app.activeFilters().map(f=>f[0]), ["cat","commercial"]);
});
check("org: compact card details collapsed, lite dataset smaller", () => {
  const s = data.find(x=>x.notes && x.benchmark) || data[0];
  const html = app.cardHtml(s);
  assert.ok(html.includes('class="card-more"') && html.includes("More details"));
  const lite = JSON.parse(fs.readFileSync(path.join(root,"site","data","services-lite.json"),"utf8"));
  assert.strictEqual(lite.length, data.length);
  // Cycle16: lite also carries paid_models/best_for/regions so search
  // works at first paint; budget is on gzip (what phones download).
  const zlib = require("node:zlib");
  const gz = (f) => zlib.gzipSync(fs.readFileSync(path.join(root,"site","data",f))).length;
  assert.ok(gz("services-lite.json") < gz("services.json") * 0.70,
    "lite gzip " + gz("services-lite.json") + " vs full " + gz("services.json"));
  const idx = fs.readFileSync(path.join(root,"site","index.html"),"utf8");
  for (const id of ["catmap","active-filters","sortfilter","commercial","notrain","noads","nowatermark"])
    assert.ok(idx.includes(`id="${id}"`), id);
});

check("live-fix: filtered category counts + stale listings corrected", () => {
  Object.assign(app.state,{q:"",cat:"all",commercial:false,sort:"relevance",nocard:true,noexpire:true,notrain:false,noads:false,nowatermark:false,free:"all",access:"all",country:""});
  const cats = Object.fromEntries(app.categoryCounts());
  const llm = search("", {nocard:true,noexpire:true,cat:"llm-api"}).list.length;
  assert.strictEqual(cats["llm-api"], llm);
  assert.ok(llm < data.filter(s=>s.category==="llm-api").length);
  const inc = data.find(s=>s.id==="inception-labs-mercury");
  assert.strictEqual(inc.has_free_tier, false);
  assert.strictEqual(data.find(s=>s.id==="venice-ai").category, "ai-app");
  assert.strictEqual(data.find(s=>s.id==="ai21").has_free_tier, false);
  assert.ok(!/15/.test(data.find(s=>s.id==="bing-image-creator").best_for));
  const idx = fs.readFileSync(path.join(root,"site","index.html"),"utf8");
  assert.ok(idx.indexOf('id="results-title"') < idx.indexOf('id="changes"'), "results before recent changes");
});

console.log(`\n${passed} checks passed (${data.length} services)`);

/* ---------- cycle5 regressions ---------- */
check("cycle5 zero attribution, generosity card/compare, diff state", () => {
  Object.assign(app.state, { q: "Groq", noexpire: true, nowatermark: true, stackOnly: false, sharedStack: null });
  const html = app.emptyHtml();
  assert.ok(/with these filters/.test(html) && /Never expires/.test(html));
  const groq = data.find(s => s.id === "groq");
  // Cycle23: monthly-reset text with expires=null is known expiry,
  // so Groq is 90 at full coverage; never rescaled.
  assert.equal(groq.generosity_score, 90);
  assert.equal(groq.generosity_score_min, 90);
  assert.equal(groq.generosity_score_max, 90);
  assert.equal(groq.generosity_basis, "terms_not_quota");
  assert.ok(groq.offer_type);
  assert.ok(!/Terms score/.test(app.cardHtml(groq)));
  const ai21 = data.find(s => s.id === "ai21");
  assert.equal(ai21.generosity_score, null);
  assert.equal(ai21.generosity_score_min, null);
  assert.equal(ai21.generosity_basis, null);
  const rows = app.compareRows([groq, data.find(s => s.id === "botpress")]);
  assert.ok(rows.some(r => r.label.startsWith("Terms score") && /90\/100/.test(r.values[0])));
  assert.ok(rows.some(r => r.label === "Listing completeness" && /80%/.test(r.values[0])));
  app.state.compareDiff = true;
  const tbl = app.compareTableHtml([groq, groq]);
  assert.ok(/hidden/.test(tbl), "identical rows hidden when diff on");
  app.state.compareDiff = false;
});
console.log("cycle5 checks passed");
check("cycle7 donate/stack/search/compare/css regressions", () => {
  const appSrc = fs.readFileSync(path.join(root,"site","app.js"),"utf8");
  assert.ok(/validAmount/.test(appSrc) && /a whole amount of 1 USDT or more/.test(appSrc));
  assert.ok(/Closest matches/.test(appSrc) && /No exact match/.test(appSrc));
  assert.ok(/state\.compare\.length && state\.compareDiff/.test(appSrc));
  const css = fs.readFileSync(path.join(root,"site","styles.css"),"utf8");
  assert.ok(/\.compare-section \.unknown-count,\.stack-bar \.unknown-count\{margin:8px/.test(css));
  const deepl = data.find(s=>s.id==="deepl-api-developer"), venice = data.find(s=>s.id==="venice-ai");
  assert.equal(venice.access_type, "app");
  assert.ok(data.filter(s=>s.generosity_coverage===0).every(s=>s.generosity_provisional===false));
});
console.log("cycle7 checks passed");

check("cycle9 tencent trial label, short pills, disabled css, stack0/compare state", () => {
  const ten = data.find(s=>s.id==="tencent-tokenhub-hunyuan");
  assert.equal(ten.has_free_tier, false);
  assert.ok(app.isTrialOffer(ten));
  assert.ok(/No recurring free tier\. One-time trial\/credit: New-user package: 1M/.test(app.freeTierText(ten)));
  assert.ok(!/No free tier\. No free tier/.test(app.freeTierText(ten)));
  const card = app.cardHtml(ten);
  assert.ok(/One-time trial\/credit \(not a recurring free tier\)/.test(card));
  assert.ok(/Trial\/credit only/.test(card) && /Expires 2026-12-31/.test(card));
  assert.ok(!/Paid: pay-as-you-go per token, e\.g\./.test(card), "long paid prose not a pill");
  const css = fs.readFileSync(path.join(root,"site","styles.css"),"utf8");
  assert.ok(/\.btn:disabled,button\.copy:disabled/.test(css));
  const appSrc = fs.readFileSync(path.join(root,"site","app.js"),"utf8");
  assert.ok(/state\.compareOpen = state\.compare\.length >= 2 && state\.compareFromUrl/.test(appSrc));
  assert.ok(/Add one more service to compare/.test(appSrc));
  assert.ok(/finally \{ showAmount\(\); \}/.test(appSrc));
  const ret = fs.readFileSync(path.join(root,"site","retention.js"),"utf8");
  assert.ok(/Category in the link ignored \(unknown, or no verified free tier there\)/.test(ret) && /rejected/.test(ret));
});
console.log("cycle9 checks passed");
check("cycle12: card unknown searchable ES/EN, only unknown-card", () => {
  for (const q of ["card unknown", "tarjeta desconocida"]) {
    const r = search(q);
    assert.ok(r.list.length > 0, q);
    assert.ok(r.list.every(s => s.card_required === null), q);
  }
  assert.ok(app.decisionKeywords({card_required:null}).includes("tarjeta desconocida"));
});
check("cycle12: category parent groups cover every slug exactly once", () => {
  const cats = [...new Set(data.map(s => s.category))];
  const grouped = app.CATEGORY_GROUPS.flatMap(g => g[2]);
  assert.strictEqual(new Set(grouped).size, grouped.length);
  for (const c of cats) assert.ok(app.CATEGORY_PARENT[c], c);
});
console.log("cycle12 checks passed");

check("cycle13 ES intents, aliases, card select, lite nulls", () => {
  const top = (q, n=5) => names(search(q), n);
  assert.ok(top("alojamiento web").some(n=>/deno|alwaysdata|cloudflare|hosting|vercel|netlify/i.test(n)), top("alojamiento web").join());
  assert.ok(top("escribir correo").some(n=>/grammarly|rytr|hyperwrite|writesonic|wordtune/i.test(n)), top("escribir correo").join());
  const trial = search("prueba gratuita");
  assert.ok(trial.list.length > 20 && trial.list.every(s=>s.has_free_tier===false), "prueba gratuita = trials");
  for (const q of ["sin uso comercial", "no comercial"])
    assert.ok(search(q).list.length && search(q).list.every(s=>s.commercial_use_free===false), q);
  assert.ok(search("uso comercial").list.every(s=>s.commercial_use_free===true));
  assert.ok(search("card not required").list.every(s=>s.card_required===false));
  assert.ok(search("sin watermark").list.every(s=>s.watermark_free===false));
  assert.ok(search("ilimitado").list.length > 20);
  assert.ok(!/text-to-speech/i.test(top("transcribir",3).join(" ")), top("transcribir",3).join());
  assert.ok(!top("crear fotos",5).some(n=>/kling|runway|pika/i.test(n)), top("crear fotos",5).join());
  assert.ok(/hugging face/i.test(top("huggingface",1)[0]));
  assert.ok(/gemini app/i.test(top("bard",1)[0]));
  assert.ok(/gemini notebook/i.test(top("notebooklm",1)[0]));
  assert.ok(/^kit/i.test(top("convertkit",1)[0]));
  assert.ok(/magnific/i.test(top("freepik",1)[0]));
  assert.ok(/roomote/i.test(top("roo",1)[0]));
  assert.ok(/chatgpt/i.test(top("chatgpt",1)[0]));
  // Card select three states + explicit-null decision semantics.
  assert.ok(search("", {card:"unknown"}).list.every(s=>s.card_required===null));
  assert.ok(search("", {card:"true"}).list.every(s=>s.card_required===true));
  const lite = JSON.parse(fs.readFileSync(path.join(root,"site","data","services-lite.json"),"utf8"));
  for (const k of ["card_required","commercial_use_free","trains_on_data_free","ads_free_tier","watermark_free","expires"])
    assert.ok(lite.every(s=>k in s), "lite explicit null " + k);
  const idx = fs.readFileSync(path.join(root,"site","index.html"),"utf8");
  assert.ok(idx.includes('id="cardfilter"') && idx.includes('value="unknown"'));
  for (const id of ["perplexity-api","captions","ltx-studio","steel-dev","agentgpt","beatoven"]) {
    const s = data.find(x=>x.id===id);
    assert.equal(s.has_free_tier, false, id);
    assert.ok(["trial_credit","one_time_package"].includes(s.offer_type), id);
    assert.notEqual(s.expires, "never", id);
  }
  assert.equal(data.find(x=>x.id==="kilo-code").card_required, null);
});
console.log("cycle13 checks passed");

check("cycle14 tarjeta/tarjetas/unknown exact, benchmark index", () => {
  app.state.includeUnknown = false; app.state.card = "all";
  assert.ok(search("tarjeta").list.length && search("tarjeta").list.every(s=>s.card_required===true));
  assert.ok(search("unknown").list.length && search("unknown").list.every(s=>s.card_required===null));
  assert.ok(search("tarjetas").list.every(s=>/flashcard|study/i.test(JSON.stringify(s))));
  const bench = search("benchmark");
  assert.ok(bench.list.length && bench.list.slice(0,20).every(s=>s.benchmark), "benchmark only benchmarked");
  for (const id of ["serper","baseten","genspark","deepgram","runware","gladia","rev-ai","speechmatics","deepl-api-developer"]) {
    const s=data.find(x=>x.id===id); assert.equal(s.has_free_tier,false,id); assert.equal(s.offer_type,"one_time_package",id);
  }
  assert.equal(data.find(x=>x.id==="trae").offer_type,"one_time_package"); // cycle25
});
console.log("cycle14 checks passed");

check("cycle15 duplicate params canonicalize, noscript, enrich delta", () => {
  assert.equal(app.canonicalSearch("?q=a&q=b&free=yes&free=no"), "?q=a&free=yes");
  assert.equal(app.canonicalSearch("?utm=x&utm=y"), "?utm=x");
  assert.equal(app.canonicalSearch(""), "");
  const idx = fs.readFileSync(path.join(root, "site", "index.html"), "utf8");
  assert.ok(idx.indexOf("search-core.js") < idx.indexOf("app.js"),
    "search core loads before app.js");
  assert.ok(idx.includes("<noscript>") && idx.includes('href="/services/"'),
    "home noscript links the static directory");
  for (const p of ["quiz", "ceiling", "stack0", "es/quiz", "es/ceiling", "es/stack0"]) {
    const h = fs.readFileSync(path.join(root, "site", p, "index.html"), "utf8");
    assert.ok(h.includes("<noscript>"), p + " noscript");
  }
  // Enrich delta: lite + delta reconstructs the full record fields,
  // and the delta is far smaller than downloading services.json again.
  const lite = JSON.parse(fs.readFileSync(
    path.join(root, "site", "data", "services-lite.json"), "utf8"));
  const delta = JSON.parse(fs.readFileSync(
    path.join(root, "site", "data", "services-enrich.json"), "utf8"));
  assert.equal(delta.length, lite.length);
  const byId = new Map(delta.map(d => [d.id, d]));
  for (const full of data) {
    const merged = { ...lite.find(s => s.id === full.id), ...byId.get(full.id) };
    for (const k of ["notes", "decision_notes", "regions", "best_for",
                     "paid_models", "benchmark"])
      if (full[k]) assert.deepEqual(merged[k], full[k], full.id + " " + k);
  }
  const deltaBytes = fs.statSync(
    path.join(root, "site", "data", "services-enrich.json")).size;
  const fullBytes = fs.statSync(
    path.join(root, "site", "data", "services.json")).size;
  assert.ok(deltaBytes < fullBytes / 2,
    `enrich delta ${deltaBytes} << full ${fullBytes}`);
  const appJs = fs.readFileSync(path.join(root, "site", "app.js"), "utf8");
  assert.ok(appJs.includes("services-enrich.json"), "enrich uses the delta");
  assert.ok(!/changesPromise = fetch/.test(appJs),
    "changes.json deferred to idle, not fetched with the dataset");
});
console.log("cycle15 checks passed");

check("cycle16 lite search fields, country ISO, noscript pages", () => {
  const lite = JSON.parse(fs.readFileSync(
    path.join(root, "site", "data", "services-lite.json"), "utf8"));
  const full = data;
  // First paint: paid_models/best_for/regions are in lite, so search
  // finds them before the enrich delta lands.
  for (const k of ["paid_models", "best_for", "regions"]) {
    const withField = full.filter(s => s[k]);
    assert.ok(withField.length > 50, k + " present in dataset");
    for (const s of withField) {
      const l = lite.find(x => x.id === s.id);
      assert.ok(l[k], `lite ${s.id} missing ${k} at first paint`);
    }
  }
  const FQ = require(path.join(root, "site", "search-core.js"));
  assert.equal(FQ.isIsoCountry("CU"), true);
  assert.equal(FQ.isIsoCountry("ZZ"), false);
  assert.equal(FQ.normalizeCountry("zz"), "");
  assert.equal(FQ.ISO_COUNTRIES.size, 249);
  for (const p of ["need", "account", "es/account", "claim", "es/claim",
                   "newsletter", "es/newsletter"]) {
    const h = fs.readFileSync(path.join(root, "site", p, "index.html"), "utf8");
    assert.ok(h.includes("<noscript>"), p + " noscript");
  }
});
console.log("cycle16 checks passed");

check("cycle17 country selector 249, status, ignoreCat, negation, claude/cloud", () => {
  const opts = app.countryOptions();
  assert.strictEqual(opts.length, 249);
  assert.strictEqual(new Set(opts.map(o => o[0])).size, 249);
  assert.strictEqual(opts[0][0], "CU");
  // ignoreCat: category counts ignore the selected category itself.
  Object.assign(app.state,{q:"",cat:"hosting",commercial:false,sort:"relevance",nocard:false,noexpire:false,notrain:false,noads:false,nowatermark:false,free:"all",access:"all",country:"",stackOnly:false,sharedStack:null,includeUnknown:false});
  const cats = app.categoryCounts();
  assert.strictEqual(cats.reduce((a,c)=>a+c[1],0), data.length);
  assert.ok(cats.length >= 50);
  for (const q of ["no free","sin gratis","paid only"]) {
    const r = search(q);
    assert.ok(r.list.length && r.list.every(s=>s.has_free_tier===false), q);
    assert.strictEqual(r.parsed.noFreeOnly, true, q);
  }
  const claude = search("claude").list.map(s=>s.id);
  assert.ok(claude.includes("claude-app") && !claude.some(id=>id.endsWith("-cloud")));
  const cloud = search("cloud").list.map(s=>s.id);
  assert.ok(!cloud.includes("claude-app"));
  const closedSvc = data.find(s=>s.service_status==="closed");
  assert.ok(closedSvc, "a closed listing exists");
  assert.ok(/Closed/.test(app.cardHtml(closedSvc)));
  assert.ok(/Closed/.test(app.tableRowHtml(closedSvc)));
  assert.ok(/Closed/.test(app.summaryLineHtml(closedSvc)));
  assert.ok(app.compareRows([closedSvc]).some(r=>r.label==="Service status" && /Closed/.test(r.values[0])));
  const cerrado = search("cerrado").list;
  assert.ok(cerrado.slice(0,7).every(s=>["closed","winding_down"].includes(s.service_status)));
  const appSrc = fs.readFileSync(path.join(root,"site","app.js"),"utf8");
  assert.ok(appSrc.includes('tbody.innerHTML = ""'), "previous table cleared");
  assert.ok(appSrc.includes('grid.innerHTML = ""'), "previous cards cleared");
  const redirects = fs.readFileSync(path.join(root,"site","_redirects"),"utf8");
  assert.ok(/^\/confidence\.html \/confidence\/ 301$/m.test(redirects));
  const need = fs.readFileSync(path.join(root,"site","need","index.html"),"utf8");
  assert.ok(need.includes(".catch(") && need.includes("Could not load the dataset"), "need catch");
  const slo = fs.readFileSync(path.join(root,"site","slo","index.html"),"utf8");
  assert.ok(!/\b1 days\b/.test(slo), "SLO singular day");
  const sloEs = fs.readFileSync(path.join(root,"site","es","slo","index.html"),"utf8");
  assert.ok(!/\b1 días\b/.test(sloEs), "SLO singular día");
  const weeklyEs = fs.readFileSync(path.join(root,"site","es","changes","weekly","index.html"),"utf8");
  assert.ok(!/verified changes/.test(weeklyEs) && !/\(\d{4}-\d{2}-\d{2} to /.test(weeklyEs),
    "weekly ES index in Spanish");
});
console.log("cycle17 checks passed");

check("cycle20 postposed/compound/neutral/connector negations", () => {
  assert.ok(search("tarjeta no").list.length && search("tarjeta no").list.every(s=>s.card_required===false));
  assert.ok(search("anuncios no").list.every(s=>s.ads_free_tier===false));
  assert.ok(search("ads-free").list.every(s=>s.ads_free_tier===false));
  assert.ok(search("credit-card-free").list.every(s=>s.card_required===false));
  assert.strictEqual(search("con o sin tarjeta").list.length, data.length);
  assert.strictEqual(search("no me importa la tarjeta").list.length, data.length);
  const ni = search("sin tarjeta ni anuncios");
  assert.ok(ni.list.length && ni.list.every(s=>s.card_required===false && s.ads_free_tier===false));
  const ni2 = search("no quiero anuncios ni tarjeta");
  assert.ok(ni2.list.every(s=>s.card_required===false && s.ads_free_tier===false));
  const pero = search("sin tarjeta pero con anuncios");
  assert.ok(pero.list.every(s=>s.card_required===false && s.ads_free_tier===true));
  assert.ok(search("uso comercial no").list.every(s=>s.commercial_use_free===false));
  assert.ok(search("marca de agua no").list.every(s=>s.watermark_free===false));
});
check("cycle20 contradiction lists are empty, card-unknown contradiction", () => {
  for (const q of ["sin anuncios con anuncios", "tarjeta desconocida sin tarjeta",
                   "sin tarjeta con tarjeta"]) {
    const r = search(q);
    assert.ok(r.contradiction, q);
    assert.strictEqual(r.list.length, 0, q);
  }
});
check("cycle20 ES intents, names, ranking, slug", () => {
  assert.ok(search("nivel gratuito").list.every(s=>s.has_free_tier===true));
  assert.ok(search("pagado").list.every(s=>s.has_free_tier===false));
  assert.ok(search("de pago").list.every(s=>s.has_free_tier===false));
  assert.ok(search("que no caduque").list.length > 0);
  // Cycle25: "Never (monthly allowance)" has a monthly expiry; only
  // strict never (no reset/bonus/monthly qualifier) is excluded.
  assert.ok(search("con vencimiento").list.every(s=>s.expires &&
    !(/^never\b/i.test(s.expires) && !/reset|bonus|monthly/i.test(s.expires))));
  assert.ok(search("permanente").list.length > 0);
  assert.ok(search("expires never").list.length > 0);
  assert.strictEqual(search("make.com").list[0].id, "make");
  assert.strictEqual(search("eleven labs").list[0].id, "elevenlabs");
  assert.ok(["grok-app","xai-grok-api"].includes(search("x.ai").list[0].id));
  assert.strictEqual(search("mid journey").list[0].id, "midjourney");
  assert.strictEqual(search("runwayml").list[0].id, "runway");
  assert.strictEqual(search("chat gpt").list[0].id, "chatgpt-app");
  assert.strictEqual(search("chatbot").list[0].category, "ai-support");
  assert.strictEqual(search("soporte").list[0].category, "ai-support");
  assert.ok(!search("image generator").list.slice(0,5).some(s=>["video","ai-video"].includes(s.category)));
  assert.strictEqual(search("base de datos").list[0].category, "database");
  assert.ok(search("ai-video").list.every(s=>s.category==="ai-video"));
  assert.strictEqual(search("pruebas").list[0].category, "testing");
  assert.strictEqual(search("incrustaciones").list[0].category, "embeddings");
  assert.strictEqual(search("disponibilidad").list[0].category, "uptime");
  assert.strictEqual(search("raspado web").list[0].category, "scraping");
  assert.ok(search("credit card").list.every(s=>s.card_required===true));
  assert.ok(search("con entrenamiento").list.every(s=>s.trains_on_data_free===true));
  assert.strictEqual(app.categoryLabel("database"), "Databases"); // cycle22: EN taxonomy labels, never raw slugs
});
check("cycle20 use filter + table/summary actions + ES controls wiring", () => {
  const idx = fs.readFileSync(path.join(root,"site","index.html"),"utf8");
  assert.ok(idx.includes('id="usefilter"'));
  const src = fs.readFileSync(path.join(root,"site","app.js"),"utf8");
  assert.ok(src.includes('set("use"') && src.includes("populateUseFilter"));
  assert.ok(src.includes("translateControls") && src.includes("ignoreCat: true"));
  const s = data[0];
  assert.ok(app.tableRowHtml(s).includes("data-compare"));
  assert.ok(app.summaryLineHtml(s).includes("data-compare"));
});
console.log("cycle20 checks passed");
