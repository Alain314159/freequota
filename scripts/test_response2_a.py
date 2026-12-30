import unittest,response2_a as r
class T(unittest.TestCase):
 def test_levels(self):
  self.assertEqual(r.level({"source_url":"x","free_tier":"1","card_required":False,"verified_at":"2026-01-01"}),"A")
  self.assertEqual(r.level({"source_url":"x","free_tier":"1","card_required":None,"verified_at":"2026-01-01"}),"B")
  self.assertEqual(r.level({}),"C")
 def test_diff_skip(self):
  self.assertTrue(r.pre_extraction_diff("a\n b","a\nb")["skip_extraction"])
  d=r.pre_extraction_diff("free 10","free 5"); self.assertTrue(d["changed"] and d["added"])
 def test_lint_shape(self):
  x=r.lint(); self.assertIn("levels",x); self.assertEqual(sum(x["levels"].values()),x["services"])
if __name__=="__main__": unittest.main()
