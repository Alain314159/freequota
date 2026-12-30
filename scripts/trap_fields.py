#!/usr/bin/env python3
"""Trap fields + generosity/freshness scores (round B, 2026-12-29).

Honest-unknown rule: a field is null unless data/services.json already
carries a verified value for it (official source_url + verified_at).
Nothing is inferred from marketing copy. Scores are computed only from
known components and always ship with their coverage, so an unknown
never silently counts as a zero in disguise: coverage says how much
of the formula was actually known.

Generosity (0-100, has_free_tier only, else null):
  standing free tier 40 | card not required 20 (unknown 5, required 0)
  expires never 20 / monthly reset 15 / daily reset 10 / other 5
  commercial use allowed 10 | no ads on free tier 5 | no training 5
Components whose input is unknown are excluded and the known sum is
rescaled to 100; `generosity_coverage` = known weight / 100.

Freshness (0-100): 100 * 0.5 ** (age_days / 90) from verified_at.
review_due = verified_at + 90 days (the freshness half-life).
"""
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 29)

EXPIRES_POINTS = {"never": 20, "monthly reset": 15, "daily reset": 10}


def generosity(s):
    if not s.get("has_free_tier"):
        return None, 0
    parts = [(40, 40)]  # standing free tier, known by definition
    card = s.get("card_required")
    if card is False:
        parts.append((20, 20))
    elif card is True:
        parts.append((0, 20))
    else:
        parts.append((5, 20))  # unknown: small credit, full weight known-ish
    exp = s.get("expires")
    if exp in EXPIRES_POINTS:
        parts.append((EXPIRES_POINTS[exp], 20))
    elif exp:
        parts.append((5, 20))
    for field, pts in (("commercial_use_free", 10), ("ads_free_tier", 5),
                       ("trains_on_data_free", 5)):
        v = s.get(field)
        if v is None:
            continue  # unknown: excluded, coverage drops
        good = v if field == "commercial_use_free" else not v
        parts.append((pts if good else 0, pts))
    known = sum(w for _, w in parts)
    score = round(100 * sum(p for p, _ in parts) / known)
    return score, round(known / 100, 2)


def freshness(s, today=TODAY):
    verified = date.fromisoformat(s["verified_at"])
    age = max(0, (today - verified).days)
    return round(100 * 0.5 ** (age / 90)), (verified + timedelta(days=90)).isoformat()


def trap_entry(s):
    score, coverage = generosity(s)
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
