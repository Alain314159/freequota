#!/usr/bin/env python3
"""Golden dataset 60-80 estratificado + mutaciones + métricas.

Etiquetas de plata desde services.json (lo publicado verificado por
humanos/agentes) con unknown donde el registro no dice; doble
etiquetado humano queda como tarea de revisión, no se inventa.
Mutaciones sintéticas sobre la zona congelada: subir precio, bajar
cuota, añadir tarjeta, eliminar free, solo redacción. Mide cambios
perdidos y falsos avisos antes de cualquier autopublicación.
"""
import random
import re
from collections import Counter, defaultdict

from compare import classify
from extract import fields_from_text, fields_from_zone, sha
from schema import UNKNOWN, published_fields


def select_golden(services, snapshots, pending_ids, failed_ids, n=72,
                  seed=20261229):
    """Muestra estratificada determinista: categoría x free x señal.

    Fuerza inclusión de secundarios, capados, fallos de hoy y
    pendientes del bot actual: son los estratos donde duele.
    """
    rng = random.Random(seed)
    by_id = {s["id"]: s for s in services}
    chosen = []

    def take(ids, why, cap):
        pool = [i for i in ids if i in by_id and i not in chosen]
        rng.shuffle(pool)
        for sid in pool[:cap]:
            chosen.append(sid)
            reasons[sid] = why

    reasons = {}
    secondary = [sid for sid, snap in snapshots.items()
                 if snap.get("check_kind") == "secondary"]
    capped = [sid for sid, snap in snapshots.items()
              if snap.get("text_truncated")]
    take(secondary, "secondary", 10)
    take(capped, "capped-60k", 9)
    take(sorted(failed_ids), "failed-today", 10)
    take(sorted(pending_ids), "pending-old-bot", 12)
    # Resto estratificado por categoría y has_free_tier.
    strata = defaultdict(list)
    for s in services:
        strata[(s.get("category"), bool(s.get("has_free_tier")))].append(s["id"])
    keys = sorted(strata, key=lambda k: (str(k[0]), k[1]))
    rng.shuffle(keys)
    idx = 0
    while len(chosen) < n and keys:
        key = keys[idx % len(keys)]
        pool = [i for i in strata[key] if i not in chosen]
        if pool:
            sid = rng.choice(pool)
            chosen.append(sid)
            reasons[sid] = f"stratum:{key[0]}:free={key[1]}"
        idx += 1
        if idx > n * 20:
            break
    return [{"service_id": sid, "why": reasons.get(sid, "stratum"),
             "labels": _labels(by_id[sid])} for sid in chosen[:n]]


def _labels(service):
    pub = published_fields(service)
    return {"free_plan_exists": pub["free_plan_exists"],
            "paid_from": pub["paid_from"],
            "card_required": pub["card_required"],
            "trial_days": pub["trial_days"],
            "label_source": "services.json silver labels; "
                            "unknown where registry is silent"}


def field_metrics(golden, captures):
    """Precisión/recall por campo contra etiquetas de plata.

    captures: {service_id: capture dict con fields}. Abstención
    (unknown extraído) cuenta aparte: no es acierto ni invención.
    """
    metrics = {}
    for field in ("free_plan_exists", "card_required", "trial_days",
                  "paid_from"):
        tp = fp = fn = abstain = labelled = 0
        for entry in golden:
            label = entry["labels"].get(field, UNKNOWN)
            if label is UNKNOWN:
                continue
            labelled += 1
            cap = captures.get(entry["service_id"]) or {}
            got = (cap.get("fields") or {}).get(field, UNKNOWN)
            if got is UNKNOWN or got is None:
                abstain += 1
                fn += 1
                continue
            if field == "paid_from":
                from compare import _money_key
                match = _money_key(got) == _money_key(label)
            else:
                match = got == label
            if match:
                tp += 1
            else:
                fp += 1
                fn += 1
        metrics[field] = {
            "labelled": labelled, "correct": tp, "wrong": fp,
            "abstain_unknown": abstain,
            "precision_when_answered": round(tp / (tp + fp), 4)
            if tp + fp else None,
            "recall": round(tp / labelled, 4) if labelled else None,
            "coverage_answered": round((labelled - abstain) / labelled, 4)
            if labelled else None}
    return metrics


MUTATIONS = ("price_up", "quota_down", "card_added", "free_removed",
             "wording_only")


def mutate_zone(zone_text, kind):
    """Mutación sintética determinista; None si no aplica a esta zona."""
    if not zone_text:
        return None
    if kind == "price_up":
        m = re.search(r"([$€£]\s?)(\d+(?:[.,]\d{1,2})?)"
                      r"(?=[^\n]{0,30}(?:/mo|per month|/month|monthly|"
                      r"/yr|per year|annually))", zone_text, re.I) or \
            re.search(r"([$€£]\s?)(\d+(?:[.,]\d{1,2})?)", zone_text)
        if not m or float(m.group(2).replace(",", ".")) == 0:
            return None
        old = float(m.group(2).replace(",", "."))
        new = old * 1.5 + 1
        return zone_text[:m.start()] + f"{m.group(1)}{new:.0f}" + \
            zone_text[m.end():]
    if kind == "quota_down":
        m = re.search(r"(\d[\d,]*)\s+(credits?|requests?|tokens?|"
                      r"generations?|images?|projects?)", zone_text, re.I)
        if not m:
            return None
        old = int(m.group(1).replace(",", ""))
        if old < 10:
            return None
        return zone_text[:m.start()] + f"{max(1, old // 2)} {m.group(2)}" \
            + zone_text[m.end():]
    if kind == "card_added":
        from schema import parse_card_required
        if parse_card_required(zone_text) is True:
            return None
        base = re.sub(r"no (?:credit )?card required", "card required",
                      zone_text, flags=re.I)
        if base != zone_text:
            return base
        return zone_text + "\nCredit card required to start."
    if kind == "free_removed":
        if not re.search(r"\bfree (?:plan|tier|forever)\b", zone_text, re.I):
            return None
        return re.sub(r"\bfree (?:plan|tier|forever)\b",
                      "paid plan only, no free plan", zone_text,
                      flags=re.I)
    if kind == "wording_only":
        return zone_text + "\nLoved by teams everywhere. " \
                           "Start building something great today."
    return None


def mutation_metrics(golden, captures):
    """Cambios perdidos en mutaciones + falsos avisos de redacción.

    Una mutación real debe clasificar high; wording_only no debe
    pasar de medium (si pasa a high es falso aviso de campo).
    """
    results = {}
    for kind in MUTATIONS:
        applied = detected = false_high = high_detected = 0
        missed = []
        for entry in golden:
            cap = captures.get(entry["service_id"]) or {}
            zone = cap.get("zone_text") or ""
            mutated = mutate_zone(zone, kind)
            if mutated is None or mutated == zone:
                continue
            applied += 1
            # Directo sobre la zona congelada mutada, sin re-zonificar:
            # la mutación es el cambio, no un cambio de extractor.
            new_cap = {"zone_text": mutated,
                       "zone_hash": sha(mutated.lower()),
                       "zone_chars": len(mutated),
                       "fields": fields_from_zone(mutated, []),
                       "text_hash": sha(mutated.lower())}
            old_cap = {"zone_text": zone, "zone_hash": sha(zone.lower()),
                       "text_hash": sha(zone.lower()),
                       "fields": cap.get("fields") or {}}
            verdict = classify(old_cap, new_cap, published=None)
            if kind == "wording_only":
                if verdict["class"] == "high":
                    false_high += 1
                    missed.append(entry["service_id"])
                else:
                    detected += 1
            elif verdict["class"] in ("high", "medium"):
                # Detectado como aviso; high = campo, medium = zona.
                detected += 1
                if verdict["class"] == "high":
                    high_detected += 1
            else:
                missed.append(entry["service_id"])
        results[kind] = {
            "applied": applied,
            "detected_or_correctly_quiet": detected,
            "high_detected": high_detected,
            "missed_or_false_high": applied - detected,
            "rate": round(detected / applied, 4) if applied else None,
            "high_rate": round(high_detected / applied, 4)
            if applied else None,
            "examples": missed[:10]}
    return results


def summarise_counts(values):
    return dict(Counter(values))
