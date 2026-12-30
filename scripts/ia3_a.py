#!/usr/bin/env python3
"""IA3 A: positioning, 6-block service view, need comparator, knowledge state,
entity/offer versions, public/private plane, signed manifest, corrections,
dependencies, cohorts, impact, complexity, category gate, SEO intent,
Parquet (pyarrow when available), metrics. Derived only; never guesses."""
import collections, hashlib, html, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from seo_head import seo_head
from export_dataset import offer_type as _offer, service_status as _status
def real_free(s):
    return _offer(s) == "recurring_free" and _status(s) == "open"
ROOT = Path(__file__).resolve().parent.parent
def load(p, d=None):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else d
def yn(v):
    return "Yes" if v is True else "No" if v is False else "Unknown"
def esc(x): return html.escape(str(x if x is not None else "not stated"))
def expiry_kind(s):
    e = (s.get("expires") or "").lower()
    if not s.get("has_free_tier"): return "no-free-tier"
    if e.startswith("never") and not re.search(r"reset|bonus|monthly", e):
        return "never-expires"
    if "trial" in e: return "trial"
    if "reset" in e or "allowance" in e: return "recurring-reset"
    if re.search(r"\d{4}-\d{2}-\d{2}", e): return "dated-expiry"
    if e: return "other-stated"
    return "not-stated"
def knowledge(s):
    known = sum(s.get(k) is not None for k in
                ("card_required","trains_on_data_free","ads_free_tier","is_free_model_benchmarked"))
    if s.get("card_required") is None: return "card-unknown"
    return "well-known" if known >= 3 else "partially-known"
def complexity(s):
    score = sum(bool(s.get(k)) for k in ("free_models","paid_models","benchmark","regions","decision_notes","context_window"))
    return {"score": score, "level": "high" if score>=5 else "medium" if score>=3 else "low"}
def offer_version(s, changes_by_id):
    canon = json.dumps({k: s.get(k) for k in ("free_tier","card_required","expires","paid_from","has_free_tier")},
                       sort_keys=True, ensure_ascii=False)
    return {"entity_id": s["id"], "offer_hash": hashlib.sha256(canon.encode()).hexdigest()[:16],
            "verified_at": s.get("verified_at"), "accepted_changes": len(changes_by_id.get(s["id"], []))}
def build():
    services = load("data/services.json", [])
    changes = load("data/changes.json", [])
    by_id = collections.defaultdict(list)
    for c in changes: by_id[c.get("service_id")].append(c)
    cats = collections.Counter(s["category"] for s in services)
    access = collections.Counter(s.get("access_type") or "not-stated" for s in services)
    expiries = collections.Counter(expiry_kind(s) for s in services)
    know = collections.Counter(knowledge(s) for s in services)
    cohorts = collections.Counter((s.get("verified_at") or "unknown")[:7] for s in services)
    deps = collections.Counter()
    for s in services:
        for u in s.get("use_cases") or []: deps[f'{s["category"]} -> {u}'] += 1
    corrections = [c for c in changes if c.get("type") == "correction"]
    impact = collections.Counter()
    for c in changes:
        t = c.get("summary","").lower()
        impact["closure" if "clos" in t or "shut" in t else "card" if "card" in t else
               "price" if "price" in t or "$" in t else "quota" if "limit" in t or "quota" in t else "other"] += 1
    gate = {c: {"services": n, "free": sum(1 for s in services if s["category"]==c and real_free(s)),
                "indexable": n >= 5, "reason": ">=5 services" if n>=5 else "thin category: noindex until 5 verified services"}
            for c, n in sorted(cats.items())}
    intents = []
    for slug, label, pred in [
        ("llm-api-no-card", "Free LLM APIs without a card", lambda s: s["category"]=="llm-api" and real_free(s) and s.get("card_required") is False),
        ("ai-coding-free", "Free AI coding tools", lambda s: s["category"]=="ai-coding" and real_free(s)),
        ("hosting-free", "Free hosting tiers", lambda s: "host" in s["category"] and real_free(s)),
        ("image-free", "Free image generation", lambda s: "image" in s["category"] and real_free(s)),
        ("never-expires", "Free tiers that never expire", lambda s: expiry_kind(s)=="never-expires")]:
        intents.append({"slug": slug, "intent": label, "verified_matches": sum(1 for s in services if pred(s)),
                        "url": f"/search/{slug}/", "unknown_never_counted_as_match": True})
    data = {
      "generated_at": __import__("datetime").date.today().isoformat(),
      "positioning": "Verified free tiers, not a directory of claims: every quota, card rule and expiry is checked against the official page, dated, and unknown stays unknown.",
      "metrics": {"services": len(services), "free": sum(1 for s in services if real_free(s)),
                  "finite_open": sum(1 for s in services if _offer(s)=="finite_free" and _status(s)=="open"),
                  "card_unknown": sum(1 for s in services if s.get("card_required") is None),
                  "categories": len(cats), "accepted_changes": len(changes), "corrections": len(corrections)},
      "access_modes": dict(access), "expirations_separate": dict(expiries),
      "knowledge_state": dict(know), "cohorts_verified_month": dict(sorted(cohorts.items())),
      "dependencies_top": deps.most_common(30), "impact_of_changes": dict(impact),
      "complexity": dict(collections.Counter(complexity(s)["level"] for s in services)),
      "category_gate": gate, "seo_intent": intents,
      "entity_offer_versions": [offer_version(s, by_id) for s in services],
      "corrections": corrections,
      "public_private_plane": {"public": ["dataset CC BY 4.0 (code MIT)","accepted history","API/MCP read","unsigned hash manifest (signed: false)"],
        "private_never_published": ["review queues","unverified signals","secrets","raw analytics","emails"]},
    }
    import datetime
    manifest = {"files": {}, "algorithm": "sha256", "signed": False,
                "note": "Legacy unsigned hash manifest over the SERVED bytes; no cryptographic signature exists. Prefer /data/manifest.json.",
                "generated_at": datetime.date.today().isoformat(), "manifest_hash_recipe": "sha256(json.dumps(files, sort_keys=True).encode()) with default separators"}
    for rel, served in (("/data/services.json","site/data/services.json"),
                        ("/data/changes.json","site/data/changes.json")):
        manifest["files"][rel] = hashlib.sha256((ROOT/served).read_bytes()).hexdigest()
    manifest["manifest_hash"] = hashlib.sha256(json.dumps(manifest["files"],sort_keys=True).encode()).hexdigest()
    data["signed_manifest"] = manifest
    for rel in ("data/ia3a.json","site/data/ia3a.json"):
        p = ROOT/rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    (ROOT/"site/data/signed-manifest.json").write_text(json.dumps(manifest, indent=1))
    # Parquet when pyarrow exists (CI installs it); honest status otherwise.
    status = "parquet served at /data/services.parquet (written by CI with pyarrow)"
    try:
        import pyarrow as pa, pyarrow.parquet as pq
        cols = ["id","name","category","has_free_tier","card_required","expires","access_type","verified_at","source_url"]
        pq.write_table(pa.table({c: [s.get(c) for s in services] for c in cols}), ROOT/"site/data/services.parquet")
        status = "written site/data/services.parquet"
    except ImportError:
        pass
    data["parquet"] = status
    for rel in ("data/ia3a.json","site/data/ia3a.json"):
        (ROOT/rel).write_text(json.dumps(data, indent=1, ensure_ascii=False))
    # Pages: positioning/need + 6 blocks injected into service pages (idempotent)
    def page(title, body, path, description):
        return (f"<!doctype html><html lang=en><head><meta charset=utf-8>"
          f"<meta name=viewport content='width=device-width,initial-scale=1'><title>{esc(title)} — FreeQuota</title>"
          + seo_head(title, description, path, lang="en")
          + f"<link rel=stylesheet href=/styles.css?v=34></head><body><main class=wrap><h1>{esc(title)}</h1>{body}"
          f"<p><a href=/>FreeQuota home</a> · <a href=/services/>All services</a> · <a href=/best/>Categories</a></p></main></body></html>")
    d = ROOT/"site/positioning"; d.mkdir(parents=True, exist_ok=True)
    (d/"index.html").write_text(page("What FreeQuota is",
      f"<p>{esc(data['positioning'])}</p><p>{data['metrics']['services']} services, {data['metrics']['free']} with a real (recurring, open) free tier (+{data['metrics']['finite_open']} finite), "
      f"{data['metrics']['card_unknown']} where the card rule is honestly not stated. Payment never buys ranking.</p>"
      "<p>Start from the <a href=/best/>best-of lists by task</a>, the <a href=/guides/>guides</a> "
      "or the <a href=/methodology/>methodology</a>; every claim links its official source.</p>",
      "/positioning/",
      f"Verified free tiers, not a directory of claims: {data['metrics']['services']} services checked against official pages, dated, unknown stays unknown. Payment never buys ranking."))
    d = ROOT/"site/need"; d.mkdir(parents=True, exist_ok=True)
    need_cats = [("llm-api", "LLM API"), ("ai-coding", "AI coding"),
                 ("image", "Image generation"), ("hosting", "Hosting"),
                 ("database", "Database"), ("ai-app", "AI apps")]
    # Real free only (cycle25): finite/trial/winding never inflate
    # /need/ counts (LLM API was 19 has_free vs 15 real).
    need_counts = {c: sum(1 for s in services
                           if s["category"] == c and real_free(s))
                   for c, _ in need_cats}
    options = "".join(
        f'<option value="{c}">{label} ({need_counts[c]} verified free)</option>'
        for c, label in need_cats)
    static_links = " · ".join(
        f'<a href="/free/{c}/">{label}: {need_counts[c]} verified free</a>'
        for c, label in need_cats)
    (d/"index.html").write_text(page("Compare by need",
      "<p>Pick a need; only verified fields filter, unknown never counts as a match. "
      "Counts are services with a recurring free tier in that exact category.</p>"
      "<noscript><p><strong>Without JavaScript</strong> this comparator cannot filter, "
      f"but the same verified lists are static: {static_links}. "
      "Or browse <a href=/best/>best-of lists</a> and <a href=/services/>all services</a>.</p></noscript>"
      f"<label>Need <select id=n>{options}</select></label> "
      "<label><input type=checkbox id=nc> No card (confirmed)</label><p id=total role=status></p><ul id=r></ul>"
      "<script>fetch('/data/services-lite.json').then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json()}).then(all=>{const s=all.services||all;"
      "const run=()=>{const n=document.getElementById('n').value,nc=document.getElementById('nc').checked;"
      "const m=s.filter(x=>x.offer_type==='recurring_free'&&(!x.service_status||x.service_status==='open')&&x.category===n&&(!nc||x.card_required===false));"
      "document.getElementById('total').textContent=m.length+' verified match(es) in total, showing '+Math.min(30,m.length)+'. Unknown card never counts as no-card.';"
      "const ul=document.getElementById('r');ul.textContent='';"
      "if(!m.length){const li=document.createElement('li');li.textContent='No verified match.';ul.appendChild(li);}"
      "m.slice(0,30).forEach(x=>{const li=document.createElement('li');const a=document.createElement('a');"
      "a.href='/services/'+x.id+'/';a.textContent=x.name;li.appendChild(a);"
      "li.appendChild(document.createTextNode(' — '+(x.free_tier||'')+' · verified '+(x.verified_at||'')));ul.appendChild(li);})};"
      "document.getElementById('n').onchange=run;document.getElementById('nc').onchange=run;run()}).catch(()=>{document.getElementById('total').textContent='Could not load the dataset. The static verified lists above still work; check your connection and reload.'})</script>",
      "/need/",
      "Compare verified free tiers by need: LLM API, AI coding, image, hosting, database. Only verified fields filter; unknown card never counts as no-card."))
    for s in services:
        p = ROOT/"site/services"/s["id"]/"index.html"
        if not p.exists(): continue
        t = p.read_text()
        blocks = ("<!--ia3a--><section aria-label='Six blocks'><h2>At a glance</h2><ol>"
          f"<li><strong>Quota:</strong> {esc(s.get('free_tier'))}</li>"
          f"<li><strong>Access:</strong> {esc(s.get('access_type'))}; card required: {yn(s.get('card_required'))}</li>"
          f"<li><strong>Expiry:</strong> {esc(expiry_kind(s))} ({esc(s.get('expires'))})</li>"
          f"<li><strong>Quality:</strong> {esc(s.get('quality_tier'))}; free model benchmarked: {esc(s.get('is_free_model_benchmarked'))}</li>"
          f"<li><strong>Trade-offs:</strong> trains on your data: {yn(s.get('trains_on_data_free'))}; ads on free tier: {yn(s.get('ads_free_tier'))}</li>"
          f"<li><strong>Evidence:</strong> verified {esc(s.get('verified_at'))} · knowledge {esc(knowledge(s))} · "
          f"complexity {esc(complexity(s)['level'])} · <a href='{esc(s.get('source_url'))}'>official source</a></li>"
          "</ol></section><!--/ia3a-->")
        t = re.sub(r"<!--ia3a-->.*?<!--/ia3a-->", blocks, t, flags=re.S) if "<!--ia3a-->" in t else t.replace("</main>", blocks+"</main>", 1) if "</main>" in t else t+blocks
        p.write_text(t)
    home = ROOT/"site/index.html"
    if home.exists():
        h = home.read_text()
        line = "<!--ia3a-pos--><p class=sub>Verified free tiers, not claims: quota, card rule and expiry checked on the official page, dated, unknown stays unknown. <a href=/positioning/>What FreeQuota is</a> · <a href=/need/>Compare by need</a></p><!--/ia3a-pos-->"
        h = re.sub(r"<!--ia3a-pos-->.*?<!--/ia3a-pos-->", line, h, flags=re.S) if "<!--ia3a-pos-->" in h else h.replace("<h1>📡 FreeQuota</h1>", "<h1>📡 FreeQuota</h1>"+line, 1)
        home.write_text(h)
    print(json.dumps({"metrics": data["metrics"], "parquet": status, "manifest": manifest["manifest_hash"][:16]}))
    return data
if __name__ == "__main__":
    build()
