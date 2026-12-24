# FreeQuota — Data accuracy sample audit (2026-12-24)

Repo: `~/workspace/free-tier-directory` · Live: https://freequota.pages.dev · Data: `data/services.json` (628 entries)
Method skill: `fact-check` (claim-by-claim, live citable sources, never training data).
No data/code edited, nothing committed/deployed/posted. Official vendor pages only for verdicts
(curl of `url`/`source_url`, plus official-domain search snippets where curl was blocked/JS-only).

## Schema noted

Every entry has: `id, name, category, tagline, free_tier, card_required, expires, url, source_url,
verified_at, has_free_tier, access_type, paid_from, use_cases, specialty`.
Optional: `notes` (611), `decision_notes` (156), `free_models/regions/regions_source_url` (114),
`best_for` (113), `benchmark/benchmark_source_url/quality_tier` (112), `paid_models` (110),
`commercial_use_free` (103), `trains_on_data_free` (94), `ads_free_tier` (61),
`watermark_free` (51), `context_window` (41), `check_url` (18).
Nulls in population: `paid_from` null 105/628, `card_required` null 296/628, `expires` null 163/628.
Population: `has_free_tier` true 462 / false 166 (73.6% / 26.4%); 59 categories
(largest: llm-api 52, ai-coding 37, ai-productivity 30, ai-education 29).

## Sample (stratified, deterministic)

Seed 20261224. Proportional allocation by category size (largest-remainder) → 40 entries,
29 categories; within-category swaps to match population free/no-free split → **29 free / 11 no-free**
(72.5% / 27.5%, population 73.6% / 26.4%).

| # | id | category | has_free_tier |
|---|---|---|---|
|1|novita-ai|llm-api|true|
|2|venice-ai|llm-api|true|
|3|cloudflare-workers-ai|llm-api|true|
|4|zilliz-cloud|embeddings|true|
|5|linkup|search-api|true|
|6|turboscribe|speech|true|
|7|black-forest-labs-flux|image|false|
|8|replicate|image|false|
|9|neon|database|true|
|10|github-pages|hosting|true|
|11|hubspot-crm|other-dev|true|
|12|locationiq|maps|true|
|13|honeycomb|observability|true|
|14|firecrawl|scraping|true|
|15|daily|video|true|
|16|dyad|ai-coding|true|
|17|cursor|ai-coding|true|
|18|vast-ai|ai-infra|false|
|19|gemini-app|ai-app|true|
|20|kimi-app|ai-app|true|
|21|wordtune|ai-writing|true|
|22|kapwing|ai-video|true|
|23|klap|ai-video|false|
|24|adobe-podcast|ai-audio|true|
|25|storydoc|ai-presentations|false|
|26|dora-ai|ai-design|true|
|27|vistacreate|ai-design|true|
|28|nightcafe|ai-image-editing|true|
|29|headshotpro|ai-image-editing|false|
|30|predis-ai|ai-marketing|false|
|31|neuronwriter|ai-marketing|false|
|32|monday-ai|ai-productivity|true|
|33|motion|ai-productivity|false|
|34|crewai|ai-agents|true|
|35|customgpt|ai-support|false|
|36|newsapi-org|ai-data|true|
|37|litmaps|ai-education|true|
|38|chatpdf|ai-education|true|
|39|teal|ai-resume|true|
|40|xero|ai-finance|false|

Fields checked per entry: `has_free_tier`, `free_tier` limits, `paid_from`, `card_required`,
`expires`, `url`/`source_url` alive (HTTP status via curl; 403/429/000 = bot-blocked, not dead,
when official-domain search still indexes the page).

## Results / error rate

- **Correct: 30/40 (75.0%)**
- **Wrong-field: 5/40 (12.5%)** — 5 wrong fields total
- **Unverifiable (official evidence insufficient/blocked): 5/40 (12.5%)**
- Field-level: ~6 core fields × 40 = 240 field-checks; 5 wrong → **2.1% field error rate**.
  Extrapolated naively to 628 entries: ~79 entries with ≥1 wrong core field (95% Wilson CI for
  5/40 ≈ 5.5%–26.1%, i.e. roughly 35–164 entries). Small sample — treat as order of magnitude.
- URL aliveness: 35/40 `source_url` returned HTTP 200 by curl. Blocked, not dead:
  turboscribe (403/000, official pages indexed), gemini-app (429 Google sorry / 000),
  dora-ai (000, help.dora.run indexed), teal (403, official pages indexed).
  hubspot-crm `url` returned 200 with near-empty JS shell; `source_url` 200 with full text.
- `paid_from: null` in sample (incomplete, not counted wrong): zilliz-cloud, replicate,
  github-pages, daily, newsapi-org. Suggested fills in Corrections §B.

## Wrong-field verdicts (official evidence)

### 1. novita-ai — `source_url` (and `url`) do not support the claim
Entry claims rotating $0/token models + "$10 LLM API credit to both sides" referral, `expires: never`.
Cited page https://blogs.novita.ai/are-there-any-open-source-llm-api-keys-available/ is a guide to
**OpenRouter/Gemini** free keys: "For a first API call without entering a card, start with
OpenRouter Free … or Google AI Studio" — it never states Novita $0 models or a $10 referral.
Official support exists only on older/other Novita pages (Qwen3 post: "Qwen3-4B: free …
Thanks to the Referral Program, you'll receive $10 in free credits", Apr/Sep 2025), and Novita's
own CoBuddy post warns $0 pricing is "a current availability signal rather than a permanent
guarantee" — so `expires: never` is also unsupported for rotating $0 models.

### 2. cloudflare-workers-ai — `source_url` is the wrong product page
Numbers are right (see Correct notes), but `source_url` =
https://developers.cloudflare.com/realtime/realtimekit/ai/transcription (RealtimeKit transcription
docs). It happens to repeat the Neurons figures, but it is not the Workers AI pricing source.
Official pricing page https://developers.cloudflare.com/workers-ai/platform/pricing/ returns 200:
"Our free allocation allows anyone to use a total of 10,000 Neurons per day at no charge …
charged at $0.011 / 1,000 Neurons for any usage above the free allocation".

### 3. locationiq — `paid_from` wrong price/plan/unit
Entry: "$49/month (entry paid plans, e.g. Geocoding Lite 10,000 requests/day)".
Official https://www.locationiq.com/pricing: "Maps Lite $45 €49 R$100 ₹3,500 billed monthly …
10,000 map views /day, 15 requests/second". $49 is the EUR price read as USD; plan is Maps Lite,
unit is map views/day. Free tier (5,000 requests/day, 2 req/s) is correct.

### 4. vast-ai — `card_required: false` contradicted
Entry free_tier/paid_from are right ("no free trial currently; start with $5 credits"), but official
https://vast.ai/launch-your-gpu FAQ: "Do I need a credit card to try it? Yes - but you can start
with just $5 in credits to explore. We also accept crypto payments…" and "Is there a free trial?
Not currently." So `card_required` should be `true` (crypto is an alternative payment rail,
the vendor's own answer to the card question is Yes).

### 5. wordtune — `paid_from` is not the cheapest paid plan
Entry: "$6.99/month billed yearly". Official https://www.wordtune.com/pricing (→/plans):
"Advanced $6.99 $4.89 per month / billed annually … 30 Rewrites/day" and
"Unlimited $9.99 $6.99 per month / billed annually". $6.99 billed yearly is the **Unlimited**
tier; entry paid starts at Advanced **$4.89/month billed annually** (list $6.99).
Free Basic (10 rewrites/day, 3 summaries/month, unlimited spelling/grammar) is correct.

## Unverifiable (why)

- **chatpdf** — Official homepage confirms "free plan that lets you analyze 2 documents every day"
  and no-registration use (https://chatpdf.com, 200). The specific "20 messages/day, files up to
  120 pages or 10 MB" and Plus-price-varies claims were not found on any official page reached;
  no public pricing page exists to check. Core free claim plausible, details unverifiable.
- **dora-ai** — `url`/`source_url` https://www.dora.run curl-fails (000) from this VM.
  Official help.dora.run FAQ confirms only "Every Dora account has a base credit balance of
  120 credits". Starter visitors/banner/SSL and "$14/site/month billed yearly" appear only on
  third-party reviews in search — not counted as official evidence.
- **motion** — Current official pricing page (200) confirms no free tier, "Start your free trial",
  Pro AI "$19/seat/mo". Trial length (7 days) and `card_required: true` appear only in old
  official blog posts (2023–2025, "7-day trial with credit card details"); current pricing text
  states neither. Paid price matches; trial/card unverifiable as current.
- **gemini-app** — Official support page confirms compute limits "refreshes every 5 hours until
  you reach your weekly limit" and "Without an AI plan: 32k tokens" context
  (https://support.google.com/gemini/answer/16275805). `paid_from: $4.99/month Google AI Plus (US)`
  could not be confirmed on an official pricing page reached (curl 429); official community
  threads cite conflicting ~$5 / $7.99 figures. Free limits correct, paid price unverifiable.
- **kapwing** — Official pricing (200) confirms 10 credits, watermarked 720p, exports ≤4 min,
  30 export-min/month, 5 GB, projects 3 days, Pro $16 on annual toggle. "10 AI credits **for the
  life of the account**" (non-renewing) is not stated in the fetched official text — that
  sub-claim is unverifiable; everything else matches.

## Correct verdicts (evidence, abbreviated)

- **venice-ai** — venice.ai/pricing 200: Free "10 text prompts per day, 15 image prompts per day,
  API Access (pay with credits)"; "Pro $18/mo … 100 credits/month". Note: `expires: null` could be
  "daily reset"; `card_required: null` unconfirmed officially.
- **cloudflare-workers-ai** (numbers) — 10,000 Neurons/day free on Free+Paid, $0.011/1,000 above,
  daily reset; only `source_url` wrong (above).
- **zilliz-cloud** — zilliz.com/pricing 200: "Free $0 … 5 GB storage, 2.5M vCUs per month,
  Up to 5 collections". `paid_from: null` (Standard: Serverless from $0/mo, Dedicated from $126/mo).
- **linkup** — docs.linkup.so pricing 200: "$20 … top up eligible accounts back to $20 each month",
  standard $0.005, deep $0.05.
- **turboscribe** — curl 403, official turboscribe.ai pages: "3 Transcripts Daily … 30 Minute
  Uploads … Upload 1 file at a time … no payment or credit card required"; Unlimited
  "$10/month $120 billed yearly", "$20/month monthly".
- **black-forest-labs-flux** — bfl.ai/pricing 200: "Pay as you go. No subscriptions, no seat fees";
  "FLUX 3 Image Klein 768×768 $0.008/img". No free tier correct.
- **replicate** — replicate.com/pricing 200 pay-per-use; official Try-for-Free collection:
  "models … free for a limited number of runs. After you've hit the free use limit, you'll need to
  add billing". `has_free_tier: false` + limited-runs wording correct. `paid_from: null`.
- **neon** — neon.com/docs/introduction/plans 200: Free 100 projects, 100 CU-hours/project,
  up to 2 CU/8 GB, 1 GB/project (20 GB total), 5 GB transfer/project, 10 branches,
  Auth 60k MAU/project, Object Storage 5 GB/project; Launch "no minimum monthly fee".
- **github-pages** — docs.github.com 200: public repos on GitHub Free; "Published sites may be no
  larger than 1 GB … soft bandwidth limit of 100 GB per month … soft limit of 10 builds per hour".
  `paid_from: null`, `expires: null`.
- **hubspot-crm** — hubspot.com 200 + official pricing pages: free "up to two users, 1,000 contacts
  … no expiration date", "1,000 records across all other standard object types",
  "2,000 email sends per calendar month, with HubSpot branding", "10 dashboards",
  "Maximum of 1 personal meetings link"; "Starter is normally priced at $20/month per seat …
  Pay $7/mo per seat upfront annual … $10/month month-to-month" (new-customer offer).
- **honeycomb** — honeycomb.io/pricing 200: "Free … Up to 20M [events]/month, Metrics Data Points
  Up to 100M/month … free forever … 2 Triggers"; Pro "Starting at $150 per month" (50M events).
- **firecrawl** — firecrawl.dev/pricing 200: "Free Plan … No cost, no card … 1,000 credits/month
  $0 … 500 searches or 1,000 pages, 2 concurrent requests, 2,500 extra credits per $5";
  Hobby $16/mo billed yearly / $19 monthly, 15,000 credits. (Verified 2026-12-23, still current.)
- **daily** — daily.co/pricing/video-sdk 200: "10,000 free minutes every month … First 10,000
  minutes Free … Additional $0.0040"; audio-only $0.00099/participant-minute. `paid_from: null`
  (rates already in free_tier text).
- **dyad** — dyad.sh/plans 200: Free "No sign-up required, Bring your own API key", Pro $20/month;
  official dyad.sh docs/blog: "Basic Agent mode is available to all users at no cost, with a quota
  of 20 messages a day".
- **cursor** — grok.com/pricing + docs.grok.com/x-subscription/pricing 200: "Free $0 Limited,
  Plus $8/mo, Premium $30, Super $100, Ultra $200"; free = limited Grok Build agent/Chat,
  no third-party models/Cloud Agents. (Cursor→Grok Build rename is reflected correctly.)
- **kimi-app** — kimi.ai/resources/kimi-k3-pricing 200: Free $0, Plus "$15/month" annual-effective,
  "Monthly billing … USD 19, 39, 99, 199"; free: 1 concurrent agent task, 2 scheduled tasks,
  2 projects, 500MB project storage, Basic agent credits.
- **klap** — klap.app/pricing 200: Basic $14.50/mo billed yearly ($174), "$29 month to month";
  official klap.app llms/blog: "no free plan, but a free trial on 1 video with no credit card …
  preview and edit. Downloading and posting need a paid plan". `paid_from: $29/mo` is the monthly
  rate — correct but incomplete (yearly $14.50/mo is cheaper; see §B).
- **adobe-podcast** — podcast.adobe.com/en/plans 200 (JS-sparse) + official plans page in search:
  Free Enhance "30 minutes max duration (up to 500 MB), 1 hour max per day", Studio "Download
  projects up to 30 minutes, 2 projects per day"; Firefly Pro "$19.99/month".
- **storydoc** — storydoc.com/pricing 200: "Start 14-day free trial … No credit card required …
  full editor, templates, and 750 AI credits"; Starter "Was $33, $22 per seat monthly, billed
  annually".
- **vistacreate** — create.vista.com/plans 200: "Starter plan $0/mo for 1 seat … 100K templates,
  1M photos/videos/vectors, Brand Kit 1, Project Storage 10 GB"; "Pro $10/mo … annual subscription
  … $120 USD per year, billed upfront".
- **nightcafe** — creator.nightcafe.studio/pricing 200 + official help: "Every NightCafe user gets
  5 free credits each day that you login … another 3 credits every day for entering and voting in
  the daily challenge … 5-day streak reward (10 credits every 5 days)"; PRO AI Hobbyist
  "200 [credits] … $12.49". Zero-credit base models/ads wording not contradicted.
- **headshotpro** — headshotpro.com docs 200: "Basic $29, Professional $39, Executive $59 …
  no subscription … one-time payment"; Basic = 30 headshots. No free tier correct.
- **predis-ai** — predis.ai/pricing 200: "Every plan starts with 3 days free. We take a card to
  start the trial and charge it when day 3 ends"; Core "$19/month [billed yearly] $32 $230 Billed
  Yearly, 1,300 credits/month, 1 Brand, Publish to 10 channels"; "Payments after that are
  non-refundable". Matches entry ($32/mo or $230/yr).
- **neuronwriter** — neuronwriter.com/pricing 200: "7-day free trial on Gold plan terms ·
  No credit card required"; Bronze "$23/month or $230 billed yearly".
- **monday-ai** — monday.com/pricing 200: Free "up to 2 seats … Up to 3 boards … Up to 3 Docs …
  AI features Available from Basic", Basic "$9/seat/month billed annually"; official support:
  free account "limited: you start off with 200 items". No-card: "Start free, no credit card needed".
- **crewai** — crewai.com/pricing 200: "Basic Free … Visual editor and AI copilot, GitHub
  integration, 50 workflow executions/month"; "Enterprise Custom". No self-serve paid price correct.
- **customgpt** — customgpt.ai FAQ/pricing 200: "7-Day Free Trial … Is a credit card required? Yes
  … automatically charged"; Standard "$99/month, $89/month billed annually, 1,000 queries".
- **newsapi-org** — newsapi.org/pricing 200: "Developer $0 totally free … For development and
  testing … 100 requests per day … cannot be used in a staging or production environment".
  `paid_from: null` (Business $449/mo billed monthly on same page).
- **litmaps** — litmaps.com/pricing 200: Free "Monthly [alerts], Basic Search Up to 20 inputs,
  2 Litmaps, 100 articles per Map, None [collaboration]"; Pro "$10*/month, check discounts".
- **teal** — curl 403; official tealhq.com pages: free unlimited resumes/job tracking, 10 templates,
  "5 bullets, 2 summaries and 2 cover letters, one time", "no credit card";
  Teal+ "$13 every 7 days, $29 every 30 days, $79 every 90 days".
- **xero** — xero.com/us/pricing-plans 200: "Early Usually $27 … Growing Usually $59",
  "Get one month free", "30-day full access" (official pages). `card_required: false` not stated
  on fetched official text — noted, not counted wrong.

## Corrections ready to apply

### A. Wrong fields (apply as-is)

| id | field | old → new | source URL |
|---|---|---|---|
|novita-ai|source_url (and url)|`https://blogs.novita.ai/are-there-any-open-source-llm-api-keys-available/` → `https://blogs.novita.ai/qwen-3-now-available-on-novita-ai-claim-your-10-free-credits/` (supports free Qwen3-4B/1.7B + $10 referral; re-verify currency before applying — post is Apr/Sep 2025)|https://blogs.novita.ai/qwen-3-now-available-on-novita-ai-claim-your-10-free-credits/|
|novita-ai|expires|`never` → `null` (rotating $0 models; vendor warns $0 pricing is not a permanent guarantee)|https://blogs.novita.ai/cobuddy-on-novita-ai-coding-llm-api/|
|cloudflare-workers-ai|source_url|`https://developers.cloudflare.com/realtime/realtimekit/ai/transcription` → `https://developers.cloudflare.com/workers-ai/platform/pricing/`|https://developers.cloudflare.com/workers-ai/platform/pricing/|
|locationiq|paid_from|`$49/month (entry paid plans, e.g. Geocoding Lite 10,000 requests/day)` → `$45/month billed monthly (Maps Lite, 10,000 map views/day; €49)`|https://www.locationiq.com/pricing|
|vast-ai|card_required|`false` → `true`|https://vast.ai/launch-your-gpu|
|wordtune|paid_from|`$6.99/month billed yearly` → `$4.89/month billed annually (Advanced, list $6.99; Unlimited $6.99/month billed annually)`|https://www.wordtune.com/pricing|

### B. Incomplete fields (optional fills, official evidence above)

| id | field | old → new | source URL |
|---|---|---|---|
|newsapi-org|paid_from|`null` → `Business $449/month billed monthly (yearly billing 20% discount)`|https://newsapi.org/pricing|
|zilliz-cloud|paid_from|`null` → `Standard from $0/month Serverless / $126/month Dedicated`|https://zilliz.com/pricing|
|daily|paid_from|`null` → `$0.004/participant-minute video+audio, $0.00099 audio-only after first 10,000 min/month`|https://www.daily.co/pricing/video-sdk/|
|klap|paid_from|`$29/mo` → `$14.50/mo billed yearly ($174/year, Basic 100 clips/mo) or $29 month-to-month`|https://klap.app/pricing|
|venice-ai|expires|`null` → `daily reset`|https://venice.ai/pricing|

### C. Needs human/live-browser re-check (do not auto-apply)
chatpdf free details (20 msgs/day, 120 pages/10 MB), dora-ai Starter/paid terms,
motion trial length + card, gemini-app AI Plus US price, kapwing lifetime-credits wording,
xero card_required, novita-ai current $0 model list + referral currency.

## Notes for integration

- Dominant error pattern is not invented limits: 30/40 fully correct, limits/prices generally
  exact. Errors found: wrong source page (2), EUR-as-USD price (1), card flag vs vendor FAQ (1),
  paid_from naming a higher tier than entry (1). Recommend a lint: `source_url` domain/path must
  match product; `paid_from` must be the cheapest paid tier; `card_required` checked against FAQ.
- `paid_from: null` (105/628 population) and `card_required: null` (296/628) are the biggest
  completeness gaps, larger than the wrong-field rate.
