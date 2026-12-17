# Bot audit — Fronts 1 (fetch robustness) + 2 (hash/diff logic)

Scope: `scripts/check.py` (299 lines, read fully), `data/services.json` (627 services),
`data/snapshots.json` (557 snapshots, 70 services with none), `data/changes.json`
(15 bot-flagged entries). Method: code reading + synthetic normalization/hash/rejection
tests against the real functions + 12 live read-only fetches with the bot's exact UA
(google-gemini-api, supabase, workos, brevo, openai-api, midjourney, canva-ai-app,
poe-app, character-ai-app, deepl-api-developer, replit, leonardo-ai). No code changed.

Severity: **P0** = silently misses a real limit change, poisons a baseline, or makes
flags unusable at scale. **P1** = frequent false positive/negative or permanent blind
spot. **P2** = edge case / polish.

## What already works (keep)

- Failed/shell/captcha fetches never re-baseline (`check.py:236-239`); snapshot untouched.
- Honest identifiable UA with repo URL (`check.py:41`); TLS verification on by default
  (urllib default context); read cap exists (`check.py:118`); whitespace collapse
  (`check.py:98`); strong-vs-weak captcha marker distinction is the right idea
  (`check.py:56-77`); deterministic apply order (`check.py:232`); fail-threshold exit
  code with partial progress saved (`check.py:287-294`).

---

## P0

### F1. Excerpt = first 500 chars = nav/header; diff is useless where it matters
- Evidence: `EXCERPT_CHARS = 500` (`check.py:49`), `excerpt = text[:EXCERPT_CHARS]`
  (`check.py:241`), diff only over excerpts (`check.py:157-170,257`).
  549/557 stored excerpts are exactly 500 chars; only 108/557 contain `$`, 73/557
  contain "limit", 16/557 "per month". Heads are nav: groq = "Rate Limits - GroqDocs
  Docs Login Playground API Keys Dashboard…", mistral = "…search menuLines sun search
  close Getting Started chevronRight…". Real flags already show it: 2/15 flagged
  entries have `diff_snippet = "(excerpts identical; change is beyond the excerpt)"`,
  the other 13 "(no previous excerpt stored…)". Zero of 15 flags show an actual diff.
- Worse: snapshot stores only `hash + excerpt` (`check.py:269-274`), not full text, so
  after a flag nobody can reconstruct *what* changed; a human must re-read the whole
  page and guess. The flag's only payload is "something, somewhere, changed".
- Fix: store full normalized text per snapshot (or a compressed sidecar file), and on
  change emit a word-level diff window around the first divergence (±300 chars), not
  the page head. If storage is a concern, store text only for changed services in the
  flag entry (old/new windows around divergence).

### F2. Whole-page hash, no volatile-content stripping, no pricing scoping → flag fatigue
- Evidence: hash covers entire visible text (`check.py:95-107,153`). Nav, footer,
  cookie banner, testimonials, blog sidebar, "© 2026", "updated 3 hours ago", user
  counters, exchange-rate widgets, A/B hero copy, geo-personalized pricing — any of
  these flags the service. Live sizes: google-gemini-api text = 114,669 chars;
  supabase `llms-full.txt` text = 1,395,568 chars (whole docs corpus!) — any doc edit
  anywhere flags Supabase. Synthetic: footer year 2026→2027 alone flips the hash.
- Consequence: daily flags dominated by noise; real limit changes hide in the pile;
  bot-flagged entries are capped at 200 (`check.py:49`), so noise can evict signal.
- Fix, in order of value: (a) strip `header/footer/nav/aside` and cookie/consent
  blocks before hashing; (b) normalize volatile patterns (dates, relative times,
  copyright years, long digit counters) — carefully, never strip numbers near
  price/limit keywords; (c) per-service optional CSS-selector/text-anchor scoping to
  the pricing section in `services.json`; (d) prefer small pricing pages over
  `llms-full.txt`-style corpora as `source_url`.

### F3. Prices in scripts/attributes are invisible; hidden text counts as visible (false negatives + positives)
- Evidence: `<script>/<style>` removed, all tags stripped (`check.py:95-96`). Synthetic
  tests, hash unchanged when only these change: price in `data-price="$10"→"$20"`,
  price in `<script>{"price":10}</script>` (the `__NEXT_DATA__`/JSON-LD pattern most
  React pricing pages use), `alt="Free 100 credits"→"Free 50"`, `iframe srcdoc`.
  Conversely hash *does* change for: `hidden` div text, `<template>` content,
  `<noscript>`, `<title>` — i.e. A/B variants and SEO churn flag, real rendered
  prices may not.
- Fix: parse with stdlib `html.parser` (no new dep): collect visible text excluding
  `hidden`/`display:none`/`template`, plus separately extract JSON-LD and embedded
  JSON price/limit fields and `aria-label`/`alt`/`title` attributes; hash the union.
  At minimum, hash script JSON that contains price/limit keywords.

### F4. Soft-error / geo-block / login / consent pages (HTTP 200) are accepted as content
- Evidence: rejection is only `<200` chars or captcha markers (`check.py:127-139`).
  Synthetic long pages all pass (`rejection_reason → None`): geo-block ("not available
  in your region", 746 chars), soft-404 ("Page not found…", 736), login wall
  ("Sign in to continue", 732), JS shell with nav/footer (357 chars). Once accepted,
  the page becomes the new baseline (`check.py:269-274`): the real pricing page is
  masked until it changes again, and its return then flags as a spurious "change".
  First-ever baseline has no sanity check at all (`check.py:243-244`) — a wrong page
  on day one is enshrined.
- Fix: expand markers (F11); record final URL and reject redirects to `/`, `/login`,
  `/signin` (F8); store `text_len` in snapshot and reject a fetch whose text shrinks
  >50% vs baseline (classic wall/shell signature); optional per-service expected
  keywords (e.g. "free", "$", "requests") required in text.

### F5. 4 MB read cap silently truncates — live case already exists
- Evidence: `raw = r.read(MAX_READ_BYTES)` (`check.py:118`), no truncation check.
  Live: supabase `https://supabase.com/llms-full.txt` returned >4,000,001 bytes
  (test read cap+1); the bot hashes only the first 4 MB and can never see changes
  past the cut, with no log line. Same risk for any docs page that grows past 4 MB.
- Fix: `read(MAX+1)`; if exceeded, log/flag "truncated" explicitly and treat as
  failed or hash in a streaming fashion with a much higher cap for text types.
  Better: replace that `source_url` with the pricing page (see F2d).

---

## P1 — Front 1 (fetch)

### F6. Retry policy: retries everything once after 1 s, ignores Retry-After, doubles bot-wall hits
- Evidence: `RETRIES = 1`, `time.sleep(1)`, bare `except Exception` (`check.py:45,110-124`).
  403/404/410/DNS/TLS-cert errors are retried identically to a transient reset;
  a 429 is retried after 1 s regardless of `Retry-After` — actively hammering a
  rate-limited target. Live sample: 7/12 fetches were Cloudflare 403 "Just a
  moment..." (brevo, midjourney, canva-ai-app, poe-app, character-ai-app,
  deepl-api-developer, replit), 1 `RemoteDisconnected` (leonardo-ai, the one case
  where retry helps), 1 JS shell (openai-api, 15 chars text — correctly rejected).
- Structural risk: 70/627 services have no snapshot = 11.2% permanent failure floor
  against `FAIL_THRESHOLD = 0.15` (`check.py:46`). Only ~24 more failures (one bad
  Cloudflare day) turn every daily run red, training everyone to ignore it.
- Fix: classify errors — retry only timeout/connection-reset/5xx/408/429, with
  exponential backoff + jitter and `Retry-After` honored (capped); never retry other
  4xx or TLS/DNS. Track known-permanent failures separately so the threshold measures
  *new* breakage, not the standing wall count.

### F7. No Accept-Encoding / Accept / Accept-Language headers
- Evidence: only `User-Agent` sent (`check.py:41,115`). No gzip → full-size bodies:
  google-gemini-api 188,646 bytes, 13.3 s (timeout is 20 s) — slow pages flirt with
  timeout for no reason. No `Accept-Language: en` → locale/geo variants of the same
  page hash differently run-to-run depending on egress IP (GitHub Actions region
  varies) = false positives. No `Accept` → some servers 406 or serve app shells.
- Fix: send `Accept-Encoding: gzip, deflate` and decompress; `Accept: text/html,
  text/plain, text/markdown, */*;q=0.5`; `Accept-Language: en-US,en;q=0.9`. (If a
  server force-gzips anyway today, body decodes to garbage — synthetic gzip body
  normalized to 53 chars of mojibake, i.e. rejected as shell or hashed as noise.)

### F8. Redirects followed blindly; final URL discarded
- Evidence: `urlopen` follows up to 10 redirects; `r.geturl()` never read
  (`check.py:116-119`); snapshot/flag store the *requested* URL (`check.py:254,272`).
  Live: google-gemini-api `ai.google.dev/...` → `aistudio.google.com/docs/pricing`
  (different host) with no record. Pricing page moved → redirect to homepage/login
  = one flag, then silently re-baselined to the wrong page forever (compounds F4).
  https→http downgrade redirects are also followed without note.
- Fix: capture `final_url` in snapshot; flag (don't silently accept) when final
  host/path changes vs baseline or lands on `/`, `/login`, `/signin`; note downgrade.

### F9. Timeout is per-socket-operation, not per-fetch; no overall deadline; no per-host pacing
- Evidence: `timeout=TIMEOUT_SECONDS` (`check.py:116`) bounds each blocking socket
  op, not total time — a slow-drip server (1 byte / 19 s) holds a worker
  indefinitely; `pool.map` + executor shutdown wait for it (`check.py:227-229`).
  All-timeout worst case ≈ 627/12 × 41 s ≈ 36 min. Concurrency is a flat 12 with no
  per-host limit, delay, or jitter (`check.py:43,227`): top host today is
  developers.cloudflare.com ×5, docs.github.com/aws/support.google ×3, and the one
  duplicated URL (about.gitlab.com/pricing ×2) is fetched twice concurrently.
  Per-host load is modest now, but the daily burst is synchronized and unpaced.
- Fix: read loop with a monotonic overall deadline (e.g. 30 s/fetch); per-host
  semaphore (≤2) + small random jitter; cache identical URLs within a run.

### F10. Content-Type and charset handling
- Evidence: content type never checked (`check.py:116-119`) — a PDF/binary/image
  response is decoded with `errors="ignore"` and hashed as garbage text (or rejected
  as shell, masking a moved page). Charset comes only from the header; no `<meta
  charset>` sniffing, so header-less non-UTF-8 pages mojibake (openai-api live:
  `charset=None`). An unknown charset name raises `LookupError`, counted as fetch
  failure and retried (synthetic verified). `decode(..., "ignore")` silently drops
  bytes; BOM (`\ufeff`) and zero-width chars survive into the hash (synthetic).
- Fix: whitelist `text/html|text/plain|text/markdown|application/json` (else fail
  with reason "unexpected content-type"); charset fallback chain header → meta →
  utf-8-sig; unknown charset → utf-8 fallback, not failure.

### F11. Captcha/shell markers: false positives on legit pages, gaps on real walls
- Evidence: strong markers reject at any length (`check.py:132-134`) — synthetic
  2,536-char docs page merely *quoting* "Just a moment..." is rejected forever.
  Weak markers reject short legit pages (`check.py:135-138`) — synthetic 221-char
  Turnstile/captcha-product pricing text rejected. Missing real-wall phrases:
  "You need to enable JavaScript to run this app" (React shell), "Please enable
  JavaScript", "Verifying you are human", "Pardon Our Interruption" (Akamai),
  DataDome/PerimeterX texts, "Access to this page has been denied", 200-status
  "Too many requests"/"Rate limit exceeded", consent walls; all markers English-only.
- Fix: add the missing phrases; require strong markers in the first ~500 chars or
  `<title>` (walls put them up front; docs quote them deep); per-service allowlist
  override for captcha products.

### F12. Error kind is lost — 403 wall vs DNS vs timeout indistinguishable, nothing persisted
- Evidence: `return ..., f"fetch failed: {e}"` (`check.py:148`); failures only
  printed, never written to disk. Post-run, nobody can tell whether the 70
  snapshot-less services are walled, moved, or DNS-dead, or whether today's failures
  are new.
- Fix: structured error (`kind: http_403|http_429|timeout|dns|tls|shell|captcha`,
  status, final_url) in log and a small `data/last-run.json` failure list.

## P1 — Front 2 (hash/diff)

### F13. Legacy hash never unescapes entities; excerpt does — guaranteed phantom flags
- Evidence: `legacy_hash_text` skips `html_lib.unescape` (`check.py:101-107`) while
  `normalize_text` unescapes (`check.py:97`). Synthetic: `Free &amp; Pro` vs
  `Free & Pro`, and `1,000&nbsp;requests` vs `1,000 requests`, hash differently but
  produce identical excerpts → flag with "(excerpts identical…)" and no visible
  cause. The legacy path was a one-run migration aid; keeping it forever perpetuates
  this class.
- Fix: one transition run storing both hashes; compare against either; then hash the
  normalized (unescaped) text only.

### F14. Regex HTML stripping leaks and eats content
- Evidence: `check.py:95-98`. Synthetic: `<a title="2 > 1">Free</a>` → `1">Free`
  (real instance in stored data: cohere excerpt contains `Learn more ."> For AI
  agents…`); `<!-- a > b -->` leaks `b -->`; unclosed `<script>`/`<style>` leaks raw
  JS/CSS into the hash (bundle-hash churn = daily flags); `</script>` inside a JS
  string ends stripping early; plain-text/markdown sources (9 `.md`/`.txt` URLs,
  e.g. workos pricing.md) get tag-stripped anyway: `use <token> here, a < b > c` →
  `use here, a c`; prose `5 < 10 and 10 > 5 requests` → `5 5 requests`.
- Fix: `html.parser`-based extraction (F3); skip tag-stripping entirely when
  content-type is text/plain or text/markdown.

### F15. No Unicode/format normalization
- Evidence: only whitespace collapse + lowercase (`check.py:98,107`). Synthetic hash
  flips: NFC vs NFD `Café`, smart-quote/dash swaps, `1,000` vs `1000`, currency
  reformatting, zero-width insertion. Lowercasing also makes case-only changes
  invisible (acceptable, but note "FREE"→"Free" marketing shifts won't flag).
- Fix: `unicodedata.normalize("NFC")`, strip zero-width/BOM, fold curly quotes and
  dashes to ASCII before hashing (keep original for excerpts).

### F16. Dedup suppresses flip-flop re-flags forever
- Evidence: `already = any(c.service_id == id and c.new_hash == digest for c in
  changes)` (`check.py:260-263`). Page A→B flags B; B→A flags A; A→B again is
  suppressed because B is already in changes.json — a limit that toggles back
  (A/B test settling, price reverting) never re-flags while the old entry survives
  (up to the 200-entry cap). Snapshot still updates, so state and flags diverge.
- Fix: dedup only against the most recent flag for that service, or same-day entries.

### F17. Diff mechanics: split on ". ", 1000-char truncation
- Evidence: `diff_snippet` splits excerpts on `". "` (`check.py:157-170`) — decimals,
  abbreviations, and period-free nav lists make giant single "lines"; unified diff
  with `n=1` then hard-truncated at 1000 chars, possibly mid-line, head-first (the
  actual change may be past the cut even within the excerpt).
- Fix: superseded by F1's divergence-window word diff; if keeping excerpts, diff at
  word level via `difflib.SequenceMatcher` opcodes.

### F18. Curator changing `source_url` flags as "page changed"; baseline has no provenance check
- Evidence: hash compared without checking `snapshots[id].source_url` vs current URL
  (`check.py:242-245`). Editing a service's source to a better page produces a
  spurious "Official pricing page changed" flag. (Currently 0 mismatches in data —
  latent, not active.)
- Fix: if stored `source_url` ≠ current, re-baseline silently with a log line
  "source changed, re-baselined", no flag.

## P2

- **F19. No conditional requests / robots.txt** (`check.py:110-124`): no
  ETag/If-Modified-Since, no robots check. 627 req/day is polite enough; conditional
  GET would cut bandwidth and give a cheap unchanged signal. UA is honest — good.
- **F20. `MIN_TEXT_CHARS = 200` rejects legit short pricing pages** (`check.py:47,129`):
  a terse `pricing.md` under 200 chars can never baseline. Per-service override.
- **F21. Query/fragment URLs**: 14 source URLs carry query strings (possible locale/
  token params that expire or vary), 2 carry `#fragment` (never sent to server; the
  anchored section is not what gets hashed — whole page is). Audit those 16.
- **F22. `checked_at` is date-only, no hash history** (`check.py:271`): flip-flop
  frequency (A/B pages) is invisible; storing last-3 hashes would expose churners
  for F2 scoping. (Overlaps front 3.)
- **F23. Fail-threshold env parsing edge**: `FREE_TIER_FAIL_THRESHOLD=1` means 100%,
  not 1% (`check.py:80-89`, `value > 1` → percent). Document or require fraction.

## Suggested fix order

1. F1+F17 (store full text, divergence diff) — makes every other signal readable.
2. F4+F8+F11 (wall/redirect rejection, text_len shrink guard) — stops baseline poisoning.
3. F6+F12 (error classification, retry policy, permanent-failure accounting) — stops
   the daily run going permanently red at 11.2%→15%.
4. F2+F3+F14 (parser-based extraction, strip chrome, script-JSON prices) — cuts both
   FP and FN at the root. F13+F15 ride along in the same normalization rewrite.
5. F5+F7+F9+F10 (truncation detection, gzip/language headers, deadline, content-type).
6. F16+F18, then P2s.
