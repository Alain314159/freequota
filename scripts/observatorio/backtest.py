#!/usr/bin/env python3
"""Backtest honesto 24-29 dic: observatorio vs bot actual, vía git.

Fuentes en solo lectura: historial git de snapshots/pending-flags/
triage-log/changes/bot-status en las corridas diarias (commits
«chore: daily free-tier re-check»). Escribe solo en data-sombra/.

Qué es reconstruible y qué no:
- Snapshot par día a día: sí, texto completo viejo y nuevo cuando el
  bot avanzó el snapshot (sin cambio, ruido probado, reversión).
- Flags pendientes: PARCIAL. El snapshot queda retenido y el texto
  nuevo completo nunca se guardó; solo diff exacto (a veces truncado)
  y excerpts. Se reconstruye una pseudo-zona aplicando las líneas
  +/- del diff a la zona vieja y se marca la calidad: completo /
  truncado-sin-señal-omitida / truncado-con-señal. Un truncado sin
  diff de campo es incierto, no ruido probado.
- Etiquetas: triage-log posterior por (service_id,new_hash):
  manual-real-applied/manual-real = real; manual-noise = ruido;
  ai/auto-dismissed/advanced = ruido probado por reglas/IA (más
  débil que manual); sin etiqueta posterior = incierto, no se inventa.
  changes.json corrobora reales aplicados por servicio+fecha.
- Recall de servicios «ok» no es medible: nadie auditó una muestra
  de no-avisos esos días. Se declara, no se estima.
"""
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "data-sombra"
sys.path.insert(0, str(HERE))

from compare import classify  # noqa: E402
from extract import fields_from_text, fields_from_zone, sha  # noqa: E402
from schema import published_fields  # noqa: E402

# Corridas re-check 23-29 dic (23 = baseline), en orden git.
COMMITS = ["aa8de66", "a5437d0", "62bef73", "5f8df71", "f9952b5",
           "32c1264", "29b96f2", "23181c0", "0722dd1", "9f1a9a3",
           "a2b2754", "9d2ac94"]


def git_show(commit, path):
    out = subprocess.run(["git", "show", f"{commit}:{path}"],
                         cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        return None
    try:
        return json.loads(out.stdout)
    except ValueError:
        return None


def labels_from_log(triage_log, changes):
    """(service_id,new_hash) -> (etiqueta, fuerza). Manual manda."""
    labels = {}
    strength = {"manual-real-applied": ("real", 3),
                "manual-real": ("real", 3),
                "manual-noise": ("noise", 3),
                "ai-dismissed-noise": ("noise", 2),
                "auto-dismissed-noise": ("noise", 2),
                "auto-advanced-noise": ("noise", 2)}
    for entry in triage_log or []:
        action = entry.get("action")
        if action not in strength or not entry.get("new_hash"):
            continue
        key = (entry.get("service_id"), entry["new_hash"])
        label, power = strength[action]
        if key not in labels or power > labels[key][1]:
            labels[key] = (label, power, action)
    return labels


def pseudo_new_zone(old_zone, flag):
    """Aplica líneas +/- del diff exacto a la zona vieja.

    Devuelve (zona_pseudo, calidad). Calidad: complete /
    truncated_no_omitted_signal / truncated_omitted_signal / legacy.
    """
    diff = flag.get("diff_snippet") or ""
    removed, added = [], []
    for line in diff.splitlines():
        if line.startswith("- ") and not line.startswith("---"):
            removed.append(line[2:].strip().lower())
        elif line.startswith("+ ") and not line.startswith("+++"):
            added.append(line[2:].strip().lower())
    old_lines = (old_zone or "").splitlines()
    removed_set = set(removed)
    kept = [l for l in old_lines if l.strip().lower() not in removed_set]
    pseudo = "\n".join(kept + added)
    if flag.get("diff_format") != "exact-canonical-v1":
        quality = "legacy"
    elif flag.get("diff_truncated") is False:
        quality = "complete"
    elif flag.get("omitted_signal") is False:
        quality = "truncated_no_omitted_signal"
    else:
        quality = "truncated_omitted_signal"
    return pseudo, quality


def observatory_verdict(old_text, flag, published=None):
    """Veredicto observatorio sobre un flag del bot reconstruido."""
    old_cap = fields_from_text(old_text or "")
    old_cap["text_hash"] = sha((old_text or "").lower())
    pseudo, quality = pseudo_new_zone(old_cap["zone_text"], flag)
    new_cap = {"zone_text": pseudo, "zone_hash": sha(pseudo.lower()),
               "zone_chars": len(pseudo),
               "fields": fields_from_zone(pseudo, []),
               "text_hash": sha(pseudo.lower())}
    verdict = classify(old_cap, new_cap, published=published)
    # Truncado con señal omitida y sin diff de campo: incierto.
    if quality in ("truncated_omitted_signal", "legacy") \
            and verdict["class"] in ("low", "unchanged", "medium"):
        verdict = {**verdict, "class": "uncertain",
                   "reason": f"reconstruction {quality}: cannot prove"}
    return verdict, quality


def main():
    triage_log = git_show("HEAD", "data/triage-log.json") or \
        json.loads((ROOT / "data/triage-log.json").read_text())
    changes = json.loads((ROOT / "data/changes.json").read_text())
    labels = labels_from_log(triage_log, changes)
    change_keys = {(c.get("service_id"), c.get("date")) for c in changes}

    runs = []
    for commit in COMMITS:
        status = git_show(commit, "data/bot-status.json") or {}
        runs.append({
            "commit": commit, "date": status.get("date"),
            "flagged_today": status.get("flagged_today"),
            "pending_total": status.get("pending_total"),
            "ai_status": status.get("ai_label_status"),
            "ai_dismissed": status.get("ai_dismissed_today"),
            "snapshots": git_show(commit, "data/snapshots.json") or {},
            "pending": git_show(commit, "data/pending-flags.json") or [],
            "services": {s["id"]: s for s in
                         git_show(commit, "data/services.json") or []},
        })

    # Flags únicos por (servicio,new_hash), primera vez que aparecen
    # en una corrida 24-29, con su snapshot retenido de esa corrida.
    seen_flags = {}
    for run in runs[1:]:
        for flag in run["pending"]:
            key = (flag.get("service_id"), flag.get("new_hash"))
            if key in seen_flags or not flag.get("new_hash"):
                continue
            snap = run["snapshots"].get(flag["service_id"]) or {}
            seen_flags[key] = {"date": run["date"], "commit": run["commit"],
                               "flag": flag, "old_text": snap.get("text") or "",
                               "service": run["services"].get(flag["service_id"])}
    flag_rows = []
    for (sid, new_hash), item in seen_flags.items():
        published = published_fields(item["service"]) \
            if item.get("service") else None
        verdict, quality = observatory_verdict(item["old_text"],
                                               item["flag"], published)
        label, power, action = labels.get((sid, new_hash),
                                          ("uncertain", 0, None))
        if label == "uncertain" and (sid, item["date"]) in change_keys:
            label, power, action = "real", 2, "changes.json"
        flag_rows.append({
            "service_id": sid, "new_hash": new_hash, "date": item["date"],
            "bot_change_class": item["flag"].get("change_class"),
            "observatory_class": verdict["class"],
            "field_diffs": [d["field"] for d in verdict["field_diffs"]],
            "reconstruction": quality, "label": label,
            "label_action": action, "label_strength": power})

    # Pares de snapshots entre corridas consecutivas: cambios que el
    # bot NO dejó en cola (avanzó snapshot). Observatorio sobre texto
    # completo viejo->nuevo; etiqueta por hash nuevo si existe.
    pair_rows = []
    for prev, run in zip(runs, runs[1:]):
        for sid, snap in run["snapshots"].items():
            old = prev["snapshots"].get(sid) or {}
            if not snap.get("text") or not old.get("text"):
                continue
            if snap.get("hash") == old.get("hash"):
                continue
            if sid in {p.get("service_id") for p in run["pending"]}:
                continue
            old_cap = fields_from_text(old["text"])
            old_cap["text_hash"] = sha(old["text"].lower())
            new_cap = fields_from_text(snap["text"])
            new_cap["text_hash"] = sha(snap["text"].lower())
            verdict = classify(old_cap, new_cap, published=published)
            label, power, action = labels.get(
                (sid, snap.get("hash")), ("uncertain", 0, None))
            pair_rows.append({
                "service_id": sid, "date": run["date"],
                "observatory_class": verdict["class"],
                "field_diffs": [d["field"] for d in verdict["field_diffs"]],
                "label": label, "label_action": action})

    def metrics(rows):
        labelled = [r for r in rows if r["label"] in ("real", "noise")]
        real = [r for r in labelled if r["label"] == "real"]
        noise = [r for r in labelled if r["label"] == "noise"]
        alert = ("high", "medium")
        real_caught = [r for r in real
                       if r["observatory_class"] in alert]
        real_missed = [r for r in real
                       if r["observatory_class"] in ("low", "unchanged")]
        real_uncertain = [r for r in real
                          if r["observatory_class"] == "uncertain"]
        noise_avoided = [r for r in noise
                         if r["observatory_class"] in
                         ("low", "unchanged", "published_mismatch")]
        noise_alerted = [r for r in noise
                         if r["observatory_class"] in alert]
        noise_uncertain = [r for r in noise
                           if r["observatory_class"] == "uncertain"]
        alerts_labelled = len(real_caught) + len(noise_alerted)
        return {
            "total": len(rows), "labelled": len(labelled),
            "real": len(real), "noise": len(noise),
            "uncertain_label": len(rows) - len(labelled),
            "observatory_classes": dict(Counter(
                r["observatory_class"] for r in rows)),
            "real_caught_high_medium": len(real_caught),
            "real_caught_high": sum(1 for r in real
                                    if r["observatory_class"] == "high"),
            "real_missed_quiet": len(real_missed),
            "real_uncertain_reconstruction": len(real_uncertain),
            "noise_avoided_quiet": len(noise_avoided),
            "noise_still_alerted": len(noise_alerted),
            "noise_uncertain_reconstruction": len(noise_uncertain),
            "queue_precision_labelled_alerts": round(
                len(real_caught) / alerts_labelled, 4)
            if alerts_labelled else None,
            "recall_labelled_real": round(
                len(real_caught) / len(real), 4) if real else None,
            "noise_avoidance_rate": round(
                len(noise_avoided) / len(noise), 4) if noise else None,
            "published_mismatch_real": sum(
                1 for r in real
                if r["observatory_class"] == "published_mismatch"),
            "published_mismatch_noise": sum(
                1 for r in noise
                if r["observatory_class"] == "published_mismatch"),
            "missed_examples": [r["service_id"] for r in real_missed][:15],
            "noise_alerted_examples": [r["service_id"]
                                       for r in noise_alerted][:15],
        }

    by_day = {}
    for date in sorted({r["date"] for r in runs[1:] if r["date"]}):
        day_runs = [r for r in runs[1:] if r["date"] == date]
        day_flags = [r for r in flag_rows if r["date"] == date]
        day_pairs = [r for r in pair_rows if r["date"] == date]
        by_day[date] = {
            "bot_runs": [{"commit": r["commit"],
                          "flagged_today": r["flagged_today"],
                          "pending_total": r["pending_total"],
                          "ai_status": r["ai_status"],
                          "ai_dismissed": r["ai_dismissed"]}
                         for r in day_runs],
            "bot_flagged_last_run": day_runs[-1]["flagged_today"],
            "bot_pending_last_run": day_runs[-1]["pending_total"],
            "unique_flags_first_seen": len(day_flags),
            "flags_metrics": metrics(day_flags),
            "snapshot_pairs_unflagged": metrics(day_pairs),
        }

    report = {
        "window": "2026-12-24..2026-12-29",
        "method": "git re-check commits; flags reconstructed from exact "
                  "diff onto held snapshot zone; snapshot pairs full text",
        "caveats": [
            "new page text for flagged services was never stored: "
            "reconstruction partial, truncated+omitted-signal = uncertain",
            "labels only where triage-log/changes prove them; rest uncertain",
            "ai/auto-dismissed labels weaker than manual",
            "recall on bot-ok services not measurable: no audited sample",
            "observatory extractor on snapshot text, not live HTML: "
            "no JSON-LD/embedded/API/ETag/RSS in backtest",
            "multiple bot runs some days (dispatch+triage): unique "
            "flags deduped by service+new_hash, first seen date",
        ],
        "by_day": by_day,
        "totals_flags": metrics(flag_rows),
        "totals_snapshot_pairs": metrics(pair_rows),
        "reconstruction_quality": dict(Counter(
            r["reconstruction"] for r in flag_rows)),
        "label_actions": dict(Counter(
            str(r["label_action"]) for r in flag_rows)),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "backtest-2026-12-24-29.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    with (OUT / "backtest-flags.jsonl").open("w") as fh:
        for row in flag_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("window", "totals_flags", "totals_snapshot_pairs",
                       "reconstruction_quality", "label_actions")},
                     indent=2, ensure_ascii=False))
    for date, day in by_day.items():
        fm = day["flags_metrics"]
        print(date, "bot_last_flagged", day["bot_flagged_last_run"],
              "pending", day["bot_pending_last_run"],
              "unique_flags", day["unique_flags_first_seen"],
              "obs", fm["observatory_classes"],
              "real", fm["real"], "caught", fm["real_caught_high_medium"],
              "missed", fm["real_missed_quiet"],
              "noise", fm["noise"], "avoided", fm["noise_avoided_quiet"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
