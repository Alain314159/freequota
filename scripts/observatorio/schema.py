#!/usr/bin/env python3
"""Esquema estable de campos de pricing + normalización determinista.

Observatorio en sombra (2026-12-29): sin autoridad, no edita
services.json, no autopublica. Tarjeta = "unknown" si la página no lo
dice: la ausencia de mención nunca es «sin tarjeta».
Stdlib only, para poder correr igual en la VM y en GitHub Actions.
"""
import re

UNKNOWN = "unknown"

MONEY_RE = re.compile(
    r"(?P<cur>US\$|\$|€|£|USD|EUR|GBP)\s?(?P<amt>\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
    r"|(?P<amt2>\d+(?:[.,]\d{1,2})?)\s?(?P<cur2>USD|EUR|GBP|dollars?|euros?)",
    re.I)
PERIOD_RE = re.compile(
    r"(/|per\s+|a\s+)(mo|month|monthly|yr|year|yearly|annual|annually)\b"
    r"|\b(monthly|yearly|annually|per month|per year|/month|/year|/mo|/yr)\b",
    re.I)
LIMIT_RE = re.compile(
    r"(?P<val>\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s?(?P<mult>[kKmMbB])?\+?\s*"
    r"(?P<unit>credits?|requests?|tokens?|api calls?|calls?|generations?|"
    r"images?|videos?|minutes?|hours?|seconds?|words?|characters?|"
    r"projects?|users?|seats?|members?|gb|mb|tb|storage|bandwidth|"
    r"documents?|files?|tasks?|queries|messages?|emails?|rows?|"
    r"records?|websites?|apps?|channels?|posts?|downloads?)\b"
    r"(?P<period>\s*(?:/|per\s+)(?:day|month|week|year|mo|yr)\b)?",
    re.I)
TRIAL_RE = re.compile(
    r"(\d{1,3})[-\s]day(?:s)?\s+(?:free\s+)?trial"
    r"|free trial[^.\n]{0,30}?(\d{1,3})\s+days?"
    r"|trial[^.\n]{0,20}?(\d{1,3})\s+days?",
    re.I)
CARD_FALSE_RE = re.compile(
    r"no (?:credit )?card required|without (?:a )?(?:credit )?card|"
    r"no card needed|credit card not required", re.I)
CARD_TRUE_RE = re.compile(
    r"(?:credit )?card required|card is required|"
    r"requires? (?:a )?(?:credit )?card", re.I)
FREE_PLAN_RE = re.compile(
    r"\bfree (?:plan|tier|forever|account)\b|\bfree forever\b|"
    r"\$\s?0(?:[.,]00)?\s*(?:/|per\s+)?(?:mo|month)?\b[^.\n]{0,40}\bfree\b|"
    r"\bfree\b[^.\n]{0,40}\$\s?0\b", re.I)
NO_FREE_RE = re.compile(
    r"no free (?:plan|tier)|free trial only|trial only|"
    r"no free version", re.I)
SHUTDOWN_RE = re.compile(
    r"\bshut\w*|\bclosing\b|\bclosure\b|\bdiscontinu\w*|\bsunset\w*|"
    r"end of life|no longer (?:available|offered|free)|"
    r"\bceas\w+ operations?\b|export your data", re.I)

_CURRENCY = {"$": "USD", "us$": "USD", "usd": "USD", "dollar": "USD",
             "dollars": "USD", "€": "EUR", "eur": "EUR", "euro": "EUR",
             "euros": "EUR", "£": "GBP", "gbp": "GBP"}
_MULT = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}


def parse_amount(raw):
    """'1,000' / '1.000' / '9,99' / '20' -> float. None si no parsea."""
    if raw is None:
        return None
    s = str(raw).strip().replace(" ", "")
    try:
        if re.fullmatch(r"0[.,]\d+", s):
            return float(s.replace(",", "."))
        if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
            return float(re.sub(r"[.,]", "", s))
        if "," in s and "." in s:
            # 1,000.50 (en) o 1.000,50 (es): el último separador manda.
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
            return float(s)
        if "," in s:
            head, _, tail = s.partition(",")
            return float(head + "." + tail) if len(tail) != 3 else float(head + tail)
        return float(s)
    except ValueError:
        return None


def norm_period(text):
    if not text:
        return UNKNOWN
    t = text.lower()
    if re.search(r"mo|month", t):
        return "month"
    if re.search(r"yr|year|annual", t):
        return "year"
    if "day" in t:
        return "day"
    if "week" in t:
        return "week"
    return UNKNOWN


def parse_money(text):
    """Primer importe con moneda en el texto -> dict o None."""
    if not text:
        return None
    m = MONEY_RE.search(text)
    if not m:
        return None
    amt = parse_amount(m.group("amt") or m.group("amt2"))
    cur_raw = (m.group("cur") or m.group("cur2") or "").lower()
    if amt is None:
        return None
    window = text[m.start():m.end() + 40]
    period = norm_period(window)
    # Precio anual facturado: guardar periodo tal cual se dice; la
    # comparación normaliza a mensual solo si ambos lados lo permiten.
    return {"amount": amt, "currency": _CURRENCY.get(cur_raw, UNKNOWN),
            "period": period, "raw": m.group(0)}


def money_monthly(money):
    """Importe mensual equivalente o None si no se puede normalizar."""
    if not money or money.get("amount") is None:
        return None
    if money.get("period") == "month":
        return money["amount"]
    if money.get("period") == "year":
        return round(money["amount"] / 12, 4)
    return None


def parse_limits(text, limit=40):
    """Límites (valor+unidad+periodo) con su fragmento literal."""
    out, seen = [], set()
    if not text:
        return out
    for m in LIMIT_RE.finditer(text):
        val = parse_amount(m.group("val"))
        if val is None:
            continue
        if m.group("mult"):
            val *= _MULT[m.group("mult").lower()]
        unit = m.group("unit").lower().rstrip("s")
        if unit in ("api call",):
            unit = "api_call"
        period = norm_period(m.group("period") or "")
        # Contexto de periodo en la misma línea si el regex no lo cogió.
        if period == UNKNOWN:
            line_start = text.rfind("\n", 0, m.start()) + 1
            line_end = text.find("\n", m.end())
            line = text[line_start:line_end if line_end != -1 else len(text)]
            pm = re.search(r"(?:/|per\s+)(day|month|week|year|mo|yr)\b", line, re.I)
            if pm:
                period = norm_period(pm.group(1))
        key = (unit, val, period)
        if key in seen:
            continue
        seen.add(key)
        out.append({"metric": unit, "value": val, "unit": unit,
                    "period": period, "raw": m.group(0).strip()})
        if len(out) >= limit:
            break
    return out


def parse_trial_days(text):
    if not text:
        return UNKNOWN
    m = TRIAL_RE.search(text)
    if not m:
        return UNKNOWN
    for g in m.groups():
        if g:
            return int(g)
    return UNKNOWN


def parse_card_required(text):
    """True / False / UNKNOWN. Ausencia de mención = UNKNOWN, siempre."""
    if not text:
        return UNKNOWN
    if CARD_FALSE_RE.search(text):
        return False
    if CARD_TRUE_RE.search(text):
        return True
    return UNKNOWN


def parse_free_plan(text):
    """True / False / UNKNOWN desde texto de zona de precios."""
    if not text:
        return UNKNOWN
    if NO_FREE_RE.search(text):
        return False
    if FREE_PLAN_RE.search(text):
        return True
    return UNKNOWN


def published_fields(service):
    """Campos publicados en services.json, parseados al mismo esquema.

    Solo lectura: esto nunca escribe services.json. Lo que el registro
    no dice queda UNKNOWN (paid_from falta en 97, card en 295...).
    """
    card = service.get("card_required")
    expires = str(service.get("expires") or "")
    trial = parse_trial_days(expires) if "trial" in expires.lower() else UNKNOWN
    if trial == UNKNOWN:
        m = re.search(r"trial\s+(\d{1,3})\s+days?", expires, re.I)
        trial = int(m.group(1)) if m else UNKNOWN
    return {
        "free_plan_exists": bool(service.get("has_free_tier"))
        if service.get("has_free_tier") is not None else UNKNOWN,
        "paid_from": parse_money(service.get("paid_from") or "") or UNKNOWN,
        "card_required": card if isinstance(card, bool) else UNKNOWN,
        "trial_days": trial,
        "limits": parse_limits(service.get("free_tier") or ""),
        "free_tier_text": service.get("free_tier") or "",
        "verified_at": service.get("verified_at"),
    }


def empty_fields():
    return {"free_plan_exists": UNKNOWN, "paid_from": UNKNOWN,
            "card_required": UNKNOWN, "trial_days": UNKNOWN,
            "limits": [], "plans": []}
