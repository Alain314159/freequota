"""Publish Gate: complete pre-publish checks, no autopublish authority.

Includes the count-discrepancy gate: every public surface that states
dataset counts (transparency EN/ES, transparency report EN/ES, README,
manifest, schema, lite/full site JSON, static API index) must agree
with data/services.json computed at gate time. A stale surface fails
the gate instead of publishing a wrong number.
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]

LOAD_ERRORS = []
def load(p, d):
    # A corrupt/missing JSON surface is a gate failure with its name,
    # never a silent default that counts then "disagree" about.
    try:
        return json.loads((ROOT / p).read_text())
    except Exception as e:
        LOAD_ERRORS.append(f"{p}: {type(e).__name__}: {e}")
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
    LOAD_ERRORS.clear()
    checks = []
    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
    services = load("data/services.json", [])
    changes = load("data/changes.json", [])
    queue = load("data/review-queue.json", {})
    # Wrong-type JSON is a named load failure, never a crash.
    for _name, _obj, _typ in (("services", services, list),
                              ("changes", changes, list),
                              ("review-queue", queue, dict)):
        if not isinstance(_obj, _typ):
            LOAD_ERRORS.append(f"{_name}: expected {_typ.__name__}")
    if not isinstance(services, list): services = []
    if not isinstance(changes, list): changes = []
    if not isinstance(queue, dict): queue = {}
    services = [x for x in services if isinstance(x, dict)]
    changes = [x for x in changes if isinstance(x, dict)]
    for _dir in ("site/data", "site/api"):
        for _f in sorted((ROOT / _dir).glob("*.json")):
            load(_f.relative_to(ROOT).as_posix(), None)
    add("load_no_errors", not LOAD_ERRORS,
        "; ".join(LOAD_ERRORS[:10]) or "every JSON surface parsed")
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
    # Partition surfaces (cycle28): /data/, /es/data/ and /services/
    # state real+finite+winding+none, never "total-real with none".
    _finite = sum(1 for s in services if _offer(s) == "finite_free"
                  and _status(s) == "open")
    _winding = sum(1 for s in services if s.get("has_free_tier")
                   and _status(s) == "winding_down")
    _none = sum(1 for s in services if not s.get("has_free_tier"))
    _part = (free, _finite, _winding, _none)
    _part_bad = []
    for _name, _rel, _pat in (
        ("data", "site/data/index.html",
         r"(\d+) services \((\d+) with a real free tier,\s*(\d+) with a finite free quota, (\d+) winding down\s*with a free tier, (\d+) with no free tier\)"),
        ("es-data", "site/es/data/index.html",
         r"(\d+) servicios \((\d+) con nivel gratuito real,\s*(\d+) con cuota gratuita finita, (\d+) en cierre\s*con nivel gratuito, (\d+) sin nivel gratuito\)"),
        ("services", "site/services/index.html",
         r"All (\d+) services tracked by FreeQuota \((\d+) with a real free tier, (\d+) with a finite free quota, (\d+) winding down with a free tier, (\d+) with no free tier\)"),
    ):
        _m = re.search(_pat, text(_rel))
        _got = tuple(int(x) for x in _m.groups()) if _m else None
        if _got != (total, *_part):
            _part_bad.append(f"{_name}={_got} want {(total, *_part)}")
    _manifest = load("site/data/manifest.json", {})
    _api_index = load("site/api/index.json", {})
    for _name, _obj in (("manifest", _manifest), ("api-index", _api_index)):
        _got = (_obj.get("with_real_free_tier"), _obj.get("finite_free_open"),
                _obj.get("winding_down_with_free_tier"),
                _obj.get("without_free_tier"))
        if _got != _part:
            _part_bad.append(f"{_name} partition={_got} want {_part}")
    add("partition_surfaces_211", not _part_bad,
        "; ".join(_part_bad) or f"real+finite+winding+none={_part} on /data/, /es/data/, /services/, manifest, api-index")
    # Manifest covers EVERY served data/API file with the served
    # bytes (parquet/aliases/confidence included), no stale entries.
    import hashlib as _hl
    _served = {}
    for _dir in ("site/data", "site/api"):
        for _f in sorted((ROOT / _dir).rglob("*")):
            if _f.is_file() and _f.relative_to(ROOT).as_posix() != "site/data/manifest.json":
                _served[_f.relative_to(ROOT).as_posix()] = _f.read_bytes()
    _files = _manifest.get("files") or {}
    _man_bad = [f"missing {rel}" for rel in _served if rel not in _files]
    for rel, meta in _files.items():
        _path = ROOT / rel
        if not _path.exists():
            _man_bad.append(f"stale {rel}")
        elif meta.get("sha256") != _hl.sha256(_path.read_bytes()).hexdigest() \
                or meta.get("bytes") != _path.stat().st_size:
            _man_bad.append(f"hash {rel}")
    if not _manifest.get("generated_at"):
        _man_bad.append("manifest generated_at missing")
    add("manifest_all_served", not _man_bad,
        "; ".join(sorted(_man_bad)[:10])
        or f"{len(_served)} served files hashed, generated_at={_manifest.get('generated_at')}")
    # Cycle29: region parity, signed-manifest honesty, licence.
    _reg_bad=[]
    for _s in services:
        _rs=_s.get("region_structured") or {}
        # services.json (repo) may not carry region_structured; the
        # served/API copy does. Check whichever copy has it, plus
        # excluded_countries codes are ISO-shaped.
        for _c in _s.get("excluded_countries") or []:
            if not re.fullmatch(r"[A-Z]{2}(-[0-9A-Z]+)?", _c):
                _reg_bad.append(f"{_s.get('id')} bad code {_c}")
    _served_svc=load("site/data/services.json",[])
    for _s in _served_svc if isinstance(_served_svc,list) else []:
        _rs=_s.get("region_structured")
        if _rs is not None and list(_rs.get("excluded") or []) != list(_s.get("excluded_countries") or []):
            _reg_bad.append(f"{_s.get('id')} region_structured.excluded != excluded_countries")
    add("region_structured_parity", not _reg_bad,
        "; ".join(_reg_bad[:10]) or "region_structured.excluded == excluded_countries, ISO codes")
    _sm=load("site/data/signed-manifest.json",{})
    _sm_bad=[]
    if _sm.get("signed") is not False: _sm_bad.append("signed is not false")
    for _rel,_hash in (_sm.get("files") or {}).items():
        _path=ROOT/("site"+_rel if _rel.startswith("/data/") else _rel)
        if not _path.exists() or _hl.sha256(_path.read_bytes()).hexdigest()!=_hash:
            _sm_bad.append(f"hash {_rel}")
    _par_bad=[]
    _by_id={x.get("id"):x for x in services}
    for _rel in ("site/data/services.json","site/data/services-lite.json"):
        _rows=load(_rel,[])
        if not isinstance(_rows,list) or {x.get("id") for x in _rows if isinstance(x,dict)} != set(_by_id):
            _par_bad.append(f"{_rel} id set differs")
        else:
            for _x in _rows:
                _src=_by_id[_x["id"]]
                for _k in ("has_free_tier","card_required","category","name","free_tier","paid_from","verified_at","expires","url","source_url","offer_type","tagline"):
                    if _k in _x and _x[_k] != _src.get(_k):
                        _par_bad.append(f"{_rel} {_x['id']} {_k} differs"); break
    add("content_parity_web_api", not _par_bad,
        "; ".join(_par_bad[:10]) or "served id sets and core fields match dataset")
    add("signed_manifest_honest", not _sm_bad,
        "; ".join(_sm_bad[:10]) or "unsigned legacy manifest hashes served bytes")
    _lic_bad=[]
    for _rel in ("README.md","site/data/schema.md","site/llms.txt",
                 "site/es/about/index.html","site/es/developers/index.html",
                 "site/es/index.html","site/about/index.html","site/data/index.html"):
        _t=text(_rel)
        if re.search(r"dataset MIT|Dataset MIT|dataset \(MIT|licencia MIT|Datos \(JSON/CSV, MIT\)|Datos MIT",_t): _lic_bad.append(_rel)
    if "CC BY 4.0" not in text("site/data/schema.md"): _lic_bad.append("schema no CC BY")
    add("licence_surfaces", not _lic_bad,
        ", ".join(_lic_bad) or "dataset CC BY 4.0 / code MIT on surfaces")
    _schema=text("site/data/schema.md")
    _undoc=[rel for rel in _served if rel.startswith("site/data/")
            and rel.rsplit("/",1)[-1] not in _schema
            and not rel.endswith("index.html")]
    add("schema_documents_served", not _undoc,
        ", ".join(_undoc[:10]) or "every served /data file described in schema")
    # CORS/cache headers for the public data/API aliases.
    _headers = text("site/_headers")
    _hdr_bad = []
    for _rule in ("/data/*.json", "/data/*.csv", "/data/*.md",
                  "/data/*.parquet", "/api/*.json"):
        _m = re.search(re.escape(_rule) + r"\n((?:  .*\n)+)", _headers)
        _block = _m.group(1) if _m else ""
        if "Access-Control-Allow-Origin: *" not in _block \
                or "Cache-Control: public" not in _block:
            _hdr_bad.append(_rule)
    add("headers_cors_cache_api_data", not _hdr_bad,
        ", ".join(_hdr_bad) or "CORS+cache on /data/* and /api/*.json")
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
    # Sitemaps must be well-formed XML with real, non-future lastmod
    # dates on every entry (regex <loc> scraping hid both).
    import datetime as _dt
    import xml.etree.ElementTree as _ET
    _today = _dt.datetime.now(_dt.timezone.utc).date()
    sitemap_xml_bad = []
    for sm in [site / "sitemap.xml", *segment_files]:
        try:
            root_el = _ET.parse(sm).getroot()
        except Exception as e:
            sitemap_xml_bad.append(f"{sm.name}: XML {e}")
            continue
        for entry in root_el:
            locs = [c.text for c in entry if c.tag.endswith("}loc")]
            mods = [c.text for c in entry if c.tag.endswith("}lastmod")]
            if len(locs) != 1 or not locs[0]:
                sitemap_xml_bad.append(f"{sm.name}: entry without one loc")
            if len(mods) != 1:
                sitemap_xml_bad.append(
                    f"{sm.name}: {locs} lastmod count {len(mods)}")
                continue
            try:
                when = _dt.date.fromisoformat((mods[0] or "")[:10])
                if when > _today:
                    sitemap_xml_bad.append(
                        f"{sm.name}: {locs[0]} future lastmod {mods[0]}")
            except ValueError:
                sitemap_xml_bad.append(
                    f"{sm.name}: {locs} bad lastmod {mods[0]!r}")
    add("sitemap_xml_lastmod", not sitemap_xml_bad,
        "; ".join(sitemap_xml_bad[:10])
        or "all sitemaps well-formed, lastmod real and not future")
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
        # noindex only from a robots meta content token: the word in a
        # title/description/comment must not de-index a page in the gate.
        robots = re.findall(
            r'<meta[^>]+name=["\']?robots["\']?[^>]+content=["\']([^"\']*)["\']'
            r'|<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']?robots["\']?',
            head, re.I)
        noindex = any("noindex" in (a or b).lower().replace(" ", ",").split(",")
                      for a, b in robots)
        pages[path] = {"file": f, "head": head, "body": body,
                       "noindex": noindex,
                       "canonicals": re.findall(
                           r'<link[^>]+rel=["\']canonical["\'][^>]+'
                           r'href=["\']([^"\']*)["\']'
                           r'|<link[^>]+href=["\']([^"\']*)["\'][^>]+'
                           r'rel=["\']canonical["\']', head),
                       "alts": [(c, t) for c, t in re.findall(
                           r'hreflang=["\']([^"\']+)["\']\s+'
                           r'href=["\']https://freequota\.pages\.dev([^"\']*)["\']',
                           head)],
                       "ids": set(re.findall(
                           r'\bid=["\']([^"\']+)["\']', body))}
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
    # Canonical: exactly one per indexable page, self-referencing;
    # no duplicate hreflang code; x-default points at the EN version.
    canon_bad = []
    for path, pg in sorted(pages.items()):
        if pg["noindex"]:
            continue
        cans = [a or b for a, b in pg["canonicals"]]
        want = "https://freequota.pages.dev" + path
        if cans != [want]:
            canon_bad.append(f"{path} canonical={cans} want [{want}]")
        codes = [c for c, _ in pg["alts"]]
        if len(codes) != len(set(codes)):
            canon_bad.append(f"{path} duplicate hreflang {codes}")
        en = [t for c, t in pg["alts"] if c == "en"]
        xd = [t for c, t in pg["alts"] if c == "x-default"]
        if en and xd != en:
            canon_bad.append(f"{path} x-default={xd} en={en}")
    add("canonical_self_no_duplicates_xdefault_en", not canon_bad,
        f"{len(canon_bad)} canonical/hreflang faults"
        + (": " + ", ".join(canon_bad[:10]) if canon_bad else ""))
    # Assets on ALL pages: local .js/.css refs versioned, one version,
    # target exists, _headers carries a cache rule for each asset.
    headers = text("site/_headers")
    asset_versions, asset_bad = set(), []
    for path, pg in pages.items():
        for ref in re.findall(r"(?:src|href)=[\"']?([^\"' >]+\.(?:js|css)"
                              r"(?:\?[^\"' >]*)?)[\"' >]", pg["body"]):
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
    redirect_dests = []
    for line in text("site/_redirects").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith("/"):
            redirect_rules.append(parts[0])
            redirect_dests.append((parts[0], parts[1]))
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
    _service_ids = {s.get("id") for s in services}
    for path, pg in pages.items():
        base_dir = path if path.endswith("/") else path.rsplit("/", 1)[0] + "/"
        # href, src AND form action, single or double quotes: a broken
        # <img src='...'> or <form action='...'> is a broken link too.
        refs = re.findall(r"(?:href|src|action)=[\"']([^\"']+)[\"']"
                          r"|(?:href|src|action)=(/[^\"' >]+)",
                          pg["body"])
        _hrefs = [a or b for a, b in refs]
        # srcset candidates are links too ("<img srcset='/x.png 1x'>").
        for _ss in re.findall(r"srcset=[\"']([^\"']+)[\"']", pg["body"]):
            for _cand in _ss.split(","):
                _u = _cand.strip().split(" ")[0]
                if _u:
                    _hrefs.append(_u)
        for href in _hrefs:
            if href.startswith(("mailto:", "tel:", "data:",
                                "javascript:", "http://", "https://",
                                "//")):
                continue
            frag = href.split("#", 1)[1] if "#" in href else ""
            target = _up.unquote(href.split("#")[0].split("?")[0])
            if not target:
                # Same-page anchor must name an id on this page.
                if frag and _up.unquote(frag) not in pg["ids"]:
                    broken.append(f"{path} -> #{frag} (no such id)")
                continue
            if not target.startswith("/"):
                target = _up.urljoin(base_dir, target)
            # Badge wildcard: /badge/*.svg resolves ANY id through the
            # redirect, so the gate itself must prove the id exists
            # (a typo'd badge is a grey unknown, never verified).
            _badge = re.match(r"^/badge/([a-z0-9][a-z0-9-]*)\.svg$", target)
            if _badge and _badge.group(1) not in _service_ids \
                    and _badge.group(1) != "free-tier-verified":
                broken.append(f"{path} -> {target} (badge id not a service)")
                continue
            if not _resolves(target):
                broken.append(f"{path} -> {target}")
            elif frag:
                # Fragment on a slash-less directory URL ("/services#x")
                # checks the directory index page's ids too.
                _page_key = target if target in pages else \
                    (target + "/" if target + "/" in pages else None)
                if _page_key and _up.unquote(frag) not in pages[_page_key]["ids"]:
                    broken.append(f"{path} -> {target}#{frag} (no such id)")
    # Redirect destinations: internal ones must resolve (a rule to a
    # missing page is a broken link with extra steps); splat dests
    # resolve their static prefix.
    for src_rule, dest in redirect_dests:
        if dest.startswith(("http://", "https://")):
            continue
        dpath = dest.split(":splat")[0].split("#")[0].split("?")[0]
        if dpath and not _resolves(dpath):
            broken.append(f"_redirects {src_rule} -> {dest} (missing dest)")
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
