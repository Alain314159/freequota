"""Publish Gate: complete pre-publish checks, no autopublish authority.

Includes the count-discrepancy gate: every public surface that states
dataset counts (transparency EN/ES, transparency report EN/ES, README,
manifest, schema, lite/full site JSON, static API index) must agree
with data/services.json computed at gate time. A stale surface fails
the gate instead of publishing a wrong number.
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]

def load(p, d):
    try:
        return json.loads((ROOT / p).read_text())
    except Exception:
        return d

def text(p):
    try:
        return (ROOT / p).read_text(errors="ignore")
    except Exception:
        return ""

def count_surfaces(services):
    """[(surface, stated_total, stated_free)] parsed from public files;
    None when a surface does not state the number (that also fails)."""
    out = []
    def grab(surface, pattern, body):
        m = re.search(pattern, body)
        out.append((surface,
                    int(m.group(1)) if m else None,
                    int(m.group(2)) if m and m.lastindex >= 2 else None))
    grab("transparency",
         r"Dataset: (\d+) services, (\d+) with a real free tier",
         text("site/transparency/index.html"))
    grab("transparency-es",
         r"Datos: (\d+) servicios, (\d+) con nivel gratuito",
         text("site/es/transparency/index.html"))
    grab("transparency-report",
         r"· (\d+) services · (\d+) with a recurring free tier",
         text("site/transparency-report/index.html"))
    grab("transparency-report-es",
         r"· (\d+) servicios · (\d+) con nivel gratuito recurrente",
         text("site/es/transparency-report/index.html"))
    grab("readme", r"(\d+) services: (\d+) with a real free tier",
         text("README.md"))
    grab("schema", r"(\d+) services \((\d+) with a real free tier",
         text("site/data/schema.md"))
    manifest = load("site/data/manifest.json", {})
    out.append(("manifest", manifest.get("services"),
                manifest.get("with_real_free_tier")))
    api = load("site/api/index.json", {})
    out.append(("api-index", api.get("services"), api.get("with_real_free_tier", api.get("with_free_tier"))))
    for surface, rel in (("site-json", "site/data/services.json"),
                         ("lite-json", "site/data/services-lite.json")):
        rows = load(rel, [])
        out.append((surface, len(rows) if isinstance(rows, list) else None,
                    sum(1 for s in rows if s.get("offer_type") == "recurring_free" and s.get("service_status") in ("open", None))
                    if isinstance(rows, list) else None))
    return out

def gate():
    checks = []
    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
    services = load("data/services.json", [])
    changes = load("data/changes.json", [])
    queue = load("data/review-queue.json", {})
    add("dataset_nonempty", len(services) >= 100, f"{len(services)} services")
    add("official_source_all",
        all(s.get("source_url") and s.get("verified_at") for s in services),
        "source+verified_at")
    add("card_unknown_honest",
        all(s.get("card_required") in (True, False, None) for s in services),
        "true/false/null only")
    add("changes_evidence",
        all(c.get("source_url") for c in changes if c.get("type") != "flagged"),
        f"{len(changes)} changes")
    add("queue_no_autopublish",
        queue.get("autopublish") in (False, None)
        and all(x.get("autopublish") in (False, None)
                for x in queue.get("queue", [])),
        "human review")
    add("veto_marked", all("veto" in x for x in queue.get("queue", [])),
        "price/limit/card/closure veto")
    for p in ["site/index.html", "site/privacy/index.html",
              "site/es/privacy/index.html", "site/sitemap.xml", "site/llms.txt"]:
        add("exists:" + p, (ROOT / p).exists(), p)
    txt = text("site/sponsor/index.html")
    add("sponsor_no_ranking_sale",
        "never" in txt.lower() and "rank" in txt.lower(), "never-sell list")
    # Count-discrepancy gate over every count-stating surface.
    total = len(services)
    sys.path.insert(0, str(ROOT / "scripts"))
    from export_dataset import offer_type as _offer, service_status as _status
    free = sum(1 for s in services if _offer(s) == "recurring_free" and _status(s) == "open")
    bad = [f"{name}={t}/{f}" for name, t, f in count_surfaces(services)
           if t != total or f != free]
    add("counts_agree_all_surfaces", not bad,
        f"dataset {total}/{free}; " + ("all surfaces agree" if not bad
                                        else "disagree: " + ", ".join(bad)))
    # --- Cycle25 surface coverage: sitemap / hreflang / assets ---
    # Every indexable page is in a sitemap segment; every sitemap URL
    # exists and is indexable; every indexable page declares a
    # self-referencing hreflang + x-default; asset URLs are versioned.
    site = ROOT / "site"
    sitemap_urls = set()
    for sm in site.glob("sitemap-*.xml"):
        sitemap_urls.update(
            u.replace("https://freequota.pages.dev", "")
            for u in re.findall(r"<loc>([^<]+)</loc>", sm.read_text()))
    orphans, bad_hreflang, sitemap_bad = [], [], []
    for f in site.rglob("index.html"):
        rel = f.parent.relative_to(site)
        path = "/" if str(rel) == "." else f"/{rel}/"
        head = f.read_text(errors="ignore").split("</head>")[0]
        if "noindex" in head:
            if path in sitemap_urls:
                sitemap_bad.append(path + " (noindex in sitemap)")
            continue
        if path not in sitemap_urls:
            orphans.append(path)
        lang = "es" if path.startswith("/es/") else "en"
        if f'hreflang="{lang}" href="https://freequota.pages.dev{path}"' not in head \
                or 'hreflang="x-default"' not in head:
            bad_hreflang.append(path)
    for path in sorted(sitemap_urls):
        rel = path.strip("/")
        f = (site / rel if rel.endswith(".html")
             else site / rel / "index.html" if rel
             else site / "index.html")
        if not f.exists():
            sitemap_bad.append(path + " (missing file)")
    add("sitemap_covers_indexable", not orphans,
        f"{len(sitemap_urls)} sitemap urls; orphans: "
        + (", ".join(sorted(orphans)[:10]) or "none"))
    add("sitemap_urls_valid", not sitemap_bad,
        ", ".join(sitemap_bad[:10]) or "all exist and indexable")
    add("hreflang_self_xdefault", not bad_hreflang,
        f"{len(bad_hreflang)} pages missing self hreflang/x-default"
        + (": " + ", ".join(sorted(bad_hreflang)[:10]) if bad_hreflang else ""))
    headers = text("site/_headers")
    add("assets_versioned_and_cached",
        all(f"/{a}" in headers for a in
            ("app.js", "styles.css", "analytics.js", "search-core.js",
             "retention.js", "widget.js"))
        and "?v=" in text("site/index.html")
        and "?v=" in text("site/services/groq/index.html")
        if (site / "services/groq/index.html").exists() else False,
        "_headers covers all JS/CSS assets; HTML refs carry ?v=")
    # /need/ + /free/* counts are real-free (recurring+open), never
    # has_free_tier (cycle25: LLM API 19 has_free vs 15 real).
    from collections import Counter as _Counter
    real_by_cat = _Counter(s["category"] for s in services
                           if _offer(s) == "recurring_free"
                           and _status(s) == "open")
    need_bad = []
    need_html = text("site/need/index.html")
    for cat, label in (("llm-api", "LLM API"), ("ai-coding", "AI coding"),
                       ("image", "Image generation"),
                       ("hosting", "Hosting"), ("database", "Database"),
                       ("ai-app", "AI apps")):
        m = re.search(rf'value="{cat}">{re.escape(label)} \((\d+) verified free\)',
                      need_html)
        if not m or int(m.group(1)) != real_by_cat.get(cat, 0):
            need_bad.append(f"need:{cat}={m.group(1) if m else '?'}"
                            f"!={real_by_cat.get(cat, 0)}")
    add("need_counts_real_free", not need_bad,
        ", ".join(need_bad) or "need counts = real-free per category")
    return {"ok": all(c["ok"] for c in checks), "checks": checks,
            "autopublish": False}

if __name__ == "__main__":
    r = gate()
    print(json.dumps(r, indent=2))
    sys.exit(0 if r["ok"] else 1)
