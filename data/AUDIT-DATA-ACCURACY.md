# Data-accuracy audit — FreeQuota (front 1)

Date: 2026-12-18. Scope: `data/services.json` (627 entries). No deploy was made.

## Headline result

The core free-tier limits in the sample were usually right, and every sampled
`regions` (12/12) and almost every sampled `benchmark` claim checked out.
The failures concentrate in three places:

1. **Classification**: one-time credits / trials / first-N-free offers marked
   `has_free_tier=true`, against the repo convention that only a real,
   recurring free tier counts.
2. **Stale or partial pricing**: one entry (WellSaid) was wrong in four
   fields at once; several `paid_from` values omit a cheaper published entry
   point.
3. **Missing fields**: `paid_from` / `expires` / `card_required` left `null`
   even where the cited official page publishes the value.

Entry-level rates in the sample of 80 (definitions below):

| Measure | Sample | Unweighted rate | Wilson 95% CI | Category-weighted estimate |
|---|---:|---:|---:|---:|
| ≥1 confirmed wrong field (A) | 9/80 | 11.3% | 6.0–20.0% | **9.2%** (~57 of 627) |
| A or incomplete/misleading (A+B) | 18/80 | 22.5% | 14.7–32.8% | **22.4%** (~140 of 627) |
| A, B, or missing-but-published (A+B+D) | 31/80 | 38.8% | 28.8–49.7% | **33.2%** (~208 of 627) |

CI caveats: the Wilson interval treats the 80 as a simple random sample. The
actual design is stratified with a minimum of 1 per category, which
oversamples small categories (e.g. `payments` and `sms` have 1 entry each in
the population and both were sampled, and both had an A error — that is why
the weighted A estimate, 9.2%, is below the unweighted 11.3%). The weighted
column reweights each category by its population share; no design-based
variance was computed, so treat the CI as approximate and probably slightly
narrow. "Unsupported by the cited source" (C) is **not** counted as wrong:
the claim may be true, it just is not proven by `source_url`. Field
denominators differ because `card_required`, `expires`, `paid_from`,
`free_models`, `benchmark` and `regions` are only filled for subsets.

## Method

- Stratified random sample, seed `20261218` (`random.Random(20261218)`):
  minimum 1 entry per category (59 categories), remaining 21 allocated
  proportionally to category size by largest remainder, total 80. Within a
  category the pool was sorted by `id` before sampling, so the sample is
  reproducible.
- Population at audit time: 627 entries, 465 `has_free_tier=true` /
  162 `false`. Sample field presence: `free_tier` 80, `has_free_tier` 80,
  `card_required` 45 (35 null), `expires` 61 (19 null), `paid_from` 60
  (20 null), `free_models` 7, `benchmark` 9, `regions` 12.
- Evidence: the bot's snapshot of official-page text (`data/snapshots.json`,
  fetched 2026-12-17/18, 626/627 coverage) was the primary text checked
  against each claim, with live re-fetches/searches of official pages on
  2026-12-18 for every ambiguous, excerpt-only or discrepant entry
  (including WeatherAPI, Gemini app, Perplexity, LANDR, Visily, Lensa, E2B,
  tl;dv, Chroma, Sentry, Snyk, Doppler, Penpot, WellSaid, AssemblyAI,
  Kling, and all 12 `regions_source_url` pages). This audit does **not**
  claim all 80 pages were independently live-fetched in full.
- Classification followed `CONTRIBUTING.md` / `site/data/schema.md`:
  `has_free_tier=true` only for a real recurring free tier (trial-only and
  one-time-credit-only are `false`); `card_required` only when an official
  page states it (`null` = not stated); `expires="never"` only for a
  standing free plan; `paid_from` = cheapest published paid entry point.

Taxonomy: **A** confirmed wrong (contradicted by the official source or by
the schema convention) · **B** incomplete/misleading (material qualifier or
cheaper entry point omitted, vague) · **C** unsupported by the cited
`source_url` as fetched (not proven false) · **D** missing (`null`) where
the official source publishes the value.

Sampled ids: agentgpt, ifttt-ai, gemini-app, perplexity-app, aiva, landr,
goose, qodo, weatherapi-com, mixo, visily, describely, course-hero,
wolfram-alpha, ramp, myfitnesspal, lensa-ai, topaz-photo, e2b, runpod,
cocounsel, clearscope, klaviyo, decktopus, plus-ai, grain, tldv, redfin,
resume-io, sitegpt, yandex-translate, heygen, lumen5, hyperwrite, writer,
mixpanel, auth0, pusher, gitlab-ci, storyblok, mongodb-atlas, tidb-cloud,
penpot-cloud, airtable, mailerlite, chroma-cloud, honeybadger, configcat,
web3forms, cloudflare-pages, northflank, black-forest-labs-flux, getimg-ai,
mistral-la-plateforme, tencent-tokenhub-hunyuan, upstage-solar-api,
opencage, sentry, stable-audio, new-relic, llamaparse, zoho-crm, paddle,
trigger-dev, calendly, zenrows, brave-search-api, linkup, doppler, snyk,
twilio, assemblyai, wellsaid-labs, uploadthing, codecov, lara-translate-api,
uptimerobot, higgsfield, kling-ai, make.

## Per-field counts

| Field | Present in sample | A wrong | B incomplete | C unsupported in cited source | D missing but published |
|---|---:|---:|---:|---:|---:|
| `free_tier` | 80 | 2 | 5 | 3 unverifiable core claims | — |
| `has_free_tier` | 80 | 4 | 0 | 0 | — |
| `card_required` | 45 | 1 | 1 | 14 `false` values with no explicit statement in the text reviewed | 2 |
| `expires` | 61 | 4 | 0 | 0 | 8 |
| `paid_from` | 60 | 2 | 3 | 7 | 11 |
| `free_models` | 7 | 0 | 0 | 2 | — |
| `benchmark` | 9 | 0 | 1 (rank) | 0 | — |
| `regions` | 12 | 0 | 0 | 0 | — |

Notes on the C column: `card_required=false` is frequently true in practice
but the schema only allows it when an official page states it; 14 sampled
`false` values (e.g. gemini-app, perplexity-app, wolfram-alpha,
myfitnesspal, resume-io, yandex-translate, airtable, calendly,
mongodb-atlas, make, penpot-cloud, lara-translate-api, uptimerobot,
cloudflare-pages) had no such statement in the snapshot/live text reviewed.
They are flagged for recheck, not counted as errors, and were not changed.
Several `free_tier` strings also contain secondary details (limits,
integrations, upload allowances) absent from the snapshot excerpt; those
were not counted unless the core claim itself was unverifiable.

## Confirmed errors (A), with evidence

1. **wellsaid-labs** — stale across four fields. Entry claimed a free trial
   with 3 download minutes/month, no card, paid $10/month billed annually
   ($19 monthly). The live official pricing page
   (https://wellsaid.io/pricing) now says every plan is custom-scoped, talk
   to sales for a quote, trials are demo-based with your own content, and
   explicitly that WellSaid doesn't offer a free plan. No $10/$19 plans and
   no 3-minute trial exist there. Fixed: `free_tier` rewritten,
   `card_required`/`expires`/`paid_from` set to `null`.
2. **twilio** — `has_free_tier=true` for a trial-only offer (100 SMS, 100
   WhatsApp, 75 voice minutes, 3,000 emails, 10,000 Video participant
   minutes, expires after 30 days; numbers confirmed in the official trial
   docs, https://www.twilio.com/docs/usage/trials). Trial-only must be
   `false`. Fixed concurrently by another front during this audit.
3. **assemblyai** — `has_free_tier=true` for one-time credits. Official
   billing docs (https://www.assemblyai.com/docs/billing-and-pricing): new
   accounts get $50 one-time free credits, no card, credits do not expire,
   API pauses at $0 balance until top-up. One-time-credit-only must be
   `false`. Fixed, and `free_models` now prefixed "Via $50 one-time
   credits:".
4. **e2b** — same pattern. Official billing docs
   (https://docs.e2b.dev/billing): Hobby $0/month with a **one-time** $100
   credit, 1-hour sessions, 10 concurrent sandboxes, Pro $150/month;
   workspace blocked once credits run out without a payment method. Fixed:
   `has_free_tier=false`, `expires` now describes the one-time credit.
5. **describely** — `has_free_tier=true` and `expires="never"` for "first 5
   products free, then $0.75/product" (numbers confirmed at
   https://describely.ai/pricing). A one-time allowance is not a recurring
   free tier. Fixed: `has_free_tier=false`,
   `expires="one-time: first 5 products only"`.
6. **clearscope** — entry said the trial length was "not stated there" with
   `expires=null`; the official pricing page
   (https://www.clearscope.io/pricing) says "14 day free trial" and
   $129/month Essentials. Fixed both fields.
7. **paddle** — `has_free_tier=false` with `expires="never"` and
   `paid_from=null`, while its own `free_tier` states 5% + 50¢ per Checkout
   transaction and no monthly/setup fee (confirmed at
   https://www.paddle.com/pricing). Fixed `paid_from`; `expires` was
   concurrently reworded by another front to "never (no monthly fee;
   per-transaction fee from the first sale)".
8. **higgsfield** — `expires` described paid subscription credits
   refreshing/not rolling over, which does not apply to the free $0 plan
   (no monthly credits, limited models, 1 generation at a time, watermark
   can appear, no commercial use — confirmed on the official blog). Fixed:
   `expires="never"`.
9. **redfin** — `paid_from` "1.5% listing fee (1% if also buying…)" is
   stale against Redfin's own "How You Save" footnote: 2% listing fee, then
   a check for the 1% difference after buying the next home within 365
   days, market minimums apply, 1% not in all markets. Some Redfin pages
   still show 1.5%, so official pages conflict; the entry now carries the
   2%-with-rebate wording. Its `source_url` is the homepage and proves
   neither figure (source-quality issue, left for a follow-up).

## Incomplete / misleading (B)

- **cocounsel**: said "demo/quote only"; the official page prominently
  offers "Request free trial". Fixed `free_tier`; trial length is
  unpublished, so `expires` stays `null`.
- **upstage-solar-api**: "No free tier" omits the free Playground chat with
  Solar Pro 4 (no API key) on the cited model page. Fixed wording; the
  Solar Mini 4.5 rates in `paid_from` are not on that page (C).
- **gitlab-ci**: `card_required=true` is defensible for GitLab-hosted
  runners (card/debit verification required on Free), but `free_tier`
  omitted that nuance and the signup page says "No credit card required".
  Fixed `free_tier` to state both; `expires="never"` filled; `paid_from`
  still `null` (paid price not captured from the source).
- **auth0**: free limits and Essentials $35/month exact, but the page's
  footnote "credit card verification required for custom domains" was
  omitted. Fixed `free_tier`.
- **tencent-tokenhub-hunyuan**: core claim verified (one-time package, 1M
  free tokens per language model, claimable until 2026-12-31, valid 1
  year, `has_free_tier=false` correct), but claiming freezes a USD 30
  account balance for Hunyuan language models (USD 10 for others) — a
  material omission, not fixed here because the exact current wording
  should be re-read from the official doc before editing.
- **runpod**: "start with as little as $10" / "$10 starting deposit" not
  found in the official billing docs (prepaid credits; prepaid cards should
  deposit at least $100 per transaction; crypto KYC; auto-pay card), and
  `card_required=false` is misleading for a paid-only prepaid service.
  Fixed by removing the unsupported $10 and setting `card_required=null`;
  no replacement minimum invented.
- **perplexity-app**: free tier exact (practically unlimited basic
  searches, 3 Pro Searches/day, 1 Research query/month), but `paid_from`
  omitted the cheaper published Education Pro $10/month (SheerID-verified)
  on the cited help page. Fixed `paid_from`.
- **kling-ai**: `paid_from` "$8.80/month" omits the $6.99/month
  first-subscription Standard price in the official table (Basic $0 free
  forever, no monthly credits; 660 credits/month on Standard). Fixed.
  The registration/login credit grants in `free_tier` were not on that
  source page (C, left as-is).
- **mongodb-atlas**: `paid_from` was vague ("Flex is the lowest-cost paid
  tier"); pricing page gives Flex $0.01/hour, up to $30/month. Fixed. The
  100 ops/sec and 500 connections in `free_tier` are not on the pricing
  source (C).
- **assemblyai benchmark**: AA-WER v2.2 2.51% confirmed, but "rank 7" looks
  stale — current board evidence puts it around #15. Not fixed: re-read the
  benchmark source before changing a dated rank.

## Missing but published (D) — filled

`paid_from`: trigger-dev (Hobby $10/month), pusher (Startup $49/month),
web3forms (Starter $49/year), opencage (X-Small $50/month), make (Core
$12/month), codecov (Team $5/user/month), snyk (Team $25/month), doppler
($8/month per additional user; Team $21/user/month), uploadthing (100GB
App $10/month), paddle (above). Still missing: gitlab-ci, mixpanel
(price not on the cited free-plan page).
`expires`: qodo and clearscope ("trial 14 days"), lumen5 / tidb-cloud /
uploadthing / trigger-dev / gitlab-ci ("never"), e2b (one-time credit).
`card_required`: configcat and trigger-dev (`false`; official pricing says
no card required). TiDB card stays `null`: default instances need no card,
but creating more / setting a spending limit does, so a bare boolean would
mislead. Goose `expires`/`paid_from` stay `null` (open-source, BYO
provider; "never" is for standing free plans).

Source-quality fixes: configcat `source_url` pointed to an alternatives
blog post — now https://configcat.com/pricing/ (values were already exact:
Forever Free 10 flags, 2 environments, 2 products, 5M config JSON
downloads/month, 20 GB traffic/month, unlimited seats; Pro $110/month
billed annually). sitegpt `source_url` was a CDN mirror
(https://b-cdn.sitegpt.ai/pricing) — now the canonical
https://sitegpt.ai/pricing (values verified: no free tier, 7-day trial,
card required, Starter $39/month billed yearly).

## Unsupported / unverifiable from `source_url` (C) — not proven wrong

- **landr**: pricing page fetches as a marketing shell; no prices or
  preview terms in the text. Entry claims (unlimited free mastering
  previews, $8.25/month billed yearly, single master $10) unverified.
- **visily**: pricing page text is garbled/font-encoded. Shutdown dates and
  former Starter limits unverified from the source as fetched.
- **lensa-ai**: homepage carries no free limits or prices; the
  1-photo/24h and $2.99/week claims are unverified from `source_url`.
- **course-hero**: `source_url` is a secondary legal page; secondary
  evidence consistently supports the Basic/Premier claims and the entry
  honestly says "reported", but the cited source does not prove them.
- **gemini-app**: free compute limits (refresh every 5 hours to a weekly
  cap, 32k context) verified live; `paid_from` $4.99 Google AI Plus,
  `card_required=false` and `free_models` "Auto / Gemini 4 Hydrogen" are
  not on the cited support page.
- **paid_from not on cited page**: new-relic ($0.40/GB, full users from
  $10), lara-translate-api (Pro $9.99/month; the $24.99/1M API rate is
  verified), zoho-crm (Standard $14/user/month; page showed INR pricing),
  cloudflare-pages ($20/month billed yearly; core limits verified),
  upstage-solar-api (Solar Mini rates), runpod ($10, removed), gemini-app.
- **mixo**: values verified via official compare pages (free forever, no
  card, Business $16/month billed yearly), but the cited help page alone
  does not prove the paid price.

## What checked out clean

`regions`: all 12 sampled claims verified against their
`regions_source_url` on 2026-12-18 — gemini-app (230+ countries; Hong Kong,
Macau, Venezuela listed; mainland China Workspace-only), perplexity-app
(2027 terms name Cuba, Iran, North Korea, Crimea/Donetsk/Luhansk),
wolfram-alpha, ramp (US-registered corporation/LLC/LP, US address, EIN),
mongodb-atlas (all AWS regions except some in China and US GovCloud),
airtable (Enterprise Scale residency US/Europe/Australia), 
black-forest-labs-flux, mistral-la-plateforme (Cuba, Iran, North Korea,
Syria, Crimea/Donetsk/Luhansk named), paddle (unsupported list incl. Cuba,
Iran, North Korea, Russia, Syria, Venezuela), twilio (US1/IE1/AU1),
assemblyai, make (export/embargo clause). Zero errors.

`benchmark`: 8/9 fully confirmed as dated — gemini-app Hydrogen AA Index v5
54.1, perplexity-app Sonar Pro GPQA Diamond 57.8% / HLE 6.6%, heygen 1150
Elo rank 9 read 2026-11-26 (board has since drifted to ~1146/rank 14; the
dated claim is fine), black-forest-labs-flux 1186±12 rank 8 / 1183±12
rank 9, mistral Large 4 AA Index 26, kling-ai AA 1117±14 rank 12 snapshot
2026-12-17 (LMArena 1507 rank 5 not directly checked), brave-search-api
OpenBenchmarks 98.7%/626 ms and 96.7%/540 ms dated 2 Dec 2026,
chroma-cloud Metarix recall@10 0.846, p50 4.4 ms, p95 5.7 ms dated
14 Dec 2026. Only assemblyai's rank is questionable (above).

Exact core data, examples: weatherapi-com (live: Free $0 forever, 100,000
calls/month, 3-day forecast; Starter $7/month), aiva, klaviyo, plus-ai,
resume-io, heygen, lumen5, writer (trial), storyblok, mailerlite,
northflank, black-forest-labs-flux, getimg-ai, chroma-cloud (writes
disabled 2026-12-07, reads 2026-12-22), sentry (live pricing exact),
doppler free limits, calendly, zenrows, linkup, codecov free limits,
uptimerobot, make free limits, tldv (Pro $18/seat/month billed annually
live), hyperwrite (Premium $16/month billed yearly), brave-search-api
($5 monthly credit per plan, card required to activate, credit does not
roll over), agentgpt and ifttt-ai (daily/monthly recurring allowances, so
`has_free_tier=true` is defensible despite "Trial" naming).

## Fixes applied to `data/services.json`

30 entries edited by this audit (plus twilio and paddle-`expires` fixed
concurrently by another front); `verified_at` set to 2026-12-18 on edited
entries. Nothing was invented: unsupported figures were removed or nulled,
not replaced with guesses.

wellsaid-labs (4 fields), assemblyai (`has_free_tier`, `free_models`
prefix), e2b (`has_free_tier`, `expires`), describely (`has_free_tier`,
`expires`), clearscope (`free_tier`, `expires`), qodo (`expires`),
cocounsel (`free_tier`), paddle (`paid_from`), higgsfield (`expires`),
redfin (`paid_from`), kling-ai (`paid_from`), configcat (`card_required`,
`source_url`), sitegpt (`source_url`), trigger-dev (`card_required`,
`expires`, `paid_from`), pusher / web3forms / opencage / make / codecov /
snyk / doppler (`paid_from`), lumen5 / tidb-cloud (`expires`), uploadthing
(`expires`, `paid_from`), mongodb-atlas / perplexity-app (`paid_from`),
gitlab-ci (`free_tier`, `expires`), auth0 / upstage-solar-api (`free_tier`),
runpod (`free_tier`, `card_required`, `paid_from`).

Validation after edits: `python3 scripts/validate.py` → 627 services,
0 errors, 30 warnings (pre-existing classes: null-field coverage, duplicate
gitlab pricing URL, free_models on `has_free_tier=false` entries, etc.).
Generated site/README files were not regenerated and nothing was deployed,
per instructions; they will drift from `services.json` until the next
build.

## Residual risks / recommended follow-ups

1. The classification error pattern (one-time/trial marked as free tier) is
   the highest-value sweep: in the full population only 3 entries had
   `has_free_tier=true` with trial-like `expires` (twilio, shopify-sidekick,
   akkio), but assemblyai/e2b/describely hid behind "credits"/"first N
   free" wording. Grep `free_tier` for "one-time", "credits for new",
   "first … free", "signup" with `has_free_tier=true` and reclassify.
2. `card_required=false` without an official statement is common (14/45
   present values in the sample had none in the text reviewed). Either
   find the statement, or null them per schema.
3. `paid_from` completeness: 11/80 sampled entries had it `null` despite a
   published price on the cited page; population null rate is 117/627.
   A bot pass extracting the cheapest paid tier from pricing snapshots
   would close most of this.
4. Entries whose `source_url` cannot prove the claim (landr, visily,
   lensa-ai, course-hero, redfin homepage) need a better source or a
   manual check; the bot snapshot alone will keep "verifying" them against
   a shell page.
5. Dated benchmark ranks drift (heygen, assemblyai): keep the read date in
   the text (already done) and re-read ranks on the weekly cycle.
