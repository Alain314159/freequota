#!/usr/bin/env python3
"""Diff determinista por campos + veto + IA solo al final con cita.

Reglas duras del encargo en sombra:
- Gemini/IA nunca descarta solo un diff de precio/límite (veto
  determinista en código, no en el prompt).
- IA solo sobre diff limpio de zona sin diff de campo, con cita
  literal verificada como substring exacto de la fuente.
- Tarjeta unknown si no se dice; unknown contra conocido no es
  cambio, es hueco de extracción.
- Sin autoridad: esto clasifica para revisión, no publica nada.
"""
import re

from extract import verify_citation
from schema import UNKNOWN, SHUTDOWN_RE, money_monthly

FIELD_ORDER = ("free_plan_exists", "paid_from", "price_points",
               "card_required", "trial_days", "limits")


def _money_key(money):
    if not isinstance(money, dict):
        return None
    monthly = money_monthly(money)
    amount = monthly if monthly is not None else money.get("amount")
    return (round(amount, 2) if amount is not None else None,
            money.get("currency"), "month" if monthly is not None
            else money.get("period"))


def _limits_key(limits):
    return sorted((l["metric"], l["value"], l["period"])
                  for l in limits or [])


def diff_fields(old, new, unknown_to_known=False):
    """Diff por campos normalizados. Solo conocido->conocido distinto.

    Devuelve [{field, old, new, severity}] severity high para
    free/precio/límite/tarjeta/trial: todo campo del esquema es
    señal de plan, no texto.
    """
    diffs = []
    for field in FIELD_ORDER:
        o, n = old.get(field, UNKNOWN), new.get(field, UNKNOWN)
        # Transiciones de riesgo aunque antes hubiera silencio:
        # aparece «card required» o «no free plan» explícito. Es
        # señal a verificar por humano, no ruido de extracción.
        if o is UNKNOWN and ((field == "card_required" and n is True)
                             or (field == "free_plan_exists"
                                 and n is False)):
            diffs.append({"field": field, "old": o, "new": n,
                          "severity": "high",
                          "note": "explicit risk signal appeared"})
            continue
        if o is UNKNOWN and n is not UNKNOWN and n is not None \
                and unknown_to_known and field in (
                    "free_plan_exists", "paid_from", "card_required",
                    "trial_days"):
            # Dato publicado incompleto que la página sí dice:
            # revisión de datos, no cambio fechado.
            diffs.append({"field": field, "old": o, "new": n,
                          "severity": "medium",
                          "note": "published incomplete, page states it"})
            continue
        if o is UNKNOWN or n is UNKNOWN or o is None or n is None:
            continue
        if field == "price_points":
            if o and n and set(o) != set(n):
                diffs.append({"field": field, "old": o, "new": n,
                              "severity": "high"})
        elif field == "paid_from":
            if _money_key(o) != _money_key(n):
                diffs.append({"field": field, "old": o, "new": n,
                              "severity": "high"})
        elif field == "limits":
            ok, nk = _limits_key(o), _limits_key(n)
            # Solo avisar si una métrica presente en ambos cambia de
            # valor/periodo, o desaparece una métrica antes presente:
            # límites nuevos detectados pueden ser mejor extracción.
            # Varios valores por métrica (planes distintos): conjuntos,
            # nunca un mapa que sobrescribe. Cambia si un valor viejo
            # desaparece del conjunto nuevo.
            from collections import Counter, defaultdict
            old_map, new_map = defaultdict(Counter), defaultdict(Counter)
            for m, v, p in ok:
                old_map[(m, p)][v] += 1
            for m, v, p in nk:
                new_map[(m, p)][v] += 1
            changed = {k: (sorted(old_map[k].elements()),
                           sorted(new_map.get(k, Counter()).elements()))
                       for k in old_map
                       if old_map[k] - new_map.get(k, Counter())}
            if changed:
                diffs.append({"field": field, "old": o, "new": n,
                              "changed": {f"{m}/{p}": v for (m, p), v
                                          in changed.items()},
                              "severity": "high"})
        elif o != n:
            diffs.append({"field": field, "old": o, "new": n,
                          "severity": "high"})
    return diffs


def classify(old_capture, new_capture, published=None):
    """Clasifica un servicio: high/medium/low/health/unchanged.

    old_capture/new_capture: dicts de extract (zone_hash, zone_text,
    fields) o None. published: campos publicados parseados o None.
    """
    if new_capture is None or new_capture.get("fetch_error"):
        return {"class": "health", "reason": "fetch failed/blocked",
                "field_diffs": [], "published_diffs": []}
    if new_capture.get("blocked"):
        return {"class": "health", "reason": "challenge/blocked",
                "field_diffs": [], "published_diffs": []}
    new_fields = new_capture.get("fields") or {}
    field_diffs, published_diffs = [], []
    if old_capture:
        field_diffs = diff_fields(old_capture.get("fields") or {},
                                  new_fields)
    if published:
        published_diffs = diff_fields(published, new_fields,
                                      unknown_to_known=True)
    zone_changed = bool(old_capture) and \
        old_capture.get("zone_hash") != new_capture.get("zone_hash")
    shutdown = bool(SHUTDOWN_RE.search(new_capture.get("zone_text") or "")
                    and not SHUTDOWN_RE.search(
                        (old_capture or {}).get("zone_text") or ""))
    if shutdown and zone_changed:
        return {"class": "high", "reason": "shutdown/closure language",
                "field_diffs": field_diffs,
                "published_diffs": published_diffs, "shutdown": True}
    if field_diffs:
        return {"class": "high", "reason": "field diff vs previous capture",
                "field_diffs": field_diffs,
                "published_diffs": published_diffs}
    if published_diffs:
        # Contra lo publicado no es «cambió hoy»: puede ser extracción
        # imperfecta o dato viejo. Clase propia para revisión de
        # datos, no aviso high de cambio. Solo free que desaparece o
        # tarjeta que pasa a exigirse contra lo publicado es high.
        risky = [d for d in published_diffs
                 if (d["field"] == "free_plan_exists" and d["new"] is False)
                 or (d["field"] == "card_required" and d["new"] is True
                     and d["old"] is False)]
        if risky:
            return {"class": "high",
                    "reason": "published free/card contradicted by page",
                    "field_diffs": [], "published_diffs": published_diffs}
    if zone_changed:
        # Puerta de señal: cambio de zona sin token precio/límite/
        # free/tarjeta/trial en las líneas cambiadas, o reordenación
        # pura, es digest low, no cola. Medium queda para diff de
        # zona con señal que la IA puede juzgar con cita.
        diff = zone_diff_lines((old_capture or {}).get("zone_text"),
                               new_capture.get("zone_text"), limit=200)
        if _is_reorder_only(diff) or not diff_has_price_limit_signal(diff):
            if published_diffs:
                return {"class": "published_mismatch",
                        "reason": "zone churn quiet, but published data "
                                  "incomplete/contradicted",
                        "field_diffs": [],
                        "published_diffs": published_diffs}
            return {"class": "low",
                    "reason": "pricing-zone churn without price/limit "
                              "signal in changed lines",
                    "field_diffs": [],
                    "published_diffs": published_diffs}
        return {"class": "medium", "reason": "pricing-zone text changed, "
                "no field diff", "field_diffs": [],
                "published_diffs": published_diffs}
    if published_diffs:
        return {"class": "published_mismatch",
                "reason": "extracted fields differ from published data "
                          "(data review, not a dated change)",
                "field_diffs": [], "published_diffs": published_diffs}
    if old_capture and old_capture.get("text_hash") and \
            new_capture.get("text_hash") and \
            old_capture["text_hash"] != new_capture["text_hash"]:
        return {"class": "low", "reason": "change outside pricing zone",
                "field_diffs": [], "published_diffs": []}
    return {"class": "unchanged", "reason": "zone and fields identical",
            "field_diffs": [], "published_diffs": []}


def can_ai_dismiss(classification):
    """Veto determinista: IA solo puede descartar medium sin campos.

    Nunca high, nunca diff precio/límite/free/tarjeta/trial, nunca
    shutdown. Esto va en código aunque el modelo diga probable-noise.
    """
    if classification.get("class") != "medium":
        return False
    if classification.get("field_diffs") or \
            classification.get("published_diffs"):
        return False
    if classification.get("shutdown"):
        return False
    return True


def build_ai_prompt(service, old_zone, new_zone, classification):
    """Prompt IA solo al final, sobre diff limpio con cita obligatoria.

    No se llama a ningún modelo en la sombra sin clave/presupuesto:
    esto prepara y valida; el llamador decide con el veto delante.
    """
    if not can_ai_dismiss(classification):
        return None
    return (
        "Clasifica el cambio de texto en la zona de precios. "
        "Responde solo JSON {\"verdict\":\"real|noise|uncertain\","
        "\"reason\":\"...\",\"quote\":\"cita literal exacta del texto "
        "nuevo\"}. Sin cita literal exacta, verdict debe ser uncertain. "
        "Un intercambio de valores entre planes es real, no ruido.\n"
        f"Servicio: {service.get('id')} free_tier publicado: "
        f"{service.get('free_tier')}\n--- ZONA ANTES ---\n"
        f"{(old_zone or '')[:3000]}\n--- ZONA AHORA ---\n"
        f"{(new_zone or '')[:3000]}")


def validate_ai_verdict(verdict, new_zone, classification):
    """Valida veredicto IA: esquema + cita substring + veto.

    Devuelve (aceptado, motivo). Un probable-noise sin cita válida o
    contra el veto se degrada a uncertain: nunca descarta.
    """
    if not isinstance(verdict, dict):
        return False, "verdict not an object"
    if verdict.get("verdict") not in ("real", "noise", "uncertain"):
        return False, "verdict outside schema"
    if verdict["verdict"] == "noise":
        if not can_ai_dismiss(classification):
            return False, "deterministic veto: field/price/limit diff"
        if not verify_citation(verdict.get("quote") or "", new_zone):
            return False, "quote is not a literal substring of source"
    return True, "ok"


def zone_diff_lines(old_zone, new_zone, limit=30):
    old_lines = set((old_zone or "").splitlines())
    new_lines = set((new_zone or "").splitlines())
    removed = sorted(old_lines - new_lines)[:limit]
    added = sorted(new_lines - old_lines)[:limit]
    return {"removed": removed, "added": added,
            "removed_count": len(old_lines - new_lines),
            "added_count": len(new_lines - old_lines)}


_PRICE_LIMIT_TOKEN = re.compile(
    r"[$€£]\s?\d|\bfree\b|\bcredits?\b|\brequests?\b|\btokens?\b|"
    r"\blimit\b|\bquota\b|\bcard\b|\btrial\b", re.I)


def diff_has_price_limit_signal(diff):
    text = " ".join((diff.get("removed") or []) + (diff.get("added") or []))
    return bool(_PRICE_LIMIT_TOKEN.search(text))


def _is_reorder_only(diff):
    """Mismo multiconjunto de tokens, solo orden: ruido probado.

    Veto: si hay dígitos/precio en lo cambiado, un swap de valores
    entre planes tiene el mismo multiconjunto y es cambio real.
    """
    from collections import Counter
    removed = " ".join(diff.get("removed") or [])
    added = " ".join(diff.get("added") or [])
    if not removed or not added:
        return False
    if any(ch.isdigit() for ch in removed + added):
        return False
    if _PRICE_LIMIT_TOKEN.search(removed + " " + added):
        return False
    return Counter(removed.lower().split()) == \
        Counter(added.lower().split())
