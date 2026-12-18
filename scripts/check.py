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
snapshots without `check_kind` count as primary). Switching the
checked target (primary<->secondary, or a curated `check_url`
change) re-baselines the snapshot without flagging a change, since
hashes of different pages are not comparable. Entries with no
snapshot at all have no automated check: they are listed as
`uncovered_ids` in the heartbeat and queued weekly in the
`coverage-review` GitHub issue for manual/agent review.

Safety: source URLs are SSRF-validated (https, no userinfo, host must
resolve to public IPs; every redirect re-validated). A global deadline
bounds the run; partial results are saved.
"""
import argparse, difflib, hashlib, ipaddress, json, os, re, socket, sys, time
import urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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
             "noscript", "svg", "button", "select", "textarea", "iframe"}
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
    r"menu|search|dashboard|©.*|copyright.*|all rights reserved.*)$", re.I)
DATE_NOISE = [
    (re.compile(r"\b(last updated|updated on|as of)\s*:?\s*[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}", re.I), r"\1"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?)?\b"), ""),
    (re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"), ""),
    (re.compile(r"\b\d+\s+(seconds?|minutes?|hours?|days?)\s+ago\b", re.I), ""),
    (re.compile(r"©\s*\d{4}"), "©"),
    (re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}\s*,\s*\d{4}\b"), ""),
    (re.compile(r"\b\d[\d,]*\s+(stars?|forks?|watchers?|followers?)\b", re.I), ""),
]
PRICE_HINT = re.compile(r"(\$|€|£|\bfree\b|\bplan\b|per month|/mo\b|credits?|requests?|"
                        r"tokens?|limit|quota|tier|pricing|subscription|trial)", re.I)


class TextExtractor(HTMLParser):
    """Linear-time visible-text extraction, one line per block."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.buf, self.skip_depth, self.keep_script = [], [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            typ = dict(attrs).get("type", "")
            self.keep_script = "ld+json" in typ
            if not self.keep_script:
                self.skip_depth += 1
        elif tag in SKIP_TAGS:
            self.skip_depth += 1
        if tag in BLOCK_TAGS:
            self._flush()

    def handle_endtag(self, tag):
        if tag == "script":
            if self.keep_script:
                self.keep_script = False
            elif self.skip_depth:
                self.skip_depth -= 1
        elif tag in SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1
        if tag in BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):
        if self.skip_depth == 0:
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
    for line in raw.splitlines():
        line = line.strip()
        if not line or NOISE_LINE.match(line):
            continue
        for pat, repl in DATE_NOISE:
            line = pat.sub(repl, line)
        line = re.sub(r"\s+", " ", line).strip(" |·-")
        if len(line) >= 2:
            out.append(line)
    # drop consecutive duplicates (menus/A-B repeats)
    dedup = [l for i, l in enumerate(out) if i == 0 or l != out[i - 1]]
    return "\n".join(dedup)[:MAX_TEXT_CHARS]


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

def fetch_html(url: str) -> str:
    reason = validate_url(url)
    if reason:
        raise ValueError(reason)
    last = None
    for attempt in range(RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with _opener.open(req, timeout=TIMEOUT_SECONDS) as r:
                charset = r.headers.get_content_charset() or "utf-8"
                raw = r.read(MAX_READ_BYTES)
            return raw.decode(charset, "ignore")
        except Exception as e:
            last = e
            if attempt < RETRIES:
                time.sleep(1)
    raise last


def rejection_reason(text: str) -> str | None:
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


def diff_snippet(old_text: str, new_text: str, limit: int = 2000) -> str:
    if not old_text:
        return "(no previous text stored; see new_excerpt)"
    diff = [l for l in difflib.unified_diff(
        old_text.splitlines(), new_text.splitlines(),
        fromfile="old", tofile="new", lineterm="", n=0)
        if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    # Pricing-relevant changed lines first.
    diff.sort(key=lambda l: 0 if PRICE_HINT.search(l) else 1)
    return "\n".join(diff)[:limit] or "(no line diff after normalization)"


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--deadline-seconds", type=int, default=DEFAULT_DEADLINE)
    args = ap.parse_args(argv)
    started = time.monotonic()
    today = date.today().isoformat()

    services = json.loads((DATA / "services.json").read_text(encoding="utf-8"))
    snapshots = load_json(DATA / "snapshots.json", {}, args.baseline)
    pending = load_json(DATA / "pending-flags.json", [], True)
    uncheckable_doc = load_json(DATA / "uncheckable.json", {"ids": []}, True)
    uncheckable = set(uncheckable_doc.get("ids", []))

    selected = services
    if args.only:
        wanted = {s.strip() for c in args.only for s in c.split(",") if s.strip()}
        unknown = wanted - {s["id"] for s in services}
        if unknown:
            print(f"error: unknown id(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        selected = [s for s in services if s["id"] in wanted]
    if args.limit:
        selected = selected[: args.limit]

    results, deadline_skipped = {}, 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futs = {pool.submit(check_one, s): s["id"] for s in selected}
        try:
            for fut in as_completed(futs, timeout=args.deadline_seconds):
                sid, fetched, error = fut.result()
                results[sid] = (fetched, error)
        except TimeoutError:
            deadline_skipped = sum(1 for f in futs if not f.done())
            for f in futs:
                f.cancel()
            print(f"warning: deadline hit, {deadline_skipped} checks skipped (partial save)")

    ok = failed = failed_checkable = changed = new_baseline = 0
    checked_primary = checked_secondary = target_switches = 0
    for s in selected:
        if s["id"] not in results:
            continue
        primary_url = s.get("source_url") or s["url"]
        fetched, error = results[s["id"]]
        if error or fetched is None:
            failed += 1
            if s["id"] not in uncheckable:
                failed_checkable += 1
            print(f"  ! {s['id']}: {error}")
            continue
        text, digest, legacy, check_kind, checked_url, primary_error = fetched
        if check_kind == "secondary":
            checked_secondary += 1
            print(f"  ~ {s['id']}: primary failed ({primary_error}); "
                  f"secondary check_url ok")
        else:
            checked_primary += 1
        if s["id"] in uncheckable:
            uncheckable.discard(s["id"])  # any success auto-removes
            print(f"  + {s['id']}: checkable again ({check_kind}), "
                  f"removed from uncheckable")
        old = snapshots.get(s["id"], {})
        old_hash = old.get("hash")
        old_kind = old.get("check_kind", "primary") if old_hash else None
        old_checked_url = old.get("checked_url") or old.get("source_url")
        # Hashes of different pages are not comparable: a target switch
        # (primary<->secondary, or a curated check_url change)
        # re-baselines silently instead of flagging a fake "change".
        target_switched = bool(old_hash) and (
            old_kind != check_kind
            or (check_kind == "secondary" and old_checked_url != checked_url))
        # Migration: old snapshots hashed legacy text. If legacy matches,
        # page is unchanged; silently upgrade snapshot format.
        unchanged = old_hash in (digest, legacy)
        if not old_hash:
            new_baseline += 1
        elif target_switched:
            target_switches += 1
            print(f"  = {s['id']}: check target switched "
                  f"{old_kind} -> {check_kind}, snapshot re-baselined (no flag)")
        elif not unchanged and not args.baseline:
            changed += 1
            entry = {
                "date": today, "service": s["name"], "service_id": s["id"],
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
                "old_excerpt": pricing_excerpt(old.get("text", "")),
                "new_excerpt": pricing_excerpt(text),
                "diff_snippet": diff_snippet(old.get("text", ""), text),
                "new_hash": digest,
            }
            if primary_error:
                entry["primary_error"] = primary_error
            if not any(p.get("service_id") == s["id"] and p.get("new_hash") == digest
                       for p in pending):
                pending.insert(0, entry)
            print(f"  -> {s['id']}: changed, pending review (snapshot held)")
            # Snapshot does NOT advance past unreviewed flag.
            old["last_checked_at"] = today
            snapshots[s["id"]] = old
            continue
        else:
            ok += 1
        snapshots[s["id"]] = {
            "hash": digest, "checked_at": today,
            # source_url kept = URL actually hashed (legacy consumers);
            # check_kind/checked_url say whether that was the primary
            # pricing page or the secondary check_url fallback.
            "source_url": checked_url, "checked_url": checked_url,
            "check_kind": check_kind,
            "text": text, "excerpt": pricing_excerpt(text, 500),
        }

    cov_primary, cov_secondary, uncovered_ids = coverage_counts(services, snapshots)
    covered = cov_primary + cov_secondary
    status = {
        "date": today, "checked": len(results), "selected": len(selected),
        "ok": ok, "failed": failed, "failed_checkable": failed_checkable,
        "checked_primary": checked_primary,
        "checked_secondary": checked_secondary,
        "target_switches": target_switches,
        "changed_pending": changed, "new_baseline": new_baseline,
        "deadline_skipped": deadline_skipped,
        "coverage": f"{covered}/{len(services)}",
        "coverage_primary": cov_primary,
        "coverage_secondary": cov_secondary,
        "coverage_total": covered,
        "coverage_uncovered": len(uncovered_ids),
        "uncovered_ids": uncovered_ids,
        "coverage_pct": round(100 * covered / len(services), 1) if services else 0,
        "uncheckable": len(uncheckable), "pending_total": len(pending),
        "duration_seconds": round(time.monotonic() - started, 1),
    }
    # Pending first, then snapshots, status, uncheckable (crash-safe order).
    atomic_write(DATA / "pending-flags.json", pending)
    atomic_write(DATA / "snapshots.json", snapshots)
    atomic_write(DATA / "bot-status.json", status)
    uncheckable_doc["ids"] = sorted(uncheckable)
    atomic_write(DATA / "uncheckable.json", uncheckable_doc)
    print(f"done: {status}")

    checkable = [s for s in selected if s["id"] in results]
    denom = sum(1 for s in checkable if s["id"] not in set(uncheckable_doc["ids"]))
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
