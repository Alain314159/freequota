#!/usr/bin/env python3
"""System improvements: confidence, staleness, re-verify queue, digest.

Everything here is DERIVED at build time from data/services.json (plus
data/changes.json / data/pending-flags.json / data/bot-status.json).
Nothing is hand-edited into services.json: a hand-written score would
rot the day after it was written, while these inputs are already kept
current by the daily bot and by reviewers.

Subcommands (default: build = all of them):
  confidence  site/data/confidence.json + site/confidence/index.html (subtle page)
  staleness   data/staleness-report.md   (verified_at age tiers)
  queue       data/reverify-queue.json   (oldest / least-confident first)
  digest      data/alert-digest.md       (weekly summary, issue-body ready)
  budget      flag-budget report for one run (issue body + JSON summary;
              the workflow opens/closes the deduped bot-flag-budget issue)
  build       confidence + staleness + queue + digest

`diff_relevance()` is the shared scoring function for pending-flag
triage: import it instead of re-implementing keyword heuristics.

Usage: python3 scripts/system_improvements.py [cmd] [--today YYYY-MM-DD]
       [--limit N] [--days N]
Stdlib only, no network, no spending.
"""
import argparse
import html
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"

PLACEHOLDERS = {"", "none", "null", "n/a", "unknown", "tbd", "-"}

# Flags created in a single run above this = extractor/triage regression
# until proven otherwise (191-flag incident, 2026-12-19). The workflow
# alerts via one deduped issue; it never silently repeats.
FLAG_BUDGET = 20

# Core informative fields. Category-specific enrichment (free_models,
# benchmark, regions...) is deliberately NOT scored: an entry is not
# less trustworthy because a benchmark does not apply to it.
CORE_FIELDS = ("tagline", "free_tier", "card_required", "expires",
               "paid_from", "notes", "use_cases", "access_type")


def parse_date(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _present(value):
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() not in PLACEHOLDERS
    if isinstance(value, (list, dict)):
        return len(value) > 0
    return True  # booleans incl. False are real information


def _https(value):
    return isinstance(value, str) and urlparse(value).scheme == "https" \
        and bool(urlparse(value).hostname)


def recency_points(age_days):
    """0-30. Unknown/future verification dates earn nothing."""
    if age_days is None or age_days < 0:
        return 0
    for limit, points in ((7, 30), (30, 26), (90, 20), (180, 12), (365, 6)):
        if age_days <= limit:
            return points
    return 0


def confidence(entry, today):
    """Score 0-100 = completeness 40 + source 30 + recency 30.

    Returns dict with score, tier (high/medium/low) and the factor
    breakdown so the number is always explainable, never magic.
    """
    present = [f for f in CORE_FIELDS if _present(entry.get(f))]
    completeness = round(40 * len(present) / len(CORE_FIELDS))
    missing = [f for f in CORE_FIELDS if f not in present]

    source = 0
    if _https(entry.get("source_url")):
        source += 20
    if _https(entry.get("url")):
        source += 5
    # A second official page the bot can fall back to, or sourced
    # enrichment claims, mean the entry is cross-checkable.
    if _https(entry.get("check_url")) or (
            _present(entry.get("benchmark"))
            and _https(entry.get("benchmark_source_url"))) or (
            _present(entry.get("regions"))
            and _https(entry.get("regions_source_url"))):
        source += 5

    verified = parse_date(entry.get("verified_at"))
    age = (today - verified).days if verified else None
    recency = recency_points(age)

    score = completeness + source + recency
    tier = "high" if score >= 90 else "medium" if score >= 70 else "low"
    return {"score": score, "tier": tier,
            "factors": {"completeness": completeness, "source": source,
                        "recency": recency},
            "missing_core_fields": missing,
            "verified_at": entry.get("verified_at"),
            "age_days": age}


def staleness_tier(age_days):
    if age_days is None or age_days < 0:
        return "unknown"      # missing / malformed / future-dated
    if age_days <= 30:
        return "fresh"
    if age_days <= 90:
        return "aging"
    if age_days <= 180:
        return "stale"
    return "critical"


# --- diff relevance (shared with pending-flag triage) -------------------

# Words that, appearing/disappearing on a pricing page, usually mean the
# free tier itself moved. Weighted: removal/limit language > generic.
RELEVANCE_KEYWORDS = {
    "removed": 18, "discontinued": 18, "no longer": 18, "shut down": 18,
    "deprecated": 12, "limit": 10, "quota": 10, "credit": 8, "credits": 8,
    "free tier": 10, "free plan": 10, "trial": 8, "credit card": 8,
    "pricing": 6, "price": 6, "per month": 6, "/month": 6, "tokens": 5,
    "requests": 5, "upgrade": 4, "billing": 4,
}
_NUMBER = re.compile(r"\$?\d[\d,]*(?:\.\d+)?\s*(?:%|k|m|gb|mb|tokens?|requests?|credits?)?",
                     re.I)


def _numbers(text):
    return Counter(re.sub(r"[,\s]", "", m.group(0).lower())
                   for m in _NUMBER.finditer(text or ""))


def _changed_number_values(old, new):
    """Distinct changed number values, years excluded.

    The old scorer counted every occurrence (a pricing table
    repeating one unit 130 times scored the 30 cap, same as a
    $15->$20 rise; 50/143 queued flags sat at priority exactly 30
    on 2026-12-23). Distinct values + a lower cap keep ordering
    meaningful; currency amounts weigh more than bare numbers."""
    def values(text):
        return {v for v in _numbers(text)
                if not re.fullmatch(r"(19|20)\d\d", v)}
    changed = values(old) ^ values(new)
    amounts = {v for v in changed if v.startswith("$")}
    return changed - amounts, amounts


def diff_relevance(old_text, new_text):
    """0-100: how likely a page diff is a real free-tier change.

    Deterministic and explainable; triage code should import this
    rather than grow its own keyword list. Identical/empty diffs = 0.
    Callers pass changed lines (check.prune_pending), not excerpts.
    """
    old, new = (old_text or "").lower(), (new_text or "").lower()
    if old == new:
        return 0
    if not old or not new:
        # No baseline to diff against: uncomparable, needs a look,
        # but keyword presence alone must not masquerade as change.
        return 40
    keyword = sum(weight for word, weight in RELEVANCE_KEYWORDS.items()
                  if (word in old) != (word in new))
    numbers, amounts = _changed_number_values(old, new)
    score = (min(keyword, 30)
             + min(12, 4 * len(numbers))
             + min(24, 8 * len(amounts)))
    return min(100, score)


def relevance_reasons(old_text, new_text):
    """Human-readable companion to diff_relevance() for reports."""
    old, new = (old_text or "").lower(), (new_text or "").lower()
    if old != new and (not old or not new):
        return ["no baseline excerpt to diff"]
    out = [w for w in RELEVANCE_KEYWORDS if (w in old) != (w in new)]
    numbers, amounts = _changed_number_values(old, new)
    if amounts:
        out.append(f"{len(amounts)} amount(s) changed")
    if numbers:
        out.append(f"{len(numbers)} number(s) changed")
    return out


# --- loading -------------------------------------------------------------

def load(name, default):
    path = DATA / name
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def scored_services(today):
    services = load("services.json", [])
    out = []
    for s in services:
        c = confidence(s, today)
        out.append({"id": s.get("id"), "name": s.get("name"),
                    "category": s.get("category"),
                    "source_url": s.get("source_url"), **c,
                    "staleness": staleness_tier(c["age_days"])})
    return out


# --- outputs -------------------------------------------------------------

def write_confidence(scored, today):
    payload = {
        "generated_at": today.isoformat(),
        "method": "completeness(40)+source(30)+recency(30); see data/IMPROVEMENTS.md",
        "tiers": dict(Counter(s["tier"] for s in scored)),
        "entries": {s["id"]: {"score": s["score"], "tier": s["tier"],
                              "factors": s["factors"],
                              "missing_core_fields": s["missing_core_fields"],
                              "verified_at": s["verified_at"],
                              "age_days": s["age_days"]}
                    for s in scored},
    }
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    (SITE / "data" / "confidence.json").write_text(
        json.dumps(payload, indent=1, ensure_ascii=False) + "\n")

    # Subtle standalone page: summary + the entries that most need a
    # second look. Static HTML plus the aggregate pageview beacon every
    # other page carries; the card UI can read confidence.json later
    # without changing this format.
    lowest = sorted(scored, key=lambda s: (s["score"], s["id"] or ""))[:50]
    rows = "\n".join(
        f'<tr><td>{html.escape(str(s["name"]))}</td><td>{s["score"]}</td>'
        f'<td>{s["tier"]}</td><td>{html.escape(str(s["verified_at"] or "—"))}</td>'
        f'<td>{html.escape(", ".join(s["missing_core_fields"]) or "—")}</td></tr>'
        for s in lowest)
    tiers = payload["tiers"]
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data confidence — FreeQuota</title>
<meta name="description" content="How confident is each FreeQuota entry? Scores from field completeness, official sourcing and verification recency, with the entries that most need a second look.">
<link rel="canonical" href="https://freequota.pages.dev/confidence/"><link rel="alternate" hreflang="en" href="https://freequota.pages.dev/confidence/"><link rel="alternate" hreflang="x-default" href="https://freequota.pages.dev/confidence/">
<link rel="stylesheet" href="/styles.css?v=34">
<meta property="og:title" content="Data confidence — FreeQuota">
<meta property="og:description" content="Per-entry confidence scores for the FreeQuota dataset: completeness, official sourcing and verification recency.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://freequota.pages.dev/confidence/">
<meta property="og:image" content="https://freequota.pages.dev/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://freequota.pages.dev/og.png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
</head><body>
<h1>Data confidence</h1>
<p>Every entry is scored at build time (never by hand) from field
completeness, official sourcing and verification recency.
{len(scored)} entries: {tiers.get('high', 0)} high,
{tiers.get('medium', 0)} medium, {tiers.get('low', 0)} low.
Generated {today.isoformat()}. Raw data:
<a href="/data/confidence.json">data/confidence.json</a>.</p>
<h2>Lowest-confidence entries</h2>
<table><thead><tr><th>Service</th><th>Score</th><th>Tier</th>
<th>Verified</th><th>Missing core fields</th></tr></thead>
<tbody>{rows}</tbody></table>
<p><a href="/">← FreeQuota</a> · <a href="/methodology/">Methodology</a> ·
<a href="/#support">♥ Support</a> · <a href="/sponsor/">Sponsor</a></p>
<script>try{{fetch('https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/event',{{method:'POST',mode:'cors',keepalive:true,headers:{{'Content-Type':'text/plain'}},body:JSON.stringify({{type:'pageview',path:location.pathname}})}}).catch(function(){{}});}}catch(e){{}}</script>
</body></html>
"""
    (SITE / "confidence").mkdir(parents=True, exist_ok=True)
    (SITE / "confidence" / "index.html").write_text(page)
    # Legacy standalone file: Pages pretty-URL 308 + the old
    # _redirects rule looped /confidence.html <-> /confidence.
    legacy = SITE / "confidence.html"
    if legacy.exists():
        legacy.unlink()
    return payload["tiers"]


def write_staleness(scored, today):
    counts = Counter(s["staleness"] for s in scored)
    oldest = sorted((s for s in scored if s["age_days"] is not None),
                    key=lambda s: (-s["age_days"], s["id"] or ""))[:50]
    unknown = [s for s in scored if s["staleness"] == "unknown"]
    lines = [f"# Staleness report — {today.isoformat()}", "",
             "Age of `verified_at`. Generated by "
             "`scripts/system_improvements.py staleness`; do not edit by hand.",
             "", "| Tier | Age | Entries |", "|---|---|---|",
             f"| fresh | ≤30d | {counts.get('fresh', 0)} |",
             f"| aging | 31–90d | {counts.get('aging', 0)} |",
             f"| stale | 91–180d | {counts.get('stale', 0)} |",
             f"| critical | >180d | {counts.get('critical', 0)} |",
             f"| unknown | missing/malformed/future | {counts.get('unknown', 0)} |",
             "", "## Oldest verified entries", ""]
    lines += [f"- `{s['id']}` ({s['name']}) — verified {s['verified_at']} "
              f"({s['age_days']}d ago, {s['staleness']}, confidence {s['score']})"
              for s in oldest] or ["- none"]
    if unknown:
        lines += ["", "## Unknown verification date", ""]
        lines += [f"- `{s['id']}` ({s['name']}) — verified_at={s['verified_at']!r}"
                  for s in unknown]
    (DATA / "staleness-report.md").write_text("\n".join(lines) + "\n")
    return dict(counts)


def build_queue(scored, limit):
    """Oldest first; low confidence and pending bot flags break ties up."""
    pending_ids = {p.get("service_id") for p in load("pending-flags.json", [])}
    def key(s):
        age = s["age_days"] if s["age_days"] is not None else 10 ** 6
        return (-age, s["score"], s["id"] or "")
    queue = []
    for s in sorted(scored, key=key)[:limit]:
        reasons = []
        if s["staleness"] in ("stale", "critical", "unknown"):
            reasons.append(f"staleness:{s['staleness']}")
        if s["tier"] == "low":
            reasons.append("low-confidence")
        if s["id"] in pending_ids:
            reasons.append("pending-bot-flag")
        if s["missing_core_fields"]:
            reasons.append("missing:" + ",".join(s["missing_core_fields"]))
        queue.append({"id": s["id"], "name": s["name"],
                      "verified_at": s["verified_at"],
                      "age_days": s["age_days"], "staleness": s["staleness"],
                      "confidence": s["score"], "tier": s["tier"],
                      "source_url": s["source_url"],
                      "reasons": reasons or ["oldest-verified"]})
    return queue


def write_queue(scored, today, limit):
    queue = build_queue(scored, limit)
    payload = {"generated_at": today.isoformat(),
               "note": "Oldest/least-confident entries for bot or agent "
                       "re-verification. Generated; do not edit by hand.",
               "queue": queue}
    (DATA / "reverify-queue.json").write_text(
        json.dumps(payload, indent=1, ensure_ascii=False) + "\n")
    return len(queue)


# --- flag classes / budget ----------------------------------------------

# Kept-reasons from triage.py that mean "cannot prove noise, but also
# cannot prove a real change": these queue as uncertain, not real.
_UNCERTAIN_KEPT = ("no baseline", "truncated", "cannot prove",
                   "no diff evidence", "not recognisable",
                   "not recognizable", "uncomparable")


def flag_class(entry):
    """'real' (queued, non-noise evidence) or 'uncertain' (queued,
    inconclusive evidence). A manual triage_note saying "uncertain"
    wins over the automatic kept-reason: a human already looked."""
    if "uncertain" in (entry.get("triage_note") or "").lower():
        return "uncertain"
    kept = ((entry.get("triage") or {}).get("kept") or "").lower()
    if not kept or any(marker in kept for marker in _UNCERTAIN_KEPT):
        return "uncertain"
    return "real"


def _dated(entries, since, today):
    return [e for e in entries
            if (d := parse_date(e.get("date"))) and since <= d <= today]


def flag_budget(today, run_url=""):
    """(summary dict, issue-body markdown) for one run's flag budget.

    `flagged_today` in the heartbeat is the count created by the run;
    it is only trusted when the heartbeat is dated today (`valid`).
    Class counts are observed, not a partition: triage also dismisses
    older flags, so discarded-today + queued-from-today need not sum
    to flagged_today.
    """
    bot = load("bot-status.json", {})
    pending = load("pending-flags.json", [])
    log = load("triage-log.json", [])
    # Budget counts new signal only: repeat_same_hash flags are an
    # already-queued page text re-raised against a held snapshot
    # (65/145 on 2026-12-23), not new flags created by the run.
    if isinstance(bot.get("flagged_new"), int) and \
            isinstance(bot.get("flagged_repeat_changed"), int):
        flagged = bot["flagged_new"] + bot["flagged_repeat_changed"]
    else:
        flagged = bot.get("flagged_today")
    valid = isinstance(flagged, int) and parse_date(bot.get("date")) == today
    discarded = _dated(log, today, today)
    queued_today = _dated(pending, today, today)
    classes = Counter(flag_class(p) for p in queued_today)
    kinds = Counter(e.get("check_kind") or "unknown"
                    for e in queued_today + discarded)
    discard_reasons = Counter(e.get("reason") or "unknown"
                              for e in discarded)
    summary = {
        "date": today.isoformat(), "budget": FLAG_BUDGET,
        "flagged_today": flagged if isinstance(flagged, int) else None,
        "valid": valid,
        "over": bool(valid and flagged > FLAG_BUDGET),
        "auto_discarded_today": len(discarded),
        "queued_today_real": classes.get("real", 0),
        "queued_today_uncertain": classes.get("uncertain", 0),
        "pending_total": len(pending),
        "coverage": bot.get("coverage"),
        "failed_today": bot.get("failed_today"),
    }
    top = sorted(queued_today,
                 key=lambda p: (-(p.get("priority") or 0),
                                -diff_relevance(p.get("old_excerpt", ""),
                                                p.get("new_excerpt", "")),
                                p.get("service_id") or ""))[:20]
    lines = [
        f"Flag budget exceeded on {today.isoformat()}: "
        f"**{flagged} flags created in one run** "
        f"(budget: >{FLAG_BUDGET} alerts). This is the 191-flag "
        "incident pattern (2026-12-19) until proven otherwise — "
        "check the extractor/triage before reviewing flags by hand.",
        "",
        f"- Run: {run_url or '(see Actions tab)'}",
        f"- Created this run (`flagged_today`): {flagged}",
        f"- Auto-discarded by triage today (incl. older flags): "
        f"{len(discarded)}",
        f"- Still queued from today: {classes.get('real', 0)} real / "
        f"{classes.get('uncertain', 0)} uncertain",
        f"- Pending total after triage: {len(pending)}",
        f"- Coverage: {bot.get('coverage', '?')} "
        f"({bot.get('coverage_primary', '?')} primary + "
        f"{bot.get('coverage_secondary', '?')} secondary), "
        f"failed today: {bot.get('failed_today', '?')}",
        "",
        "## Counts by class",
        "",
        "| Class | Count |", "|---|---|",
        f"| created this run | {flagged} |",
        f"| auto-discarded (triage, today) | {len(discarded)} |",
        f"| queued real (from today) | {classes.get('real', 0)} |",
        f"| queued uncertain (from today) | {classes.get('uncertain', 0)} |",
    ]
    lines += [f"| check_kind: {kind} (queued+discarded today) | {n} |"
              for kind, n in sorted(kinds.items())]
    if discard_reasons:
        lines += ["", "Auto-discarded by reason:", ""]
        lines += [f"- {n}× {reason}"
                  for reason, n in discard_reasons.most_common()]
    lines += ["", "## Top queued services from today (priority, then "
              "diff relevance)", ""]
    lines += [f"- `{p.get('service_id')}` ({p.get('service')}) — "
              f"{flag_class(p)}, priority {p.get('priority')}, "
              f"relevance {diff_relevance(p.get('old_excerpt', ''), p.get('new_excerpt', ''))}, "
              f"{p.get('check_kind') or 'unknown'} check"
              for p in top] or ["- none still queued from today "
                                 "(all auto-discarded or superseded)"]
    lines += ["", "This issue is rewritten by the daily-check workflow "
              "while over budget and auto-closed by the first later "
              "run back under budget. Do not edit the counts by hand."]
    return summary, "\n".join(lines) + "\n"


def build_digest(scored, today, days):
    since = today - timedelta(days=days)
    changes = [c for c in load("changes.json", [])
               if (d := parse_date(c.get("date"))) and since <= d <= today]
    future = [c for c in load("changes.json", [])
              if (d := parse_date(c.get("date"))) and d > today]
    pending = load("pending-flags.json", [])
    for p in pending:
        p["_relevance"] = diff_relevance(p.get("old_excerpt", ""),
                                         p.get("new_excerpt", ""))
    pending.sort(key=lambda p: (-p["_relevance"], p.get("service_id") or ""))
    stale = Counter(s["staleness"] for s in scored)
    tiers = Counter(s["tier"] for s in scored)
    bot = load("bot-status.json", {})

    lines = [f"# FreeQuota weekly alert digest — {today.isoformat()}", "",
             f"Window: last {days} days (since {since.isoformat()}). "
             "Generated by `scripts/system_improvements.py digest`; "
             "safe to paste as a GitHub issue body.", "",
             "## Snapshot", "",
             f"- Entries: {len(scored)} "
             f"(confidence high {tiers.get('high', 0)} / "
             f"medium {tiers.get('medium', 0)} / low {tiers.get('low', 0)})",
             f"- Staleness: fresh {stale.get('fresh', 0)}, "
             f"aging {stale.get('aging', 0)}, stale {stale.get('stale', 0)}, "
             f"critical {stale.get('critical', 0)}, "
             f"unknown {stale.get('unknown', 0)}",
             f"- Pending bot flags awaiting review: {len(pending)}"]
    if bot:
        lines.append(
            f"- Bot heartbeat: {bot.get('date', '?')} — "
            f"coverage {bot.get('coverage', '?')} "
            f"({bot.get('coverage_primary', '?')} primary + "
            f"{bot.get('coverage_secondary', '?')} secondary), "
            f"uncovered {bot.get('uncovered_ids') or []}, "
            f"failed today {bot.get('failed_today', bot.get('failed', '?'))}, "
            f"flags created in latest run "
            f"{bot.get('flagged_today', '?')} (budget >{FLAG_BUDGET} alerts)")
        failed_ids = bot.get("failed_ids") or []
        if failed_ids:
            lines.append("- Fetch failures (latest run): "
                         + ", ".join(f"`{i}`" for i in failed_ids[:20])
                         + (f" … +{len(failed_ids) - 20} more"
                            if len(failed_ids) > 20 else ""))
    discarded = _dated(load("triage-log.json", []), since, today)
    queued_classes = Counter(flag_class(p) for p in pending)
    lines += ["", f"## Flag triage (last {days} days)", "",
              f"- Auto-discarded as proven noise: {len(discarded)}",
              f"- Queued now: {queued_classes.get('real', 0)} real / "
              f"{queued_classes.get('uncertain', 0)} uncertain "
              f"({len(pending)} pending total)"]
    lines += [f"  - {n}× {reason}" for reason, n in
              Counter(e.get("reason") or "unknown"
                      for e in discarded).most_common()]
    lines += ["", f"## Confirmed changes ({len(changes)})", ""]
    lines += [f"- {c.get('date')} **{c.get('service')}** — {c.get('summary')}"
              for c in sorted(changes, key=lambda c: c.get("date", ""),
                              reverse=True)] or ["- none in window"]
    if future:
        lines += ["", f"⚠ {len(future)} change(s) are future-dated and "
                  "excluded above; check data/changes.json."]
    lines += ["", "## Pending flags by diff relevance (top 20)", ""]
    lines += [f"- [{p['_relevance']}] `{p.get('service_id')}` "
              f"({p.get('service')}) — {p.get('summary', '')} "
              f"({', '.join(relevance_reasons(p.get('old_excerpt',''), p.get('new_excerpt',''))) or 'no keyword/number signal'})"
              for p in pending[:20]] or ["- none pending"]
    queue = build_queue(scored, 10)
    lines += ["", "## Next re-verification queue (top 10)", ""]
    lines += [f"- `{q['id']}` — verified {q['verified_at']} "
              f"({q['age_days']}d), confidence {q['confidence']}, "
              f"{'; '.join(q['reasons'])}" for q in queue]
    return "\n".join(lines) + "\n"


def write_digest(scored, today, days):
    (DATA / "alert-digest.md").write_text(build_digest(scored, today, days))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", nargs="?", default="build",
                    choices=("build", "confidence", "staleness", "queue",
                             "digest", "budget"))
    ap.add_argument("--today", help="override date (YYYY-MM-DD), for tests")
    ap.add_argument("--limit", type=int, default=50, help="queue size")
    ap.add_argument("--days", type=int, default=7, help="digest window")
    ap.add_argument("--body-file", help="budget: write issue body here")
    ap.add_argument("--summary-file", help="budget: write JSON summary here")
    ap.add_argument("--run-url", default="", help="budget: Actions run URL")
    args = ap.parse_args(argv)
    today = parse_date(args.today) if args.today else date.today()
    if today is None:
        ap.error("--today must be YYYY-MM-DD")
    if args.cmd == "budget":
        summary, body = flag_budget(today, args.run_url)
        if args.body_file:
            Path(args.body_file).write_text(body)
        if args.summary_file:
            Path(args.summary_file).write_text(
                json.dumps(summary, indent=1) + "\n")
        print(json.dumps(summary))
        return 0
    scored = scored_services(today)
    if not scored:
        print("no services found", file=sys.stderr)
        return 1
    if args.cmd in ("build", "confidence"):
        print("confidence tiers:", write_confidence(scored, today))
    if args.cmd in ("build", "staleness"):
        print("staleness tiers:", write_staleness(scored, today))
    if args.cmd in ("build", "queue"):
        print("reverify queue:", write_queue(scored, today, args.limit))
    if args.cmd in ("build", "digest"):
        write_digest(scored, today, args.days)
        print("digest: data/alert-digest.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
