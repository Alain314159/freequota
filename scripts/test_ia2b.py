import unittest,ia2b,json,pathlib
class T(unittest.TestCase):
 def test_all(self):
  o=ia2b.build(); sv=json.loads((pathlib.Path(__file__).parent.parent/'data/services.json').read_text()); n=sum(s.get('card_required') is None for s in sv); self.assertEqual(o['card_unknown'],n); self.assertEqual(len(o['secondary_routes']),n)
  self.assertTrue(all(r['state']=='unknown' for r in o['secondary_routes']))
  self.assertEqual(set(o['review_classes']),{'A-veto','B-mismatch','C-health','D-noise'})
  self.assertEqual([p['theme'] for p in o['plan_30d']],['hygiene','indexation','quality','traffic'])
  self.assertIn('hono',o['tooling']); self.assertIn('ruff',o['tooling'])
if __name__=='__main__': unittest.main()
