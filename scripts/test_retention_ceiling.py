#!/usr/bin/env python3
"""Tests for the ceiling calculator (site/retention.js + /ceiling/ EN/ES).

Run: python3 scripts/test_retention_ceiling.py
A need is covered only by an explicit number in the verified free-quota
text; otherwise the result must be an honest gap and monthly_usd null.
"""
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

NODE = r"""
import { parseCeilings, ceiling, CEILING_UNITS } from "./site/retention.js";
import fs from "fs";
const assert = (c, m) => { if (!c) throw new Error(m); };
const byUnit = (t, u) => parseCeilings(t).filter(c => c.unit === u);

// Storage is never RAM, bandwidth, compute or a later clause's figure.
let t = "500 MB database per project (shared CPU, 500 MB RAM); " +
  "5 GB egress + 5 GB cached egress; 1 GB file storage; " +
  "20 GB-hours action compute/month; 100 GB asset traffic/mo; " +
  "50 GB profiles; 50,000 monthly active users; 2 user seats";
assert(byUnit(t, "storage-gb").every(c => c.amount <= 1), "storage conflated");
assert(byUnit(t, "storage-gb").some(c => c.amount === 1), "file storage missed");
assert(byUnit(t, "bandwidth-gb-month").some(c => c.amount === 100),
  "traffic/mo missed");
assert(byUnit(t, "mau")[0].amount === 50000, "MAU missed");
assert(byUnit(t, "users")[0].amount === 2, "seats missed / MAU leaked");
assert(byUnit("1 user/organization site", "users").length === 0,
  "user/organization parsed as seats");
assert(byUnit("100,000 requests/day, 1M CDN requests/month, " +
  "200K tokens/day, 3,000 emails/month, 2,500 monthly emails, " +
  "100 projects/account, unlimited users", "requests-day")[0].amount === 100000);
assert(byUnit("unlimited users", "users")[0].amount === Infinity);
assert(CEILING_UNITS.length === 11);

const svc = (id, category, free_tier, card_required = false) => ({
  id, name: id, category, free_tier, card_required, has_free_tier: true,
  verified_at: "2026-12-29", source_url: "https://example.com" });
const pool = [svc("a", "database", "5 GB storage, 3 projects"),
              svc("b", "database", "500 MB storage", true),
              svc("c", "database", "generous free tier"),
              { ...svc("d", "database", "999 GB storage"),
                has_free_tier: false }];
let r = ceiling(pool, [{ category: "database", amount: 2, unit: "storage-gb" },
                       { category: "database", amount: 2, unit: "projects" }]);
assert(r.all_covered && r.monthly_usd === 0 && r.covered === 2, "$0 covered");
assert(r.results[0].pick.service.id === "a" &&
       r.results[0].pick.headroom === 3, "pick/headroom");
r = ceiling(pool, [{ category: "database", amount: 50, unit: "storage-gb" }]);
assert(r.monthly_usd === null && !r.all_covered, "gap claimed $0");
assert(r.results[0].status === "gap" &&
       r.results[0].reason === "below-need" &&
       r.results[0].best.service.id === "a" &&
       r.results[0].shortfall === 45 && r.results[0].checked === 3,
       "honest gap (trial/non-free excluded)");
r = ceiling(pool, [{ category: "database", amount: 1, unit: "emails-day" }]);
assert(r.results[0].reason === "no-verified-ceiling" &&
       r.results[0].best === null && r.results[0].shortfall === null,
       "no-verified-ceiling gap");
r = ceiling(pool, [{ category: "database", amount: 0, unit: "storage-gb" },
                   { category: "database", amount: 1, unit: "parsecs" }]);
assert(r.results.every(x => x.status === "invalid") &&
       r.monthly_usd === null, "invalid needs");
r = ceiling(pool, [{ category: "database", amount: 1, unit: "storage-gb" }],
            { noCardOnly: true });
assert(r.results[0].checked === 2, "no-card filter");

// Real dataset sanity: covered, gap and unverifiable all occur.
const services = JSON.parse(fs.readFileSync("site/data/services.json"));
const real = (category, amount, unit) =>
  ceiling(services, [{ category, amount, unit }]).results[0];
assert(real("database", 1, "storage-gb").status === "covered");
const gap = real("database", 9999, "storage-gb");
assert(gap.status === "gap" && gap.shortfall > 0 && gap.best, "real gap");
assert(real("hosting", 50000, "requests-day").status === "covered");
assert(real("email", 2000, "emails-month").status === "covered");
console.log("ceiling node checks ok");
"""


class CeilingTest(unittest.TestCase):
    def test_node_logic(self):
        out = subprocess.run(
            ["node", "--input-type=module", "-e", NODE],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("ceiling node checks ok", out.stdout)

    def test_pages_en_es(self):
        en = (SITE / "ceiling/index.html").read_text()
        es = (SITE / "es/ceiling/index.html").read_text()
        for page, lang, other in ((en, "en", "/es/ceiling/"),
                                  (es, "es", "/ceiling/")):
            self.assertIn(f'<html lang="{lang}">', page)
            self.assertIn('data-retention="ceiling"', page)
            self.assertIn("data-needs", page)
            self.assertIn("data-add", page)
            self.assertIn('name="nocard"', page)
            self.assertIn(f'hreflang="{"es" if lang == "en" else "en"}" '
                          f'href="https://freequota.pages.dev{other}"', page)
            self.assertIn("/retention.js", page)
        self.assertIn("honest gap", en)
        self.assertIn("hueco honesto", es)
        # Discoverable from Stack-0 in both languages.
        self.assertIn("/ceiling/", (SITE / "stack0/index.html").read_text())
        self.assertIn("/es/ceiling/",
                      (SITE / "es/stack0/index.html").read_text())

    def test_dataset_shape(self):
        services = json.loads((SITE / "data/services.json").read_text())
        self.assertTrue(all("free_tier" in s and "category" in s
                            for s in services))


if __name__ == "__main__":
    unittest.main()
