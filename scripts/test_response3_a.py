import unittest,sys,pathlib,datetime
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import response3_a as r
class T(unittest.TestCase):
 def test_states(self):
  self.assertEqual(r.card_state(None)[0],"card not stated"); self.assertEqual(r.over_state({}),"not stated")
  self.assertEqual(r.over_state({"over_limit_behavior":"stop"}),"stops")
 def test_core_no_js(self):
  h=r.core([{"id":"x","name":"X","category":"ai","free_tier":"10/day","card_required":None,"verified_at":"2026-12-29","source_url":"https://example.com"}],"es")
  self.assertNotIn("<script",h); self.assertIn("tarjeta no consta",h)
 def test_contradictions(self):
  rows=[{"id":"a","benchmark":"90","expires":"2020-01-01","has_free_tier":True,"free_tier":"x","source_url":"u"}]
  self.assertEqual(len(r.contradictions(rows,datetime.date(2026,1,1))),2)
 def test_boundary(self): self.assertIn("never published",r.boundary())
if __name__=="__main__": unittest.main()
