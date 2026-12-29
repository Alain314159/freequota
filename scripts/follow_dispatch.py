#!/usr/bin/env python3
"""Send queued FreeQuota follow emails (confirmations + verified-change
alerts) through Himalaya, then mark them sent in the Worker outbox.

Run from the VM cron/manual:  FOLLOW_ADMIN_SECRET=... follow_dispatch.py
The secret is the Worker's SPONSOR_ADMIN_SECRET (rotate + use in the
same process, never printed). Email only ever goes to people who
followed a service with consent; every alert carries List-Unsubscribe
(one-click POST + link) and confirmations start nothing until clicked.
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

WORKER = os.environ.get(
    "FREEQUOTA_WORKER",
    "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev")
HIMALAYA = os.path.expanduser("~/workspace/tools/himalaya/bin/himalaya")
FROM = os.environ.get("FREEQUOTA_FROM", "zorvanx1@gmail.com")


def call(method, path, secret, body=None):
    req = urllib.request.Request(
        WORKER + path, method=method,
        headers={"X-Admin-Secret": secret, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 FreeQuota"},
        data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def message(item):
    if item["kind"] == "confirm":
        subject = f"Confirm: follow {item['service']} on FreeQuota"
        body = (
            f"You asked to follow {item['service']} on FreeQuota.\n\n"
            "Confirm to get an alert only when a verified free-tier "
            "change for this service is published, with the official "
            f"source:\n{item['confirm_url']}\n\n"
            "If this was not you, ignore this email: nothing starts "
            "without the click, and the pending follow expires unused.\n"
            f"Or remove it now: {item['unsubscribe_url']}\n\n"
            "— zorvanx, FreeQuota\n")
    else:
        subject, body = item["subject"], item["body"] + "\n"
    headers = [
        f"From: zorvanx <{FROM}>", f"To: {item['to']}",
        f"Subject: {subject}",
        f"List-Unsubscribe: <{item['unsubscribe_url']}>",
        "List-Unsubscribe-Post: List-Unsubscribe=One-Click",
        "Content-Type: text/plain; charset=utf-8", "", body,
    ]
    return "\n".join(headers)


def main():
    secret = os.environ.get("FOLLOW_ADMIN_SECRET", "")
    if not secret:
        print("FOLLOW_ADMIN_SECRET not set (Worker SPONSOR_ADMIN_SECRET); "
              "rotate + use in the same process, never print it.")
        return 2
    outbox = call("GET", "/api/follow/outbox", secret)["outbox"]
    sent = []
    for item in outbox:
        with tempfile.NamedTemporaryFile("w", suffix=".eml", delete=False) as f:
            f.write(message(item))
            path = f.name
        try:
            r = subprocess.run([HIMALAYA, "message", "send", path],
                               capture_output=True, text=True, timeout=120)
            if r.returncode == 0:
                sent.append(item["id"])
                print(f"sent {item['kind']} -> {item['to']}")
            else:
                print(f"FAILED {item['kind']} -> {item['to']}: "
                      f"{(r.stderr or r.stdout).strip()[:200]}")
        finally:
            os.unlink(path)
    if sent:
        print(call("POST", "/api/follow/outbox", secret, {"sent_ids": sent}))
    print(f"outbox {len(outbox)}, sent {len(sent)}")
    return 0 if len(sent) == len(outbox) else 1


if __name__ == "__main__":
    sys.exit(main())
