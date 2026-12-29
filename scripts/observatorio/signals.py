#!/usr/bin/env python3
"""Registro de mejor señal por servicio + propuestas de gente.

Orden de calidad (informe §11): changelog/RSS/GitHub releases >
API/JSON interno/JSON-LD > zona de precios > página completa.
Sitemap lastmod SOLO prioriza la cola, jamás decide «no cambió».
Avisos de gente = propuesta: entran validados a una cola de
propuestas, nunca se aplican solos ni editan services.json.
"""
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

GITHUB_RE = re.compile(r"^https://github\.com/([^/]+)/([^/#?]+)")


def github_releases_atom(url):
    m = GITHUB_RE.match(url or "")
    if not m or m.group(2) in ("orgs", "topics", "features"):
        return None
    return f"https://github.com/{m.group(1)}/{m.group(2)}/releases.atom"


def best_signal(service, capture=None):
    """Señales ordenadas para un servicio, con motivo auditable."""
    capture = capture or {}
    signals = []
    for url in (service.get("check_url"), service.get("source_url")):
        atom = github_releases_atom(url or "")
        if atom:
            signals.append({"kind": "github_releases", "url": atom,
                            "why": "releases oficiales del proyecto"})
            break
    for href in capture.get("rss") or []:
        signals.append({"kind": "rss", "url": href,
                        "why": "feed descubierto en la página"})
    for href in capture.get("changelog_links") or []:
        signals.append({"kind": "changelog", "url": href,
                        "why": "enlace changelog/releases oficial"})
    methods = capture.get("methods") or []
    if "embedded_json" in methods:
        signals.append({"kind": "embedded_json",
                        "url": service.get("source_url"),
                        "why": "JSON interno con precios en la página"})
    if "jsonld" in methods:
        signals.append({"kind": "jsonld", "url": service.get("source_url"),
                        "why": "JSON-LD Offer máquina-legible"})
    if capture.get("zone_chars"):
        signals.append({"kind": "pricing_zone",
                        "url": service.get("source_url"),
                        "why": f"zona de precios {capture['zone_chars']} chars"})
    if service.get("check_url"):
        signals.append({"kind": "secondary_check_url",
                        "url": service["check_url"],
                        "why": "fallback oficial si primary bloquea"})
    signals.append({"kind": "full_page", "url": service.get("source_url"),
                    "why": "último recurso: página completa"})
    signals.append({"kind": "people_proposals", "url": None,
                    "why": "avisos de gente como propuesta, nunca auto"})
    # Dedup por kind+url conservando orden.
    seen, out = set(), []
    for s in signals:
        key = (s["kind"], s["url"])
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out


def parse_sitemap(xml_text, wanted_paths=("/pricing", "/price", "/plans")):
    """lastmod de URLs de precios en un sitemap. Solo prioriza.

    Devuelve [{loc,lastmod}] ordenado por lastmod descendente.
    Un lastmod ausente o idéntico en todo el sitemap no prueba nada.
    """
    out = []
    if not xml_text:
        return out
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    for url_el in root.findall(".//sm:url", ns) or root.findall(".//url"):
        loc = url_el.findtext("sm:loc", default="", namespaces=ns) or \
            url_el.findtext("loc", default="")
        lastmod = url_el.findtext("sm:lastmod", default="", namespaces=ns) \
            or url_el.findtext("lastmod", default="")
        path = urlsplit(loc).path.lower()
        if any(w in path for w in wanted_paths):
            out.append({"loc": loc, "lastmod": lastmod or None})
    out.sort(key=lambda e: e["lastmod"] or "", reverse=True)
    return out


def parse_feed(xml_text, limit=5):
    """Títulos/fechas recientes de RSS/Atom (señal changelog)."""
    out = []
    if not xml_text:
        return out
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1].lower()
        if tag in ("item", "entry"):
            title = date = ""
            for child in el:
                ctag = child.tag.rsplit("}", 1)[-1].lower()
                if ctag == "title":
                    title = (child.text or "").strip()
                if ctag in ("pubdate", "published", "updated", "date"):
                    date = (child.text or "").strip()
            if title:
                out.append({"title": title[:200], "date": date})
            if len(out) >= limit:
                break
    return out


PROPOSAL_FIELDS = ("service_id", "field", "proposed_value", "source_url",
                   "quote", "reporter_contact_optional")


def validate_proposal(proposal, known_service_ids):
    """Aviso de gente -> propuesta validada o errores. Nunca aplica.

    Exige servicio conocido, campo del esquema, URL oficial https y
    cita literal; el contacto es opcional y no se publica.
    """
    errors = []
    if not isinstance(proposal, dict):
        return ["proposal is not an object"]
    if proposal.get("service_id") not in known_service_ids:
        errors.append("unknown service_id")
    if proposal.get("field") not in ("free_plan_exists", "paid_from",
                                     "card_required", "trial_days",
                                     "limits", "shutdown"):
        errors.append("field outside schema")
    url = proposal.get("source_url") or ""
    if not url.startswith("https://"):
        errors.append("source_url must be https official page")
    if not (proposal.get("quote") or "").strip():
        errors.append("literal quote required")
    if proposal.get("proposed_value") is None:
        errors.append("proposed_value required")
    return errors
