#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_queue as rq
from pipeline_mode import old_bot_shadow, pipeline_mode

def row(sid, cls, diffs=None, shutdown=False):
    return {"service_id": sid, "class": cls, "reason": "r",
            "field_diffs": diffs or [], "published_diffs": [],
            "shutdown": shutdown, "fetch": {"status": 200},
            "capture": {"fields": {"evidence": {}}}}

summary = {"run_id": "T", "selected": 4, "classes": {}}
rows = [row("a", "high", [{"field": "paid_from"}]),
        row("b", "medium"), row("c", "published_mismatch"),
        row("d", "health"), row("e", "low"), row("f", "high", shutdown=True)]
doc = rq.build(summary, rows, [{"service_id": "a"}, {"service_id": "z"}])
assert [e["service_id"] for e in doc["queue"]] == ["a", "f", "b"]
assert doc["queue"][0]["veto"] and doc["queue"][1]["veto"]
assert not doc["queue"][2]["veto"]
assert len(doc["mismatch_queue"]) == 1 and len(doc["health"]) == 1
assert doc["autopublish"] is False and not rq.check(doc)
assert doc["shadow_comparison"]["overlap"] == ["a"]
assert doc["shadow_comparison"]["old_only"] == ["z"]
# rollback switch tested both ways
os.environ["FREEQUOTA_PIPELINE_MODE"] = "bot-main"
assert pipeline_mode() == "bot-main" and not old_bot_shadow()
os.environ["FREEQUOTA_PIPELINE_MODE"] = "observatorio-main"
assert old_bot_shadow()
del os.environ["FREEQUOTA_PIPELINE_MODE"]
assert pipeline_mode() == "observatorio-main"  # file default
print("test_review_queue OK")
