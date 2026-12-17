#!/usr/bin/env python3
"""Weekly free-tier watcher.

Fetches each service's official source page, hashes the visible text, and
compares it with the stored snapshot. When a page changes, it records an
entry in data/changes.json and updates the snapshot, so a human (or the
maintainer bot) can re-verify the limits. It never edits limits by itself:
a changed page means "re-check", not "the limit changed".
"""
import hashlib
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = {"User-Agent": "FreeTierRadar/1.0 (+https://github.com/Alain314159/free-tier-radar)"}


def page_hash(url: str) -> str | None:
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "ignore")
    except Exception as e:  # network, bot wall, moved page
        print(f"  ! fetch failed: {e}")
        return None
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return hashlib.sha256(text.encode()).hexdigest()


def main() -> int:
    services = json.loads((DATA / "services.json").read_text())
    snap_path = DATA / "snapshots.json"
    snapshots = json.loads(snap_path.read_text()) if snap_path.exists() else {}
    changes_path = DATA / "changes.json"
    changes = json.loads(changes_path.read_text()) if changes_path.exists() else []
    today = date.today().isoformat()
    changed = 0

    for s in services:
        url = s.get("source_url") or s["url"]
        print(f"checking {s['name']} …")
        h = page_hash(url)
        if h is None:
            continue
        old = snapshots.get(s["id"], {}).get("hash")
        if old and old != h:
            changed += 1
            changes.insert(0, {
                "date": today,
                "service": s["name"],
                "summary": "Official pricing page changed — limits flagged for re-verification.",
                "source_url": url,
            })
            print("  -> page changed, flagged")
        snapshots[s["id"]] = {"hash": h, "checked_at": today, "source_url": url}

    snap_path.write_text(json.dumps(snapshots, indent=2) + "\n")
    changes_path.write_text(json.dumps(changes[:200], indent=2) + "\n")
    print(f"done: {len(services)} services, {changed} flagged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
