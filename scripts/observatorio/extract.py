#!/usr/bin/env python3
"""Extracción acotada: zona de precios, JSON-LD, JSON embebido, enlaces.

Embudo (informe 2026-12-29 §11): intentar antes API/JSON interno y
JSON-LD/microdata/JSON embebido; zona pricing/main fuera de
nav/footer/banners; campos con cita literal obligatoria verificada
determinísticamente (la cita debe ser substring exacto de la fuente).
Stdlib only. No renderiza JS: marca js_needed para la minoría que
necesitaría Playwright (locale/viewport fijos, ambos toggles), y
blocked ante 403/429/challenge sin evadir.
"""
import hashlib
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from schema import (UNKNOWN, parse_card_required, parse_free_plan,
                    parse_limits, parse_money, parse_trial_days,
                    money_monthly)

SKIP_TAGS = {"script", "style", "nav", "header", "footer", "aside",
             "noscript", "svg", "iframe", "template"}
# form/button/select NO se tiran enteros como en check.py: el toggle
# mensual/anual y etiquetas de plan viven ahí. Se conserva su texto
# como línea propia; el ruido lo filtra la zona, no el extractor.
BLOCK_TAGS = {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5",
              "h6", "td", "th", "section", "article", "br", "dt", "dd",
              "figcaption", "button", "label", "option"}
PLAN_NAMES = ("free", "starter", "basic", "hobby", "personal", "plus",
              "pro", "premium", "growth", "scale", "team", "business",
              "enterprise", "standard", "advanced", "ultimate", "solo",
              "creator", "developer", "indie", "lite", "essential")
PRICE_HINT = re.compile(
    r"(\$|€|£|\bfree\b|\bplan\b|\bpricing\b|per month|/mo\b|credits?|"
    r"requests?|tokens?|limit|quota|tier|subscription|trial|"
    r"no (?:credit )?card)", re.I)
ZONE_STOP = re.compile(
    r"testimonial|what (?:our )?(?:users|customers) say|blog|"
    r"latest (?:news|articles|posts)|newsletter|faq|frequently asked",
    re.I)
CHALLENGE = ("verify you are human", "are you a robot",
             "checking your browser", "just a moment...",
             "attention required! | cloudflare",
             "enable javascript and cookies to continue")


def sha(text):
    return hashlib.sha256((text or "").encode("utf-8", "ignore")).hexdigest()


class PageParser(HTMLParser):
    """Líneas visibles + JSON-LD + JSON embebido + enlaces + meta."""

    def __init__(self, base_url=""):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.lines, self.buf, self.skip = [], [], []
        self.jsonld, self.embedded = [], []
        self.links, self.rss = [], []
        self.title, self._in_title = "", False
        self._script_type, self._script_buf = None, []
        self.data_attrs = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        style = (attr.get("style") or "").replace(" ", "").lower()
        hidden = "hidden" in attr or "display:none" in style \
            or "visibility:hidden" in style
        if tag == "title":
            self._in_title = True
        if tag == "link":
            rel = (attr.get("rel") or "").lower()
            typ = (attr.get("type") or "").lower()
            href = attr.get("href") or ""
            if href and ("alternate" in rel and ("rss" in typ or "atom" in typ
                                                 or href.endswith((".xml", ".rss", ".atom")))):
                self.rss.append(urljoin(self.base_url, href))
        if tag == "a" and attr.get("href"):
            self.links.append(urljoin(self.base_url, attr["href"]))
        for k, v in attr.items():
            if k.startswith("data-") and v and re.search(
                    r"price|plan|amount|cost", k, re.I):
                self.data_attrs.append(f"{k}={v}")
        if tag == "script" and not self.skip:
            typ = (attr.get("type") or "").lower()
            sid = (attr.get("id") or "").lower()
            if "ld+json" in typ:
                self._script_type = "jsonld"
            elif "json" in typ or sid in ("__next_data__", "__nuxt__",
                                          "__initial_state__"):
                self._script_type = "embedded"
            else:
                self._script_type = None
                self.skip.append(tag)
            self._script_buf = []
            return
        if tag in SKIP_TAGS or hidden:
            self.skip.append(tag)
            return
        if tag in BLOCK_TAGS and not self.skip:
            self._flush()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._script_type:
            raw = "".join(self._script_buf).strip()
            if raw:
                target = self.jsonld if self._script_type == "jsonld" \
                    else self.embedded
                target.append(raw[:200_000])
            self._script_type, self._script_buf = None, []
            return
        if tag in self.skip:
            while self.skip:
                if self.skip.pop() == tag:
                    break
            return
        if tag in BLOCK_TAGS and not self.skip:
            self._flush()

    def handle_data(self, data):
        if self._script_type:
            self._script_buf.append(data)
        elif self._in_title:
            self.title += data.strip() + " "
        elif not self.skip:
            self.buf.append(data)

    def _flush(self):
        line = re.sub(r"\s+", " ", " ".join(self.buf)).strip()
        self.buf = []
        if len(line) >= 2:
            self.lines.append(line)

    def finish(self):
        self._flush()
        dedup = [l for i, l in enumerate(self.lines)
                 if i == 0 or l != self.lines[i - 1]]
        return dedup


def parse_page(html, base_url=""):
    p = PageParser(base_url)
    try:
        p.feed(html or "")
        p.close()
    except Exception:
        pass
    lines = p.finish()
    return {"lines": lines, "text": "\n".join(lines),
            "jsonld": p.jsonld, "embedded": p.embedded,
            "links": p.links, "rss": sorted(set(p.rss)),
            "title": p.title.strip(), "data_attrs": p.data_attrs[:50]}


def pricing_zone(lines, max_lines=220):
    """Zona de precios: ventana densa en señales de precio/plan.

    Puntúa cada línea, toma la mejor ventana contigua y la expande a
    líneas vecinas con señal; corta en secciones blog/testimonios/FAQ
    salvo que traigan límite explícito. Devuelve (texto, índices).
    """
    if not lines:
        return "", []
    scores = []
    for line in lines:
        s = 0
        if PRICE_HINT.search(line):
            s += 2
        if re.search(r"[$€£]\s?\d", line):
            s += 3
        if line.strip().lower() in PLAN_NAMES:
            s += 3
        if ZONE_STOP.search(line) and not re.search(
                r"limit|quota|credits?|requests?", line, re.I):
            s -= 4
        scores.append(s)
    if max(scores) <= 0:
        return "", []
    # Mejor ventana de 60 líneas por suma de puntuación.
    win, best, best_start = 60, -1, 0
    running = sum(scores[:win])
    for start in range(0, max(1, len(lines) - win + 1)):
        if start:
            running += scores[start + win - 1] - scores[start - 1] \
                if start + win - 1 < len(scores) else -scores[start - 1]
        if running > best:
            best, best_start = running, start
    idx = [i for i in range(best_start, min(len(lines), best_start + win))
           if scores[i] > 0 or (0 < i < len(lines) - 1
                                and scores[i - 1] > 0 and scores[i + 1] > 0)]
    # Expandir fuera de la ventana mientras haya señal cercana.
    lo = idx[0] if idx else best_start
    hi = idx[-1] if idx else best_start
    while lo > 0 and any(scores[j] > 0 for j in range(max(0, lo - 4), lo)):
        lo -= 1
        if scores[lo] > 0:
            idx.append(lo)
    while hi < len(lines) - 1 and any(
            scores[j] > 0 for j in range(hi + 1, min(len(lines), hi + 5))):
        hi += 1
        if scores[hi] > 0:
            idx.append(hi)
    idx = sorted(set(idx))[:max_lines]
    return "\n".join(lines[i] for i in idx), idx


def _walk_json(obj, path=""):
    if isinstance(obj, dict):
        yield path, obj
        for k, v in obj.items():
            yield from _walk_json(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:50]):
            yield from _walk_json(v, f"{path}[{i}]")


def structured_offers(jsonld_raws, embedded_raws):
    """Ofertas máquina: JSON-LD Offer + JSON embebido con claves precio.

    Cada oferta lleva cita literal (fragmento del JSON crudo) y
    localizador (JSON-pointer aproximado). Sin cita no hay campo.
    """
    offers = []
    for kind, raws in (("jsonld", jsonld_raws), ("embedded_json", embedded_raws)):
        for raw in raws:
            try:
                data = json.loads(raw)
            except (ValueError, TypeError):
                continue
            for path, node in _walk_json(data):
                if not isinstance(node, dict):
                    continue
                keys = {str(k).lower() for k in node}
                price = None
                for pk in ("price", "amount", "monthlyprice", "monthly_price",
                           "priceamount", "cost"):
                    if pk in keys:
                        for k, v in node.items():
                            if str(k).lower() == pk and isinstance(
                                    v, (int, float, str)):
                                try:
                                    price = float(str(v).replace(",", ""))
                                except ValueError:
                                    price = None
                        break
                if price is None:
                    continue
                name = node.get("name") or node.get("plan") or \
                    node.get("title") or UNKNOWN
                currency = node.get("priceCurrency") or \
                    node.get("currency") or UNKNOWN
                quote = json.dumps(node, ensure_ascii=False)[:300]
                offers.append({
                    "name": str(name)[:60], "amount": price,
                    "currency": str(currency)[:8], "method": kind,
                    "locator": path or "$", "quote": quote})
                if len(offers) >= 40:
                    return offers
    return offers


def changelog_links(links, base_url=""):
    host = urlsplit(base_url).hostname or ""
    out = []
    for href in links:
        path = urlsplit(href).path.lower()
        if re.search(r"changelog|release|whats-new|what-s-new|updates", path):
            if urlsplit(href).hostname in (host, "github.com") or not host:
                out.append(href.split("#")[0])
    return sorted(set(out))[:10]


def _cite(text, pattern, locator):
    m = pattern.search(text) if hasattr(pattern, "search") else None
    if not m:
        return None
    start = text.rfind("\n", 0, m.start()) + 1
    end = text.find("\n", m.end())
    quote = text[start:end if end != -1 else len(text)].strip()[:300]
    return {"quote": quote, "locator": locator}


def verify_citation(quote, source_text):
    """Cita literal obligatoria: substring exacto de la fuente."""
    return bool(quote) and quote.strip() in (source_text or "")


def fields_from_zone(zone_text, offers=None):
    """Campos del esquema desde zona + ofertas estructuradas, con citas."""
    offers = offers or []
    fields = {"free_plan_exists": parse_free_plan(zone_text),
              "card_required": parse_card_required(zone_text),
              "trial_days": parse_trial_days(zone_text),
              "limits": parse_limits(zone_text), "plans": [],
              "evidence": {}}
    # paid_from: menor precio >0 en zona u ofertas estructuradas.
    candidates = []
    for m in re.finditer(r"[$€£]\s?\d[\d.,]*", zone_text):
        money = parse_money(zone_text[m.start():m.start() + 60])
        # Precio de plan, no tarifa por uso: periodo mes/año y >=1.
        # $0.01/GB o $0.008/crédito no es paid_from de un plan.
        if money and money["amount"] >= 1 and \
                money["period"] in ("month", "year"):
            monthly = money_monthly(money)
            candidates.append((monthly if monthly is not None
                               else money["amount"], money))
    for offer in offers:
        if offer["amount"] and offer["amount"] >= 1:
            money = {"amount": offer["amount"],
                     "currency": offer["currency"], "period": UNKNOWN,
                     "raw": offer["quote"][:80]}
            candidates.append((offer["amount"], money))
    if candidates:
        candidates.sort(key=lambda c: c[0])
        fields["paid_from"] = candidates[0][1]
    else:
        fields["paid_from"] = UNKNOWN
    # Todos los puntos de precio de plan (mensual normalizado): el
    # diff temporal mira el conjunto, no solo el mínimo, para que
    # una subida del plan Pro no se pierda si Starter no cambia.
    fields["price_points"] = sorted({round(c[0], 2) for c in candidates})
    if fields["free_plan_exists"] is UNKNOWN and any(
            o["amount"] == 0 for o in offers):
        fields["free_plan_exists"] = True
    # Planes: línea con nombre de plan + precio en ±3 líneas.
    lines = zone_text.splitlines()
    seen = set()
    for i, line in enumerate(lines):
        low = line.strip().lower()
        name = None
        for plan in PLAN_NAMES:
            if low == plan or re.fullmatch(
                    rf"{plan}(?:\s+plan)?", low):
                name = plan
                break
        if not name or name in seen:
            continue
        window = "\n".join(lines[max(0, i - 1):i + 4])
        money = parse_money(window)
        seen.add(name)
        fields["plans"].append({
            "name": name,
            "price": money or ({"amount": 0, "currency": UNKNOWN,
                                "period": UNKNOWN, "raw": "free"}
                               if name == "free" else UNKNOWN),
            "free": name == "free",
            "limits": parse_limits(window, limit=10),
            "evidence": [{"quote": line.strip()[:300],
                          "locator": f"zone:line{i}"}]})
    # Evidencia por campo escalar.
    from schema import (CARD_FALSE_RE, CARD_TRUE_RE, FREE_PLAN_RE,
                        NO_FREE_RE, TRIAL_RE)
    for field, patterns in (
            ("free_plan_exists", (FREE_PLAN_RE, NO_FREE_RE)),
            ("card_required", (CARD_FALSE_RE, CARD_TRUE_RE)),
            ("trial_days", (TRIAL_RE,))):
        if fields[field] is not UNKNOWN:
            for pat in patterns:
                cite = _cite(zone_text, pat, f"zone:{field}")
                if cite:
                    fields["evidence"][field] = [cite]
                    break
    if isinstance(fields["paid_from"], dict):
        cite = _cite(zone_text, re.compile(
            re.escape(fields["paid_from"].get("raw", "")[:20])),
            "zone:paid_from") if fields["paid_from"].get("raw") else None
        if cite:
            fields["evidence"]["paid_from"] = [cite]
    return fields


def extract_capture(html, base_url=""):
    """Captura completa de una página -> dict de evidencia de sombra."""
    page = parse_page(html, base_url)
    zone, zone_idx = pricing_zone(page["lines"])
    offers = structured_offers(page["jsonld"], page["embedded"])
    fields = fields_from_zone(zone, offers)
    text_low = page["text"].lower()
    blocked = any(c in text_low[:4000] for c in CHALLENGE)
    js_needed = bool(not zone and len(page["text"]) < 2000) or \
        bool(not zone and not offers)
    methods = []
    if offers:
        methods.append(offers[0]["method"])
    if zone:
        methods.append("pricing_zone")
    if page["rss"]:
        methods.append("rss_discovered")
    if not methods:
        methods.append("full_page_fallback")
    return {
        "title": page["title"], "text_chars": len(page["text"]),
        "text_hash": sha(page["text"].lower()),
        "zone_text": zone, "zone_chars": len(zone),
        "zone_hash": sha(zone.lower()), "zone_lines": len(zone_idx),
        "offers": offers, "fields": fields, "rss": page["rss"],
        "changelog_links": changelog_links(page["links"], base_url),
        "data_attrs": page["data_attrs"], "methods": methods,
        "blocked": blocked, "js_needed": js_needed,
    }


def fields_from_text(text):
    """Campos desde texto ya extraído (snapshot viejo del bot actual)."""
    lines = (text or "").splitlines()
    zone, _ = pricing_zone(lines)
    zone = zone or (text or "")[:20000]
    fields = fields_from_zone(zone, [])
    return {"zone_text": zone, "zone_hash": sha(zone.lower()),
            "zone_chars": len(zone), "fields": fields}
