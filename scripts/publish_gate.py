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
    grab("schema", r"(\d+) services: (\d+) with a real free tier",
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
    # --- Cycle25/26 surface coverage: sitemap / hreflang / assets ---
    # Every indexable page (index.html AND standalone *.html such as
    # confidence.html) is in a sitemap segment; every sitemap URL
    # exists, is indexable and appears once across all segments; the
    # sitemap index lists exactly the segment files on disk; every
    # indexable page declares a self-referencing hreflang + x-default
    # and every alternate is reciprocal; every local JS/CSS asset ref
    # on every page is versioned with the same ?v= and exists; every
    # internal link resolves (file, directory index or _redirects);
    # /free/* hub counts are real-free, never has_free_tier.
    site = ROOT / "site"
    segment_files = sorted(site.glob("sitemap-*.xml"))
    segment_urls = {}
    for sm in segment_files:
        segment_urls[sm.name] = [
            u.replace("https://freequota.pages.dev", "")
            for u in re.findall(r"<loc>([^<]+)</loc>", sm.read_text())]
    sitemap_urls = [u for urls in segment_urls.values() for u in urls]
    sitemap_set = set(sitemap_urls)
    dup_urls = sorted({u for u in sitemap_urls
                       if sitemap_urls.count(u) > 1})
    index_locs = [u.replace("https://freequota.pages.dev/", "")
                  for u in re.findall(r"<loc>([^<]+)</loc>",
                                      text("site/sitemap.xml"))]
    add("sitemap_segments_match_index",
        sorted(index_locs) == [sm.name for sm in segment_files]
        and all(segment_urls[sm.name] for sm in segment_files),
        f"index lists {len(index_locs)}, disk has {len(segment_files)} "
        "segments, all non-empty")
    add("sitemap_no_duplicates", not dup_urls,
        f"{len(sitemap_urls)} urls, {len(sitemap_set)} unique"
        + (": dup " + ", ".join(dup_urls[:10]) if dup_urls else ""))
    # All HTML pages, not only directory indexes.
    pages = {}
    for f in site.rglob("*.html"):
        rel = f.relative_to(site)
        if f.name == "index.html":
            path = "/" if str(rel.parent) == "." else f"/{rel.parent}/"
        else:
            path = f"/{rel}"
        body = f.read_text(errors="ignore")
        head = body.split("</head>")[0]
        pages[path] = {"file": f, "head": head, "body": body,
                       "noindex": "noindex" in head,
                       "alts": re.findall(
                           r'hreflang="([^"]+)" '
                           r'href="https://freequota\.pages\.dev([^"]*)"',
                           head)}
    orphans, bad_hreflang, sitemap_bad, bad_recip = [], [], [], []
    for path, pg in sorted(pages.items()):
        if pg["noindex"]:
            if path in sitemap_set:
                sitemap_bad.append(path + " (noindex in sitemap)")
            continue
        if path not in sitemap_set:
            orphans.append(path)
        lang = "es" if path.startswith("/es/") else "en"
        if (lang, path) not in pg["alts"] \
                or not any(c == "x-default" for c, _ in pg["alts"]):
            bad_hreflang.append(path)
        for code, target in pg["alts"]:
            if target not in pages:
                bad_recip.append(f"{path} -> {target} (missing)")
            elif code != "x-default" and path not in [
                    t for _, t in pages[target]["alts"]]:
                bad_recip.append(f"{path} -> {target} (not reciprocal)")
            if code == "es" and not target.startswith("/es/"):
                bad_recip.append(f"{path} es -> {target} (not /es/)")
            if code == "en" and target.startswith("/es/"):
                bad_recip.append(f"{path} en -> {target} (is /es/)")
    for path in sorted(sitemap_set):
        if path not in pages:
            sitemap_bad.append(path + " (missing file)")
        elif pages[path]["noindex"]:
            sitemap_bad.append(path + " (noindex in sitemap)")
    add("sitemap_covers_indexable", not orphans,
        f"{len(sitemap_set)} sitemap urls; orphans: "
        + (", ".join(sorted(orphans)[:10]) or "none"))
    add("sitemap_urls_valid", not sitemap_bad,
        ", ".join(sorted(set(sitemap_bad))[:10])
        or "all exist and indexable")
    add("hreflang_self_xdefault", not bad_hreflang,
        f"{len(bad_hreflang)} pages missing self hreflang/x-default"
        + (": " + ", ".join(sorted(bad_hreflang)[:10]) if bad_hreflang else ""))
    add("hreflang_reciprocal", not bad_recip,
        f"{len(bad_recip)} non-reciprocal alternates"
        + (": " + ", ".join(sorted(set(bad_recip))[:10]) if bad_recip else ""))
    # Assets on ALL pages: local .js/.css refs versioned, one version,
    # target exists, _headers carries a cache rule for each asset.
    headers = text("site/_headers")
    asset_versions, asset_bad = set(), []
    for path, pg in pages.items():
        for ref in re.findall(r'(?:src|href)="([^"]+\.(?:js|css)'
                              r'(?:\?[^"]*)?)"', pg["body"]):
            if ref.startswith(("http://", "https://", "//")):
                continue
            m = re.search(r"\?v=(\d+)$", ref)
            if not m:
                asset_bad.append(f"{path} {ref} (unversioned)")
                continue
            asset_versions.add(m.group(1))
            rel = ref.split("?")[0].lstrip("/")
            if not (site / rel).exists():
                asset_bad.append(f"{path} {ref} (missing file)")
            if f"/{rel}" not in headers:
                asset_bad.append(f"{ref} (no _headers rule)")
    add("assets_versioned_and_cached",
        not asset_bad and len(asset_versions) == 1,
        f"versions {sorted(asset_versions)}; "
        + (", ".join(sorted(set(asset_bad))[:10])
           or "all refs versioned, present, cached"))
    # Internal links resolve: file, directory index, or a _redirects
    # rule (exact or * wildcard). Relative links resolve from the page.
    import urllib.parse as _up
    redirect_rules = []
    for line in text("site/_redirects").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith("/"):
            redirect_rules.append(parts[0])
    def _resolves(path):
        rel = path.strip("/")
        if not rel:
            return True
        if (site / rel).is_file() or (site / rel / "index.html").exists():
            return True
        for rule in redirect_rules:
            if rule == path:
                return True
            if "*" in rule and path.startswith(rule.split("*")[0]):
                return True
        return False
    broken = []
    for path, pg in pages.items():
        base_dir = path if path.endswith("/") else path.rsplit("/", 1)[0] + "/"
        for href in re.findall(r'href="([^"]+)"', pg["body"]):
            if href.startswith(("#", "mailto:", "tel:", "data:",
                                "javascript:", "http://", "https://",
                                "//")):
                continue
            target = _up.unquote(href.split("#")[0].split("?")[0])
            if not target:
                continue
            if not target.startswith("/"):
                target = _up.urljoin(base_dir, target)
            if not _resolves(target):
                broken.append(f"{path} -> {target}")
    add("internal_links_resolve", not broken,
        f"{len(broken)} broken internal links"
        + (": " + ", ".join(sorted(set(broken))[:10]) if broken else ""))
    # /need/ + /free/* counts are real-free (recurring+open), never
    # has_free_tier (cycle25: LLM API 19 has_free vs 15 real).
    from collections import Counter as _Counter
    real_by_cat = _Counter(s["category"] for s in services
                           if _offer(s) == "recurring_free"
                           and _status(s) == "open")
    real_nocard_by_cat = _Counter(
        s["category"] for s in services
        if _offer(s) == "recurring_free" and _status(s) == "open"
        and s.get("card_required") is False)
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
    free_bad = []
    free_dir = site / "free"
    if free_dir.exists():
        for d in sorted(free_dir.iterdir()):
            if not d.is_dir():
                continue
            slug = d.name
            nocard = slug.endswith("-no-card")
            cat = slug[:-len("-no-card")] if nocard else slug
            expected = (real_nocard_by_cat if nocard
                        else real_by_cat).get(cat, 0)
            body = text(f"site/free/{slug}/index.html")
            m = re.search(r"(\d+) verified real \(recurring, open\)", body)
            listed = len(re.findall(r"href='/services/[^']+/'", body))
            stated = int(m.group(1)) if m else None
            if stated != expected or listed != expected:
                free_bad.append(
                    f"free/{slug}: stated={stated} listed={listed} "
                    f"real={expected}")
    add("free_hubs_counts_real_free", not free_bad,
        ", ".join(free_bad[:10])
        or "every /free/* hub stated=listed=real-free")
    return {"ok": all(c["ok"] for c in checks), "checks": checks,
            "autopublish": False}

if __name__ == "__main__":
    r = gate()
    print(json.dumps(r, indent=2))
    sys.exit(0 if r["ok"] else 1)
