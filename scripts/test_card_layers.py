import json, unittest
from pathlib import Path
from card_layers import build, layer
ROOT = Path(__file__).resolve().parent.parent
class T(unittest.TestCase):
    def test_layers(self):
        self.assertEqual(layer({"id":"a","card_required":False})["layer"],"verified")
        r=layer({"id":"b","card_required":None,"has_free_tier":True,"expires":"never","access_type":"app"})
        self.assertEqual((r["layer"],r["inferred"],r["card_required"]),("inferred",True,None))
        self.assertEqual(layer({"id":"c","card_required":None,"has_free_tier":False})["layer"],"unknown")
    def test_goal(self):
        out=build(json.loads((ROOT/"data/services.json").read_text()))
        self.assertEqual(sum(out["counts"].values()),628)
        # Cycle25: 34 card values whose own notes said "not stated"
        # became honest nulls, so unknown rose to ~21%. The <15% goal
        # is not met and must not be met by guessing card values.
        self.assertLess(out["unknown_pct"],22)
        kilo=[r for r in out["services"] if r["id"]=="kilo-code"][0]
        self.assertEqual((kilo["layer"],kilo["card_required"]),("unknown",None))
if __name__=="__main__": unittest.main()
