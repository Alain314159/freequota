#!/usr/bin/env python3
"""Weekly FreeQuota changes report from verified published changes only.

Source of truth: data/changes.json curated entries (type != "flagged").
Bot flags in data/pending-flags.json are unreviewed and never read here.
Weeks are ISO Monday-Sunday; only completed weeks are published as
reports (the current partial week appears once it ends). A completed
week with zero verified changes still gets an honest zero report for
the most recent completed week; older empty weeks get no page (no
archive of nothing). External draft (dev.to/Indie Hackers) is written
to data/weekly-drafts/ and never published automatically.
"""
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TYPES = ("free_removed", "free_worsened", "free_improved", "card",
         "price", "correction", "other")
LABELS = {
    "en": {"free_removed": "Free tier removed/ended",
           "free_worsened": "Free tier worsened/cut",
           "free_improved": "Free tier improved/expanded",
           "card": "Card requirement", "price": "Paid price",
           "correction": "Verification correction", "other": "Other verified change"},
    "es": {"free_removed": "Nivel gratuito eliminado/terminado",
           "free_worsened": "Nivel gratuito empeorado/recortado",
           "free_improved": "Nivel gratuito mejorado/ampliado",
           "card": "Requisito de tarjeta", "price": "Precio de pago",
           "correction": "Corrección de verificación", "other": "Otro cambio verificado"},
}
_REMOVED = re.compile(r"\b(removed|shut ?down|closed|ended|retired|sunset|"
                      r"discontinued|no longer (?:offers?|has)|zero free|"
                      r"winding down|end of life)\b", re.I)
_WORSE = re.compile(r"\b(cut|reduced|lowered|halv\w+|tightened|restricted|"
                    r"now requires|watermark (?:now|added)|limit (?:cut|reduced))\b", re.I)
_BETTER = re.compile(r"\b(added|raised|increased|expanded|now free|moved .* to free|"
                     r"new free|free tier (?:added|launched)|doubled)\b", re.I)
_CARD = re.compile(r"\b(card|credit card)\b", re.I)
_PRICE = re.compile(r"(\$|price|paid_from|per month|/month|/year)", re.I)
_CORRECTION = re.compile(r"^(correction|correct|update|set |note|add )|verified|"
                         r"already|catch|wording|clarif", re.I)
_EXPLICIT_CORRECTION = re.compile(r"^\s*correction\s*:", re.I)
_CARD_EVENT = re.compile(r"card (?:now |requirement |is )?(?:required|requirement|removed|dropped|added|no longer)|now requires? (?:a )?(?:credit )?card|no (?:credit )?card (?:now|required|needed)", re.I)
_PRICE_EVENT = re.compile(r"price (?:increased|decreased|changed|raised|cut|now)|paid_from (?:changed|now|.*\$)|(?:raised|lowered|increased|decreased) .*\$|\$[\d.]+\s*(?:->|→|to)\s*\$", re.I)


def classify(summary, change_type=None):
    """Explicit Correction:/type=correction wins; provider events
    (removed/worsened/improved) beat generic correction wording like
    "verified"/"added" inside the summary; card/price only when the
    card requirement or the price is the event, not a mention."""
    s = summary or ""
    if change_type == "correction" or _EXPLICIT_CORRECTION.search(s):
        return "correction"
    if _REMOVED.search(s):
        return "free_removed"
    if _CARD_EVENT.search(s) and not re.match(r"^\s*(correct|update|set |note|added|add )", s, re.I):
        return "card"
    if _WORSE.search(s):
        return "free_worsened"
    if _PRICE_EVENT.search(s):
        return "price"
    if _BETTER.search(s) and not _CORRECTION.search(s):
        return "free_improved"
    if _CORRECTION.search(s):
        return "correction"
    if _BETTER.search(s):
        return "free_improved"
    return "other"


def week_bounds(d):
    monday = d - timedelta(days=d.weekday())
    return monday, monday + timedelta(days=6)


def week_id(monday):
    iso = monday.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def load_changes(root=ROOT):
    raw = json.loads((root / "data/changes.json").read_text())
    out = []
    for c in raw:
        if c.get("type") == "flagged":
            continue
        try:
            d = date.fromisoformat(c.get("date") or "")
        except ValueError:
            continue
        out.append({**c, "_date": d, "kind": classify(c.get("summary") or c.get("change"), c.get("type"))})
    return out


def reports(changes, today=None):
    """[(monday, sunday, [changes])] completed weeks, newest first."""
    today = today or date.today()
    last_completed_monday = week_bounds(today)[0] - timedelta(days=7)
    by_week = {}
    for c in changes:
        monday, _ = week_bounds(c["_date"])
        if monday <= last_completed_monday:
            by_week.setdefault(monday, []).append(c)
    by_week.setdefault(last_completed_monday, [])  # honest zero week
    return [(m, m + timedelta(days=6),
             sorted(by_week[m], key=lambda c: (c["_date"], (c.get("service") or "").lower())))
            for m in sorted(by_week, reverse=True)]


def summary_counts(items):
    counts = Counter(c["kind"] for c in items)
    return {t: counts.get(t, 0) for t in TYPES}


def draft_markdown(monday, sunday, items, base="https://freequota.pages.dev"):
    wid = week_id(monday)
    counts = summary_counts(items)
    lines = [f"# Free tier changes this week ({monday} to {sunday})", "",
             "DRAFT - not published. Needs Alain's yes to exact text/channel "
             "before posting anywhere (dev.to / Indie Hackers).", "",
             f"Verified changes tracked by FreeQuota: {len(items)} "
             f"across {len({(c.get('service') or '').lower() for c in items})} services.", ""]
    if not items:
        lines += ["No verified free-tier changes were published this week. "
                  "That is the honest count: unreviewed bot flags are never "
                  "reported as changes.", ""]
    for t in TYPES:
        if counts[t]:
            lines.append(f"- {LABELS['en'][t]}: {counts[t]}")
    lines.append("")
    for c in items:
        src = f" Source: {c['source_url']}" if c.get("source_url") else ""
        lines.append(f"- {c['_date']} {c.get('service')}: "
                     f"{c.get('summary') or c.get('change') or ''}{src}")
    lines += ["", f"Full weekly report: {base}/changes/weekly/{wid}/",
              "Every entry is verified against the official page linked as source.",
              "", "AI disclosure: drafted with AI assistance from FreeQuota's "
              "verified change log; signed zorvanx.", ""]
    return "\n".join(lines)


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    reps = reports(load_changes())
    monday, sunday, items = reps[0]
    if argv and argv[0] != "--latest-completed":
        print("usage: weekly_report.py [--latest-completed]", file=sys.stderr)
        return 2
    out = ROOT / "data/weekly-drafts" / f"{week_id(monday)}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = draft_markdown(monday, sunday, items)
    if not out.exists() or out.read_text() != text:
        out.write_text(text)
    print(f"weekly {week_id(monday)} {monday}..{sunday} changes={len(items)} draft={out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
