import unittest, sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import ia4b, json
class T(unittest.TestCase):
    def setUp(self): self.s=json.loads((pathlib.Path(__file__).parent.parent/"data/services.json").read_text())
    def test_audit_304(self):
        a=ia4b.stratified_audit(self.s); self.assertEqual(len(a),304); self.assertEqual(len({x['id'] for x in a}),304)
        self.assertEqual(a,ia4b.stratified_audit(self.s))
    def test_autopay(self):
        r=ia4b.autopay_match([{"id":"p1","amount":29,"token":"USDT","network":"BSC","to":"0xA"}],
            [{"amount":29,"token":"USDT","network":"BSC","to":"0xA","tx":"0x1"}])
        self.assertEqual(r[0]["status"],"paid")
    def test_sku_evidence_health(self):
        self.assertGreater(ia4b.sku_intel(self.s)["with_price"],0)
        self.assertEqual(ia4b.evidence_fallback(self.s[0])[-1]["kind"],"unknown")
        self.assertTrue(all(h["expect"]==200 for h in ia4b.healthchecks()))
if __name__=="__main__": unittest.main()
