#!/usr/bin/env python3
"""Main review queue from the observatorio (Alain 2026-12-29).

Reads the latest observatorio run READ-ONLY (scripts/observatorio/
data-sombra/resumen-*.json + evidencia-<run>.jsonl, owned by the
bot/datos front) and writes data/review-queue.json:

- queue: high/medium candidates = the MAIN review queue;
- mismatch_queue: published_mismatch, kept separate (data-quality
  backlog, never mixed with change precision);
- health: fetch/blocked/js failures, separate again;
- shadow_comparison: old bot pending flags vs this queue (the old
  bot runs in shadow, no discard/publish authority).

No autopublish: every entry is status pending-review and
autopublish=false; a human/agent reviewer must read the official
source before touching services.json. Veto: price/limit/card/
closure/free/trial diffs are marked veto=true and can never be
auto-dismissed or auto-applied by any step. Evidence is carried
complete per entry (fetch, field/published diffs, zone diff,
extracted fields with literal citations).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SOMBRA = ROOT / "scripts" / "observatorio" / "data-sombra"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline_mode import pipeline_mode  # noqa: E402

VETO_FIELDS = {"paid_from", "price_points", "limits", "card_required",
               "free_plan_exists", "trial_days"}


def latest_run(sombra=SOMBRA):
    summaries = sorted(sombra.glob("resumen-*.json"))
    if not summaries:
        raise SystemExit("review_queue: no observatorio resumen found")
    summary = json.loads(summaries[-1].read_text(encoding="utf-8"))
    evidence_path = sombra / f"evidencia-{summary['run_id']}.jsonl"
    if not evidence_path.exists():
        raise SystemExit(f"review_queue: missing {evidence_path.name}")
    rows = [json.loads(line) for line in
            evidence_path.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return summary, rows


def veto_of(row):
    fields = {d.get("field") for d in
              (row.get("field_diffs") or []) +
              (row.get("published_diffs") or [])}
    return bool(row.get("shutdown")) or bool(fields & VETO_FIELDS)


def entry(row):
    capture = row.get("capture") or {}
    return {
        "service_id": row["service_id"],
        "class": row["class"],
        "reason": row.get("reason"),
        "status": "pending-review",
        "autopublish": False,
        "veto": veto_of(row),
        "shutdown": bool(row.get("shutdown")),
        "flip_flop_suspect": bool(row.get("flip_flop_suspect")),
        "best_signal": row.get("best_signal"),
        "field_diffs": row.get("field_diffs") or [],
        "published_diffs": row.get("published_diffs") or [],
        "zone_diff": row.get("zone_diff"),
        "evidence": {
            "fetch": row.get("fetch"),
            "signals": row.get("signals"),
            "fields": capture.get("fields"),
            "zone_chars": capture.get("zone_chars"),
            "js_needed": capture.get("js_needed"),
        },
    }


def build(summary, rows, pending_flags):
    queue = [entry(r) for r in rows if r["class"] in ("high", "medium")]
    queue.sort(key=lambda e: (e["class"] != "high", not e["veto"],
                              e["service_id"]))
    mismatch = [entry(r) for r in rows
                if r["class"] == "published_mismatch"]
    health = [entry(r) for r in rows if r["class"] == "health"]
    old_ids = {f.get("service_id") for f in pending_flags
               if isinstance(f, dict)}
    queue_ids = {e["service_id"] for e in queue}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pipeline_mode": pipeline_mode(),
        "source": "observatorio",
        "run_id": summary["run_id"],
        "run_generated_at": summary.get("generated_at"),
        "selected": summary.get("selected"),
        "classes": summary.get("classes"),
        "autopublish": False,
        "rule": ("human/agent review before touching services.json; "
                 "veto price/limit/card/closure/free/trial never "
                 "auto-dismissed or auto-applied"),
        "queue": queue,
        "mismatch_queue": mismatch,
        "health": health,
        "shadow_comparison": {
            "old_bot": "shadow, no discard/publish authority",
            "old_pending": len(old_ids),
            "queue": len(queue_ids),
            "overlap": sorted(queue_ids & old_ids),
            "queue_only": sorted(queue_ids - old_ids),
            "old_only": sorted(old_ids - queue_ids),
        },
    }


def check(doc):
    errors = []
    if doc.get("autopublish") is not False:
        errors.append("autopublish must be false")
    for section in ("queue", "mismatch_queue", "health"):
        for e in doc.get(section, []):
            if e.get("status") != "pending-review" or \
                    e.get("autopublish") is not False:
                errors.append(f"{section}/{e.get('service_id')}: "
                              "not pending-review/no-autopublish")
            if not (e.get("evidence") or {}).get("fetch"):
                errors.append(f"{section}/{e.get('service_id')}: "
                              "missing fetch evidence")
    classes = {e["class"] for e in doc.get("queue", [])}
    if not classes <= {"high", "medium"}:
        errors.append(f"main queue classes polluted: {classes}")
    if any(e["class"] != "published_mismatch"
           for e in doc.get("mismatch_queue", [])):
        errors.append("mismatch queue polluted")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="validate existing data/review-queue.json")
    args = ap.parse_args(argv)
    out = DATA / "review-queue.json"
    if args.check:
        doc = json.loads(out.read_text(encoding="utf-8"))
    else:
        summary, rows = latest_run()
        pending = []
        pending_path = DATA / "pending-flags.json"
        if pending_path.exists():
            pending = json.loads(pending_path.read_text(encoding="utf-8"))
        doc = build(summary, rows, pending)
        tmp = out.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False)
                       + "\n", encoding="utf-8")
        tmp.replace(out)
    # Cross-check the observatorio contract queues when present.
    for name, section in (("cola-principal", "queue"),
                          ("cola-datos", "mismatch_queue"),
                          ("cola-health", "health")):
        path = SOMBRA / f"{name}.json"
        if path.exists():
            contract = json.loads(path.read_text(encoding="utf-8"))
            if contract.get("run_id") == doc["run_id"] and \
                    contract.get("count") != len(doc[section]):
                print(f"::error::contract {name} count "
                      f"{contract.get('count')} != {section} "
                      f"{len(doc[section])}")
                return 1
    errors = check(doc)
    for e in errors:
        print(f"::error::{e}")
    print(f"review-queue: run={doc['run_id']} queue={len(doc['queue'])} "
          f"mismatch={len(doc['mismatch_queue'])} "
          f"health={len(doc['health'])} "
          f"old_pending_shadow="
          f"{doc['shadow_comparison']['old_pending']} "
          f"errors={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
