import unittest,ia2b
class T(unittest.TestCase):
 def test_all(self):
  o=ia2b.build(); self.assertEqual(o['card_unknown'],293); self.assertEqual(len(o['secondary_routes']),293)
  self.assertTrue(all(r['state']=='unknown' for r in o['secondary_routes']))
  self.assertEqual(set(o['review_classes']),{'A-veto','B-mismatch','C-health','D-noise'})
  self.assertEqual([p['theme'] for p in o['plan_30d']],['hygiene','indexation','quality','traffic'])
  self.assertIn('hono',o['tooling']); self.assertIn('ruff',o['tooling'])
if __name__=='__main__': unittest.main()
