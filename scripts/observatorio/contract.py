#!/usr/bin/env python3
"""Contrato de salida del observatorio como principal.

No clasifica: mapea evidencia ya clasificada a colas estables para
el frente FreeQuota. Cambiar este mapeo no cambia reglas del examen;
cambiar compare/extract/schema sí y reinicia el examen.

Colas:
- cola-principal.json: high/medium, avisos de cambio a triaje humano.
- cola-datos.json: published_mismatch, backlog de datos, no cambio.
- cola-health.json: health/blocked/error/js_needed.
low/unchanged no entran: quedan en evidencia para auditoría.
Sin autopublicación: ningún item trae instrucción de aplicar.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data-sombra"
SCHEMA_VERSION = 1


def best_signal(row):
    signals = row.get("signals") or []
    return signals[0] if signals else None


def to_item(row, run_id):
    capture = row.get("capture") or {}
    fields = capture.get("fields") or {}
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "service_id": row.get("service_id"),
        "class": row.get("class"),
        "reason": row.get("reason"),
        "baseline": row.get("baseline"),
        "field_diffs": row.get("field_diffs") or [],
        "published_diffs": row.get("published_diffs") or [],
        "evidence": (fields.get("evidence") or {}),
        "zone_diff": row.get("zone_diff"),
        "best_signal": best_signal(row),
        "second_capture": row.get("second_capture"),
        "ai_eligible": bool(row.get("ai_eligible")),
        "ai_called": False,
        "fetch": {k: (row.get("fetch") or {}).get(k) for k in (
            "status", "final_url", "etag", "last_modified",
            "not_modified", "blocked", "error")},
        "action": "human_triage",
        "autopublish": False,
    }


def build_queues(rows, run_id):
    queues = {"principal": [], "datos": [], "health": []}
    for row in rows:
        cls = row.get("class")
        if cls in ("high", "medium"):
            queues["principal"].append(to_item(row, run_id))
        elif cls == "published_mismatch":
            queues["datos"].append(to_item(row, run_id))
        elif cls == "health":
            queues["health"].append(to_item(row, run_id))
    order = {"high": 0, "medium": 1}
    queues["principal"].sort(
        key=lambda i: (order.get(i["class"], 9), i["service_id"] or ""))
    return queues


def main(argv=None):
    argv = argv or sys.argv[1:]
    evidence = Path(argv[0]) if argv else sorted(
        OUT.glob("evidencia-*.jsonl"))[-1]
    run_id = evidence.stem.replace("evidencia-", "")
    rows = [json.loads(l) for l in evidence.read_text().splitlines() if l]
    queues = build_queues(rows, run_id)
    names = {"principal": "cola-principal.json",
             "datos": "cola-datos.json", "health": "cola-health.json"}
    for key, name in names.items():
        (OUT / name).write_text(json.dumps(
            {"schema_version": SCHEMA_VERSION, "run_id": run_id,
             "count": len(queues[key]), "items": queues[key]},
            indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: len(v) for k, v in queues.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
