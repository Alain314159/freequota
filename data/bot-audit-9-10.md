# Bot audit 9+10 — Recovery & end-to-end dry run (2026-12-17)

Scope: `scripts/check.py`, `.github/workflows/weekly-check.yml`,
`data/snapshots.json` (557/627 services), `data/changes.json` (42 entries:
13 `type:"flagged"` + 4 legacy bot entries + 25 curated).
Method: real dry run in the repo (then `git checkout` restore), plus
destructive simulations in a throwaway copy at `/tmp/freequota-audit910`
(tampered hash for `groq`, deleted/corrupt state files, git-revert
resurrection). No tracked repo file was left modified.

## Front 10 — End-to-end dry run (actually executed)

```
$ python3 scripts/check.py --limit 5
  -> cerebras: page changed, flagged
  -> openrouter-free: page changed, flagged
done: checked 5 of 627 services — ok 3, failed 0, changed 2, new-baseline 0
coverage: 557/627 snapshots            # exit 0, ~13 s
$ python3 scripts/validate.py
validate: 627 services, 0 errors, 18 warning(s)   # exit 0; warnings = null/missing counts
$ python3 scripts/build_readme.py
README built: 627 services, bot coverage 557/627  # exit 0
$ python3 scripts/gen_pages.py
services=627 free=465 no_free=162 hubs=6 ... changes=44 sitemap_urls=638 files_written=2  # exit 0
```

`git diff --stat` after the full pipeline: 5 files, 52 insertions,
4 deletions — `data/changes.json` +24 (the 2 new flags),
`data/snapshots.json` 2+/2−, `site/data/changes.json` +24 (copy),
`site/changes/index.html` 1/1, `site/feed.xml` 1/1. README.md unchanged
(coverage unchanged). Pipeline works end to end; generated outputs are
exactly the files the workflow commits (`git add data README.md site`).

### Finding 10.1 — 2/5 pages "changed" the same day as the baseline (MEDIUM, signal)
All 557 snapshots have `checked_at: 2026-12-17`, yet hours later
`cerebras` and `openrouter-free` already hash differently. For both,
old/new 500-char excerpts are **identical** and the stored
`diff_snippet` is `"(excerpts identical; change is beyond the excerpt)"`
— i.e. the flag carries zero human-actionable evidence of what changed.
The pages may genuinely have changed, but a 40% same-day flag rate on a
5-service sample, with no visible diff, points at dynamic content beyond
the excerpt. Extrapolated to 627 services this floods `changes.json`
toward its 200 cap with noise and trains the maintainer to ignore flags.
Fix: store a diff over the full normalized text (or excerpt around the
first differing offset), and consider hashing only the pricing-relevant
region / stripping known-volatile blocks. Cross-ref front 2 (hash/diff).

### Finding 10.2 — Steady-state re-run is exactly idempotent (PASS)
Second `check.py --limit 5` immediately after: `ok 5, failed 0,
changed 0`, exit 0, and `git diff --stat` byte-identical to after the
first run (no duplicate flags, no snapshot churn — `checked_at` is
date-only). Caveat: across days it is not byte-idempotent; every
successful check rewrites `checked_at`, so each daily bot commit touches
~557 snapshot lines even when nothing changed (LOW: diff noise / repo
growth; only bump `checked_at` on change, or accept as liveness proof).

## Front 9 — Recovery

### Finding 9.1 — Workflow discards partial progress on any failure (HIGH)
`check.py` saves snapshots/changes before exiting 1 on the >15%
fail-threshold, and its docstring promises "partial progress is not
lost". True locally — proven in simulation G: `--only groq,cerebras`
with cerebras pointed at `https://127.0.0.1:9/` →
`error: 1/2 fetches failed (50% > 15% threshold)`, exit 1, but the groq
flag was saved to `changes.json` (42→43) on disk.
In CI this is negated: `weekly-check.yml` is a plain step sequence
(validate → check → build → gen → commit) with no `if: always()` /
`continue-on-error`, so a threshold exit (or a build/gen failure after
check) skips the commit step and the runner — with all snapshot updates
and flags — is discarded. Self-healing if the next day is under
threshold (same changes re-detected; dedup state was never committed, so
they are simply re-flagged), but a *persistent* >15% failure (e.g.
providers blocking GitHub runner IPs) freezes the bot forever: no flag
ever lands, only a red workflow.
Fix: give the commit step `if: always() && steps.check.outcome != 'cancelled'`
(commit only `data/` if build/gen failed), then a final gate step that
re-fails the job if check failed, so the run stays visibly red *and*
progress lands. Cross-ref front 5 (failure visibility).

### Finding 9.2 — Deleted state files are silently recreated empty (HIGH)
`check.py:208,210`: missing `snapshots.json` → `{}`, missing
`changes.json` → `[]`, no warning, exit 0. Proven in simulation:
- `changes.json` deleted, run `--only groq` (page unchanged) →
  `ok 1`, exit 0, `changes.json` recreated as `[]`: **all 42 entries,
  including 25 curated ones, wiped silently.** The workflow would then
  commit the wipe and `build_readme.py` copies it to `site/data/`.
- `snapshots.json` deleted, run `--only groq` → `new-baseline 1`,
  `coverage: 1/627 snapshots`, exit 0, file recreated with only `groq`.
  Committing that (easy after a local chunked run) destroys 556
  baselines. A full run instead re-baselines everything fetchable with
  **zero flags** — a blind interval where real limit changes are
  absorbed invisibly.
- Same class: `changes.json` containing `{}` (valid JSON, wrong type)
  exits 0 and is rewritten as `[]`.
Fix: missing/wrong-type state file = hard error with a restore hint,
unless an explicit `--init`/`--baseline` flag is given; workflow guard
`test -s data/snapshots.json && test -s data/changes.json` before check;
refuse to write if snapshot coverage would drop sharply vs. the loaded
file. Recovery today is only via git history
(`git show <good-sha>:data/changes.json > data/changes.json`) — nothing
in the repo tells the maintainer that.

### Finding 9.3 — Corrupt state bricks the bot daily; validator doesn't look (MEDIUM)
Proven: `snapshots.json` = `{corrupt` or empty, `changes.json` =
`{corrupt` → uncaught `json.decoder.JSONDecodeError` traceback, exit 1,
**before** any fetch/write (file hashes verified unchanged — good).
Wrong types crash later with `AttributeError` (`snapshots.json` = `[]`,
`{"groq":"oops"}`, `changes.json` = `{"a":1}`). `validate.py` only
validates `services.json`: with corrupt `snapshots.json` it still exits
0 (`627 services, 0 errors`), so the workflow's first step gives false
confidence and the failure surfaces as a raw traceback in check.
Because the corrupt file is committed state, every daily run fails
identically until a human restores it — and no recovery procedure is
documented anywhere (CONTRIBUTING.md documents chunked runs only).
Fix: extend `validate.py` to schema-check `snapshots.json` (dict of
`{hash,checked_at,source_url,excerpt}`) and `changes.json` (list of
dicts); catch `JSONDecodeError` in `check.py` and exit with
`error: data/snapshots.json is corrupt; restore with: git checkout HEAD -- data/snapshots.json`.

### Finding 9.4 — Non-atomic two-file write, in the unsafe order (MEDIUM)
`check.py:277-278` writes `snapshots.json` first, then `changes.json`,
both via plain `write_text` (truncate-then-write). A kill/disk-full
between the two leaves snapshots advanced but the flag unrecorded: the
hash now matches, so that change is **never flagged again** (permanent
silent loss). A kill *during* a write truncates the file → Finding 9.3
brick. Writing changes first would be self-healing, because the
`service_id`+`new_hash` dedup (proven in 9.6) makes replay safe.
Fix: write to temp file + `os.replace` for both, `changes.json` first.

### Finding 9.5 — `git revert` of a bad bot commit resurrects its flags (MEDIUM)
Proven in the /tmp copy: tamper groq baseline → bot run flags it
(42→43) → commit → `git revert` (back to 42, old hash restored) → next
`check.py --only groq` flags the identical change again (43). A plain
revert is therefore not a rollback; the bot re-creates the "bad" commit
next run. No rollback/baseline-rebuild runbook exists in the repo.
Fix (document in CONTRIBUTING.md, and see runbook below): revert, then
immediately re-baseline the affected ids
(`python3 scripts/check.py --baseline --only <ids>`) or keep the bad
commit's snapshots (`git checkout <bad-sha> -- data/snapshots.json`),
and commit that. Never `reset --hard` + force-push shared `main`.

### Finding 9.6 — Idempotency / dedup core works (PASS, one cosmetic flaw)
- Tampered groq hash → `changed 1`, one flag inserted (42→43,
  `new_hash` = real page hash). Immediate re-run → `ok 1, changed 0`,
  still 43. No duplicates in current `changes.json` either
  (no repeated `service_id`+`new_hash`).
- Snapshot rolled back to the tampered hash while the flag entry
  remains → re-run inserts **nothing** (still 43, exactly 1 entry with
  that `new_hash`): dedup at `check.py:261-266` works. Cosmetic flaw
  (LOW): it still prints `-> groq: page changed, flagged` and counts
  `changed 1`, so logs overstate new flags. Fix: print
  `already flagged, skipping` and count separately.
- `--baseline --only groq` on tampered hash → snapshot refreshed, no
  flag, changes untouched (42). LOW: counted as `ok 1` with no list of
  which baselines moved — a full `--baseline` rebuild has no audit
  trail beyond the git diff. Fix: print re-baselined ids.
- Unknown `--only nope-xyz` → `error: unknown service id(s)`, exit 2,
  before any fetch. Good.
- Failed fetch never touches the existing snapshot (`check.py:238-240`
  `continue`); simulation G's cerebras entry survived.

### Finding 9.7 — `changes.json` growth is bounded; snapshots leak stale ids (PASS / LOW)
Unit-proven `trim_changes`: 250 bot + 30 curated interleaved →
230 kept = newest 200 bot + all 30 curated. Current flagged entries
average ~950 bytes → ~185 KiB at the 200 cap (~440 KiB theoretical max
at 500+500-char excerpts + 1000-char diff). Curated entries are
unbounded by design (human-paced, acceptable). LOW: snapshots for
removed/renamed services are never pruned — a fake
`removed-service-xyz` snapshot survived a check run untouched, so
`snapshots.json` (399 KiB) grows with dataset churn forever. Fix: drop
ids not in `services.json`, log the count.

## Baseline rebuild procedure (verified behaviour, undocumented)
`python3 scripts/check.py --baseline` (full, no `--limit`): fetches all
627, refreshes every fetchable snapshot, flags nothing, failed fetches
keep their old snapshot, `changes.json` only re-trimmed/rewritten.
Then inspect `coverage:` line + `git diff --stat` and commit. Never
rebuild from a partial `--limit`/`--only` run after deleting
`snapshots.json` (Finding 9.2: coverage collapses to the chunk size).

## Proposed recovery runbook (to add to CONTRIBUTING.md)
1. Corrupt state: `git checkout HEAD -- data/snapshots.json data/changes.json`
   (uncommitted corruption) or `git show <last-good-sha>:data/<file> > data/<file>`
   (committed). Never delete the file to "fix" it (9.2).
2. Bad bot commit: `git revert <sha>`, then
   `python3 scripts/check.py --baseline --only <affected-ids>`, commit (9.5).
3. Baseline rebuild: full `--baseline` run as above; check coverage
   didn't drop before committing.
4. Red workflow from fail-threshold: re-run via `workflow_dispatch`;
   if it persists, the cause is fetch-side — until 9.1 is fixed, that
   day's flags are lost and re-detected next successful run.

## Cleanup verification
Repo dry-run changes restored with `git checkout`; `scripts/__pycache__`
removed. Tracked tree clean; only additions from this audit are this
file and the fronts 9+10 claim in `data/PIZARRA-BOT.md` (other untracked
`data/bot-audit-*.md` belong to parallel fronts). Simulations ran only
in `/tmp/freequota-audit910`.
