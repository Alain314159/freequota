# System improvements (frente 6, 2026-12-18)

All derived at build time by `scripts/system_improvements.py` (stdlib
only, no network). Nothing is hand-edited into `data/services.json` —
a stored score would rot; these inputs are already maintained.

Run: `python3 scripts/system_improvements.py build`
(or one of `confidence|staleness|queue|digest`; `--today`, `--limit`,
`--days` for tests/tuning). Tests:
`python3 scripts/test_system_improvements.py` (13 tests).
The daily workflow runs `build` after `gen_pages.py` and commits the
generated files with the bot commit.

## (a) Confidence score per entry — `site/data/confidence.json`, `site/confidence.html`

Score 0–100, always with its factor breakdown (never a magic number):

| Factor | Max | Rule |
|---|---|---|
| Completeness | 40 | Share of core fields present (`tagline, free_tier, card_required, expires, paid_from, notes, use_cases, access_type`). `null`/placeholder = missing; `false` is real information. Category-specific enrichment (benchmarks, regions…) is not scored — it doesn't apply to every entry. |
| Source | 30 | https `source_url` 20 + https `url` 5 + cross-checkable (`check_url`, or benchmark/regions with their source URL) 5. |
| Recency | 30 | `verified_at` age: ≤7d 30, ≤30d 26, ≤90d 20, ≤180d 12, ≤365d 6, older/missing/future 0. |

Tiers: high ≥90, medium ≥70, low <70. On 2026-12-18: 495 high /
132 medium / 0 low (everything was verified 2026-12-17/18; the medium
band is entries missing core fields such as `card_required`/`expires`/
`paid_from` — exactly the unknowns worth filling).

Shown subtly at `/confidence.html` (summary + 50 lowest, static HTML,
no JS). Card UI wiring was deliberately not done here — `site/app.js`
belongs to another front; when free, fetch `data/confidence.json` and
append `· confidence {score}` to the existing "Verified …" line.

## (b) Staleness tiers — `data/staleness-report.md`

`fresh` ≤30d, `aging` 31–90d, `stale` 91–180d, `critical` >180d,
`unknown` missing/malformed/future-dated. Report lists counts, the 50
oldest entries and any unknown dates. 2026-12-18: 627 fresh.

## (c) Auto re-verify queue — `data/reverify-queue.json`

Oldest `verified_at` first, low confidence breaks ties; each item
carries reasons (`staleness:…`, `low-confidence`, `pending-bot-flag`,
`missing:…`) and its `source_url`, so a bot/agent can work the list
top-down (`--limit`, default 50).

## (d) Diff relevance — shared function

`diff_relevance(old, new) -> 0..100` (+ `relevance_reasons`) in
`scripts/system_improvements.py`. No triage module existed to share
with, so this is the canonical one: **import it, don't re-implement
keyword heuristics.** Signals: free-tier keywords appearing/disappearing
(removal/limit language weighted highest), changed numbers (capped),
large page-length change. Identical = 0. Empty baseline excerpt = 40
("uncomparable, needs a look") — 25 of the 85 pending flags on
2026-12-18 have no `old_excerpt`, and keyword presence in the new page
alone must not masquerade as a measured change.

## (e) Weekly alert digest — `data/alert-digest.md`

Markdown summary ready to paste as a GitHub issue body: snapshot
(confidence/staleness/bot heartbeat), confirmed changes in the window
(`--days`, default 7; future-dated changes are flagged and excluded —
2 existed on 2026-12-18), pending flags ranked by diff relevance
(top 20, with reasons), and the top-10 re-verification queue.
Generation only: nothing is posted automatically.
