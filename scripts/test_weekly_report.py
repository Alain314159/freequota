#!/usr/bin/env python3
import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from weekly_report import classify, reports, week_bounds, week_id, draft_markdown

assert classify("Free tier removed, now paid only") == "free_removed"
assert classify("Correct starting paid price; verified live") == "correction"
assert classify("Now requires a credit card for free plan") == "card"
assert classify("Free limit cut from 100 to 10") == "free_worsened"
assert classify("Added a new free tier") == "free_improved"
assert classify("paid_from $5/month -> $9/month") == "price"
assert week_bounds(date(2026, 12, 29)) == (date(2026, 12, 28), date(2027, 1, 3))
assert week_id(date(2026, 12, 21)) == "2026-W52"
# flagged excluded by load_changes; reports: completed only + zero week
chg = [{"date": "2026-12-22", "service": "A", "summary": "x", "_date": date(2026, 12, 22), "kind": "other"},
       {"date": "2026-12-29", "service": "B", "summary": "y", "_date": date(2026, 12, 29), "kind": "other"}]
reps = reports(chg, today=date(2026, 12, 29))
assert reps[0][0] == date(2026, 12, 21) and len(reps[0][2]) == 1, reps
reps0 = reports([], today=date(2026, 12, 29))
assert reps0[0][2] == [] and "No verified" in draft_markdown(*reps0[0])
assert "not published" in draft_markdown(*reps[0])
print("test_weekly_report ok")
