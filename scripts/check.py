#!/usr/bin/env python3
"""Daily free-tier watcher.

Fetches each service's official source page concurrently, hashes the
visible text, and compares it with the stored snapshot. When a page
changes, it records a bot-flagged entry (``type: "flagged"``) in
data/changes.json, with old/new text excerpts and a diff snippet, and
updates the snapshot so a human can re-verify the limits. It never edits
limits by itself: a changed page means "re-check", not "the limit
changed".

Shell / captcha / bot-wall pages (very short text, or challenge markers)
count as failed fetches and are never stored as a baseline, so a bot
wall cannot silently replace a good snapshot.

Curated entries in data/changes.json (anything not bot-flagged) are
never trimmed; only bot-flagged entries are capped.

Exit status is non-zero when more than FAIL_THRESHOLD of the checked
services fail to fetch (override with the FREE_TIER_FAIL_THRESHOLD env
var, as a fraction like 0.15 or a percent like 15). Snapshots and
changes are still saved before exiting non-zero, so partial progress
is not lost.
"""
import argparse
import difflib
import hashlib
import html as html_lib
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = {"User-Agent": "FreeQuota/1.0 (+https://github.com/Alain314159/freequota)"}

MAX_WORKERS = 12
TIMEOUT_SECONDS = 20
RETRIES = 1  # one retry after the first attempt
FAIL_THRESHOLD = 0.15  # fraction of checked services; env override below
MIN_TEXT_CHARS = 200  # shorter visible text = shell/captcha page, not content
EXCERPT_CHARS = 500
MAX_BOT_FLAGGED = 200  # curated changes entries are never trimmed
MAX_READ_BYTES = 4_000_000

# Phrases that mean "this is a challenge page", not a pricing page.
# Strong markers reject at any length; weak ones only on short pages,
# so a long legitimate page that merely mentions captchas (e.g. a
# captcha product's own pricing page) is not rejected.
STRONG_CAPTCHA_MARKERS = (
    "verify you are human",
    "are you a robot",
    "i'm not a robot",
    "checking your browser",
    "checking if the site connection is secure",
    "enable javascript and cookies to continue",
    "please complete the security check",
    "complete the captcha",
    "just a moment...",
    "attention required! | cloudflare",
)
WEAK_CAPTCHA_MARKERS = (
    "captcha",
    "recaptcha",
    "hcaptcha",
    "turnstile",
    "access denied",
    "unusual traffic",
    "bot detection",
)
WEAK_MARKER_MAX_CHARS = 2000


def fail_threshold() -> float:
    raw = os.environ.get("FREE_TIER_FAIL_THRESHOLD")
    if not raw:
        return FAIL_THRESHOLD
    try:
        value = float(raw)
    except ValueError:
        print(f"warning: ignoring invalid FREE_TIER_FAIL_THRESHOLD={raw!r}")
        return FAIL_THRESHOLD
    value = value / 100 if value > 1 else value
    if not 0 <= value <= 1:  # nan/negative/>100% would disable or force the alarm
        print(f"warning: ignoring out-of-range FREE_TIER_FAIL_THRESHOLD={raw!r}")
        return FAIL_THRESHOLD
    return value


def normalize_text(html: str) -> str:
    """Visible text, whitespace-collapsed, entities unescaped. Case is
    preserved for excerpts; hashing lowercases separately."""
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html_lib.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def legacy_hash_text(html: str) -> str:
    """Text exactly as the original bot hashed it (no entity unescape,
    lowercased), so existing snapshots stay comparable and the first
    run of this version does not flag every baselined page."""
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def fetch_html(url: str) -> str:
    """Fetch one page, retrying once. Raises on failure."""
    last_error: Exception | None = None
    for attempt in range(RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as r:
                charset = r.headers.get_content_charset() or "utf-8"
                raw = r.read(MAX_READ_BYTES)
            return raw.decode(charset, "ignore")
        except Exception as e:  # network, bot wall, moved page
            last_error = e
            if attempt < RETRIES:
                time.sleep(1)
    raise last_error  # type: ignore[misc]


def rejection_reason(text: str) -> str | None:
    """Why this text is a shell/captcha page rather than real content."""
    if len(text) < MIN_TEXT_CHARS:
        return f"shell page: only {len(text)} chars of visible text"
    lowered = text.lower()
    for marker in STRONG_CAPTCHA_MARKERS:
        if marker in lowered:
            return f"captcha/challenge page: marker {marker!r}"
    if len(text) < WEAK_MARKER_MAX_CHARS:
        for marker in WEAK_CAPTCHA_MARKERS:
            if marker in lowered:
                return f"captcha/challenge page: marker {marker!r} on short page"
    return None


def check_one(service: dict) -> tuple[str, tuple[str, str] | None, str | None]:
    """Returns (service_id, (excerpt_text, hash) or None, error or None)."""
    url = service.get("source_url") or service["url"]
    try:
        page = fetch_html(url)
    except Exception as e:
        return service["id"], None, f"fetch failed: {e}"
    text = normalize_text(page)
    reason = rejection_reason(text)
    if reason:
        return service["id"], None, reason
    digest = hashlib.sha256(legacy_hash_text(page).encode()).hexdigest()
    return service["id"], (text, digest), None


def diff_snippet(old_excerpt: str, new_excerpt: str, limit: int = 1000) -> str:
    if not old_excerpt:
        return "(no previous excerpt stored; baseline predates excerpt capture)"
    diff = "\n".join(
        difflib.unified_diff(
            old_excerpt.split(". "),
            new_excerpt.split(". "),
            fromfile="old excerpt",
            tofile="new excerpt",
            lineterm="",
            n=1,
        )
    )
    return diff[:limit] if diff else "(excerpts identical; change is beyond the excerpt)"


def is_bot_flagged(entry: dict) -> bool:
    if entry.get("type") == "flagged":
        return True
    # Legacy bot entries predate the type field.
    return "flagged for re-verification" in str(entry.get("summary", ""))


def trim_changes(changes: list) -> list:
    """Keep every curated entry; cap bot-flagged entries at the newest
    MAX_BOT_FLAGGED (list order is newest-first for bot entries)."""
    kept, bot_seen = [], 0
    for entry in changes:
        if is_bot_flagged(entry):
            bot_seen += 1
            if bot_seen > MAX_BOT_FLAGGED:
                continue
        kept.append(entry)
    return kept


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=None,
                        help="only check the first N selected services (chunked runs)")
    parser.add_argument("--only", action="append", default=[],
                        help="comma-separated service ids to check; repeatable")
    parser.add_argument("--baseline", action="store_true",
                        help="store/refresh snapshots without flagging changes")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    services = json.loads((DATA / "services.json").read_text(encoding="utf-8"))
    snap_path = DATA / "snapshots.json"
    changes_path = DATA / "changes.json"
    # Missing state must never silently reset history (curated changes!);
    # only an explicit --baseline run may start from empty.
    for p in (snap_path, changes_path):
        if not p.exists() and not args.baseline:
            print(f"error: {p} missing; refusing to reset state (use --baseline to init)", file=sys.stderr)
            return 2
    snapshots = json.loads(snap_path.read_text(encoding="utf-8")) if snap_path.exists() else {}
    changes = json.loads(changes_path.read_text(encoding="utf-8")) if changes_path.exists() else []
    if not isinstance(snapshots, dict) or not isinstance(changes, list):
        print("error: snapshots.json must be an object, changes.json a list", file=sys.stderr)
        return 2
    today = date.today().isoformat()

    selected = services
    if args.only:
        wanted = [sid.strip() for chunk in args.only for sid in chunk.split(",") if sid.strip()]
        known = {s["id"] for s in services}
        unknown = [sid for sid in wanted if sid not in known]
        if unknown:
            print(f"error: unknown service id(s): {', '.join(unknown)}", file=sys.stderr)
            return 2
        wanted_set = set(wanted)
        selected = [s for s in services if s["id"] in wanted_set]
    if args.limit is not None:
        selected = selected[: args.limit]

    results: dict[str, tuple[tuple[str, str] | None, str | None]] = {}
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        for service_id, text, error in pool.map(check_one, selected):
            results[service_id] = (text, error)

    ok = failed = changed = new_baseline = 0
    # Apply in dataset order so changes.json insertion is deterministic.
    for s in selected:
        url = s.get("source_url") or s["url"]
        fetched, error = results[s["id"]]
        if error is not None or fetched is None:
            failed += 1
            print(f"  ! {s['id']}: {error}")
            continue  # snapshot untouched: a failed fetch never re-baselines
        text, digest = fetched
        excerpt = text[:EXCERPT_CHARS]
        old = snapshots.get(s["id"], {})
        if not old.get("hash"):
            new_baseline += 1
        elif old["hash"] != digest and not args.baseline:
            changed += 1
            old_excerpt = old.get("excerpt", "")
            entry = {
                "date": today,
                "service": s["name"],
                "service_id": s["id"],
                "type": "flagged",
                "summary": "Official pricing page changed — limits flagged for re-verification.",
                "source_url": url,
                "old_excerpt": old_excerpt,
                "new_excerpt": excerpt,
                "diff_snippet": diff_snippet(old_excerpt, excerpt),
                "new_hash": digest,
            }
            already = any(
                c.get("service_id") == s["id"] and c.get("new_hash") == digest
                for c in changes
            )
            if not already:  # idempotent: never flag the same change twice
                changes.insert(0, entry)
            print(f"  -> {s['id']}: page changed, flagged")
        else:
            ok += 1
        snapshots[s["id"]] = {
            "hash": digest,
            "checked_at": today,
            "source_url": url,
            "excerpt": excerpt,
        }

    changes = trim_changes(changes)
    # Atomic writes, changes first: a crash between them replays safely
    # via new_hash dedup; the reverse order would lose the flag forever.
    for path, payload in ((changes_path, changes), (snap_path, snapshots)):
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    covered = sum(1 for s in services if snapshots.get(s["id"], {}).get("hash"))
    print(
        f"done: checked {len(selected)} of {len(services)} services — "
        f"ok {ok}, failed {failed}, changed {changed}, new-baseline {new_baseline}"
    )
    print(f"coverage: {covered}/{len(services)} snapshots")

    threshold = fail_threshold()
    if selected and failed / len(selected) > threshold:
        print(
            f"error: {failed}/{len(selected)} fetches failed "
            f"({failed / len(selected):.0%} > {threshold:.0%} threshold)",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
