# Contributing

Free tiers change constantly — that's the whole point of this project.
Corrections and additions are very welcome.

## The one rule

**No official source, no merge.** Every limit, card requirement and
expiry must be provable from the service's own pricing/docs page
(`source_url`). Secondary blogs, aggregators and AI summaries don't
count as proof; they're a hint to go check the official page. If the
official page doesn't state something, record that honestly (`null` /
omit the field) instead of guessing — an honest "not stated" is data,
a guessed value is a bug.

## Report a changed or missing free tier

Open an issue with the **Free tier change** template, or send a PR
editing `data/services.json` (a JSON list of service objects).

## Schema

Required fields (every entry, no exceptions):

| Field | Type | Meaning / convention |
|---|---|---|
| `id` | string | Unique slug, `^[a-z0-9-]+$` (e.g. `google-gemini-api`). Never reuse or rename an id; snapshots and URLs key off it. |
| `name` | string | Display name as the service calls itself. |
| `category` | enum | Closed set enforced by `scripts/validate.py` (`CATEGORIES`, 59 values). Reuse an existing category (`llm-api`, `hosting`, `ai-image-editing`, …) instead of inventing a near-duplicate; a genuinely new category is added to `CATEGORIES` in the same PR. |
| `tagline` | string | One line: what the service is. |
| `free_tier` | string | The concrete limit with numbers ("50 credits/month"), not "generous free tier". For no-free-tier entries, say so and what exists instead (trial, one-time credits, cut). |
| `card_required` | `true` \| `false` \| `null` | Only `true`/`false` when an official page states it. `null` = not stated officially. Never infer from "it asked me at signup" alone without a citable page. |
| `expires` | string \| `null` | How the free offer ends: `"never"` only when the official page presents a standing free plan; otherwise the real terms (`"12 months"`, `"$5 credit, 30 days"`, `"trial 14 days"`). `null` = not stated. |
| `url` | string | https link to the service / pricing page. |
| `source_url` | string | https link to the **official** page proving the limit. This is what the daily bot fetches; prefer a stable pricing/docs URL over a marketing homepage. |
| `verified_at` | string | `YYYY-MM-DD`, the date a human last checked `source_url`. Update it whenever you re-verify, even if nothing changed. |
| `has_free_tier` | boolean | `true` only for a real, recurring free tier. Trial-only, one-time-credit-only and cut offers are `false` — those entries stay in the dataset (marked 🚫 in the README) so the absence is documented. |
| `access_type` | enum | `api`, `app`, or `both`. |
| `paid_from` | string \| `null` | Cheapest way to pay, as stated officially (`"$20/month"`, `"pay-as-you-go per token"`). `null` = not published / not checked. No placeholder strings. |
| `use_cases` | list of slugs | Non-empty, no duplicates (e.g. `["chat", "code"]`). Closed set enforced by `scripts/validate.py` (`USE_CASES`, 43 values: `agents`, `automation`, `career`, `chat`, `code`, `data`, `design`, `ecommerce`, `finance`, `health`, `images`, `legal`, `marketing`, `meetings`, `music`, `presentations`, `productivity`, `real-estate`, `research`, `study`, `support`, `translate`, `video`, `voice`, `write`, …); a genuinely new value is added to `USE_CASES` in the same PR. Every entry needs at least one, including dev-infra. |
| `specialty` | enum | `generalist` or `specialist`. |

Optional fields (include when an official source states them; omit
rather than filling with `"None"`, `"unknown"` or similar placeholders
— the validator rejects those). Null vs missing is a real distinction
in this dataset: explicit `null` means "checked, not stated
officially" (e.g. the four boolean fields, `free_models: null` = no
free models), while a missing field means "not checked / not
applicable". Both render the same; the validator reports the counts
split so neither grows unnoticed. `benchmark`/`regions` must always
come with their `*_source_url` (and vice versa) — that pairing is a
validator error, not a warning. See `data/AUDIT-SCHEMA.md`.

| Field | Type | Meaning |
|---|---|---|
| `notes` | string | Caveats a user must know (region locks, non-commercial only, …). |
| `decision_notes` | string | Why pick / avoid this one versus alternatives. |
| `free_models` | string | Models actually included in the free tier. |
| `paid_models` | string | Models that require paying. |
| `context_window` | string | e.g. `"1M tokens"`. |
| `quality_tier` | enum | `frontier`, `strong`, `good`, or `basic`. Omit if unrated. |
| `best_for` | string | The job this free tier is best at. |
| `benchmark` | string | Benchmark result with date/context, not a bare score. |
| `check_url` | string | Optional secondary **official** page (docs, changelog, status page, official GitHub releases) the bot hashes only when `source_url` cannot be fetched (bot wall / JS shell). It is a change signal, never proof of a limit — `source_url` still proves the free tier. Coverage counts it separately as "secondary". |
| `benchmark_source_url` | string | https source for `benchmark`. |
| `regions` | string | Where the free tier is available / excluded. |
| `regions_source_url` | string | https source for `regions`. |
| `trains_on_data_free` | `true` \| `false` \| `null` | Whether free-tier content may train models. |
| `ads_free_tier` | `true` \| `false` \| `null` | Whether the free tier shows ads. |
| `commercial_use_free` | `true` \| `false` \| `null` | Whether free-tier output may be used commercially. |
| `watermark_free` | `true` \| `false` \| `null` | Whether free-tier output is watermark-free. |

Example entry:

```json
{
  "id": "example-api",
  "name": "Example API",
  "category": "llm-api",
  "tagline": "Example models with a free developer tier",
  "free_tier": "1,000 requests/day, 10 RPM on the free plan",
  "card_required": false,
  "expires": "never",
  "url": "https://example.com/pricing",
  "source_url": "https://example.com/pricing",
  "verified_at": "2026-12-17",
  "has_free_tier": true,
  "access_type": "api",
  "paid_from": "$10/month",
  "use_cases": ["chat", "code"],
  "specialty": "generalist",
  "free_models": "example-small within rate limits"
}
```

## Validate and rebuild before opening a PR

```bash
python3 scripts/validate.py        # schema check; must exit 0
python3 scripts/build_readme.py    # regenerates README.md + site/data copies
python3 scripts/gen_pages.py       # regenerates site/ pages + sitemap
```

`README.md` and everything under `site/` are generated — never edit
them by hand; edit `data/services.json` and rebuild. The validator
prints warnings with null/missing counts per field: those are expected
(null = not stated officially), but don't let a count grow because you
skipped checking a field.

## How the daily bot works

`scripts/check.py` fetches every `source_url` daily (12 at a time,
20s timeout, one retry), hashes the visible text and compares it with
`data/snapshots.json`. When a page changes, it flags the service in
`data/pending-flags.json` (unreviewed, unpublished) with the old/new
text excerpts and a diff snippet, for human re-verification; only
curated entries in `data/changes.json` are published. A flag means
"the page changed", not "the limit changed"; the bot never edits
limits by itself. Shell/captcha pages (under 200 chars of text, or
challenge markers) count as failed fetches and never replace a good
snapshot, and the run fails if more than 15% of checkable fetches
fail (`FREE_TIER_FAIL_THRESHOLD` overrides).

If the primary `source_url` fails and the entry has a `check_url`
(secondary official page), the bot hashes that instead and records
the snapshot as `check_kind: "secondary"` — a weaker signal, reported
separately in `data/bot-status.json`
(`coverage_primary + coverage_secondary = coverage_total`) and in the
README. Entries with neither check working have no automated check:
they are listed as `uncovered_ids` in `data/bot-status.json` and
queued weekly in the `coverage-review` GitHub issue for manual
review.

Useful chunked runs while developing:

```bash
python3 scripts/check.py --limit 5                  # first 5 services
python3 scripts/check.py --only groq,cerebras       # specific ids
python3 scripts/check.py --baseline --limit 50      # store snapshots, flag nothing
```

The GitHub Actions workflow (`.github/workflows/weekly-check.yml`)
runs validate → check → build README → generate pages daily and
commits the result; any step failing fails the run loudly.
