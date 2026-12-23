#!/usr/bin/env python3
"""Regenerate README.md tables + site data copies from data/services.json.

README.md is generated: edit data/services.json (and this script for
layout), never README.md by hand.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DONATION_ADDRESS = "0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372"
REPO_URL = "https://github.com/Alain314159/freequota"
# TODO(domain): switch to https://freequota.dev once purchased.
SITE_URL = "https://freequota.pages.dev/"


def card(s):
    return {True: "⚠️ yes", False: "✅ no"}.get(s.get("card_required"), "❔")


def cell(value) -> str:
    """Escape a value for a Markdown table cell (pipes, newlines)."""
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def main() -> None:
    services = json.loads((ROOT / "data/services.json").read_text())
    services.sort(key=lambda s: (s["category"], s["name"].lower()))
    latest = max(s["verified_at"] for s in services)
    with_free = sum(1 for s in services if s.get("has_free_tier"))
    without_free = len(services) - with_free

    snapshots_path = ROOT / "data/snapshots.json"
    snapshots = json.loads(snapshots_path.read_text()) if snapshots_path.exists() else {}
    # Coverage split, same rule as scripts/check.py coverage_counts():
    # snapshot hash present = covered; check_kind "secondary" counts
    # separately, absent check_kind = legacy primary snapshot.
    cov_primary = cov_secondary = 0
    for s in services:
        snap = snapshots.get(s["id"], {})
        if snap.get("hash"):
            if snap.get("check_kind") == "secondary":
                cov_secondary += 1
            else:
                cov_primary += 1
    covered = cov_primary + cov_secondary
    uncovered = len(services) - covered
    bot_status = {}
    status_path = ROOT / "data/bot-status.json"
    if status_path.exists():
        try:
            bot_status = json.loads(status_path.read_text())
        except (OSError, ValueError):
            bot_status = {}

    lines = [
        "# 📡 FreeQuota",
        "",
        f"[![Daily check]({REPO_URL}/actions/workflows/weekly-check.yml/badge.svg)]"
        f"({REPO_URL}/actions/workflows/weekly-check.yml) "
        f"[![Services](https://img.shields.io/badge/services-{len(services)}-blue)]"
        "(data/services.json) "
        "[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)",
        "",
        "**Verified free tiers for AI APIs and developer services** — real limits,",
        "whether a card is required, and when they expire. Every entry is checked",
        "against its official page, and a bot re-checks source pages daily where",
        "they can be fetched, flagging pages that changed for human",
        "re-verification (unreviewed flags are not published).",
        "",
        f"🌐 **Browse & filter:** {SITE_URL}  ",
        f"📰 **Changes:** {SITE_URL}changes/ · **En español:** {SITE_URL}es/ · "
        f"**Methodology:** {SITE_URL}methodology/  ",
        f"📦 **Dataset:** [`data/services.json`](data/services.json) (MIT, {len(services)} services: "
        f"{with_free} with a free tier, {without_free} tracked with no free tier; last verified {latest})  ",
        f"🤖 **Bot coverage:** {cov_primary} primary + {cov_secondary} secondary = "
        f"{covered}/{len(services)} entries have an automated check. Primary means the",
        "bot hashes the official pricing/source page; secondary means that page blocks",
        "the bot, so it hashes a secondary official page instead (`check_url`: docs,",
        "changelog, status page or official releases) — a weaker signal, counted",
        "separately. Coverage counts entries with a stored snapshot"
        + (f"; on {bot_status.get('date')} the bot actually fetched "
           f"{bot_status.get('fetched_today')} pages "
           f"({bot_status.get('fetched_today_primary')} primary + "
           f"{bot_status.get('fetched_today_secondary')} secondary), "
           f"{bot_status.get('failed_today')} failed, "
           f"{bot_status.get('flagged_today')} flagged pending review"
           if isinstance(bot_status.get('fetched_today'), int) else "")
        + f". The other {uncovered} entries have no automated check yet and are",
        "queued for manual review in the weekly `coverage-review` issue. A flagged",
        "change means the checked page changed and the entry needs human",
        "re-verification — it does not by itself prove the limit changed.",
        "",
        "💛 **Support:** if this saved you from a surprise bill, a star helps others",
        f"find it. Donate at {SITE_URL}#support or sponsor at {SITE_URL}sponsor/ "
        "(founding sponsorship: 29 USDT for 30 days, always labelled, and paid",
        "placement never affects ranking, inclusion or recorded limits). Donations",
        "are voluntary and irreversible, with no live total or progress bar claimed.",
        "USDT on **BNB Smart Chain (BEP-20) only**: "
        f"`{DONATION_ADDRESS}` — send only BNB Smart Chain assets to this address;",
        "other networks/assets will be lost.",
        "",
        "## Why",
        "",
        "Free-tier lists rot fast: limits get cut, cards become mandatory, credits",
        "expire. This directory records the limit, the card requirement, the expiry",
        "and the official source for every entry — and watches those sources so",
        "changes surface instead of silently breaking your project.",
        "",
        "🚫 marks entries with **no free tier** (trial-only, credits-only or cut),",
        "kept so the absence is documented instead of rediscovered. Card column:",
        "✅ no card, ⚠️ card required, ❔ not stated on the official page.",
        "",
    ]

    for cat in sorted({s["category"] for s in services}):
        lines += [
            f"## {cat}", "",
            "| Service | Free tier | Card? | Expires | Source |",
            "|---|---|---|---|---|",
        ]
        for s in services:
            if s["category"] != cat:
                continue
            marker = "" if s.get("has_free_tier") else " 🚫 no free tier"
            lines.append(
                f"| [{cell(s['name'])}]({s['url']}){marker} "
                f"| {cell(s['free_tier'])} | {card(s)} "
                f"| {cell(s.get('expires') or 'unknown')} "
                f"| [official]({s['source_url']}) |"
            )
        lines.append("")

    lines += [
        "## Contributing",
        "",
        "Found a free tier that's missing, or a limit that changed? Open a PR editing",
        "`data/services.json` — every entry needs an official `source_url` proving the",
        "limit. No source, no merge. See [CONTRIBUTING.md](CONTRIBUTING.md) for the",
        "full schema, then run `python3 scripts/validate.py` and",
        "`python3 scripts/build_readme.py`.",
        "",
        "## Support",
        "",
        "If this saved you from a surprise bill, a star helps others find it.",
        f"Donate at {SITE_URL}#support — donations are voluntary and irreversible,",
        "and no live total or progress bar is claimed. Businesses can take the",
        f"founding sponsorship at {SITE_URL}sponsor/ (29 USDT for 30 days, always",
        "labelled; paid placement never affects ranking, inclusion or recorded",
        "limits).",
        "",
        "Donations in USDT on **BNB Smart Chain (BEP-20) only**:",
        "",
        f"`{DONATION_ADDRESS}`",
        "",
        "⚠️ Send only BNB Smart Chain assets to this address; other networks/assets will be lost.",
        "",
        "Maintained by zorvanx. Built with AI assistance; entries are checked",
        "against the official pages linked above, and bot-flagged changes are",
        "re-verified by a human before the recorded limit is updated.",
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
    print(f"README built: {len(services)} services, bot coverage "
          f"{cov_primary} primary + {cov_secondary} secondary = {covered}/{len(services)}")


if __name__ == "__main__":
    main()
