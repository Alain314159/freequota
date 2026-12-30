import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import ideas2
class T(unittest.TestCase):
    def test_stats_honest(self):
        st=ideas2.stats(ideas2.load()); self.assertEqual(st["services"],628)
        self.assertLessEqual(st["no_card"]+st["card_unknown"],628)
    def test_indexnow_dry(self):
        r=ideas2.indexnow(["https://freequota.pages.dev/"])
        self.assertTrue(r["dry_run"]); self.assertIn(ideas2.INDEXNOW_KEY,r["payload"]["keyLocation"])
    def test_mirrors(self): self.assertEqual(ideas2.mirror_check(),[])
if __name__=="__main__": unittest.main()
