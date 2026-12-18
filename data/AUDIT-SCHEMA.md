# Schema / validation audit — data/services.json (627 entries)

Date: 2026-12-18. Scope: field consistency, enums
(`category`/`access_type`/`specialty`/`quality_tier`/`use_cases`),
null semantics, duplicates/near-duplicates, dead services,
`verified_at` distribution, and `scripts/validate.py` gaps.
Counts below are post-fix (fixes listed at the end); the only count
that moved is `has_free_tier` 465→464 true / 162→163 false.
Method: full-dataset counts (not a sample), cross-field
contradiction scans, normalised-name/URL duplicate scans, and
own-text dead-service keyword scans. No live re-verification of
limits was done here — that is the data-accuracy front's job.

Headline: the dataset is structurally clean (0 type errors, 0 empty
strings, 0 duplicate ids/names, perfect source pairing) but the
schema was under-enforced: `category` and `use_cases` were open
vocabularies, cross-field contradictions passed silently (4 found),
and null vs missing — which mean different things — were reported
as one number. `validate.py` now enforces the closed enums and the
contradictions as errors, and surfaces drift as aggregated
warnings: **0 errors, 30 warnings** (was 0 errors, 19 warnings,
with the 4 contradictions invisible).

## Field consistency

31 known fields, 85 distinct key-sets, 121 distinct field orders
(harmless for JSON consumers, noisy for diffs). No unknown fields,
no empty/whitespace-padded strings, no placeholder strings, all
types correct. Value / explicit-null / missing per field:

| field | value | explicit null | missing |
|---|---:|---:|---:|
| id, name, category, tagline, free_tier, url, source_url, verified_at, has_free_tier, access_type, use_cases, specialty | 627 | 0 | 0 |
| card_required | 332 | 295 | 0 |
| expires | 456 | 171 | 0 |
| paid_from | 510 | 117 | 0 |
| notes | 610 | 0 | 17 |
| decision_notes | 156 | 0 | 471 |
| regions / regions_source_url | 113 | 0 | 514 |
| benchmark / benchmark_source_url / best_for / quality_tier | 112 | 0 | 515 |
| paid_models | 110 | 0 | 517 |
| free_models | 107 | 7 | 513 |
| commercial_use_free | 54 | 49 | 524 |
| trains_on_data_free | 60 | 34 | 533 |
| ads_free_tier | 53 | 8 | 566 |
| watermark_free | 34 | 17 | 576 |
| context_window | 41 | 0 | 586 |
| check_url | 18 | 0 | 609 |

Text lengths are sane: tagline 14–95 chars, free_tier 12–399,
notes 23–675. `url == source_url` on 474/627; host differs on
62/627 (usually docs vs pricing — legitimate, now a counted
warning). 8 `url`s carry a query string, 1 a fragment; tracking
parameters and uppercase hosts found and fixed (below).

## Enums

- `access_type`: app 265, api 203, both 159. Consistent with
  category (llm-api 50 api + 2 both; ai-app 24 app + 1 both).
  Plausible anomalies: `kagi-search` is `app` inside `search-api`,
  `github-pages` is `app` inside `hosting`.
- `specialty`: specialist 543, generalist 84. Generalist exists
  only in llm-api (52/52 — the whole category), ai-app (22/25; the
  3 specialists are companion apps), image (5), speech (3),
  ai-image-editing (2). The field is therefore almost redundant
  with `category`; either define it independently of category or
  deprecate it. Not changed here.
- `quality_tier`: present on 112/627 (17.9%) — frontier 13,
  strong 52, good 37, basic 10 — across only 14/59 categories
  (llm-api 30, ai-app 18, ai-coding 13, speech 9, ai-video 8,
  search-api 7, …). `quality_tier`, `benchmark` and `best_for`
  are perfectly co-present (112/112/112): this is one enrichment
  cohort, not organic coverage, so "no quality_tier" means
  "not enriched", not "low quality". 28/112 rated entries have
  `has_free_tier=false`, i.e. the tier describes a paid flagship
  (the site badge already says so). 111/112 benchmarks contain a
  year; `algolia` does not (now a warning).
- `category`: **59 distinct values**, top llm-api 52, ai-coding
  37, ai-productivity 30; 16 categories have ≤3 entries and 3 are
  singletons (`monitoring`=Sentry, `payments`=Paddle, `sms`=Twilio).
  Near-duplicate pairs that free invention produced: `image` (22)
  vs `ai-image-editing` (25), `video` (15) vs `ai-video` (23),
  `speech` (19) vs `ai-audio` (19) vs `music-audio` (5),
  `translation` (2) vs `ai-translation` (5), `design` (2) vs
  `ai-design` (26), `monitoring`/`observability`/`error-tracking`/
  `uptime` (1/6/3/3), `docs` (2 — Airtable/Baserow, really
  databases), `chat` (2 — Ably/Pusher, really realtime infra),
  plus the `other-dev` catch-all (7). Merging categories changes
  generated hub pages, so it is a deliberate migration, not done
  here; instead the vocabulary is now closed in the validator.
- `use_cases`: **43 distinct values**, 1–5 per entry (282×1,
  202×2, 81×3, 60×4, 2×5). Category→use_case alignment is perfect
  where checkable (every hosting entry has `hosting`, etc.).
  Also now a closed enum in the validator.

## Null semantics

Two different meanings were conflated in one "null/missing" count:

- Required-but-nullable (`card_required` 295 null = 47%,
  `expires` 171, `paid_from` 117): always present, null =
  "checked, not stated officially". `card_required` null splits
  202 has-free / 93 no-free; only 39 entries state a card is
  required, 293 state it is not.
- Optional fields: mostly *missing* (= not checked / not
  applicable), with a small explicit-null cohort (= checked, not
  stated): `commercial_use_free` 49 null vs 524 missing,
  `trains_on_data_free` 34 vs 533, `watermark_free` 17 vs 576,
  `ads_free_tier` 8 vs 566. `free_models: null` on exactly 7
  entries, all `has_free_tier=false` — it means "no free models",
  which is information a missing field would not carry. Keep the
  distinction; it is now documented in CONTRIBUTING.md and the
  validator reports explicit-null and missing separately.
  Consumers treat both the same, which is fine for rendering and
  wrong for coverage accounting — use the split counts.

`expires` is the weakest vocabulary: 107 distinct non-null values,
only 351/456 canonical (`never` 284, `monthly reset` 17,
`daily reset` 5, `trial N days` 45); 105 are free text
("Credits reset on the 1st…", "$25 credit, 90 days…"). The free
text carries real terms, so it is a counted warning, not an
error — but any consumer parsing `expires` must treat it as
display text, not an enum. `paid_from` is similar display text
(497/510 mention a price or pay-as-you-go).

## Duplicates / near-duplicates

- Duplicate ids: 0. Duplicate normalised names
  (case/punctuation/accent-insensitive): 0. Duplicate taglines:
  1 pair (`durable`/`mixo`, same generic tagline, different
  services). Duplicate `free_tier`: `"No free tier"` ×15,
  intentional.
- Duplicate `url`/`source_url`: exactly 1 pair —
  `gitlab-ci`/`gitlab-duo` share the GitLab pricing page.
  Legitimate (two products, one page); now a warning so the next
  shared URL is a decision, not an accident.
- Near-name pairs (similarity ≥0.82) are all genuinely distinct
  services: Cloudflare Workers vs Workers AI, Prezi vs Rezi,
  Flagsmith vs LangSmith, fal.ai vs Alai, AssemblyAI vs Sembly AI,
  Amp vs Ramp, OpenAI Codex vs OpenCode, Uizard vs Vizard,
  Axiom vs Axiom.ai, Cloudflare R2 vs D1. No merges warranted.
  611 distinct `url` hosts; the most-shared is
  developers.cloudflare.com (5 distinct products).

## Dead services

Correctly marked `has_free_tier=false`: PlayHT (shut 2025-12-31),
Tome, Visily, Relay, Mem (shuts 2027-01-15), GitHub Models
(retired 2026-07-30), Chroma Cloud (ends 2026-12-22),
Sourcegraph Cody, Tabnine, Obviously AI, Drift, Copy.ai, and
~150 other trial/paid-only entries.

The schema has **no status/availability field**, so "free but
dead / closed to new users / winding down" can only live in
prose. Own-text scan flags 18 entries with `has_free_tier=true`
mentioning shutdown/discontinuation/closed sign-ups; triaged:

- Real risk, needs human re-verification: `dora-ai` (reported
  shut 2026-05-01, domain does not resolve, officially
  unverified — re-checked 2026-12-18 and deliberately left
  unchanged pending official evidence), `copymonkey`
  (discontinued, folded into Jinnify, "no standing free plan"
  yet `has_free_tier=true`), `flowise` (vendor EOL 2026-08-31,
  cloud pricing still shown), `helicone` and `cline` (free tier
  exists but new sign-ups closed — unavailable to a new reader).
- Winding down with a future date, correctly still true:
  `inception-labs-mercury` (through 2026-12-28), `deno-deploy`
  (~Apr 2027).
- False positives (predecessor/successor/paid-plan mentions):
  storyblok, zapier, alwaysdata, continue, amp, roomote,
  google-jules, v0-by-vercel, duolingo, rows, shopify-sidekick.

Recommendation (not implemented, needs consumer changes): add a
`status` enum (`active` / `closed-to-new` / `winding-down` /
`dead`) so availability stops being prose-only. Until then the
validator emits the 18-id list as one aggregated warning.

21 entries have `free_models` while `has_free_tier=false`
(cerebras, mistral-la-plateforme, together-ai, fireworks-ai,
replicate, …): models reachable via trial/one-time credits.
Wording should say so; now an aggregated warning. Conversely 4
no-free entries describe one-time credits in positive wording
without saying "no free tier" (tencent-tokenhub-hunyuan,
volcengine-ark-doubao, scaleway-generative-apis, letsenhance) —
correct flag, confusing text.

## verified_at distribution

571 entries on 2026-12-17, 56 on 2026-12-18, none older, none in
the future. Stale (>90d): 0. That is a bulk-import cliff, not 627
independent deep checks: the whole dataset will cross any
staleness threshold on the same day. The validator now reports
oldest date + >90/>180/>365 buckets every run, treats
`verified_at` more than 1 day in the future as an error (1 day =
timezone warning), and the re-verification queue should stagger
dates rather than re-stamp everything at once.

## validate.py — gaps found and closed

Was: required fields, id slug+duplicates, anti-SSRF URLs,
access/specialty/quality enums, basic types, date format,
narrow placeholder list, pairing as warning, future date as
warning, conflated null/missing counts.

Now errors (break consumers / contradict schema definitions):
closed `category` (59) and `use_cases` (43) enums; strict slugs
(no leading/trailing/double hyphens); duplicate normalised
names; duplicate keys inside a JSON object (previously
`json.loads` silently kept the last); empty dataset;
benchmark/regions source pairing both directions;
cross-field contradictions — `has_free_tier=true` with
trial-only `expires`, `has_free_tier=false` with
`expires="never"`, `free_tier` starting "No free tier." with
`has_free_tier=true`; `verified_at` >1 day future; broader
placeholders ("not stated", "-", "—", "?"); leading/trailing
whitespace in string fields.

Now warnings (drift / review queues, aggregated where a list
would flood): explicit-null vs missing split per field;
duplicate url/source_url pairs; singleton categories;
non-canonical `expires` count; url/source host mismatch count;
`free_models` without free tier; dead-service-risk id list;
stale `verified_at` buckets + oldest; tracking parameters
(`utm_*`, `ref`, `affiliate`) and non-lowercase hosts;
fragments in `source_url`/`check_url` (never sent to the
server, so the bot hashes the whole page); benchmark without a
year; quality_tier/benchmark unpaired; tagline >120 /
free_tier >500 chars; >6 use_cases; passed ISO date in
`expires` while `has_free_tier=true`.

14 unit tests in `scripts/test_validate.py` cover the new
checks. CONTRIBUTING.md synced (closed enums, null-vs-missing,
pairing is an error).

## Safe data fixes applied (evidence inside the entry itself)

1. `twilio`: `has_free_tier` true→false. Own notes: "TRIAL, not
   a free tier"; tagline "(trial only)"; `expires: trial 30 days`.
   CONTRIBUTING: trial-only is false.
2. `shopify-sidekick`: `expires` "trial 3 days" → "never (3-day
   trial of full plans)". Own free_tier: free Agentic $0 plan
   stands; the trial is of full plans.
3. `paddle`: `expires` "never" → "never (no monthly fee;
   per-transaction fee from the first sale)" — `has_free_tier`
   is false because of the per-sale fee, so bare "never"
   contradicted it.
4. `playht`: `expires` "never" → "shut down 2025-12-31" (own
   free_tier/notes).
5. `picwish`: stripped `?utm_source=aitrustlist.com` from
   `url` and `source_url`.
6. `otter-ai`, `fireflies-ai`: stripped `utm_*` cross-link
   parameters from `benchmark_source_url` (same article).
7. `midjourney`, `playground-ai`: lowercased `source_url` host
   (`docs.Midjourney.com`, `Playground.com`; DNS is
   case-insensitive, path untouched).

Not fixed, deliberately: `dora-ai` (officially unverified
closure, already re-checked 2026-12-18), `copymonkey`,
`flowise`, `helicone`, `cline` (availability semantics need the
proposed `status` field or a human decision), category merges,
and the 105 free-text `expires` values (real terms, display
text). No deploy; generated site/README copies were not rebuilt
in this front.
