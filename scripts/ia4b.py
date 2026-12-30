#!/usr/bin/env python3
"""IA4 B: jobs, federated CI data, guides, CLI data, crosspost, autopay,
SKU intel, stratified audit 304, review console, healthchecks, evidence
fallback, candidate re-verification. No autopublish; human review gate."""
import hashlib, json, re, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent

def load(p, d=None):
    f = ROOT/p
    return json.loads(f.read_text()) if f.exists() else d

def stratified_audit(services, n=304, seed="freequota-304"):
    """Deterministic stratified sample by category x has_free_tier, proportional."""
    strata = collections.defaultdict(list)
    for s in services: strata[(s.get("category"), bool(s.get("has_free_tier")))].append(s)
    out = []
    for key, items in sorted(strata.items(), key=lambda kv: str(kv[0])):
        take = max(1, round(n * len(items) / len(services))) if services else 0
        ranked = sorted(items, key=lambda s: hashlib.sha256(f"{seed}:{s['id']}".encode()).hexdigest())
        out += [{"id": s["id"], "category": key[0], "has_free_tier": key[1],
                 "source_url": s.get("source_url"), "verified_at": s.get("verified_at"),
                 "check": ["free_tier", "card_required", "expires", "paid_from"]} for s in ranked[:take]]
    # trim/pad deterministically to exactly n
    out = sorted(out, key=lambda x: hashlib.sha256(f"{seed}:final:{x['id']}".encode()).hexdigest())
    if len(out) > n: out = out[:n]
    elif len(out) < n:
        have = {x["id"] for x in out}
        rest = sorted((s for s in services if s["id"] not in have),
                      key=lambda s: hashlib.sha256(f"{seed}:pad:{s['id']}".encode()).hexdigest())
        out += [{"id": s["id"], "category": s.get("category"), "has_free_tier": bool(s.get("has_free_tier")),
                 "source_url": s.get("source_url"), "verified_at": s.get("verified_at"),
                 "check": ["free_tier", "card_required", "expires", "paid_from"]} for s in rest[:n-len(out)]]
    return sorted(out, key=lambda x: x["id"])

def sku_intel(services):
    rows = []
    for s in services:
        txt = s.get("paid_from") or ""
        m = re.search(r"\$\s?(\d+(?:\.\d+)?)", txt)
        rows.append({"id": s["id"], "paid_from": txt or None,
                     "first_price_usd": float(m.group(1)) if m else None,
                     "model": ("pay-as-you-go" if "pay-as-you-go" in txt.lower() else
                               "subscription" if re.search(r"/\s?(mo|month)", txt.lower()) else
                               "unknown" if not txt else "other")})
    known = [r for r in rows if r["first_price_usd"] is not None]
    return {"services": len(rows), "with_price": len(known),
            "models": dict(collections.Counter(r["model"] for r in rows)), "rows": rows}

def autopay_match(pledges, transfers):
    """On-chain auto-pay: exact amount+token+network match only; ambiguous stays manual."""
    out = []
    for p in pledges:
        hits = [t for t in transfers if t.get("amount") == p.get("amount")
                and t.get("token") == p.get("token") and t.get("network") == p.get("network")
                and t.get("to") == p.get("to")]
        out.append({"pledge": p.get("id"), "status": "paid" if len(hits) == 1 else
                    "ambiguous-manual" if len(hits) > 1 else "pending",
                    "tx": hits[0].get("tx") if len(hits) == 1 else None})
    return out

def evidence_fallback(service):
    chain = []
    if service.get("source_url"): chain.append({"level": 1, "kind": "official", "url": service["source_url"]})
    if service.get("benchmark_source_url"): chain.append({"level": 2, "kind": "benchmark-source", "url": service["benchmark_source_url"]})
    if service.get("regions_source_url"): chain.append({"level": 3, "kind": "regions-source", "url": service["regions_source_url"]})
    chain.append({"level": 4, "kind": "archive-save-page-now", "url": None,
                  "note": "only for accepted changes; never invent evidence"})
    chain.append({"level": 5, "kind": "unknown", "url": None, "note": "mark unknown, queue re-verification"})
    return chain

def healthchecks():
    return [{"name": n, "url": u, "expect": e} for n, u, e in [
        ("site", "https://freequota.pages.dev/", 200),
        ("api", "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/health", 200),
        ("api-v1", "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1", 200),
        ("feed", "https://freequota.pages.dev/feed.json", 200),
        ("sitemap", "https://freequota.pages.dev/sitemap.xml", 200)]]

def build():
    services = load("data/services.json", [])
    queue = load("data/review-queue.json", {})
    audit = stratified_audit(services)
    candidates = [{"id": q.get("id") or q.get("service_id"), "class": q.get("class"),
                   "status": "re-verify-before-publish", "autopublish": False}
                  for q in (queue.get("queue", []) + queue.get("mismatch_queue", []))]
    jobs = [{"id": j, "public": True, "autopublish": False} for j in
            ["daily-check", "weekly-report", "review-queue", "healthchecks", "stratified-audit-304"]]
    data = {"jobs": jobs, "audit_304": audit, "audit_count": len(audit),
            "sku_intel": {k: v for k, v in sku_intel(services).items() if k != "rows"},
            "candidates_reverify": candidates, "healthchecks": healthchecks(),
            "evidence_fallback_example": evidence_fallback(services[0]) if services else [],
            "do_queues": {"durable_objects": "not configured in wrangler.toml; D1+cron cover current needs",
                          "queues": "not configured; outbox tables + dispatch cron cover email/webhook",
                          "verdict": "do not add DO/Queues until a job needs ordering/stateful coordination"},
            "federated_ci": {"shards": ["validate", "worker-tests", "app-tests", "seo-tests", "ia4b-tests"],
                             "rule": "each shard independent; publish gate requires all green"}}
    (ROOT/"data/ia4b.json").write_text(json.dumps(data, indent=1))
    # public pages
    for lang, title in [("", "Jobs, audit and health"), ("es/", "Trabajos, auditoría y salud")]:
        d = ROOT/f"site/{lang}jobs"; d.mkdir(parents=True, exist_ok=True)
        rows = "".join(f"<li>{j['id']} — public, no autopublish</li>" for j in jobs)
        hc = "".join(f"<li>{h['name']}: {h['url']} expect {h['expect']}</li>" for h in data["healthchecks"])
        (d/"index.html").write_text(f"<!doctype html><html lang='{'es' if lang else 'en'}'><meta charset=utf-8>"
            f"<title>{title} — FreeQuota</title><h1>{title}</h1><h2>Jobs</h2><ul>{rows}</ul>"
            f"<p>Stratified audit sample: {len(audit)} services (deterministic, by category and free tier).</p>"
            f"<h2>Healthchecks</h2><ul>{hc}</ul><p>Review console data: /data/ia4b.json</p>")
    # review console (static, read-only)
    d = ROOT/"site/review-console"; d.mkdir(parents=True, exist_ok=True)
    items = "".join(f"<li>{c['id']} — {c['class']} — re-verify, no autopublish</li>" for c in candidates[:100])
    (d/"index.html").write_text("<!doctype html><meta charset=utf-8><title>Review console — FreeQuota</title>"
        f"<h1>Review console (read-only)</h1><p>{len(candidates)} candidates awaiting human/agent review.</p><ul>{items}</ul>")
    # crosspost drafts (prepare only)
    (ROOT/"data/crosspost-prepared.md").write_text(
        "# Crosspost prepared (do not publish without channel yes)\n\n"
        "Hashnode/Medium/dev.to drafts reuse weekly verified changes only, AI disclosure, canonical freequota.pages.dev.\n")
    return data

if __name__ == "__main__":
    d = build(); print("audit", d["audit_count"], "candidates", len(d["candidates_reverify"]), "sku", d["sku_intel"])
