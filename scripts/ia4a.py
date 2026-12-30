#!/usr/bin/env python3
"""IA4 A: intra-service contradictions, official badge eligibility,
generosity audit, post-change watch window, CT-style hash chain over
accepted changes, ambiguity/missing-field census.

Read-only over services.json/changes.json: findings are published for
human review, nothing is auto-corrected. Unknown stays unknown.
"""
import hashlib, json, re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
TODAY = date.today()  # real run date; never hardcoded
WATCH_DAYS = 14

def _txt(s):
    return " ".join(str(s.get(k) or "") for k in ("free_tier", "notes", "decision_notes")).lower()

_NEG = re.compile(r"\b(no|not|never|without|n't|does not|do not|isn't|aren't)\b[^.;]{0,40}$")

def _find(pattern, t, exclude=None):
    """First match not negated in the preceding clause fragment.
    'no credit card required' must not read as 'card required'.
    exclude: regex over the surrounding clause for context that makes
    the match about something else (a paid-plan trial, a former free
    plan, the API when the free tier is the app, ...)."""
    for m in re.finditer(pattern, t):
        if _NEG.search(t[max(0, m.start() - 60):m.start()]):
            continue
        if exclude:
            a = max(t.rfind(";", 0, m.start()), t.rfind(".", 0, m.start())) + 1
            ends = [j for j in (t.find(";", m.end()), t.find(".", m.end())) if j >= 0]
            clause = t[a:min(ends) if ends else len(t)]
            if re.search(exclude, clause):
                continue
        return m
    return None

def _frag(t, m):
    """Evidence fragment centred on the match, not the text head."""
    if m is None: return t[:160]
    a, b = max(0, m.start() - 60), min(len(t), m.end() + 60)
    return ("…" if a else "") + t[a:b] + ("…" if b < len(t) else "")

def contradictions(s):
    out, t = [], _txt(s)
    def add(rule, sev, ev): out.append({"id": s["id"], "rule": rule, "severity": sev, "evidence": ev[:200]})
    m = _find(r"(card|payment method) (is )?required|requires? a (card|payment)", t,
              exclude=r"trial|uncertain|conflict|build billing|recurring \$|mcp route|card on file")
    if s.get("card_required") is False and m:
        add("card-false-but-text-requires", "high", _frag(t, m))
    m = _find(r"no card (required|needed)|without a card|card-free signup|no credit card", t,
              exclude=r"trial|one-time|lower limits|if usage exceeds")
    if s.get("card_required") is True and m:
        add("card-true-but-text-no-card", "high", _frag(t, m))
    m = _find(r"trial only|no (recurring )?free (plan|tier)|one-time (credit|grant) only", t,
              exclude=r"for the api|api itself|consumer app|cloud has|models? (such as|have)|quarterly|on (the )?(paid|pro|business)")
    if s.get("has_free_tier") and m:
        add("free-but-trial-only-text", "high", _frag(t, m))
    m = _find(r"free forever|free plan[: ]|\$0 ?/ ?(mo|month) free", t,
              exclude=r"former|removed|sunset|retired|no longer|0 monthly credits|one-time|does not renew|uncertain|older pages|was |ended|closed|concurrent|\d+-day|no permanent|reclassified")
    if not s.get("has_free_tier") and m:
        add("no-free-but-free-plan-text", "medium", _frag(t, m))
    m = _find(r"\b\d+[- ]day trial\b|trial expires", t,
              exclude=r"paid|pro|business|plus|quarterly|annual|separate|also offered|also get|new accounts|start with|some plans|of paid|outliner|snippet|free plan itself")
    if s.get("expires") == "never" and m:
        add("never-but-trial-text", "medium", _frag(t, m))
    if s.get("benchmark") and not s.get("benchmark_source_url"):
        add("benchmark-without-source", "medium", str(s["benchmark"]))
    if s.get("regions") and not s.get("regions_source_url"):
        add("regions-without-source", "low", str(s["regions"]))
    exp = str(s.get("expires") or "")
    if re.fullmatch(r"20\d\d-\d\d-\d\d", exp) and date.fromisoformat(exp) < TODAY and s.get("has_free_tier"):
        add("expired-but-free", "high", exp)
    try:
        if date.fromisoformat(str(s["verified_at"])) > TODAY:
            add("verified-in-future", "high", str(s["verified_at"]))
    except Exception:
        add("verified-at-unparseable", "high", str(s.get("verified_at")))
    return out

def domain(u):
    h = (urlparse(u or "").hostname or "").lower()
    return h[4:] if h.startswith("www.") else h

def badge_eligible(s):
    """Official badge = FreeQuota verified against official-domain source
    within 90d. Distinct from provider-confirmed seal (claim-based)."""
    try: age = (TODAY - date.fromisoformat(str(s["verified_at"]))).days
    except Exception: return False
    return age <= 90 and bool(s.get("source_url")) and domain(s["source_url"]) == domain(s.get("url"))

def generosity_audit(services):
    import sys; sys.path.insert(0, str(ROOT / "scripts"))
    from trap_fields import generosity
    scores = [(s["id"],) + generosity(s) for s in services if s.get("has_free_tier")]
    vals = sorted(v for _, v, _ in scores if v is not None)
    cov = [c for _, _, c in scores]
    return {"n": len(vals), "min": vals[0], "median": vals[len(vals)//2], "max": vals[-1],
            "coverage_lt_0.8": sum(1 for c in cov if c < 0.8),
            "card_unknown_gets_5_of_20": sum(1 for s in services if s.get("has_free_tier") and s.get("card_required") is None),
            "note": "unknown card = 5/20 (between no-card 20 and card 0); coverage printed beside every score, never sold, not a ranking input for payment"}

def watch_window(changes):
    out = []
    for c in changes:
        try: d = date.fromisoformat(str(c["date"]))
        except Exception: continue
        if 0 <= (TODAY - d).days <= WATCH_DAYS:
            out.append({"service_id": c.get("service_id"), "changed": str(d),
                        "recheck_due": str(d + timedelta(days=WATCH_DAYS)),
                        "reason": "post-change window: limits often move again within 2 weeks; re-verify before trusting"})
    return out

def ct_chain(changes):
    """Certificate-Transparency-style append-only hash chain over accepted
    changes: tampering with any past entry breaks every later hash."""
    prev, entries = "0" * 64, []
    for c in sorted(changes, key=lambda x: (str(x.get("date")), str(x.get("service_id")))):
        canon = json.dumps(c, sort_keys=True, ensure_ascii=False)
        h = hashlib.sha256((prev + canon).encode()).hexdigest()
        entries.append({"date": c.get("date"), "service_id": c.get("service_id"), "prev": prev, "hash": h})
        prev = h
    return {"schema": "freequota.ct-log/v1", "entries": entries, "head": prev,
            "verify": "recompute sha256(prev + canonical_json(change)) in date order; head must match"}

def ambiguity(services):
    fields = ["card_required", "expires", "benchmark", "regions", "commercial_use_free",
              "ads_free_tier", "trains_on_data_free", "context_window", "free_models"]
    missing = {f: sum(1 for s in services if s.get(f) in (None, "", "unknown")) for f in fields}
    terms = ["unlimited", "unpublished", "varies", "fair use", "subject to", "limited"]
    amb = {t: sum(1 for s in services if t in _txt(s)) for t in terms}
    return {"missing_or_unknown": missing, "ambiguous_terms_in_quota_text": amb,
            "rule": "missing = not stated on official page, never inferred; ambiguous term keeps exact quote + source"}

def build():
    services = json.loads((ROOT / "data/services.json").read_text())
    changes = json.loads((ROOT / "data/changes.json").read_text())
    contra = [c for s in services for c in contradictions(s)]
    inputs_hash = hashlib.sha256(
        (ROOT / "data/services.json").read_bytes()
        + (ROOT / "data/changes.json").read_bytes()).hexdigest()
    return {"generated": str(TODAY), "inputs_sha256": inputs_hash,
            "services": len(services),
            "contradictions": contra,
            "contradiction_counts": dict(Counter(c["rule"] for c in contra)),
            "official_badge": {"eligible": sum(1 for s in services if badge_eligible(s)),
                               "criteria": "verified <=90d against source on same domain as service URL; provider-confirmed seal is separate and claim-based; neither is sold"},
            "generosity_audit": generosity_audit(services),
            "post_change_watch": watch_window(changes),
            "ct_log": ct_chain(changes),
            "ambiguity": ambiguity(services),
            "vantages": {"status": "prepared, not live", "plan": "fetch official page from >=2 regions (CF colo + second vantage) before accepting region/card claims; record vantage+date per evidence; disagreement = publish conflict, never pick silently"}}

if __name__ == "__main__":
    r = build()
    (ROOT / "data/ia4a.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    print("contradictions", len(r["contradictions"]), r["contradiction_counts"])
    print("badge eligible", r["official_badge"]["eligible"], "watch", len(r["post_change_watch"]), "ct head", r["ct_log"]["head"][:12])
