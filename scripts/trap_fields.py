#!/usr/bin/env python3
"""Trap fields + generosity/freshness scores (round B, 2026-12-29;
generosity scoring revised ciclo 11, 2026-12-30).

Honest-unknown rule: a field is null unless data/services.json already
carries a verified value for it (official source_url + verified_at).
Nothing is inferred from marketing copy. Scores are computed only from
known components and always ship with their coverage, so an unknown
never silently counts as a zero in disguise: coverage says how much
of the formula was actually known.

Generosity (has_free_tier only, else null): this scores the *terms*
of the free offer, not the size of the quota -- every scored entry
carries generosity_basis="terms_not_quota" so consumers cannot
mistake it for a quota ranking.
  standing free tier 40 | card not required 20 (required 0,
  unknown = not scored) | expires never 20 / monthly reset 15 / weekly reset 12 /
  daily reset 10 / never-after-trial 10 / finite 0 / other stated expiry 5 (unknown = not scored)
  commercial use allowed 10 | no ads on free tier 5 | no training 5
The score is the sum of *known* points only. It is never rescaled
to 100 when coverage < 100%: an entry with 80 known points and 20
points of unknown inputs scores 80, with generosity_coverage=0.8
and generosity_score_max=100 (the ceiling if every unknown turned
out favourable). generosity_score_min is the score itself (the
floor if every unknown turned out unfavourable). Unknown card
requirement earns 0 known points and drops coverage; it is not
given partial credit. has_free_tier=false always scores null
(coverage 0), however generous a trial/credit may look.

Freshness (0-100): 100 * 0.5 ** (age_days / 90) from verified_at.
review_due = verified_at + 90 days (the freshness half-life).
"""
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TODAY = date.today()

EXPIRES_POINTS = {"never": 20, "monthly reset": 15, "daily reset": 10}
GENEROSITY_BASIS = "terms_not_quota"


def expires_points(exp, free_tier=""):
    """Expiry points from the stated text, not exact-string only:
    'Monthly reset', 'Credits reset monthly', 'Daily allowance',
    'Never (open source)' must not lose points to 'monthly reset'."""
    if not exp:
        # "usable indefinitely" stated in the quota text is a known
        # never-expiring term even when expires is unstated (Flo).
        ft = str(free_tier or "").lower()
        if "indefinitely" in ft:
            return 20
        # Monthly/daily reset stated in quota text is known expiry
        # even when expires is null (cycle23).
        if any(k in ft for k in ("per month", "/month", "monthly", "each month")):
            return 15
        if any(k in ft for k in ("per day", "/day", "daily", "each day")):
            return 10
        return None
    t = str(exp).strip().lower()
    ft = str(free_tier or "").lower()
    # Finite quota beside a "never" expiry is not permanent generosity.
    # Word-boundary finite: "indefinitely" contains "finite" (Flo).
    if (__import__("re").search(r"\bfinite\b", ft) or
            any(k in ft for k in ("lifetime of the account", "not per month",
            "credits total", "does not renew", "no renewals",
            "one-time credits", "first 12 months"))) and \
            not any(k in ft for k in ("per month", "/month", "daily refresh", "each month")):
        return 0
    # Per-month quota with a never expiry is monthly-reset generosity,
    # not permanent: the quota replenishes monthly, it is not uncapped.
    if ("per month" in ft or "/month" in ft) and \
            t.startswith("never") and "unlimited" not in ft:
        return 15
    # Daily quota with never expiry is daily-reset generosity.
    if ("per day" in ft or "/day" in ft or "daily" in ft) and \
            t.startswith("never") and "unlimited" not in ft:
        return 10
    # A monthly-reset TRIAL key (Cohere) is not a standing tier:
    # small expiry points, never monthly-reset generosity.
    if "trial key" in ft or "free trial" in ft:
        return 5
    if "after" in t and "trial" in t:
        return 10  # permanent only after a trial is not plain never
    if t in EXPIRES_POINTS:
        return EXPIRES_POINTS[t]
    # Finite/shutdown/trial wording is known-bad expiry, never points
    # via substring ("never renews" is not "never expires", "not
    # monthly" is not a monthly reset).
    if "indefinitely" in t or "permanent" in t:
        return 20
    if any(k in t for k in ("does not replenish", "no renew",
            "never renew", "does not renew", "one-time", "one time",
            "shutdown", "shut down", "winding down", "trial",
            "not monthly", "not per month", "first 12 months",
            "first 6 months", "lifetime", "valid for", "valid ",
            "until used", "does not reset", "never resets",
            "no monthly reset", "finite total", "finite totals",
            "closed", "ends ", "until 20")) or \
            __import__("re").search(r"\bfinite\b|\bvalid \d|\b\d+ days\b|\bone year\b", t):
        return 0
    if t.startswith("never") or "does not expire" in t or "never expires" in t:
        return 20
    if "monthly" in t or "each month" in t or "per month" in t or "30-day cycle" in t:
        return 15
    if "weekly" in t or "each week" in t:
        return 12
    if "daily" in t or "each day" in t or "end of day" in t or "24 hours" in t:
        return 10
    return 5


def _generosity_parts(s):
    """(points, weight) per known component; unknown inputs omitted."""
    _ft = f"{s.get('free_tier') or ''} {s.get('expires') or ''}".lower()
    import re as _re
    _finite = bool(_re.search(r"\bfinite\b|no renewals|does not renew|credits total|trial key|free trial", _ft))
    _closed = bool(_re.search(r"\bclosed\b|shut ?down|winding down|discontinued|service (has )?ended", _ft))
    _recurring = bool(_re.search(r"unlimited|per month|/month|monthly|daily|free forever", _ft)) and not _re.search(r"trial key|free trial", _ft)
    # Finite/closed offers are not a standing tier: 0 standing points.
    # A finite component beside a recurring tier (Alai) halves it.
    _standing = 0 if (_closed or (_finite and not _recurring)) else 20 if _finite else 40
    parts = [(_standing, 40)]
    card = s.get("card_required")
    if card is False:
        parts.append((20, 20))
    elif card is True:
        parts.append((0, 20))
    # card unknown: 0 known points, weight unknown -> coverage drops
    exp = s.get("expires")
    pts = expires_points(exp, s.get("free_tier"))
    if pts is not None:
        parts.append((pts, 20))
    for field, pts in (("commercial_use_free", 10), ("ads_free_tier", 5),
                       ("trains_on_data_free", 5)):
        v = s.get(field)
        if v is None:
            continue  # unknown: excluded, coverage drops
        good = v if field == "commercial_use_free" else not v
        parts.append((pts if good else 0, pts))
    return parts


def generosity(s):
    """(known_points, coverage); (None, 0) without a free tier.

    Known points are NOT rescaled to 100 at partial coverage.
    """
    if not s.get("has_free_tier"):
        return None, 0
    parts = _generosity_parts(s)
    known_weight = sum(w for _, w in parts)
    return sum(p for p, _ in parts), round(known_weight / 100, 2)


def generosity_range(s):
    """(score_min, score_max) given the unknowns; (None, None) unscored.

    score_min = known points (all unknowns unfavourable);
    score_max = known points + unknown weight (all favourable).
    At full coverage min == max == score.
    """
    if not s.get("has_free_tier"):
        return None, None
    parts = _generosity_parts(s)
    known_points = sum(p for p, _ in parts)
    unknown_weight = 100 - sum(w for _, w in parts)
    return known_points, known_points + unknown_weight


def freshness(s, today=TODAY):
    verified = date.fromisoformat(s["verified_at"])
    age = max(0, (today - verified).days)
    return round(100 * 0.5 ** (age / 90)), (verified + timedelta(days=90)).isoformat()


def trap_entry(s):
    score, coverage = generosity(s)
    score_min, score_max = generosity_range(s)
    fresh, due = freshness(s)
    return {
        "id": s["id"],
        # Trap fields: null = not stated on an official page we checked.
        "over_limit_behavior": s.get("over_limit_behavior"),
        "commercial_use_free": s.get("commercial_use_free"),
        "auto_sleep_free": s.get("auto_sleep_free"),
        "phone_required": s.get("phone_required"),
        "watermark_free": s.get("watermark_free"),
        "dropped_reason": s.get("dropped_reason"),
        "pros": [s["best_for"]] if s.get("best_for") else None,
        "cons": None,
        "pros_cons_at": s["verified_at"] if s.get("best_for") else None,
        "review_due": due,
        "generosity_score": score,
        "generosity_coverage": coverage,
        "generosity_score_min": score_min,
        "generosity_score_max": score_max,
        # Terms, not quota size; null when unscored (no free tier).
        "generosity_basis": GENEROSITY_BASIS if score is not None else None,
        "freshness_score": fresh,
        "source_url": s["source_url"],
        "verified_at": s["verified_at"],
    }


def main():
    services = json.loads((ROOT / "data/services.json").read_text())
    out = {
        "generated_at": TODAY.isoformat(),
        "methodology": "data/TRAP-FIELDS-METHODOLOGY.md",
        "unknown_rule": "null = not stated on an official page checked; never guessed",
        "generosity_rule": (
            "score = known points only, never rescaled to 100 at "
            "coverage < 100%; generosity_score_max is the ceiling if "
            "every unknown input were favourable; unknown card = 0 "
            "known points; has_free_tier=false scores null; basis is "
            "terms_not_quota (terms of the offer, not quota size)"
        ),
        "services": [trap_entry(s) for s in services],
    }
    path = ROOT / "data/trap-fields.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    known = {k: sum(1 for e in out["services"] if e[k] is not None)
             for k in ("over_limit_behavior", "commercial_use_free",
                       "auto_sleep_free", "phone_required", "watermark_free",
                       "pros", "generosity_score")}
    print(f"trap-fields: {len(out['services'])} services, known={known}")


if __name__ == "__main__":
    main()
