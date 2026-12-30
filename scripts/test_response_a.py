import unittest,pathlib
R=pathlib.Path(__file__).parent.parent
class T(unittest.TestCase):
 def test_pages(self):
  for p in ['site/ending-soon/index.html','site/es/ending-soon/index.html','site/starter-stacks/ai-app-starter/index.html']:
   self.assertTrue((R/p).exists(),p)
 def test_summary_benchmark(self):
  t=(R/'site/app.js').read_text();self.assertIn('summaryLineHtml',t);self.assertIn('Benchmark (quality, not free quota)',t);self.assertIn('Free quota:',t)
if __name__=='__main__':unittest.main()
