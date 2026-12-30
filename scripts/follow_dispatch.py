#!/usr/bin/env python3
"""Send queued FreeQuota emails through Himalaya, then mark them sent.

Drains every Worker outbox on the same schedule: follow confirmations +
verified-change alerts, the weekly newsletter (confirmations + issues),
notify-me mail (quarantine/card-unknown/service-change confirmations +
alerts) and service-claim mail (domain confirmation, verified,
reconfirmation).

Run from the VM cron/manual:  FOLLOW_ADMIN_SECRET=<redacted>
The secret is the Worker's SPONSOR_ADMIN_SECRET (rotate + use in the
same process, never printed). Email only ever goes to people who asked
for it with consent: follows and the newsletter start only after the
double-opt-in click, claim mail goes to the contact/domain inbox given
at claim start. Follow alerts and newsletter mail carry
List-Unsubscribe (one-click POST + link); claim mail has no
unsubscribe (it is transactional claim/reconfirm mail only, and the
payload carries no unsubscribe_url, so no header is invented).
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

WORKER = os.environ.get(
    "FREEQUOTA_WORKER",
    "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev")
HIMALAYA = os.path.expanduser("~/workspace/tools/himalaya/bin/himalaya")
FROM = os.environ.get("FREEQUOTA_FROM", "zorvanx1@gmail.com")
OUTBOXES = ("/api/follow/outbox", "/api/newsletter/outbox",
            "/api/notify/outbox", "/api/service-claim/outbox",
            "/api/account/outbox")


# The cron rotates SPONSOR_ADMIN_SECRET right before dispatching.
# Cloudflare propagates a new secret version gradually, so for a short
# window some requests still land on a Worker version holding the old
# secret and answer 401 while others already succeed (seen live
# 2026-12-29: follow outbox OK, newsletter/claim 401 in the same run).
# Retry 401s with backoff instead of failing the run; marking sent is
# idempotent (status='queued' guard), so retrying POSTs is safe too.
RETRY_401_DELAYS = (5, 10, 20, 30)


def call(method, path, secret, body=None, delays=RETRY_401_DELAYS,
         sleep=time.sleep):
    for attempt in range(len(delays) + 1):
        req = urllib.request.Request(
            WORKER + path, method=method,
            headers={"X-Admin-Secret": secret,
                     "Content-Type": "application/json",
                     "User-Agent": "Mozilla/5.0 FreeQuota"},
            data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.HTTPError, urllib.error.URLError,
                ConnectionError, TimeoutError) as e:
            # 401 = secret still propagating; connection resets / 5xx
            # happen while the new Worker version rolls out too (seen
            # live 2026-12-29). Other 4xx are real errors: no retry.
            code = getattr(e, "code", None)
            if (code is not None and code < 500 and code != 401) \
                    or attempt == len(delays):
                raise
            print(f"{path} {code or type(e).__name__} (rollout?), "
                  f"retry in {delays[attempt]}s")
            sleep(delays[attempt])


def message(item):
    if item.get("kind") == "confirm" and "service" in item:
        # Follow confirmation (newsletter/claim payloads already carry
        # their own subject/body and fall through to the generic case).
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
    headers = [f"From: zorvanx <{FROM}>", f"To: {item['to']}",
               f"Subject: {subject}"]
    if item.get("unsubscribe_url"):
        headers.append(f"List-Unsubscribe: <{item['unsubscribe_url']}>")
        # Follow alerts predate the flag and always supported one-click;
        # newsletter payloads set list_unsubscribe_post explicitly.
        if item.get("list_unsubscribe_post", True):
            headers.append("List-Unsubscribe-Post: List-Unsubscribe=One-Click")
    headers += ["Content-Type: text/plain; charset=utf-8", "", body]
    return "\n".join(headers)


def drain(path, secret):
    """Send one outbox; return (total, sent). A failure in one outbox
    must not block the others, so callers catch per-outbox errors."""
    outbox = call("GET", path, secret)["outbox"]
    sent = []
    for item in outbox:
        with tempfile.NamedTemporaryFile("w", suffix=".eml", delete=False) as f:
            f.write(message(item))
            tmp = f.name
        try:
            r = subprocess.run([HIMALAYA, "message", "send", tmp],
                               capture_output=True, text=True, timeout=120)
            if r.returncode == 0:
                sent.append(item["id"])
                print(f"sent {path} {item['kind']} -> {item['to']}")
            else:
                print(f"FAILED {path} {item['kind']} -> {item['to']}: "
                      f"{(r.stderr or r.stdout).strip()[:200]}")
        finally:
            os.unlink(tmp)
    if sent:
        print(call("POST", path, secret, {"sent_ids": sent}))
    print(f"{path} outbox {len(outbox)}, sent {len(sent)}")
    return len(outbox), len(sent)


def main():
    secret = os.environ.get("FOLLOW_ADMIN_SECRET", "")
    if not secret:
        print("FOLLOW_ADMIN_SECRET not set (Worker SPONSOR_ADMIN_SECRET); "
              "rotate + use in the same process, never print it.")
        return 2
    total = sent_total = 0
    failed = False
    for path in OUTBOXES:
        try:
            n, sent = drain(path, secret)
        except Exception as e:  # keep draining the remaining outboxes
            print(f"FAILED {path}: {e}")
            failed = True
            continue
        total += n
        sent_total += sent
        failed = failed or sent != n
    print(f"all outboxes {total}, sent {sent_total}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
