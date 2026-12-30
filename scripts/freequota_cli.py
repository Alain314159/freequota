#!/usr/bin/env python3
"""FreeQuota CLI/Raycast: search verified free tiers from local dataset or API."""
import json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
def search(q, services):
    q=q.lower(); return [s for s in services if q in (s["name"]+" "+s.get("category","")+" "+(s.get("tagline") or "")).lower()]
if __name__=="__main__":
    q=" ".join(sys.argv[1:]) or "llm"
    services=json.loads((ROOT/"data/services.json").read_text())
    for s in search(q,services)[:20]:
        print(f"{s['name']} | free={s.get('has_free_tier')} card={s.get('card_required')} | {s.get('free_tier') or ''} | verified {s.get('verified_at')}")
