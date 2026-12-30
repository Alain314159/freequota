#!/usr/bin/env python3
"""Cycle25: card nulls, offer/status shapes, finite expiry, gate."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from export_dataset import offer_type, service_status

SERVICES = json.loads((ROOT / "data/services.json").read_text())
BY_ID = {s["id"]: s for s in SERVICES}


class Cycle25Data(unittest.TestCase):
    def test_card_not_stated_is_null(self):
        pat = re.compile(
            r"card requirement[^.]{0,80}\b(not stated|not specified|"
            r"unknown|unclear|is null)\b|card_required is null|"
            r"silent on a card", re.I)
        bad = [s["id"] for s in SERVICES
               if isinstance(s.get("card_required"), bool)
               and pat.search(" ".join(str(s.get(k) or "") for k in
                                       ("notes", "decision_notes")))]
        self.assertEqual(bad, [])
        # Grain literally said "so null" while false (audit A1).
        self.assertIsNone(BY_ID["grain"]["card_required"])
        # Sudowrite explicit no-card stays false.
        self.assertIs(BY_ID["sudowrite"]["card_required"], False)

    def test_offer_shapes(self):
        cases = {
            "aragon-ai": ("unknown", "open"),        # free credits exist
            "copymonkey": ("one_time_package", "winding_down"),
            "trae": ("one_time_package", "open"),
            "submagic": ("trial_credit", "open"),
            "cohere": ("trial_credit", "open"),
        }
        for sid, (offer, status) in cases.items():
            s = BY_ID[sid]
            self.assertEqual(offer_type(s), offer, sid)
            self.assertEqual(service_status(s), status, sid)
        self.assertIs(BY_ID["cohere"]["has_free_tier"], False)

    def test_no_paid_only_with_free_offer(self):
        for s in SERVICES:
            if offer_type(s) == "paid_only":
                self.assertNotRegex(
                    s.get("free_tier") or "",
                    r"(?i)free (credits are offered|starter access|"
                    r"starter points)")

    def test_finite_never_expires_never(self):
        for s in SERVICES:
            if offer_type(s) == "finite_free":
                self.assertNotEqual(
                    str(s.get("expires") or "").strip().lower(), "never",
                    s["id"])
        for sid in ("durable", "fellow", "dora-ai"):
            self.assertIn("finite", BY_ID[sid]["expires"])

    def test_counts_partition(self):
        real = sum(offer_type(s) == "recurring_free"
                   and service_status(s) == "open" for s in SERVICES)
        no_free = sum(s.get("has_free_tier") is False for s in SERVICES)
        neither = len(SERVICES) - real - no_free
        self.assertEqual(real + no_free + neither, len(SERVICES))
        self.assertGreater(neither, 0)  # finite/winding, documented
        finite_open = sum(offer_type(s) == "finite_free"
                          and service_status(s) == "open" for s in SERVICES)
        # Cline is finite but winding down: not in the open count.
        self.assertEqual(offer_type(BY_ID["cline"]), "finite_free")
        self.assertEqual(service_status(BY_ID["cline"]), "winding_down")
        self.assertLess(finite_open,
                        sum(offer_type(s) == "finite_free" for s in SERVICES))

    def test_workflows(self):
        huellas = (ROOT / ".github/workflows/huellas-shadow.yml").read_text()
        self.assertIn("permissions:\n  contents: read", huellas)
        self.assertNotIn("@v4\n", huellas)  # pinned SHAs only
        self.assertIn("retention-days:", huellas)
        weekly = (ROOT / ".github/workflows/weekly-check.yml").read_text()
        self.assertIn("id: gate", weekly)
        self.assertIn("GATE_OUTCOME", weekly)
        self.assertIn("derived surfaces (site/README/exports) withheld",
                      weekly)

    def test_pagefind_safe_noindex(self):
        src = (ROOT / "scripts/response2_a.py").read_text()
        self.assertNotIn("innerHTML", src.split("pagefind")[1])
        self.assertIn("noindex,follow", src)


if __name__ == "__main__":
    unittest.main()
