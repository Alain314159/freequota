#!/usr/bin/env python3
"""Regenerate README.md tables + site data copies from data/services.json."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
services = json.loads((ROOT / "data/services.json").read_text())
services.sort(key=lambda s: (s["category"], s["name"].lower()))
latest = max(s["verified_at"] for s in services)

def card(s):
    return {True: "⚠️ yes", False: "✅ no"}.get(s.get("card_required"), "❔")

lines = [
    "# 📡 Free Tier Radar",
    "",
    "**Verified free tiers for AI APIs and developer services** — real limits,",
    "whether a card is required, and when they expire. Every entry is checked",
    "against the official pricing page, and a bot re-checks every source weekly",
    "and flags pages that changed (see `data/changes.json`).",
    "",
    f"🌐 **Browse & filter:** https://free-tier-radar-9n5.pages.dev/  ",
    f"📦 **Dataset:** [`data/services.json`](data/services.json) (MIT, {len(services)} services, last verified {latest})",
    "",
    "## Why",
    "",
    "Free-tier lists rot fast: limits get cut, cards become mandatory, credits",
    "expire. This directory records the limit, the card requirement, the expiry",
    "and the official source for every entry — and watches those sources so",
    "changes surface instead of silently breaking your project.",
    "",
]

for cat in sorted({s["category"] for s in services}):
    lines += [f"## {cat}", "", "| Service | Free tier | Card? | Expires |", "|---|---|---|---|"]
    for s in services:
        if s["category"] != cat:
            continue
        limit = s["free_tier"].replace("|", "\\|")
        lines.append(f"| [{s['name']}]({s['url']}) | {limit} | {card(s)} | {s.get('expires') or '—'} |")
    lines.append("")

lines += [
    "## Contributing",
    "",
    "Found a free tier that's missing, or a limit that changed? Open a PR editing",
    "`data/services.json` — every entry needs an official `source_url` proving the",
    "limit. No source, no merge.",
    "",
    "## Support",
    "",
    "If this saved you from a surprise bill, a star helps others find it.",
    "Donations in USDT on **BNB Smart Chain (BEP-20) only**:",
    "",
    "`0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372`",
    "",
    "⚠️ Send only BNB Smart Chain assets to this address; other networks will be lost.",
    "",
    "## License",
    "",
    "MIT. Limits belong to their respective services; always confirm on the",
    "official page before depending on a free tier in production.",
    "",
]

(ROOT / "README.md").write_text("\n".join(lines))
site_data = ROOT / "site/data"
site_data.mkdir(exist_ok=True)
for name in ("services.json", "changes.json"):
    src = ROOT / "data" / name
    if src.exists():
        shutil.copy(src, site_data / name)
print(f"README built: {len(services)} services")
