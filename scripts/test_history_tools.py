import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import history_tools as h
class T(unittest.TestCase):
 def test_accepted_only(self): self.assertEqual(len(h.accepted([{"type":"flagged"},{"type":"cut"}])),1)
 def test_fragment(self): self.assertIn("#:~:text=Free%20plan",h.text_fragment("https://x.test/p","Free plan"))
 def test_pr_body(self): self.assertIn("human approval",h.pr_body())
 def test_save_dry(self): self.assertTrue(all(u.startswith("https://web.archive.org/save/") for u in h.save_page_now(False,2)))
if __name__=="__main__": unittest.main()
