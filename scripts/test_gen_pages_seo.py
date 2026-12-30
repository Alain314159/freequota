#!/usr/bin/env python3
"""Tests for generated SEO pages: statistics/recap, indexation gate,
segmented sitemaps, Spanish coverage, badge/data pages, dataset mirrors.

Run: python3 scripts/test_gen_pages_seo.py
Regenerates the site first, then checks the pages against numbers
recomputed independently from data/*.json.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


class SeoPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "scripts/gen_pages.py"],
                       cwd=ROOT, check=True, capture_output=True, text=True)
        cls.services = json.loads((ROOT / "data/services.json").read_text())
        cls.changes = [c for c in json.loads(
            (ROOT / "data/changes.json").read_text())
            if c.get("type") != "flagged"]
        cls.stats = " ".join((SITE / "statistics/index.html").read_text().split())
        cls.recap = (SITE / "changes/2026/index.html").read_text()

    def test_statistics_numbers_match_dataset(self):
        enriched = json.loads((SITE / "data/services.json").read_text())
        free = [s for s in enriched if s.get("offer_type") == "recurring_free"
                and s.get("service_status", "open") == "open"]  # cycle23 real denominator
        no_card = sum(1 for s in free if s.get("card_required") is False)
        card = sum(1 for s in free if s.get("card_required") is True)
        # Headline = real (recurring, open) free tiers, cycle22: finite/
        # closed offers never inflate it. 417 today; assert shape, not
        # a hard-coded count that drifts with the dataset.
        import re as _re
        m = _re.search(r"(\d+) of %d services \(\d+%%\) have a real"
                       % len(self.services), self.stats)
        self.assertIsNotNone(m)
        self.assertLessEqual(int(m.group(1)), len(free))
        self.assertIn(f"{no_card} free tiers are confirmed", self.stats)
        self.assertIn(f"{card} require a card", self.stats)
        # Unknown card status must be disclosed, not folded into "no card".
        self.assertIn(f"for {len(free) - no_card - card} of the",
                      self.stats)

    def test_recap_counts_and_corrections_excluded(self):
        entries_2026 = [c for c in self.changes
                        if (c.get("date") or "").startswith("2026")]
        self.assertIn(f"{len(entries_2026)} confirmed entries in",
                      self.recap)
        # A real documented cut is listed as an event...
        self.assertIn("Free tier cut: main chat models", self.recap)
        # ...but verification corrections are not dressed up as events.
        self.assertNotIn("Correct starting paid price", self.recap)
        self.assertNotIn("Add verified payment method requirement",
                         self.recap)
        self.assertIn("verification", self.recap)

    @classmethod
    def sitemap_urls(cls):
        import re
        index = (SITE / "sitemap.xml").read_text()
        assert "<sitemapindex" in index
        segments = re.findall(r"sitemap-([a-z]+)\.xml", index)
        urls = {}
        for segment in segments:
            text = (SITE / f"sitemap-{segment}.xml").read_text()
            for loc in re.findall(r"<loc>([^<]+)</loc>", text):
                assert loc not in urls, f"duplicate sitemap url {loc}"
                urls[loc] = segment
        return segments, urls

    def test_pages_discoverable(self):
        _segments, urls = self.sitemap_urls()
        llms = (SITE / "llms.txt").read_text()
        for url in ("/statistics/", "/changes/2026/"):
            self.assertIn(f"https://freequota.pages.dev{url}", urls)
            self.assertIn(f"https://freequota.pages.dev{url}", llms)
        changes_page = (SITE / "changes/index.html").read_text()
        self.assertIn('href=\'/changes/2026/\'', changes_page)
        self.assertIn('href=\'/statistics/\'', changes_page)
        for page in (self.stats, self.recap):
            self.assertIn('rel="canonical"', page)
            self.assertIn("application/ld+json", page)

    def test_indexation_gate_and_segments(self):
        segments, urls = self.sitemap_urls()
        self.assertEqual(
            set(segments),
            {"core", "services", "hubs", "alternatives", "compare",
             "changes", "es", "longtail", "starter"})
        base = "https://freequota.pages.dev"
        # Dense curated pages are indexable and in their segment.
        dense = (SITE / "alternatives/chatgpt-app/index.html").read_text()
        self.assertNotIn("noindex", dense)
        self.assertEqual(urls[base + "/alternatives/chatgpt-app/"],
                         "alternatives")
        self.assertEqual(urls[base + "/best/free-llm-apis/"], "hubs")
        # Thin compare pairs (few populated rows) are noindex,follow,
        # still published, and in no sitemap segment — EN and ES alike.
        for path in ("compare/vercel-vs-netlify",
                     "compare/supabase-vs-firebase",
                     "es/compare/vercel-vs-netlify"):
            page = (SITE / path / "index.html").read_text()
            self.assertIn('<meta name="robots" content="noindex,follow">',
                          page, path)
            self.assertNotIn(f"{base}/{path}/", urls)
        # Every noindex generated page is absent from all segments.
        for html_file in SITE.rglob("index.html"):
            if 'content="noindex' in html_file.read_text():
                rel = html_file.parent.relative_to(SITE).as_posix()
                self.assertNotIn(f"{base}/{rel}/", urls, rel)

    def test_spanish_coverage_and_hreflang(self):
        pairs = ["/best/", "/alternatives/", "/compare/", "/changes/",
                 "/statistics/", "/data/", "/badge/", "/methodology/",
                 "/about/", "/alternatives/chatgpt-app/",
                 "/compare/chatgpt-app-vs-claude-app/"]
        for path in pairs:
            es = (SITE / ("es" + path) / "index.html").read_text()
            en = (SITE / path.strip("/") / "index.html").read_text()
            self.assertIn('lang="es"', es, path)
            self.assertIn(f'hreflang="es" href="https://freequota.pages.dev/es{path}"', en, path)
            self.assertIn(f'hreflang="en" href="https://freequota.pages.dev{path}"', es, path)
        # Spanish data disclosure stays on templated data pages.
        es_alt = (SITE / "es/alternatives/chatgpt-app/index.html").read_text()
        self.assertIn("traducción parcial", es_alt)

    def test_badge_and_data_pages_dated(self):
        latest = max(s.get("verified_at", "") for s in self.services)
        badge = (SITE / "badge/index.html").read_text()
        self.assertIn(latest, badge)
        self.assertIn("/badge/google-gemini-api.svg", badge)
        self.assertIn("verified_at", badge)
        data = (SITE / "data/index.html").read_text()
        self.assertIn("/data/manifest.json", data)
        self.assertIn("data/hf-kaggle", data)
        # Zenodo archive + HF mirror exist and are linked with real DOIs.
        self.assertIn("10.5281/zenodo.25769525", data)
        self.assertIn("10.5281/zenodo.25769526", data)
        self.assertIn("huggingface.co/datasets/zorvanx/freequota-free-tiers", data)
        self.assertNotIn("No DOI exists yet", data)
        self.assertTrue((ROOT / ".zenodo.json").exists())

    def test_newsletter_and_claim_pages(self):
        for path, consent in [
                ("newsletter/index.html",
                 "One email a week at most, only when verified"),
                ("es/newsletter/index.html", "Un correo por semana")]:
            page = (SITE / path).read_text()
            self.assertIn(consent, page, path)
            self.assertIn('name="website"', page, path)  # honeypot
            # Consent checkbox exists and is never pre-checked.
            self.assertIn('<input type="checkbox" name="consent" required>',
                          page, path)
            self.assertNotIn('name="consent" required checked', page, path)
            self.assertIn("/api/newsletter/subscribe", page, path)
        for path in ("claim/index.html", "es/claim/index.html"):
            page = (SITE / path).read_text()
            for method in ("dns_txt", "email_domain", "badge_embed"):
                self.assertIn(method, page, path)
            self.assertIn('<input type="checkbox" name="consent" required>',
                          page, path)
            self.assertIn("/api/service-claim/start", page, path)
            self.assertIn("/api/service-claim/verify", page, path)
        claim = (SITE / "claim/index.html").read_text()
        self.assertIn("Claiming is free and does not change ranking", claim)
        self.assertIn("owner token", claim.lower())
        # Service page: completeness badge + claim link, separate section.
        svc = (SITE / "services/clerk/index.html").read_text()
        self.assertIn("/api/service-claim/badge/clerk.svg", svc)
        self.assertIn("/claim/?service=clerk", svc)
        self.assertIn("Claim this listing (free)", svc)
        self.assertIn('aria-label="Listing claim"', svc)
        # Footer + privacy carry both features, EN and ES.
        self.assertIn('href="/newsletter/"', svc)
        self.assertIn('href="/claim/"', svc)
        privacy = (SITE / "privacy/index.html").read_text()
        self.assertIn("Weekly newsletter is separate", privacy)
        self.assertIn("Claiming a listing", privacy)
        privacy_es = (SITE / "es/privacy/index.html").read_text()
        self.assertIn("boletín semanal es aparte", privacy_es)
        self.assertIn("Reclamar una ficha", privacy_es)

    def test_slo_report_form_and_text_fragment(self):
        from datetime import date, datetime, timezone
        from urllib.parse import unquote
        today = datetime.now(timezone.utc).date()
        ages = sorted(
            (today - date.fromisoformat(s["verified_at"])).days
            for s in self.services if s.get("verified_at"))
        within_30 = sum(1 for a in ages if a <= 30)
        n = len(self.services)
        slo = (SITE / "slo/index.html").read_text()
        slo_es = (SITE / "es/slo/index.html").read_text()
        for text in (slo, slo_es):
            self.assertIn(f"{n}", text)
            self.assertIn(f"{within_30} / {n}", text)
            self.assertIn(f"{ages[len(ages) // 2]}", text)
            self.assertIn('rel="canonical"', text)
        self.assertIn('lang="es"', slo_es)
        self.assertIn('hreflang="es" href="https://freequota.pages.dev/es/slo/"', slo)
        self.assertIn('hreflang="en" href="https://freequota.pages.dev/slo/"', slo_es)
        _segments, urls = self.sitemap_urls()
        self.assertIn("https://freequota.pages.dev/slo/", urls)
        self.assertIn("https://freequota.pages.dev/es/slo/", urls)
        self.assertIn("https://freequota.pages.dev/slo/",
                      (SITE / "llms.txt").read_text())
        self.assertIn('href="/slo/"', self.stats)
        # Service page: text-fragment deep link to the exact quota and
        # the one-tap report form posting to the worker /api/report.
        groq = (SITE / "services/groq/index.html").read_text()
        self.assertIn("#:~:text=", groq)
        fragment = groq.split("#:~:text=", 1)[1].split('"', 1)[0]
        self.assertIn("10 requests/min", unquote(fragment))
        self.assertIn("jump to the exact quota", groq)
        self.assertIn('data-report-form data-service="groq"', groq)
        self.assertIn("/api/report", groq)
        for option in ("still_correct", "free_tier_gone",
                       "limits_changed", "card_now_required",
                       "price_changed", "link_broken", "other"):
            self.assertIn(f'data-report-option="{option}"', groq)
        self.assertIn("option: b.dataset.reportOption", groq)
        self.assertIn('name="website"', groq)  # honeypot
        self.assertIn("service_id: f.dataset.service", groq)
        # No published numeric quota -> plain source link, no fragment
        # invented; the report form is still there.
        openai = (SITE / "services/openai-api/index.html").read_text()
        self.assertNotIn("#:~:text=", openai)
        self.assertIn('data-report-form data-service="openai-api"', openai)

    def test_dataset_mirrors_in_sync(self):
        result = subprocess.run(
            [sys.executable, "scripts/export_dataset.py",
             "--check", "--no-worker"],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads((SITE / "data/manifest.json").read_text())
        self.assertEqual(manifest["services"], len(self.services))
        self.assertIn("site/data/services.csv", manifest["files"])
        self.assertIn("data/hf-kaggle/services.csv", manifest["files"])


class Cycle12Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "scripts/gen_pages.py"], cwd=ROOT,
                       check=True, capture_output=True, text=True)
    def test_developers_lists_every_mcp_tool_en_es(self):
        import re
        api = (ROOT / "worker/src/agent-api.js").read_text()
        tools = re.findall(r'\{ name: "([a-z_]+)"', api)
        self.assertIn("historial_servicio", tools)
        for path in ("developers/index.html", "es/developers/index.html"):
            html = (SITE / path).read_text()
            for tool in tools:
                self.assertIn(tool, html, f"{tool} missing from {path}")
    def test_feed_json_mirrors_rss_same_ids(self):
        import re
        rss = (SITE / "feed.xml").read_text()
        guids = re.findall(r"<guid[^>]*>([^<]+)</guid>", rss)
        feed = json.loads((SITE / "feed.json").read_text())
        self.assertEqual([i["id"] for i in feed["items"]], guids)
        self.assertEqual(len(feed["items"]), rss.count("<item>"))
    def test_badge_static_and_redirect_order(self):
        self.assertTrue((SITE / "badge-static/free-tier-verified.svg").exists())
        redir = (SITE / "_redirects").read_text()
        self.assertLess(redir.index("/badge/free-tier-verified.svg"),
                        redir.index("/badge/*.svg"))
        # Cycle13: generic fallback is grey unknown, never green.
        self.assertIn("/badge-static/free-tier-unknown.svg 200", redir)
        self.assertIn("free-tier-unknown", (SITE / "badge/index.html").read_text())
        self.assertNotIn("#2ea44f", (SITE / "badge-static/free-tier-unknown.svg").read_text())
        # Canonical API redirect, never a documented 404.
        self.assertIn("/api/v1/* https://free-tier-radar-donations", redir)
        self.assertIn("/badge-static/*.svg", (SITE / "_headers").read_text())
    def test_cycle13_hubs_feed_compare_counts(self):
        llm = (SITE / "best/free-llm-apis/index.html").read_text()
        coding = (SITE / "best/free-ai-coding-tools/index.html").read_text()
        music = (SITE / "best/free-ai-music-generators/index.html").read_text()
        self.assertNotIn("google-antigravity", llm)
        self.assertNotIn("kilo-code", llm)
        self.assertIn("google-antigravity", coding)
        self.assertLess(coding.index("google-antigravity"),
                        coding.index("Trials / one-time"))
        self.assertGreater(music.index("Beatoven"),
                           music.index("Trials / one-time"))
        self.assertIn("recurring free tiers of 50 listed", llm)
        import re as _re
        feed = json.loads((SITE / "feed.json").read_text())
        dates = [i["date_published"] for i in feed["items"]]
        self.assertEqual(dates, sorted(dates, reverse=True))
        es = (SITE / "es/compare/chatgpt-app-vs-claude-app/index.html").read_text()
        self.assertIn("Sí —", es)
        self.assertIn("Pide tarjeta", es)
        transp = (SITE / "transparency/index.html").read_text()
        self.assertIn("628 services, 417 with a real free tier", transp)
    def test_account_signed_in_controls_hidden_html(self):
        for path in ("account/index.html", "es/account/index.html"):
            html = (SITE / path).read_text()
            self.assertIn("<p hidden><button type=\"button\" data-sync>", html)
            self.assertIn("<form data-public hidden>", html)
            self.assertIn("<p hidden><button type=\"button\" data-delete>", html)



class OrgTanda2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "scripts/gen_pages.py"], cwd=ROOT,
                       check=True, capture_output=True, text=True)
    def test_best_criterion_and_separation(self):
        for path, crit, sep in [("best/free-llm-apis/index.html","Criterion:","No free tier / expired"),
                                ("es/best/free-llm-apis/index.html","Criterio:","Sin nivel gratuito / vencidos")]:
            t=(SITE/path).read_text(); self.assertIn(crit,t); self.assertIn(sep,t)
            self.assertIn("verified",t.lower()); self.assertIn("compare=",t)
            if "inception-labs-mercury" in t:
                self.assertGreater(t.index("inception-labs-mercury"), t.index(sep))
    def test_service_no_duplicate_history_actions_owner_last(self):
        t=(SITE/"services/groq/index.html").read_text()
        self.assertEqual(t.count("Exact free quota"),1)
        self.assertEqual(t.count("<strong>Card required:</strong>"),1)
        for x in ("Verified change history","?compare=groq","?stack=groq","Share this page","data-lang-switch"):
            self.assertIn(x,t)
        self.assertLess(t.index("Visit Groq"), t.index("For owners"))
        self.assertLess(t.index("Verified facts"), t.index("Visit Groq"))


class Cycle14Test(unittest.TestCase):
    def test_deals_offer_type_closed_out_bonus_aparte(self):
        deals = (SITE / "deals/index.html").read_text()
        self.assertIn("Live trials and one-time packages", deals)
        self.assertIn("Recurring free tier with a separate bonus", deals)
        for closed in ("playht", "tome", "github-models", "chroma-cloud"):
            self.assertNotIn(f"/services/{closed}/", deals, closed)
        for one in ("serper", "baseten", "genspark", "deepgram", "deepl-api-developer"):
            self.assertIn(f"/services/{one}/", deals, one)
        es = (SITE / "es/deals/index.html").read_text()
        self.assertIn("Trials y paquetes únicos vigentes", es)
    def test_badge_snippet_fallback_grey(self):
        for path in ("badge/index.html", "es/badge/index.html"):
            t = (SITE / path).read_text()
            self.assertNotIn("onerror=\"this.onerror=null;this.src='https://freequota.pages.dev/badge/free-tier-verified.svg'\"", t)
            self.assertIn("badge-static/free-tier-unknown.svg", t)
    def test_slo_total_and_sitemap_deals_ceiling(self):
        slo = (SITE / "slo/index.html").read_text()
        self.assertIn("<strong>628 / 628</strong>", slo)
        core = (SITE / "sitemap-core.xml").read_text()
        es = (SITE / "sitemap-es.xml").read_text()
        for u in ("/deals/", "/ceiling/"):
            self.assertIn(f"https://freequota.pages.dev{u}", core)
            self.assertIn(f"https://freequota.pages.dev/es{u}", es)
    def test_need_total(self):
        need = (SITE / "need/index.html").read_text()
        self.assertIn("verified match(es) in total, showing", need)


class Cycle15Test(unittest.TestCase):
    def test_slo_partition_and_queue_other_cut(self):
        import json as _json
        bot = _json.loads((ROOT / "data/bot-status.json").read_text())
        part = f"{bot['ok']} + {bot['flagged_today']} + {bot['failed']} = {bot['selected']}"
        slo = (SITE / "slo/index.html").read_text()
        self.assertIn(part, slo)
        self.assertIn("a different cut of the same run", slo)
        self.assertNotIn("published_mismatch:", slo)  # no raw classes
        es = (SITE / "es/slo/index.html").read_text()
        self.assertIn(part, es)
        self.assertIn("otro corte de la misma pasada", es)
    def test_ending_soon_sitemap_and_card_unknown_copy(self):
        core = (SITE / "sitemap-core.xml").read_text()
        esmap = (SITE / "sitemap-es.xml").read_text()
        self.assertIn("https://freequota.pages.dev/ending-soon/", core)
        self.assertIn("https://freequota.pages.dev/es/ending-soon/", esmap)
        stats = " ".join((SITE / "statistics/index.html").read_text().split())
        # Expected counts come from the dataset, never a hardcoded
        # snapshot that rots as verification fills unknowns in.
        import json as _json
        services = _json.loads((ROOT / "site/data/services.json").read_text())
        unknown = sum(1 for s in services if s.get("card_required") is None)
        total = len(services)
        free = [s for s in services if s.get("offer_type") == "recurring_free"
                and s.get("service_status") == "open"]  # real free: 119/417
        free_unknown = sum(1 for s in free if s.get("card_required") is None)
        self.assertIn(f"{unknown} of {total}", stats)
        self.assertIn(f"{unknown / total * 100:.1f}%", stats)
        self.assertIn(f"{free_unknown} of the {len(free)}", stats)
        self.assertIn(f"{free_unknown / len(free) * 100:.1f}%", stats)
        es = " ".join((SITE / "es/statistics/index.html").read_text().split())
        self.assertIn(f"{unknown / total * 100:.1f}", es)
        self.assertIn(f"{free_unknown / len(free) * 100:.1f}", es)
    def test_es_home_noscript(self):
        self.assertIn("<noscript>", (SITE / "es/index.html").read_text())


class Cycle16Test(unittest.TestCase):
    """Secondary-page classification: indexable = desc+canonical+OG+
    x-default+sitemap; noindex = robots noindex and no sitemap."""

    INDEXABLE = [
        "guides", "es/guides", "need", "positioning", "transparency",
        "es/transparency", "transparency-report", "es/transparency-report",
        "quarantine", "es/cuarentena", "core", "es/core", "discrepancies",
        "es/discrepancias", "quality", "es/calidad", "data-boundary",
        "es/limite-datos", "account", "es/account", "quiz", "es/quiz",
        "ceiling", "es/ceiling", "stack0", "es/stack0", "ending-soon",
        "es/ending-soon", "claim", "es/claim", "newsletter",
        "es/newsletter", "search/free-llm-api-no-credit-card",
        "search/free-tier-no-card",
    ]
    NOINDEX = ["jobs", "es/jobs", "review-console"]

    @classmethod
    def setUpClass(cls):
        for script in ("scripts/response_a.py", "scripts/ideas2.py",
                       "scripts/ia3_b.py", "scripts/response3_a.py",
                       "scripts/response3_b.py", "scripts/ia4b.py",
                       "scripts/ia3_a.py", "scripts/quarantine.py",
                       "scripts/gen_pages.py"):
            subprocess.run([sys.executable, script], cwd=ROOT, check=True,
                           capture_output=True, text=True)
        cls.sitemaps = "".join(
            p.read_text() for p in SITE.glob("sitemap*.xml"))

    def test_secondary_indexable_seo_and_sitemap(self):
        for rel in self.INDEXABLE:
            t = (SITE / rel / "index.html").read_text()
            for needle in ('name="description"', 'rel="canonical"',
                           'property="og:title"', 'property="og:image"',
                           'hreflang="x-default"'):
                self.assertIn(needle, t, f"{rel} missing {needle}")
            self.assertNotIn('content="noindex', t, rel)
            self.assertIn(f"https://freequota.pages.dev/{rel}/",
                          self.sitemaps, f"{rel} not in sitemap")

    def test_secondary_noindex_not_in_sitemap(self):
        for rel in self.NOINDEX:
            t = (SITE / rel / "index.html").read_text()
            self.assertIn('name="robots" content="noindex,follow"', t, rel)
            self.assertNotIn(f"https://freequota.pages.dev/{rel}/",
                             self.sitemaps, f"{rel} must not be in sitemap")

    def test_noscript_need_account_claim_newsletter(self):
        for rel in ("need", "account", "es/account", "claim", "es/claim",
                    "newsletter", "es/newsletter"):
            t = (SITE / rel / "index.html").read_text()
            self.assertIn("<noscript>", t, rel)

    def test_guides_real_content_and_jobs_honest(self):
        guides = (SITE / "guides/index.html").read_text()
        self.assertIn("/best/free-llm-apis/", guides)
        self.assertIn("/stack0/", guides)
        self.assertGreater(len(guides), 1500)
        jobs = (SITE / "jobs/index.html").read_text()
        bot = json.loads((ROOT / "data/bot-status.json").read_text())
        self.assertIn(str(bot["date"]), jobs)
        self.assertIn("no autopublish", jobs)

    def test_slo_honest_targets_can_fail(self):
        slo = (SITE / "slo/index.html").read_text()
        # Bot read rate counts fetch failures against it (not checked=100%).
        self.assertIn("fetch failures count against", slo)
        self.assertNotIn("Listings checked by the latest bot run", slo)
        # Missed targets show as missed, not hidden.
        self.assertIn("card rule is known", slo)
        self.assertIn("✗ not met", slo)
        self.assertIn("backlog", slo)


if __name__ == "__main__":
    unittest.main()
