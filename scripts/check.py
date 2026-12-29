#!/usr/bin/env python3
"""Daily free-tier watcher (FreeQuota).

Fetches each official source page, extracts visible text with a linear
HTML parser (nav/header/footer/script/style stripped, JSON-LD kept),
normalizes dynamic noise (dates, menus, cookie banners), and compares
against the stored snapshot text. Changed pages go to
data/pending-flags.json for human review: they are NOT published to
/changes/ or RSS, and the snapshot does not advance past an unreviewed
flag, so the diff stays available until confirmed. Curated entries in
data/changes.json are the only published changes.

Known-uncheckable services (data/uncheckable.json: bot walls / JS
shells) are excluded from the failure threshold but coverage is always
reported honestly in data/bot-status.json (heartbeat). A success
auto-removes a service from the uncheckable list.

Secondary check (`check_url`, optional per entry in services.json):
an official, fetchable fallback page (official docs / changelog /
status page / GitHub releases of the official project) for entries
whose pricing/source page blocks the bot. Semantics: the primary
`source_url` is always tried first; `check_url` is fetched (and
hashed exactly like `source_url`) only when the primary fetch fails
or is rejected as a shell/challenge page. A secondary success is a
weaker signal than a primary one -- it proves an official page
changed, not that the pricing page did -- so snapshots record
`check_kind` ("primary"/"secondary") and `checked_url`, pending
flags say which kind changed, and coverage is reported split:
coverage_primary + coverage_secondary = coverage_total (legacy
snapshots without `check_kind` count as primary). Coverage counts
stored snapshots, so bot-status.json also reports honest today
numbers: fetched_today_primary/secondary, checked_ok_primary/
secondary, failed_today, flagged_today, pending_services and
stale_snapshot (failed today or not re-checked in >2 days).
Switching the checked target (primary<->secondary, a curated
`check_url` change, or a curated primary `source_url` change)
re-baselines the snapshot without flagging a change, since hashes
of different pages are not comparable -- except that a
primary->secondary switch keeps the old primary snapshot in
`prev_primary`, and when the primary returns it is compared against
that, so a change during the outage flags instead of vanishing.
JSON-LD volatile keys (reviewCount, ratingValue, dateModified,
image/logo URLs) are stripped before hashing; stored flag diffs are
exact canonical changed lines/tokens, price/limit first, capped at
2,000 chars with diff_truncated marking any omission (the old
page-order windows could truncate the real change away entirely),
and flag excerpts are anchored on the changed lines instead of a
shiftable first-4,000-chars pricing window;
a fetch that shrinks >50% vs its baseline or loses every pricing
hint is a failed check (JS shell/wall), never a new baseline.
Proven-noise changes (full-diff volatile/menu/reorder only, see
classify_change) advance the snapshot without flagging and are
logged to triage-log.json; text-only changes flag with the proof
stored (change_class) for triage to dismiss. The
pending queue supersedes older flags per service, expires flags
older than 30 days (snapshot still held, so still-changed pages
re-flag), auto-resolves on revert, and is sorted by canonical
diff_relevance priority. --limit/--only runs are dry-run unless
--write; --baseline requires --confirm-baseline. Entries with no
snapshot at all have no automated check: they are listed as
`uncovered_ids` in the heartbeat and queued weekly in the
`coverage-review` GitHub issue for manual/agent review.

Safety: source URLs are SSRF-validated (https, no userinfo, host must
resolve to public IPs; every redirect re-validated). A global deadline
bounds the run; partial results are saved.
"""
import argparse, difflib, hashlib, ipaddress, json, os, re, socket, sys, time, zlib
import urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline_mode import old_bot_shadow, pipeline_mode  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from system_improvements import diff_relevance, relevance_reasons
except Exception:  # pragma: no cover - canonical scorer is in-repo
    def diff_relevance(old, new): return 40 if old != new else 0
    def relevance_reasons(old, new): return []
DATA = ROOT / "data"
UA = {"User-Agent": "FreeQuota/1.0 (+https://github.com/Alain314159/freequota)"}
MAX_WORKERS = 12
TIMEOUT_SECONDS = 20
RETRIES = 1
FAIL_THRESHOLD = 0.15
MIN_TEXT_CHARS = 200
MAX_READ_BYTES = 4_000_000
MAX_TEXT_CHARS = 60_000
DEFAULT_DEADLINE = 1500

SKIP_TAGS = {"script", "style", "nav", "header", "footer", "aside", "form",
             "noscript", "svg", "button", "select", "textarea", "iframe",
             "template"}
# JSON-LD counters/timestamps that churn without any limit changing.
# Offers/price fields are deliberately NOT in this set.
VOLATILE_JSON_KEYS = {
    "reviewcount", "ratingcount", "ratingvalue", "bestrating",
    "worstrating", "upvotecount", "downvotecount", "answercount",
    "commentcount", "viewcount", "likecount", "followercount",
    "datemodified", "datepublished", "image", "logo", "thumbnailurl",
}
PENDING_MAX_AGE_DAYS = 30
# v3: copyright lines kept (only the year is noise), plain-counter and
# menu-order normalization, and JSON-LD sequence canonicalisation.
# The bump matters: snapshots stored by older extractors get the
# one-time extractor_migration_unchanged pass instead of flagging
# every formatting-only difference the new extractor produces.
EXTRACTOR_VERSION = 3
BLOCK_TAGS = {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
              "td", "th", "section", "article", "br", "dt", "dd", "figcaption"}

STRONG_MARKERS = ("verify you are human", "are you a robot", "i'm not a robot",
                  "checking your browser", "enable javascript and cookies to continue",
                  "please complete the security check", "complete the captcha",
                  "just a moment...", "attention required! | cloudflare")
WEAK_MARKERS = ("captcha", "recaptcha", "hcaptcha", "turnstile", "access denied",
                "unusual traffic", "bot detection")
SHELL_MARKERS = ("page not found", "404 not found", "this page could not be found",
                 "sign in to continue", "log in to continue", "login required",
                 "not available in your country", "not available in your region",
                 "service unavailable", "under maintenance", "we'll be back soon")
NOISE_LINE = re.compile(
    r"^(home|pricing|features|docs|documentation|blog|login|log in|sign in|sign up|"
    r"get started|contact|about|careers|privacy|terms|cookies?|accept( all)?|"
    r"menu|search|dashboard)$", re.I)
# Copyright lines are NOT dropped whole: only the year / year-range is
# noise, the rest of the line (company, anything else on it) is kept,
# so a price sharing the line can never be masked.
COPYRIGHT_NOISE = [
    (re.compile(r"©\s*\d{4}(?:\s*[-–—]\s*\d{4})?"), "©"),
    (re.compile(r"\(c\)\s*\d{4}(?:\s*[-–—]\s*\d{4})?", re.I), "(c)"),
    (re.compile(r"\b(copyright)\s*(?:©\s*)?\d{4}(?:\s*[-–—]\s*\d{4})?",
                re.I), r"\1"),
]
DATE_NOISE = [
    (re.compile(r"\b(last updated|updated on|as of)\s*:?\s*[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}", re.I), r"\1"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?)?\b"), ""),
    (re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"), ""),
    (re.compile(r"\b\d+\s+(seconds?|minutes?|hours?|days?|weeks?|months?)\s+ago\b", re.I), ""),
    (re.compile(r"\b\d+\s*[hdwm]\s+ago\b", re.I), ""),
    (re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}\s*,\s*\d{4}\b"), ""),
]
PRICE_HINT = re.compile(r"(\$|€|£|\bfree\b|\bplan\b|per month|/mo\b|credits?|requests?|"
                        r"tokens?|limit|quota|tier|pricing|subscription|trial)", re.I)
# Shutdown/closure/removal language is a real change by definition
# (2026-12-24 audit A1): "acme is shutting down soon" used to classify
# as menu/text-only proof noise and auto-advance/dismiss unreviewed.
# It vetoes every auto-dismiss/auto-advance path (tier-0 in
# _change_tier via LIMIT_VETO, triage proof, Gemini dismissal).
SHUTDOWN_VETO = re.compile(
    r"(\bshut\w*|\bclosing\b|\bclosure\b|\bdiscontinu\w*|\bsunset\w*|"
    r"end of life|\bremoved\b|\bremoving\b|no longer|\bdeprecat\w*|"
    r"\bmigrat\w*|export your data|\bceas\w+\s+operations?\b)", re.I)
# A date on a deadline line is the signal, not churn (audit A3):
# "free plan ends 2026-12-31" must not canonicalise equal to a later
# deadline. Dates elsewhere (updated/as-of/blog) stay noise.
DEADLINE_LINE = re.compile(
    r"(\bends?\b|\bdeadline\b|\buntil\b|\bexpir\w*|\bshutdown\b|"
    r"\bdiscontinu\w*|valid through|\bthrough\b.*\b\d{4}\b)", re.I)
# Price/limit veto: a line carrying any of this context is never
# counter-stripped or menu-sorted, however counter-shaped its number
# looks ("100 users included", "1,000 views per month" are limits,
# not social-proof counters). Counter nouns alone (users/views/
# reviews) are deliberately absent: bare "31,632 users joined ..."
# is churn, and only the surrounding limit language vetoes.
LIMIT_VETO = re.compile(
    r"(\$|€|£|\bfree\b|\bplan\b|\bprice\b|\bpricing\b|\blimit\b|\bquota\b|"
    r"\btier\b|\bcredits?\b|\brequests?\b|\btokens?\b|\bsubscription\b|"
    r"\btrial\b|\bcard\b|\bincluded?\b|\bincludes?\b|\bup to\b|"
    r"\bmaximum\b|\bmax\b|\ballowance\b|\bcapacity\b|\bsupports?\b|"
    r"\bseats?\b|\bstorage\b|\bbandwidth\b|\bminutes?\b|\bhours?\b|"
    r"\bgb\b|\btb\b|\bmb\b|\bunlimited\b|\bmonth\b|\bmonthly\b|"
    r"\bannually\b|\byearly\b|per\s+(day|week|month|year|user|seat)|"
    r"/\s*(mo|day|week|month|year)\b|\busd\b|\beur\b|"
    r"\bshut\w*|\bclosing\b|\bclosure\b|\bdiscontinu\w*|\bsunset\w*|"
    r"end of life|\bremoved\b|\bremoving\b|no longer|\bdeprecat\w*|"
    r"\bmigrat\w*|export your data)", re.I)
_COUNTER_NOUNS = (r"users?|views?|reviews?|ratings?|downloads?|"
                  r"subscribers?|followers?|customers?|members?|"
                  r"visitors?|signups?|installs?|likes?|votes?|"
                  r"stars?|forks?|watchers?|teams?|companies|"
                  r"developers?|businesses|organizations?|"
                  r"organisations?|apps?|projects?|websites?|"
                  r"stores?|agencies|creators?")
# Plain-text volatile counters (the JSON-LD ones live in
# VOLATILE_JSON_KEYS). Applied only to lines with no LIMIT_VETO.
COUNTER_NOISE = [
    # "31,632 users joined in the last 7 days" window churn.
    (re.compile(r"\b(joined|signed up|registered) in the last \d+ days\b",
                re.I), r"\1"),
    # "Rated 4.9" / "rating: 4.9/5" (review count handled below).
    (re.compile(r"\b(rated|rating)\s*:?\s*\d+(?:\.\d+)?"
                r"(?:\s*/\s*\d+(?:\.\d+)?)?", re.I), r"\1"),
    (re.compile(r"\b\d+(?:\.\d+)?\s*★"), "★"),
    # "31,632 users", "1.2M views", "9,390 reviews": keep the noun.
    (re.compile(r"\+?\b\d[\d,]*(?:\.\d+)?\s*[kKmMbB]?\+?\s+("
                + _COUNTER_NOUNS + r")\b", re.I), r"\1"),
    # "392 watching" / "1,204 online" presence counters.
    (re.compile(r"\+?\b\d[\d,]*(?:\.\d+)?\s*[kKmMbB]?\+?\s+"
                r"(watching|online)\b", re.I), r"\1"),
    # "Users: 31,632" label-first counters.
    (re.compile(r"\b(" + _COUNTER_NOUNS + r")\s*:\s*\+?[\d,]+"
                r"(?:\.\d+)?\s*[kKmMbB]?\+?", re.I), r"\1:"),
]


def strip_volatile(obj):
    """Recursively drop volatile JSON-LD keys (counters, timestamps,
    image/logo URLs); pricing/offers data is kept."""
    if isinstance(obj, dict):
        return {k: strip_volatile(v) for k, v in obj.items()
                if k.lower() not in VOLATILE_JSON_KEYS}
    if isinstance(obj, list):
        return [strip_volatile(v) for v in obj]
    return obj


_VOLATILE_RE = re.compile(
    r'"(?:' + "|".join(sorted(VOLATILE_JSON_KEYS)) +
    r')"\s*:\s*(?:"[^"]*"|[\d.]+|true|false|null)\s*,?', re.I)


_JSON_DECODER = json.JSONDecoder()


def _split_json_values(s: str):
    """Parse s as a sequence of JSON values plus trailing text.

    Pre-v2 snapshots glued every JSON-LD block (and sometimes the
    page title / following visible text) onto ONE line:
    ``{...Organization...}{...FAQPage...}`` or ``Title {...}``.
    json.loads() rejects that ("Extra data"), so the old code fell
    back to regex stripping and the compact, original-key-order text
    never compared equal to the canonical spaced/sorted extraction
    -- the 2026-12-19 re-flag flood (234 flags, 231 pending).
    Returns (values, trailing) or None if no JSON value parses.
    """
    values, idx, n = [], 0, len(s)
    while idx < n:
        while idx < n and s[idx] in " \t":
            idx += 1
        if idx >= n or s[idx] not in "{[":
            break
        try:
            value, end = _JSON_DECODER.raw_decode(s, idx)
        except ValueError:
            break
        if not isinstance(value, (dict, list)):
            break
        values.append(value)
        idx = end
    if not values:
        return None
    return values, s[idx:].strip()


def _canonical_json_lines(values) -> list:
    return [json.dumps(strip_volatile(v), sort_keys=True,
                       ensure_ascii=False) for v in values]


def strip_volatile_text(text: str) -> str:
    """Remove volatile JSON keys from stored/extracted text.

    Lines that parse as JSON -- including a glued sequence of JSON
    values, JSON after a title prefix, and JSON with trailing
    visible text -- are cleaned structurally and re-emitted
    canonically, one value per line (so key order/spacing/gluing
    cannot flag); other lines get a targeted regex removal. Used
    both at extraction time and to compare pre-fix snapshots
    against new hashes (migration: no flag flood).
    """
    out = []
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped[:1] in "{[":
            split = _split_json_values(stripped)
            if split:
                values, trailing = split
                out.extend(_canonical_json_lines(values))
                if trailing:
                    out.append(_VOLATILE_RE.sub("", trailing))
                continue
        else:
            # Embedded JSON-LD: "Page Title {\"@context\":...}".
            # Only accept a strict-JSON span that looks like
            # structured data, never a brace snippet in prose/code.
            done = False
            for match in re.finditer(r'\{\s*"|\[\s*\{', stripped):
                start = match.start()
                if start == 0:
                    continue
                split = _split_json_values(stripped[start:])
                if not split:
                    continue
                values, trailing = split
                span = stripped[start:start + 400]
                if "@context" in span or "@type" in span \
                        or len(stripped) - start >= 200:
                    prefix = stripped[:start].strip(" |·-")
                    if prefix:
                        out.append(prefix)
                    out.extend(_canonical_json_lines(values))
                    if trailing:
                        out.append(_VOLATILE_RE.sub("", trailing))
                    done = True
                    break
            if done:
                continue
        out.append(_VOLATILE_RE.sub("", line))
    return "\n".join(out)


def is_bare_limit_line(line) -> bool:
    """Short label line with a small plain number ("100 users"):
    limit-shaped, never counter noise (audit A3). Shared by
    canonicalisation, volatile proof and triage."""
    if not line or len(line.split()) > 3:
        return False
    if re.search(r"\b(watching|online|rated|rating)\b", line, re.I):
        return False  # presence/rating counters, never limits
    return any(int(n) < 10000 for n in
               re.findall(r"(?<![\d,.])\d+(?![\d,.])", line))


def _clean_line(line: str) -> str:
    """Per-line noise normalization shared by extraction and by the
    canonical comparison of pre-fix snapshots: copyright year/range,
    dates, and plain counters -- the last only when the line carries
    no price/limit veto context."""
    for pat, repl in COPYRIGHT_NOISE:
        line = pat.sub(repl, line)
    if not DEADLINE_LINE.search(line):
        for pat, repl in DATE_NOISE:
            line = pat.sub(repl, line)
    # Bare short label lines with a small plain number ("100 users"
    # -> "50 users") are limit-shaped, not churn (audit A3): never
    # strip that number. Counter churn is a sentence, or a large/
    # formatted count ("1,240,583 views"), and still strips.
    short_limit = is_bare_limit_line(line)
    if not LIMIT_VETO.search(line) and not short_limit:
        for pat, repl in COUNTER_NOISE:
            line = pat.sub(repl, line)
    # Decorative arrows churn (\u2197 -> \u2192) without content change.
    line = re.sub(r"[\u2190-\u21ff\u27a1\ufe0f]", " ", line)
    return re.sub(r"\s+", " ", line).strip(" |·-")


_BARE_LEGAL = {"©", "(c)", "copyright", "© copyright", "copyright ©",
               "all rights reserved", "© all rights reserved",
               "copyright all rights reserved"}


def _is_bare_legal(line: str) -> bool:
    return line.lower().strip(" .") in _BARE_LEGAL


def _is_menu_line(line: str) -> bool:
    """Short label lines only: no digits, no currency, no sentence
    punctuation, no price/limit language. Plan names next to values
    ("Free plan" / "100 requests") never qualify, so sorting menu
    runs cannot mask a value swap between plans."""
    words = line.split()
    return (2 <= len(words) <= 5 and len(line) <= 48
            and not any(ch.isdigit() for ch in line)
            and not re.search(r"[$€£.!?:;()\[\]{}<>\"']", line)
            and not LIMIT_VETO.search(line))


def _sort_menu_runs(lines: list) -> list:
    """Sort runs of >=3 consecutive menu-label lines: menu/feature
    lists reorder (A/B tests, CMS edits) without content changing.
    Anything else keeps its exact position."""
    out, run = [], []

    def flush():
        if len(run) >= 3:
            out.extend(sorted(run, key=str.lower))
        else:
            out.extend(run)
        run.clear()

    for line in lines:
        if _is_menu_line(line):
            run.append(line)
        else:
            flush()
            out.append(line)
    flush()
    return out


def _is_pure_legal(line: str) -> bool:
    """Copyright/legal boilerplate with no pricing content.

    Pre-v3 extraction dropped these lines whole; v3 keeps the
    remainder after the year. Canonical comparison drops them on
    BOTH sides so old snapshots (line absent) compare equal to a
    fresh extraction (line present) instead of re-flagging. A legal
    line carrying a price/limit/digit is kept: it must never mask
    a real change sharing the line.
    """
    lowered = line.lower()
    if not (lowered.startswith(("©", "(c)", "copyright"))
            or "all rights reserved" in lowered):
        return False
    # Years/year-ranges are legal noise wherever they sit on the
    # line ("Copyright © Litmap Limited. 2016-2026. ..."); any
    # other digit, a currency amount, or price/limit language
    # (word-bounded: a company called "... Limited" is not a
    # limit) keeps the line.
    without_years = re.sub(r"\b\d{4}(?:\s*[-–—]\s*\d{4})?\b", "", line)
    return not (any(ch.isdigit() for ch in without_years)
                or re.search(r"[$€£]", line)
                or LIMIT_VETO.search(line))


def canonical_for_compare(text: str) -> str:
    # Mirror extraction's per-line drops/normalization exactly, so a
    # snapshot stored before counter/menu/copyright normalization
    # compares equal to a fresh extraction instead of flag-flooding:
    # NOISE_LINE labels and <2-char lines are dropped by extraction
    # (keeping them here only manufactures diffs vs stored text),
    # consecutive duplicates are deduped, and pure legal lines are
    # dropped (see _is_pure_legal).
    lines = []
    for raw in strip_volatile_text(text or "").splitlines():
        if NOISE_LINE.match(raw.strip()):
            continue
        line = _clean_line(raw.strip())
        if len(line) >= 2 and not _is_bare_legal(line) \
                and not _is_pure_legal(line):
            lines.append(line.lower())
    dedup = [l for i, l in enumerate(lines)
             if i == 0 or l != lines[i - 1]]
    return "\n".join(_sort_menu_runs(dedup))


def _norm_tokens(text):
    # Alphanumeric/currency tokens only: JSON punctuation and spacing
    # (compact v1 JSON-LD vs canonical spaced) must not count as
    # change. Formatting variants of the same amount must tokenise
    # identically or the migration veto fires on pure reformatting
    # (real cases: hidden FAQ "$48" vs visible "$ 48" on saner-ai;
    # breadcrumb '"position":2,' -> token "2," vs sorted
    # '"position": 2}' -> token "2" on recall).
    cleaned = "\n".join(
        _clean_line(l) for l in strip_volatile_text(text or "").splitlines())
    cleaned = re.sub(r"([$€£])\s+(?=\d)", r"\1", cleaned.lower())
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", cleaned)  # 1,000 == 1000
    tokens = set()
    for tok in re.findall(r"[$€£]?[a-z0-9][a-z0-9.,/%-]*", cleaned):
        tok = tok.rstrip(".,/%-")
        # 12.00 == 12, 12.50 == 12.5 (amount formatting, not a change)
        tok = re.sub(r"(\d)\.0+$", r"\1", tok)
        tok = re.sub(r"(\.\d*?)0+$", r"\1", tok)
        if tok:
            tokens.add(tok)
    return tokens


def extractor_migration_unchanged(old_text: str, new_text: str) -> bool:
    """One-time migration across extractor versions.

    Newer extractors exclude hidden/template content, canonicalise
    JSON-LD, keep copyright remainders and strip counters, so their
    text legitimately differs from older snapshots on most pages
    (a naive hash compare flagged 407/627 in CI; the v3 formatting
    changes re-flagged 234). Treat an old->new pair as unchanged
    only when the new text is essentially a subset of the old
    (containment >=85% of new tokens) AND no pricing-context token
    changed: any digit-bearing token appearing on a pricing-hint
    line, or a currency amount disappearing from one, vetoes the
    migration and the page flags normally. This can only ever
    apply once per entry, because the upgraded snapshot records
    the current extractor_version.
    """
    if not old_text or not new_text:
        return False
    old_tokens, new_tokens = _norm_tokens(old_text), _norm_tokens(new_text)
    if not new_tokens:
        return False
    containment = len(old_tokens & new_tokens) / len(new_tokens)
    if containment < 0.85:
        return False
    def pricing_tokens(text):
        # LIMIT_VETO lines ("100 users included") are limit-bearing
        # even without a PRICE_HINT word: same veto as elsewhere.
        lines = [l for l in strip_volatile_text(text).splitlines()
                 if PRICE_HINT.search(l) or LIMIT_VETO.search(l)]
        return _norm_tokens("\n".join(lines))
    old_pricing, new_pricing = pricing_tokens(old_text), pricing_tokens(new_text)
    # Veto on limit-shaped tokens that APPEAR (a new number/amount on a
    # pricing line is exactly a possible limit change) and on currency
    # amounts that DISAPPEAR (a removed paid/free amount). Plain
    # numbers only removed are hidden-chrome duplicates v2 dropped.
    appeared = new_pricing - old_pricing
    if any(any(ch.isdigit() for ch in t) for t in appeared):
        return False
    disappeared_amounts = {t for t in old_pricing - new_pricing
                           if t[:1] in "$€£"}
    return not disappeared_amounts


def clean_jsonld(raw: str) -> str:
    split = _split_json_values((raw or "").strip())
    if split:
        values, trailing = split
        lines = _canonical_json_lines(values)
        if trailing:
            lines.append(_VOLATILE_RE.sub(
                "", re.sub(r"\s+", " ", trailing)).strip())
        return "\n".join(l for l in lines if l)
    return _VOLATILE_RE.sub("", re.sub(r"\s+", " ", raw)).strip()


class TextExtractor(HTMLParser):
    """Linear-time visible-text extraction, one line per block.

    Skip state is a tag stack (not a bare counter) so malformed or
    unmatched end tags cannot leak nav/script text into the hash, and
    hidden / display:none / <template> content is excluded. JSON-LD is
    kept but cleaned of volatile keys before it can flag.
    """
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.buf, self.skip_stack = [], [], []
        self.keep_script, self.script_buf = False, []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        style = (attr.get("style") or "").replace(" ", "").lower()
        hidden = "hidden" in attr or "display:none" in style \
            or "visibility:hidden" in style
        if tag == "script" and not self.skip_stack:
            self.keep_script = "ld+json" in (attr.get("type") or "")
            self.script_buf = []
            if not self.keep_script:
                self.skip_stack.append(tag)
        elif tag in SKIP_TAGS or hidden:
            self.skip_stack.append(tag)
        if tag in BLOCK_TAGS and not self.skip_stack:
            self._flush()

    def handle_endtag(self, tag):
        if tag == "script" and self.keep_script:
            cleaned = clean_jsonld("".join(self.script_buf))
            self.keep_script, self.script_buf = False, []
            if cleaned:
                self._flush()
                self.lines.append(cleaned)
        elif tag in self.skip_stack:
            # Pop through the matching open tag; unclosed inner skipped
            # elements do not swallow the rest of the page.
            while self.skip_stack:
                if self.skip_stack.pop() == tag:
                    break
        if tag in BLOCK_TAGS and not self.skip_stack:
            self._flush()

    def handle_data(self, data):
        if self.keep_script:
            self.script_buf.append(data)
        elif not self.skip_stack:
            self.buf.append(data)

    def _flush(self):
        line = re.sub(r"\s+", " ", " ".join(self.buf)).strip()
        self.buf = []
        if line:
            self.lines.append(line)

    def text(self):
        self._flush()
        return "\n".join(self.lines)

def normalize_lines(raw: str) -> str:
    out = []
    for line in strip_volatile_text(raw).splitlines():
        line = line.strip()
        if not line or NOISE_LINE.match(line):
            continue
        line = _clean_line(line)
        if len(line) >= 2 and not _is_bare_legal(line):
            out.append(line)
    # drop consecutive duplicates (menus/A-B repeats), then make
    # menu-label order irrelevant (see _sort_menu_runs for the veto)
    dedup = [l for i, l in enumerate(out) if i == 0 or l != out[i - 1]]
    text = "\n".join(_sort_menu_runs(dedup))
    if len(text) > MAX_TEXT_CHARS:
        # Truncate at a line boundary: a cap cutting a JSON-LD line
        # mid-string stores unparseable text that can never compare
        # canonically equal again (perpetual re-flag). A single line
        # longer than the cap is kept truncated (dropping it would
        # empty the page); its hash is at least deterministic.
        cut = text[:MAX_TEXT_CHARS]
        text = cut.rsplit("\n", 1)[0] if "\n" in cut else cut
    return text


def extract_text(html: str) -> str:
    p = TextExtractor()
    try:
        p.feed(html)
        p.close()
    except Exception:
        pass
    return normalize_lines(p.text())


def pricing_excerpt(text: str, limit: int = 4000) -> str:
    lines = [l for l in text.splitlines() if PRICE_HINT.search(l)]
    excerpt = "\n".join(lines)[:limit]
    return excerpt or text[:limit]


def legacy_hash_text(html: str) -> str:
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


# --- SSRF-safe fetching -------------------------------------------------
_dns_cache: dict[str, bool] = {}

def host_is_public(host: str) -> bool:
    if host in _dns_cache:
        return _dns_cache[host]
    ok = False
    try:
        ip = ipaddress.ip_address(host)
        ok = ip.is_global
    except ValueError:
        if host == "localhost" or host.endswith((".local", ".internal", ".lan")):
            ok = False
        else:
            try:
                infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
                # 198.18.0.0/15 = fake-IP proxy DNS in some sandboxes;
                # real CI DNS returns true addresses, private stays blocked.
                ok = bool(infos) and all(
                    ipaddress.ip_address(i[4][0]).is_global
                    or ipaddress.ip_address(i[4][0]) in ipaddress.ip_network("198.18.0.0/15")
                    for i in infos)
            except Exception:
                ok = False
    _dns_cache[host] = ok
    return ok


def validate_url(url: str) -> str | None:
    try:
        u = urllib.parse.urlsplit(url)
    except Exception:
        return "unparseable URL"
    if u.scheme != "https":
        return f"non-https URL: {u.scheme}"
    if u.username or u.password:
        return "URL with userinfo rejected"
    if not u.hostname:
        return "URL without host"
    if not host_is_public(u.hostname):
        return f"host not public: {u.hostname}"
    return None


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        reason = validate_url(newurl)
        if reason:
            raise urllib.error.URLError(f"unsafe redirect: {reason}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(SafeRedirect)

_TEXT_CONTENT_TYPES = ("text/html", "text/plain",
                       "application/xhtml+xml")


def binary_ratio(text: str) -> float:
    """Fraction of control/binary chars (tab/newline/CR excluded)."""
    if not text:
        return 0.0
    bad = sum(1 for ch in text
              if ch not in "\t\n\r" and not ch.isprintable())
    return bad / len(text)


def looks_binary(text: str) -> bool:
    # Audit A4: compressed/binary bodies decoded with "ignore" kept
    # control bytes, became garbage snapshots that churn hashes and
    # can never prove noise. >1% control chars (or any NUL) is not
    # page text; treat as fetch failure, snapshot held.
    return "\x00" in text or binary_ratio(text) > 0.01


def _decode_body(raw: bytes, headers) -> str:
    ctype = (headers.get_content_type()
             if hasattr(headers, "get_content_type") else None)
    if ctype and ctype not in _TEXT_CONTENT_TYPES \
            and not ctype.startswith("text/"):
        raise ValueError(f"non-text content-type: {ctype}")
    encoding = (headers.get("Content-Encoding") or "").lower()
    if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
        # decompressobj tolerates the MAX_READ_BYTES truncation a
        # plain gzip.decompress would reject wholesale.
        raw = zlib.decompressobj(31).decompress(raw, MAX_READ_BYTES)
    elif "deflate" in encoding:
        try:
            raw = zlib.decompressobj().decompress(raw, MAX_READ_BYTES)
        except zlib.error:
            raw = zlib.decompressobj(-zlib.MAX_WBITS).decompress(
                raw, MAX_READ_BYTES)
    charset = (headers.get_content_charset()
               if hasattr(headers, "get_content_charset") else None) \
        or "utf-8"
    text = raw.decode(charset, "ignore")
    if looks_binary(text):
        raise ValueError(
            f"binary/garbage body: {binary_ratio(text):.1%} "
            f"control chars (content-type {ctype or 'unknown'})")
    return text


def fetch_html(url: str) -> str:
    reason = validate_url(url)
    if reason:
        raise ValueError(reason)
    last = None
    for attempt in range(RETRIES + 1):
        try:
            req = urllib.request.Request(
                url, headers={**UA, "Accept-Encoding": "gzip"})
            with _opener.open(req, timeout=TIMEOUT_SECONDS) as r:
                raw = r.read(MAX_READ_BYTES)
                return _decode_body(raw, r.headers)
        except Exception as e:
            last = e
            if attempt < RETRIES:
                time.sleep(1)
    raise last


def rejection_reason(text: str) -> str | None:
    if looks_binary(text):
        return (f"binary/garbage text: {binary_ratio(text):.1%} "
                f"control chars; snapshot held")
    if len(text) < MIN_TEXT_CHARS:
        return f"shell page: only {len(text)} chars of visible text"
    lowered = text.lower()
    for m in STRONG_MARKERS:
        if m in lowered:
            return f"captcha/challenge page: {m!r}"
    if len(text) < 2000:
        for m in WEAK_MARKERS + SHELL_MARKERS:
            if m in lowered:
                return f"shell/error page: {m!r} on short page"
    # Error/login shell with HTTP 200: marker dominates the page head.
    head = lowered[:400]
    for m in SHELL_MARKERS:
        if m in head and len(text) < 5000:
            return f"error/login shell: {m!r}"
    return None


def _fetch_checked(url: str):
    """Fetch+extract+hash one URL. Returns ((text, digest, legacy), None)
    or (None, error). Same acceptance rules for primary and secondary."""
    try:
        page = fetch_html(url)
    except Exception as e:
        return None, f"fetch failed: {e}"
    text = extract_text(page)
    reason = rejection_reason(text)
    if reason:
        return None, reason
    digest = hashlib.sha256(text.lower().encode()).hexdigest()
    legacy = hashlib.sha256(legacy_hash_text(page).encode()).hexdigest()
    return (text, digest, legacy), None


def check_one(service: dict):
    """Primary source_url first; check_url only if the primary fails.

    Returns (id, fetched, error); fetched is
    (text, digest, legacy, check_kind, checked_url, primary_error),
    where primary_error is set only for a secondary success (so the
    flag/log can say why the weaker signal was used).
    """
    if not service.get("id") or not (service.get("source_url") or service.get("url")):
        return service.get("id") or "<missing-id>", None, "malformed service entry: missing id/url"
    primary_url = service.get("source_url") or service["url"]
    fetched, error = _fetch_checked(primary_url)
    if fetched:
        return service["id"], (*fetched, "primary", primary_url, None), None
    check_url = service.get("check_url")
    if isinstance(check_url, str) and check_url and check_url != primary_url:
        fetched, secondary_error = _fetch_checked(check_url)
        if fetched:
            return service["id"], (*fetched, "secondary", check_url, error), None
        return service["id"], None, (
            f"primary failed ({error}); secondary check_url failed ({secondary_error})")
    return service["id"], None, error


def coverage_counts(services: list, snapshots: dict):
    """(primary, secondary, uncovered_ids) from stored snapshots.

    An entry is covered iff it has a snapshot hash; its kind is the
    snapshot's check_kind (absent = legacy primary snapshot). No
    snapshot = no automated check has ever succeeded for it.
    """
    primary = secondary = 0
    uncovered = []
    for s in services:
        snap = snapshots.get(s["id"], {})
        if snap.get("hash"):
            if snap.get("check_kind") == "secondary":
                secondary += 1
            else:
                primary += 1
        else:
            uncovered.append(s["id"])
    return primary, secondary, uncovered


DIFF_FORMAT = "exact-canonical-v1"
_DIFF_TRUNCATED_MARKER = "… (more changes truncated)"
_DIFF_LINE_MAX = 320      # lines up to this are shown whole, literally
_DIFF_UNIT_MAX = 900      # one changed line/pair never eats the budget


def _canonical_lines(text: str) -> list:
    return canonical_for_compare(text).splitlines() if text else []


def _change_tier(*lines) -> int:
    """0 = price/limit language, 1 = digit-bearing, 2 = other.

    Price/limit units are emitted first, so a banner inserted at the
    top of the page can never push the real price change out of the
    stored diff budget (the shifted-window failure that made both
    AI backtests label real changes as noise).
    """
    text = " ".join(l for l in lines if l)
    if LIMIT_VETO.search(text) or PRICE_HINT.search(text):
        return 0
    if any(ch.isdigit() for ch in text):
        return 1
    return 2


def _pair_changed_lines(olds: list, news: list) -> list:
    """Pair deleted/inserted lines inside one diff block.

    Equal counts pair by position (the usual line edit). Unequal
    counts pair by token overlap when the block is small enough for
    that to stay cheap; huge redesign blocks pair by position and
    leave the rest unpaired. Pairing only affects presentation:
    every changed line is still emitted (or truncation is marked).
    """
    if not olds:
        return [(None, n) for n in news]
    if not news:
        return [(o, None) for o in olds]
    if len(olds) == len(news) or len(olds) * len(news) > 4096:
        pairs = list(zip(olds, news))
        pairs += [(o, None) for o in olds[len(news):]]
        pairs += [(None, n) for n in news[len(olds):]]
        return pairs
    old_sets = [set(o.split()) for o in olds]
    new_sets = [set(n.split()) for n in news]
    scored = []
    for i, oset in enumerate(old_sets):
        for j, nset in enumerate(new_sets):
            union = oset | nset
            score = len(oset & nset) / len(union) if union else 0
            if score >= 0.45:
                scored.append((-score, i, j))
    used_old, used_new, pairs = set(), set(), []
    for _score, i, j in sorted(scored):
        if i not in used_old and j not in used_new:
            used_old.add(i)
            used_new.add(j)
            pairs.append((i, j, olds[i], news[j]))
    pairs += [(i, len(news), o, None)
              for i, o in enumerate(olds) if i not in used_old]
    pairs += [(len(olds), j, None, n)
              for j, n in enumerate(news) if j not in used_new]
    pairs.sort(key=lambda p: (p[0], p[1]))
    return [(o, n) for _i, _j, o, n in pairs]


def _changed_units(old_lines: list, new_lines: list) -> list:
    """Changed line units in page order, from canonical lines.

    Diffing canonical text (not raw) is the point: JSON-LD key
    reordering/spacing, volatile counters, menu order, copyright
    years and whitespace are already proven noise by
    canonical_for_compare, so they cannot flood or shift the stored
    diff. What remains is exactly the change that raised the flag,
    with the price/limit veto intact (canonicalisation never strips
    a number carrying price/limit context).
    """
    units = []
    matcher = difflib.SequenceMatcher(a=old_lines, b=new_lines,
                                      autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        for old_line, new_line in _pair_changed_lines(
                old_lines[i1:i2], new_lines[j1:j2]):
            units.append({
                "old": old_line, "new": new_line, "order": len(units),
                "tier": _change_tier(old_line, new_line),
            })
    return units


# --- full-diff noise proof -------------------------------------------
# The stored diff snippet is capped, so a truncated snippet can never
# prove noise by itself -- that deadlocked 45/143 queued flags on
# 2026-12-23 (rules AND Gemini both refuse truncated evidence, the
# snapshot never advances, the diff only grows). The proof must be
# computed on the FULL canonical diff at flag time, before capping,
# and stored as change_class + unit stats. Classes:
#   volatile/menu/reorder: proven noise; check.py advances the
#     snapshot without flagging (auto_advanced_noise, logged).
#   text-only: no price/limit/digit/JSON signal anywhere in the
#     full diff; flagged, but triage.py dismisses it on the proof
#     (auditable) and the snapshot then advances via hash suppression.
#   digit/price: signal present; human/Gemini judgement required.
AUTO_ADVANCE_CLASSES = ("volatile", "menu", "reorder")
PROOF_NOISE_CLASSES = AUTO_ADVANCE_CLASSES + ("text-only",)
_VOLATILE_TOKEN = re.compile(
    r"(reviewcount|ratingcount|ratingvalue|upvotecount|downvotecount|"
    r"answercount|commentcount|viewcount|likecount|followercount|"
    r"datemodified|datepublished|thumbnailurl)", re.I)
_DATE_TOKEN = re.compile(
    r"^(\d{4}-\d{2}-\d{2}([t ]\d{2}:\d{2}(:\d{2})?)?|\d{1,2}/\d{1,2}/\d{2,4}|"
    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?|"
    r"\d{1,2},?|\d{4})$", re.I)
_COUNTER_CONTEXT = re.compile(
    r"(\u00a9|\bcopyright\b|\bupdated\b|\bago\b|\bjoined\b|\brated\b|"
    r"\bwatching\b|\bonline\b|"
    r"\b(users?|views?|reviews?|ratings?|stars?|votes?|downloads?|"
    r"subscribers?|followers?|customers?|members?|visitors?|signups?|"
    r"installs?|likes?|forks?|watchers?|teams?|companies|developers?|"
    r"businesses|organizations?|apps?|projects?|websites?)\b|"
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b)",
    re.I)


def is_noise_token(tok):
    """Volatile counter/date/URL token (shared with triage.py)."""
    bare = tok.strip('",:{}[]()')
    return bool(_VOLATILE_TOKEN.search(bare) or _DATE_TOKEN.match(bare)
                or re.fullmatch(r"\d{4}\s*[-\u2013\u2014]\s*\d{4}", bare)
                or bare in ("\u00a9", "(c)")
                or re.fullmatch(r"[\d,]+(\.\d+)?[kKmMbB]?\+?", bare)
                or _COUNTER_CONTEXT.search(bare)
                or bare.lower() in ("today", "yesterday", "updated",
                                    "last", "days")
                or re.fullmatch(r"https?://\S+", bare))


def classify_change(old_lines, new_lines):
    """(change_class, stats) from the FULL canonical diff.

    Never derived from the capped snippet: truncation cannot block
    or fake the proof. Any price/limit veto, digit, or JSON line
    demotes the class to digit/price (kept for judgement)."""
    from collections import Counter
    units = _changed_units(old_lines, new_lines)
    stats = {"changed_units": len(units),
             "price_units": sum(u["tier"] == 0 for u in units),
             "digit_units": sum(u["tier"] == 1 for u in units),
             "text_units": sum(u["tier"] == 2 for u in units)}
    if not units:
        return "none", stats
    lines = [l for u in units for l in (u["old"], u["new"]) if l]
    text = " ".join(lines)
    if stats["price_units"]:
        return "price", stats
    jsonish = any(l.lstrip()[:1] in "{[" or '"@' in l for l in lines)
    if stats["digit_units"]:
        # Audit A7: counter context must be in the SAME unit as each
        # changed number. Context anywhere in the diff let a bare
        # "100"->"50" limit line ride along with ordinary counter
        # churn ("31,632 users joined") into volatile auto-advance.
        def unit_is_counter_noise(u):
            unit_text = " ".join(l for l in (u["old"], u["new"]) if l)
            changed = (set((u["old"] or "").split())
                       ^ set((u["new"] or "").split()))
            if is_bare_limit_line(u["old"]) or \
                    is_bare_limit_line(u["new"]):
                return False
            return bool(changed) and all(
                is_noise_token(t) for t in changed) and bool(
                _COUNTER_CONTEXT.search(unit_text)
                or _VOLATILE_TOKEN.search(unit_text))
        if not jsonish and all(
                unit_is_counter_noise(u) for u in units
                if u["tier"] == 1):
            return "volatile", stats
        return "digit", stats
    # Tier-2 only: no veto/hint language, no digits anywhere.
    if jsonish:
        return "digit", stats  # structured-data edit: judgement
    old_tokens = Counter(t for u in units if u["old"]
                         for t in u["old"].split())
    new_tokens = Counter(t for u in units if u["new"]
                         for t in u["new"].split())
    if old_tokens == new_tokens:
        return "reorder", stats
    if all(_is_menu_line(l) for l in lines):
        return "menu", stats
    return "text-only", stats


def _cap_display(text: str, cap: int):
    """(text, abbreviated) -- a single giant token (binary garbage,
    data URI) must not eat the whole diff budget. Abbreviation is
    price-aware: head + segment around the first price/limit token
    + tail, so a price in the middle of a giant changed span is
    never the part elided."""
    if len(text) <= cap:
        return text, False
    match = None
    for m in re.finditer(r"\S+", text):
        if LIMIT_VETO.search(m.group()) or PRICE_HINT.search(m.group()):
            match = m
            break
    if match is None:
        half = max(10, (cap - 1) // 2)
        return text[:half] + "…" + text[-half:], True
    third = max(10, (cap - 2) // 3)
    start = max(0, match.start() - third // 2)
    segment = text[start:start + third]
    return (text[:third] + "…" + segment + "…" + text[-third:]), True


def _token_windows(old_line: str, new_line: str, max_chars: int):
    """Exact changed-token windows inside a long line pair.

    Every changed token is shown literally with up to 4 tokens of
    context; unchanged context between windows is elided with ….
    If the windows themselves exceed max_chars, price/limit windows
    win and the omission is reported (incomplete=True) so triage
    can never auto-dismiss on partial evidence.
    """
    old_tokens, new_tokens = old_line.split(), new_line.split()
    matcher = difflib.SequenceMatcher(a=old_tokens, b=new_tokens,
                                      autojunk=False)
    changes = [(i1, i2, j1, j2)
               for tag, i1, i2, j1, j2 in matcher.get_opcodes()
               if tag != "equal"]
    if not changes:
        text, abbr = _cap_display(old_line, max_chars)
        return "- " + text, abbr
    windows = []
    for i1, i2, j1, j2 in changes:
        win = [max(0, i1 - 4), min(len(old_tokens), i2 + 4),
               max(0, j1 - 4), min(len(new_tokens), j2 + 4),
               _change_tier(" ".join(old_tokens[i1:i2]),
                            " ".join(new_tokens[j1:j2]))]
        if windows and win[0] <= windows[-1][1] and win[2] <= windows[-1][3]:
            prev = windows[-1]
            prev[1] = max(prev[1], win[1])
            prev[3] = max(prev[3], win[3])
            prev[4] = min(prev[4], win[4])
        else:
            windows.append(win)
    rendered = []
    for order, (oi1, oi2, nj1, nj2, tier) in enumerate(windows):
        old_win = " ".join(old_tokens[oi1:oi2])
        new_win = " ".join(new_tokens[nj1:nj2])
        if oi1:
            old_win = "… " + old_win
        if oi2 < len(old_tokens):
            old_win += " …"
        if nj1:
            new_win = "… " + new_win
        if nj2 < len(new_tokens):
            new_win += " …"
        old_win, abbr_old = _cap_display(old_win, 440)
        new_win, abbr_new = _cap_display(new_win, 440)
        rendered.append((tier, order,
                         f"- {old_win}\n+ {new_win}",
                         abbr_old or abbr_new))
    total = sum(len(r[2]) + 1 for r in rendered)
    if total <= max_chars:
        return ("\n".join(r[2] for r in rendered),
                any(r[3] for r in rendered))
    selected, used = [], 0
    for tier, order, text, abbr in sorted(rendered):
        if used + len(text) + 1 <= max_chars or not selected:
            selected.append((order, text, abbr))
            used += len(text) + 1
    selected.sort()
    return ("\n".join(t for _o, t, _a in selected),
            len(selected) < len(rendered)
            or any(a for _o, _t, a in selected))


def _interesting_windows(line: str, sign: str, max_chars: int):
    """Windows around price/limit/digit tokens of a long inserted or
    deleted line, so a price at the end of a giant line is stored
    literally instead of the line's first characters. Always
    incomplete evidence: the rest of the changed line is elided."""
    tokens = line.split()
    hits = [i for i, tok in enumerate(tokens)
            if LIMIT_VETO.search(tok) or PRICE_HINT.search(tok)
            or any(ch.isdigit() for ch in tok)]
    if not hits:
        text, _abbr = _cap_display(line, max_chars - 2)
        return f"{sign} {text}", True
    spans = []
    for i in hits:
        span = [max(0, i - 3), min(len(tokens), i + 4),
                _change_tier(tokens[i])]
        if spans and span[0] <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], span[1])
            spans[-1][2] = min(spans[-1][2], span[2])
        else:
            spans.append(span)
    rendered = []
    for order, (a, b, tier) in enumerate(spans):
        win = " ".join(tokens[a:b])
        if a:
            win = "… " + win
        if b < len(tokens):
            win += " …"
        win, _abbr = _cap_display(win, 440)
        rendered.append((tier, order, win))
    selected, used = [], 2
    for tier, order, win in sorted(rendered):
        if used + len(win) + 3 <= max_chars or not selected:
            selected.append((order, win))
            used += len(win) + 3
    selected.sort()
    return f"{sign} " + " … ".join(w for _o, w in selected), True


def _render_unit(unit: dict, max_chars: int = _DIFF_UNIT_MAX):
    """(text, incomplete) for one changed line unit."""
    old_line, new_line = unit["old"], unit["new"]
    if old_line is not None and new_line is not None:
        if len(old_line) <= _DIFF_LINE_MAX \
                and len(new_line) <= _DIFF_LINE_MAX:
            return f"- {old_line}\n+ {new_line}", False
        return _token_windows(old_line, new_line, max_chars)
    line, sign = (old_line, "-") if old_line is not None else (new_line, "+")
    if len(line) <= _DIFF_LINE_MAX:
        return f"{sign} {line}", False
    return _interesting_windows(line, sign, max_chars)


def _exact_diff_lines(old_lines: list, new_lines: list, limit: int):
    """(diff_text, truncated, omitted_stats) -- price/limit units
    first, then digit-bearing, then the rest, page order inside
    each tier. truncated=True whenever any changed unit/window was
    omitted or abbreviated. omitted_signal=False means every
    price/digit unit is shown in full, so the unseen remainder is
    provably signal-free text (see classify_change)."""
    if old_lines == new_lines:
        return "(no token diff after normalization)", False, {
            "omitted_units": 0, "omitted_signal": False}
    units = _changed_units(old_lines, new_lines)
    rendered = []
    for unit in units:
        text, incomplete = _render_unit(unit)
        rendered.append((unit["tier"], unit["order"], text, incomplete))
    rendered.sort(key=lambda r: (r[0], r[1]))
    total = sum(len(r[2]) + 1 for r in rendered)
    complete = total <= limit and not any(r[3] for r in rendered)
    budget = limit if complete else limit - len(_DIFF_TRUNCATED_MARKER) - 1
    selected, used = [], 0  # indices into rendered
    for idx, (_tier, _order, text, _inc) in enumerate(rendered):
        if used + len(text) + (1 if selected else 0) <= budget:
            selected.append(idx)
            used += len(text) + (1 if len(selected) > 1 else 0)
    truncated = len(selected) < len(rendered) \
        or any(rendered[i][3] for i in selected)
    omitted = [r for i, r in enumerate(rendered)
               if i not in set(selected)]
    omitted_signal = any(r[0] < 2 for r in omitted) or any(
        rendered[i][3] and rendered[i][0] < 2 for i in selected)
    if not selected:  # limit smaller than one unit: keep its head
        text, _inc = _cap_display(rendered[0][2], max(20, budget))
        out = text + "\n" + _DIFF_TRUNCATED_MARKER
        return out[:limit], True, {
            "omitted_units": len(rendered) - 1,
            "omitted_signal": any(r[0] < 2 for r in rendered)}
    out = "\n".join(rendered[i][2] for i in selected)
    if truncated:
        out = out + "\n" + _DIFF_TRUNCATED_MARKER
    return out[:limit], truncated, {
        "omitted_units": len(omitted),
        "omitted_signal": bool(omitted_signal)}


def exact_diff(old_text: str, new_text: str, limit: int = 2000):
    """(diff_text, truncated) for a pending flag. See
    _changed_units for why the diff is computed on canonical text."""
    if not old_text:
        return "(no previous text stored; see new_excerpt)", True
    diff, truncated, _stats = _exact_diff_lines(
        _canonical_lines(old_text), _canonical_lines(new_text), limit)
    return diff, truncated


def diff_snippet(old_text: str, new_text: str, limit: int = 2000) -> str:
    """Exact changed lines/tokens, price/limit first, capped.

    Replaces the old page-order token windows, whose 2,000-char
    budget was spent on whatever diverged first (JSON-LD
    reformatting, a banner inserted at the top) so the real price
    change could be truncated away entirely -- the stored diff then
    genuinely looked like noise. Canonicalisation removes the
    proven-noise formatting, prioritisation puts price/limit
    changes first, and any omission is marked truncated.
    """
    return exact_diff(old_text, new_text, limit)[0]


def _unit_side_text(unit: dict, side: str) -> str:
    line = unit[side]
    if line is None:
        return ""
    if len(line) <= _DIFF_LINE_MAX:
        return line
    text, _incomplete = _render_unit(unit)
    sign = "-" if side == "old" else "+"
    parts = [l[2:] for l in text.splitlines() if l.startswith(sign + " ")]
    return " … ".join(parts) or line[:_DIFF_LINE_MAX]


def _flag_excerpts_lines(old_lines: list, new_lines: list, limit: int):
    """(old_excerpt, new_excerpt) anchored on the change.

    The old excerpts were the first 4,000 chars of pricing lines:
    inserting anything at the top shifted the window and the price
    line fell out. Now the changed lines come first (price/limit
    first), then identical unchanged pricing context fills both
    excerpts with the same budget, so excerpt comparison and
    diff_relevance measure the change, not the shift.
    """
    units = sorted(_changed_units(old_lines, new_lines),
                   key=lambda u: (u["tier"], u["order"]))
    sides = {}
    for side in ("old", "new"):
        parts, used = [], 0
        for unit in units:
            part = _unit_side_text(unit, side)
            if not part:
                continue
            if used + len(part) + (1 if parts else 0) > limit:
                continue
            parts.append(part)
            used += len(part) + (1 if len(parts) > 1 else 0)
        sides[side] = "\n".join(parts)
    # Identical fill for both sides: unchanged pricing lines
    # (multiset intersection, old page order), same budget.
    from collections import Counter
    remaining = Counter(new_lines)
    fill_lines = []
    for line in old_lines:
        if remaining[line] > 0:
            remaining[line] -= 1
            if PRICE_HINT.search(line):
                fill_lines.append(line)
    if not fill_lines:
        remaining = Counter(new_lines)
        for line in old_lines:
            if remaining[line] > 0:
                remaining[line] -= 1
                fill_lines.append(line)
    fill_budget = max(0, limit - max(len(sides["old"]),
                                     len(sides["new"])) - 1)
    fill, used = [], 0
    for line in fill_lines:
        if used + len(line) + (1 if fill else 0) > fill_budget:
            continue
        fill.append(line)
        used += len(line) + (1 if len(fill) > 1 else 0)
    fill_text = "\n".join(fill)
    out = {}
    for side in ("old", "new"):
        out[side] = "\n".join(p for p in (sides[side], fill_text) if p)
        out[side] = out[side][:limit]
    return out["old"], out["new"]


def flag_excerpts(old_text: str, new_text: str, limit: int = 4000):
    if not old_text:
        return "", pricing_excerpt(new_text, limit)
    return _flag_excerpts_lines(_canonical_lines(old_text),
                                _canonical_lines(new_text), limit)


def flag_evidence(old_text: str, new_text: str) -> dict:
    """Stored evidence for one pending flag: exact diff (with an
    explicit completeness flag for triage/AI) + change-anchored
    excerpts. Existing queue entries without these fields keep the
    legacy heuristics in triage.py."""
    if not old_text:
        return {"old_excerpt": "",
                "new_excerpt": pricing_excerpt(new_text),
                "diff_snippet": "(no previous text stored; "
                                "see new_excerpt)",
                "diff_truncated": True, "diff_format": DIFF_FORMAT}
    old_lines = _canonical_lines(old_text)
    new_lines = _canonical_lines(new_text)
    # 4,000-char budget (was 2,000): at 2,000, 45/143 queued diffs
    # truncated and became undismissable; price units render first,
    # so the extra budget mostly buys completeness proof.
    diff, truncated, omitted = _exact_diff_lines(
        old_lines, new_lines, 4000)
    old_excerpt, new_excerpt = _flag_excerpts_lines(
        old_lines, new_lines, 4000)
    change_class, stats = classify_change(old_lines, new_lines)
    return {"old_excerpt": old_excerpt, "new_excerpt": new_excerpt,
            "diff_snippet": diff, "diff_truncated": truncated,
            "diff_format": DIFF_FORMAT,
            "change_class": change_class, **stats, **omitted}


def shrink_reason(old_text: str, new_text: str) -> str | None:
    """JS-shell / login-wall guard against a known-good baseline.

    A fetch that loses most of the page, or every pricing hint the
    baseline had, is a failed check -- never a new baseline and never
    a 'changed' flag a human must wade through.
    """
    if not old_text or len(old_text) < 500:
        return None
    if len(new_text) < 0.5 * len(old_text):
        return (f"page shrank {len(old_text)}->{len(new_text)} chars "
                f"(JS shell / wall?); snapshot held")
    old_hints = sum(1 for l in old_text.splitlines() if PRICE_HINT.search(l))
    new_hints = sum(1 for l in new_text.splitlines() if PRICE_HINT.search(l))
    if old_hints >= 3 and new_hints == 0:
        return ("page lost all pricing hints the baseline had "
                "(JS shell / wall?); snapshot held")
    return None


def _parse_day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def prune_pending(pending: list, today: date,
                  max_age_days: int = PENDING_MAX_AGE_DAYS):
    """Queue lifecycle: supersede, expire, prioritise.

    Keeps only the newest flag per service (older ones are superseded:
    reviewing them would advance a snapshot to a stale state), drops
    flags older than max_age_days (the snapshot is still held, so a
    still-changed page re-flags fresh on the next run), stamps a
    priority from the canonical diff_relevance, and sorts highest
    priority first. Returns (kept, stats).
    """
    stats = {"superseded": 0, "expired": 0}
    by_service = {}
    for entry in pending:
        if not isinstance(entry, dict) or not entry.get("service_id"):
            stats["superseded"] += 1
            continue
        # Audit C1: a repeat-same flag the page re-raised yesterday
        # must not expire on its first-seen date and re-flag as
        # "new" losing age; expiry runs from last_seen.
        day = _parse_day(entry.get("last_seen") or entry.get("date"))
        if day is not None and (today - day).days > max_age_days:
            stats["expired"] += 1
            continue
        prev = by_service.get(entry["service_id"])
        if prev is None:
            by_service[entry["service_id"]] = entry
        else:
            stats["superseded"] += 1
            if (entry.get("last_seen") or entry.get("date") or "") > \
                    (prev.get("last_seen") or prev.get("date") or ""):
                by_service[entry["service_id"]] = entry
    kept = list(by_service.values())
    for entry in kept:
        # Priority from the changed lines themselves, not the
        # excerpts: excerpts carry identical pricing fill whose
        # truncation differed per side, inflating 50/143 flags to
        # priority exactly 30 (the old number-count cap) on
        # 2026-12-23. Exact diffs render price units first, so even
        # a truncated snippet scores its signal-bearing part.
        minus, plus = _diff_sides(entry)
        if minus or plus:
            old_side, new_side = "\n".join(minus), "\n".join(plus)
        else:
            old_side = entry.get("old_excerpt", "")
            new_side = entry.get("new_excerpt", "")
        entry["priority"] = diff_relevance(old_side, new_side)
        entry["relevance_reasons"] = relevance_reasons(old_side,
                                                       new_side)
        # Age boost: a flag the page keeps re-raising must surface
        # for review instead of expiring silently at 30 days.
        first = _parse_day(entry.get("first_flagged")
                           or entry.get("date"))
        if first is not None and (today - first).days > 7:
            entry["priority"] = min(
                100, entry["priority"]
                + min(20, ((today - first).days - 7) * 2))
    kept.sort(key=lambda e: (-e["priority"], e.get("service_id") or ""))
    return kept, stats


def _diff_sides(entry):
    minus, plus = [], []
    for line in (entry.get("diff_snippet") or "").splitlines():
        if line.startswith("- ") and not line.startswith("---"):
            minus.append(line[2:])
        elif line.startswith("+ ") and not line.startswith("+++"):
            plus.append(line[2:])
    return minus, plus


def fail_threshold() -> float:
    raw = os.environ.get("FREE_TIER_FAIL_THRESHOLD")
    if not raw:
        return FAIL_THRESHOLD
    try:
        v = float(raw)
    except ValueError:
        return FAIL_THRESHOLD
    v = v / 100 if v > 1 else v
    return v if 0 <= v <= 1 else FAIL_THRESHOLD


def atomic_write(path: Path, payload):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path, default, baseline: bool):
    if not path.exists():
        if baseline:
            return default
        print(f"error: {path} missing; refusing to reset state", file=sys.stderr)
        sys.exit(2)
    return json.loads(path.read_text(encoding="utf-8"))


def _same_url(a, b):
    return bool(a) and bool(b) and a.rstrip("/").lower() == b.rstrip("/").lower()


PROVEN_NOISE_ACTIONS = ("ai-dismissed-noise", "auto-dismissed-noise",
                        "auto-advanced-noise", "manual-noise", "manual-real-applied")


def proven_noise_hashes(triage_log):
    """{service_id: {new_hash}} for page texts already judged proven
    noise -- by Gemini, by rules triage, by auto-advance, or by a
    human. A later fetch whose digest equals a dismissed hash is
    the exact text already judged, so the snapshot advances to it
    without re-flagging; any further change hashes differently,
    re-flags with the full diff and is re-judged. (Before
    2026-12-23 only Gemini dismissals were suppressed, so every
    rules-dismissed flag re-flagged the next day guaranteed.)"""
    out = {}
    for entry in triage_log or []:
        if isinstance(entry, dict) \
                and entry.get("action") in PROVEN_NOISE_ACTIONS \
                and not str(entry.get("reason") or "").startswith(
                    "superseded duplicate or expired") \
                and entry.get("service_id") and entry.get("new_hash"):
            out.setdefault(entry["service_id"], set()).add(
                entry["new_hash"])
    return out


def ai_dismissed_hashes(triage_log):
    return proven_noise_hashes(triage_log)


def is_capped_text(text) -> bool:
    """Audit A5 visibility: extracted text at/near MAX_TEXT_CHARS
    was truncated at a line boundary; anything past the cut is
    invisible to the diff. Recorded per snapshot + counted in
    bot-status instead of silently masking later-page changes."""
    return bool(text) and len(text) >= int(MAX_TEXT_CHARS * 0.98)


def rebaseline_log_entry(today, service_id, service, check_kind,
                         reason, new_hash):
    """Audit A6: target-switch / hash-only re-baselines advance the
    snapshot without review; log them audibly. The action is NOT
    in PROVEN_NOISE_ACTIONS, so the hash is never suppressed as
    judged noise."""
    return {"date": today, "action": "rebaselined-target-switch",
            "service_id": service_id, "service": service,
            "flag_date": today, "check_kind": check_kind,
            "reason": reason, "new_hash": new_hash}


def load_triage_log_for_append(path: Path, today: str):
    """Existing triage log list for appending. A corrupt log is
    preserved as triage-log.corrupt-<date>.json, never silently
    replaced (audit C2: audit-history loss)."""
    if not path.exists():
        return []
    try:
        log = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(log, list):
            return log
        raise ValueError("triage log is not a list")
    except (OSError, ValueError):
        backup = path.with_name(f"triage-log.corrupt-{today}.json")
        try:
            if not backup.exists():
                path.replace(backup)
                print(f"warning: corrupt triage log preserved as "
                      f"{backup.name}; starting a new log")
        except OSError:
            pass
        return []


def heartbeat_problems(status, pending, ai_labels, today,
                       triage_log="__absent__"):
    """(errors, warnings) cross-checking bot-status against the
    queue/AI files (audits B1+C2). A killed/timed-out Gemini step
    leaves ai_label_status missing (check.py rewrites bot-status
    without ai_* fields) and ai-labels.json stale: that must fail
    the heartbeat visibly, not pass green in silence. today is the
    UTC date string. Pure; workflow supplies the parsed files
    (None when missing/unparseable)."""
    errors, warnings = [], []
    if not isinstance(pending, list):
        errors.append("pending-flags.json missing or not a list")
    else:
        for field in ("pending_total", "pending_after_triage"):
            if isinstance(status.get(field), int) \
                    and status[field] != len(pending):
                errors.append(
                    f"{field}={status[field]} != pending-flags.json "
                    f"length {len(pending)}")
    ai_status = status.get("ai_label_status")
    if not ai_status:
        errors.append("ai_label_status missing from bot-status: "
                      "Gemini step died or never ran")
    if not isinstance(ai_labels, dict):
        errors.append("ai-labels.json missing or not an object: "
                      "Gemini step died or never ran")
    else:
        generated = str(ai_labels.get("generated_at") or "")[:10]
        if generated != today:
            errors.append(
                f"ai-labels.json is stale: generated_at date "
                f"{generated or 'missing'} != today {today}")
        if ai_status and ai_labels.get("status") != ai_status:
            errors.append(
                f"ai-labels.json status {ai_labels.get('status')!r} "
                f"!= bot-status ai_label_status {ai_status!r}")
    if ai_status in ("skipped-no-key", "partial-failure"):
        warnings.append(
            f"ai-label status={ai_status}: Gemini labelling "
            f"degraded (queue still triaged by rules)")
    if triage_log != "__absent__" and not isinstance(triage_log, list):
        errors.append("triage-log.json missing or not a list")
    return errors, warnings


def is_ai_dismissed(dismissed, service_id, digest):
    return bool(digest) and digest in dismissed.get(service_id, ())


def queue_flag(pending, entry, today):
    """Insert a flag, classifying it against the existing queue.

    Returns "new" (service not queued), "repeat_same" (exact page
    text already queued: the held snapshot still differs, but
    nothing new happened -- 65 of the 145 flags on 2026-12-23 were
    this, inflating flagged_today and the flag budget), or
    "repeat_changed" (queued service changed again; the new flag
    supersedes, carrying first_flagged/reflags so age is visible).
    Mutates pending in place."""
    sid, digest = entry["service_id"], entry["new_hash"]
    existing = [p for p in pending if isinstance(p, dict)
                and p.get("service_id") == sid]
    if any(p.get("new_hash") == digest for p in existing):
        for p in existing:
            if p.get("new_hash") == digest:
                p["last_seen"] = today
                p["reflags"] = int(p.get("reflags") or 0) + 1
        return "repeat_same"
    if existing:
        first = min((p.get("first_flagged") or p.get("date") or today)
                    for p in existing)
        entry["first_flagged"] = first
        entry["reflags"] = max(int(p.get("reflags") or 0)
                               for p in existing) + 1
        pending.insert(0, entry)
        return "repeat_changed"
    entry["first_flagged"] = today
    entry["reflags"] = 0
    pending.insert(0, entry)
    return "new"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--baseline", action="store_true",
                    help="advance every snapshot without flagging (guarded)")
    ap.add_argument("--confirm-baseline", action="store_true",
                    help="required with --baseline: it erases pending signal")
    ap.add_argument("--dry-run", action="store_true",
                    help="fetch and report only; write no state files")
    ap.add_argument("--write", action="store_true",
                    help="allow --limit/--only runs to write state "
                         "(they are dry-run by default)")
    ap.add_argument("--deadline-seconds", type=int, default=DEFAULT_DEADLINE)
    args = ap.parse_args(argv)
    if args.baseline and not args.confirm_baseline:
        print("error: --baseline advances every snapshot without flags; "
              "pass --confirm-baseline if that is really intended",
              file=sys.stderr)
        return 2
    # Partial runs must not pollute production state/heartbeat.
    dry_run = bool(args.dry_run or ((args.limit or args.only) and not args.write))
    started = time.monotonic()
    today_date = date.today()
    today = today_date.isoformat()

    services = json.loads((DATA / "services.json").read_text(encoding="utf-8"))
    snapshots = load_json(DATA / "snapshots.json", {}, args.baseline)
    pending = load_json(DATA / "pending-flags.json", [], args.baseline)
    uncheckable_doc = load_json(DATA / "uncheckable.json", {"ids": []},
                                args.baseline)
    uncheckable = set(uncheckable_doc.get("ids", []))
    # Proven-noise hashes Gemini already dismissed; exact-text
    # suppression only (see ai_dismissed_hashes). Missing/corrupt
    # log = no suppression, never a reason to fail the check.
    shadow = old_bot_shadow()
    if shadow:
        # Observatorio-main (2026-12-29): old bot is shadow only --
        # no dismissal suppression, no auto-advance authority.
        ai_dismissed = {}
    else:
        try:
            ai_dismissed = ai_dismissed_hashes(json.loads(
                (DATA / "triage-log.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            ai_dismissed = {}
    previous_status = {}
    if (DATA / "bot-status.json").exists():
        try:
            previous_status = json.loads(
                (DATA / "bot-status.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous_status = {}

    selected = services
    if args.only:
        wanted = {s.strip() for c in args.only for s in c.split(",") if s.strip()}
        unknown = wanted - {s.get("id") for s in services}
        if unknown:
            print(f"error: unknown id(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        selected = [s for s in services if s.get("id") in wanted]
    if args.limit:
        selected = selected[: args.limit]

    results, deadline_skipped = {}, 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futs = {pool.submit(check_one, s): s.get("id") or "<missing-id>"
                for s in selected}
        try:
            for fut in as_completed(futs, timeout=args.deadline_seconds):
                try:
                    sid, fetched, error = fut.result()
                except Exception as e:  # one bad entry never kills the run
                    sid, fetched, error = futs[fut], None, f"check crashed: {e}"
                results[sid] = (fetched, error)
        except TimeoutError:
            deadline_skipped = sum(1 for f in futs if not f.done())
            for f in futs:
                f.cancel()
            print(f"warning: deadline hit, {deadline_skipped} checks skipped (partial save)")

    ok = failed = failed_checkable = changed = new_baseline = 0
    checked_primary = checked_secondary = target_switches = 0
    fetched_primary = fetched_secondary = 0
    ok_primary = ok_secondary = auto_resolved = baseline_unverified = 0
    flagged_new = flagged_repeat_same = flagged_repeat_changed = 0
    auto_advanced_noise = 0
    auto_advanced_log = []
    failed_ids = []
    for s in selected:
        sid = s.get("id")
        if sid not in results:
            continue
        primary_url = s.get("source_url") or s.get("url")
        fetched, error = results[sid]
        if error or fetched is None:
            failed += 1
            failed_ids.append(sid)
            if sid not in uncheckable:
                failed_checkable += 1
            print(f"  ! {sid}: {error}")
            continue
        text, digest, legacy, check_kind, checked_url, primary_error = fetched
        if check_kind == "secondary":
            fetched_secondary += 1
        else:
            fetched_primary += 1
        old = snapshots.get(sid, {}) if isinstance(snapshots.get(sid), dict) else {}
        old_hash = old.get("hash")
        old_kind = old.get("check_kind", "primary") if old_hash else None
        old_checked_url = old.get("checked_url") or old.get("source_url")
        # Hashes of different pages are not comparable: a target switch
        # (primary<->secondary, a curated check_url change, or a curated
        # primary source_url change) re-baselines instead of flagging a
        # fake "change" -- but a primary->secondary switch keeps the old
        # primary snapshot in prev_primary so a change that happens
        # during the outage is flagged when the primary returns, not
        # silently re-baselined away.
        target_switched = bool(old_hash) and (
            old_kind != check_kind
            or not _same_url(old_checked_url, checked_url))
        comparable = bool(old_hash) and not target_switched
        # JS-shell / shrink guard on comparable pages only.
        if comparable and old.get("extractor_version") == EXTRACTOR_VERSION:
            reason = shrink_reason(old.get("text", ""), text)
            if reason:
                failed += 1
                failed_ids.append(sid)
                if sid not in uncheckable:
                    failed_checkable += 1
                print(f"  ! {sid}: {reason}")
                continue
        if check_kind == "secondary":
            checked_secondary += 1
            print(f"  ~ {sid}: primary failed ({primary_error}); "
                  f"secondary check_url ok")
        else:
            checked_primary += 1
        if sid in uncheckable and check_kind == "primary":
            # Only a primary success proves the pricing page is back;
            # secondary success must not clear the known-uncheckable mark.
            uncheckable.discard(sid)
            print(f"  + {sid}: primary checkable again, "
                  f"removed from uncheckable")
        # Migration: legacy hashes, and pre-volatile-strip snapshots,
        # compare canonically so format upgrades never flag-flood.
        # Hash-only legacy snapshots (38 stored 2026-12-17 with a hash
        # but no text) can never compare or produce a reviewable
        # diff: flagging them holds the snapshot forever and
        # re-flags every run. Re-baseline them like a target switch
        # (pending flags for them auto-resolve below).
        hash_only = bool(old_hash) and not (old.get("text") or "").strip()
        if hash_only and old_hash not in (digest, legacy):
            print(f"  = {sid}: hash-only legacy snapshot (no stored "
                  f"text to diff), snapshot re-baselined (no flag)")
            if not args.baseline and not target_switched:
                auto_advanced_log.append(rebaseline_log_entry(
                    today, sid, s.get("name"), check_kind,
                    "hash-only legacy snapshot re-baselined "
                    "(no stored text to diff)", digest))
        unchanged = hash_only or old_hash in (digest, legacy) or (
            comparable and bool(old.get("text"))
            and canonical_for_compare(old["text"]) == canonical_for_compare(text)) or (
            comparable and old.get("extractor_version") != EXTRACTOR_VERSION
            and extractor_migration_unchanged(old.get("text", ""), text))
        prev_primary = old.get("prev_primary") if isinstance(
            old.get("prev_primary"), dict) else None
        returned_changed = False
        if (target_switched and check_kind == "primary" and prev_primary
                and prev_primary.get("hash")):
            returned_changed = not (
                prev_primary["hash"] in (digest, legacy)
                or (prev_primary.get("text") and canonical_for_compare(
                    prev_primary["text"]) == canonical_for_compare(text)))
        # Exact page text Gemini already dismissed as proven noise:
        # snapshot may advance to it without re-flagging. Any further
        # change hashes differently and flags normally below.
        dismissed_noise = is_ai_dismissed(ai_dismissed, sid, digest) \
            and not args.baseline
        if dismissed_noise:
            returned_changed = False
            unchanged = True
            print(f"  = {sid}: page text already dismissed as proven "
                  f"noise (hash match), snapshot advanced")
        if not old_hash:
            new_baseline += 1
            if not PRICE_HINT.search(text):
                baseline_unverified += 1
                print(f"  ? {sid}: first baseline has no pricing hint; "
                      f"marked baseline_unverified")
        elif returned_changed and not args.baseline:
            evidence = flag_evidence(prev_primary.get("text", ""), text)
            if not shadow and evidence["change_class"] in AUTO_ADVANCE_CLASSES:
                ok += 1
                auto_advanced_noise += 1
                auto_advanced_log.append({
                    "date": today, "action": "auto-advanced-noise",
                    "service_id": sid, "service": s.get("name"),
                    "flag_date": today, "check_kind": check_kind,
                    "reason": f"full-diff proof: "
                              f"{evidence['change_class']}-only change",
                    "new_hash": digest})
                before = len(pending)
                pending = [p for p in pending
                           if not (isinstance(p, dict)
                                   and p.get("service_id") == sid)]
                auto_resolved += before - len(pending)
                print(f"  = {sid}: {evidence['change_class']}-only "
                      f"change vs pre-outage snapshot, snapshot "
                      f"advanced (proven noise, no flag)")
            else:
                changed += 1
                entry = {
                    "date": today, "service": s.get("name"), "service_id": sid,
                    "type": "flagged", "status": "pending-review",
                    "summary": ("Official pricing page changed while only the "
                                "secondary check_url was reachable — limits "
                                "flagged for re-verification."),
                    "source_url": checked_url, "check_kind": check_kind,
                    "checked_url": checked_url,
                    "primary_source_url": primary_url,
                    **evidence,
                    "new_hash": digest,
                }
                kind = queue_flag(pending, entry, today)
                flagged_new += kind == "new"
                flagged_repeat_same += kind == "repeat_same"
                flagged_repeat_changed += kind == "repeat_changed"
                print(f"  -> {sid}: primary returned changed vs pre-outage "
                      f"snapshot, pending review (snapshot held)")
                old["last_checked_at"] = today
                snapshots[sid] = old
                continue
        elif target_switched:
            target_switches += 1
            if not args.baseline:
                auto_advanced_log.append(rebaseline_log_entry(
                    today, sid, s.get("name"), check_kind,
                    f"check target switched {old_kind} -> "
                    f"{check_kind} ({old_checked_url} -> "
                    f"{checked_url}); snapshot re-baselined "
                    f"without review", digest))
            print(f"  = {sid}: check target switched "
                  f"{old_kind} -> {check_kind} ({old_checked_url} -> "
                  f"{checked_url}), snapshot re-baselined (no flag)")
            if hash_only or dismissed_noise:
                before = len(pending)
                pending = [p for p in pending
                           if not (isinstance(p, dict)
                                   and p.get("service_id") == sid)]
                auto_resolved += before - len(pending)
        elif not unchanged and not args.baseline:
            evidence = flag_evidence(old.get("text", ""), text)
            if not shadow and evidence["change_class"] in AUTO_ADVANCE_CLASSES:
                # Proven volatile/menu/reorder-only change on the
                # FULL diff: advance the snapshot instead of
                # flagging. Holding it would re-flag daily and the
                # accumulating diff would truncate into
                # undismissability (the 2026-12-23 queue regrowth).
                ok += 1
                auto_advanced_noise += 1
                auto_advanced_log.append({
                    "date": today, "action": "auto-advanced-noise",
                    "service_id": sid, "service": s.get("name"),
                    "flag_date": today, "check_kind": check_kind,
                    "reason": f"full-diff proof: "
                              f"{evidence['change_class']}-only change",
                    "new_hash": digest})
                before = len(pending)
                pending = [p for p in pending
                           if not (isinstance(p, dict)
                                   and p.get("service_id") == sid)]
                auto_resolved += before - len(pending)
                print(f"  = {sid}: {evidence['change_class']}-only "
                      f"change, snapshot advanced (proven noise, "
                      f"no flag)")
            else:
                changed += 1
                entry = {
                    "date": today, "service": s.get("name"),
                    "service_id": sid,
                    "type": "flagged", "status": "pending-review",
                    "summary": (
                        "Official pricing page changed — limits flagged for re-verification."
                        if check_kind == "primary" else
                        "Official secondary page (check_url) changed; primary pricing "
                        "page is not bot-checkable — limits flagged for manual "
                        "re-verification."),
                    "source_url": checked_url,
                    "check_kind": check_kind,
                    "checked_url": checked_url,
                    "primary_source_url": primary_url,
                    **evidence,
                    "new_hash": digest,
                }
                if primary_error:
                    entry["primary_error"] = primary_error
                kind = queue_flag(pending, entry, today)
                flagged_new += kind == "new"
                flagged_repeat_same += kind == "repeat_same"
                flagged_repeat_changed += kind == "repeat_changed"
                print(f"  -> {sid}: changed ({kind}), pending "
                      f"review (snapshot held)")
                # Snapshot does NOT advance past unreviewed flag.
                old["last_checked_at"] = today
                snapshots[sid] = old
                continue
        else:
            ok += 1
            if unchanged and (comparable or hash_only or dismissed_noise):
                # Page reverted to the snapshot (or hash-only legacy
                # snapshot re-baselined, or exact text already
                # dismissed as proven noise): stale flags auto-resolve.
                before = len(pending)
                pending = [p for p in pending
                           if not (isinstance(p, dict)
                                   and p.get("service_id") == sid)]
                auto_resolved += before - len(pending)
        if check_kind == "primary":
            ok_primary += 1
        else:
            ok_secondary += 1
        snapshot = {
            "hash": digest, "checked_at": today,
            # source_url kept = URL actually hashed (legacy consumers);
            # check_kind/checked_url say whether that was the primary
            # pricing page or the secondary check_url fallback.
            "source_url": checked_url, "checked_url": checked_url,
            "check_kind": check_kind,
            "extractor_version": EXTRACTOR_VERSION,
            "text_truncated": is_capped_text(text),
            "text": text, "excerpt": pricing_excerpt(text, 500),
        }
        if not old_hash and not PRICE_HINT.search(text):
            snapshot["baseline_unverified"] = True
        if check_kind == "secondary":
            # Preserve the last primary snapshot across the outage.
            if old_kind == "primary" and old_hash:
                snapshot["prev_primary"] = {
                    "hash": old_hash, "text": old.get("text", ""),
                    "checked_url": old_checked_url,
                    "checked_at": old.get("checked_at"),
                }
            elif prev_primary:
                snapshot["prev_primary"] = prev_primary
        snapshots[sid] = snapshot

    # Queue expiry with a proof: a flag whose exact page text is
    # already the snapshot (reviewed/dismissed/advanced past) or
    # whose service left the directory can never resolve by waiting.
    if len(selected) == len(services):
        known = {svc.get("id") for svc in services}
        before = len(pending)
        pending = [p for p in pending if isinstance(p, dict)
                   and p.get("service_id") in known
                   and snapshots.get(p.get("service_id"), {}).get(
                       "hash") != p.get("new_hash")]
        auto_resolved += before - len(pending)
    pending, queue_stats = prune_pending(pending, today_date)
    cov_primary, cov_secondary, uncovered_ids = coverage_counts(services, snapshots)
    covered = cov_primary + cov_secondary
    # Honest freshness: a snapshot that failed today, or has not been
    # re-checked in >2 days, is stale even though it still counts in
    # the legacy snapshot-exists coverage headline.
    stale_ids = []
    for svc in services:
        snap = snapshots.get(svc.get("id"), {})
        if not isinstance(snap, dict) or not snap.get("hash"):
            continue
        last = _parse_day(snap.get("last_checked_at") or snap.get("checked_at"))
        if svc.get("id") in failed_ids or last is None \
                or (today_date - last).days > 2:
            stale_ids.append(svc.get("id"))
    prev_covered = previous_status.get("coverage_total")
    status = {
        "date": today, "checked": len(results), "selected": len(selected),
        "ok": ok, "failed": failed, "failed_checkable": failed_checkable,
        "failed_today": failed, "failed_ids": failed_ids,
        "checked_primary": checked_primary,
        "checked_secondary": checked_secondary,
        # Honest today-numbers: fetched = page retrieved+extracted today;
        # checked_ok = fetched and unchanged/baselined (not flagged).
        "fetched_today": fetched_primary + fetched_secondary,
        "fetched_today_primary": fetched_primary,
        "fetched_today_secondary": fetched_secondary,
        "checked_ok_primary": ok_primary,
        "checked_ok_secondary": ok_secondary,
        "flagged_today": changed,
        # Split: repeat_same is not new signal (held snapshot still
        # differs from an already-queued page text); the flag
        # budget counts new + repeat_changed only.
        "flagged_new": flagged_new,
        "flagged_repeat_same_hash": flagged_repeat_same,
        "flagged_repeat_changed": flagged_repeat_changed,
        "auto_advanced_noise": auto_advanced_noise,
        "target_switches": target_switches,
        "changed_pending": changed, "new_baseline": new_baseline,
        "baseline_unverified": baseline_unverified,
        "auto_resolved": auto_resolved,
        "queue_superseded": queue_stats["superseded"],
        "queue_expired": queue_stats["expired"],
        "deadline_skipped": deadline_skipped,
        "coverage": f"{covered}/{len(services)}",
        "coverage_primary": cov_primary,
        "coverage_secondary": cov_secondary,
        "coverage_total": covered,
        "coverage_uncovered": len(uncovered_ids),
        "uncovered_ids": uncovered_ids,
        "coverage_pct": round(100 * covered / len(services), 1) if services else 0,
        "previous_coverage_total": prev_covered,
        "coverage_delta": (covered - prev_covered
                           if isinstance(prev_covered, int) else None),
        "stale_snapshot": len(stale_ids), "stale_ids": stale_ids,
        "capped_snapshots": sum(
            1 for snap in snapshots.values()
            if isinstance(snap, dict)
            and (snap.get("text_truncated")
                 or is_capped_text(snap.get("text") or ""))),
        "capped_ids": sorted(
            sid for sid, snap in snapshots.items()
            if isinstance(snap, dict)
            and (snap.get("text_truncated")
                 or is_capped_text(snap.get("text") or ""))),
        "pending_services": len({p.get("service_id") for p in pending}),
        "uncheckable": len(uncheckable), "pending_total": len(pending),
        "dry_run": dry_run,
        "pipeline_mode": pipeline_mode(),
        "old_bot_authority": "shadow-none" if shadow else "bot-main",
        "duration_seconds": round(time.monotonic() - started, 1),
    }
    if dry_run:
        print(f"dry-run: no state written; would-flag={changed} "
              f"pending_after={len(pending)} status={status}")
    else:
        # Pending first, then snapshots, status, uncheckable (crash-safe).
        if auto_advanced_log:
            triage_log = load_triage_log_for_append(
                DATA / "triage-log.json", today)
            triage_log.extend(auto_advanced_log)
            atomic_write(DATA / "triage-log.json", triage_log)
        atomic_write(DATA / "pending-flags.json", pending)
        atomic_write(DATA / "snapshots.json", snapshots)
        atomic_write(DATA / "bot-status.json", status)
        uncheckable_doc["ids"] = sorted(uncheckable)
        atomic_write(DATA / "uncheckable.json", uncheckable_doc)
        print(f"done: {status}")

    checkable = [s for s in selected if s.get("id") in results]
    denom = sum(1 for s in checkable
                if s.get("id") not in set(uncheckable_doc.get("ids", [])))
    threshold = fail_threshold()
    if denom and failed_checkable / denom > threshold:
        print(f"error: {failed_checkable}/{denom} checkable fetches failed "
              f"({failed_checkable/denom:.0%} > {threshold:.0%})", file=sys.stderr)
        return 1
    if deadline_skipped:
        print("error: deadline skipped checks", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
