#!/usr/bin/env python3
"""Gemini shadow-mode labelling of pending flags (labels ONLY).

Shadow mode contract (Alain, 2026-12-19): Gemini labels and orders
the pending-flag queue; it NEVER discards a flag, edits services
data, advances snapshots or publishes anything. Rules (triage.py)
remain the only thing that can dismiss noise. Output is
data/ai-labels.json: {generated_at, model, labels:[{service_id,
ai_label, reason, priority}]} sorted probable-real first, so human/
agent triage reads the likely-real changes first.

Only exact diffs (diff_format == check.DIFF_FORMAT) are sent to the
model -- legacy shifted-window diffs are labelled "uncertain"
locally without a call (that is what made both AIs fail the gate).
No GEMINI_API_KEY in env -> clean skip, exit 0 (shadow mode must
never block the daily bot). Any API/parse failure -> exit 0 with a
warning and no partial file written over a previous good one.
Temperature 0 via ai_backtest.gemini_transport; batches of 10.
The key is read from the environment only, never printed/stored.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_backtest  # noqa: E402
from check import DIFF_FORMAT  # noqa: E402

ORDER = {"probable-real": 0, "uncertain": 1, "probable-noise": 2}


def label_flags(flags, transport, batch_size=ai_backtest.BATCH_SIZE):
    """[{service_id, ai_label, reason, priority}] sorted for triage.
    transport(prompt)->reply text; injectable for tests."""
    rows, exact = [], []
    for flag in flags:
        if flag.get("diff_format") == DIFF_FORMAT and \
                (flag.get("diff_snippet") or "").strip():
            exact.append({"service_id": flag["service_id"],
                          "diff_snippet": flag["diff_snippet"],
                          "priority": flag.get("priority")})
        else:
            rows.append({"service_id": flag["service_id"],
                         "ai_label": "uncertain",
                         "reason": "no exact diff; not sent to AI",
                         "priority": flag.get("priority")})
    for start in range(0, len(exact), batch_size):
        batch = exact[start:start + batch_size]
        reply = transport(ai_backtest.build_prompt(batch))
        parsed = ai_backtest.parse_ai_reply(reply, batch)
        for item in batch:
            label, reason = parsed[item["service_id"]]
            rows.append({"service_id": item["service_id"],
                         "ai_label": label, "reason": reason,
                         "priority": item["priority"]})
    rows.sort(key=lambda r: (ORDER[r["ai_label"]],
                             -(int(r["priority"])
                               if str(r["priority"]).isdigit() else 0),
                             r["service_id"]))
    return rows


def main() -> int:
    pending_path = DATA / "pending-flags.json"
    flags = json.loads(pending_path.read_text(encoding="utf-8")) \
        if pending_path.exists() else []
    if not flags:
        print("ai-label: no pending flags, nothing to label")
        return 0
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ai-label: GEMINI_API_KEY not set; shadow labelling "
              "skipped (bot unaffected)")
        return 0
    model = os.environ.get("GEMINI_MODEL", ai_backtest.DEFAULT_MODEL)
    try:
        rows = label_flags(
            flags,
            lambda prompt: ai_backtest.gemini_transport(
                prompt, model, api_key))
    except Exception as e:  # shadow mode never blocks the bot
        print(f"::warning::ai-label failed, queue unlabelled: {e}")
        return 0
    out = {"generated_at": datetime.now(timezone.utc).isoformat(),
           "model": model, "shadow_mode": True,
           "note": "Labels only: never discards flags or edits data.",
           "labels": rows}
    (DATA / "ai-labels.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    counts = {k: sum(1 for r in rows if r["ai_label"] == k)
              for k in ORDER}
    print(f"ai-label: {len(rows)} flags labelled {counts} "
          f"(shadow only, nothing discarded)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
