#!/usr/bin/env python3
"""Tests del observatorio en sombra. Sin red. Ejecutable directo o pytest."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from compare import can_ai_dismiss, classify, diff_fields, validate_ai_verdict
from extract import extract_capture, fields_from_text, verify_citation
from golden import mutate_zone
from schema import UNKNOWN, parse_card_required, parse_limits, parse_money
from signals import best_signal, github_releases_atom, parse_sitemap, validate_proposal

HTML = """<html><head><title>Acme Pricing</title>
<link rel="alternate" type="application/rss+xml" href="/feed.xml">
<script type="application/ld+json">{"@type":"Product","name":"Acme",
"offers":{"@type":"Offer","price":"20","priceCurrency":"USD"}}</script>
</head><body><nav>Home Blog</nav>
<section><h2>Pricing</h2><div>Free</div><p>Free plan forever</p>
<p>1,000 credits per month</p><p>No credit card required</p>
<div>Pro</div><p>$20 per month</p><p>14-day free trial</p></section>
<footer>Copyright</footer></body></html>"""


def test_card_unknown_when_silent():
    assert parse_card_required("Great product, start today") == UNKNOWN
    assert parse_card_required("No credit card required") is False
    assert parse_card_required("Credit card required") is True


def test_money_and_limits_normalised():
    assert parse_money("$1,000/month")["amount"] == 1000
    assert parse_money("€9,99 per month")["amount"] == 9.99
    limits = parse_limits("1,000 credits per month and 5 GB storage")
    assert ("credit", 1000, "month") in [
        (l["metric"], l["value"], l["period"]) for l in limits]


def test_extract_zone_fields_citations():
    cap = extract_capture(HTML, "https://acme.example/pricing")
    assert cap["fields"]["free_plan_exists"] is True
    assert cap["fields"]["card_required"] is False
    assert cap["fields"]["trial_days"] == 14
    assert cap["fields"]["paid_from"]["amount"] == 20
    assert cap["rss"] == ["https://acme.example/feed.xml"]
    assert cap["offers"] and cap["offers"][0]["amount"] == 20
    for cites in cap["fields"]["evidence"].values():
        for cite in cites:
            assert verify_citation(cite["quote"], cap["zone_text"])


def test_diff_fields_known_only():
    old = {"free_plan_exists": True, "paid_from": UNKNOWN,
           "card_required": UNKNOWN, "trial_days": UNKNOWN, "limits": []}
    new = {"free_plan_exists": False, "paid_from": UNKNOWN,
           "card_required": True, "trial_days": UNKNOWN, "limits": []}
    diffs = diff_fields(old, new)
    # free True->False y card unknown->True (señal de riesgo explícita)
    assert [d["field"] for d in diffs] == ["free_plan_exists",
                                           "card_required"]


def test_ai_veto_price_limit():
    high = {"class": "high", "field_diffs": [{"field": "paid_from"}],
            "published_diffs": []}
    assert can_ai_dismiss(high) is False
    ok, _ = validate_ai_verdict(
        {"verdict": "noise", "quote": "x"}, "x", high)
    assert ok is False
    medium = {"class": "medium", "field_diffs": [], "published_diffs": []}
    assert can_ai_dismiss(medium) is True
    ok, _ = validate_ai_verdict(
        {"verdict": "noise", "quote": "not in source"}, "zone text", medium)
    assert ok is False
    ok, _ = validate_ai_verdict(
        {"verdict": "noise", "quote": "zone"}, "zone text", medium)
    assert ok is True


def test_classify_wording_only_not_high():
    zone = "Free\nFree plan forever\n1,000 credits per month\nPro\n$20 per month"
    old = fields_from_text(zone)
    old["text_hash"] = "a"
    mutated = mutate_zone(zone, "wording_only")
    new = fields_from_text(mutated)
    new["text_hash"] = "b"
    assert classify(old, new)["class"] in ("medium", "low", "unchanged")


def test_mutations_detected():
    zone = "Free\nFree plan forever\n1,000 credits per month\nPro\n$20 per month"
    old = fields_from_text(zone)
    old["text_hash"] = "a"
    for kind in ("price_up", "quota_down", "card_added", "free_removed"):
        mutated = mutate_zone(zone, kind)
        assert mutated and mutated != zone, kind
        new = fields_from_text(mutated)
        new["text_hash"] = "b"
        assert classify(old, new)["class"] == "high", kind


def test_signals_and_proposals():
    assert github_releases_atom("https://github.com/acme/tool") == \
        "https://github.com/acme/tool/releases.atom"
    service = {"id": "acme", "source_url": "https://acme.example/pricing",
               "check_url": "https://github.com/acme/tool"}
    signals = best_signal(service, {"zone_chars": 100, "methods": []})
    assert signals[0]["kind"] == "github_releases"
    assert signals[-1]["kind"] == "people_proposals"
    errors = validate_proposal(
        {"service_id": "acme", "field": "paid_from",
         "proposed_value": 25, "source_url": "https://acme.example/pricing",
         "quote": "$25 per month"}, {"acme"})
    assert errors == []
    assert validate_proposal({"service_id": "nope"}, {"acme"})


def test_sitemap_only_prioritises():
    xml = """<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url><loc>https://a.example/pricing</loc>
    <lastmod>2026-12-01</lastmod></url>
    <url><loc>https://a.example/blog/x</loc>
    <lastmod>2026-12-28</lastmod></url></urlset>"""
    entries = parse_sitemap(xml)
    assert entries == [{"loc": "https://a.example/pricing",
                        "lastmod": "2026-12-01"}]


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL {name}: {e}")
    raise SystemExit(1 if failures else 0)
