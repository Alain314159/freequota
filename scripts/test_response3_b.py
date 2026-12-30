import unittest,sys
sys.path.insert(0,'scripts')
import response3_b as r
class T(unittest.TestCase):
 def test_geo(self):
  self.assertEqual(r.geography({}),'unknown')
  self.assertEqual(r.geography({'regions':'Available in the 231 countries/territories on list'}),'available_list_published')
 def test_classify(self): self.assertEqual(r.classify_change({'summary':'Card corrected'})['severity'],'high')
 def test_mutation(self):
  s=[{'has_free_tier':True,'free_tier':'x','source_url':'u','verified_at':'2026-12-29','card_required':False}]
  self.assertEqual(r.mutation_report(s)['mean_score'],1.0)
 def test_qualities_separate(self):
  q=r.qualities({'free_tier':'x','verified_at':'2026-12-29','card_required':None})
  self.assertIn('evidence_freshness',q); self.assertFalse(q['card_known'])
if __name__=='__main__': unittest.main()
