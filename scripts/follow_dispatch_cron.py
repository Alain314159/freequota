#!/usr/bin/env python3
"""Rotate SPONSOR_ADMIN_SECRET and dispatch follow emails in same process.
Secret never printed or stored on disk."""
import json, os, secrets, subprocess, sys, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response
HOST="api.cloudflare.com"; ACCT="fd78f4002006695beb9ad65cebf94156"
secret = secrets.token_urlsafe(32)
url=f"https://{HOST}/client/v4/accounts/{ACCT}/workers/scripts/free-tier-radar-donations/secrets"
req=urllib.request.Request(url, data=json.dumps({"name":"SPONSOR_ADMIN_SECRET","text":secret,"type":"secret_text"}).encode(), method="PUT", headers={"Content-Type":"application/json"})
add_surrogate_to_request(req,"custom.cloudflare",allowed_hosts=[HOST])
req.add_header("X-Auth-Email","alaincruz446@gmail.com")
with urllib.request.urlopen(req,timeout=60) as r:
    ok=read_json_response(r).get("success")
print("secret rotated:", bool(ok))
if not ok: raise SystemExit(1)
import time; time.sleep(15)
env=dict(os.environ, FOLLOW_ADMIN_SECRET=secret)
raise SystemExit(subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__),"follow_dispatch.py")], env=env).returncode)
