import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from publish_gate import gate
from shadow_extract_vote import extract
from fts5_eval import evaluate
class T(unittest.TestCase):
 def test_gate(self):self.assertIn("checks",gate());self.assertFalse(gate()["autopublish"])
 def test_shadow(self):r=extract("<html><body><p>Free 100 requests</p></body></html>");self.assertEqual(r["authority"],"shadow-none")
 def test_fts5(self):self.assertGreater(evaluate()["services"],100)
if __name__=="__main__":unittest.main()
