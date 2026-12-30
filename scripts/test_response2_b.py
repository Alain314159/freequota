import unittest, response2_b as r
class T(unittest.TestCase):
 def test_gate(self):
  s=[{'id':str(i),'card_required':None,'free_tier':'no card required'} for i in range(20)]
  c=r.card_closure(s); self.assertEqual(c['scale_gate'],'blocked'); self.assertEqual(c['layers']['explicit-in-record'],20)
 def test_filter(self):
  out=r.filter_candidates([{'name':'Groq','tagline':'fast llm api'}],[{'id':'groq','name':'Groq','tagline':'fast llm api'}])
  self.assertFalse(out[0]['autopublish']); self.assertGreater(out[0]['similarity'],0.5)
 def test_hygiene_keys(self): self.assertIn('turnstile_worker',r.hygiene())
if __name__=='__main__': unittest.main()
