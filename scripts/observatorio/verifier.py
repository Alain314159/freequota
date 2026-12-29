#!/usr/bin/env python3
"""Verificador independiente: rehace conteos desde datos crudos.

No importa compare/extract/golden (la lógica juzgada). Lee
data-sombra/backtest-flags.jsonl + backtest-2026-12-24-29.json y
data/triage-log.json, y comprueba que los totales cuadran.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "data-sombra"


def main():
    report = json.loads((OUT / "backtest-2026-12-24-29.json").read_text())
    rows = [json.loads(l) for l in
            (OUT / "backtest-flags.jsonl").read_text().splitlines() if l]
    triage = json.loads((ROOT / "data/triage-log.json").read_text())
    manual = {(e.get("service_id"), e.get("new_hash")): e.get("action")
              for e in triage if str(e.get("action", "")).startswith(
                  "manual-") and e.get("new_hash")}
    errors = []
    totals = report["totals_flags"]
    checks = {
        "total": len(rows),
        "labelled": sum(1 for r in rows if r["label"] in ("real", "noise")),
        "real": sum(1 for r in rows if r["label"] == "real"),
        "noise": sum(1 for r in rows if r["label"] == "noise"),
        "real_caught_high_medium": sum(
            1 for r in rows if r["label"] == "real"
            and r["observatory_class"] in ("high", "medium")),
        "real_missed_quiet": sum(
            1 for r in rows if r["label"] == "real"
            and r["observatory_class"] in ("low", "unchanged")),
        "noise_still_alerted": sum(
            1 for r in rows if r["label"] == "noise"
            and r["observatory_class"] in ("high", "medium")),
    }
    for key, value in checks.items():
        if totals.get(key) != value:
            errors.append(f"{key}: report={totals.get(key)} recount={value}")
    classes = dict(Counter(r["observatory_class"] for r in rows))
    if totals.get("observatory_classes") != classes:
        errors.append(f"classes: report={totals.get('observatory_classes')}"
                      f" recount={classes}")
    # Etiquetas manuales coinciden con triage-log crudo.
    for r in rows:
        action = manual.get((r["service_id"], r["new_hash"]))
        if r["label"] == "real" and action not in (
                "manual-real-applied", "manual-real", None):
            errors.append(f"label mismatch {r['service_id']}: {action}")
        if r["label"] == "noise" and action not in ("manual-noise", None):
            errors.append(f"label mismatch {r['service_id']}: {action}")
    by_day = Counter(r["date"] for r in rows)
    for date, day in report["by_day"].items():
        if day["unique_flags_first_seen"] != by_day.get(date, 0):
            errors.append(f"{date}: unique flags mismatch")
    print(json.dumps({"rows": len(rows), "checks": checks,
                      "classes": classes, "errors": errors},
                     indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
