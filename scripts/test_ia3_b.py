import unittest, sys
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).parent))
from ia3_b import audit,page
class T(unittest.TestCase):
 def test_audit(self):
  s=[{"id":"a","has_free_tier":True,"card_required":None,"verified_at":"2026-12-29","source_url":"https://x"},
     {"id":"b","has_free_tier":False,"card_required":False,"verified_at":"2026-01-01","source_url":"https://y"}]
  r=audit(s,date(2026,12,30)); self.assertEqual(r["card_unknown"],1)
  self.assertEqual(r["products"]["sponsors"]["slots"],3)
  self.assertTrue(r["products"]["newsletter"]["segmented_by_category"])
  self.assertIn("Field-by-field",page(r)); self.assertIn("transparencia",page(r,True))
  self.assertGreater(r["verification_debt_top50"][0]["debt_score"],r["verification_debt_top50"][1]["debt_score"])
if __name__=="__main__": unittest.main()
