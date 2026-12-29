#!/usr/bin/env python3
"""Corrida en sombra del observatorio híbrido (7-14 días, sin autoridad).

Lee services.json/snapshots.json/pending-flags.json/bot-status.json en
solo lectura. Escribe SOLO en scripts/observatorio/data-sombra/.
No edita services.json, no autopublica, no gasta, no llama a Gemini
(prepara prompts y aplica el veto; la IA va al final con cita).
Segunda captura de confirmación para candidatos high/medium.
Evidencia completa siempre: status, URL final, ETag/Last-Modified,
hash HTML, zona, campos con citas, diff de zona, también en
auto-suprimidos low/unchanged (resumen) y descartes.
"""
import argparse
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = ROOT / "data"
OUT = HERE / "data-sombra"
sys.path.insert(0, str(HERE))

from compare import build_ai_prompt, can_ai_dismiss, classify, zone_diff_lines  # noqa: E402
from extract import extract_capture, fields_from_text, sha  # noqa: E402
from fetch import fetch  # noqa: E402
from golden import field_metrics, mutation_metrics, select_golden  # noqa: E402
from schema import published_fields  # noqa: E402
from signals import best_signal, parse_feed, parse_sitemap, validate_proposal  # noqa: E402


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def atomic_write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def capture_one(service, snapshot, validators, offline):
    sid = service["id"]
    url = service.get("source_url") or service.get("url")
    if offline:
        text = (snapshot or {}).get("text") or ""
        cap = fields_from_text(text)
        cap.update({"text_chars": len(text),
                    "text_hash": sha(text.lower()), "offers": [],
                    "rss": [], "changelog_links": [], "data_attrs": [],
                    "methods": ["offline_snapshot"], "blocked": False,
                    "js_needed": not bool(cap["zone_text"]),
                    "title": ""})
        evidence = {"url": url, "final_url": url, "status": "offline",
                    "etag": None, "last_modified": None,
                    "html_hash": None, "not_modified": False,
                    "blocked": False, "error": None,
                    "conditional_sent": False}
        return sid, evidence, cap
    evidence = fetch(url, validators=validators)
    if evidence["not_modified"]:
        return sid, evidence, None
    if evidence["html"] is None:
        # Fallback secundario oficial solo si primary falla/bloquea.
        check_url = service.get("check_url")
        if check_url and check_url != url:
            second = fetch(check_url)
            if second["html"] is not None:
                second["primary_error"] = evidence["error"]
                second["signal_kind"] = "secondary_check_url"
                cap = extract_capture(second["html"], second["final_url"])
                return sid, second, cap
        return sid, evidence, None
    cap = extract_capture(evidence["html"], evidence["final_url"] or url)
    if cap["blocked"]:
        evidence["blocked"] = True
    return sid, evidence, cap


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--offline-snapshots", action="store_true",
                    help="sin red: captura desde snapshot guardado")
    ap.add_argument("--no-second-capture", action="store_true")
    ap.add_argument("--sitemap-sample", type=int, default=0,
                    help="dominios golden a sondear sitemap (solo prioriza)")
    ap.add_argument("--feed-check", type=int, default=0,
                    help="feeds RSS/changelog/GitHub a comprobar (tope)")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args(argv)
    started = time.monotonic()
    now = datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")

    services = load_json(DATA / "services.json", [])
    snapshots = load_json(DATA / "snapshots.json", {})
    pending = load_json(DATA / "pending-flags.json", [])
    bot_status = load_json(DATA / "bot-status.json", {})
    state = load_json(OUT / "estado.json", {"validators": {},
                                            "seen_zone_hashes": {},
                                            "last": {}})
    pending_ids = {p.get("service_id") for p in pending}
    failed_ids = set(bot_status.get("failed_ids") or [])

    selected = services
    if args.only:
        wanted = {s.strip() for c in args.only for s in c.split(",")}
        selected = [s for s in services if s["id"] in wanted]
    if args.limit:
        selected = selected[:args.limit]

    captures, evidences = {}, {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(capture_one, s, snapshots.get(s["id"]),
                            state["validators"].get(s["id"]),
                            args.offline_snapshots): s["id"]
                for s in selected}
        done = 0
        for fut in as_completed(futs):
            sid, evidence, cap = fut.result()
            evidences[sid] = evidence
            captures[sid] = cap
            done += 1
            if done % 100 == 0:
                print(f"captured {done}/{len(futs)}", file=sys.stderr,
                      flush=True)

    rows, registry = [], {}
    known_mismatch = set(state.get("mismatch_signatures") or [])
    for service in selected:
        sid = service["id"]
        cap, evidence = captures.get(sid), evidences.get(sid) or {}
        snap = snapshots.get(sid) or {}
        # Baseline: captura de sombra anterior si existe (mismo
        # extractor); si no, snapshot del bot actual (extractor
        # distinto: medium del día 1 es ruido de migración).
        last = state["last"].get(sid)
        if last and last.get("zone_text") is not None:
            old_cap = {"zone_text": last.get("zone_text") or "",
                       "zone_hash": last.get("zone_hash"),
                       "zone_chars": last.get("zone_chars"),
                       "fields": last.get("fields") or {},
                       "text_hash": last.get("text_hash"),
                       "baseline": "shadow_previous"}
        elif snap.get("text"):
            old_cap = fields_from_text(snap.get("text") or "")
            old_cap["text_hash"] = sha((snap.get("text") or "").lower())
            old_cap["baseline"] = "old_bot_snapshot"
        else:
            old_cap = None
        published = published_fields(service)
        if evidence.get("not_modified"):
            # 304: la señal barata dice sin cambio de HTML; se
            # reutiliza la última captura de sombra si existe.
            last = state["last"].get(sid)
            verdict = {"class": "unchanged",
                       "reason": "304 not modified (conditional GET)",
                       "field_diffs": [], "published_diffs": []}
            cap = last or cap
        elif cap is None:
            verdict = {"class": "health",
                       "reason": evidence.get("error") or "no capture",
                       "field_diffs": [], "published_diffs": []}
        else:
            verdict = classify(old_cap, cap, published)
        # Mismatch publicado conocido: backlog de datos, no re-aviso
        # diario. Solo mismatch nuevo entra en cola de datos.
        mismatch_sig = None
        if verdict["class"] == "published_mismatch":
            mismatch_sig = sid + ":" + json.dumps(
                [(d["field"], str(d.get("old"))[:80],
                  str(d.get("new"))[:80])
                 for d in verdict.get("published_diffs", [])],
                sort_keys=True)
            if mismatch_sig in known_mismatch:
                verdict = {**verdict, "class": "low",
                           "reason": "known published mismatch backlog "
                                     "(already queued once)"}
        seen = state["seen_zone_hashes"].get(sid, [])
        flip_flop = bool(cap and cap.get("zone_hash") in seen
                         and seen and seen[-1] != cap.get("zone_hash"))
        registry[sid] = best_signal(service, cap or {})
        rows.append({
            "service_id": sid, "class": verdict["class"],
            "reason": verdict["reason"],
            "field_diffs": verdict.get("field_diffs", []),
            "published_diffs": verdict.get("published_diffs", []),
            "shutdown": bool(verdict.get("shutdown")),
            "old_bot_pending": sid in pending_ids,
            "baseline": (old_cap or {}).get("baseline"),
            "flip_flop_suspect": flip_flop,
            "mismatch_signature": mismatch_sig,
            "best_signal": registry[sid][0]["kind"] if registry[sid] else None,
            "signals": registry[sid],
            "fetch": {k: evidence.get(k) for k in (
                "url", "final_url", "status", "etag", "last_modified",
                "html_hash", "html_bytes", "not_modified", "blocked",
                "error", "conditional_sent", "duration_s",
                "primary_error", "signal_kind")},
            "capture": None if cap is None else {
                k: cap.get(k) for k in (
                    "title", "text_chars", "text_hash", "zone_text",
                    "zone_chars", "zone_hash", "offers", "fields", "rss",
                    "changelog_links", "data_attrs", "methods",
                    "blocked", "js_needed")},
            "zone_diff": zone_diff_lines(
                (old_cap or {}).get("zone_text"),
                (cap or {}).get("zone_text"))
            if cap and verdict["class"] in ("high", "medium") else None,
            "ai_eligible": can_ai_dismiss(verdict),
            "ai_called": False,
        })

    # Checkpoint: evidencia parcial en disco antes de la segunda
    # captura, para que un corte no pierda la corrida entera.
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"evidencia-{run_id}.jsonl").open("w",
                                                  encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    atomic_write(OUT / "checkpoint.json",
                 {"run_id": run_id, "phase": "captured",
                  "rows": len(rows),
                  "classes": dict(Counter(r["class"] for r in rows))})
    print(f"checkpoint captured rows={len(rows)}", file=sys.stderr,
          flush=True)

    # Segunda captura de confirmación: candidatos high/medium se
    # re-descargan sin validadores; el aviso solo se confirma si el
    # diff persiste. Mata A/B y rotaciones de una sola muestra.
    second = {"attempted": 0, "confirmed": 0, "not_confirmed": 0,
              "failed": 0}
    if not args.no_second_capture and not args.offline_snapshots:
        candidates = [r for r in rows if r["class"] in ("high", "medium")]
        by_id = {s["id"]: s for s in selected}

        def confirm(row):
            service = by_id[row["service_id"]]
            url = service.get("source_url") or service.get("url")
            ev = fetch(url, validators=None)
            if ev["html"] is None:
                return row["service_id"], None, ev
            return row["service_id"], extract_capture(
                ev["html"], ev["final_url"] or url), ev

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = {pool.submit(confirm, r): r for r in candidates}
            results = {}
            for fut in as_completed(futs):
                sid, cap2, ev2 = fut.result()
                results[sid] = (cap2, ev2)
        for row in candidates:
            cap2, ev2 = results.get(row["service_id"], (None, {}))
            second["attempted"] += 1
            if cap2 is None:
                second["failed"] += 1
                row["second_capture"] = {"confirmed": None,
                                         "error": ev2.get("error")}
                continue
            same_zone = cap2["zone_hash"] == \
                (row["capture"] or {}).get("zone_hash")
            snap = snapshots.get(row["service_id"]) or {}
            last = state["last"].get(row["service_id"])
            if last and last.get("zone_text") is not None:
                old_cap = {"zone_text": last.get("zone_text") or "",
                           "zone_hash": last.get("zone_hash"),
                           "fields": last.get("fields") or {},
                           "text_hash": last.get("text_hash")}
            elif snap.get("text"):
                old_cap = fields_from_text(snap.get("text") or "")
            else:
                old_cap = None
            verdict2 = classify(old_cap, cap2,
                                published_fields(by_id[row["service_id"]]))
            confirmed = verdict2["class"] == row["class"] or \
                (row["class"] == "medium"
                 and verdict2["class"] in ("medium", "high"))
            row["second_capture"] = {
                "confirmed": bool(confirmed), "same_zone_hash": same_zone,
                "class": verdict2["class"], "zone_hash": cap2["zone_hash"],
                "status": ev2.get("status"), "etag": ev2.get("etag")}
            if confirmed:
                second["confirmed"] += 1
            else:
                second["not_confirmed"] += 1
                row["class_before_second"] = row["class"]
                row["class"] = "low"
                row["reason"] += "; second capture did not confirm (A/B?)"

    # Golden + métricas (capturas de esta corrida; offline vale igual).
    golden = select_golden(services, snapshots, pending_ids, failed_ids)
    golden_caps = {r["service_id"]: r["capture"] for r in rows
                   if r["capture"]}
    # Completar golden no seleccionado desde snapshot (sin red extra).
    for entry in golden:
        sid = entry["service_id"]
        if sid not in golden_caps and snapshots.get(sid, {}).get("text"):
            cap = fields_from_text(snapshots[sid]["text"])
            cap["methods"] = ["offline_snapshot"]
            golden_caps[sid] = cap
    metrics = {"field_metrics_silver": field_metrics(golden, golden_caps),
               "mutations": mutation_metrics(golden, golden_caps)}

    # Sitemap solo prioriza: muestra golden, nunca decide no-cambio.
    sitemap_probe = {"attempted": 0, "with_pricing_lastmod": 0,
                     "examples": []}
    if args.sitemap_sample and not args.offline_snapshots:
        domains = []
        by_id = {s["id"]: s for s in services}
        for entry in golden:
            host = urlsplit(by_id[entry["service_id"]].get(
                "source_url") or "").hostname
            if host and host not in domains:
                domains.append(host)
        hosts = domains[:args.sitemap_sample]
        sitemap_probe["attempted"] = len(hosts)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            fetched = list(pool.map(
                lambda h: (h, fetch(f"https://{h}/sitemap.xml",
                                    timeout=10, retries=0)), hosts))
        for host, ev in fetched:
            entries = parse_sitemap(ev["html"] or "") \
                if ev["html"] else []
            dated = [e for e in entries if e["lastmod"]]
            if dated:
                sitemap_probe["with_pricing_lastmod"] += 1
                if len(sitemap_probe["examples"]) < 5:
                    sitemap_probe["examples"].append(
                        {"host": host, "entries": dated[:3]})

    # Feeds RSS/changelog/GitHub: comprobar que la señal existe.
    feed_probe = {"attempted": 0, "with_entries": 0, "by_kind": {},
                  "examples": []}
    if args.feed_check and not args.offline_snapshots:
        feed_urls = []
        for row in rows:
            for sig in row["signals"]:
                if sig["kind"] in ("github_releases", "rss", "changelog") \
                        and sig["url"]:
                    feed_urls.append((row["service_id"], sig))
                    break
        targets = feed_urls[:args.feed_check]
        feed_probe["attempted"] = len(targets)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            fetched = list(pool.map(
                lambda item: (item[0], item[1],
                              fetch(item[1]["url"], timeout=10,
                                    retries=0)), targets))
        for sid, sig, ev in fetched:
            entries = parse_feed(ev["html"] or "") if ev["html"] else []
            kind_stat = feed_probe["by_kind"].setdefault(
                sig["kind"], {"attempted": 0, "with_entries": 0})
            kind_stat["attempted"] += 1
            if entries:
                feed_probe["with_entries"] += 1
                kind_stat["with_entries"] += 1
                if len(feed_probe["examples"]) < 5:
                    feed_probe["examples"].append(
                        {"service_id": sid, "kind": sig["kind"],
                         "latest": entries[0]})

    # Propuestas de gente: validar cola de entrada si existe.
    proposals_in = load_json(OUT / "propuestas-entrada.json", [])
    known = {s["id"] for s in services}
    proposals = []
    for proposal in proposals_in if isinstance(proposals_in, list) else []:
        errors = validate_proposal(proposal, known)
        proposals.append({**proposal, "status": "rejected" if errors
                          else "proposed", "errors": errors})

    counts = Counter(r["class"] for r in rows)
    high_ids = {r["service_id"] for r in rows if r["class"] == "high"}
    medium_ids = {r["service_id"] for r in rows if r["class"] == "medium"}
    summary = {
        "run_id": run_id, "generated_at": now.isoformat(),
        "shadow": True, "authority": "none: no autopublish, "
        "services.json untouched",
        "selected": len(selected), "offline": args.offline_snapshots,
        "duration_s": round(time.monotonic() - started, 1),
        "classes": dict(counts),
        "fetch": {
            "not_modified_304": sum(1 for r in rows
                                    if r["fetch"].get("not_modified")),
            "conditional_sent": sum(1 for r in rows
                                    if r["fetch"].get("conditional_sent")),
            "with_etag": sum(1 for r in rows if r["fetch"].get("etag")),
            "with_last_modified": sum(
                1 for r in rows if r["fetch"].get("last_modified")),
            "blocked": sum(1 for r in rows if r["fetch"].get("blocked")),
            "errors": sum(1 for r in rows if r["fetch"].get("error")),
            "js_needed": sum(1 for r in rows
                             if (r["capture"] or {}).get("js_needed")),
            "zone_found": sum(1 for r in rows
                              if (r["capture"] or {}).get("zone_chars")),
            "structured_offers": sum(
                1 for r in rows if (r["capture"] or {}).get("offers")),
        },
        "best_signal_kinds": dict(Counter(r["best_signal"] for r in rows)),
        "second_capture": second,
        "ai": {"eligible_medium": sum(1 for r in rows if r["ai_eligible"]),
               "called": 0,
               "why_not": "shadow sin clave/presupuesto en VM; prompt "
                          "preparado y veto determinista aplicado",
               "prompts_prepared": sum(
                   1 for r in rows if r["ai_eligible"])},
        "old_bot_comparison": {
            "bot_status_date": bot_status.get("date"),
            "old_flagged_today": bot_status.get("flagged_today"),
            "old_pending": len(pending),
            "old_coverage_headline": bot_status.get("coverage"),
            "new_high": len(high_ids), "new_medium": len(medium_ids),
            "new_high_per_100": round(100 * len(high_ids) / len(rows), 2)
            if rows else None,
            "overlap_high_with_old_pending": len(high_ids & pending_ids),
            "old_pending_not_high_new": len(pending_ids - high_ids),
            "new_high_not_in_old_pending": len(high_ids - pending_ids),
            "note": "precisión de cola real pendiente de etiquetado; "
                    "falsos avisos medibles hoy solo en golden/"
                    "mutaciones",
        },
        "golden": {"n": len(golden),
                   "strata": dict(Counter(
                       e["why"].split(":")[0] for e in golden))},
        "metrics": metrics,
        "sitemap_probe": sitemap_probe,
        "feed_probe": feed_probe,
        "people_proposals": {"received": len(proposals),
                             "proposed": sum(1 for p in proposals
                                             if p["status"] == "proposed"),
                             "rejected": sum(1 for p in proposals
                                             if p["status"] == "rejected")},
        "flip_flop_suspects": sum(1 for r in rows
                                  if r["flip_flop_suspect"]),
    }

    OUT.mkdir(parents=True, exist_ok=True)
    evidence_path = OUT / f"evidencia-{run_id}.jsonl"
    with evidence_path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    atomic_write(OUT / f"resumen-{run_id}.json", summary)
    atomic_write(OUT / "registro-senales.json", registry)
    atomic_write(OUT / "golden.json", golden)
    if proposals:
        atomic_write(OUT / "propuestas.json", proposals)
    # Estado para la próxima corrida en sombra: validadores, hashes
    # vistos (flip-flop) y última captura recortada.
    for row in rows:
        sid = row["service_id"]
        if row["fetch"].get("etag") or row["fetch"].get("last_modified"):
            state["validators"][sid] = {
                "etag": row["fetch"].get("etag"),
                "last_modified": row["fetch"].get("last_modified")}
        zone_hash = (row["capture"] or {}).get("zone_hash")
        if zone_hash:
            seen = state["seen_zone_hashes"].setdefault(sid, [])
            if zone_hash not in seen:
                seen.append(zone_hash)
                del seen[:-10]
            state["last"][sid] = {
                k: row["capture"].get(k) for k in (
                    "zone_text", "zone_chars", "zone_hash", "text_hash",
                    "fields", "methods", "offers", "rss",
                    "changelog_links")}
    state["mismatch_signatures"] = sorted(
        known_mismatch | {r["mismatch_signature"] for r in rows
                          if r.get("mismatch_signature")})
    state["last_run_id"] = run_id
    atomic_write(OUT / "estado.json", state)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"evidencia: {evidence_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
