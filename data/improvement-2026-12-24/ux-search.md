# FreeQuota — UX / search audit (2026-12-24)

Scope: product/UX/search only. No code/site/data edited, nothing deployed.
Method: read `site/index.html` (115 lines), `site/app.js` (1,258), `site/styles.css` (152, mostly minified);
ran the real search code in Node (`require(site/app.js)`, exported `searchServices/parseQuery`)
against `site/data/services.json` with ~190 EN/ES queries (task phrases, brand names, typos,
negations, zero-result); verified live `https://freequota.pages.dev/` and `/app.js` are byte-identical
to the repo copies (8,287 and 65,105 bytes). Skills used: `design-ux` (heuristic audit) +
`frontend-a11y`. No live-browser rendering was available to this agent, so layout claims are from
CSS structure, not screenshots — flagged where that matters.

Dataset facts behind several findings: 628 services, 462 `has_free_tier=true`, 166 false (26%);
`card_required` unknown for 296 (47%), false 294, true 38; `expires` unknown 163, `never` 290,
monthly/daily reset 37; access: app 266, api 203, both 159; 59 categories.
Decision fields are sparse: `commercial_use_free` known 54/628, `trains_on_data_free` 60,
`ads_free_tier` 61, `watermark_free` 51. `searchServices()` itself is fast (~6.7 ms avg locally);
the problems are relevance semantics, not speed.

Severity: **blocker** = actively misleading / task fails; **major** = slows or confuses most users;
**minor** = polish with a concrete cost.

---

## 1. Confirmed issues + exact minimal fixes

### S1. BLOCKER — Negation queries are inverted or ignored ("no entrenan" returns services that train)

Evidence: `site/app.js:351-366` STOP includes `sin`/`no`; only `sin tarjeta|no card|no credit card`
is parsed as a filter (`app.js:373-374,382`). Measured:
- `no entrenan` → 82 results; top 5 (Google Gemini API, Voyage, Kling, Muse Free, Exa) all
  `trains_on_data_free=true`. Of the 82: 44 train, 16 don't, 22 unknown.
- `sin marca de agua` / `no watermark` → 65 results, of which only 10 are confirmed
  `watermark_free=false`; 24 actually watermark, 31 unknown. (Top 5 happen to be correct.)
- `sin anuncios` → 72 results, 8 have ads, 19 unknown. `uso comercial` → 107, only 32 confirmed
  commercial-allowed, 18 forbidden, 57 unknown.
- `without credit card` → 20 results (not the 294 of `no card`); `no credit card needed` → 30;
  `sin registrarse`, `sin cuenta` → 0.

Fix (apply in `parseQuery` + `passesFilters`, `app.js:369-388` and `499-513`): parse these as
hard intent filters on confirmed values only, strip them from the text query, and reuse the existing
unknown-count note pattern so hidden unknowns are disclosed, not silently dropped:

```js
// parseQuery: add to parsed object: require: {}
const INTENT = [
  [/\b(sin marca de agua|no watermark|watermark[- ]free)\b/, "watermark_free", false],
  [/\b(sin anuncios|no ads|ad[- ]free)\b/, "ads_free_tier", false],
  [/\b(no entrenan|no entrena|does ?n.t train|no training)\b/, "trains_on_data_free", false],
  [/\b(uso comercial|commercial use)\b/, "commercial_use_free", true],
  [/\b(without( a)?( credit)? card|no credit card needed|sin tarjeta( de credito)?|no( credit)? card)\b/, null, null], // -> parsed.noCard = true
];
for (const [re, key, val] of INTENT) if (re.test(rest)) {
  if (key) parsed.require[key] = val; else parsed.noCard = true;
  rest = rest.replace(re, " ");
}
// passesFilters: after the nocard line add:
for (const [k, v] of Object.entries(parsed.require || {})) if (s[k] !== v) return false;
```
Note the honest consequence: `sin marca de agua` then returns 10, `uso comercial` 32 — correct but
small because coverage is 51–54/628. The results note must say unknowns are hidden (extend the
`unknown-count` logic at `app.js:901-911` to any active `parsed.require`, same wording pattern).

### S2. MAJOR — "free llm api no card" (the flagship query) ranks non-LLM APIs #2–#3

Evidence: measured top 8: Gemini API, **CoinGecko API (ai-finance), GNews API (ai-data)**, Nebius,
OVHcloud, Cloudflare Workers AI, Opper, Jina (embeddings). Cause: `SYN.llm = ["llm","ai","chat"]`
(`app.js:297`) — any service mentioning "ai/chat" satisfies the llm group; `SYN.api = ["api","llm-api"]`
(`app.js:296`) and name-field weight 120 (`app.js:442`) reward "… API" in the name. Same cause:
`llm api` → 259 results; `llm gratis` → 338; `ai`/`ia` → 490 of 628; `mejor api de ia gratis` top-5
includes CoinGecko/GNews again.

Fix: narrow the two synonym entries (category `llm-api` tokenizes to `llm api` in the use field,
`app.js:419`, so true LLM APIs still match both groups):
```js
// app.js:296-297 replace with:
api: ["api"], apis: ["api"],
ia: ["ai"], ai: ["ai"], llm: ["llm"],
```
Expected: CoinGecko/GNews drop out of `free llm api no card` (no `llm` anywhere); `llm api` shrinks
from 259 toward the 52 `llm-api` category + services genuinely mentioning LLM. Re-run the query set
after applying and record new counts; if `ia` still returns ~490 (category token `ai` in 59
categories), additionally exclude the category from the use-field index for the token `ai` only —
do not do that pre-emptively.

### S3. MAJOR — No-free-tier services rank at the top of a "free tiers" directory

Evidence: 166/628 (26%) have no free tier; the only demotion is `+6` points (`app.js:492`) vs field
weights 50–170. Measured: `llm api` top 10 contains 4 no-free (Baichuan #2, AI/ML API #3, OpenAI #6,
Anthropic #7); `quitar fondo` #1 is Erase.bg (no free tier); `crear fotos` top 10 has 2 no-free
(Ideogram #5, Topaz #7); `escribir ensayo` #1–#2 no-free. A user who trusts the ranking clicks a
paid-only service first — the exact surprise the site promises to prevent.

Fix: bucket-sort free before no-free, except an exact/starts-with name match (searching `midjourney`
must still find Midjourney first). In `scoreService` return the name bonus separately, then in
`searchServices` rank (`app.js:534`):
```js
// scoreService: track nameBonus (1000/500/300) and return { score, matched, nameBonus }
// searchServices rank becomes:
const rank = (a, b) =>
  (rescued ? (b.matched - a.matched) * 1000 : 0) +
  ((b.s.has_free_tier !== false) - (a.s.has_free_tier !== false)) * 10000 * (a.nameBonus >= 300 || b.nameBonus >= 300 ? 0 : 1) +
  b.score - a.score;
```
Simpler equivalent if that line is too clever: `if (s.has_free_tier === false && nameBonus < 300) score -= 1000;`
inside `scoreService` before return. Either way no-free services stay listed (honesty) but below
every free match. Verify: `quitar fondo` #1 becomes Photoroom; `midjourney` still #1 Midjourney.

### S4. MAJOR — Substring/prefix matching creates absurd top hits

Evidence (`altScore`, `app.js:457-462`: prefix match at ≥4 chars, name `includes` at ≥3):
`arte` → #1 Cartesia, #2 TiDB Cloud (Tensor.Art only #3); `mapas` → #1 LlamaParse (Mapbox #2);
`ecommerce`/`tienda online` → #1 Storyblok, #2 Storydoc (`stor` prefix of "story");
`face swap`/`cambiar cara` → #1 Hugging Face; `accounting` → 102 results (stem `account`);
`crear fotos` → #2 Kling AI (video); `quitar fondo` top 8 includes Inngest, Trigger.dev (queues —
"background jobs"), Mubert, Beatoven; `base de datos gratis`/`database` → #1 Voyage AI (embeddings);
`agentes` → 142 results with Pinecone/Qdrant #2–#3; `analytics` → 209, #1 Twelve Data.

Fix (two small changes in `altScore`, `app.js:458-459`):
```js
// was: if (a.length >= 4 && f.list.some((t) => t.length >= 4 && t.startsWith(a)))
if (a.length >= 5 && f.list.some((t) => t.length > a.length && t.startsWith(a))) { best = Math.max(best, w * 0.75); continue; }
// was: if (field === "name" && a.length >= 3 && f.str.includes(a))
if (field === "name" && a.length >= 4 && f.list.some((t) => t.startsWith(a))) { best = Math.max(best, w * 0.7); continue; }
```
This kills `art⊂cartesia`, `map⊂llamaparse`, `face⊂hugging face` is a token match (see below),
`stor~story` (a=`stor` length 4 < 5). For `face swap`: the phrase alt list (`app.js:341`) starts
with `face swap` but partial-phrase fallback (`app.js:452`) gives 40 when both stems appear in
name/tagline — Hugging Face + "swap" in tagline. Raise the bar: partial fallback only if the first
stem is in tagline (not name): change `idx.tagline.set.has(t) || idx.name.set.has(t)` to
`idx.tagline.set.has(t)`. Kling/Inngest-type hits come from body text (S5), not this rule.

### S5. MAJOR — Body-text indexing pollutes results (`notas` = 340 of 628)

Evidence: `indexService` text field (`app.js:424-426`) indexes `notes` + `decision_notes`
(avg 144 chars/service) at weight 14 — enough to satisfy an AND group. Measured: `notas` → 340,
`notas gratis` → 260, `atencion al cliente` → 217, `sin limites` → 175, `creditos gratis` → 216,
`trial` → 262 (also because `decisionKeywords`, `app.js:406-407`, adds the word "trial" to every
service with any non-never expiry, including monthly resets), `claude` → 66, `deepseek` → 22,
`chat` → 138. Users read result counts as relevance; 340/628 for "notas" destroys trust in the count.

Fix:
```js
// app.js:424-426: drop s.notes and s.decision_notes from the text index
text: fieldIndex([s.free_tier, s.free_models, s.paid_models, s.best_for, s.benchmark,
  s.regions, s.paid_from, s.expires, s.context_window, s.quality_tier].filter(Boolean).join(" ")),
// app.js:406-407: only call it a trial when it is one
else if (/trial/i.test(s.expires || "")) kw.push("expires expiry trial vencimiento");
else if (s.expires) kw.push("expires expiry vencimiento");
```
Trade-off to state in the commit: brand mentions inside notes (e.g. "alternative to X" in notes)
stop matching; name/tagline/use_cases still cover the service itself. Re-measure `notas`, `trial`,
`claude` after; expect `trial` ≈ 44 (7/14/30-day trials) + text mentions.

### S6. MAJOR — Common ES/brand queries return zero; transposition typos return zero

Evidence (all measured, n=0, empty-state only offers generic examples): `huggingface` (but
`hugging face` → 3), `vps gratis`, `dominio gratis`, `sin registrarse`, `sin cuenta`, `calendario`
(`calendar` → 11), `formularios` (`forms` → 44), `encuestas`, `facturacion`, `contabilidad`,
`parafrasear`, `corregir gramatica`, `ortografia`, `juegos`, `ninos`, `ilimitado`, `prueba gratis`,
`para estudiantes`, `bolsa`, `contrasenas`, `autohospedado`. Typos: `chatgtp`, `muscia`, `codgio`
→ 0 (adjacent transposition = edit distance 2; `edit1`, `app.js:430-439`, only allows 1), while
`deepsek`, `midjourny`, `supabse` work. Also `clave api` → rescued OR with 392 results (no SYN for
`clave`), `buscador api`/`clima api`/`noticias api` → rescued 392 (no SYN for buscador/clima/noticias),
`codigo abierto` → rescued 117 vs `open source` 41.

Fix A — add to `SYN` (`app.js:223-323`), exact entries:
```js
calendario: ["calendar", "scheduling"], formularios: ["forms", "form"], encuestas: ["survey", "forms"],
facturacion: ["invoicing", "invoice", "billing"], contabilidad: ["accounting", "finance"],
parafrasear: ["paraphrase", "rewrite", "writing"], gramatica: ["grammar", "writing"],
ortografia: ["grammar", "spelling", "writing"], juegos: ["games", "game"], ninos: ["kids", "education"],
ilimitado: ["unlimited"], estudiantes: ["students", "study", "education"], bolsa: ["stock", "finance", "trading"],
contrasenas: ["password", "auth"], autohospedado: ["self-hosted", "self hosted", "open source"],
clave: ["key", "api key"], buscador: ["search"], clima: ["weather"], noticias: ["news"],
vps: ["vps", "hosting", "server", "cloud"], dominio: ["domain", "dns", "hosting"],
registrarse: ["signup", "sign up", "registration"], cuenta: ["account", "signup"],
```
Plus phrases in `PHRASES`: `/\bprueba gratis\b/` → alts `["trial","free trial"]`;
`/\bcodigo abierto\b/` → alts `["open source"]`.
Fix B — squashed-name matching for `huggingface`-style queries: in `indexService` name field add the
joined form: `` `${s.name} ${id with spaces} ${norm(s.name).replace(/[^a-z0-9]/g,"")}` ``.
Fix C — Damerau transposition in `edit1`: before the loop add
```js
if (a.length === b.length) { const d = [...a].map((c,i)=>c!==b[i]?i:-1).filter(i=>i>=0);
  if (d.length === 2 && d[1] === d[0]+1 && a[d[0]] === b[d[1]] && a[d[1]] === b[d[0]]) return true; }
```

### S7. MAJOR — Search/filter state is not in the URL; results can't be shared or restored

Evidence: `syncUrl` (`app.js:679-688`) syncs only `compare`/`stack`; `init` (`app.js:1230-1247`)
reads only those two params. So: refresh loses query+filters, Back from a service page loses the
search, "look at these free LLM APIs" can't be linked (compare/stack links can), and the ES page
can't deep-link into a search. This also blocks SEO landing variants like `/?q=quitar+fondo`.

Fix: extend `syncUrl` and `init`:
```js
// syncUrl, before history.replaceState:
const set = (k, v, dflt) => v && v !== dflt ? url.searchParams.set(k, v) : url.searchParams.delete(k);
set("q", state.q.trim()); set("nocard", state.nocard ? "1" : ""); set("noexpire", state.noexpire ? "1" : "");
set("free", state.free, "all"); set("access", state.access, "all"); set("view", state.table ? "table" : "");
// init, after reading compare/stack:
state.q = params.get("q") || ""; state.nocard = params.get("nocard") === "1";
state.noexpire = params.get("noexpire") === "1";
if (["yes","no"].includes(params.get("free"))) state.free = params.get("free");
if (["api","app","both"].includes(params.get("access"))) state.access = params.get("access");
state.table = params.get("view") === "table";
// and reflect into controls in bindControls (q value, checkboxes, selects, viewtoggle label),
// call syncUrl() debounced (300 ms) from the q input handler and directly from filter handlers.
```
Keep `replaceState` (no history spam per keystroke).

### S8. MAJOR — The sticky search box cannot stick

Evidence: `#q{position:sticky;top:12px}` (`styles.css:43`) but `#q` is inside `.controls` inside
`.wrap` inside `<header>` (`index.html:30-49`). A sticky element is confined to its parent's box,
so it scrolls away with the header — on a 60-card page the primary control disappears and refining
a search means scrolling to top. (CSS-structure inference; not screenshot-verified.)

Fix (CSS only, `styles.css`): make the controls bar the sticky element:
```css
.controls{position:sticky;top:0;z-index:20;background:var(--bg);padding:10px 0;margin:16px 0}
#q{position:static}
@media(max-width:640px){.controls{top:0;padding:8px 0}}
```
Cost: on mobile the wrapped controls are ~3 rows tall and will permanently occupy that height.
If that's too much, the alternative is moving `#q` out of `.controls` to be a direct child of
`<main class="wrap">` before the results section and keeping `#q` sticky — pick one, don't do both.

### S9. MAJOR — First load pushes results below 10 "Recent changes" items

Evidence: `load()` unconditionally unhides `#changes` with the first 10 of 80 entries
(`app.js:1217-1220`), placed before the results (`index.html:51-54`). Every visit — including a
first visit from a search engine — starts with a changelog wall between the search box and the
first card. Summaries are long (e.g. the Framer entry), so this is multiple mobile screens.

Fix: collapse by default and show fewer; the nav already links `/changes/`:
```js
// app.js:1219: ch.slice(0, 10) -> ch.slice(0, 3)
// index.html:51-54 wrap list in <details>: <details><summary>Recent changes</summary><ul id="changes-list"></ul></details>
```
Or show the section only when `state.newChanges.length` (returning visitor with unseen changes) —
that data already exists (`app.js:1211`). Either is one small edit; do the `<details>` one if the
changelog is meant as a trust signal for first-timers.

### S10. MAJOR — No visible Español link; the ES page has no search

Evidence: homepage nav (`index.html:49`) has Images/LLM APIs/Video/Music/Recent cuts/Sponsor/Support
— no `/es/` link (only `hreflang` tags, invisible to humans). `site/es/index.html` (4,222 bytes)
contains zero `<input>` and no `app.js`: a Spanish speaker who lands there can only browse 6 category
links or jump to the English directory. Yet the search box itself understands Spanish
(`crear fotos` → 98) — that capability is undiscoverable from the ES page, and the placeholder
examples are the only hint on the EN page.

Fix: (1) add `<a href="/es/" hreflang="es" lang="es">Español</a> ·` to the nav in `index.html:49`.
(2) On `site/es/index.html`, add a search form that deep-links into the directory (depends on S7):
```html
<form action="/" method="get" role="search">
  <input name="q" type="search" placeholder="Buscar: quitar fondo, transcribir audio, crear fotos…"
         aria-label="Buscar servicios" style="width:100%;font-size:18px;padding:14px 18px;border:2px solid var(--p500);border-radius:16px">
</form>
```
(3) On the homepage, render the existing `EXAMPLES` (`app.js:658-659`) as tappable chips under the
controls on first load, not only in the empty state (`app.js:660-677`) — reuse `data-query` handling
which already exists (`app.js:1051-1057`). One container div in `index.html` after `.controls` +
populate in `bindControls` from `EXAMPLES`.

### S11. MINOR — Filter labels/semantics mismatches

Evidence: (a) Access filter: `api` means api∪both (362) but `app` means app-only (266, excluding
159 both) while `both` is separate (`app.js:508-510`); the JS rewrites the api label to
"API (incl. API + app)" (`app.js:968-971`) but "App / web only" stays ambiguous next to it.
(b) "Never expires" excludes 37 monthly/daily-reset services whose free tier also never ends
(`NEVER_RE`, `app.js:498`; measured noexpire → 305 = 290 never + 15 variants).
(c) "No card required" silently hides 296 unknown-card services — disclosed in the note
(`app.js:903-905`, good) but not in the label itself.

Fix: rename options in `index.html:39-44` to `Has API` / `App / web only (no API)` / `API + app`
and delete the label-rewrite at `app.js:968-971`; extend `NEVER_RE` to
`/\bnever\b|does not expire|do not expire|no expiry|permanent|monthly reset|daily reset/i` and
rename the toggle to "Never expires / resets" (`index.html:33`); rename nocard toggle to
"No card (confirmed)" (`index.html:32`).

### S12. MINOR — No sort control; default order is dataset order

Evidence: no sort UI anywhere; `state.cat`/`state.use` exist (`app.js:16-17`) but no control sets
them (dead state, respects the "no category buttons" rule at `app.js:3`). Default list = file order
with +6/+4 nudges (`app.js:492-493`): top 60 are all free-tier (good) but the order among them is
arbitrary to the user, and broad queries (`chat` 138, `codigo` 117) offer no way to re-order by
card/expiry/verification date. `verified_at` spans 2026-12-17…23 for all 628.

Fix (minimal, one select next to the filters in `index.html:45` + handler mirroring `#freefilter`):
```html
<select id="sortfilter" aria-label="Sort results">
  <option value="relevance">Sort: relevance</option>
  <option value="nocard">No card first</option>
  <option value="verified">Recently verified</option>
  <option value="name">Name A–Z</option>
</select>
```
```js
// state.sort = "relevance"; in searchServices after pool.sort(rank):
if (state.sort === "nocard") pool.sort((a,b) => (a.s.card_required===false?0:1) - (b.s.card_required===false?0:1) || b.score - a.score);
if (state.sort === "verified") pool.sort((a,b) => String(b.s.verified_at).localeCompare(String(a.s.verified_at)));
if (state.sort === "name") pool.sort((a,b) => a.s.name.localeCompare(b.s.name));
```
Also delete dead `cat`/`use` state or wire them — don't leave both.

### S13. MINOR — Comparator / Mi Stack feedback gaps

Evidence: compare tray "Compare side by side" is disabled at 1/4 with no hint why
(`app.js:754-758`); the 5th compare checkbox is disabled with explanation only in a `title`
tooltip (`app.js:608-613`) — invisible on touch; "Clear Mi Stack" destroys the list with no
confirm/undo (`app.js:1038-1043`); starring while viewing a shared stack adds to your own stack
but the view keeps showing the shared one, with no feedback (`app.js:1011-1015` + `activeStackIds`,
`app.js:149`). Comparator itself: 22 rows (`app.js:153-176`), for Groq vs OpenRouter 15 rows
"differs" — the ≠ highlight (`styles.css:136-138`) fires so often it stops signalling.

Fix: tray label becomes `Compare ${n}/4${n<2 ? " — pick 1 more" : ""}` (`app.js:755`);
stack-clear gets `if (!confirm("Clear Mi Stack? This cannot be undone.")) return;` before
`app.js:1039`; when `state.sharedStack` and a star is toggled, write
`"Saved to your Mi Stack (this shared view is unchanged)."` into `#stack-status`.
For ≠ noise: only mark differs on decision rows (Free tier, Card, Expires, Paid from, Commercial,
Trains, Ads, Watermark, Access) — add a `decision: true` flag to those `COMPARE_ROWS` entries and
gate `differs` on it in `compareRows` (`app.js:177-182`).

### S14. MINOR — Table view: mobile overflow risk + inconsistent name link

Evidence: `#tablewrap` has no overflow rule and the table has 9 columns (`index.html:60-63`);
compare table correctly uses `.compare-scroll{overflow-x:auto}` + `min-width:640px`
(`styles.css:134-135`) but the main table doesn't. Card title links to the internal service page
(`app.js:626`) while table name links straight to the external site (`app.js:646`) — same gesture,
different destination; table also has no star/compare/verified columns, so switching to table
loses Mi Stack actions.

Fix: CSS `#tablewrap{overflow-x:auto} #compare{min-width:900px}` and in `tableRowHtml`
(`app.js:646`) link the name to `servicePath(s)` like cards, keeping the external URL as the
"official source" — or add a final column with star/compare reusing `cardActionsHtml(s)`.

### S15. MINOR — Accessibility basics: contrast, touch targets, announcements, toggle state

Evidence:
- Light-theme contrast (computed from `styles.css:1` variables): `--g500` text (verified line,
  unknown-count, footer, 12–13px) = 3.83:1 on bg / 4.03:1 on card; good badge 3.49:1, warn badge
  3.11:1 (12px bold) — all below WCAG AA 4.5:1 for small text. Dark theme passes (6.87–8.49:1).
- Nav links `padding:6px 4px` (`styles.css:53`) ≈ 32px tall; `.icon-btn` 32×32 (`styles.css:125`) —
  below the 44px the rest of the UI already meets (`.controls`, `.btn`, `.star-btn`).
- Result count changes are not announced: `#results-title`/`#unknown-count` have no live region
  (`index.html:58-59`); only the rescued/showing note is `role=status` (`app.js:848-853`).
- `.toggle.active` style exists (`styles.css:42`) but JS never sets it — checked toggles look
  identical to unchecked except the small native checkbox. `#viewtoggle` has no `aria-pressed`
  (`index.html:45`, handler `app.js:988-992`).

Fix:
```css
/* styles.css:1 light variables */ --g500:hsl(222,12%,44%); --good:hsl(152,60%,28%); --warn:hsl(32,90%,32%);
/* -> 5.10:1, 5.29:1, 4.94:1 respectively */
.site-nav a{padding:10px 6px;display:inline-block;min-height:44px}
.icon-btn{min-width:44px;min-height:44px}
```
```js
// in render(): announce count once per render
let live = $("#results-live"); // add <p id="results-live" class="sr-only" role="status"></p> after #results-title
if (live) live.textContent = `${list.length} services${state.q ? ` for “${state.q}”` : ""}`;
// toggle active state: in the #nocard/#noexpire handlers and clearAll:
e.target.closest(".toggle").classList.toggle("active", e.target.checked);
// viewtoggle: aria-pressed="false" in HTML; handler sets e.target.setAttribute("aria-pressed", String(state.table));
```

### S16. MINOR — First paint: 681 KB dataset, blank grid, 60 heavy cards

Evidence: `site/data/services.json` = 681,362 bytes (155,007 gzipped), fetched only after
`app.js` (65,105 / 19,463 gz) runs (`app.js:1172-1176`); until then the grid is empty and meta says
"Loading dataset…" (`index.html:29`). Each render builds 60 cards = ~165 KB of HTML
(avg 2,822 chars/card, measured via `cardHtml`) with 60 Google favicon requests (lazy-loaded,
`app.js:625`), and every debounced keystroke / "Show more" re-renders all visible cards via
`innerHTML` (`app.js:932-936`). On a slow connection (the owner's own context) this is the
difference between usable and abandoned. Search compute itself is fine (~6.7 ms).

Fix (three independent one-liners):
```html
<!-- index.html <head>, after stylesheet --> <link rel="preload" href="data/services.json" as="fetch" crossorigin>
<!-- index.html inside #grid --> <p class="unknown-count">Loading 628 services…</p>  (replaced on first render)
```
```css
.card{content-visibility:auto;contain-intrinsic-size:auto 320px}
```
And consider `PAGE_SIZE` 60 → 30 (`app.js:7`): halves first-render DOM/favicons; "Show more"
already exists. State the trade-off in the commit (more taps to scan 259-result queries — which
S2/S5 shrink anyway).

---

## 2. Checked OK (verified, no action)

- Core task phrases work: `crear fotos` 98, `make music`/`crear musica` 19 (Suno/Udio top),
  `quitar fondo` 15, `transcribir audio` 36 (Deepgram top), `clonar voz` 8 (ElevenLabs top),
  `estudiar inglés`/`learn english` 2 (Duolingo/Memrise), `resumir PDF` 21, `crear logo` 39,
  `code for free` 74, `quiero crear imagenes gratis sin tarjeta` 29 with correct filters applied.
- Intent filters: `free`/`gratis` → exactly the 462 free-tier services; `sin tarjeta`/`no card` →
  exactly 294 confirmed no-card, with the hidden-unknown count disclosed in the UI note.
- AND→OR rescue works and is labelled (`gogle gemini` rescued, Gemini #1; note + clear button).
- Empty state offers example queries + clear-all (`app.js:658-677`); zero-result queries are
  reported in aggregate (`noteSearchZero`, `app.js:83-95`) — good instrumentation, keep.
- Filters compose correctly (nocard 294 / noexpire 305 / free yes 462 / no 166 / api 362 / app 266 /
  both 159 — all match dataset counts); typing during load is preserved; load failure has retry.
- Mi Stack/compare: localStorage guarded, share links (`?compare=`, `?stack=`) work, stale ids
  dropped, max-4 enforced, star/compare controls preserve scroll/focus on toggle
  (`refreshCardActions`), shared-stack save flow exists, change-since-last-visit badge exists.
- Cards: honest "unknown" badges instead of guesses, benchmark-may-not-be-free warning
  (`qualityBadge`), official-source + report-error links, favicon fallback removal, `esc()` on all
  dataset text, `safeUrl` http/https only.
- A11y foundations: `lang`, viewport, focus-visible outlines, aria-pressed on stack/presets/stars,
  labelled selects/toggles, decorative favicons `alt=""`, reduced-motion rule, dark-mode palette
  with passing contrast, 44px targets on main controls, search input 18px (no iOS zoom).
- Live site matches repo byte-for-byte for `/` and `/app.js` (checked 2026-12-24); CSP present.

## 3. Ideas NOT confirmed (labelled — no evidence gathered, do not treat as findings)

- Autocomplete / "did you mean" dropdown for brand names (would help S6 typos; untested demand).
- Numeric quota sorting ("most free tokens first") — `free_tier` is free text (avg 128 chars);
  feasibility depends on parsing work outside this audit.
- Category/use-case facet chips derived from current results (respects "no category buttons" if
  contextual; untested whether users want them vs better ranking S2–S5).
- Saved searches / alerts when a stacked service cuts its tier (changes feed exists; retention
  effect unknown at 67 visits).
- PWA/offline dataset caching; keyboard shortcut (`/` to focus search); Enter-to-first-result.
- Whether 60-card pages or the changes wall actually hurt conversion — needs analytics beyond the
  aggregate counts available here; S9/S16 are structural, not measured drop-off.

## Counts

Blocker 1 (S1) · Major 9 (S2–S10) · Minor 6 (S11–S16). Top fixes by impact/effort:
S1 negation filters, S3 free-first ranking, S2 llm/api synonyms, S5 stop indexing notes,
S7 URL state (+S10 ES search form on top of it).
