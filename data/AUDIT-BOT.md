# Bot correctness audit — FreeQuota (2026-12-18)

Scope read in full: `scripts/check.py`, `scripts/validate.py`,
`.github/workflows/weekly-check.yml`, `data/bot-status.json`,
`data/uncheckable.json`, head of `data/pending-flags.json`,
`data/BOT-FALLOS.md`, `data/bot-audit-1-2.md`, `data/PIZARRA-BOT.md`,
`data/PIZARRA-COBERTURA.md`.

Claim note: `data/PIZARRA-SISTEMA.md` does not exist in the repo. The
nearest board, `data/PIZARRA-BOT.md`, already has front 2
(hash/diff logic) checked off from the earlier audit; this report is a
fresh correctness pass over the current bot, not a re-claim.

Execution note: this audit was done read-only. No check run, no unit
tests, no code changes, no commit/push were performed in this pass
(execution in the repo was blocked pending explicit go-ahead). The
simulations below are analytical traces through the current code plus
evidence already present in `pending-flags.json` / `bot-status.json`.
Safe fixes and the tests that must accompany them are specified at the
end, ready to implement once execution is approved. No deploy, no
spending.

## Verdict

The bot is good at "some official page text changed" and weak at
"the free-tier limit changed". Its headline coverage number
(626/627) measures "a snapshot hash exists", not "checked
successfully today", and its flag queue is already drowning in
dynamic-page noise: on 2026-12-18 it flagged 90 of 611 successful
fetches (14.7%) and the pending queue stands at 98. At that rate the
queue, not the fetch, is the failure point — real limit changes will
sit unreviewed behind review-count increments.

## Coverage claim accuracy (626/627)

`coverage_counts()` counts an entry as covered iff a snapshot hash
exists, however old. Reconciling `bot-status.json` (2026-12-18):

| Measure | Count | % of 627 |
|---|---|---|
| Snapshot exists (headline "coverage") | 626 (609 primary + 17 secondary) | 99.8% |
| Fetched successfully today | 611 (594 primary + 17 secondary) | 97.4% |
| Fetched successfully today via primary pricing page | 594 | 94.7% |
| Unchanged vs snapshot (`ok`) | 521 | 83.1% |
| Changed, pending human review | 90 | 14.4% |
| Failed today | 16 (15 of them still counted "covered" via old snapshot) | 2.6% |
| No snapshot at all | 1 (`turboscribe`, also the sole `uncheckable`) | 0.2% |

So 626/627 is arithmetically consistent (609+17=626, split checks in
the workflow pass) but semantically inflated:

1. 15 entries failed today yet count as covered because an old
   snapshot exists. There is no freshness expiry: an entry can fail
   for months and stay "covered" forever. Coverage therefore almost
   never drops when fetching breaks — it only drops when a service is
   added without a snapshot. The heartbeat cannot detect decay.
2. 90 entries are "covered" only in the sense that a change was
   flagged and the snapshot held; their current limits are
   unverified until a human reviews.
3. 17 entries are covered by a secondary `check_url` (docs /
   changelog / status / releases). That proves an official page
   changed or didn't; it does not prove the pricing page didn't.
   Counting them 1:1 with primary in the headline overstates
   pricing-page coverage (594/627 primary-success today, not 626).
4. `ok + changed_pending + failed + new_baseline + target_switches`
   is the only way the status numbers sum to `checked`; `ok` alone
   excludes new baselines and target switches, which is confusing
   but not wrong.

Honest headline would be three numbers: primary-ok today,
secondary-ok today, and stale/failed/pending. E.g. "594 primary +
17 secondary checked today; 90 flagged pending; 16 failed; 1
uncovered".

## Failure points, ranked

### P0 — silently misses real changes or drowns signal

1. **Flag-queue flood from dynamic noise (false positives at scale).**
   Whole-page text hash; normalization strips only exact-match menu
   lines, some date formats, relative times, copyright year, and
   "N stars/forks/followers". It does not strip JSON-LD counters.
   Evidence already in the queue: Aragon AI flagged for
   `reviewCount 9390 -> 9397`; FaceApp for
   `reviewCount 1794579 -> 1794608`. Testimonial rotation, A/B hero
   copy, geo/currency variants, "updated" timestamps in other
   formats, and app-store review churn all flag the same way.
   90 flags/day against a manual review queue with no cap, no
   expiry, no priority score, and no auto-resolution means the
   queue grows unboundedly and real changes wait behind noise.
   Worse, while a flag is unreviewed the snapshot is held, so a
   churning page produces a *new* hash (hence a new flag) every
   day — dedup only suppresses the identical hash.

2. **Prices outside visible text are invisible (false negatives).**
   Only `application/ld+json` script content is kept. A price/limit
   change in `__NEXT_DATA__` / `application/json` hydration data, a
   plain `<script>` JSON blob, `data-price`-style attributes,
   `aria-label`/`alt`/`title`, `<meta>` price tags, an iframe, or
   client-side-rendered DOM never changes the hash. This is the
   common React/Next pricing-page pattern, so the blind spot is
   structural, not exotic. Conversely `hidden` / `display:none` /
   `<template>` text *is* hashed, so invisible A/B variants flag
   while visible rendered prices may not.

3. **JS shell with >200 chars of chrome is accepted as the page.**
   Rejection is: <200 chars, strong captcha marker anywhere, or
   weak/shell marker on a short page / in the first 400 chars of a
   <5000-char page. A shell with nav/footer/marketing copy over
   those thresholds baselines happily and then hashes static chrome
   forever while pricing renders client-side — a permanent false
   negative that looks like coverage. There is no price-hint
   requirement, no expected-keyword check, and no shrink-vs-baseline
   guard, so a long login/geo/consent page (HTTP 200) can also
   become the baseline and mask the real page. First-ever baseline
   has no sanity check at all.

4. **Target switch silently re-baselines and erases changes.**
   If the primary fails one day (transient 403) and the secondary
   succeeds, the snapshot is overwritten with the secondary page;
   when the primary returns, it switches back and re-baselines
   again. A real pricing change during the outage, or present on
   return, is never flagged. Same for a curated `check_url` change.
   The opposite asymmetry also exists: a curator editing the
   *primary* `source_url` to a different page is not treated as a
   switch (only kind change, or secondary URL change, is), so it
   produces a spurious "pricing page changed" flag.

5. **Diff is often unreadable exactly when it matters.**
   JSON-LD is one huge line; the unified diff emits the whole old
   and new line, sorts pricing-hint lines first (destroying order
   and context), and truncates at 2000 chars — the changed token
   (e.g. `reviewCount`) is buried or cut off. Evidence: Aragon,
   FaceApp, ngrok (diff is a giant `docsConfig` blob) flags.
   `pricing_excerpt` takes the first 4000 chars of lines matching a
   very broad hint regex (`free|plan|limit|tier|...`), so excerpts
   fill with chrome/JSON before reaching limits. Legacy snapshots
   without stored text produce `old_excerpt: ""` and
   "(no previous text stored...)" (Interior AI, Memrise flags) —
   reviewer must re-read the whole page and guess.

6. **Pending queue has no lifecycle.**
   No cap, no expiry, no supersede (a service can accumulate many
   pending hashes; reviewing an old one risks advancing the
   snapshot to a stale state — there is no resolve tooling in the
   bot), no auto-resolve when the page reverts to the snapshot
   hash (the stale flag stays), and dedup against *any* pending
   entry with the same hash suppresses a genuine flip-flop
   re-flag (A->B flagged, B->A, A->B again suppressed while B is
   still pending).

### P1 — frequent false pos/neg, misleading health, lost work

7. **Heartbeat proves arithmetic, not health.** The workflow
   verifier checks coverage split sums and date freshness (<=2
   days) only. It does not check `checked == selected`,
   `failed`, `deadline_skipped`, pending growth, coverage drop vs
   yesterday, or snapshot age. A `--limit 5` manual run rewrites
   `bot-status.json` with today's date and global coverage and
   would pass the heartbeat. Partial/deadline runs also persist.
   There is no external dead-man: if the schedule is disabled
   (60-day inactivity on public repos) or the workflow file breaks,
   no issue is opened — `bot-health` only fires when the workflow
   runs and fails.

8. **`--limit` / `--only` / `--baseline` mutate production state.**
   There is no dry-run mode. A limited run writes pending,
   snapshots, status, and uncheckable; `--baseline` silently
   advances every changed snapshot with no flags and no guard.
   Any "simulation" run against the real data directory pollutes
   the queue/heartbeat. (This is also why a safe `--limit` smoke
   test needs a scratch copy or a new `--dry-run`.)

9. **Uncheckable handling is manual and one-directional.**
   Only `turboscribe` is listed, yet 15 checkable entries failed
   today; nothing auto-adds repeat failures, so the fail threshold
   denominator and the queue semantics depend on hand curation.
   Any success — including secondary-only — auto-removes an entry,
   even if the primary is still walled. Threshold itself: 15% of
   checkable allows ~93 failures/day in green; today 15/626 = 2.4%
   passes silently. No delta alerting (new failures vs yesterday).

10. **Secondary `check_url` semantics over-claim.**
    Secondary is fetched only when primary fails or is rejected;
    if primary succeeds as an accepted shell/stale page, secondary
    is never consulted. Secondary change != limit change
    (changelog/docs churn flags), secondary no-change != pricing
    unchanged. Flags do label `check_kind` honestly — good — but
    coverage and the summary headline do not discount it.
    `validate.py` checks `check_url` is a safe https URL and warns
    if it duplicates `source_url`, but cannot check it is official
    or pricing-relevant; that remains curation trust.

11. **Silent truncation.** Read cap 4 MB with no truncation check;
    normalized text cap 60,000 chars with no marker. Changes past
    either cut are invisible, and a page growing across the cut
    flags once then goes blind. `decode(..., "ignore")` drops
    bytes silently; unknown charset raises and counts as fetch
    failure.

12. **Fetch robustness gaps.** Retry once after 1 s for *every*
    error including 403/404/429, ignoring `Retry-After` (hammers
    rate-limited targets, doubles bot-wall hits). No
    `Accept-Language` (locale/geo variants hash differently by
    egress), no gzip (slow pages flirt with the 20 s timeout), no
    content-type check (PDF/binary hashed as garbage or rejected
    as shell), final redirect URL discarded (pricing page moved
    to home/login re-baselines silently if it passes rejection),
    per-socket timeout not per-fetch, no per-host pacing, identical
    URLs fetched repeatedly. Deadline: `as_completed` timeout
    cancels pending futures but running threads are waited on at
    pool exit, so the deadline is soft; partial results then save.

13. **Crash = no heartbeat, possibly no save.** A malformed service
    entry (`url`/`source_url` missing), non-dict snapshot/pending
    entry, or corrupt JSON raises out of `main` (future results are
    re-raised unhandled) before any file is written. `pending` and
    `uncheckable` files missing are silently reset to empty
    (hardcoded baseline default), losing the queue / threshold
    exclusions without an error, unlike snapshots which hard-fail.
    Atomic tmp+replace writes are good; ordering pending ->
    snapshots -> status -> uncheckable is crash-reasonable but a
    crash mid-sequence still leaves status/uncheckable stale, and
    there is no fsync or backup.

14. **Workflow commit can lose the day or sweep partial output.**
    Commit step runs `!cancelled()`, adds explicit paths plus the
    whole `site` directory; if `gen_pages` fails mid-write, partial
    site output is committed. `git pull --rebase` after commit:
    a human push during the run can conflict on
    snapshots/pending, failing the push and discarding the day's
    work (ephemeral runner), with no retry. Concurrency group
    queues bot runs but does not exclude human pushes. If
    `validate` fails, check is skipped but heartbeat reads the
    previous `bot-status.json`, which passes if <=2 days old —
    masking that today nothing was checked (the re-fail gate does
    catch validate failure for the job conclusion, but the
    heartbeat step itself reports ok).

15. **Extractor edge cases.** `skip_depth` is a single counter:
    unmatched/malformed end tags of skip-set elements can decrement
    depth belonging to an outer skipped block (leaking nav/script
    text into the hash), and unclosed skip elements swallow the
    rest of the page (truncated baseline or shell rejection).
    Pricing inside `nav/header/footer/aside/form/button/select`
    (plan toggles, card CTAs, billing-period switches) is stripped
    by design — a limit stated only there is a false negative.
    `<title>` text is hashed (SEO churn flags). Case-only changes
    are invisible (hash lowercases). Date normalization also
    removes legitimate dates (expiry/reset/effective dates in ISO
    or slash form) — a limit-expiry change can normalize away.

### P2 — polish / latent

16. SSRF guard is solid for the threat model (https only, no
    userinfo, public-IP resolution, redirect re-validation;
    `validate.py` also rejects numeric IP encodings) with two
    residuals: DNS is resolved for validation and again by urllib
    (rebinding TOCTOU), the 198.18.0.0/15 fake-IP allowance weakens
    the check wherever that range is routable, and arbitrary
    non-443 ports on public hosts are allowed.
17. Strong captcha markers reject at any length/position — a docs
    page merely quoting "just a moment..." or a captcha product's
    own pricing page can be permanently rejected; markers are
    English-only. Conversely weak markers only apply to short
    pages.
18. Snapshot file churn: `checked_at` updates daily for unchanged
    entries, rewriting the full snapshots file (full text up to
    60k chars/entry) and producing a large daily bot commit.
    No hash history, so flip-flop/A-B churners are invisible.
19. `fail_threshold` env parsing: `1` means 100%, not 1%
    (`>1` treated as percent). Documented nowhere in the workflow.
20. No unit tests in the workflow: validate + live check are the
    only gates, so extractor/normalizer regressions ship silently
    and manifest as flag floods or blind spots.

## Simulations (analytical traces, current code)

### False positive — dynamic page noise
Page identical except JSON-LD `reviewCount: 9390 -> 9397`
(the real Aragon flag). Trace: ld+json kept -> one giant line ->
date/counter normalization does not match `reviewCount` -> hash
changes -> pending flag with a 2000-char truncated whole-line diff
that does not show the changed token. Same trace for testimonial
rotation, app-store review churn (FaceApp), rating value drift,
image-URL hash params inside JSON-LD, A/B hero copy. Expected
behaviour: no flag, or a low-priority flag whose diff shows
`reviewCount 9390 -> 9397` and nothing pricing-relevant.

### False negative — price change in script JSON
Page changes only `{"price": 10}` -> `{"price": 20}` inside
`__NEXT_DATA__` (`application/json`) or a plain script, or
`data-price="$10"` -> `"$20"`, or an `aria-label`. Trace: script
skipped (not ld+json) / attributes never read -> extracted text
identical -> hash identical -> `ok`, snapshot `checked_at`
advances. The bot reports the entry checked and unchanged while
the price doubled. Same trace for a change beyond 60k chars of
normalized text or 4 MB of HTML, inside an iframe, or inside a
stripped `form`/`button` plan toggle.

### False negative — JS shell
Pricing rendered client-side; server HTML contains >200 chars of
nav/marketing and an empty app root, no shell marker in the first
400 chars (or page >5000 chars). Trace: rejection passes ->
baseline = chrome -> every day hash identical -> `ok` forever,
counted primary-covered. If instead the shell is <200 chars, it
is rejected daily, counts as failed (and against the threshold
unless hand-added to `uncheckable`), while any pre-existing
snapshot still counts it as covered.

### False negative — outage masking
Day 1 primary 403, secondary docs page unchanged -> target switch,
snapshot overwritten with secondary, no flag. Day 2 primary back
with a changed limit -> switch back, re-baseline, no flag. The
limit change is never surfaced; status shows two
`target_switches` and full coverage throughout.

## Safe fixes to implement (pending execution approval)

Ordered, each small and independently revertible; none changes
published limits, none deploys, none spends:

1. **Noise normalization for JSON-LD:** parse ld+json; drop volatile
   keys (`reviewCount`, `ratingValue`, `upvoteCount`,
   `dateModified`, image/logo URLs) before hashing; keep
   offers/price fields. Fall back to current raw behaviour on
   parse failure. This alone kills the Aragon/FaceApp flag class.
2. **Token-level diff:** when old/new text differ, emit a
   word-level diff window around the first divergence (and around
   pricing-hint lines) instead of whole-line unified diff;
   keep the 2000-char cap but spend it on changed tokens.
3. **Coverage honesty:** add `checked_ok_primary`,
   `checked_ok_secondary`, `stale_snapshot` (snapshot older than
   N days or failed today), `pending_services` to bot-status;
   headline coverage = checked-ok today, with snapshot-exists as
   a secondary figure. Workflow heartbeat additionally requires
   `checked == selected`, `deadline_skipped == 0`, and fails on
   coverage drop >2% vs previous status.
4. **Target-switch flagging:** on primary<->secondary switch, keep
   the previous primary snapshot in a `prev_primary` slot; when
   primary returns, compare against it and flag if changed
   instead of silent re-baseline. Treat primary `source_url`
   change as a switch (re-baseline with log, no flag).
5. **Shell/shrink guard:** reject (as failed, not baseline) a
   fetch whose text shrinks >50% vs baseline or that contains no
   price-hint line when the baseline had several; require a
   price-hint for first baseline or mark it `baseline_unverified`.
6. **Script-JSON price extraction:** also keep
   `application/json` / `__NEXT_DATA__` content but hash only
   price/limit-bearing fragments (keys matching
   price|limit|quota|credit|tier|plan), plus `aria-label`/`alt`/
   `data-*price*` attribute values. Exclude `hidden`,
   `display:none`, `<template>` text.
7. **Queue lifecycle:** supersede older pending entries for the
   same service (keep newest, mark older superseded), auto-resolve
   pending when current hash equals snapshot hash again, cap queue
   with oldest-noise eviction only after the above, add a
   `priority` score (pricing-token diff > generic text diff).
8. **Dry-run + state safety:** `--dry-run` (no writes, prints
   would-flag list) and make `--limit`/`--only` imply dry-run
   unless `--write` is passed; guard `--baseline` behind an
   explicit env/flag confirmation; missing pending/uncheckable =
   hard error like snapshots; per-service exception isolation so
   one malformed entry cannot kill the run/heartbeat.
9. **Fetch hygiene:** retry only timeout/reset/5xx/408/429 with
   backoff + `Retry-After`; `Accept-Language: en-US`,
   gzip; content-type whitelist; record `final_url` and flag
   host/path change or landing on `/`, `/login`, `/signin`;
   truncation detection (`read(MAX+1)`, mark `truncated` in
   snapshot/status); auto-add to `uncheckable` after K consecutive
   failures with reason, auto-remove only on primary success.
10. **Workflow:** heartbeat checks in (3); commit retry once on
    rebase conflict for bot-owned files; do not commit `site`
    if build/gen steps failed; external dead-man note (issue or
    badge staleness) documented for the owner.

## Tests to add with the fixes

No test suite exists today; add `scripts/test_check.py` (stdlib
`unittest`, no network) and run it in the workflow before the live
check:

- FP: reviewCount/rating/dateModified-only change -> no flag;
  testimonial rotation -> flag but low priority; date-only change
  in "last updated" -> no flag; expiry-date change in limit text
  -> flag.
- FN: price change in ld+json offers -> flag; in
  `__NEXT_DATA__` price key -> flag; in `data-price`/`aria-label`
  -> flag; beyond-60k change -> truncation marked, not silent ok.
- Shell: >200-char chrome shell without price hint -> rejected /
  unverified baseline; 90% shrink vs baseline -> failed, snapshot
  held; long login page -> rejected.
- Switch: primary->secondary->primary with changed primary ->
  flag on return; primary URL curator change -> re-baseline, no
  flag; secondary-only change -> flag labelled secondary.
- Queue: supersede, revert auto-resolve, flip-flop re-flag.
- Coverage: failed-today entry not counted checked-ok; stale
  snapshot reported; heartbeat arithmetic + drop detection.
- State: `--limit` dry-run writes nothing; corrupt/missing state
  files fail loudly; one malformed service does not kill the run.

## Not done in this pass

- No `check.py --limit` run, no unit tests run (none exist), no
  code changes, no commit/push: execution in the repo was blocked
  pending explicit go-ahead, and a `--limit` run would in any case
  mutate production state (finding 8) unless run on a scratch copy.
- No deploy, no spending, per instructions.
