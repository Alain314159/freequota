import unittest,pathlib
R=pathlib.Path(__file__).parent.parent
class T(unittest.TestCase):
 def test_pages(self):
  for p in ['site/ending-soon/index.html','site/es/ending-soon/index.html','site/starter-stacks/ai-app-starter/index.html']:
   self.assertTrue((R/p).exists(),p)
 def test_ending_soon_seo_and_copy(self):
  en=(R/'site/ending-soon/index.html').read_text()
  es=(R/'site/es/ending-soon/index.html').read_text()
  for t,path in ((en,'/ending-soon/'),(es,'/es/ending-soon/')):
   self.assertIn(f'<link rel="canonical" href="https://freequota.pages.dev{path}">',t)
   self.assertIn('hreflang="en"',t);self.assertIn('hreflang="es"',t)
   self.assertIn('<meta name="description"',t)
  self.assertIn('claim-by deadline',en)
  self.assertIn('service shutdown',en)
  self.assertIn('not a live offer',en)
  self.assertIn('fecha límite para reclamar',es)
  self.assertIn('tarjeta desconocida',es)
  self.assertIn('fuente oficial',es)
  self.assertNotIn('official source',es)
 def test_summary_benchmark(self):
  t=(R/'site/app.js').read_text();self.assertIn('summaryLineHtml',t);self.assertIn('Benchmark (quality, not free quota)',t);self.assertIn('Free quota:',t)
if __name__=='__main__':unittest.main()
