#!/usr/bin/env python3
"""Telegram verified-changes alerts — PREPARED, never sends by default.

Dry-run (default): prints the exact message that WOULD be posted for
verified changes since a date. Sending requires BOTH --send and the
env vars FREEQUOTA_TELEGRAM_BOT_TOKEN + FREEQUOTA_TELEGRAM_CHAT_ID,
which only Alain creates (BotFather + channel). Nothing here creates
a bot, a channel, or posts without that explicit setup. Only verified
published changes (data/changes.json) are announced; pending flags
never are. Signed zorvanx, plain text, official source per change.
"""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://freequota.pages.dev"
MAX_CHARS = 4096  # Telegram message limit


def load_changes(since=None, path=None):
    changes = json.loads((path or ROOT / "data" / "changes.json").read_text())
    out = [c for c in changes
           if c.get("type") != "flagged" and (not since or c["date"] > since)]
    return sorted(out, key=lambda c: (c["date"], c.get("service", "")))


def format_message(changes, limit=10):
    if not changes:
        return None  # silence when nothing verified changed
    lines = ["FreeQuota — verified free-tier changes", ""]
    for c in changes[-limit:]:
        lines.append(f"{c['date']} · {c['service']}: {c['summary']}")
        sid = c.get("service_id") or ""
        page = f"{SITE}/services/{sid}/" if sid else f"{SITE}/changes/"
        lines.append(f"  {page} · source: {c.get('source_url','')}")
    if len(changes) > limit:
        lines.append(f"…and {len(changes) - limit} more: {SITE}/changes/")
    lines += ["", f"All changes: {SITE}/changes/ · RSS: {SITE}/feed.xml", "— zorvanx"]
    msg = "\n".join(lines)
    return msg[:MAX_CHARS]


def send_telegram(message, token, chat_id, opener=urllib.request.urlopen):
    body = json.dumps({"chat_id": chat_id, "text": message,
                       "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage", data=body,
        headers={"Content-Type": "application/json"})
    with opener(req, timeout=20) as r:
        return json.loads(r.read()).get("ok") is True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", help="only changes after YYYY-MM-DD")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--send", action="store_true",
                    help="actually post (needs bot token + chat id env vars)")
    args = ap.parse_args(argv)
    msg = format_message(load_changes(args.since), args.limit)
    if msg is None:
        print("no verified changes; nothing to send")
        return 0
    if not args.send:
        print("[dry-run, not sent]\n" + msg)
        return 0
    token = os.environ.get("FREEQUOTA_TELEGRAM_BOT_TOKEN", "")
    chat = os.environ.get("FREEQUOTA_TELEGRAM_CHAT_ID", "")
    if not token or not chat:
        print("refusing to send: FREEQUOTA_TELEGRAM_BOT_TOKEN / "
              "FREEQUOTA_TELEGRAM_CHAT_ID not set (Alain creates bot+channel)",
              file=sys.stderr)
        return 2
    print("sent" if send_telegram(msg, token, chat) else "telegram refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
