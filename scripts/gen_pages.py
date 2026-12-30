#!/usr/bin/env python3
"""Generate the static service/hub/alternatives/compare/Spanish/change/info
pages, RSS, sitemap, _headers, 404.html, llms.txt, robots.txt, favicon.svg
and og.png for FreeQuota from data/*.json.

Run from anywhere:  python3 scripts/gen_pages.py
Only writes under site/ (generated pages/assets + feed.xml + sitemap.xml +
_headers + 404.html), and prunes stale generated page directories.
Never touches site/index.html, app.js or styles.css.
"""
import ast
import hashlib
import html
import io
import json
import re
import shutil
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote, urlparse
import sys
sys.path.insert(0, str(Path(__file__).parent))
from weekly_report import LABELS as WEEKLY_LABELS, TYPES as WEEKLY_TYPES, reports as weekly_reports, summary_counts, week_id
from export_dataset import offer_type as derived_offer_type
from export_dataset import service_status as derived_service_status
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
# TODO(domain): buy freequota.dev and point BASE/canonical/sitemap there; pages.dev stays until then.
BASE = "https://freequota.pages.dev"
GITHUB = "https://github.com/Alain314159/freequota"
WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev"
# Archived dataset (Zenodo, creator zorvanx) + Hugging Face mirror.
ZENODO_CONCEPT_DOI = "10.5281/zenodo.25769525"
ZENODO_VERSION_DOI = "10.5281/zenodo.25769526"
HF_DATASET = "https://huggingface.co/datasets/zorvanx/freequota-free-tiers"
# Donation address: must match site/index.html exactly (checked below).
DONATION_ADDRESS = "0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372"

services = json.loads((ROOT / "data/services.json").read_text())
# Defense in depth: bot flags belong in data/pending-flags.json (unreviewed,
# never published); even if a type=flagged entry leaks into changes.json,
# it must not reach /changes/, the RSS feed or the sitemap.
conflicts = json.loads((ROOT / "data/conflicts.json").read_text()) if (ROOT / "data/conflicts.json").exists() else []
changes = [c for c in json.loads((ROOT / "data/changes.json").read_text())
           if c.get("type") != "flagged"]
by_id = {s["id"]: s for s in services}
_trap_path = ROOT / "data/trap-fields.json"
trap_by_id = ({r["id"]: r for r in json.loads(_trap_path.read_text())["services"]}
              if _trap_path.exists() else {})

index_html = (SITE / "index.html").read_text()
if DONATION_ADDRESS not in index_html:
    raise SystemExit("donation address in gen_pages.py does not match site/index.html")

QUALITY_RANK = {"frontier": 0, "strong": 1, "good": 2, "basic": 3}


def safe_https_url(value):
    """Return value only if it is an https URL with a host and no userinfo.

    Data files are contributor-edited; never emit a javascript:/data:/http:
    (or credential-bearing) href from them.
    """
    if not isinstance(value, str):
        return None
    parsed = urlparse(value.strip())
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    if parsed.username or parsed.password:
        return None
    return value.strip()


def esc(x):
    return html.escape(str(x or ""), quote=True)


def trunc(text, limit=160):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


# ------------------------------------------- human change summaries
# changes.json summaries sometimes carry a raw Python-dict string
# ({'free_tier': 'old -> new', 'check_url': ...}). Readers must never see
# that: render one plain sentence per field, suppress internal fields
# (check_url, run ids) wherever they appear, and never invent a value.
_CHANGE_FIELD_LABELS = {
    "en": {"free_tier": "Free tier", "paid_from": "Paid plans start",
           "card_required": "Card required", "has_free_tier": "Has a free tier",
           "expires": "Expiry", "notes": "Notes", "paid_models": "Paid models",
           "free_models": "Free models", "source_url": "Official source",
           "verified_at": "Verified", "tagline": "Tagline",
           "access_type": "Access", "category": "Category",
           "trains_on_data_free": "Trains on free-tier data",
           "context_window": "Context window", "quality_tier": "Quality tier"},
    "es": {"free_tier": "Nivel gratuito", "paid_from": "Planes de pago desde",
           "card_required": "Tarjeta requerida",
           "has_free_tier": "Tiene nivel gratuito", "expires": "Vencimiento",
           "notes": "Notas", "paid_models": "Modelos de pago",
           "free_models": "Modelos gratuitos", "source_url": "Fuente oficial",
           "verified_at": "Verificado", "tagline": "Descripción",
           "access_type": "Acceso", "category": "Categoría",
           "trains_on_data_free": "Entrena con datos del nivel gratuito",
           "context_window": "Ventana de contexto",
           "quality_tier": "Nivel de calidad"},
}
_CHANGE_SUPPRESS = {"check_url", "run_id", "dispatch_run", "run", "id",
                    "service_id", "archive_url"}


def _scrub_change_text(text):
    text = re.sub(r"\(?\b(?:dispatch\s+)?run\s+\d{5,}\b[^)]*\)?",
                  "", str(text or ""))
    text = re.sub(r"\bcheck_url\b", "automated-check page", text)
    text = re.sub(r"\s{2,}", " ", text).strip(" ;,")
    return text


def _change_value(field, value, lang):
    value = _scrub_change_text(value)
    low = value.lower()
    if low in ("none", "null", ""):
        return "no consta" if lang == "es" else "not stated"
    if field in ("card_required", "has_free_tier", "trains_on_data_free"):
        if low.startswith("true"):
            rest = value[4:].strip()
            return ("sí" if lang == "es" else "yes") + (f" {rest}" if rest else "")
        if low.startswith("false"):
            rest = value[5:].strip()
            return "no" + (f" {rest}" if rest else "")
    return value


def human_change_summary(summary, lang="en"):
    """Plain-language rendering of one changes.json summary (EN/ES labels;
    the quoted before/after values keep their original wording)."""
    text = str(summary or "").strip()
    if not text:
        return ""
    if re.match(r"(?i)(add|update|set|remove|change|replace|correct)\b.*\b(free_tier|paid_from|check_url|notes|expires|card_required)\b", text):
        return ("Registro corregido tras reverificar (actualización interna de campos)."
                if lang == "es" else
                "Record corrected after re-verification (internal field update).")
    labels = _CHANGE_FIELD_LABELS.get(lang, _CHANGE_FIELD_LABELS["en"])
    fields = None
    if text.startswith("{"):
        try:
            parsed = ast.literal_eval(text)
            if isinstance(parsed, dict):
                fields = [(str(k), str(v)) for k, v in parsed.items()]
        except (ValueError, SyntaxError):
            fields = None
        if fields is None:
            # Truncated dict string: recover the field chunks that exist.
            starts = list(re.finditer(r"'([a-z_]+)'\s*:\s*'", text))
            fields = []
            for i, m in enumerate(starts):
                end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
                chunk = text[m.end():end].strip()
                chunk = re.sub(r"'\s*,?\s*$", "", chunk).strip()
                if i + 1 == len(starts) and chunk and not chunk.endswith(
                        (".", ")", "}")):
                    chunk += "…"  # source summary itself was truncated
                fields.append((m.group(1), chunk))
    if fields is None:
        out = _scrub_change_text(text)
        if lang == "es" and out.startswith("Correction:"):
            out = ("Corrección de verificación de FreeQuota (no un "
                   "cambio del proveedor esa semana): " +
                   out[len("Correction:"):].strip()
                   .replace("reclassified as no recurring free tier",
                            "reclasificado como sin nivel gratuito recurrente"))
        return out
    parts = []
    for field, value in fields:
        if field in _CHANGE_SUPPRESS or "run" in field:
            continue
        label = labels.get(field, field.replace("_", " ").capitalize())
        if field == "source_url":
            parts.append("Enlace de la fuente oficial actualizado."
                         if lang == "es" else "Official source link updated.")
            continue
        value = _scrub_change_text(value)
        if " -> " in value:
            old, new = value.split(" -> ", 1)
            old = _change_value(field, old, lang)
            new = _change_value(field, new, lang)
            if lang == "es":
                parts.append(f"{label}: antes «{old}»; ahora «{new}».")
            else:
                parts.append(f"{label}: was \u201c{old}\u201d; now \u201c{new}\u201d.")
        elif value:
            parts.append(f"{label}: {_change_value(field, value, lang)}.")
    if not parts:
        return ("Metadatos de la ficha actualizados (sin cambio del nivel "
                "gratuito)." if lang == "es" else
                "Listing metadata updated (no free-tier change).")
    return " ".join(parts)


def dedupe_changes(entries):
    """Drop exact duplicates (same date, service, summary and source)."""
    seen, out = set(), []
    for c in entries:
        key = (c.get("date"), c.get("service_id") or c.get("service"),
               c.get("summary") or c.get("change"), c.get("source_url"))
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


# ------------------------------------------- text-fragment source links
# Deep-link the official source to the exact quota with a W3C text
# fragment (#:~:text=...): supporting browsers scroll to and highlight
# the quota on the official page; others just open the page. The phrase
# is the first numeric quota expression in the verified free_tier text
# (number + unit, e.g. "10 requests/min"); services whose quota has no
# published number (or no free tier) keep the plain source link — a
# fragment is never invented for them.
_QUOTA_UNIT = (
    r"(?:requests?|req|tokens?|credits?|images?|messages?|users?|projects?|"
    r"GB|MB|TB|hours?|minutes?|days?|months?|RPM|RPD|TPM|%|words?|"
    r"characters?|queries|calls?|runs?|seats?|apps?|sites?|databases?|"
    r"rows?|records?|emails?|videos?|seconds?|searches|completions?|"
    r"identities|members?|pixels?|generations?|prompts?|documents?|"
    r"files?|builds?|deployments?|functions?|workflows?|tasks?|"
    r"contacts?|subscribers?|visitors?|pageviews?|events?|monitors?|"
    r"checks?|domains?|agents?|chats?|conversations?|transcriptions?|"
    r"results?|items?|products?|orders?|customers?|teams?|workspaces?|"
    r"channels?|posts?|comments?|downloads?|uploads?|exports?|"
    r"reports?|dashboards?|integrations?|webhooks?|endpoints?|keys?|"
    r"models?)"
)


def quota_phrase(service):
    text = re.sub(r"\s+", " ", service.get("free_tier") or "")
    m = re.search(
        r"(?<![\w.\-])\d[\d,\.]*[KMB]?\s+(?:[A-Za-z][\w\-]*\s+){0,2}?"
        + _QUOTA_UNIT
        + r"\b(?:\s*/\s*(?:min|minute|hour|day|month|year|user)"
          r"|\s+per\s+(?:minute|hour|day|month|year|user))?",
        text, re.I)
    if m:
        return m.group(0).strip()
    m = re.search(
        r"(?<![\w.\-])\d[\d,\.]*[KMB]?\s*/\s*"
        r"(?:min|minute|hour|day|month|year)\b", text, re.I)
    if m:
        return m.group(0).strip()
    for m in re.finditer(
            r"(?<![\w.\-])\$(\d[\d,\.]*)(?:\s+[A-Za-z][\w\-]*){0,2}", text):
        if float(m.group(1).replace(",", "")) > 0:
            return re.sub(r"\s+(?:per|for|and|or|to|in|on)$", "",
                          m.group(0).strip(), flags=re.I)
    return None


def quota_source_url(service):
    """Official source URL, deep-linked to the exact quota when the
    verified quota text carries a numeric expression."""
    url = safe_https_url(service.get("source_url"))
    if not url:
        return None
    phrase = quota_phrase(service)
    if not phrase:
        return url
    # Text-fragment syntax: -, & and , must be percent-encoded (quote
    # with safe="" encodes all three); an existing #anchor is kept and
    # the fragment directive appended after it.
    frag = ":~:text=" + quote(phrase, safe="")
    if "#:~:" in url:
        url = url.split("#:~:")[0]
    return url + (frag if "#" in url else "#" + frag)


# ------------------------------------------------- Waze-style reporting
# One-tap report buttons on every service page (like Waze hazard
# reports): tapping a quick option POSTs JSON to the worker
# /api/report endpoint as {service_id, option, note, source_url,
# website} — the exact contract of worker/src/trust.js REPORT_OPTIONS
# ("website" is the honeypot, same convention as the newsletter form).
# A report never edits the listing by itself; it queues for review.
REPORT_KINDS = (
    ("still_correct", "Still correct"),
    ("free_tier_gone", "Free tier gone"),
    ("limits_changed", "Limits changed"),
    ("card_now_required", "Card now required"),
    ("price_changed", "Price changed"),
    ("link_broken", "Link broken"),
    ("other", "Something else"),
)


def report_section(service):
    buttons = "".join(
        f'<button type="button" data-report-option="{kind}">{label}</button> '
        for kind, label in REPORT_KINDS)
    return f"""<section aria-label="Report a change">
<h2>Spot a change? Report it in one tap</h2>
<form data-report-form data-service="{esc(service['id'])}"
data-source-url="{esc(safe_https_url(service.get('source_url')) or '')}">
<p>Like a Waze report: tap what you saw on {esc(service['name'])} and it
is sent for review. A report never edits this listing by itself —
FreeQuota re-verifies against the official page first. No account, no
personal data; please keep personal data out of the note.</p>
<p><label>Optional note <input name="note" maxlength="280"
placeholder="e.g. pricing page now says 50/day"></label></p>
<p style="display:none" aria-hidden="true"><label>Website
<input name="website" tabindex="-1" autocomplete="off"></label></p>
<p>{buttons}<span data-report-status role="status"></span></p>
</form>
<script>
(function () {{
  var f = document.querySelector("[data-report-form]");
  var st = f.querySelector("[data-report-status]");
  f.querySelectorAll("[data-report-option]").forEach(function (b) {{
    b.addEventListener("click", async function () {{
      f.querySelectorAll("[data-report-option]").forEach(function (x) {{
        x.disabled = true;
      }});
      st.textContent = "Sending…";
      try {{
        var r = await fetch("{WORKER}/api/report", {{method: "POST",
          headers: {{"Content-Type": "application/json"}},
          body: JSON.stringify({{service_id: f.dataset.service,
            option: b.dataset.reportOption, note: f.note.value.trim(),
            source_url: f.dataset.sourceUrl, website: f.website.value}})}});
        var d = await r.json();
        st.textContent = d.note || d.error || ("HTTP " + r.status);
        if (!r.ok) throw new Error(st.textContent);
      }} catch (err) {{
        if (!st.textContent || st.textContent === "Sending…")
          st.textContent = "Network error; please retry.";
        f.querySelectorAll("[data-report-option]").forEach(function (x) {{
          x.disabled = false;
        }});
      }}
    }});
  }});
}})();
</script></section>"""


def write_if_changed(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = path.read_text()
        # Preserve the ia3a block injected by scripts/ia3_a.py: regen
        # must be idempotent, never delete another generator's block.
        if "<!--ia3a-->" not in content and "<!--ia3a-->" in old:
            m = re.search(r"<!--ia3a-->.*?<!--/ia3a-->", old, re.S)
            if m:
                content = (content.replace("</main>", m.group(0) + "</main>", 1)
                           if "</main>" in content else content.rstrip("\n") + "\n" + m.group(0))
        if old == content:
            return 0
    path.write_text(content)
    return 1


written = 0

# Shared first-party analytics + rotating sponsor card (site/analytics.js):
# consent-gated random cookie ID, DNT/opt-out, aggregate dimensions.
# Cycle25: versioned asset URLs (?v=) so a deploy busts browser/CDN
# caches immediately; bump with the Worker CACHE_VERSION each cycle.
ASSET_VERSION = "32"
PAGEVIEW_BEACON = f'<script defer src="/analytics.js?v={ASSET_VERSION}"></script>'
SPONSOR_SLOT = ('<section class="sponsor-slot" data-sponsor-slot hidden '
                'aria-label="Sponsored"></section>')
SPONSOR_SLOT_ES = ('<section class="sponsor-slot" data-sponsor-slot hidden '
                   'aria-label="Patrocinado"></section>')

# One support ask in the value path (conversion D2); donations never rank.
def category_sponsor_slot(slug, lang="en"):
    label = "Patrocinado" if lang == "es" else "Sponsored"
    return (f'<section class="sponsor-slot" data-sponsor-category="{esc(slug)}" '
            f'hidden aria-label="{label}"></section>')


SUPPORT_LINE = (
    '<p>Saved you a dead free tier? <a href="/#support">♥ Support '
    "FreeQuota</a> — donations never affect ranking.</p>"
)
SUPPORT_LINE_ES = (
    '<p>¿Te ahorró un nivel gratuito muerto? <a href="/es/apoyar/">'
    "Apoyar</a> — las donaciones nunca afectan la "
    "clasificación.</p>"
)


# ------------------------------------------------- newsletter + claim forms
# Worker-backed forms (double opt-in newsletter; free claim by domain
# proof). Consent is never pre-checked, the newsletter honeypot field is
# named "website" (worker rejects filled submissions), and claiming is
# stated everywhere as free with no ranking/verified effect.
NEWSLETTER_CONSENT_EN = ("One email a week at most, only when verified "
                         "free-tier changes were published. Unsubscribe "
                         "in every issue.")
NEWSLETTER_CONSENT_ES = ("Un correo por semana como máximo, solo cuando "
                         "se hayan publicado cambios verificados de "
                         "niveles gratuitos. Baja en cada número.")
CLAIM_FREE_EN = ("Claiming is free and does not change ranking, order, "
                 "scores or the verified free-tier badge.")
CLAIM_FREE_ES = ("Reclamar es gratis y no cambia la clasificación, el "
                 "orden, las puntuaciones ni la insignia de nivel "
                 "gratuito verificado.")


def newsletter_form(lang="en"):
    es = lang == "es"
    # All 59 categories as checkboxes (a multiple <select> is unusable on
    # phones); none checked = every category, stated explicitly.
    # Accent-insensitive sort (Vídeo belongs with V, not after Voz)
    # and CSS columns so the list reads alphabetically down a column.
    import unicodedata as _ud
    def _sort_key(c):
        label = category_label(c, lang).lower()
        return "".join(ch for ch in _ud.normalize("NFD", label)
                       if not _ud.combining(ch))
    cats = "".join(
        f'<label><input type="checkbox" name="categories" '
        f'value="{esc(c)}"> {esc(category_label(c, lang))}</label>'
        for c in sorted({x.get("category") or "other" for x in services},
                        key=_sort_key))
    consent = NEWSLETTER_CONSENT_ES if es else NEWSLETTER_CONSENT_EN
    cats_legend = ("Categorías (opcional: no marques ninguna para recibir "
                   "todas las categorías; vacío = todas)" if es else
                   "Categories (optional: tick none to get every category; "
                   "empty = all)")
    return f"""<style>
.fq-form input:not([type="checkbox"]){{width:100%;font-size:16px;min-height:44px;box-sizing:border-box}}
.fq-form button{{font-size:16px;min-height:44px}}
.fq-form .fq-cats{{columns:2;column-gap:16px}}
.fq-form .fq-cats label{{display:flex;align-items:center;gap:8px;min-height:44px;break-inside:avoid}}
@media (max-width:480px){{.fq-form .fq-cats{{columns:2}}}}
</style>
<form class="fq-form" data-newsletter-form data-locale="{lang}">
<p><label>{'Correo' if es else 'Email'} <input type="email" name="email"
required autocomplete="email" inputmode="email" placeholder="you@example.com"></label></p>
<fieldset><legend>{cats_legend}</legend>
<div class="fq-cats">{cats}</div></fieldset>
<p style="display:none" aria-hidden="true"><label>Website
<input name="website" tabindex="-1" autocomplete="off"></label></p>
<p><label><input type="checkbox" name="consent" required> {esc(consent)}</label></p>
<p><button type="submit">{'Suscribirme' if es else 'Subscribe'}</button>
<span data-newsletter-status role="status" aria-live="polite"></span></p></form>
<script>
document.querySelector("[data-newsletter-form]").addEventListener("submit", async function (e) {{
  e.preventDefault();
  var f = e.target, st = f.querySelector("[data-newsletter-status]");
  if (f.dataset.sending) return; f.dataset.sending = "1";
  var btn = f.querySelector('button[type="submit"]'); if (btn) btn.disabled = true;
  st.textContent = "{'Enviando…' if es else 'Sending…'}";
  try {{
    var r = await fetch("{WORKER}/api/newsletter/subscribe", {{method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{email: f.email.value, consent: f.consent.checked,
        categories: Array.from(f.querySelectorAll('input[name="categories"]:checked')).map(function (o) {{ return o.value; }}),
        locale: f.dataset.locale, website: f.website.value}})}});
    var d = await r.json();
    st.textContent = r.ok
      ? "{'Revisa tu correo y confirma: sin ese clic no empieza nada.' if es else 'Check your email and confirm: nothing starts without that click.'}"
      : ("{'Algo falló; inténtalo de nuevo.' if es else 'Something went wrong; please retry.'}" + " (HTTP " + r.status + ")");
  }} catch (err) {{ st.textContent = "{'Error de red; inténtalo de nuevo.' if es else 'Network error; please retry.'}"; }}
  finally {{ delete f.dataset.sending; if (btn) btn.disabled = false; }}
}});
</script>"""


def newsletter_body(lang="en"):
    es = lang == "es"
    if es:
        return ("<h1>Boletín semanal de cambios verificados</h1>"
                "<p class='sub'>Un correo por semana como máximo, y solo "
                "cuando se hayan publicado cambios verificados de niveles "
                "gratuitos: cada entrada con su fuente oficial. Sin "
                "anuncios ni posiciones pagadas. Si una semana no hay "
                "cambios verificados, no hay correo.</p>"
                "<p>Doble confirmación: nada empieza hasta que haces clic "
                "en el enlace del correo de confirmación. Cada número "
                "lleva baja de un clic que borra tu dirección al instante; "
                "las solicitudes sin confirmar se borran en 30 días. Ver "
                "<a href=\"/es/privacy/\">privacidad</a>.</p>"
                "<noscript><p><strong>Sin JavaScript</strong> este "
                "formulario no puede enviarse. La misma información, sin "
                "suscripción: <a href=\"/es/changes/\">registro de "
                "cambios verificados</a> y <a href=\"/feed.xml\">RSS</a>."
                "</p></noscript>"
                + newsletter_form("es") + SUPPORT_LINE_ES)
    return ("<h1>Weekly verified-change newsletter</h1>"
            "<p class='sub'>One email a week at most, and only when "
            "verified free-tier changes were published — every entry "
            "with its official source. No ads, no paid placement. A week "
            "with zero verified changes means zero email.</p>"
            "<p>Double opt-in: nothing starts until you click the link "
            "in the confirmation email. Every issue has a one-click "
            "unsubscribe that deletes your address immediately; "
            "unconfirmed requests are deleted within 30 days. See "
            "<a href=\"/privacy/\">privacy</a>.</p>"
            "<noscript><p><strong>Without JavaScript</strong> this form "
            "cannot be submitted. The same information, no subscription: "
            "<a href=\"/changes/\">verified change log</a> and "
            "<a href=\"/feed.xml\">RSS</a>.</p></noscript>"
            + newsletter_form("en") + SUPPORT_LINE)


def claim_body(lang="en"):
    es = lang == "es"
    options = "".join(
        f'<option value="{esc(x["id"])}">{esc(x["name"])}</option>'
        for x in sorted(services, key=lambda x: x["name"].lower()))
    t = {
        "h1": "Reclama tu ficha (gratis)" if es else "Claim your listing (free)",
        "sub": ("Si eres dueño de un servicio listado, demuestra el control "
                "de su propio dominio y consigue la insignia de "
                "completitud «owner-claimed», un informe del propietario "
                "y un canal de correcciones revisado por una persona."
                if es else
                "If you own a listed service, prove control of its own "
                "domain and get the owner-claimed completeness badge, an "
                "owner report and a human-reviewed correction channel."),
        "free": CLAIM_FREE_ES if es else CLAIM_FREE_EN,
        "pick": "Servicio" if es else "Service",
        "filter": "Filtrar servicios" if es else "Filter services",
        "method": "Método de verificación" if es else "Verification method",
        "dns": ("Registro DNS TXT en tu dominio" if es else
                "DNS TXT record on your domain"),
        "emailm": ("Buzón en el dominio del servicio" if es else
                   "Inbox on the service domain"),
        "badge": ("Insignia de completitud o meta en tu web" if es else
                  "Completeness badge or meta tag on your site"),
        "contact": ("Correo de contacto (para el método por correo debe "
                    "estar en el dominio del servicio)" if es else
                    "Contact email (for the email method it must be on "
                    "the service domain)"),
        "domain": ("Dominio (opcional; por defecto el del servicio)"
                   if es else "Domain (optional; defaults to the service domain)"),
        "page": ("URL https de la página con la insignia/meta (solo "
                 "método insignia)" if es else
                 "https URL of the page carrying the badge/meta (badge "
                 "method only)"),
        "consent": ("Acepto recibir solo correo de contacto de la "
                    "reclamación y de reconfirmación." if es else
                    "I consent to claim contact + reconfirmation mail only."),
        "start": "Iniciar reclamación" if es else "Start claim",
        "choose": "Elige un servicio" if es else "Select a service",
        "nomatch": ("Ningún servicio coincide con" if es else "No service matches"),
        "clearfilter": ("Borra el filtro para ver todos." if es else "Clear the filter to see all services."),
        "matches": ("coincidencias; elige una explícitamente." if es else "matches; choose one explicitly."),
        "verify": "Verificar ahora" if es else "Verify now",
        "claimed": "reclamada por el propietario" if es else "owner-claimed",
        "unclaimed": "sin reclamar" if es else "unclaimed",
        "completeness": "completitud de la ficha" if es else "listing completeness",
        "missing": "falta" if es else "missing",
        "neterr": "Error de red; inténtalo de nuevo." if es else "Network error; please retry.",
        "ownertoken": ("Token del propietario (se muestra una vez: guárdalo ahora): "
                       if es else "Owner token (shown once — save it now): "),
        "copytoken": "Copiar token del propietario" if es else "Copy owner token",
        "how": ("Cómo funciona: elige el servicio y un método. DNS: añade "
                "el registro TXT que te damos y pulsa Verificar. Correo: "
                "te enviamos un enlace a ese buzón del dominio. Insignia: "
                "pega la insignia o la meta en una página https de tu "
                "dominio y pulsa Verificar. La insignia dice "
                "«owner-claimed» solo tras pasar la verificación, nunca "
                "«verified»: eso sigue siendo la comprobación de "
                "FreeQuota en tu página oficial. Reconfirmación de un "
                "clic cada 90 días." if es else
                "How it works: pick the service and a method. DNS: add "
                "the TXT record we give you, then press Verify. Email: we "
                "mail a link to that domain inbox. Badge: embed the badge "
                "or meta tag on an https page of your domain, then press "
                "Verify. The badge says owner-claimed only after "
                "verification passes, never “verified” — that stays "
                "FreeQuota's own check of your official page. One-click "
                "reconfirmation every 90 days."),
    }
    noscript = (
        "<noscript><p><strong>Sin JavaScript</strong> la reclamación no "
        "puede iniciarse desde esta página: el formulario verifica el "
        "control de tu dominio en tu navegador. El resto de FreeQuota "
        "(<a href=\"/services/\">servicios</a>, "
        "<a href=\"/es/badge/\">insignia</a>) funciona sin JavaScript, "
        "y reclamar es gratis: nunca compra posición ni dice "
        "«verificado».</p></noscript>" if es else
        "<noscript><p><strong>Without JavaScript</strong> a claim "
        "cannot be started from this page: the form verifies domain "
        "control in your browser. The rest of FreeQuota "
        "(<a href=\"/services/\">services</a>, "
        "<a href=\"/badge/\">badge</a>) works without JavaScript, and "
        "claiming is free: it never buys ranking and never says "
        "“verified”.</p></noscript>")
    return f"""<h1>{esc(t['h1'])}</h1>
<p class="sub">{esc(t['sub'])}</p>
{noscript}
<p role="note" style="border:2px solid currentColor;border-radius:8px;padding:12px 16px"><strong>{esc(t['free'])}</strong></p>
<p>{esc(t['how'])}</p>
<form data-claim-form>
<p><label>{esc(t['filter'])} <input type="search" data-claim-filter></label></p>
<p><label>{esc(t['pick'])} <select name="service_id" required><option value="">{esc(t['choose'])}</option>{options}</select></label>
<span data-claim-status role="status"></span></p>
<fieldset><legend>{esc(t['method'])}</legend>
<label><input type="radio" name="method" value="dns_txt" checked> {esc(t['dns'])}</label><br>
<label><input type="radio" name="method" value="email_domain"> {esc(t['emailm'])}</label><br>
<label><input type="radio" name="method" value="badge_embed"> {esc(t['badge'])}</label>
</fieldset>
<p><label>{esc(t['contact'])} <input type="email" name="contact_email" required autocomplete="email"></label></p>
<p data-method-field="dns_txt email_domain"><label>{esc(t['domain'])} <input name="domain" placeholder="example.com"></label></p>
<p data-method-field="badge_embed" hidden><label>{esc(t['page'])} <input type="url" name="page_url" placeholder="https://example.com/"></label></p>
<p><label><input type="checkbox" name="consent" required> {esc(t['consent'])}</label></p>
<p><button type="submit" data-claim-start disabled>{esc(t['start'])}</button></p>
</form>
<div data-claim-result role="status"></div>
<script>
(function () {{
  var f = document.querySelector("[data-claim-form]");
  var out = document.querySelector("[data-claim-result]");
  var status = f.querySelector("[data-claim-status]");
  var pending = null;
  var wanted = new URLSearchParams(location.search).get("service");
  var allOptions = Array.from(f.service_id.options).slice(1).map(function (o) {{
    return {{value: o.value, label: o.textContent}}; }});
  var startBtn = f.querySelector("[data-claim-start]");
  function syncStart() {{ startBtn.disabled = !f.service_id.value; }}
  if (wanted && allOptions.some(function (o) {{ return o.value === wanted; }}))
    f.service_id.value = wanted;
  f.querySelector("[data-claim-filter]").addEventListener("input", function (e) {{
    var q = e.target.value.trim().toLowerCase();
    var prev = f.service_id.value;
    var matches = allOptions.filter(function (o) {{
      return !q || o.label.toLowerCase().indexOf(q) >= 0; }});
    // Rebuild: dropdown contains ONLY matches; never auto-select first.
    f.service_id.innerHTML = "";
    var ph = document.createElement("option");
    ph.value = ""; ph.textContent = "{esc(t['choose'])}";
    f.service_id.appendChild(ph);
    matches.forEach(function (o) {{
      var el = document.createElement("option");
      el.value = o.value; el.textContent = o.label;
      f.service_id.appendChild(el);
    }});
    f.service_id.value = matches.some(function (o) {{ return o.value === prev; }}) ? prev : "";
    f.service_id.disabled = matches.length === 0;
    if (matches.length === 0) {{
      status.textContent = "{esc(t['nomatch'])} \u201c" + e.target.value.trim() + "\u201d. {esc(t['clearfilter'])}";
    }} else if (!f.service_id.value) {{
      status.textContent = matches.length + " {esc(t['matches'])}";
    }} else showStatus();
    syncStart();
  }});
  function showStatus() {{
    if (!f.service_id.value) {{ status.textContent = ""; syncStart(); return; }}
    fetch("{WORKER}/api/service-claim/status?service_id=" + encodeURIComponent(f.service_id.value))
      .then(function (r) {{ return r.json(); }})
      .then(function (d) {{
        var miss = d.completeness && d.completeness.missing && d.completeness.missing.length
          ? " ({t['missing']}: " + d.completeness.missing.join(", ") + ")" : "";
        status.textContent = d.error || ((d.claimed ? "{t['claimed']}" : "{t['unclaimed']}") +
          " · {t['completeness']} " + d.completeness.percent + "%" + miss);
      }}).catch(function () {{ status.textContent = ""; }});
    syncStart();
  }}
  function syncMethod(){{var m=f.querySelector('input[name="method"]:checked').value;f.querySelectorAll("[data-method-field]").forEach(function(el){{el.hidden=el.dataset.methodField.split(" ").indexOf(m)<0;}});}}
  f.querySelectorAll('input[name="method"]').forEach(function(r){{r.addEventListener("change",syncMethod);}}); syncMethod();
  f.service_id.addEventListener("change", showStatus); showStatus();
  function line(text) {{ var p = document.createElement("p"); p.textContent = text; out.appendChild(p); return p; }}
  function code(text) {{ var pre = document.createElement("pre"); pre.textContent = text; out.appendChild(pre); return pre; }}
  var busy = false;
  f.addEventListener("submit", async function (e) {{
    e.preventDefault();
    // Double click / double submit must not start two claims (the
    // second token would orphan the first TXT/badge the user pasted).
    if (busy) return; busy = true; startBtn.disabled = true;
    out.textContent = ""; pending = null;
    if (!f.service_id.value) {{ line("{esc(t['choose'])}"); busy = false; syncStart(); return; }}
    var method = f.querySelector('input[name="method"]:checked').value;
    var body = {{service_id: f.service_id.value, method: method,
      contact_email: f.contact_email.value, consent: f.consent.checked,
      locale: "{lang}"}};
    if (f.domain.value.trim()) body.domain = f.domain.value.trim();
    if (method === "badge_embed") body.page_url = f.page_url.value.trim();
    try {{
      var r = await fetch("{WORKER}/api/service-claim/start", {{method: "POST",
        headers: {{"Content-Type": "application/json"}}, body: JSON.stringify(body)}});
      var d = await r.json();
      if (!r.ok) {{ line(d.error || ("HTTP " + r.status)); busy = false; syncStart(); return; }}
      line(d.note); line(d.next);
      if (method === "dns_txt")
        code("_freequota-claim." + d.domain + "  TXT  freequota-claim=" + d.token);
      if (method === "badge_embed" && d.embed) {{
        code(d.embed.html);
        code(d.embed.meta.replace("TOKEN_FROM_CLAIM_START", d.token));
      }}
      if (d.token) {{
        pending = d;
        var b = document.createElement("button");
        b.type = "button"; b.textContent = "{esc(t['verify'])}";
        b.addEventListener("click", verify);
        out.appendChild(b);
      }}
      busy = false; syncStart();
    }} catch (err) {{ line("{t['neterr']}"); busy = false; syncStart(); }}
  }});
  var verifying = false;
  async function verify(ev) {{
    // Double-clicking Verify must not verify twice: the second call
    // could rotate/show a different owner token than the one saved.
    if (verifying || !pending) return; verifying = true;
    var btn = ev && ev.currentTarget; if (btn) btn.disabled = true;
    try {{
      var r = await fetch("{WORKER}/api/service-claim/verify", {{method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{claim_id: pending.claim_id, token: pending.token, locale: "{lang}"}})}});
      var d = await r.json();
      if (!r.ok) {{ line(d.error || ("HTTP " + r.status));
        verifying = false; if (btn) btn.disabled = false; return; }}
      pending = null; // token consumed; Verify stays disabled
      line(d.note);
      var p = line("{t['ownertoken']}");
      var c = document.createElement("code"); c.textContent = d.owner_token; p.appendChild(c);
      var copy = document.createElement("button");
      copy.type = "button"; copy.textContent = "{t['copytoken']}";
      copy.addEventListener("click", function () {{ navigator.clipboard.writeText(d.owner_token); }});
      out.appendChild(copy);
      showStatus();
    }} catch (err) {{ line("{t['neterr']}");
      verifying = false; if (btn) btn.disabled = false; }}
  }}
}})();
</script>
{SUPPORT_LINE_ES if es else SUPPORT_LINE}"""



def json_ld_script(blocks):
    """Serialize JSON-LD block(s); escape </ so data can never break out."""
    if not blocks:
        return ""
    if isinstance(blocks, dict):
        blocks = [blocks]
    return "".join(
        '<script type="application/ld+json">'
        + json.dumps(b, ensure_ascii=False, separators=(",", ":"))
        .replace("</", "<\\/")
        + "</script>"
        for b in blocks
    )


def breadcrumb_ld(items):
    """items: [(name, path-or-None)] root-first, last is current page."""
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name,
             **({"item": BASE + p} if p else {})}
            for i, (name, p) in enumerate(items)
        ],
    }


def item_list_ld(name, services_list):
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(services_list),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": s["name"],
             "url": f"{BASE}/services/{s['id']}/"}
            for i, s in enumerate(services_list)
        ],
    }


def page(title, desc, body, path, lang="en", alternates=(), json_ld=None,
         indexable=True):
    """Full HTML page with canonical + Open Graph + Twitter meta.

    `alternates` is a sequence of (hreflang, path) pairs for the same page
    in other languages; the English version doubles as x-default. Only
    generated pages carry these — site/index.html is hand-maintained, so
    its hreflang tags must be added there separately.
    """
    desc = trunc(desc, 160)
    url = BASE + path
    robots = ("" if indexable else
              '\n<meta name="robots" content="noindex,follow">')
    # Cycle25 hreflang validity: every indexable page declares itself
    # (self-referencing) plus its EN/ES twin when one exists on disk,
    # and x-default. 656 pages (services + /free/*) had none, and the
    # footer home link carried a non-reciprocal hreflang.
    alternates = list(alternates)
    if not alternates:
        _es_slug = {"discrepancies": "discrepancias", "quality": "calidad",
                    "quarantine": "cuarentena",
                    "data-boundary": "limite-datos"}
        _en_slug = {v: k for k, v in _es_slug.items()}
        if lang == "es" and path.startswith("/es/"):
            _rest = path[4:]
            _first = _rest.strip("/").split("/")[0] if _rest.strip("/") else ""
            _twin = "/" + (_en_slug.get(_first, _first) +
                           _rest[len(_first):] if _first else "")
            _pair = [("en", _twin), ("es", path)]
        elif lang == "en":
            _rest = path.lstrip("/")
            _first = _rest.strip("/").split("/")[0] if _rest.strip("/") else ""
            _twin = "/es/" + (_es_slug.get(_first, _first) +
                              path[1 + len(_first):] if _first else "")
            _pair = [("en", path), ("es", _twin)]
        else:
            _pair = [(lang, path)]
        def _exists(pth):
            rel = pth.strip("/")
            return (SITE / rel / "index.html").exists() if rel \
                else (SITE / "index.html").exists()
        alternates = [(c, pth) for c, pth in _pair
                      if pth == path or _exists(pth)]
    if (lang, path) not in alternates:
        alternates.append((lang, path))
    hreflang = "".join(
        f'<link rel="alternate" hreflang="{esc(code)}" href="{esc(BASE + alt_path)}">'
        for code, alt_path in alternates
    ) if indexable else ""
    en_path = next((p for code, p in alternates if code == "en"), path)
    if indexable:
        hreflang += (
            f'<link rel="alternate" hreflang="x-default" href="{esc(BASE + en_path)}">'
        )
    switcher = ""
    if alternates:
        links = " · ".join(
            f'<a data-lang-switch href="{esc(alt_path)}" hreflang="{esc(code)}" lang="{esc(code)}">'
            f"{'English' if code == 'en' else 'Español'}</a>"
            for code, alt_path in alternates if code != lang
        )
        if links:
            switcher = f' <span style="float:right">{links}</span>'
    if lang == "es":
        footer = (
            'Verificado en las páginas oficiales · <a href="/services/">Servicios</a> '
            '· <a href="/es/best/">Categorías</a> '
            '· <a href="/es/alternatives/">Alternativas</a> '
            '· <a href="/es/compare/">Comparar</a> '
            '· <a href="/es/data/">Datos</a> · <a href="/es/developers/">API/MCP</a> · <a href="/es/badge/">Insignia</a> '
            '· <a href="/es/methodology/">Metodología</a> '
            '· <a href="/es/about/">Acerca de</a> · <a href="/es/sponsor/">Patrocinar</a> '
            '· <a href="/es/newsletter/">Boletín semanal</a> '
            '· <a href="/es/claim/">Reclamar ficha</a> '
            '· <a href="/es/account/">Cuenta</a> · <a href="/es/guides/">Guías</a> · <a href="/es/stack0/">Stack-0</a> '
            '· <a href="/es/quiz/">Quiz</a> '
            '· <a href="/es/privacy/">Privacidad</a> '
            '· <a href="/es/apoyar/">Apoyar</a> '
            '· <a href="/es/changes/">Cambios</a> · <a href="/feed.xml">RSS</a> '
            '· <a href="/" lang="en">English</a> '
            f'· <a href="{GITHUB}">Datos en GitHub (dataset CC BY 4.0, código MIT)</a>'
        )
        home = "/es/"
    else:
        footer = (
            'Verified against official pages · <a href="/services/">All services</a> '
            '· <a href="/best/">Categories</a> '
            '· <a href="/alternatives/">Alternatives</a> '
            '· <a href="/compare/">Compare</a> '
            '· <a href="/data/">Dataset</a> · <a href="/developers/">API/MCP</a> · <a href="/badge/">Badge</a> '
            '· <a href="/methodology/">Methodology</a> '
            '· <a href="/about/">About</a> · <a href="/sponsor/">Sponsor</a> '
            '· <a href="/newsletter/">Weekly newsletter</a> '
            '· <a href="/claim/">Claim listing</a> '
            '· <a href="/account/">Account</a> · <a href="/guides/">Guides</a> · <a href="/stack0/">Stack-0</a> '
            '· <a href="/quiz/">Quiz</a> '
            '· <a href="/privacy/">Privacy</a> '
            '· <a href="/#support">♥ Support</a> '
            '· <a href="/changes/">Changes</a> · <a href="/feed.xml">RSS</a> '
            '· <a href="/es/" lang="es">Español</a> '
            f'· <a href="{GITHUB}">Dataset on GitHub (dataset CC BY 4.0, code MIT)</a>'
        )
        home = "/"
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | FreeQuota</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#171221">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="{esc(url)}">{hreflang}{robots}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(url)}">
<meta property="og:site_name" content="FreeQuota">
<meta property="og:image" content="{BASE}/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="FreeQuota — verified free tiers for AI APIs and developer services">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE}/og.png">
<link rel="alternate" type="application/rss+xml" title="FreeQuota — free tier changes" href="/feed.xml">
{json_ld_script(json_ld)}<link rel="stylesheet" href="/styles.css?v={ASSET_VERSION}"></head>
<body><div class="wrap"><header style="padding:24px 0"><a href="{home}">← FreeQuota</a>{switcher}</header>
{body}
<footer>{footer}</footer>
</div><script>document.querySelectorAll('[data-lang-switch]').forEach(function(a){{if(location.search)a.href+=location.search}})</script>{PAGEVIEW_BEACON}</body></html>
"""


# ---------------------------------------------------------------- hubs
# slug -> (use_case, title, allowed categories, excluded ids, excluded tagline terms)
# The category gate decontaminates hubs: the LLM hub takes only llm-api
# (coding tools, even free ones like Antigravity/Kilo, live in the coding
# hub -- an app/CLI is not an LLM API), and the music hub drops pure TTS /
# speech / podcast tools that list "music" alongside "voice".
HUBS = {
    "free-llm-apis": (
        "code", "Free LLM APIs",
        {"llm-api"}, set(), (),
    ),
    "free-ai-coding-tools": (
        "code", "Free AI coding tools",
        {"ai-coding"}, set(), (),
    ),
    "free-ai-image-generators": (
        "images", "Free AI image generators",
        {"image", "ai-image-editing"}, {"cloudinary", "imagekit"}, (),
    ),
    "free-ai-video-generators": (
        "video", "Free AI video generators",
        {"ai-video", "video"}, {"daily", "livekit"}, (),
    ),
    "free-ai-music-generators": (
        "music", "Free AI music generators",
        {"music-audio", "ai-audio"}, set(),
        ("text-to-speech", "voiceover", "speech", "podcast",
         "noise cancellation", "recording studio", "deepfake"),
    ),
    "free-ai-writing-tools": (
        "write", "Free AI writing tools",
        {"ai-writing"}, set(), (),
    ),
    "free-ai-chatbots": (
        "chat", "Free AI chatbots",
        {"ai-app"},
        {"gamma-app", "canva-ai-app", "capcut-app", "descript-app",
         "notion-ai-app", "grammarly-app", "quillbot-app"},
        (),
    ),
}
# Writing tools that live in the ai-app category but genuinely belong here.
HUB_EXTRA_IDS = {"free-ai-writing-tools": {"grammarly-app", "quillbot-app"}}


def hub_members(slug):
    use, _title, categories, excluded, bad_terms = HUBS[slug]
    extra = HUB_EXTRA_IDS.get(slug, set())
    items = []
    for s in services:
        if s["id"] in excluded:
            continue
        if s["id"] not in extra:
            if use not in (s.get("use_cases") or []):
                continue
            if s.get("category") not in categories:
                continue
            tagline = (s.get("tagline") or "").lower()
            if any(term in tagline for term in bad_terms):
                continue
        items.append(s)
    # Free tier first, then quality frontier > strong > good > basic > unrated.
    items.sort(key=lambda s: (
        0 if s.get("has_free_tier") else 1,
        QUALITY_RANK.get(s.get("quality_tier"), 4),
        s["name"].lower(),
    ))
    return items


hub_items = {slug: hub_members(slug) for slug in HUBS}
service_hub = {}
for slug, items in hub_items.items():
    for s in items:
        service_hub.setdefault(s["id"], slug)


_ACRONYMS = {"ai": "AI", "llm": "LLM", "api": "API", "ci": "CI",
             "ocr": "OCR", "cms": "CMS", "sms": "SMS"}

# Human labels for every category / use case: raw slugs are values,
# never visible text (mirrors site/retention.js categoryLabel).
_CATEGORY_LABELS_EN = {
    "ai-agents": "AI agents", "ai-app": "AI apps", "ai-audio": "AI audio",
    "ai-coding": "AI coding", "ai-data": "AI data", "ai-design": "AI design",
    "ai-ecommerce": "AI e-commerce", "ai-education": "AI education",
    "ai-finance": "AI finance", "ai-health": "AI health",
    "ai-image-editing": "AI image editing",
    "ai-infra": "AI infrastructure", "ai-legal": "AI legal",
    "ai-marketing": "AI marketing", "ai-presentations": "AI presentations",
    "ai-productivity": "AI productivity", "ai-real-estate": "AI real estate",
    "ai-resume": "AI resumes", "ai-support": "AI support",
    "ai-translation": "AI translation", "ai-video": "AI video",
    "ai-writing": "AI writing", "analytics": "Analytics",
    "auth": "Authentication", "chat": "Chat", "ci": "CI/CD", "cms": "CMS",
    "database": "Databases", "design": "Design", "docs": "Docs",
    "email": "Email", "embeddings": "Embeddings",
    "error-tracking": "Error tracking", "feature-flags": "Feature flags",
    "forms": "Forms", "hosting": "Hosting", "image": "Images",
    "llm-api": "LLM APIs", "maps": "Maps", "monitoring": "Monitoring",
    "music-audio": "Music & audio", "observability": "Observability",
    "ocr": "OCR", "other-dev": "Other developer tools",
    "payments": "Payments", "queues": "Queues", "scheduling": "Scheduling",
    "scraping": "Web scraping", "search-api": "Search APIs",
    "secrets": "Secrets management", "security": "Security", "sms": "SMS",
    "speech": "Speech", "storage": "Storage", "testing": "Testing",
    "translation": "Translation", "uptime": "Uptime monitoring",
    "video": "Video", "workflow-automation": "Workflow automation",
}
_CATEGORY_LABELS_ES = {
    "ai-agents": "Agentes de IA", "ai-app": "Apps de IA",
    "ai-audio": "Audio con IA", "ai-coding": "Programación con IA",
    "ai-data": "Datos con IA", "ai-design": "Diseño con IA",
    "ai-ecommerce": "Comercio electrónico con IA",
    "ai-education": "Educación con IA", "ai-finance": "Finanzas con IA",
    "ai-health": "Salud con IA",
    "ai-image-editing": "Edición de imágenes con IA",
    "ai-infra": "Infraestructura de IA", "ai-legal": "Legal con IA",
    "ai-marketing": "Marketing con IA",
    "ai-presentations": "Presentaciones con IA",
    "ai-productivity": "Productividad con IA",
    "ai-real-estate": "Inmobiliaria con IA",
    "ai-resume": "Currículums con IA", "ai-support": "Soporte con IA",
    "ai-translation": "Traducción con IA", "ai-video": "Vídeo con IA",
    "ai-writing": "Escritura con IA", "analytics": "Analítica",
    "auth": "Autenticación", "chat": "Chat", "ci": "CI/CD", "cms": "CMS",
    "database": "Bases de datos", "design": "Diseño", "docs": "Documentos",
    "email": "Correo", "embeddings": "Embeddings",
    "error-tracking": "Seguimiento de errores",
    "feature-flags": "Feature flags", "forms": "Formularios",
    "hosting": "Alojamiento web", "image": "Imágenes",
    "llm-api": "API de LLM", "maps": "Mapas", "monitoring": "Monitorización",
    "music-audio": "Música y audio", "observability": "Observabilidad",
    "ocr": "OCR", "other-dev": "Otras herramientas de desarrollo",
    "payments": "Pagos", "queues": "Colas",
    "scheduling": "Citas y horarios", "scraping": "Extracción web",
    "search-api": "API de búsqueda", "secrets": "Gestión de secretos",
    "security": "Seguridad", "sms": "SMS", "speech": "Voz",
    "storage": "Almacenamiento", "testing": "Pruebas",
    "translation": "Traducción",
    "uptime": "Monitorización de disponibilidad", "video": "Vídeo",
    "workflow-automation": "Automatización de flujos",
}
_USE_CASE_LABELS_EN = {
    "agents": "Agents", "analytics": "Analytics", "auth": "Authentication",
    "automation": "Automation", "career": "Career", "chat": "Chat",
    "ci": "CI/CD", "cms": "CMS", "code": "Coding", "data": "Data",
    "database": "Databases", "design": "Design", "docs": "Documents",
    "ecommerce": "E-commerce", "email": "Email", "finance": "Finance",
    "forms": "Forms", "health": "Health", "hosting": "Hosting",
    "images": "Images", "legal": "Legal", "maps": "Maps",
    "marketing": "Marketing", "meetings": "Meetings",
    "monitoring": "Monitoring", "music": "Music", "payments": "Payments",
    "presentations": "Presentations", "productivity": "Productivity",
    "queues": "Queues", "real-estate": "Real estate",
    "realtime": "Realtime", "research": "Research",
    "scheduling": "Scheduling", "security": "Security",
    "storage": "Storage", "study": "Study", "support": "Support",
    "testing": "Testing", "translate": "Translation", "video": "Video",
    "voice": "Voice", "write": "Writing",
}
_USE_CASE_LABELS_ES = {
    "agents": "Agentes", "analytics": "Analítica", "auth": "Autenticación",
    "automation": "Automatización", "career": "Carrera profesional",
    "chat": "Chat", "ci": "CI/CD", "cms": "CMS", "code": "Programación",
    "data": "Datos", "database": "Bases de datos", "design": "Diseño",
    "docs": "Documentos", "ecommerce": "Comercio electrónico",
    "email": "Correo", "finance": "Finanzas", "forms": "Formularios",
    "health": "Salud", "hosting": "Alojamiento web", "images": "Imágenes",
    "legal": "Legal", "maps": "Mapas", "marketing": "Marketing",
    "meetings": "Reuniones", "monitoring": "Monitorización",
    "music": "Música", "payments": "Pagos",
    "presentations": "Presentaciones", "productivity": "Productividad",
    "queues": "Colas", "real-estate": "Inmobiliaria",
    "realtime": "Tiempo real", "research": "Investigación",
    "scheduling": "Citas y horarios", "security": "Seguridad",
    "storage": "Almacenamiento", "study": "Estudio", "support": "Soporte",
    "testing": "Pruebas", "translate": "Traducción", "video": "Vídeo",
    "voice": "Voz", "write": "Escritura",
}


def _humanize_slug(slug):
    return " ".join(_ACRONYMS.get(w, w.capitalize())
                    for w in (slug or "service").split("-"))


def category_label(category, lang="en"):
    labels = _CATEGORY_LABELS_ES if lang == "es" else _CATEGORY_LABELS_EN
    return (labels.get(category) or _CATEGORY_LABELS_EN.get(category)
            or _humanize_slug(category))


def use_case_label(use_case, lang="en"):
    labels = _USE_CASE_LABELS_ES if lang == "es" else _USE_CASE_LABELS_EN
    return (labels.get(use_case) or _USE_CASE_LABELS_EN.get(use_case)
            or _humanize_slug(use_case))


def use_cases_label(service, lang="en"):
    return ", ".join(use_case_label(u, lang)
                     for u in (service.get("use_cases") or []))


def access_label(s):
    return {"api": "API", "app": "App / web",
            "both": "API + app"}.get(s.get("access_type"), "Unknown")


def decision_value(s, key):
    """Yes/No for captured decision fields; explicit Unknown when the
    field was captured but null; None (row omitted) when absent."""
    if key not in s:
        return None
    return yes_no(s.get(key)) or "Unknown (not stated on the official page)"


def breadcrumb(s):
    slug = service_hub.get(s["id"])
    if slug:
        middle = f'<a href="/best/{slug}/">{esc(HUBS[slug][1])}</a>'
    else:
        middle = '<a href="/services/">All services</a>'
    return (
        '<nav aria-label="Breadcrumb"><ol style="display:flex;gap:6px;'
        'list-style:none;padding:0;margin:0 0 12px;flex-wrap:wrap">'
        '<li><a href="/">Home</a></li><li aria-hidden="true">›</li>'
        f"<li>{middle}</li>"
        '<li aria-hidden="true">›</li>'
        f'<li aria-current="page">{esc(s["name"])}</li></ol></nav>'
    )


def alternatives(s, limit=5):
    """Same use_cases and/or category, free tiers preferred, max `limit`."""
    my_uses = set(s.get("use_cases") or [])
    scored = []
    for other in services:
        if other["id"] == s["id"]:
            continue
        shared = len(my_uses & set(other.get("use_cases") or []))
        same_category = other.get("category") == s.get("category")
        if not shared and not same_category:
            continue
        scored.append((other, shared, same_category))
    scored.sort(key=lambda t: (
        0 if t[0].get("has_free_tier") else 1,   # prefer free
        -t[1],                                    # most shared use cases
        0 if t[2] else 1,                         # then same category
        QUALITY_RANK.get(t[0].get("quality_tier"), 4),
        t[0]["name"].lower(),
    ))
    return [t[0] for t in scored[:limit]]


# ------------------------------------------------- alternatives & compare
# Curated by prominence (the services people actually search alternatives
# for), not by any traffic data we do not have. Ids are dataset ids, so
# e.g. ChatGPT is "chatgpt-app". Anything missing from the dataset is
# skipped silently rather than generating a broken page.
TOP_ALTERNATIVE_IDS = [
    "chatgpt-app", "claude-app", "gemini-app", "perplexity-app",
    "cursor", "github-copilot-free", "midjourney", "leonardo-ai",
    "suno", "elevenlabs", "runway", "notion-ai-app", "canva-ai-app",
    "figma", "vercel", "supabase", "groq", "openai-api",
    "deepseek-chat-app", "kimi-app",
]
TOP_ALTERNATIVES = [by_id[i] for i in TOP_ALTERNATIVE_IDS if i in by_id]
TOP_ALTERNATIVE_ID_SET = {s["id"] for s in TOP_ALTERNATIVES}

COMPARE_PAIRS = [
    ("chatgpt-app", "claude-app"),
    ("gemini-app", "chatgpt-app"),
    ("perplexity-app", "chatgpt-app"),
    ("cursor", "github-copilot-free"),
    ("suno", "udio"),
    ("midjourney", "leonardo-ai"),
    ("groq", "cerebras"),
    ("deepseek-chat-app", "kimi-app"),
    ("elevenlabs", "playht"),
    ("openai-api", "anthropic-api"),
    ("google-gemini-api", "openrouter-free"),
    ("runway", "kling-ai"),
    ("vercel", "netlify"),
    ("supabase", "firebase"),
    ("figma", "canva-ai-app"),
]
COMPARE_PAIRS = [(a, b) for a, b in COMPARE_PAIRS if a in by_id and b in by_id]


def compare_slug(a_id, b_id):
    return f"{a_id}-vs-{b_id}"


# ------------------------------------------------------- indexation gate
# Template-level gate: a generated page is indexable only when it has
# both demand and density. Demand = the curated lists above (services
# people actually search alternatives/comparisons for) and the six hub
# categories; density = enough real dataset content on the page itself.
# Pages that fail stay published and linked (follow) but carry
# noindex,follow and are excluded from every sitemap segment, so thin
# template pages cannot dilute the index. Spanish mirrors inherit the
# gate of their English counterpart. Thresholds are deliberately below
# current dense pages and above the thinnest ones (e.g. infra compare
# pairs with ~11 populated rows vs 17-21 for AI pairs).
GATE = {
    "alternatives_min_matches": 8,
    "alternatives_min_free": 5,
    "compare_min_rows": 14,
    "hub_min_free": 8,
    "weekly_min_changes": 1,
}
noindex_paths = set()


def gate(path, indexable):
    """Record the gate decision for `path`; return it for page()."""
    if not indexable:
        noindex_paths.add(path)
    return indexable


def alternatives_indexable(s):
    alts = alternatives(s, limit=12)
    return (len(alts) >= GATE["alternatives_min_matches"]
            and sum(1 for a in alts if a.get("has_free_tier"))
            >= GATE["alternatives_min_free"])


def compare_indexable(a, b, populated_rows):
    return (populated_rows >= GATE["compare_min_rows"]
            and bool(a.get("verified_at")) and bool(b.get("verified_at")))


def hub_indexable(slug):
    return (sum(1 for s in hub_items[slug] if offer_kind(s) == "free")
            >= GATE["hub_min_free"])


def yes_no(value):
    if value is True:
        return "Yes"
    if value is False:
        return "No"
    return None


def has_real_free_models(s):
    models = (s.get("free_models") or "").strip()
    return bool(models) and not models.lower().startswith(("none", "no "))


def offer_kind(s):
    """Bucket derived from the ficha itself (export_dataset.offer_type):
    recurring_free -> free; trial_credit/one_time_package -> trial;
    paid_only/unknown -> no-free; a dated end already passed -> expired.
    A recurring tier with a one-time bonus stays "free", never "credits"."""
    # Expired only when an end word sits next to a past date in the
    # offer text itself; a verification date in notes ("pricing page
    # returned 404 on 2026-12-17 ... until pricing returns") is not an end.
    text = " ".join(str(s.get(k) or "") for k in ("free_tier", "expires")).lower()
    today = datetime.now(timezone.utc).date().isoformat()
    for m in re.finditer(r"20\d\d-\d\d-\d\d", text):
        window = text[max(0, m.start() - 45):m.end() + 45]
        if m.group(0) < today and re.search(
                r"through|until|retired|winding down|ends?\b|expired|shut ?down",
                window):
            return "expired"
    if derived_service_status(s) in ("closed", "winding_down"):
        return "closed"
    kind = derived_offer_type(s)
    if kind == "recurring_free":
        return "free"
    if kind == "finite_free":
        return "finite"
    if kind in ("trial_credit", "one_time_package"):
        return "trial"
    return "no-free"

def hub_buckets(items):
    """(free, trial, other) rows; counts always carry this denominator."""
    free = [s for s in items if offer_kind(s) == "free"]
    trial = [s for s in items if offer_kind(s) in ("trial", "finite")]
    other = [s for s in items if offer_kind(s) in ("no-free", "expired", "closed")]
    assert len(free) + len(trial) + len(other) == len(items)
    return free, trial, other

OFFER_LABEL = {"free":"Free tier","trial":"Trial / one-time (not a free tier)","finite":"Finite free quota (does not renew)","closed":"Closed / winding down","credits":"Credits","no-free":"No free tier","expired":"Expired / ended"}
OFFER_LABEL_ES = {"free":"Nivel gratuito","trial":"Prueba / paquete único (no es nivel gratuito)","finite":"Cuota gratuita finita (no se renueva)","closed":"Cerrado / en cierre","credits":"Créditos","no-free":"Sin nivel gratuito","expired":"Vencido / terminado"}

def hub_criterion(items, lang="en"):
    asof = max((s.get("verified_at") or "" for s in items), default="")
    if lang=="es":
        return (f"<p class='sub'>Criterio: solo ofertas vigentes etiquetadas por tipo "
          f"(nivel gratuito, créditos o prueba nunca mezclados como «gratis»); vencidos y sin nivel gratuito van aparte. "
          f"Orden: nivel gratuito primero, luego calidad registrada (frontier, strong, good) y nombre; nadie paga por posición. "
          f"Datos verificados hasta {esc(asof)}; cada fila muestra tarjeta, caducidad y fecha.</p>")
    return (f"<p class='sub'>Criterion: current offers only, hard-labelled by kind "
      f"(free tier, credits and trials are never mixed as “free”); expired and no-free services are listed separately. "
      f"Order: free tier first, then recorded quality (frontier, strong, good), then name; nobody pays for position. "
      f"Data verified through {esc(asof)}; every row shows card, expiry and verification date.</p>")

def hub_meta(s, lang="en"):
    card = s.get("card_required")
    if lang=="es":
        card_t = "tarjeta: sí" if card is True else "tarjeta: no" if card is False else "tarjeta: no consta"
        return f"{esc(OFFER_LABEL_ES[offer_kind(s)])} · {card_t} · caducidad: {esc(s.get('expires') or 'no consta')} · verificado {esc(s.get('verified_at') or '—')}"
    card_t = "card: yes" if card is True else "card: no" if card is False else "card: unknown"
    return f"{esc(OFFER_LABEL[offer_kind(s)])} · {card_t} · expires: {esc(s.get('expires') or 'unknown')} · verified {esc(s.get('verified_at') or '—')}"

# ---------------------------------------------------------------- service pages
for s in services:
    free = bool(s.get("has_free_tier"))
    if free:
        title = f"{s['name']} free tier"
        extras = []
        if has_real_free_models(s):
            extras.append("free models")
        if s.get("benchmark"):
            extras.append("benchmark")
        if extras:
            title += ", " + " & ".join(extras)
        h1 = f"{s['name']} free tier"
    else:
        title = f"{s['name']}: no free tier, alternatives"
        h1 = f"{s['name']}: no free tier"
    desc = f"{s['name']}: {s.get('free_tier') or s.get('tagline') or ''}"

    banner = ""
    if not free:
        banner = (
            '<p role="note" style="border:2px solid currentColor;'
            'border-radius:8px;padding:12px 16px"><strong>No recurring free tier.</strong> '
            f"{esc(s['name'])} does not currently offer a recurring free tier. "
            "Any one-time trial, credit or paid details below are labelled as such so you can "
            'compare — see the <a href="#alternatives">alternatives</a> '
            "for options with a real free tier.</p>"
        )

    _bench_flag = s.get("is_free_model_benchmarked")
    _bench_label = ("Yes — benchmarked model is the free one" if _bench_flag is True
        else "No — benchmark is paid/flagship, not the free tier" if _bench_flag is False
        else "Unknown — benchmark text does not say whether the model is free")
    _region_struct = (
        f"Scope: {str(s.get('region_scope') or 'unknown').replace('_', ' ')}"
        + (f"; explicitly excluded: {', '.join(s['excluded_countries'])}" if s.get("excluded_countries") else "")
        + (f"; supported list states {s['supported_country_count']} countries" if s.get("supported_country_count") else "")
        + ("; unknown never means available everywhere" if s.get("region_scope") == "unknown" else ""))
    _status = derived_service_status(s)
    quota_rows = [
        ("Service status", {"closed": "Closed — service shut down (see verified text below)",
                            "winding_down": "Winding down / closed to new users (see verified text below)",
                            "open": "Open — no closure recorded in the verified text"}[_status]),
        ("Offer type", {"recurring_free": "Recurring free tier",
                        "trial_credit": "Trial / one-time credit (not a recurring free tier)",
                        "one_time_package": "One-time package (not a recurring free tier)",
                        "paid_only": "Paid only (no free offer)",
                        "unknown": "Unknown — text does not settle it"}.get(
                            derived_offer_type(s), derived_offer_type(s))),
        ("Expires", s.get("expires") or "Unknown (not stated on the official page)"),
        ("Free models", s.get("free_models")),
        ("Paid unlocks", s.get("paid_models")),
        ("Paid from", s.get("paid_from") or "Unknown (not stated on the official page)"),
        ("Context window", s.get("context_window")),
        ("Access", access_label(s)),
        ("Category", category_label(s.get("category"))),
        ("Use cases", use_cases_label(s)),
        ("Specialty", str(s.get("specialty") or "").replace("_", " ").capitalize() or None),
    ]
    quality_rows = [
        ("Benchmark (separate from quota)", s.get("benchmark") or "No benchmark recorded"),
        ("Is the free model benchmarked?", _bench_label if s.get("benchmark") else "Unknown — no benchmark recorded"),
        ("Quality tier", str(s.get("quality_tier") or "").replace("_", " ").capitalize() or None),
        ("Best for", s.get("best_for")),
    ]
    tradeoff_rows = [
        ("Regions", s.get("regions") or "Unknown — no sourced region statement recorded"),
        ("Structured region", _region_struct),
        ("Trains on free-tier data", decision_value(s, "trains_on_data_free")),
        ("Ads on free tier", decision_value(s, "ads_free_tier")),
        ("Notes", s.get("notes")),
        ("Decision notes", s.get("decision_notes")),
    ]
    def _rows_table(rows):
        return "<table>" + "".join(
            f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in rows if v) + "</table>"
    table = (
        '<nav class="service-tabs" aria-label="Service sections">'
        '<a href="#quotas">Quotas</a> <a href="#quality">Quality</a> '
        '<a href="#trade-offs">Trade-offs</a></nav>'
        '<section id="quotas"><h2>Quotas</h2>' + _rows_table(quota_rows) + '</section>'
        '<section id="quality"><h2>Quality</h2><p>Benchmarks measure model quality, '
        'not the free quota above.</p>' + _rows_table(quality_rows) + '</section>'
        '<section id="trade-offs"><h2>Trade-offs</h2>' + _rows_table(tradeoff_rows) + '</section>')

    source_bits = []
    if safe_https_url(s.get("source_url")):
        source_bits.append(
            f"Source: <a href=\"{esc(safe_https_url(s['source_url']))}\" rel=\"noopener\">official page</a>"
        )
    if s.get("verified_at"):
        source_bits.append(f"Verified {esc(s['verified_at'])}")
    if s.get("benchmark") and safe_https_url(s.get("benchmark_source_url")):
        source_bits.append(
            f"Benchmark source: <a href=\"{esc(safe_https_url(s['benchmark_source_url']))}\" rel=\"noopener\">source</a>"
        )
    if s.get("regions") and safe_https_url(s.get("regions_source_url")):
        source_bits.append(
            f"Regions source: <a href=\"{esc(safe_https_url(s['regions_source_url']))}\" rel=\"noopener\">source</a>"
        )
    if safe_https_url(s.get("url")):
        source_bits.append(
            f"<a href=\"{esc(safe_https_url(s['url']))}\" rel=\"noopener\">Visit {esc(s['name'])}</a>"
        )

    alts = alternatives(s)
    alt_html = ""
    if alts:
        items = "".join(
            f"<li><a href=\"/services/{esc(a['id'])}/\"><b>{esc(a['name'])}</b></a>"
            f" — {'free tier' if a.get('has_free_tier') else 'no free tier'}: "
            f"{esc(trunc(a.get('free_tier'), 140))}</li>"
            for a in alts
        )
        more = ""
        if s["id"] in TOP_ALTERNATIVE_ID_SET:
            more = (
                f'<p><a href="/alternatives/{esc(s["id"])}/">'
                f"See all alternatives to {esc(s['name'])}</a></p>"
            )
        alt_html = (
            f'<section id="alternatives"><h2>Alternatives to {esc(s["name"])}</h2>'
            f"<ul>{items}</ul>{more}</section>"
        )

    card_label = ("Yes — card required" if s.get("card_required") is True
                  else "No — no card required" if s.get("card_required") is False
                  else "Unknown — not stated on the official page")
    over_limit = s.get("over_limit_behavior") or (
        "Not stated on the official page — FreeQuota does not guess "
        "whether requests stop, queue, degrade or bill over the limit.")
    # Trap fields (data/trap-fields.json): null = not stated officially,
    # shown as unknown, never guessed. Scores carry their coverage.
    _trap = trap_by_id.get(s["id"], {})

    def _yn(v, yes, no):
        return yes if v is True else no if v is False else "Unknown — not stated on the official page"

    _trap_labels = [("Commercial use on free tier", _trap.get('commercial_use_free'), 'Allowed', 'Not allowed'),
        ("Watermark on free output", _trap.get('watermark_free'), 'Yes', 'No'),
        ("Phone required", _trap.get('phone_required'), 'Yes', 'No'),
        ("Auto-sleep on free tier", _trap.get('auto_sleep_free'), 'Yes', 'No')]
    trap_items = "".join(f"<li><strong>{esc(k)}:</strong> {esc(_yn(v, y, n))}</li>"
                         for k, v, y, n in _trap_labels if v is not None)
    _unknown = [k.lower() for k, v, _y, _n in _trap_labels if v is None]
    if _unknown:
        trap_items += ("<li><strong>Not stated on the official page:</strong> "
                       + esc(", ".join(_unknown)) + ".</li>")
    if _trap.get("generosity_score") is not None:
        _gmin = _trap.get("generosity_score_min", _trap["generosity_score"])
        _gmax = _trap.get("generosity_score_max", _trap["generosity_score"])
        _grange = (f"known points; possible range {esc(_gmin)}–{esc(_gmax)} "
                   f"if unknown inputs were unfavourable/favourable; "
                   if _gmax != _gmin else "")
        trap_items += (
            f"<li><strong>Generosity score:</strong> "
            f"{esc(_trap['generosity_score'])}/100 "
            f"{'provisional, ' if (_trap.get('generosity_coverage') or 0) < 1 else ''}"
            f"{_grange}"
            f"data coverage {esc(round((_trap.get('generosity_coverage') or 0) * 100))}%; "
            f"basis: terms of the offer, not quota size; "
            f"public formula, never sold; measures terms — free tier, no card, expiry, commercial use, ads/training — not quota size</li>"
        )
    if _trap.get("freshness_score") is not None:
        trap_items += (
            f"<li><strong>Freshness:</strong> {esc(_trap['freshness_score'])}/100; "
            f"next review due {esc(_trap.get('review_due'))}</li>"
        )
    if _trap.get("pros"):
        trap_items += (
            f"<li><strong>Pros</strong> (as of {esc(_trap.get('pros_cons_at'))}): "
            + esc("; ".join(_trap["pros"])) + "</li>"
        )
    if _trap.get("cons"):
        trap_items += (
            f"<li><strong>Cons</strong> (as of {esc(_trap.get('pros_cons_at'))}): "
            + esc("; ".join(_trap["cons"])) + "</li>"
        )
    if _trap.get("dropped_reason"):
        trap_items += (
            f"<li><strong>Free tier dropped:</strong> "
            f"{esc(_trap['dropped_reason'])}</li>"
        )
    trust = (
        '<section aria-label="Verified free-tier facts" style="border:1px solid '
        'currentColor;border-radius:8px;padding:12px 16px;margin:16px 0">'
        "<h2>Verified facts</h2><ul>"
        f"<li><strong>{'Exact free quota' if free else 'Trial/credit or offer (not a recurring free tier)'}:</strong> {esc(s.get('free_tier'))}</li>"
        f"<li><strong>Card required:</strong> {esc(card_label)}</li>"
        f"<li><strong>Over the limit:</strong> {esc(over_limit)}</li>"
        + trap_items
        + f"<li><strong>Verified:</strong> {esc(s.get('verified_at'))} against the "
        + (f'<a href="{esc(quota_source_url(s))}" rel="noopener">official source'
           + (f' (jump to the exact quota: “{esc(quota_phrase(s))}”)</a>'
              if quota_phrase(s) else "</a>")
           if safe_https_url(s.get("source_url")) else "official source")
        + "</li></ul></section>"
    )
    follow_section = (
        '<section aria-label="Follow verified changes">'
        f'<form data-follow-form data-service="{esc(s["id"])}" novalidate '
        'data-msg-required-en="Enter an address first." '
        'data-msg-required-es="Escribe una dirección primero." '
        'data-msg-email-en="Enter a valid email address (you@example.com)." '
        'data-msg-email-es="Escribe un correo válido (tu@ejemplo.com)." '
        'data-msg-webhook-en="Enter a valid https webhook URL." '
        'data-msg-webhook-es="Escribe una URL de webhook https válida." '
        'data-msg-consent-en="Tick the consent box first." '
        'data-msg-consent-es="Marca el consentimiento primero.">'
        f'<p><strong>Follow {esc(s["name"])}</strong> — get an alert only '
        "when a <em>verified</em> free-tier change is published (before/"
        "after when stated, official source, date). No newsletter, no "
        "spam; one-click unsubscribe in every alert.</p>"
        '<label>Channel <select name="channel" '
        'onchange="var t=this.form.target,w=this.value===\'webhook\';'
        "t.type=w?'url':'email';t.inputMode=w?'url':'email';"
        "t.autocomplete=w?'url':'email';"
        "t.placeholder=w?'https://example.com/hook':'you@example.com'\">"
        '<option value="email">Email</option>'
        '<option value="webhook">Webhook (https)</option></select></label> '
        '<label>Address <input type="email" inputmode="email" '
        'autocomplete="email" name="target" required '
        'placeholder="you@example.com"></label> '
        '<label><input type="checkbox" name="consent" required> '
        "I consent to alerts for this service only</label> "
        '<button type="submit">Follow</button> '
        '<span data-follow-status role="status" aria-live="polite"></span>'
        '</form>'
        # Client validation in capture phase, before analytics.js (bubble
        # phase on document) can fetch; messages come from data attributes.
        '<script>(function(){var f=document.querySelector("[data-follow-form]");'
        'if(!f)return;f.addEventListener("submit",function(e){'
        'var es=document.documentElement.lang==="es",'
        'out=f.querySelector("[data-follow-status]"),'
        'ch=f.channel.value,v=f.target.value.trim(),msg="";'
        'if(!v)msg=f.dataset[es?"msgRequiredEs":"msgRequiredEn"];'
        'else if(ch==="email"&&!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(v))'
        'msg=f.dataset[es?"msgEmailEs":"msgEmailEn"];'
        'else if(ch==="webhook"){try{var u=new URL(v);'
        'if(u.protocol!=="https:")throw 0;}catch(_){'
        'msg=f.dataset[es?"msgWebhookEs":"msgWebhookEn"];}}'
        'if(!msg&&!f.consent.checked)'
        'msg=f.dataset[es?"msgConsentEs":"msgConsentEn"];'
        'if(msg){e.preventDefault();e.stopPropagation();'
        'out.textContent=msg;f.target.focus();}},true);})();</script>'
        '</section>'
    )
    _bst = derived_service_status(s); _bof = derived_offer_type(s)
    _blabel = ("closed" if _bst == "closed" else "winding down" if _bst == "winding_down"
               else "finite free quota" if _bof == "finite_free"
               else "free tier" if _bof == "recurring_free" and free
               else "no recurring free tier")
    owner_badge = (
        f'<p>Embed the dated verified badge (Markdown): <code>[![{esc(s["name"])} '
        f'{_blabel} '
        f'verified {esc(s.get("verified_at"))}]'
        f'(https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/badge/{esc(s["id"])}.svg)]'
        f'({BASE}/services/{esc(s["id"])}/)</code></p>'
        f'<p>HTML (falls back to a grey "unknown" badge if the live badge '
        f'cannot load, never to a green verified claim): <code>'
        f'&lt;a href="{BASE}/services/{esc(s["id"])}/"&gt;&lt;img '
        f'src="https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/badge/{esc(s["id"])}.svg" '
        f'onerror="this.onerror=null;this.src=\'{BASE}/badge-static/free-tier-unknown.svg\'" '
        f'alt="{esc(s["name"])} {_blabel} verified by FreeQuota"&gt;&lt;/a&gt;</code></p>'
    )
    # Completeness/claim is deliberately a separate section from the
    # verified-facts box above: owner-claimed (domain proof) must never
    # blur with verified (FreeQuota's own free-tier check).
    claim_section = (
        '<section aria-label="Listing claim" style="border:1px dashed '
        'currentColor;border-radius:8px;padding:12px 16px;margin:16px 0">'
        "<h2>For owners</h2>" + owner_badge + "<h3>Listing completeness</h3>"
        f'<p><img src="{WORKER}/api/service-claim/badge/{esc(s["id"])}.svg" '
        f'alt="FreeQuota listing completeness for {esc(s["name"])}" '
        'height="20"></p>'
        "<p>This badge reports how complete the listing data is and "
        "whether the owner has claimed it by proving control of the "
        "service domain. It is separate from the verified free-tier "
        "badge above. " + CLAIM_FREE_EN + "</p>"
        f'<p><a href="/claim/?service={esc(s["id"])}">Claim this '
        "listing (free)</a></p></section>"
    )
    _hist = [c for c in changes if c.get("service_id") == s["id"]
             or (c.get("service") or "").lower() == s["name"].lower()]
    _hist = dedupe_changes(_hist)
    _hist.sort(key=lambda c: c.get("date") or "", reverse=True)
    history_html = ("<section id='history'><h2>Verified change history</h2>"
        + ("<ul>" + "".join(
            f"<li><time>{esc(c.get('date'))}</time> — {esc(human_change_summary(c.get('summary')))}"
            + (f" <a href=\"{esc(safe_https_url(c['source_url']))}\" rel=\"noopener\">official source</a>"
               if safe_https_url(c.get("source_url")) else "")
            + (f" <a href=\"{esc(safe_https_url(c['archive_url']))}\" rel=\"noopener\">archived evidence</a>" if safe_https_url(c.get("archive_url")) else "")
            + (f" <strong>Conflict published:</strong> {esc(c.get('conflict'))}" if c.get("conflict") else "") + "</li>"
            for c in _hist) + "</ul>" if _hist else
           "<p>No verified changes recorded yet for this service.</p>")
        + ("<h3>Published conflicts</h3><ul>"+"".join(f"<li>{esc(x.get('date'))} — {esc(x.get('summary'))} pricing: {esc(x.get('pricing_value'))}; docs: {esc(x.get('docs_value'))}</li>" for x in conflicts if x.get("service_id")==s["id"])+"</ul>" if any(x.get("service_id")==s["id"] for x in conflicts) else "")
        + "</section>")
    _visit = (f'<a class="btn" href="{esc(safe_https_url(s["url"]))}" rel="noopener">Visit {esc(s["name"])}</a> '
              if safe_https_url(s.get("url")) else "")
    _es_hub = service_hub.get(s["id"])
    _es_link = (f"/es/best/{_es_hub}/" if _es_hub else f"/es/?q={esc(s['name'])}")
    actions = ("<p class='actions'>" + _visit
        + f'<a href="/?compare={esc(s["id"])}">Compare</a> · '
        + f'<a href="/?stack={esc(s["id"])}">Add to Mi Stack / share stack</a> · '
        + f'<a href="/services/{esc(s["id"])}/">Share this page</a> · '
        + f'<a data-lang-switch href="{_es_link}" hreflang="es" lang="es">Español (categoría)</a></p>')
    body = (
        breadcrumb(s)
        + f"<h1>{esc(h1)}</h1><p class='sub'>{esc(s.get('tagline'))}</p>"
        + banner + trust + actions + table
        + f"<p>{' · '.join(source_bits)}</p>"
        + history_html + alt_html + report_section(s) + follow_section
        + claim_section
        + SUPPORT_LINE
    )
    hub_slug = service_hub.get(s["id"])
    crumb_items = [("Home", "/")]
    if hub_slug:
        crumb_items.append((HUBS[hub_slug][1], f"/best/{hub_slug}/"))
    else:
        crumb_items.append(("All services", "/services/"))
    crumb_items.append((s["name"], None))
    # Short descriptions get a factual suffix (perf-seo #10).
    if len(desc) < 70:
        desc += " Card required, expiry and official source on FreeQuota."
    written += write_if_changed(
        SITE / "services" / s["id"] / "index.html",
        page(title, desc, body, f"/services/{s['id']}/",
             json_ld=breadcrumb_ld(crumb_items)),
    )

# ---------------------------------------------------------------- hub pages
for slug, (_use, title, _cats, _ex, _terms) in HUBS.items():
    items = hub_items[slug]
    free_items, trial_items, paid_items = hub_buckets(items)

    def hub_row(s):
        quality = f" · {esc(s['quality_tier'])}" if s.get("quality_tier") else ""
        return (
            f"<div class='change'><a href='/services/{esc(s['id'])}/'>"
            f"<b>{esc(s['name'])}</b></a>{quality} — "
            f"{esc(trunc(s.get('free_tier'), 140))}<br><small>{hub_meta(s)} · "
            f"<a href='/?compare={esc(s['id'])}'>Compare</a></small></div>"
        )

    body = (
        f"<h1>{esc(title)}</h1>"
        f"<p class='sub'>{len(free_items)} recurring free tiers of "
        f"{len(items)} listed here (plus {len(trial_items)} trial/one-time "
        f"offers and {len(paid_items)} with no free tier or expired, "
        "listed separately below), verified against official pages.</p>"
        + hub_criterion(items)
        + "".join(hub_row(s) for s in free_items)
    )
    if trial_items:
        body += "<h2>Trials / one-time offers (not free tiers)</h2>" + "".join(hub_row(s) for s in trial_items)
    if paid_items:
        body += "<h2>No free tier / expired</h2>" + "".join(hub_row(s) for s in paid_items)
    body += SPONSOR_SLOT + category_sponsor_slot(slug) + SUPPORT_LINE
    desc = (
        f"{len(free_items)} recurring free tiers of {len(items)} listed: "
        + ", ".join(s["name"] for s in free_items[:5])
    )
    written += write_if_changed(
        SITE / "best" / slug / "index.html",
        page(title, desc, body, f"/best/{slug}/",
             indexable=gate(f"/best/{slug}/", hub_indexable(slug)),
             alternates=(("en", f"/best/{slug}/"), ("es", f"/es/best/{slug}/")),
             json_ld=[breadcrumb_ld([("Home", "/"), ("Categories", "/best/"),
                                     (title, None)]),
                      item_list_ld(title, free_items)]),
    )

# ------------------------------------------------------- index pages
# /services/ links every service statically (132 were orphans reachable
# only via the JS home grid + sitemap); /best/ indexes the hubs.
# "Real free tier" = recurring + open: finite/closed/winding-down
# offers never inflate the headline count.
free_total = sum(1 for s in services if offer_kind(s) == "free"
                 and derived_service_status(s) == "open")
# Exact partition (cycle28): real + finite-open + winding-with-free +
# no-free-tier = total. "211 with none" (total - real) conflated the
# last three groups on /services/ and /data/; name every group.
_part_finite = sum(1 for s in services
                   if derived_offer_type(s) == "finite_free"
                   and derived_service_status(s) == "open")
_part_winding = sum(1 for s in services if s.get("has_free_tier")
                    and derived_service_status(s) == "winding_down")
_part_none = sum(1 for s in services if not s.get("has_free_tier"))
assert free_total + _part_finite + _part_winding + _part_none == len(services)
by_category = {}
for s in services:
    by_category.setdefault(s.get("category") or "other", []).append(s)
services_index_body = (
    "<h1>All services</h1>"
    f"<p class='sub'>All {len(services)} services tracked by FreeQuota "
    f"({free_total} with a real free tier, {_part_finite} with a "
    f"finite free quota, {_part_winding} winding down with a free "
    f"tier, {_part_none} with no free tier), grouped "
    "by category and verified against official pages.</p>"
    '<form action="/" method="get" role="search">'
    '<label>Search the directory <input type="search" name="q" '
    'placeholder="e.g. free LLM API, image generator"></label> '
    '<button type="submit">Search</button></form>'
)
for category in sorted(by_category, key=lambda c: category_label(c).lower()):
    members = sorted(by_category[category], key=lambda s: s["name"].lower())
    services_index_body += (
        f"<h2>{esc(category_label(category))} ({len(members)})</h2><ul>"
        + "".join(
            f"<li><a href=\"/services/{esc(s['id'])}/\">{esc(s['name'])}</a>"
            f" — {'free tier' if s.get('has_free_tier') else 'no free tier'}"
            "</li>"
            for s in members
        )
        + "</ul>"
    )
services_index_body += SUPPORT_LINE
written += write_if_changed(
    SITE / "services" / "index.html",
    page("All services",
         f"All {len(services)} AI and developer services tracked by "
         f"FreeQuota, {free_total} with a verified free tier.",
         services_index_body, "/services/",
         json_ld=breadcrumb_ld([("Home", "/"), ("All services", None)])),
)

best_index_body = (
    "<h1>Free tiers by category</h1>"
    "<p class='sub'>Verified free options by category, free tiers first "
    "and ranked by recorded quality.</p>"
    + "".join(
        f"<div class='change'><a href='/best/{slug}/'>"
        f"<b>{esc(HUBS[slug][1])}</b></a> — "
        f"{sum(1 for s in hub_items[slug] if offer_kind(s) == 'free')} "
        f"recurring free tiers of {len(hub_items[slug])} listed</div>"
        for slug in HUBS
    )
    + '<p>Looking for something else? Browse <a href="/services/">all '
      f"{len(services)} services</a>.</p>"
    + SUPPORT_LINE
)
written += write_if_changed(
    SITE / "best" / "index.html",
    page("Free tiers by category",
         "Verified free LLM APIs, AI image, video, music, writing and "
         "chatbot options, ranked free-first.",
         best_index_body, "/best/",
         alternates=(("en", "/best/"), ("es", "/es/best/")),
         json_ld=breadcrumb_ld([("Home", "/"), ("Categories", None)])),
)

# ------------------------------------------------------- alternatives pages
def service_row(s, note=""):
    quality = f" · {esc(s['quality_tier'])}" if s.get("quality_tier") else ""
    badge = "" if s.get("has_free_tier") else " · <strong>no free tier</strong>"
    return (
        f"<div class='change'><a href='/services/{esc(s['id'])}/'>"
        f"<b>{esc(s['name'])}</b></a>{quality}{badge} — "
        f"{esc(trunc(s.get('free_tier'), 180))}{note}</div>"
    )


alt_index_rows = []
for s in TOP_ALTERNATIVES:
    alts = alternatives(s, limit=12)
    free_alts = [a for a in alts if a.get("has_free_tier")]
    status = (
        f"{esc(s['name'])} has a free tier: {esc(trunc(s.get('free_tier'), 180))}"
        if s.get("has_free_tier") else
        f"{esc(s['name'])} does not currently offer a free tier"
        + (f" — {esc(trunc(s.get('free_tier'), 180))}" if s.get("free_tier") else ".")
    )
    compare_links = "".join(
        f"<li><a href='/compare/{compare_slug(a, b)}/'>"
        f"{esc(by_id[a]['name'])} vs {esc(by_id[b]['name'])}</a></li>"
        for a, b in COMPARE_PAIRS if s["id"] in (a, b)
    )
    body = (
        '<nav aria-label="Breadcrumb"><ol style="display:flex;gap:6px;'
        'list-style:none;padding:0;margin:0 0 12px;flex-wrap:wrap">'
        '<li><a href="/">Home</a></li><li aria-hidden="true">›</li>'
        '<li><a href="/alternatives/">Alternatives</a></li>'
        '<li aria-hidden="true">›</li>'
        f'<li aria-current="page">{esc(s["name"])}</li></ol></nav>'
        f"<h1>Alternatives to {esc(s['name'])}</h1>"
        f"<p class='sub'>{esc(s.get('tagline'))}</p>"
        f"<p>{status}</p>"
        f"<p>The {len(alts)} services below are the closest matches in the "
        "FreeQuota dataset, matched by shared use cases "
        f"({esc(use_cases_label(s))}) and category "
        f"({esc(category_label(s.get('category')))}), with services that "
        "have a real free tier first and then by recorded quality tier "
        "(frontier, strong, good, basic). This is a dataset match, not a "
        "hand-picked ranking, and paid placement never affects it. Limits "
        "are verified against official pages; always confirm on the "
        "official page before depending on a free tier.</p>"
        + "".join(service_row(a) for a in alts)
        + f"<p><a href='/services/{esc(s['id'])}/'>"
          f"{esc(s['name'])} free-tier details</a></p>"
        + (f"<h2>Compare {esc(s['name'])}</h2><ul>{compare_links}</ul>"
           if compare_links else "")
        + SUPPORT_LINE
    )
    desc = (
        f"{len(free_alts)} alternatives to {s['name']} with a free tier: "
        + ", ".join(a["name"] for a in free_alts[:5])
    )
    written += write_if_changed(
        SITE / "alternatives" / s["id"] / "index.html",
        page(f"Alternatives to {s['name']}", desc, body,
             f"/alternatives/{s['id']}/",
             indexable=gate(f"/alternatives/{s['id']}/",
                            alternatives_indexable(s)),
             alternates=(("en", f"/alternatives/{s['id']}/"),
                         ("es", f"/es/alternatives/{s['id']}/")),
             json_ld=[breadcrumb_ld(
                 [("Home", "/"), ("Alternatives", "/alternatives/"),
                  (s["name"], None)]),
                 item_list_ld(f"Alternatives to {s['name']}", alts)]),
    )
    alt_index_rows.append(
        f"<div class='change'><a href='/alternatives/{esc(s['id'])}/'>"
        f"<b>Alternatives to {esc(s['name'])}</b></a> — "
        f"{len(free_alts)} of {len(alts)} listed matches have a free tier</div>"
    )

written += write_if_changed(
    SITE / "alternatives" / "index.html",
    page(
        "Free alternatives to popular services",
        "Alternatives with real free tiers to "
        + ", ".join(s["name"] for s in TOP_ALTERNATIVES[:5]) + " and more.",
        "<h1>Free alternatives to popular services</h1>"
        "<p class='sub'>Closest matches from the dataset for the services "
        "people most often look for alternatives to, free tiers first.</p>"
        + "".join(alt_index_rows) + SUPPORT_LINE,
        "/alternatives/",
        alternates=(("en", "/alternatives/"), ("es", "/es/alternatives/")),
    ),
)

# ------------------------------------------------------------ compare pages
COMPARE_FIELDS = [
    ("Offer type", lambda s: {
        "recurring_free": "recurring free tier",
        "finite_free": "finite free quota (does not renew)",
        "trial_credit": "trial/credit only",
        "one_time_package": "one-time package only",
        "paid_only": "paid only, no free tier",
        "unknown": ("no free tier (offer kind unknown)"
                    if s.get("has_free_tier") is False else "unknown"),
    }.get(derived_offer_type(s), derived_offer_type(s) or "unknown")),
    ("Service status", lambda s: derived_service_status(s)),
    ("Free tier", lambda s: ("Yes — " if s.get("has_free_tier") else "No — ")
     + (s.get("free_tier") or "")),
    ("Card required", lambda s: yes_no(s.get("card_required"))
     or "Not stated on the official page"),
    ("Expires", lambda s: s.get("expires") or "Unknown"),
    ("Free models", lambda s: s.get("free_models")),
    ("Paid unlocks", lambda s: s.get("paid_models")),
    ("Paid from", lambda s: s.get("paid_from") or "Unknown"),
    ("Benchmark", lambda s: s.get("benchmark")),
    ("Quality tier", lambda s: s.get("quality_tier")),
    ("Best for", lambda s: s.get("best_for")),
    ("Regions", lambda s: s.get("regions")),
    ("Context window", lambda s: s.get("context_window")),
    ("Access", access_label),
    ("Category", lambda s: category_label(s.get("category"))),
    ("Use cases", lambda s: use_cases_label(s)),
    ("Specialty", lambda s: s.get("specialty")),
    ("Commercial use on free tier", lambda s: decision_value(s, "commercial_use_free")),
    ("Trains on free-tier data", lambda s: decision_value(s, "trains_on_data_free")),
    ("Ads on free tier", lambda s: decision_value(s, "ads_free_tier")),
    ("Watermark on free tier", lambda s: decision_value(s, "watermark_free")),
    ("Notes", lambda s: s.get("notes")),
    ("Decision notes", lambda s: s.get("decision_notes")),
    ("Verified", lambda s: s.get("verified_at")),
]

compare_index_rows = []
for a_id, b_id in COMPARE_PAIRS:
    a, b = by_id[a_id], by_id[b_id]
    rows = []
    for label, get in COMPARE_FIELDS:
        va, vb = get(a), get(b)
        if va or vb:
            rows.append(
                f"<tr><th>{esc(label)}</th><td>{esc(va or '—')}</td>"
                f"<td>{esc(vb or '—')}</td></tr>"
            )

    def compare_links(s):
        bits = [f"<a href='/services/{esc(s['id'])}/'>"
                f"{esc(s['name'])} free-tier details</a>"]
        if s["id"] in TOP_ALTERNATIVE_ID_SET:
            bits.append(f"<a href='/alternatives/{esc(s['id'])}/'>"
                        f"Alternatives to {esc(s['name'])}</a>")
        if safe_https_url(s.get("url")):
            bits.append(f"<a href=\"{esc(safe_https_url(s['url']))}\" "
                        f"rel=\"noopener\">Visit {esc(s['name'])}</a>")
        if safe_https_url(s.get("source_url")):
            bits.append(f"<a href=\"{esc(safe_https_url(s['source_url']))}\" "
                        "rel=\"noopener\">official source</a>")
        return " · ".join(bits)

    body = (
        '<nav aria-label="Breadcrumb"><ol style="display:flex;gap:6px;'
        'list-style:none;padding:0;margin:0 0 12px;flex-wrap:wrap">'
        '<li><a href="/">Home</a></li><li aria-hidden="true">›</li>'
        '<li><a href="/compare/">Compare</a></li>'
        '<li aria-hidden="true">›</li>'
        f'<li aria-current="page">{esc(a["name"])} vs {esc(b["name"])}</li></ol></nav>'
        f"<h1>{esc(a['name'])} vs {esc(b['name'])}</h1>"
        f"<p class='sub'>{esc(a.get('tagline'))} — compared with — "
        f"{esc(b.get('tagline'))}</p>"
        "<p>Side by side from the FreeQuota dataset, verified against "
        "official pages. No winner is declared here: which one fits "
        "depends on the limits, models and conditions you need, so read "
        "the rows that matter to you and confirm on the official page "
        "before depending on either free tier.</p>"
        f"<table><tr><th></th><th>{esc(a['name'])}</th>"
        f"<th>{esc(b['name'])}</th></tr>{''.join(rows)}</table>"
        f"<p>{compare_links(a)}</p><p>{compare_links(b)}</p>"
        + SUPPORT_LINE
    )
    desc = (
        f"{a['name']} vs {b['name']}: free tier, card required, expiry, "
        "models and limits side by side, verified against official pages."
    )
    written += write_if_changed(
        SITE / "compare" / compare_slug(a_id, b_id) / "index.html",
        page(f"{a['name']} vs {b['name']}", desc, body,
             f"/compare/{compare_slug(a_id, b_id)}/",
             indexable=gate(f"/compare/{compare_slug(a_id, b_id)}/",
                            compare_indexable(a, b, len(rows))),
             alternates=(("en", f"/compare/{compare_slug(a_id, b_id)}/"),
                         ("es", f"/es/compare/{compare_slug(a_id, b_id)}/")),
             json_ld=breadcrumb_ld(
                 [("Home", "/"), ("Compare", "/compare/"),
                  (f"{a['name']} vs {b['name']}", None)])),
    )
    compare_index_rows.append(
        f"<div class='change'><a href='/compare/{compare_slug(a_id, b_id)}/'>"
        f"<b>{esc(a['name'])} vs {esc(b['name'])}</b></a></div>"
    )

written += write_if_changed(
    SITE / "compare" / "index.html",
    page(
        "Compare free tiers side by side",
        "Factual side-by-side comparisons of popular services: "
        + "; ".join(f"{by_id[a]['name']} vs {by_id[b]['name']}"
                    for a, b in COMPARE_PAIRS[:3]) + ".",
        "<h1>Compare free tiers side by side</h1>"
        "<p class='sub'>Factual comparisons from the dataset — limits, "
        "card required, expiry and models, with no declared winner.</p>"
        + "".join(compare_index_rows) + SUPPORT_LINE,
        "/compare/",
        alternates=(("en", "/compare/"), ("es", "/es/compare/")),
    ),
)

# ------------------------------------------------------------- Spanish /es/
# Partial translation on purpose: landing + hub pages in Spanish, while the
# per-service data (limits, taglines) stays in English and says so. Hub
# slugs are shared with the English pages so hreflang pairs line up.
HUB_TITLES_ES = {
    "free-llm-apis": "APIs gratuitas de LLM",
    "free-ai-coding-tools": "Herramientas gratuitas de programación con IA",
    "free-ai-image-generators": "Generadores de imágenes con IA gratuitos",
    "free-ai-video-generators": "Generadores de video con IA gratuitos",
    "free-ai-music-generators": "Generadores de música con IA gratuitos",
    "free-ai-writing-tools": "Herramientas de escritura con IA gratuitas",
    "free-ai-chatbots": "Chatbots de IA gratuitos",
}
ES_DATA_NOTE = (
    "<p role=\"note\">Nota: esta es una traducción parcial. Los títulos y "
    "textos de esta página están en español, pero los datos de cada "
    "servicio (límites del nivel gratuito, modelos y condiciones) se "
    "muestran en inglés, tal como están verificados en el conjunto de "
    "datos. Los enlaces a cada servicio llevan a su ficha en inglés.</p>"
)

es_free_count = sum(1 for s in services if offer_kind(s) == "free"
                    and derived_service_status(s) == "open")
# Count bases (cycle26): total = real (recurring, open) + finite-open
# + winding-with-free + no-free-tier. "211 without" alone read as 211
# with nothing free; every surface now names the partition.
_no_free_count = sum(1 for s in services if not s.get("has_free_tier"))
_finite_open_count = sum(1 for s in services
                         if derived_offer_type(s) == "finite_free"
                         and derived_service_status(s) == "open")
_winding_free_count = sum(1 for s in services if s.get("has_free_tier")
                          and derived_service_status(s) == "winding_down")
assert (es_free_count + _finite_open_count + _winding_free_count
        + _no_free_count == len(services))
es_hub_rows = "".join(
    f"<div class='change'><a href='/es/best/{slug}/'>"
    f"<b>{esc(HUB_TITLES_ES[slug])}</b></a> — "
    f"{sum(1 for s in hub_items[slug] if offer_kind(s) == 'free')} "
    f"niveles gratuitos recurrentes de {len(hub_items[slug])} listados</div>"
    for slug in HUBS
)
es_landing_body = (
    "<h1>Niveles gratuitos verificados, en español</h1>"
    f"<p class='sub'>FreeQuota sigue {len(services)} servicios de IA y "
    f"para desarrolladores: {es_free_count} tienen un nivel gratuito real "
    f"(recurrente y abierto), {_finite_open_count} una cuota gratuita "
    f"finita que no se renueva, {_winding_free_count} un nivel gratuito "
    f"en cierre y {_no_free_count} no tienen nivel gratuito. Cada dato "
    "se verifica en la página oficial del "
    "servicio, con los límites concretos, si pide tarjeta y cuándo vence.</p>"
    + ES_DATA_NOTE
    + "<noscript><p class='sub'><strong>Sin JavaScript:</strong> esta "
      "página y las listas por categoría se leen igual; el buscador "
      "interactivo de la portada sí lo necesita. "
      "<a href=\"/es/best/\">Categorías</a> · "
      "<a href=\"/es/changes/\">Cambios recientes</a> · "
      "<a href=\"/es/ending-soon/\">Termina pronto</a> · "
      "<a href=\"/es/data/\">Datos (JSON/CSV, CC BY 4.0)</a></p></noscript>"
    + '<form action="/?lang=es" method="get" role="search">'
      '<input type="hidden" name="lang" value="es">'
      '<label>Buscar en el directorio (buscador en inglés) '
      '<input type="search" name="q" placeholder="p. ej. crear fotos, '
      'make music, code for free"></label> '
      '<button type="submit">Buscar</button></form>'
    + "<h2>Explorar por categoría</h2>" + es_hub_rows
    + "<h2>Más en FreeQuota</h2><ul>"
      "<li><a href=\"/es/best/\">Categorías</a></li>"
      "<li><a href=\"/es/alternatives/\">Alternativas gratuitas a servicios "
      "populares</a></li>"
      "<li><a href=\"/es/compare/\">Comparaciones lado a lado</a></li>"
      "<li><a href=\"/es/changes/\">Cambios y recortes de niveles "
      "gratuitos</a></li>"
      "<li><a href=\"/es/statistics/\">Estadísticas de niveles gratuitos</a></li>"
      "<li><a href=\"/es/data/\">Datos descargables (JSON/CSV)</a></li>"
      "<li><a href=\"/es/badge/\">Insignia verificada</a></li>"
      "<li><a href=\"/es/methodology/\">Metodología de verificación</a></li>"
      "<li><a href=\"/es/account/\">Cuenta sin contraseña y favoritos</a></li>"
      "<li><a href=\"/es/stack0/\">Calculadora Stack-0 (0 USD)</a></li>"
      "<li><a href=\"/es/quiz/\">Quiz de niveles gratuitos</a></li>"
      "<li><a href=\"/\">Directorio completo y buscador (en inglés)</a></li>"
      "</ul>"
      "<p>Un nivel gratuito de verdad no es una prueba temporal ni un "
      "crédito único: aquí se distinguen siempre, y si la página oficial "
      "no dice algo, el dato dice «no consta» en lugar de inventarlo. "
      "Confirma siempre en la página oficial antes de depender de un "
      "nivel gratuito.</p>"
    + SPONSOR_SLOT_ES + SUPPORT_LINE_ES
)
written += write_if_changed(
    SITE / "es" / "index.html",
    page(
        "Niveles gratuitos de IA y servicios para desarrolladores",
        f"{es_free_count} servicios con nivel gratuito real de "
        f"{len(services)} seguidos, verificados en las páginas oficiales.",
        es_landing_body, "/es/", lang="es",
        alternates=(("en", "/"), ("es", "/es/")),
    ),
)

for slug in HUBS:
    items = hub_items[slug]
    free_items, trial_items, paid_items = hub_buckets(items)

    def hub_row_es(s):
        quality = f" · {esc(s['quality_tier'])}" if s.get("quality_tier") else ""
        return (
            f"<div class='change'><a href='/services/{esc(s['id'])}/' "
            f"hreflang='en' lang='en'>"
            f"<b>{esc(s['name'])}</b></a>{quality} — "
            f"{esc(trunc(s.get('free_tier'), 140))} "
            f"<span>(ficha en inglés)</span><br><small>{hub_meta(s, 'es')} · "
            f"<a href='/?compare={esc(s['id'])}'>Comparar</a></small></div>"
        )

    body = (
        f"<h1>{esc(HUB_TITLES_ES[slug])}</h1>"
        f"<p class='sub'>{len(free_items)} niveles gratuitos recurrentes de "
        f"{len(items)} listados aquí (más {len(trial_items)} pruebas/paquetes "
        f"únicos y {len(paid_items)} sin nivel gratuito o vencidos, aparte "
        "abajo), verificados en las páginas oficiales.</p>"
        + hub_criterion(items, "es")
        + ES_DATA_NOTE
        + "".join(hub_row_es(s) for s in free_items)
    )
    if trial_items:
        body += "<h2>Pruebas / paquetes únicos (no son nivel gratuito)</h2>" + "".join(hub_row_es(s) for s in trial_items)
    if paid_items:
        body += "<h2>Sin nivel gratuito / vencidos</h2>" + "".join(
            hub_row_es(s) for s in paid_items)
    body += SPONSOR_SLOT_ES + category_sponsor_slot(slug, "es") + SUPPORT_LINE_ES
    desc = (
        f"{len(free_items)} niveles gratuitos recurrentes de {len(items)} listados: "
        + ", ".join(s["name"] for s in free_items[:5])
    )
    written += write_if_changed(
        SITE / "es" / "best" / slug / "index.html",
        page(HUB_TITLES_ES[slug], desc, body, f"/es/best/{slug}/", lang="es",
             indexable=gate(f"/es/best/{slug}/", hub_indexable(slug)),
             alternates=(("en", f"/best/{slug}/"),
                         ("es", f"/es/best/{slug}/"))),
    )

# Spanish mirrors of the index/alternatives/compare templates. Chrome and
# explanation in Spanish; per-service data stays in English and says so
# (ES_DATA_NOTE), exactly like the Spanish hubs. Same indexation gate.
written += write_if_changed(
    SITE / "es" / "best" / "index.html",
    page("Niveles gratuitos por categoría",
         "Opciones gratuitas verificadas de LLM, imagen, video, música, "
         "escritura y chatbots con IA, primero las gratuitas.",
         "<h1>Niveles gratuitos por categoría</h1>"
         "<p class='sub'>Opciones gratuitas verificadas por categoría, "
         "primero los niveles gratuitos y luego por calidad registrada.</p>"
         + ES_DATA_NOTE + es_hub_rows
         + f'<p>¿Buscas otra cosa? Mira <a href="/services/">los '
           f"{len(services)} servicios</a> (fichas en inglés).</p>"
         + SUPPORT_LINE_ES,
         "/es/best/", lang="es",
         alternates=(("en", "/best/"), ("es", "/es/best/")),
         json_ld=breadcrumb_ld([("Inicio", "/es/"),
                                ("Categorías", None)])),
)


def service_row_es(s):
    quality = f" · {esc(s['quality_tier'])}" if s.get("quality_tier") else ""
    badge = "" if s.get("has_free_tier") else " · <strong>sin nivel gratuito</strong>"
    return (
        f"<div class='change'><a href='/services/{esc(s['id'])}/' "
        f"hreflang='en' lang='en'>"
        f"<b>{esc(s['name'])}</b></a>{quality}{badge} — "
        f"{esc(trunc(s.get('free_tier'), 180))} "
        "<span>(ficha en inglés)</span></div>"
    )


alt_index_rows_es = []
for s in TOP_ALTERNATIVES:
    alts = alternatives(s, limit=12)
    free_alts = [a for a in alts if a.get("has_free_tier")]
    status = (
        f"{esc(s['name'])} tiene nivel gratuito: "
        f"{esc(trunc(s.get('free_tier'), 180))}"
        if s.get("has_free_tier") else
        f"{esc(s['name'])} no ofrece actualmente un nivel gratuito"
        + (f" — {esc(trunc(s.get('free_tier'), 180))}"
           if s.get("free_tier") else ".")
    )
    compare_links_es = "".join(
        f"<li><a href='/es/compare/{compare_slug(a, b)}/'>"
        f"{esc(by_id[a]['name'])} frente a {esc(by_id[b]['name'])}</a></li>"
        for a, b in COMPARE_PAIRS if s["id"] in (a, b)
    )
    body = (
        f"<h1>Alternativas a {esc(s['name'])}</h1>"
        f"<p class='sub'>{esc(s.get('tagline'))}</p>"
        f"<p>{status}</p>"
        + ES_DATA_NOTE
        + f"<p>Los {len(alts)} servicios siguientes son las coincidencias "
          "más cercanas en los datos de FreeQuota, por casos de uso "
          f"compartidos ({esc(use_cases_label(s, 'es'))}) y "
          f"categoría ({esc(category_label(s.get('category'), 'es'))}), primero "
          "los que tienen nivel gratuito real y luego por nivel de "
          "calidad registrado (frontier, strong, good, basic). Es una "
          "coincidencia de datos, no una clasificación manual, y el pago "
          "nunca la afecta. Los límites se verifican en las páginas "
          "oficiales; confirma siempre en la página oficial antes de "
          "depender de un nivel gratuito.</p>"
        + "".join(service_row_es(a) for a in alts)
        + f"<p><a href='/services/{esc(s['id'])}/' hreflang='en' lang='en'>"
          f"Detalles del nivel gratuito de {esc(s['name'])} (en inglés)</a></p>"
        + (f"<h2>Comparar {esc(s['name'])}</h2><ul>{compare_links_es}</ul>"
           if compare_links_es else "")
        + SUPPORT_LINE_ES
    )
    desc = (
        f"{len(free_alts)} alternativas a {s['name']} con nivel gratuito: "
        + ", ".join(a["name"] for a in free_alts[:5])
    )
    written += write_if_changed(
        SITE / "es" / "alternatives" / s["id"] / "index.html",
        page(f"Alternativas a {s['name']}", desc, body,
             f"/es/alternatives/{s['id']}/", lang="es",
             indexable=gate(f"/es/alternatives/{s['id']}/",
                            alternatives_indexable(s)),
             alternates=(("en", f"/alternatives/{s['id']}/"),
                         ("es", f"/es/alternatives/{s['id']}/")),
             json_ld=[breadcrumb_ld(
                 [("Inicio", "/es/"), ("Alternativas", "/es/alternatives/"),
                  (s["name"], None)]),
                 item_list_ld(f"Alternativas a {s['name']}", alts)]),
    )
    alt_index_rows_es.append(
        f"<div class='change'><a href='/es/alternatives/{esc(s['id'])}/'>"
        f"<b>Alternativas a {esc(s['name'])}</b></a> — "
        f"{len(free_alts)} de {len(alts)} coincidencias tienen nivel "
        "gratuito</div>"
    )

written += write_if_changed(
    SITE / "es" / "alternatives" / "index.html",
    page(
        "Alternativas gratuitas a servicios populares",
        "Alternativas con nivel gratuito real a "
        + ", ".join(s["name"] for s in TOP_ALTERNATIVES[:5]) + " y más.",
        "<h1>Alternativas gratuitas a servicios populares</h1>"
        "<p class='sub'>Las coincidencias más cercanas de los datos para "
        "los servicios a los que más se buscan alternativas, primero los "
        "niveles gratuitos.</p>"
        + ES_DATA_NOTE
        + "".join(alt_index_rows_es) + SUPPORT_LINE_ES,
        "/es/alternatives/", lang="es",
        alternates=(("en", "/alternatives/"), ("es", "/es/alternatives/")),
    ),
)

COMPARE_LABELS_ES = {
    "Free tier": "Nivel gratuito", "Card required": "Pide tarjeta",
    "Expires": "Vence", "Free models": "Modelos gratuitos",
    "Paid unlocks": "Qué desbloquea el pago", "Paid from": "Pago desde",
    "Benchmark": "Benchmark", "Quality tier": "Nivel de calidad",
    "Best for": "Ideal para", "Regions": "Regiones",
    "Context window": "Ventana de contexto", "Access": "Acceso",
    "Category": "Categoría", "Use cases": "Casos de uso",
    "Specialty": "Especialidad",
    "Commercial use on free tier": "Uso comercial en el nivel gratuito",
    "Trains on free-tier data": "Entrena con datos del nivel gratuito",
    "Ads on free tier": "Anuncios en el nivel gratuito",
    "Watermark on free tier": "Marca de agua en el nivel gratuito",
    "Notes": "Notas", "Decision notes": "Notas de decisión",
    "Verified": "Verificado",
}
def _es_compare_value(label, s, value):
    """Spanish Sí/No/No consta for decision rows (data text stays EN)."""
    if label == "Free tier":
        return ("Sí — " if s.get("has_free_tier") else "No — ") + (s.get("free_tier") or "")
    if label == "Card required":
        return {True: "Sí", False: "No"}.get(s.get("card_required"),
                                             "No consta en la página oficial")
    if label in ("Commercial use on free tier", "Trains on free-tier data",
                 "Ads on free tier", "Watermark on free tier"):
        return {"Yes": "Sí", "No": "No"}.get(
            value, "No consta en la página oficial" if value else value)
    if label == "Category":
        return category_label(s.get("category"), "es")
    if label == "Use cases":
        return use_cases_label(s, "es")
    if label in ("Expires", "Paid from") and value == "Unknown":
        return "No consta"
    return value

compare_index_rows_es = []
for a_id, b_id in COMPARE_PAIRS:
    a, b = by_id[a_id], by_id[b_id]
    rows = []
    for label, get in COMPARE_FIELDS:
        va, vb = _es_compare_value(label, a, get(a)), _es_compare_value(label, b, get(b))
        if va or vb:
            rows.append(
                f"<tr><th>{esc(COMPARE_LABELS_ES.get(label, label))}</th>"
                f"<td>{esc(va or '—')}</td><td>{esc(vb or '—')}</td></tr>"
            )
    body = (
        f"<h1>{esc(a['name'])} frente a {esc(b['name'])}</h1>"
        f"<p class='sub'>{esc(a.get('tagline'))} — comparado con — "
        f"{esc(b.get('tagline'))}</p>"
        + ES_DATA_NOTE
        + "<p>Lado a lado desde los datos de FreeQuota, verificados en las "
          "páginas oficiales. Aquí no se declara ningún ganador: cuál te "
          "conviene depende de los límites, modelos y condiciones que "
          "necesites; lee las filas que te importen y confirma en la "
          "página oficial antes de depender de cualquiera de los dos "
          "niveles gratuitos.</p>"
        f"<table><tr><th></th><th>{esc(a['name'])}</th>"
        f"<th>{esc(b['name'])}</th></tr>{''.join(rows)}</table>"
        f"<p><a href='/services/{esc(a['id'])}/' hreflang='en' lang='en'>"
        f"{esc(a['name'])} (ficha en inglés)</a> · "
        f"<a href='/services/{esc(b['id'])}/' hreflang='en' lang='en'>"
        f"{esc(b['name'])} (ficha en inglés)</a></p>"
        + SUPPORT_LINE_ES
    )
    written += write_if_changed(
        SITE / "es" / "compare" / compare_slug(a_id, b_id) / "index.html",
        page(f"{a['name']} frente a {b['name']}",
             f"{a['name']} frente a {b['name']}: nivel gratuito, tarjeta, "
             "vencimiento, modelos y límites lado a lado, verificados en "
             "las páginas oficiales.",
             body, f"/es/compare/{compare_slug(a_id, b_id)}/", lang="es",
             indexable=gate(f"/es/compare/{compare_slug(a_id, b_id)}/",
                            compare_indexable(a, b, len(rows))),
             alternates=(("en", f"/compare/{compare_slug(a_id, b_id)}/"),
                         ("es", f"/es/compare/{compare_slug(a_id, b_id)}/")),
             json_ld=breadcrumb_ld(
                 [("Inicio", "/es/"), ("Comparar", "/es/compare/"),
                  (f"{a['name']} frente a {b['name']}", None)])),
    )
    compare_index_rows_es.append(
        f"<div class='change'><a href='/es/compare/{compare_slug(a_id, b_id)}/'>"
        f"<b>{esc(a['name'])} frente a {esc(b['name'])}</b></a></div>"
    )

written += write_if_changed(
    SITE / "es" / "compare" / "index.html",
    page(
        "Comparar niveles gratuitos lado a lado",
        "Comparaciones factuales lado a lado de servicios populares: "
        + "; ".join(f"{by_id[a]['name']} frente a {by_id[b]['name']}"
                    for a, b in COMPARE_PAIRS[:3]) + ".",
        "<h1>Comparar niveles gratuitos lado a lado</h1>"
        "<p class='sub'>Comparaciones factuales desde los datos: límites, "
        "tarjeta, vencimiento y modelos, sin ganador declarado.</p>"
        + ES_DATA_NOTE
        + "".join(compare_index_rows_es) + SUPPORT_LINE_ES,
        "/es/compare/", lang="es",
        alternates=(("en", "/compare/"), ("es", "/es/compare/")),
    ),
)

# ---------------------------------------------------------------- changes + RSS
# Map change entries to service pages by exact/normalised name, with a few
# aliases where the change log uses a shorter product name.
ALIASES = {
    "inception mercury api": "inception-labs-mercury",
    "sambanova cloud (sambacloud)": "sambanova-cloud",
    "openrouter (free models)": "openrouter-free",
    "mistral": "mistral-la-plateforme",
    "hugging face": "hugging-face-inference",
}
name_to_id = {s["name"].lower(): s["id"] for s in services}
name_to_id.update({k: v for k, v in ALIASES.items() if v in by_id})


def change_service_id(c):
    sid = c.get("service_id")
    if sid and sid in by_id:
        return sid
    if c.get("historical"):
        return None
    return name_to_id.get((c.get("service") or "").strip().lower())


# Newest first; same-date alphabetical (reverse=True also reversed the
# service name, putting Z first within a day).
sorted_changes = sorted(
    dedupe_changes(changes),
    key=lambda c: (c.get("service") or "").lower(),
)
sorted_changes.sort(key=lambda c: c.get("date") or "", reverse=True)


def change_rows_html(entries, lang="en"):
    """Human rows grouped by same day + service; exact duplicates and
    duplicate rendered sentences inside a group are shown once."""
    groups, order = {}, []
    for c in dedupe_changes(entries):
        key = (c.get("date"), c.get("service_id")
               or change_service_id(c) or (c.get("service") or "").lower())
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(c)
    rows = []
    source_word = "fuente oficial" if lang == "es" else "official source"
    for key in order:
        items = groups[key]
        first = items[0]
        sid = change_service_id(first)
        name = esc(first.get("service"))
        if sid:
            name = f"<a href='/services/{esc(sid)}/'><b>{name}</b></a>"
        else:
            name = f"<b>{name}</b>"
            if first.get("historical"):
                name += (" (servicio histórico/retirado, ya no está en el "
                         "directorio)" if lang == "es" else
                         " (historical/removed service, no longer listed)")
        # Group label from ALL items, never an arbitrary first entry:
        # a mixed group says so instead of borrowing one item's type.
        _types = {c.get("type") for c in items}
        if _types == {"correction"}:
            name += (" [corrección de verificación]" if lang == "es"
                     else " [verification correction]")
        elif _types == {"provider_change"}:
            name += (" [cambio del proveedor]" if lang == "es"
                     else " [provider change]")
        elif "correction" in _types and "provider_change" in _types:
            name += (" [cambio del proveedor + corrección]" if lang == "es"
                     else " [provider change + correction]")
        seen_text, bullets = set(), []
        for c in items:
            text = human_change_summary(
                c.get("summary") or c.get("change") or "", lang)
            if not text or text in seen_text:
                continue
            seen_text.add(text)
            source = ""
            if safe_https_url(c.get("source_url")):
                source = (f" · <a href=\"{esc(safe_https_url(c['source_url']))}\" "
                          f"rel=\"noopener\">{source_word}</a>")
            bullets.append(f"<li>{esc(text)}{source}</li>")
        if len(bullets) == 1:
            rows.append(
                f"<div class='change'><b>{esc(first.get('date'))}</b> · "
                f"{name} — {bullets[0][4:-5]}</div>")
        elif bullets:
            rows.append(
                f"<div class='change'><b>{esc(first.get('date'))}</b> · "
                f"{name}<ul>{''.join(bullets)}</ul></div>")
    return rows


change_rows = change_rows_html(sorted_changes, "en")
change_rows_es = change_rows_html(sorted_changes, "es")
changes_body = (
    "<h1>Free tier changes &amp; cuts</h1>"
    "<p class='sub'>Tracked free-tier changes, newest first. "
    "Subscribe via <a href='/feed.xml'>RSS</a> or <a href='/feed.json'>JSON Feed</a>. Evidence and archive links are shown when recorded; pricing/docs conflicts are published, not hidden. See also the "
    "<a href='/changes/2026/'>2026 recap</a>, "
    "<a href='/changes/weekly/'>weekly reports</a> and "
    "<a href='/statistics/'>free-tier statistics</a>.</p>"
    + "".join(change_rows)
    + SUPPORT_LINE
)
written += write_if_changed(
    SITE / "changes" / "index.html",
    page(f"Free tier changes {datetime.now(timezone.utc).year}",
         "Tracked free-tier cuts and changes, newest first, with sources.",
         changes_body, "/changes/",
         alternates=(("en", "/changes/"), ("es", "/es/changes/"))),
)

written += write_if_changed(
    SITE / "es" / "changes" / "index.html",
    page(f"Cambios de niveles gratuitos {datetime.now(timezone.utc).year}",
         "Cambios y recortes de niveles gratuitos seguidos, primero los "
         "más recientes, con fuentes oficiales.",
         "<h1>Cambios y recortes de niveles gratuitos</h1>"
         "<p class='sub'>Cambios seguidos, primero los más recientes. "
         "Suscríbete por <a href='/feed.xml'>RSS</a>. Ver también los "
         "<a href='/es/changes/weekly/'>informes semanales</a> y las "
         "<a href='/es/statistics/'>estadísticas</a>. Los resúmenes de "
         "cada cambio se muestran en su texto original en inglés.</p>"
         + "".join(change_rows_es) + SUPPORT_LINE_ES,
         "/es/changes/", lang="es",
         alternates=(("en", "/changes/"), ("es", "/es/changes/"))),
)

# ------------------------------------------------------- weekly reports
# Completed ISO weeks only, from verified published changes (never bot
# flags). Latest completed week is published even at zero (honest zero);
# older empty weeks get no page.
_weekly = weekly_reports(
    [{**c, "_date": datetime.strptime(c["date"], "%Y-%m-%d").date(),
      "kind": __import__("weekly_report").classify(
          c.get("summary") or c.get("change"), c.get("type"))}
     for c in changes if c.get("date")],
    today=datetime.now(timezone.utc).date())
weekly_paths = []
for _mon, _sun, _items in _weekly:
    _items = dedupe_changes(_items)  # counts match displayed rows
    _wid = week_id(_mon)
    _counts = summary_counts(_items)
    for _lang in ("en", "es"):
        _labels = WEEKLY_LABELS[_lang]
        _rows = []
        for c in _items:
            sid = change_service_id(c)
            name = esc(c.get("service"))
            if sid:
                name = f"<a href='/services/{esc(sid)}/'><b>{name}</b></a>"
            else:
                name = f"<b>{name}</b>"
                if c.get("historical"):
                    name += (" (servicio histórico/retirado)" if _lang == "es"
                             else " (historical/removed service)")
            source = ""
            if safe_https_url(c.get("source_url")):
                source = (f" · <a href=\"{esc(safe_https_url(c['source_url']))}\" "
                          f"rel=\"noopener\">{'fuente oficial' if _lang=='es' else 'official source'}</a>")
            _rows.append(f"<div class='change'><b>{esc(c.get('date'))}</b> · {name} "
                         f"[{esc(_labels[c['kind']])}] — {esc(human_change_summary(c.get('summary') or c.get('change') or '', _lang))}{source}</div>")
        _summary = "".join(f"<li>{esc(_labels[t])}: {_counts[t]}</li>"
                           for t in WEEKLY_TYPES if _counts[t])
        if _lang == "es":
            _body = (f"<h1>Cambios de niveles gratuitos: semana {_wid}</h1>"
                     f"<p class='sub'>{_mon} a {_sun}. Solo cambios verificados y "
                     f"publicados, cada uno con su fuente oficial; los avisos del bot "
                     f"sin revisar nunca se publican aquí. Las correcciones de "
                     f"verificación son arreglos de la ficha de FreeQuota, no "
                     f"necesariamente cambios del proveedor esa semana. Resúmenes en su texto "
                     f"original en inglés.</p>"
                     + (f"<p><strong>{len(_items)} cambio{'' if len(_items)==1 else 's'} verificado{'' if len(_items)==1 else 's'}.</strong></p><ul>{_summary}</ul>"
                        if _items else "<p><strong>Cero cambios verificados esta semana.</strong> "
                        "Ese es el conteo honesto.</p>")
                     + "".join(_rows) + SUPPORT_LINE_ES)
            _path = f"/es/changes/weekly/{_wid}/"
            _title = f"Cambios semanales {_wid}"
        else:
            _body = (f"<h1>Free tier changes: week {_wid}</h1>"
                     f"<p class='sub'>{_mon} to {_sun}. Verified published changes "
                     f"only, each with its official source; unreviewed bot flags "
                     f"are never published here. Verification corrections are "
                     f"FreeQuota record fixes, not necessarily provider changes "
                     f"that week.</p>"
                     + (f"<p><strong>{len(_items)} verified change{'' if len(_items)==1 else 's'}.</strong></p><ul>{_summary}</ul>"
                        if _items else "<p><strong>Zero verified changes this week.</strong> "
                        "That is the honest count.</p>")
                     + "".join(_rows) + SUPPORT_LINE)
            _path = f"/changes/weekly/{_wid}/"
            _title = f"Weekly free tier changes {_wid}"
        weekly_paths.append((_path, _sun.isoformat()))
        written += write_if_changed(
            SITE / _path.strip("/") / "index.html",
            page(_title, (f"{len(_items)} cambio{'' if len(_items)==1 else 's'} verificado{'' if len(_items)==1 else 's'} de niveles gratuitos, {_mon} a {_sun}, con fuentes oficiales."
                          if _lang == "es" else
                          f"{len(_items)} verified free-tier change{'' if len(_items)==1 else 's'}, {_mon} to {_sun}, with official sources."),
                 _body, _path, lang=_lang,
                 indexable=gate(_path, len(_items) >= GATE["weekly_min_changes"]),
                 alternates=(("en", f"/changes/weekly/{_wid}/"),
                             ("es", f"/es/changes/weekly/{_wid}/"))))
for _lang, _path, _title in (("en", "/changes/weekly/", "Weekly free tier change reports"),
                             ("es", "/es/changes/weekly/", "Informes semanales de cambios")):
    _links = "".join(
        f"<li><a href='{'/es' if _lang=='es' else ''}/changes/weekly/{week_id(m)}/'>"
        f"{week_id(m)} ({m} {'a' if _lang=='es' else 'to'} {su})</a> — {len(it)} "
        f"{'cambios verificados' if _lang=='es' else 'verified changes'}</li>"
        for m, su, it in _weekly)
    _ev = ("<p>Evento semanal: el rango cuenta solo cambios verificados publicados; "
           "los votos y señales sociales nunca deciden rango, orden ni publicación. "
           "Insignia en vivo: <code>/api/community/weekly/badge.svg</code></p>" if _lang == "es" else
           "<p>Weekly event: rank counts verified published changes only; votes and "
           "social signals never decide rank, order or publication. Live badge: "
           "<code>/api/community/weekly/badge.svg</code></p>")
    _body = f"<h1>{esc(_title)}</h1>{_ev}<ul>{_links}</ul>" + (SUPPORT_LINE_ES if _lang == "es" else SUPPORT_LINE)
    weekly_paths.append((_path, _weekly[0][1].isoformat() if _weekly else latest_verified))
    written += write_if_changed(
        SITE / _path.strip("/") / "index.html",
        page(_title, ("Informes semanales de cambios verificados de niveles gratuitos con fuentes oficiales."
                      if _lang == "es" else
                      "Weekly verified free-tier change reports with official sources."),
             _body, _path, lang=_lang,
             alternates=(("en", "/changes/weekly/"), ("es", "/es/changes/weekly/"))))

# ------------------------------------------------- statistics + 2026 recap
# SEO pages computed from the dataset itself: every number below is
# derived at generation time, with denominators stated wherever a field
# is only recorded for part of the dataset (unknown is never counted
# as "no").
def pct(part, whole):
    return f"{100 * part / whole:.0f}%" if whole else "—"


_free = [s for s in services if s.get("has_free_tier")]
_real_free = [s for s in services if offer_kind(s) == "free"
              and derived_service_status(s) == "open"]
# Denominators are the real (recurring, open) free tiers, matching the
# headline: finite/closed offers never inflate card/access/training
# statistics (cycle23).
_no_card = sum(1 for s in _real_free if s.get("card_required") is False)
_card = sum(1 for s in _real_free if s.get("card_required") is True)
_card_unknown = len(_real_free) - _no_card - _card
# Strict never (cycle25): expiry says never with no monthly-reset /
# bonus qualifier -- Exa (monthly reset + never-expiring bonus) and
# Zilliz (never, monthly allowance) are not never-expires offers.
_never_expires = sum(1 for s in _real_free if re.search(
    r"^never\b", (s.get("expires") or "").strip(), re.I)
    and not re.search(r"reset|bonus|monthly", s.get("expires") or "", re.I))
_trains_known = [s for s in _real_free if s.get("trains_on_data_free") is not None]
_trains_yes = sum(1 for s in _trains_known if s["trains_on_data_free"])
_ads_known = [s for s in _real_free if s.get("ads_free_tier") is not None]
_ads_yes = sum(1 for s in _ads_known if s["ads_free_tier"])
_access = {}
for s in _real_free:
    _access[s.get("access_type") or "unknown"] = (
        _access.get(s.get("access_type") or "unknown", 0) + 1)
_cat_rows = []
_cat_rows_es = []
for category in sorted(by_category, key=lambda c: -len(by_category[c]))[:15]:
    members = by_category[category]
    free_n = sum(1 for s in members if offer_kind(s) == "free"
                 and derived_service_status(s) == "open")
    _cat_rows.append(
        f"<tr><td>{esc(category_label(category))}</td><td>{len(members)}</td>"
        f"<td>{free_n}</td><td>{pct(free_n, len(members))}</td></tr>")
    _cat_rows_es.append(
        f"<tr><td>{esc(category_label(category, 'es'))}</td><td>{len(members)}</td>"
        f"<td>{free_n}</td><td>{pct(free_n, len(members))}</td></tr>")
_changes_2026 = [c for c in changes if (c.get("date") or "").startswith("2026")]
_verified_dates = sorted(s.get("verified_at") or "" for s in services
                         if s.get("verified_at"))
statistics_body = f"""<h1>Free tier statistics</h1>
<p class="sub">As of {datetime.now(timezone.utc).date().isoformat()} (dataset verified {min(_verified_dates) if _verified_dates else ""} to {max(_verified_dates) if _verified_dates else ""}).</p>
<p class="sub">What {len(services)} tracked AI and developer services
actually offer for free — computed from the FreeQuota dataset, where
every entry is verified against the official pricing page.</p>
<h2>The headline numbers</h2>
<ul>
<li><strong>{len(_real_free)} of {len(services)} services
({pct(len(_real_free), len(services))}) have a real (recurring, open)
free tier.</strong>
The other {len(services) - len(_real_free)} do not count as a real
free tier: {_no_free_count} have no free tier at all,
{_finite_open_count} have a finite free quota that does not renew and
{_winding_free_count} have a free tier but are winding down (trials and
one-time credits sit inside the no-free-tier group).</li>
<li><strong>No credit card:</strong> {_no_card} free tiers are confirmed
card-free and {_card} require a card; for {_card_unknown} of the
{len(_real_free)} real free tiers ({100 * _card_unknown / len(_real_free):.1f}%)
the official page does not say, so FreeQuota records "not stated"
instead of guessing. Across all {len(services)} tracked services the
card requirement is unknown for
{sum(1 for s in services if s.get("card_required") is None)} of
{len(services)}
({100 * sum(1 for s in services if s.get("card_required") is None) / len(services):.1f}%).
Among the {_no_card + _card} free tiers where it is stated,
{pct(_no_card, _no_card + _card)} need no card.</li>
<li><strong>Expiry:</strong> {_never_expires} free tiers are recorded as
never expiring (expiry states never, with no monthly-reset or bonus
qualifier); the rest reset, are one-time allowances, carry another
stated expiry, or state none on the official page.</li>
<li><strong>Access:</strong> of the {len(_real_free)} real free tiers,
{_access.get('api', 0)} are API-only, {_access.get('app', 0)} app-only,
{_access.get('both', 0)} offer both and {_access.get('unknown', 0)} do
not state access.</li>
<li><strong>Training on free-tier data:</strong> recorded for
{len(_trains_known)} free tiers; {_trains_yes} of those
({pct(_trains_yes, len(_trains_known))}) may train on free-tier
content.</li>
<li><strong>Ads:</strong> recorded for {len(_ads_known)} free tiers;
{_ads_yes} of those show ads on the free plan.</li>
<li><strong>Change log:</strong> {len(_changes_2026)} confirmed
free-tier changes tracked in 2026 — see the
<a href="/changes/2026/">2026 recap</a>.</li>
</ul>
<h2>Free tiers by category</h2>
<p>The 15 largest of {len(by_category)} categories. This is a curated
directory, not a census of the whole market, so read the shares as
"of the services FreeQuota tracks".</p>
<table><thead><tr><th>Category</th><th>Tracked</th><th>With free tier</th>
<th>Share</th></tr></thead><tbody>{''.join(_cat_rows)}</tbody></table>
<h2>How to read these numbers</h2>
<p>Entries were last verified between {_verified_dates[0]} and
{_verified_dates[-1]} against official pages (source URL and date on
every <a href="/services/">service page</a>). Where an official page
does not state a card requirement, expiry or data policy, the dataset
says so and the statistic above excludes it from the denominator —
unknown is never counted as "no". The full dataset is downloadable
(CC BY 4.0, attribution required) from the <a href="/data/">dataset page</a>; methodology is on the
<a href="/methodology/">methodology page</a>.</p>
<p>Coverage and freshness targets, measured from this same dataset:
the <a href="/slo/">public SLO page</a>.</p>
{SUPPORT_LINE}"""
written += write_if_changed(
    SITE / "statistics" / "index.html",
    page("Free tier statistics",
         f"{len(_real_free)} of {len(services)} tracked services have a real "
         f"free tier; {_no_card} confirmed card-free. Free-tier "
         "statistics by category, computed from the verified dataset.",
         statistics_body, "/statistics/",
         alternates=(("en", "/statistics/"), ("es", "/es/statistics/")),
         json_ld=breadcrumb_ld([("Home", "/"),
                                ("Free tier statistics", None)])),
)

statistics_body_es = f"""<h1>Estadísticas de niveles gratuitos</h1>
<p class="sub">A {datetime.now(timezone.utc).date().isoformat()} (datos verificados del {min(_verified_dates) if _verified_dates else ""} al {max(_verified_dates) if _verified_dates else ""}).</p>
<p class="sub">Lo que {len(services)} servicios de IA y para
desarrolladores ofrecen de verdad gratis, calculado desde los datos de
FreeQuota, donde cada entrada se verifica en la página oficial de
precios.</p>
<h2>Las cifras principales</h2>
<ul>
<li><strong>{len(_real_free)} de {len(services)} servicios
({pct(len(_real_free), len(services))}) tienen un nivel gratuito real
(recurrente y abierto).</strong>
Los otros {len(services) - len(_real_free)} no cuentan como nivel
gratuito real: {_no_free_count} no tienen nivel gratuito,
{_finite_open_count} tienen una cuota gratuita finita que no se renueva
y {_winding_free_count} tienen nivel gratuito pero están en cierre
(las pruebas y créditos únicos van dentro del grupo sin nivel
gratuito).</li>
<li><strong>Sin tarjeta:</strong> {_no_card} niveles gratuitos están
confirmados sin tarjeta y {_card} la piden; en {_card_unknown} de los
{len(_real_free)} niveles gratuitos reales ({100 * _card_unknown / len(_real_free):.1f}&nbsp;%)
la página oficial no lo dice, así que FreeQuota registra «no consta» en
lugar de adivinar. En los {len(services)} servicios seguidos, el
requisito de tarjeta es desconocido en
{sum(1 for s in services if s.get("card_required") is None)} de
{len(services)}
({100 * sum(1 for s in services if s.get("card_required") is None) / len(services):.1f}&nbsp;%).
Entre los {_no_card + _card} niveles gratuitos donde consta,
{pct(_no_card, _no_card + _card)} no piden tarjeta.</li>
<li><strong>Vencimiento:</strong> {_never_expires} niveles gratuitos
constan como que nunca vencen (el vencimiento dice «nunca», sin
reinicio mensual ni bonus); el resto se reinicia, es una cantidad
única, tiene otro vencimiento declarado o la página oficial no declara
ninguno.</li>
<li><strong>Acceso:</strong> de los {len(_real_free)} niveles gratuitos
reales, {_access.get('api', 0)} son solo API, {_access.get('app', 0)}
solo aplicación, {_access.get('both', 0)} ofrecen ambas cosas y
{_access.get('unknown', 0)} no declaran acceso.</li>
<li><strong>Entrenamiento con datos del nivel gratuito:</strong>
registrado en {len(_trains_known)} niveles gratuitos; {_trains_yes} de
ellos ({pct(_trains_yes, len(_trains_known))}) pueden entrenar con el
contenido del nivel gratuito.</li>
<li><strong>Anuncios:</strong> registrado en {len(_ads_known)} niveles
gratuitos; {_ads_yes} de ellos muestran anuncios en el plan
gratuito.</li>
<li><strong>Registro de cambios:</strong> {len(_changes_2026)} cambios
confirmados seguidos en 2026.</li>
</ul>
<h2>Niveles gratuitos por categoría</h2>
<p>Las 15 categorías más grandes de {len(by_category)}. Es un directorio curado, no un
censo de todo el mercado: lee las proporciones como «de los servicios
que sigue FreeQuota».</p>
<table><thead><tr><th>Categoría</th><th>Seguidos</th><th>Con nivel
gratuito</th><th>Proporción</th></tr></thead>
<tbody>{''.join(_cat_rows_es)}</tbody></table>
<h2>Cómo leer estas cifras</h2>
<p>Las entradas se verificaron por última vez entre el
{_verified_dates[0]} y el {_verified_dates[-1]} en las páginas oficiales
(URL de la fuente y fecha en cada ficha, en inglés). Cuando una página
oficial no declara tarjeta, vencimiento o política de datos, los datos
lo dicen y la estadística lo excluye del denominador: lo desconocido
nunca cuenta como «no». Los datos completos se descargan (CC BY 4.0, atribución obligatoria) desde la
<a href="/es/data/">página de datos</a>; la metodología está en la
<a href="/es/methodology/">página de metodología</a>.</p>
<p>Objetivos de cobertura y frescura, medidos desde estos mismos datos:
la <a href="/es/slo/">página pública de SLO</a>.</p>
{SUPPORT_LINE_ES}"""
written += write_if_changed(
    SITE / "es" / "statistics" / "index.html",
    page("Estadísticas de niveles gratuitos",
         f"{len(_real_free)} de {len(services)} servicios seguidos tienen un "
         f"nivel gratuito real; {_no_card} confirmados sin tarjeta. "
         "Estadísticas por categoría desde los datos verificados.",
         statistics_body_es, "/es/statistics/", lang="es",
         alternates=(("en", "/statistics/"), ("es", "/es/statistics/")),
         json_ld=breadcrumb_ld([("Inicio", "/es/"),
                                ("Estadísticas de niveles gratuitos", None)])),
)

# ------------------------------------------------- public SLO page
# Coverage/freshness targets with the measured column computed from the
# real dataset (and bot/queue state files when present) at generation
# time. This is a current snapshot recomputed on every generation, not
# a historical uptime record; targets are ours, measurements are data.
def _load_data_json(name, default):
    path = ROOT / "data" / name
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        return default


_slo_today = datetime.now(timezone.utc).date()
_slo_ages = sorted(
    (_slo_today - date.fromisoformat(s["verified_at"])).days
    for s in services if s.get("verified_at"))
_slo_median_age = (
    (_slo_ages[len(_slo_ages) // 2] if len(_slo_ages) % 2
     else (_slo_ages[len(_slo_ages) // 2 - 1]
           + _slo_ages[len(_slo_ages) // 2]) / 2)
    if _slo_ages else None)
if isinstance(_slo_median_age, float) and _slo_median_age.is_integer():
    _slo_median_age = int(_slo_median_age)
_slo_within_30 = sum(1 for a in _slo_ages if a <= 30)
_slo_buckets = [(0, 7), (8, 14), (15, 30), (31, 90), (91, None)]
_slo_bot = _load_data_json("bot-status.json", {})
_slo_review = _load_data_json("review-queue.json", {})
_slo_pending = _load_data_json("pending-flags.json", [])
_slo_snapshots = _load_data_json("snapshots.json", {})
_slo_coverage = [
    ("Official source URL recorded", "URL de fuente oficial registrada",
     sum(1 for s in services if safe_https_url(s.get("source_url")))),
    ("Verification date recorded", "Fecha de verificación registrada",
     sum(1 for s in services if s.get("verified_at"))),
    ("Exact free-quota text recorded",
     "Texto exacto de la cuota gratuita registrado",
     sum(1 for s in services if s.get("free_tier"))),
    ("Card requirement known (yes or no, not guessed)",
     "Tarjeta conocida (sí o no, sin adivinar)",
     sum(1 for s in services if s.get("card_required") is not None)),
    ("Expiry recorded (not stated ≠ missing: a tier may never expire)",
     "Vencimiento registrado (no consta ≠ falta: puede no vencer nunca)",
     sum(1 for s in services if s.get("expires"))),
    ("Paid-from price recorded (only where the official page states one)",
     "Precio de pago registrado (solo si la página oficial lo declara)",
     sum(1 for s in services if s.get("paid_from"))),
]
_slo_targets = [
    ("Listings with an official source URL",
     "Fichas con URL de fuente oficial", "100%",
     _slo_coverage[0][2], len(services),
     _slo_coverage[0][2] == len(services)),
    ("Listings with a verification date",
     "Fichas con fecha de verificación", "100%",
     _slo_coverage[1][2], len(services),
     _slo_coverage[1][2] == len(services)),
    ("Listings verified within the last 30 days",
     "Fichas verificadas en los últimos 30 días", "≥95%",
     _slo_within_30, len(services),
     bool(services) and _slo_within_30 / len(services) >= 0.95),
    ("Median verification age", "Edad mediana de verificación",
     "≤14 days", _slo_median_age, None,
     _slo_median_age is not None and _slo_median_age <= 14),
]
# Honest targets (cycle16): a target that cannot fail is decoration.
# Card-known and review-backlog targets are currently missed and show
# as missed; the bot read rate counts fetch failures AGAINST it
# (checked=selected used to read as 100% with 23 failures inside).
_slo_card_known = _slo_coverage[3][2]
_slo_targets.append((
    "Listings whose card rule is known (yes or no, not guessed)",
    "Fichas con regla de tarjeta conocida (sí o no, sin adivinar)",
    "≥90%", _slo_card_known, len(services),
    bool(services) and _slo_card_known / len(services) >= 0.90))
_slo_backlog = (len(_slo_pending) if isinstance(_slo_pending, list) else 0)
_slo_targets.append((
    "Bot flags pending human/agent review (backlog)",
    "Avisos del bot pendientes de revisión humana/agente (cola)",
    "0", _slo_backlog, len(services), _slo_backlog == 0))
if _slo_bot.get("selected"):
    _slo_read = (_slo_bot.get("ok") or 0) + (_slo_bot.get("flagged_today") or 0)
    _slo_targets.append((
        "Listings the latest bot run could read (fetch failures count against)",
        "Fichas que la última pasada del bot pudo leer (los fallos cuentan en contra)",
        "≥95%", _slo_read, _slo_bot["selected"],
        _slo_read / _slo_bot["selected"] >= 0.95))
    try:
        _slo_bot_age = (_slo_today - date.fromisoformat(
            str(_slo_bot.get("date")))).days
    except (TypeError, ValueError):
        _slo_bot_age = None
    _slo_targets.append((
        "Age of the latest bot run",
        "Edad de la última pasada del bot",
        "≤2 days", _slo_bot_age, None,
        _slo_bot_age is not None and _slo_bot_age <= 2))


def slo_body(lang="en"):
    es = lang == "es"
    n = len(services)
    met = "✓ cumplido" if es else "✓ met"
    unmet = "✗ no cumplido" if es else "✗ not met"
    target_rows = "".join(
        f"<tr><td>{esc(label_es if es else label_en)}</td>"
        f"<td>{esc(target.replace('days', 'días') if es else target)}</td>"
        f"<td>{measured if whole is None else f'{measured} / {whole} ({pct(measured, whole)})'}"
        f"{(' día' if measured == 1 else ' días') if es and whole is None else (' day' if measured == 1 else ' days') if whole is None else ''}</td>"
        f"<td>{met if ok else unmet}</td></tr>"
        for label_en, label_es, target, measured, whole, ok in _slo_targets)
    coverage_rows = "".join(
        f"<tr><td>{esc(label_es if es else label_en)}</td>"
        f"<td>{count} / {n}</td><td>{pct(count, n)}</td></tr>"
        for label_en, label_es, count in _slo_coverage)
    _bucket_counts = [sum(1 for a in _slo_ages if a >= lo and (hi is None or a <= hi))
                      for lo, hi in _slo_buckets]
    _age_unknown = n - len(_slo_ages)
    assert sum(_bucket_counts) + _age_unknown == n, "SLO freshness buckets must add up to n"
    bucket_rows = "".join(
        f"<tr><td>{lo}–{hi if hi is not None else '∞'} "
        f"{'días' if es else 'days'}</td>"
        f"<td>{count}</td><td>{pct(count, n)}</td></tr>"
        for (lo, hi), count in zip(_slo_buckets, _bucket_counts))
    if _age_unknown:
        bucket_rows += (f"<tr><td>{'sin fecha' if es else 'no date recorded'}</td>"
                        f"<td>{_age_unknown}</td><td>{pct(_age_unknown, n)}</td></tr>")
    bucket_rows += (f"<tr><td><strong>Total</strong></td>"
                    f"<td><strong>{sum(_bucket_counts) + _age_unknown} / {n}</strong></td>"
                    f"<td><strong>{pct(sum(_bucket_counts) + _age_unknown, n)}</strong></td></tr>")
    pipeline = []
    if _slo_bot.get("date"):
        _ok = _slo_bot.get("ok") or 0
        _flagged = _slo_bot.get("flagged_today") or 0
        _failed = _slo_bot.get("failed") or 0
        _selected = _slo_bot.get("selected") or 0
        # The bot run partitions the selected listings exactly:
        # unchanged + flagged pending review + fetch failed = selected.
        assert _ok + _flagged + _failed == _selected, (
            f"SLO bot partition {_ok}+{_flagged}+{_failed} != {_selected}")
        pipeline.append(
            (f"Última pasada del bot ({_slo_bot['date']}): de "
             f"{_selected} fichas, {_ok} sin cambios, {_flagged} con "
             f"cambio marcado pendiente de revisión y {_failed} con "
             f"fallo de lectura ({_ok} + {_flagged} + {_failed} = "
             f"{_selected}). Un fallo de lectura no significa que el "
             "dato esté mal, y un cambio marcado tampoco prueba que el "
             "límite cambiara: ambos entran en cola de revisión y "
             "nunca se publican sin verificar."
             if es else
             f"Latest bot run ({_slo_bot['date']}): of {_selected} "
             f"listings, {_ok} unchanged, {_flagged} flagged with a "
             f"page change pending review and {_failed} failed to "
             f"fetch ({_ok} + {_flagged} + {_failed} = {_selected}). "
             "A fetch failure does not mean the data is wrong, and a "
             "flag does not by itself prove the limit changed: both "
             "queue for review and are never published unverified."))
    if _slo_review.get("classes"):
        # A DIFFERENT cut of the same run (triage classes), not a
        # second partition to add to the one above; raw class names
        # are never shown to readers.
        _labels = {
            "unchanged": ("unchanged", "sin cambios"),
            "low": ("low-severity change", "cambio de severidad baja"),
            "medium": ("medium-severity change",
                       "cambio de severidad media"),
            "high": ("high-severity change", "cambio de severidad alta"),
            "published_mismatch": ("published data contradicted by page",
                                   "dato publicado contradicho por la página"),
            "health": ("fetch/health problem",
                       "problema de lectura o salud"),
        }
        _classes = _slo_review["classes"]
        assert sum(_classes.values()) == (_slo_review.get("selected")
                                          or sum(_classes.values())), (
            "SLO review-queue classes must add up to selected")
        classes = ", ".join(
            f"{_labels.get(k, (k, k))[1 if es else 0]}: {v}"
            for k, v in sorted(_classes.items(), key=lambda kv: -kv[1]))
        pipeline.append(
            (f"Cola de revisión ({str(_slo_review.get('generated_at', ''))[:10]}), "
             f"otro corte de la misma pasada (no se suma a la partición "
             f"anterior): {classes}. Nada se autopublica: cada cambio "
             "lo revisa una persona o un agente antes de tocar los datos."
             if es else
             f"Review queue ({str(_slo_review.get('generated_at', ''))[:10]}), "
             f"a different cut of the same run (not added to the "
             f"partition above): {classes}. Nothing auto-publishes: "
             "every change is reviewed before it touches the dataset."))
    if isinstance(_slo_pending, list) and _slo_pending:
        pipeline.append(
            (f"{len(_slo_pending)} avisos del bot pendientes de revisión."
             if es else
             f"{len(_slo_pending)} bot flags pending review."))
    if isinstance(_slo_snapshots, dict) and _slo_snapshots:
        pipeline.append(
            (f"Instantáneas de páginas oficiales guardadas: "
             f"{len(_slo_snapshots)} de {n} fichas."
             if es else
             f"Stored official-page snapshots: "
             f"{len(_slo_snapshots)} of {n} listings."))
    latest_change_date = max((c.get("date") or "" for c in changes),
                             default="")
    if es:
        return f"""<h1>SLO público: cobertura y frescura</h1>
<p class="sub">Medido el {_slo_today.isoformat()} desde los datos reales
de FreeQuota ({n} servicios en {len(by_category)} categorías,
{len(_real_free)} con nivel gratuito real; verificados entre
{_verified_dates[0] if _verified_dates else "—"} y
{_verified_dates[-1] if _verified_dates else "—"}). Esta página se
recalcula en cada generación: es la foto actual, no un historial de
disponibilidad. Los objetivos son nuestros; la columna medida sale de
los datos, y si un objetivo no se cumple, aquí se ve.</p>
<h2>Objetivos y medición actual</h2>
<table><thead><tr><th>Objetivo</th><th>Meta</th><th>Medido hoy</th>
<th>Estado</th></tr></thead><tbody>{target_rows}</tbody></table>
<h2>Cobertura de campos</h2>
<p>Lo que la página oficial no declara se registra como desconocido y
nunca se adivina; por eso algunos campos no llegan al 100&nbsp;%.</p>
<table><thead><tr><th>Campo</th><th>Fichas</th><th>Cobertura</th></tr>
</thead><tbody>{coverage_rows}</tbody></table>
<h2>Frescura de la verificación</h2>
<p>Edad de la última verificación de cada ficha. La más antigua tiene
{_slo_ages[-1] if _slo_ages else "—"} {'día' if _slo_ages and _slo_ages[-1] == 1 else 'días'}; la mediana,
{_slo_median_age} {'día' if _slo_median_age == 1 else 'días'}.</p>
<table><thead><tr><th>Edad</th><th>Fichas</th><th>Proporción</th></tr>
</thead><tbody>{bucket_rows}</tbody></table>
<h2>Proceso de revisión</h2>
<ul>{''.join(f'<li>{esc(item)}</li>' for item in pipeline)}
<li>{len(changes)} cambios verificados registrados; el más reciente,
{esc(latest_change_date)}. Ver el <a href="/es/changes/">registro de
cambios</a> y las <a href="/es/statistics/">estadísticas</a>.</li></ul>
{SUPPORT_LINE_ES}"""
    return f"""<h1>Public SLO: coverage &amp; freshness</h1>
<p class="sub">Measured {_slo_today.isoformat()} from the real FreeQuota
dataset ({n} services in {len(by_category)} categories, {len(_free)}
with a real free tier; verified between
{_verified_dates[0] if _verified_dates else "—"} and
{_verified_dates[-1] if _verified_dates else "—"}). This page is
recomputed on every generation: it is the current snapshot, not a
historical uptime record. The targets are ours; the measured column
comes from the data, and if a target is missed, it shows here.</p>
<h2>Targets vs current measurement</h2>
<table><thead><tr><th>Objective</th><th>Target</th><th>Measured today</th>
<th>Status</th></tr></thead><tbody>{target_rows}</tbody></table>
<h2>Field coverage</h2>
<p>What an official page does not state is recorded as unknown and
never guessed, which is why some fields are below 100%.</p>
<table><thead><tr><th>Field</th><th>Listings</th><th>Coverage</th></tr>
</thead><tbody>{coverage_rows}</tbody></table>
<h2>Verification freshness</h2>
<p>Age of each listing's last verification. The oldest is
{_slo_ages[-1] if _slo_ages else "—"} {'day' if _slo_ages and _slo_ages[-1] == 1 else 'days'}; the median is
{_slo_median_age} {'day' if _slo_median_age == 1 else 'days'}.</p>
<table><thead><tr><th>Age</th><th>Listings</th><th>Share</th></tr>
</thead><tbody>{bucket_rows}</tbody></table>
<h2>Review pipeline</h2>
<ul>{''.join(f'<li>{esc(item)}</li>' for item in pipeline)}
<li>{len(changes)} verified changes recorded; latest
{esc(latest_change_date)}. See the <a href="/changes/">change log</a>
and <a href="/statistics/">statistics</a>.</li></ul>
{SUPPORT_LINE}"""


for _lang, _path, _title, _desc in (
        ("en", "/slo/", "Public SLO: coverage & freshness",
         f"FreeQuota coverage and freshness SLO measured from the real "
         f"dataset: {len(services)} services, "
         f"{_slo_within_30} verified within 30 days, median "
         f"verification age {_slo_median_age} days."),
        ("es", "/es/slo/", "SLO público: cobertura y frescura",
         f"SLO de cobertura y frescura de FreeQuota medido desde los "
         f"datos reales: {len(services)} servicios, "
         f"{_slo_within_30} verificados en 30 días, edad mediana "
         f"{_slo_median_age} días.")):
    written += write_if_changed(
        SITE / _path.strip("/") / "index.html",
        page(_title, _desc, slo_body(_lang), _path, lang=_lang,
             alternates=(("en", "/slo/"), ("es", "/es/slo/")),
             json_ld=breadcrumb_ld([
                 ("Inicio" if _lang == "es" else "Home",
                  "/es/" if _lang == "es" else "/"),
                 (_title, None)])),
    )


# Startup credits / deals (cycle14): membership comes from the derived
# offer_type only -- trial_credit / one_time_package are deals, a
# recurring_free tier with a signup bonus is listed separately as a
# bonus (never as a deal), and closed/winding-down/expired offers are
# excluded entirely. Expiry shown is the real recorded expires text;
# a dated expiry already past excludes the deal, and no date is ever
# scraped from unrelated free_tier prose.
def _deal_expiry(s):
    exp = (s.get("expires") or "").strip()
    return exp or None
def _deal_expired(s):
    exp = _deal_expiry(s) or ""
    today = datetime.now(timezone.utc).date().isoformat()
    return any(m.group(0) < today and re.search(
        r"through|until|ends?\b|expired|valid", exp[max(0, m.start()-45):m.end()+45], re.I)
        for m in re.finditer(r"20\d\d-\d\d-\d\d", exp))
_deals, _bonuses = [], []
for _s in services:
    if derived_service_status(_s) != "open" or _deal_expired(_s):
        continue  # closed / winding down / expired: out, not "dead deals"
    _kind = derived_offer_type(_s)
    if _kind in ("trial_credit", "one_time_package"):
        _deals.append((_s, _kind, _deal_expiry(_s)))
    elif _kind == "recurring_free" and re.search(
            r"\b(sign-?up (?:credit|bonus)|welcome credits?|trial|one-time (?:credit|bonus))\b",
            f"{_s.get('free_tier') or ''} {_s.get('expires') or ''}", re.I) \
            and not re.search(r"\bno (?:free )?trial\b|\bno sign-?up credits?\b",
                              f"{_s.get('free_tier') or ''}", re.I):
        _bonuses.append((_s, "recurring+bonus", _deal_expiry(_s)))
for _lang, _path, _title in (("en", "/deals/", "Startup credits, trials and deals"),
                             ("es", "/es/deals/", "Créditos startup, trials y ofertas")):
    def _rows(items):
        return "".join(
            f"<li><a href='/services/{esc(s['id'])}/'><b>{esc(s['name'])}</b></a> "
            f"[{esc(k)}] {esc(s.get('free_tier') or '')} — "
            f"{'caducidad' if _lang=='es' else 'expiry'}: {esc(exp or ('no consta' if _lang=='es' else 'not stated'))}; "
            f"{'verificado' if _lang=='es' else 'verified'} {esc(s.get('verified_at') or '')} · "
            f"<a href='{esc(s.get('source_url') or '')}' rel='noopener'>"
            f"{'fuente oficial' if _lang=='es' else 'official source'}</a></li>"
            for s, k, exp in items)
    _live = sorted(_deals, key=lambda d: (d[1], d[0]["name"]))
    _bonus = sorted(_bonuses, key=lambda d: d[0]["name"])
    _note = ("Solo trials y paquetes únicos (offer_type trial/one-time): nunca se "
             "presentan como free tier recurrente. Los niveles recurrentes con bono "
             "de registro van aparte. Cerrados, en cierre y caducados quedan fuera. "
             "La caducidad es la registrada en la ficha; si no consta, no se adivina."
             if _lang == "es" else
             "Trials and one-time packages only (offer_type trial/one-time): never "
             "presented as a recurring free tier. Recurring tiers with a signup "
             "bonus are listed separately. Closed, winding-down and expired offers "
             "are excluded. Expiry is the recorded expiry; if not stated, never guessed.")
    _body = (f"<h1>{esc(_title)}</h1><p>{_note}</p>"
             f"<h2>{'Trials y paquetes únicos vigentes' if _lang=='es' else 'Live trials and one-time packages'} ({len(_live)})</h2><ul>{_rows(_live)}</ul>"
             + (f"<h2>{'Nivel recurrente con bono aparte' if _lang=='es' else 'Recurring free tier with a separate bonus'} ({len(_bonus)})</h2><ul>{_rows(_bonus)}</ul>" if _bonus else "")
             + (SUPPORT_LINE_ES if _lang == "es" else SUPPORT_LINE))
    written += write_if_changed(
        SITE / _path.strip("/") / "index.html",
        page(_title, _note, _body, _path, lang=_lang,
             alternates=(("en", "/deals/"), ("es", "/es/deals/"))))

# 2026 recap: changes.json also holds verification corrections (entries
# catching up with what an official page already said), which are not
# 2026 policy changes. Only entries whose summary plainly describes a
# cut, shutdown or expansion are listed as events; the rest are counted
# and linked to the full log instead of being dressed up as news.
_EVENT_RE = re.compile(
    r"\b(removed|cut|shut|closed|ended|retired|sunset|halving|"
    r"zero free|winding down|no longer|raised|"
    r"moved from .* to free)\b", re.I)
_NOT_EVENT_RE = re.compile(
    r"^(\{|add |correct|update|set |note|removed the discontinued)|"
    r"verified on official|expanded in copy|discount ended|"
    r"no longer published", re.I)
_events_2026 = sorted(
    (c for c in _changes_2026
     if _EVENT_RE.search(c.get("summary") or "")
     and not _NOT_EVENT_RE.search(c.get("summary") or "")),
    key=lambda c: (c.get("date") or "", (c.get("service") or "").lower()))
_months = {}
for c in _changes_2026:
    _months[(c.get("date") or "")[:7]] = _months.get((c.get("date") or "")[:7], 0) + 1
_month_rows = "".join(
    f"<tr><td>{esc(m)}</td><td>{n}</td></tr>" for m, n in sorted(_months.items()))
_event_rows = []
for c in dedupe_changes(_events_2026):
    sid = change_service_id(c)
    name = esc(c.get("service"))
    if sid:
        name = f"<a href='/services/{esc(sid)}/'><b>{name}</b></a>"
    else:
        name = f"<b>{name}</b>"
    source = ""
    if safe_https_url(c.get("source_url")):
        source = (f" · <a href=\"{esc(safe_https_url(c['source_url']))}\" "
                  "rel=\"noopener\">source</a>")
    _event_rows.append(
        f"<div class='change'><b>{esc(c.get('date'))}</b> · {name} — "
        f"{esc(human_change_summary(c.get('summary') or ''))}{source}</div>")
recap_body = f"""<h1>Free tier changes in 2026: the recap</h1>
<p class="sub">The documented free-tier cuts, shutdowns and rare
expansions of 2026, from FreeQuota's change log — each with its
official source.</p>
<p>FreeQuota tracked <strong>{len(_changes_2026)} confirmed entries in
2026</strong> across {len({(c.get('service') or '').lower() for c in _changes_2026})}
services. Of those, <strong>{len(_events_2026)} describe an actual
2026 policy event</strong> — a free tier cut, removed, shut down or
expanded — and are listed below in date order. The remaining
{len(_changes_2026) - len(_events_2026)} are mostly verification
corrections from December 2026, when the whole dataset was re-checked
against official pages and entries caught up with limits that were
already in force; they are in the <a href="/changes/">full change
log</a>, not dressed up here as 2026 news.</p>
<h2>The events</h2>
{''.join(_event_rows)}
<h2>Entries by month</h2>
<table><thead><tr><th>Month</th><th>Tracked entries</th></tr></thead>
<tbody>{_month_rows}</tbody></table>
<p>December dominates because that is when full-dataset verification
ran, not because every free tier changed at once. For the current
state of any service, see its <a href="/services/">service page</a>;
for the aggregate picture, see
<a href="/statistics/">free-tier statistics</a>. New changes are
published on the <a href="/changes/">changes page</a> and in the
<a href="/feed.xml">RSS feed</a>.</p>
{SUPPORT_LINE}"""
written += write_if_changed(
    SITE / "changes" / "2026" / "index.html",
    page("Free tier changes in 2026",
         f"{len(_events_2026)} documented free-tier cuts, shutdowns and "
         "expansions in 2026, each with its official source, from "
         f"{len(_changes_2026)} tracked entries.",
         recap_body, "/changes/2026/",
         json_ld=breadcrumb_ld([("Home", "/"), ("Changes", "/changes/"),
                                ("Free tier changes in 2026", None)])),
)


def rfc822(date_str):
    # Cap at today: announced future changes (e.g. a shutdown dated next
    # week) must not publish with a future pubDate, which readers hide.
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        dt = datetime.now(timezone.utc)
    today = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0)
    return format_datetime(min(dt, today))


_feed_entries = []  # (date, rss_item, json_item); sorted desc at the end
for _mon, _sun, _items in _weekly:
    _wid = week_id(_mon)
    _rss = (
        "<item>"
        f"<title>Weekly free tier changes {_wid}: {len(_items)} verified</title>"
        f"<link>{BASE}/changes/weekly/{_wid}/</link>"
        f"<guid isPermaLink=\"false\">weekly-{_wid}</guid>"
        f"<pubDate>{rfc822(_sun.isoformat())}</pubDate>"
        f"<description>{len(_items)} verified published free-tier changes "
        f"{_mon} to {_sun}, each with its official source.</description></item>")
    _feed_entries.append((_sun.isoformat(), _rss, {
        "id": f"weekly-{_wid}",
        "url": f"{BASE}/changes/weekly/{_wid}/",
        "title": f"Weekly free tier changes {_wid}: {len(_items)} verified",
        "content_text": (f"{len(_items)} verified published free-tier "
                         f"changes {_mon} to {_sun}, each with its "
                         "official source."),
        "date_published": f"{_sun.isoformat()}T00:00:00Z"}))
for c in sorted_changes:
    sid = change_service_id(c)
    link = f"{BASE}/services/{sid}/" if sid else (safe_https_url(c.get("source_url")) or BASE + "/changes/")
    summary = c.get("summary") or c.get("change") or ""
    summary = human_change_summary(summary)
    description = summary
    if safe_https_url(c.get("source_url")):
        description += f" Source: {safe_https_url(c['source_url'])}"
    # GUID must be unique per entry: same-day same-service changes used to
    # collide (date+service only), so append a short summary hash.
    digest = hashlib.sha1(
        f"{c.get('date')}|{c.get('service')}|{c.get('summary') or c.get('change') or ''}|{link}".encode()
    ).hexdigest()[:8]
    guid = re.sub(r"[^a-z0-9]+", "-", f"{c.get('date')}-{c.get('service')}".lower()).strip("-") + "-" + digest
    _rss = (
        "<item>"
        f"<title>{xml_escape(str(c.get('service') or ''))}: {xml_escape(summary)}</title>"
        f"<link>{xml_escape(link)}</link>"
        f"<guid isPermaLink=\"false\">{xml_escape(guid)}</guid>"
        f"<pubDate>{rfc822(c.get('date'))}</pubDate>"
        f"<description>{xml_escape(description)}</description>"
        "</item>"
    )
    _feed_entries.append((c.get("date") or "", _rss, {
        "id": guid, "url": link,
        "title": f"{c.get('service') or ''}: {summary}",
        "content_text": description,
        "date_published": f"{c.get('date') or ''}T00:00:00Z",
        **({"external_url": safe_https_url(c["source_url"])}
           if safe_https_url(c.get("source_url")) else {})}))
# One chronological stream, newest first: weekly digests and individual
# changes interleaved by date, never all weeklies before all changes.
_feed_entries.sort(key=lambda e: e[0], reverse=True)
rss_items = [e[1] for e in _feed_entries]
json_items = [e[2] for e in _feed_entries]
last_build = rfc822(sorted_changes[0].get("date")) if sorted_changes else rfc822("")
feed = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
    "<title>FreeQuota — free tier changes</title>"
    f"<link>{BASE}/changes/</link>"
    f'<atom:link href="{BASE}/feed.xml" rel="self" type="application/rss+xml"/>'
    "<description>Tracked free-tier cuts and changes, verified against official pages.</description>"
    "<language>en</language><ttl>1440</ttl>"
    f"<lastBuildDate>{last_build}</lastBuildDate>"
    + "".join(rss_items)
    + "</channel></rss>\n"
)
written += write_if_changed(SITE / "feed.xml", feed)
assert len(json_items) == len(rss_items)
written += write_if_changed(SITE / "feed.json", json.dumps({
    "version": "https://jsonfeed.org/version/1.1",
    "title": "FreeQuota — free tier changes",
    "home_page_url": BASE + "/changes/",
    "feed_url": BASE + "/feed.json",
    "items": json_items}, indent=1, ensure_ascii=False) + "\n")

# ---------------------------------------------------------------- static pages
free_count = sum(1 for s in services if offer_kind(s) == "free"
                 and derived_service_status(s) == "open")
latest_verified = max((s.get("verified_at") or "" for s in services), default="")
donation_block = (
    "<p>Donations in USDT on <strong>BNB Smart Chain (BEP-20) only</strong>:</p>"
    f"<p><code>{esc(DONATION_ADDRESS)}</code></p>"
    "<p>⚠️ Send only BNB Smart Chain assets to this address; "
    "assets sent on other networks will be lost.</p>"
)

methodology_body = f"""<h1>Methodology</h1>
<p class="sub">How every entry on FreeQuota is verified, and what the
daily bot does and does not do.</p>
<h2>Verification</h2>
<ul>
<li>Every service is checked against its <strong>official pricing or
documentation page</strong> — that page is linked as the source on each
service page, with the date it was last verified.</li>
<li>Free-tier limits are recorded as concrete numbers (requests, credits,
storage, seats), not marketing words like "generous".</li>
<li>Whether a card is required, and when a free tier expires, is recorded
only when an official page states it. If the official page does not say,
the entry says "not stated" rather than guessing.</li>
<li>Services with <strong>no free tier</strong> are listed as such, with any
trial or one-time credit described separately — a trial is never presented
as a free tier.</li>
<li>Benchmark and model information is shown only where it was recorded
from a source, and the benchmark source is linked on the service page.</li>
</ul>
<h2>The daily bot</h2>
<p>A bot re-checks official source pages daily and hashes their visible
text. Where a pricing page blocks the bot, it hashes a secondary official
page instead (docs, changelog, status page or official releases) — a
weaker signal, counted separately as "secondary" coverage in the README
and <code>data/bot-status.json</code>. Entries with no working automated
check are queued for manual review in a weekly coverage issue rather
than silently skipped. When a checked page changes, the bot
<strong>flags the service for human re-verification</strong> (unreviewed
flags are not published). The bot never edits limits by itself: a
flagged change is only published after the new limit has been read on
the official page.</p>
<h2>Ranking</h2>
<p>Category pages list services with a real free tier first, then by
recorded quality tier (frontier, then strong, then good). Alternatives on
each service page prefer services with a free tier in the same category or
use case. <strong>Paid placement never affects ranking</strong>, inclusion,
limits or verification — see <a href="/sponsor/">sponsorship</a>.</p>
<h2>Corrections</h2>
<p>Free tiers change constantly. If an entry is wrong or out of date, open
an issue or pull request on <a href="{GITHUB}">GitHub</a> with the official
page proving the current limit. No official source, no merge. Always
confirm on the official page before depending on a free tier in
production.</p>"""

methodology_body_es = f"""<h1>Metodología</h1>
<p class="sub">Cómo se verifica cada entrada de FreeQuota, y qué hace y
qué no hace el bot diario.</p>
<h2>Verificación</h2>
<ul>
<li>Cada servicio se comprueba en su <strong>página oficial de precios o
documentación</strong>: esa página se enlaza como fuente en cada ficha,
con la fecha de la última verificación.</li>
<li>Los límites del nivel gratuito se registran como números concretos
(peticiones, créditos, almacenamiento, puestos), no palabras de
marketing como «generoso».</li>
<li>Si pide tarjeta y cuándo vence un nivel gratuito solo se registra
cuando una página oficial lo declara. Si no lo dice, la entrada dice
«no consta» en lugar de adivinar.</li>
<li>Los servicios <strong>sin nivel gratuito</strong> se listan como tal,
con cualquier prueba o crédito único descrito aparte: una prueba nunca
se presenta como nivel gratuito.</li>
<li>La información de benchmarks y modelos solo se muestra donde se
registró desde una fuente, enlazada en la ficha.</li>
</ul>
<h2>El bot diario</h2>
<p>Un bot vuelve a comprobar a diario las páginas oficiales y calcula el
hash de su texto visible. Cuando una página de precios bloquea al bot,
calcula el hash de una página oficial secundaria (documentación,
registro de cambios, estado o versiones oficiales): una señal más débil,
contada aparte como cobertura «secundaria». Las entradas sin comprobación
automática que funcione se ponen en cola para revisión manual en un
issue semanal de cobertura, en lugar de saltarse en silencio. Cuando una
página comprobada cambia, el bot <strong>marca el servicio para
reverificación humana</strong> (las marcas sin revisar no se publican).
El bot nunca edita límites por sí mismo: un cambio marcado solo se
publica después de leer el límite nuevo en la página oficial.</p>
<h2>Clasificación</h2>
<p>Las páginas de categoría listan primero los servicios con nivel
gratuito real y luego por nivel de calidad registrado (frontier, strong,
good). Las alternativas de cada ficha prefieren servicios con nivel
gratuito en la misma categoría o caso de uso. <strong>El pago nunca
afecta la clasificación</strong>, la inclusión, los límites ni la
verificación: ver <a href="/es/sponsor/">patrocinio</a>.</p>
<h2>Correcciones</h2>
<p>Los niveles gratuitos cambian constantemente. Si una entrada está mal
o desactualizada, abre un issue o pull request en
<a href="{GITHUB}">GitHub</a> con la página oficial que pruebe el límite
actual. Sin fuente oficial no hay fusión. Confirma siempre en la página
oficial antes de depender de un nivel gratuito en producción.</p>"""

about_body = f"""<h1>About FreeQuota</h1>
<p class="sub">A verified directory of free tiers for AI APIs and developer
services — with the real limits, whether a card is required, and when they
expire.</p>
<p>The dataset currently tracks <strong>{len(services)} services</strong>,
of which <strong>{free_count} have a real free tier</strong>
(recurring, open), {_finite_open_count} a finite free quota that does
not renew, {_winding_free_count} a free tier but are winding down and
{_no_free_count} no free tier. Every
entry is verified against the official pricing page, and a bot watches
official pages for changes daily where they can be fetched (see the
coverage split in the <a href="/methodology/">methodology</a>).</p>
<p>The dataset compilation is CC BY 4.0 (attribution required); code is MIT, on
<a href="{GITHUB}">GitHub</a>, so anyone can reuse it, audit it or correct
it. Aggregate numbers are on the
<a href="/statistics/">statistics page</a>. Recent free-tier cuts and
changes are tracked on the
<a href="/changes/">changes page</a> and in the
<a href="/feed.xml">RSS feed</a>.</p>
<h2>Donations</h2>
<p>FreeQuota is free and carries no paywall. Donations are for anyone, in
any amount, with an optional public donors wall. If it saved you from a
surprise bill or a dead free tier, you can chip in:</p>
{donation_block}
<h2>Sponsorship</h2>
<p>Sponsorship is separate business support: 3 rotating, clearly labelled
founding slots at 29 USDT for 30 days with a 50-click guarantee.
Businesses can <a href="/sponsor/">sponsor FreeQuota</a>; payment never
affects ranking.</p>"""

about_body_es = f"""<h1>Acerca de FreeQuota</h1>
<p class="sub">Un directorio verificado de niveles gratuitos de APIs de
IA y servicios para desarrolladores, con los límites reales, si pide
tarjeta y cuándo vencen.</p>
<p>Los datos siguen actualmente <strong>{len(services)}
servicios</strong>, de los cuales <strong>{free_count} tienen un nivel
gratuito real</strong> (recurrente y abierto), {_finite_open_count} una
cuota gratuita finita que no se renueva, {_winding_free_count} un nivel
gratuito en cierre y {_no_free_count} no tienen nivel gratuito. Cada
entrada se verifica en la
página oficial de precios y un bot vigila a diario las páginas oficiales
cuando se pueden descargar (ver la
<a href="/es/methodology/">metodología</a>).</p>
<p>La compilación de datos es CC BY 4.0 (atribución obligatoria); el código es MIT en
<a href="{GITHUB}">GitHub</a>: cualquiera puede reutilizarlos, auditarlos
o corregirlos. Las cifras agregadas están en la
<a href="/es/statistics/">página de estadísticas</a> y los recortes y
cambios recientes en la <a href="/es/changes/">página de cambios</a> y
en el <a href="/feed.xml">RSS</a>. Las fichas de cada servicio están en
inglés; el resto de esta sección, en español.</p>
<h2>Donaciones</h2>
<p>FreeQuota es gratuito y no tiene muro de pago. Las donaciones son para
cualquiera, en cualquier cantidad, con muro público de donantes
opcional. Si te ahorró una factura sorpresa o un nivel gratuito muerto,
puedes aportar en <a href="/#support">la portada</a>.</p>
<h2>Patrocinio</h2>
<p>El patrocinio es apoyo de empresa aparte: 3 espacios fundadores en
rotación y claramente etiquetados, 29 USDT por 30 días con garantía de
50 clics. Las empresas pueden <a href="/es/sponsor/">patrocinar
FreeQuota</a>; el pago nunca afecta la clasificación.</p>"""

# Sponsorship is a purchase, not a donation: its payment block must not
# reuse the "Donations in USDT" wording (same address, different deal).
sponsor_payment_block = (
    "<p>Sponsorship payment — <strong>29 USDT on BNB Smart Chain "
    "(BEP-20) only</strong>:</p>"
    f"<p><code>{esc(DONATION_ADDRESS)}</code></p>"
    "<p>⚠️ Send only BNB Smart Chain assets to this address; "
    "assets sent on other networks will be lost. Do not pay until your "
    "sponsorship has been accepted in the GitHub issue (step 2 below).</p>"
)

sponsor_payment_block_es = (
    "<p>Pago del patrocinio — <strong>29 USDT en BNB Smart Chain "
    "(BEP-20) únicamente</strong>:</p>"
    f"<p><code>{esc(DONATION_ADDRESS)}</code></p>"
    "<p>⚠️ Envía solo activos de BNB Smart Chain a esta dirección; los de "
    "otras redes se perderán. No pagues hasta que tu patrocinio sea "
    "aceptado en el issue de GitHub.</p>"
)

sponsor_body = f"""<h1>Sponsor FreeQuota</h1>
<p class="sub">Founding sponsorship for businesses: <strong>29 USDT for
30 days</strong>, 3 rotating slots, 50-click guarantee.</p>
<p><strong>Sponsorship is not a donation.</strong> Donations are for
anyone, in any amount, with an optional public donors wall — see
<a href="/#support">donate</a>. Sponsorship is business support with a
labelled card and the benefits below.</p>
<p>FreeQuota is a verified directory of {len(services)} AI and
developer services ({free_count} with a real free tier; dataset last
verified {latest_verified}), checked against official pages and watched
daily by a bot where those pages can be fetched. The dataset is open on
<a href="{GITHUB}">GitHub</a> (MIT) — see the
<a href="/methodology/">methodology</a>.
Sponsorship keeps that verification work going.</p>
<p><strong>Current status: <span data-sponsor-status>checking slots…</span></strong>
Current and past founding sponsors are listed in the archive below.</p>
<h2>Sponsor packages (levels)</h2>
<p>Four levels, all labelled, none of them a ranking product.
<strong>No package includes featured placement</strong> (no “featured”
badge or position inside any service list), <strong>ranking</strong>
(order, score or “#1” anywhere), or <strong>affiliates</strong> (no
affiliate links, commissions or CPA placement). Every paid link is
labelled and carries <code>rel="sponsored nofollow noopener"</code>.</p>
<ul>
<li><strong>Supporter — any amount (donation).</strong> For anyone:
donate any amount in USDT, optional name on the public donors wall.
No card, no slot, no placement of any kind.</li>
<li><strong>Founder — 29 USDT / 30 days.</strong> One of only
<strong>3 rotating founding slots</strong>, clearly labelled
“Sponsored” card outside every service list, <strong>50-click
guarantee</strong> (fewer than 50 counted clicks in the first 30 days
extends the same slot free for the next 30), founding price locked
6 months, permanent founding-archive entry. Full terms below.</li>
<li><strong>Category — 19 USDT / 30 days.</strong> One labelled
“Sponsored” card on a single <a href="/best/">/best/ category</a>
page, outside the service list; one slot per category, availability
stated before payment.</li>
<li><strong>Steps — small one-off items.</strong> Fast-track review
of a new listing submission <strong>9 USDT</strong> (48-hour SLA,
refunded if rejected or the deadline is missed); relaunch mention
after a verified change <strong>15 USDT</strong>; verified
coupon/offer block <strong>19 USDT / 90 days</strong>. Details and
refund rules under “More steps” below.</li>
</ul>
<h2>What you get</h2>
<ul>
<li><strong>Founding bonus:</strong> the first 3 founding sponsors get 30 paid days + 30 bonus days in the same rotating slot (60 days total for 29 USDT), founding price locked 6 months. The bonus never buys ranking, order or verdict. The 50-click guarantee below is separate from the bonus: if it triggers, it adds 30 further free days, for up to 90 days total.</li>
<li><strong>One of 3 rotating founding slots.</strong> Up to three
sponsors share the rotation; one labelled card is shown per pageview,
chosen at random among the live sponsors. No slot is exclusive.</li>
<li>A <strong>card clearly labelled “Sponsored”</strong> (logo, your name
up to 40 characters, one factual tagline up to 90 characters, one link)
on the <a href="/">homepage</a>, the <a href="/es/">Spanish homepage</a>,
and all six category pages under <a href="/best/">/best/</a> and
<a href="/es/best/free-llm-apis/">/es/best/</a>. The card sits outside the
service lists, never inside them, and its link carries
<code>rel="sponsored nofollow noopener"</code> — no SEO or link value is
being sold.</li>
<li><strong>50-click guarantee:</strong> if your card receives fewer than
50 counted clicks in your first 30 days, 30 further days in the same
slot are free, automatically, on top of the 30 bonus days (up to 90
days total for the 29 USDT founding price). Clicks are counted in aggregate,
deduplicated per visitor per UTC day; no personal data is shared.</li>
<li>Your <strong>logo and link on this sponsors page</strong> and in the
<a href="{GITHUB}">GitHub README</a> for the same period, plus a
<strong>permanent entry in the founding-sponsor archive</strong> below.</li>
<li>A <strong>mention in the <a href="/changes/">changes</a> feed</strong>
when your period starts.</li>
<li>At the end of the period, a <strong>report of aggregate card views,
clicks and pageviews</strong> for the pages that carried your card, from
FreeQuota's first-party analytics (see <a href="/privacy/">privacy</a>).
No user data is collected for sponsors or shared with them.</li>
<li><strong>Founding price locked for 6 months:</strong> the first three
sponsors may renew consecutive 30-day periods at the same 29 USDT for up
to six months from their first start date.</li>
</ul>
<p>Traffic is still small and growing, which is why the founding price is
29 USDT and why the click guarantee exists: you never pay for a month
that produced almost no clicks.</p>
<h2>What sponsorship never buys</h2>
<ul>
<li><strong>Payment never affects ranking.</strong> It does not change a
service's position in any list, its recorded limits, its free-tier
status, or how it is verified. Rankings follow the
<a href="/methodology/">methodology</a> only.</li>
<li>Sponsorship does not buy inclusion: a service is listed only if it
belongs in the dataset and can be verified against an official page.</li>
<li>No preview, delay or veto over dataset changes — if a sponsor's free
tier is cut during their period, the cut is published the same way and
at the same speed as anyone else's.</li>
<li>Your tagline must be factual and checkable on your official page
(a trial is not a free tier; comparative claims like “best” or “#1” are
not accepted). Copy is approved before payment, not after.</li>
</ul>
<h2>Terms</h2>
<ul>
<li>Price: <strong>29 USDT for 30 calendar days</strong>, paid in USDT on
BNB Smart Chain (BEP-20) only, to the address below.</li>
<li>Your 30 days start on the day the card goes live, not the day you
pay. The card goes live within 3 days of payment being confirmed
on-chain and copy approved.</li>
<li><strong>Click guarantee:</strong> fewer than 50 counted clicks in the
first 30 days extends the same slot free for the next 30 days,
automatically; the extension is recorded in the sponsor registry and
shown in the archive. Counted clicks are deduplicated per visitor per
UTC day to resist inflation.</li>
<li><strong>If the card is not displayed, you do not pay for it.</strong>
If we reject your sponsorship, if you cancel before the card goes live,
or if the card is not live within 7 days of confirmed payment and
approved copy, the full 29 USDT is refunded to the address that sent it.
If the card is down or removed during your period through our fault, you
choose either a day-for-day extension or a pro-rata refund for the days
not displayed.</li>
<li>The one exception: if the card is removed because your copy turned
out to be false and is not corrected within 48 hours of notice, there is
no refund for the elapsed period.</li>
<li>An accepted sponsorship is reserved for 48 hours while payment is
sent; after that the slot is released.</li>
</ul>
<h2>Open inventory (live)</h2>
<p>Every slot, its state and its dates are public — the same registry
that renders the card. No hidden inventory, no invented scarcity.</p>
<div data-sponsor-inventory><p>Loading live inventory…</p></div>
<noscript><p>Live slot and category inventory needs JavaScript; the founding terms above (3 rotating slots, 29 USDT/30 days) and the category step below still apply. Open a GitHub issue to check current availability.</p></noscript>
<h2>Exact slot preview</h2>
<p>This is the card exactly as visitors see it (example copy, labelled
Sponsored, outside every service list, on the homepages and the six
category pages):</p>
<section class="sponsor-slot" aria-label="Sponsored example">
<p class="sponsor-label">Sponsored</p>
<a class="sponsor-card" href="/sponsor/" rel="sponsored nofollow noopener"><strong>Your product (example)</strong><span>One factual tagline, up to 90 characters, checked on your official page.</span></a>
<p class="sponsor-note">Payment never affects ranking. <a href="/sponsor/">Become a sponsor</a></p>
</section>
<h2>Media kit (dated {latest_verified})</h2>
<ul>
<li><strong>What it is:</strong> verified directory of {len(services)}
AI/developer services, {free_count} with a real free tier, each record
dated and sourced; open dataset (CC BY 4.0, attribution required; code MIT; archived on Zenodo, DOI 10.5281/zenodo.25769525), JSON API and MCP for
agents, EN + ES.</li>
<li><strong>Audience, honestly:</strong> traffic is still small and
growing; we do not publish invented reach numbers. Live aggregate
counters are public in the
<a href="{WORKER}/api/stats">stats API</a> and the
<a href="/statistics/">statistics page</a> — check them before paying.</li>
<li><strong>Surfaces:</strong> one rotating labelled card on the EN/ES
homepages and the six /best/ category pages, logo+link here and in the
GitHub README, archive entry, changes-feed mention, end-of-period
aggregate report.</li>
<li><strong>Measurement:</strong> first-party aggregate views/clicks,
clicks deduplicated per visitor per UTC day; no personal data, ever.</li>
</ul>
<h2>Price ladder (written triggers)</h2>
<ul>
<li><strong>Founding — 29 USDT / 30 days:</strong> the first 3 sponsors,
price locked for 6 months of consecutive renewals, 50-click guarantee.</li>
<li><strong>Regular — 49 USDT / 30 days:</strong> starts when the 3
founding slots have been taken <em>or</em> the site passes 5,000
pageviews in a calendar month, whichever comes first. Founding sponsors
keep their locked price; the trigger and date are announced on this
page before anyone is charged the new price.</li>
<li>The smaller steps below (fast-track, category sponsor, relaunch,
verified coupon) have their own written prices and refund rules. If a
new tier is ever added, it is written here first, before it is sold.</li>
</ul>
<h2>What we never sell</h2>
<ul>
<li>Ranking, position, score, featured placement or “#1” anything —
in lists, search, alternatives, compare or the API/MCP. No affiliate
links or commissions either.</li>
<li>Inclusion, exclusion, or faster/slower verification of any service;
basic data updates are never charged to the listed company.</li>
<li>Preview, delay or veto over a verified change — a sponsor's own
free-tier cut is published at the same speed as anyone's.</li>
<li>Link value: every sponsor link is
<code>rel="sponsored nofollow noopener"</code>; no dofollow, no badge
pressure, no queue-jumping by badge.</li>
<li>“Verified” badges without verification, reviews, votes that decide
publication, reader data, or undisclosed advertising. Trials are never
labelled as free tiers, paid or not.</li>
</ul>
<h2>More steps (none of them buys ranking)</h2>
<ul>
<li><strong>Fast-track review — 9 USDT one-time, 48-hour SLA, refund if
rejected.</strong> Expedited review of a <em>new listing submission</em>
under exactly the same inclusion criteria as the free queue. If the
submission is rejected, or the 48-hour decision deadline is missed, the
full 9 USDT is refunded to the sending address. It never buys inclusion
or position, and it does not apply to data updates or corrections of
listed services — those are always free and are never delayed because
someone else paid.</li>
<li><strong>Category sponsor — 19 USDT / 30 days.</strong> One labelled
“Sponsored” card per <a href="/best/">/best/ category</a> (six
categories), outside the service list, link
<code>rel="sponsored nofollow noopener"</code>. One slot per category;
availability is stated before payment and the list order never changes.</li>
<li><strong>Relaunch — 15 USDT one-time.</strong> After a verified,
published change to your free tier (within 30 days of verification), a
labelled mention in the <a href="/changes/">changes feed</a> and the
weekly newsletter. Pending or unverified changes do not qualify; the
change itself is published at the same speed whether you buy this or
not.</li>
<li><strong>Verified coupon/offer — 19 USDT / 90 days.</strong> A
labelled “Offer” block on your listing with the code, its expiry date
and the date we checked it on your official page. Expired or false
offers are removed; trials are labelled as trials, never as free
tiers.</li>
<li><strong>No affiliates.</strong> No package above includes
affiliate links, commissions or CPA placement, and featured placement
and ranking are not sold at any level. Every paid link is labelled
next to it and carries
<code>rel="sponsored nofollow noopener"</code>; payment never changes
order, limits or verdicts.</li>
</ul>
<p>Same route as sponsorship: open a GitHub issue first, wait for
acceptance, then pay in USDT on BNB Smart Chain (BEP-20). Do not pay
before acceptance.</p>
<h2>How to sponsor</h2>
<ol>
<li>Open an issue on <a href="{GITHUB}/issues/new?title=Sponsorship">GitHub</a> with the name, tagline,
link and logo you want on the card. Do not pay yet.</li>
<li>Wait for the sponsorship and copy to be accepted in that issue. If it
is not a fit, you are told before any money moves.</li>
<li>Send the exact amount stated in your acceptance (founding 29 USDT, regular 49 USDT, category 19 USDT; small steps as listed above) in USDT on BNB Smart Chain (BEP-20) to the address below and post the transaction hash in the issue.</li>
<li>The card goes live within 3 days of confirmation, and your 30 days
start that day.</li>
</ol>
{sponsor_payment_block}
<h2>Founding sponsors</h2>
<div data-sponsor-archive><p>No founding sponsor yet — the slots above are
open. Current and past founding sponsors will be listed here with their
periods.</p></div>
<p>Not a business? <a href="/#support">Donate any amount</a> instead and
join the donors wall.</p>"""

sponsor_body_es = f"""<h1>Patrocinar FreeQuota</h1>
<p class="sub">Patrocinio fundador para empresas: <strong>29 USDT por
30 días</strong>, 3 espacios en rotación, garantía de 50 clics.</p>
<p><strong>Patrocinar no es donar.</strong> Las donaciones son para
cualquiera, en cualquier cantidad, con muro público de donantes opcional:
<a href="/#support">donar</a>. El patrocinio es apoyo de empresa con
tarjeta etiquetada y los beneficios siguientes.</p>
<p>FreeQuota es un directorio verificado de {len(services)} servicios de
IA y para desarrolladores ({free_count} con nivel gratuito real; datos
verificados por última vez el {latest_verified}), comprobados en las
páginas oficiales y vigilados a diario por un bot cuando esas páginas se
pueden descargar. Los datos son abiertos en
<a href="{GITHUB}">GitHub</a> (MIT).</p>
<p><strong>Estado actual: <span data-sponsor-status>comprobando
espacios…</span></strong> Los patrocinadores fundadores actuales y
pasados aparecen en el archivo de abajo.</p>
<h2>Paquetes de patrocinio (niveles)</h2>
<p>Cuatro niveles, todos etiquetados, ninguno es un producto de
clasificación. <strong>Ningún paquete incluye posición
destacada</strong> (sin insignia «destacado» ni puesto dentro de
ninguna lista de servicios), <strong>clasificación</strong> (orden,
puntuación ni ningún «n.º 1») ni <strong>afiliación</strong> (sin
enlaces de afiliación, comisiones ni colocación CPA). Todo enlace
pagado va etiquetado y lleva
<code>rel="sponsored nofollow noopener"</code>.</p>
<ul>
<li><strong>Supporter (apoyo) — cualquier cantidad (donación).</strong>
Para cualquiera: dona cualquier cantidad en USDT, nombre opcional en
el muro público de donantes. Sin tarjeta, sin espacio, sin colocación
de ningún tipo.</li>
<li><strong>Fundador — 29 USDT / 30 días.</strong> Uno de solo
<strong>3 espacios fundadores en rotación</strong>, tarjeta claramente
etiquetada «Patrocinado» fuera de toda lista de servicios,
<strong>garantía de 50 clics</strong> (menos de 50 clics contados en
los primeros 30 días extiende gratis el mismo espacio otros 30),
precio fundador bloqueado 6 meses y entrada permanente en el archivo
de fundadores. Condiciones completas abajo.</li>
<li><strong>Categoría — 19 USDT / 30 días.</strong> Una tarjeta
etiquetada «Patrocinado» en una sola página de
<a href="/es/best/">categoría /best/</a>, fuera de la lista de
servicios; un espacio por categoría y disponibilidad dicha antes de
pagar.</li>
<li><strong>Escalones — piezas pequeñas únicas.</strong> Fast-track
de una solicitud nueva de inclusión <strong>9 USDT</strong> (SLA de
48 horas, reembolso si se rechaza o se incumple el plazo); mención
relaunch tras un cambio verificado <strong>15 USDT</strong>; bloque
de cupón/oferta verificada <strong>19 USDT / 90 días</strong>.
Detalles y reglas de reembolso en «Más escalones», abajo.</li>
</ul>
<h2>Qué recibes</h2>
<ul>
<li><strong>Bonus fundador:</strong> los 3 primeros patrocinadores fundadores reciben 30 días pagados + 30 días de bonus en el mismo espacio rotativo (60 días en total por 29 USDT), precio fundador bloqueado 6 meses. El bonus nunca compra clasificación, orden ni veredicto. La garantía de 50 clics de abajo es aparte del bonus: si salta, añade otros 30 días gratis, hasta 90 días en total.</li>
<li><strong>Uno de 3 espacios fundadores en rotación.</strong> Hasta tres
patrocinadores comparten la rotación; se muestra una tarjeta etiquetada
por visita, elegida al azar entre los patrocinadores activos. Ningún
espacio es exclusivo.</li>
<li>Una <strong>tarjeta claramente etiquetada «Patrocinado»</strong>
(logo, nombre hasta 40 caracteres, frase factual hasta 90 caracteres, un
enlace) en la <a href="/">portada</a>, la <a href="/es/">portada en
español</a> y las seis páginas de categoría en <a href="/best/">/best/</a>
y <a href="/es/best/free-llm-apis/">/es/best/</a>. La tarjeta va fuera de
las listas de servicios y su enlace lleva
<code>rel="sponsored nofollow noopener"</code>: no se vende valor SEO.</li>
<li><strong>Garantía de 50 clics:</strong> si tu tarjeta recibe menos de
50 clics contados en tus primeros 30 días, los siguientes 30 días en el
mismo espacio son gratis, automáticamente, además de los 30 días de
bonus (hasta 90 días en total por el precio fundador de 29 USDT). Los
clics se cuentan de forma agregada, sin duplicar por visitante y día
UTC; no se comparte ningún dato personal.</li>
<li>Tu <strong>logo y enlace en esta página de patrocinadores</strong> y
en el <a href="{GITHUB}">README de GitHub</a> durante el mismo periodo,
más una <strong>entrada permanente en el archivo de fundadores</strong>.</li>
<li>Una <strong>mención en <a href="/changes/">cambios</a></strong> cuando
empiece tu periodo.</li>
<li>Al final del periodo, un <strong>informe agregado de vistas, clics y
visitas</strong> de las páginas que llevaron tu tarjeta, de la analítica
propia de FreeQuota (ver <a href="/es/privacy/">privacidad</a>). No se
recogen datos de usuarios para patrocinadores ni se comparten con ellos.</li>
<li><strong>Precio fundador bloqueado 6 meses:</strong> los tres primeros
patrocinadores pueden renovar periodos consecutivos de 30 días a los
mismos 29 USDT hasta seis meses desde su inicio.</li>
</ul>
<h2>Qué nunca compra el patrocinio</h2>
<ul>
<li><strong>El pago nunca afecta la clasificación</strong>, la inclusión,
los límites registrados ni la verificación. La clasificación sigue solo la
metodología.</li>
<li>Sin vista previa, retraso ni veto sobre cambios de datos: si el nivel
gratuito de un patrocinador se recorta, se publica igual y a la misma
velocidad que el de cualquiera.</li>
<li>Tu frase debe ser factual y comprobable en tu página oficial; el
texto se aprueba antes del pago.</li>
</ul>
<h2>Condiciones</h2>
<ul>
<li>Precio: <strong>29 USDT por 30 días naturales</strong>, en USDT en BNB
Smart Chain (BEP-20) únicamente, a la dirección de abajo.</li>
<li>Tus 30 días empiezan el día en que la tarjeta sale en vivo, dentro de
los 3 días tras confirmarse el pago en cadena y aprobarse el texto.</li>
<li><strong>Garantía de clics:</strong> menos de 50 clics contados en los
primeros 30 días extiende gratis el mismo espacio otros 30 días,
automáticamente, y queda registrado.</li>
<li><strong>Si la tarjeta no se muestra, no pagas por ella.</strong>
Rechazo, cancelación antes de salir o tarjeta no en vivo en 7 días desde
pago confirmado y texto aprobado: reembolso completo de los 29 USDT a la
dirección que los envió. Si la tarjeta cae por culpa nuestra, eliges
extensión día por día o reembolso prorrateado.</li>
<li>Excepción: si la tarjeta se retira porque tu texto era falso y no se
corrige en 48 horas desde el aviso, no hay reembolso del periodo
transcurrido.</li>
<li>Un patrocinio aceptado se reserva 48 horas mientras se envía el pago.</li>
</ul>
<h2>Inventario abierto (en vivo)</h2>
<p>Cada espacio, su estado y sus fechas son públicos: el mismo registro
que pinta la tarjeta. Sin inventario oculto ni escasez inventada.</p>
<div data-sponsor-inventory><p>Cargando inventario en vivo…</p></div>
<noscript><p>El inventario en vivo de espacios y categorías necesita JavaScript; las condiciones fundadoras de arriba (3 espacios en rotación, 29 USDT/30 días) y el paso de categoría de abajo siguen aplicando. Abre un issue en GitHub para comprobar la disponibilidad actual.</p></noscript>
<h2>Vista previa exacta del espacio</h2>
<p>Así ve el visitante la tarjeta (texto de ejemplo, etiquetada
Patrocinado, fuera de toda lista de servicios, en las portadas y las
seis páginas de categoría):</p>
<section class="sponsor-slot" aria-label="Ejemplo patrocinado">
<p class="sponsor-label">Patrocinado</p>
<a class="sponsor-card" href="/es/sponsor/" rel="sponsored nofollow noopener"><strong>Tu producto (ejemplo)</strong><span>Una frase factual, hasta 90 caracteres, comprobada en tu página oficial.</span></a>
<p class="sponsor-note">El pago nunca afecta la clasificación. <a href="/es/sponsor/">Patrocinar</a></p>
</section>
<h2>Media kit (fechado {latest_verified})</h2>
<ul>
<li><strong>Qué es:</strong> directorio verificado de {len(services)}
servicios de IA/desarrollo, {free_count} con nivel gratuito real, cada
dato con fecha y fuente; datos abiertos (CC BY 4.0, atribución obligatoria; código MIT; archivado en Zenodo, DOI 10.5281/zenodo.25769525), API JSON y MCP
para agentes, EN + ES.</li>
<li><strong>Audiencia, con honestidad:</strong> el tráfico aún es
pequeño y crece; no publicamos alcance inventado. Los contadores
agregados en vivo son públicos en la
<a href="{WORKER}/api/stats">API de estadísticas</a> y la
<a href="/statistics/">página de estadísticas</a>: míralos antes de pagar.</li>
<li><strong>Superficies:</strong> una tarjeta etiquetada en rotación en
las portadas EN/ES y las seis páginas /best/, logo+enlace aquí y en el
README de GitHub, archivo permanente, mención en cambios e informe
agregado al final del periodo.</li>
<li><strong>Medición:</strong> vistas/clics agregados propios, clics
deduplicados por visitante y día UTC; nunca datos personales.</li>
</ul>
<h2>Escalera de precios (disparadores escritos)</h2>
<ul>
<li><strong>Fundador — 29 USDT / 30 días:</strong> los 3 primeros
patrocinadores, precio bloqueado 6 meses de renovaciones seguidas,
garantía de 50 clics.</li>
<li><strong>Regular — 49 USDT / 30 días:</strong> empieza cuando los 3
espacios fundadores se hayan ocupado <em>o</em> la web supere 5.000
visitas en un mes natural, lo primero que ocurra. Los fundadores
mantienen su precio bloqueado; el disparador y la fecha se anuncian en
esta página antes de cobrar el precio nuevo a nadie.</li>
<li>Los escalones menores de abajo (fast-track, patrocinador de
categoría, relaunch, cupón verificado) tienen sus precios y reglas de
reembolso escritos. Si algún día se añade un nivel, se escribe aquí
primero, antes de venderse.</li>
</ul>
<h2>Qué nunca vendemos</h2>
<ul>
<li>Clasificación, posición, puntuación, posición destacada ni ningún
«n.º 1»: en listas, buscador, alternativas, comparador o la API/MCP.
Tampoco enlaces de afiliación ni comisiones.</li>
<li>Inclusión, exclusión, ni verificación más rápida o lenta de ningún
servicio; actualizar datos básicos nunca se cobra a la empresa listada.</li>
<li>Vista previa, retraso o veto sobre un cambio verificado: el recorte
del propio patrocinador se publica a la misma velocidad que el de cualquiera.</li>
<li>Valor de enlace: todo enlace de patrocinador es
<code>rel="sponsored nofollow noopener"</code>; sin dofollow, sin
presión de insignia, sin saltar colas con insignia.</li>
<li>Insignias «verificado» sin verificar, reseñas, votos que decidan
publicación, datos de lectores ni publicidad sin etiquetar. Las pruebas
nunca se etiquetan como nivel gratuito, se pague o no.</li>
</ul>
<h2>Más escalones (ninguno compra clasificación)</h2>
<ul>
<li><strong>Fast-track — 9 USDT único, SLA 48 horas, reembolso si se
rechaza.</strong> Revisión acelerada de una <em>solicitud nueva de
inclusión</em> con exactamente los mismos criterios que la cola
gratuita. Si se rechaza, o se incumple el plazo de decisión de 48
horas, se reembolsan los 9 USDT completos a la dirección que envió.
Nunca compra inclusión ni posición, y no aplica a actualizaciones o
correcciones de servicios ya listados: esas son siempre gratis y nunca
se retrasan porque otro pagó.</li>
<li><strong>Patrocinador de categoría — 19 USDT / 30 días.</strong> Una
tarjeta etiquetada «Patrocinado» por <a href="/es/best/">categoría
/best/</a> (seis categorías), fuera de la lista de servicios, enlace
<code>rel="sponsored nofollow noopener"</code>. Un espacio por
categoría; la disponibilidad se dice antes de pagar y el orden de la
lista nunca cambia.</li>
<li><strong>Relaunch — 15 USDT único.</strong> Tras un cambio verificado
y publicado de tu nivel gratuito (dentro de 30 días desde la
verificación), mención etiquetada en el <a href="/es/changes/">feed de
cambios</a> y el boletín semanal. Cambios pendientes o sin verificar no
cuentan; el cambio se publica a la misma velocidad compres o no.</li>
<li><strong>Cupón/oferta verificada — 19 USDT / 90 días.</strong> Bloque
«Oferta» etiquetado en tu ficha con el código, su caducidad y la fecha
en que lo comprobamos en tu página oficial. Ofertas caducadas o falsas
se retiran; las pruebas se etiquetan como pruebas, nunca como nivel
gratuito.</li>
<li><strong>Sin afiliación.</strong> Ningún paquete de arriba incluye
enlaces de afiliación, comisiones ni colocación CPA, y la posición
destacada y la clasificación no se venden en ningún nivel. Todo enlace
pagado va etiquetado junto a él y lleva
<code>rel="sponsored nofollow noopener"</code>; el pago nunca cambia
orden, límites ni veredicto.</li>
</ul>
<p>Misma ruta que el patrocinio: abre primero un issue en GitHub, espera
la aceptación y luego paga en USDT en BNB Smart Chain (BEP-20). No
pagues antes de la aceptación.</p>
<h2>Cómo patrocinar</h2>
<ol>
<li>Abre un issue en <a href="{GITHUB}/issues/new?title=Sponsorship">GitHub</a> con nombre, frase,
enlace y logo. No pagues todavía.</li>
<li>Espera la aceptación del patrocinio y del texto en ese issue.</li>
<li>Envía la cantidad exacta indicada en tu aceptación (fundador 29 USDT, regular 49 USDT, categoría 19 USDT; pasos pequeños según la lista) en USDT en BNB Smart Chain (BEP-20) a la dirección de abajo y publica el hash de la transacción en el issue.</li>
<li>La tarjeta sale en vivo en 3 días desde la confirmación y tus 30 días
empiezan ese día.</li>
</ol>
{sponsor_payment_block_es}
<h2>Patrocinadores fundadores</h2>
<div data-sponsor-archive><p>Todavía no hay patrocinador fundador: los
espacios están abiertos. Aquí aparecerán los actuales y pasados con sus
periodos.</p></div>
<p>¿No eres una empresa? <a href="/#support">Dona cualquier cantidad</a> y
únete al muro de donantes.</p>"""

privacy_body = """<h1>Privacy</h1>
<p class="sub">First-party analytics only. No fingerprinting, no
cross-site tracking, no data sale or sharing.</p>
<h2>What is counted</h2>
<ul>
<li><strong>Aggregate counters</strong> per UTC day: pageviews by path
(for everyone except DNT/opt-out); the dimensions that follow are
counted only with consent: page type, referrer <em>host only</em> (never the full referring URL),
primary browser language, coarse viewport bucket (mobile/tablet/desktop),
country (coarse, from the network edge), searches and zero-result
searches (normalized text, email/phone-like queries rejected), filter and
feature use, outbound-link hosts, dataset/badge/GitHub clicks, donation
and sponsor funnel steps, sponsor card views/clicks, and error types
(never error messages or stack traces).</li>
<li><strong>Daily unique visitors for everyone</strong> (except Do Not
Track / opt-out): your IP is hashed with a salt that rotates daily, so
the hash cannot link you across days, and only the hash is stored
(deleted after 40 days). This counts how many distinct visitors come
each day, consent or not; it cannot tell new from returning.</li>
<li><strong>New vs returning visitors, and sessions</strong>, only if
you accept analytics: a first-party random cookie ID
(<code>fq_id</code>, 13 months maximum) and a per-tab session ID. The raw
IDs are never stored on the server — only salted hashes — and are used
solely to count uniques today/7/30 days, new vs returning, sessions,
pages per session and return rate.</li>
<li><strong>IP addresses are never stored raw.</strong> They are processed
transiently and only as a salted hash whose salt rotates daily, for the
daily unique count above, rate limiting and sponsor-click
deduplication.</li>
</ul>
<h2>Consent, DNT and opt-out</h2>
<p>The analytics cookie is set only after you accept the notice; before
any choice, only a bare pageview (path only) is counted for the daily
IP-hash unique above. If your browser sends Do Not Track, or you
decline or opt out, no cookie ID is set and no analytics events —
including the IP-hash unique — are recorded for you. Sponsor card clicks
still count anonymously (daily aggregate with a deduplication hash) so
the sponsor click guarantee can be honoured. You can opt out at any time:
<button type="button" class="btn btn-secondary" data-analytics-optout>Turn
off analytics in this browser</button>
<span data-analytics-status role="status"></span></p>
<h2>Retention</h2>
<p>Analytics data is kept for a <strong>maximum of 13 months</strong>
(395 days) and then deleted automatically. Search text is kept for a
maximum of 180 days. Sponsor-click deduplication hashes are deleted
after 40 days. The consent choice cookie (<code>fq_consent</code>) lasts
13 months so we do not ask again on every visit.</p>
<h2>What never happens</h2>
<ul>
<li>No fingerprinting, no cross-site tracking, no advertising profiles.</li>
<li>No sale or sharing of analytics data with third parties; sponsors
receive only aggregate views/clicks/pageviews for their own card.</li>
<li>No accounts, names or emails are collected by analytics. Donor names
are separate: only what a donor chooses to publish on the donors wall.</li>
<li><strong>Follow alerts are separate and consent-only:</strong> if you
follow a service, your email or webhook address is stored only to send
verified-change alerts for that service, only after double opt-in
(confirmation link or webhook verification ping). Every alert has a
one-click unsubscribe that deletes the address immediately. It is never
used for marketing, never sold or shared, and pending unconfirmed
follows send nothing.</li>
<li><strong>Weekly newsletter is separate and consent-only:</strong> your
email is stored only with your consent, nothing is sent before the
double-opt-in confirmation click, unconfirmed requests are deleted
within 30 days, and the one-click unsubscribe in every issue deletes
your address immediately. No tracking pixels, no ads, never sold or
shared. Optional category choices are stored with the subscription.</li>
<li><strong>Claiming a listing:</strong> the contact email is used only
for claim contact and reconfirmation mail. The claimed domain and
verification method are public (that is what the owner-claimed badge
asserts); your contact email is not published. Correction suggestions
from owners are reviewed by a human against the official source before
anything changes.</li>
</ul>
<p>Questions or corrections: open an issue on
<a href="https://github.com/Alain314159/freequota">GitHub</a>.</p>"""

privacy_body_es = """<h1>Privacidad</h1>
<p class="sub">Solo analítica propia. Sin huella digital, sin rastreo
entre sitios, sin venta ni cesión de datos.</p>
<h2>Qué se cuenta</h2>
<ul>
<li><strong>Contadores agregados</strong> por día UTC: visitas por ruta
(para todos salvo DNT/exclusión); las dimensiones siguientes solo se
cuentan con consentimiento: tipo de página, <em>solo el dominio</em> de procedencia (nunca la URL
completa), idioma principal del navegador, tamaño de pantalla grueso
(móvil/tableta/escritorio), país (grueso, desde el borde de red),
búsquedas y búsquedas sin resultados (texto normalizado, se rechaza lo
que parezca correo/teléfono), uso de filtros y funciones, dominios de
enlaces salientes, clics a datos/insignia/GitHub, pasos del embudo de
donación y patrocinio, vistas/clics de tarjetas de patrocinador y tipos
de error (nunca mensajes ni trazas).</li>
<li><strong>Visitantes únicos diarios para todos</strong> (salvo Do Not
Track / exclusión): tu IP se convierte en hash con una sal que rota a
diario, así el hash no puede enlazarte entre días, y solo se guarda el
hash (se borra a los 40 días). Esto cuenta cuántos visitantes distintos
vienen cada día, aceptes o no; no distingue nuevos de los que vuelven.</li>
<li><strong>Nuevos frente a los que vuelven, y sesiones</strong>, solo si
aceptas la analítica: una cookie propia con ID aleatorio
(<code>fq_id</code>, máximo 13 meses) y un ID de sesión por pestaña. Los
ID en claro nunca se guardan en el servidor, solo hashes con sal, y se
usan únicamente para contar únicos hoy/7/30 días, nuevos frente a los que
vuelven, sesiones, páginas por sesión y tasa de retorno.</li>
<li><strong>Las IP nunca se guardan en claro.</strong> Se procesan de
forma transitoria y solo como hash con sal que rota a diario, para el
conteo diario de únicos de arriba, límites de ritmo y deduplicación de
clics de patrocinador.</li>
</ul>
<h2>Consentimiento, DNT y exclusión</h2>
<p>La cookie de analítica solo se crea si aceptas el aviso; antes de
cualquier elección solo se cuenta una visita pelada (solo la ruta) para
el único diario por hash de IP de arriba. Si tu navegador envía Do Not
Track, o rechazas o te excluyes, no se crea ID ni se registran eventos
de analítica tuyos, incluido el único por hash de IP. Los clics en tarjetas de
patrocinador siguen contando de forma anónima (agregado diario con hash
de deduplicación) para cumplir la garantía de clics. Puedes excluirte en
cualquier momento:
<button type="button" class="btn btn-secondary" data-analytics-optout>Desactivar
la analítica en este navegador</button>
<span data-analytics-status role="status"></span></p>
<h2>Retención</h2>
<p>Los datos de analítica se guardan un <strong>máximo de 13 meses</strong>
(395 días) y luego se borran automáticamente. El texto de búsqueda, un
máximo de 180 días. Los hashes de deduplicación de clics se borran a los
40 días. La cookie de elección (<code>fq_consent</code>) dura 13 meses
para no preguntar en cada visita.</p>
<h2>Qué nunca ocurre</h2>
<ul>
<li>Sin huella digital, sin rastreo entre sitios, sin perfiles
publicitarios.</li>
<li>Sin venta ni cesión de datos de analítica a terceros; los
patrocinadores reciben solo vistas/clics/visitas agregados de su tarjeta.</li>
<li>La analítica no recoge cuentas, nombres ni correos. Los nombres de
donantes son aparte: solo lo que cada donante elige publicar en el muro.</li>
<li><strong>Las alertas de seguimiento son aparte y solo con
consentimiento:</strong> si sigues un servicio, tu correo o webhook se
guarda solo para enviar alertas de cambios verificados de ese servicio,
solo tras doble confirmación (enlace de confirmación o ping de
verificación al webhook). Cada alerta lleva baja de un clic que borra
la dirección al instante. Nunca se usa para marketing, nunca se vende
ni se comparte, y un seguimiento sin confirmar no envía nada.</li>
<li><strong>El boletín semanal es aparte y solo con consentimiento:</strong>
tu correo se guarda solo con tu consentimiento, no se envía nada antes
del clic de doble confirmación, las solicitudes sin confirmar se borran
en 30 días y la baja de un clic de cada número borra tu dirección al
instante. Sin píxeles de rastreo, sin anuncios, nunca se vende ni se
comparte. Las categorías opcionales se guardan con la suscripción.</li>
<li><strong>Reclamar una ficha:</strong> el correo de contacto se usa
solo para contacto de la reclamación y correo de reconfirmación. El
dominio reclamado y el método de verificación son públicos (eso es lo
que afirma la insignia «owner-claimed»); tu correo de contacto no se
publica. Las sugerencias de corrección del propietario las revisa una
persona contra la fuente oficial antes de que cambie nada.</li>
</ul>
<p>Dudas o correcciones: abre un issue en
<a href="https://github.com/Alain314159/freequota">GitHub</a>.</p>"""

# Dataset JSON-LD lives on /about/: the home page and /data/ are
# hand-maintained (generator must not touch them), so this is the
# generator-controlled page that can carry it for Dataset Search.
# No ratings/offers — none exist.
dataset_ld = {
    "@context": "https://schema.org",
    "@type": "Dataset",
    "name": "FreeQuota: verified free tiers of AI APIs and developer services",
    "description": (
        f"Free-tier limits, card requirements, expiry, free/paid models "
        f"and benchmarks for {len(services)} AI APIs and developer "
        f"services ({free_count} with a real free tier), each verified "
        "against the official pricing page with source URL and "
        "verification date on every record."
    ),
    "url": BASE + "/data/",
    "identifier": "https://doi.org/" + ZENODO_CONCEPT_DOI,
    "sameAs": ["https://doi.org/" + ZENODO_CONCEPT_DOI, HF_DATASET],
    "license": "https://creativecommons.org/licenses/by/4.0/",
    "isAccessibleForFree": True,
    "creator": {"@type": "Organization", "name": "FreeQuota",
                "url": BASE + "/"},
    "keywords": ["free tier", "AI APIs", "developer services",
                 "SaaS pricing", "no credit card"],
    **({"dateModified": latest_verified} if latest_verified else {}),
    "distribution": [
        {"@type": "DataDownload", "encodingFormat": "application/json",
         "contentUrl": BASE + "/data/services.json"},
        {"@type": "DataDownload", "encodingFormat": "text/csv",
         "contentUrl": BASE + "/data/services.csv"},
    ],
}


WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev"
developers_body = f"""<h1>For agents &amp; developers</h1>
<p class="sub">Query verified free tiers without scraping: a read-only JSON
API and a remote MCP server. No auth, no account. Every record carries
<code>verified_at</code> and the official <code>source_url</code>;
<code>card_required: null</code> means the official page is silent — never
guess. Dataset compilation CC BY 4.0, attribution required (FreeQuota by zorvanx); code MIT.</p>
<h2>JSON API (v1)</h2>
<ul>
<li><code>GET {WORKER}/api/v1</code> — index + stats</li>
<li><code>GET {WORKER}/api/v1/services?q=llm&amp;category=llm-api&amp;card=false&amp;free=true&amp;limit=20&amp;offset=0</code></li>
<li><code>GET {WORKER}/api/v1/services/&lt;slug&gt;</code> — one service</li>
<li><code>GET {WORKER}/api/v1/categories</code> · <code>/api/v1/changes?limit=20&amp;since=2026-12-01</code> · <code>/api/v1/stats</code></li>
<li><code>GET {WORKER}/api/v1/openapi.json</code> — OpenAPI 3.1</li>
</ul>
<p><code>free=true</code> means a real free tier (recurring and open;
finite/trial/closed excluded) and <code>free=false</code> means no free
tier recorded (<code>has_free_tier=false</code>). The two are deliberately
not complements: finite quotas and winding-down offers match neither.
Use <code>offer_type=recurring_free|finite_free|trial_credit|one_time_package|paid_only|unknown</code>
to reach every class; <code>/stats</code> carries the exact partition
(<code>free_partition</code>) that sums to the total.</p>
<p>REST <code>limit</code> defaults to 20 and is clamped to 1–100 (response <code>limit</code> is effective; <code>limit_clamped</code> flags coercion); <code>offset</code> defaults to 0. MCP tools differ: <code>limit</code> defaults to 20, must be 1–100, and an out-of-range limit/offset is rejected with JSON-RPC error -32602, never clamped. Soft limit 120 requests/minute per client; responses cache 1 hour —
please cache too. <code>card=false|true|unknown</code> filters the three
card states (<code>unknown</code> = official page silent, <code>card_required: null</code>,
also exposed as <code>card_status</code>); MCP <code>buscar_servicios</code>
takes <code>card_status: required|not_required|unknown</code>. Example:</p>
<pre>curl "{WORKER}/api/v1/services?q=image&amp;card=false&amp;free=true&amp;limit=5"</pre>
<p>Python note: Cloudflare may answer 403 to the default
<code>Python-urllib</code> user agent. Send your own
<code>User-Agent</code> header (e.g. <code>my-app/1.0</code>) with
<code>urllib.request.Request(url, headers={{"User-Agent": "my-app/1.0"}})</code>.</p>
<h2>MCP server (remote, Streamable HTTP)</h2>
<p>Endpoint <code>{WORKER}/mcp</code> — stateless JSON-RPC, no auth.
Tools: <code>buscar_servicios</code>, <code>obtener_servicio</code>,
<code>listar_categorias</code>, <code>cambios_recientes</code>,
<code>historial_servicio</code>, <code>estadisticas</code> (all read-only).
<code>historial_servicio</code> takes a service <code>slug</code> and returns
its verified change history with evidence, archive and conflicts.</p>
<pre>{{"mcpServers": {{"freequota": {{"url": "{WORKER}/mcp"}}}}}}</pre>
<pre>curl -X POST {WORKER}/mcp -H "Content-Type: application/json" -d @mcp.json</pre>
<h2>For LLM crawlers</h2>
<ul><li><a href="/llms.txt">/llms.txt</a> — curated index</li>
<li><a href="/llms-full.txt">/llms-full.txt</a> — every service, one line each</li>
<li><a href="/data/services.json">services.json</a> · <a href="/data/services.csv">services.csv</a> · <a href="/data/schema.md">schema</a></li></ul>
<p>Usage is counted only in aggregate (endpoint/tool per day); no raw IP
is stored. See <a href="/privacy/">privacy</a>.</p>"""

developers_body_es = f"""<h1>Para agentes y desarrolladores</h1>
<p class="sub">Consulta niveles gratuitos verificados sin raspar la web:
API JSON de solo lectura y servidor MCP remoto. Sin auth ni cuenta. Cada
registro lleva <code>verified_at</code> y la <code>source_url</code>
oficial; <code>card_required: null</code> significa que la página oficial
no lo dice — nunca se adivina. Datos CC BY 4.0, atribución obligatoria; código MIT a
FreeQuota.</p>
<h2>API JSON (v1)</h2>
<ul>
<li><code>GET {WORKER}/api/v1</code> — índice y estadísticas</li>
<li><code>GET {WORKER}/api/v1/services?q=llm&amp;category=llm-api&amp;card=false&amp;free=true&amp;limit=20&amp;offset=0</code></li>
<li><code>GET {WORKER}/api/v1/services/&lt;slug&gt;</code> — un servicio</li>
<li><code>GET {WORKER}/api/v1/categories</code> · <code>/api/v1/changes?limit=20&amp;since=2026-12-01</code> · <code>/api/v1/stats</code></li>
<li><code>GET {WORKER}/api/v1/openapi.json</code> — OpenAPI 3.1</li>
</ul>
<p><code>free=true</code> significa nivel gratuito real (recurrente y
abierto; finitos/pruebas/cerrados fuera) y <code>free=false</code>
significa sin nivel gratuito registrado
(<code>has_free_tier=false</code>). No son complementarios a propósito:
las cuotas finitas y las ofertas en cierre no coinciden con ninguno.
Usa <code>offer_type=recurring_free|finite_free|trial_credit|one_time_package|paid_only|unknown</code>
para llegar a cada clase; <code>/stats</code> trae la partición exacta
(<code>free_partition</code>) que suma el total.</p>
<p>En REST, <code>limit</code> por defecto es 20 y se limita a 1–100 (el <code>limit</code> de la respuesta es el efectivo y <code>limit_clamped</code> marca el ajuste); <code>offset</code> por defecto es 0. En MCP es distinto: <code>limit</code> por defecto es 20, debe estar entre 1 y 100, y un limit/offset fuera de rango se rechaza con error JSON-RPC -32602, nunca se ajusta. Límite suave de 120 peticiones/minuto por cliente; las respuestas se
cachean 1 hora, cachea tú también. <code>card=false|true|unknown</code>
filtra los tres estados de tarjeta (<code>unknown</code> = la página oficial
no lo dice, <code>card_required: null</code>, también como
<code>card_status</code>); el MCP <code>buscar_servicios</code> acepta
<code>card_status: required|not_required|unknown</code>. Ejemplo:</p>
<pre>curl "{WORKER}/api/v1/services?q=image&amp;card=false&amp;free=true&amp;limit=5"</pre>
<p>Nota Python: Cloudflare puede responder 403 al agente por defecto
<code>Python-urllib</code>. Envía tu propia cabecera
<code>User-Agent</code> (p. ej. <code>mi-app/1.0</code>) con
<code>urllib.request.Request(url, headers={{"User-Agent": "mi-app/1.0"}})</code>.</p>
<h2>Servidor MCP (remoto, Streamable HTTP)</h2>
<p>Endpoint <code>{WORKER}/mcp</code> — JSON-RPC sin estado, sin auth.
Herramientas de solo lectura: <code>buscar_servicios</code>,
<code>obtener_servicio</code>, <code>listar_categorias</code>,
<code>cambios_recientes</code>, <code>historial_servicio</code>,
<code>estadisticas</code>. <code>historial_servicio</code> recibe el
<code>slug</code> de un servicio y devuelve su historial de cambios
verificados con evidencia, archivo y conflictos.</p>
<pre>{{"mcpServers": {{"freequota": {{"url": "{WORKER}/mcp"}}}}}}</pre>
<h2>Para rastreadores LLM</h2>
<ul><li><a href="/llms.txt">/llms.txt</a> — índice curado</li>
<li><a href="/llms-full.txt">/llms-full.txt</a> — todos los servicios, una línea cada uno</li>
<li><a href="/data/services.json">services.json</a> · <a href="/data/services.csv">services.csv</a></li></ul>
<p>El uso se cuenta solo agregado (endpoint/herramienta por día); nunca se
guarda la IP cruda. Ver <a href="/es/privacy/">privacidad</a>.</p>"""

for slug, title, desc, body in [
    ("methodology", "Methodology",
     "How FreeQuota verifies free tiers against official pages, what the daily bot flags, and how ranking works.",
     methodology_body),
    ("about", "About",
     f"FreeQuota tracks {len(services)} services, {free_count} with a real free tier, verified against official pages.",
     about_body),
    ("sponsor", "Sponsor",
     "Founding sponsorship of FreeQuota: 3 rotating labelled slots, 29 USDT for 30 days, 50-click guarantee. Payment never affects ranking; full refund if the card is not displayed.",
     sponsor_body),
    ("privacy", "Privacy",
     "FreeQuota privacy: first-party analytics with consent, hashed cookie ID, IP never stored raw, retention max 13 months, DNT/opt-out, no fingerprinting or cross-site tracking.",
     privacy_body),
]:
    written += write_if_changed(
        SITE / slug / "index.html",
        page(title, desc, body, f"/{slug}/",
             json_ld=dataset_ld if slug == "about" else None,
             alternates=(("en", f"/{slug}/"), ("es", f"/es/{slug}/"))),
    )
written += write_if_changed(
    SITE / "es" / "sponsor" / "index.html",
    page("Patrocinar", "Patrocinio fundador de FreeQuota: 3 espacios en rotación, 29 USDT por 30 días, garantía de 50 clics. El pago nunca afecta la clasificación.",
         sponsor_body_es, "/es/sponsor/", lang="es",
         alternates=(("en", "/sponsor/"), ("es", "/es/sponsor/"))),
)
donate_body_es = """<h1>Apoyar FreeQuota</h1>
<p class="sub">Las donaciones son voluntarias, en cualquier cantidad, y
nunca afectan la clasificación ni la verificación. FreeQuota es código
abierto y gratuito; tu aporte ayuda a mantener los datos verificados y
las comprobaciones diarias.</p>
<ol>
<li>Elige una cantidad en USDT. Con nombre público en el muro de
donantes, pide primero tu cantidad exacta en la página principal: los
decimales te identifican y vale 72 horas. Anónimo: envía cualquier
cantidad directamente.</li>
<li>Envía <strong>USDT solo por BNB Smart Chain (BEP-20)</strong> a:
<code>0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372</code></li>
<li>USDT por Tron/Ethereum u otro activo se perderá y no se podrá
recuperar.</li>
</ol>
<p><a href="/?lang=es#support">Ir al bloque de donación (cantidad exacta y muro de donantes)</a></p>
<p>¿Empresa? El patrocinio es aparte: <a href="/es/sponsor/">patrocinar
FreeQuota</a>; el pago nunca afecta la clasificación.</p>
"""
written += write_if_changed(
    SITE / "es" / "apoyar" / "index.html",
    page("Apoyar", "Donar USDT (BEP-20) a FreeQuota: voluntario, nunca afecta la clasificación.",
         donate_body_es, "/es/apoyar/", lang="es",
         alternates=(("es", "/es/apoyar/"),)),  # EN twin is /#support (anchor, not a page): no en hreflang
)
written += write_if_changed(
    SITE / "es" / "privacy" / "index.html",
    page("Privacidad", "Privacidad de FreeQuota: analítica propia con consentimiento, ID de cookie con hash, IP nunca en claro, retención máxima 13 meses, DNT/exclusión, sin huella digital.",
         privacy_body_es, "/es/privacy/", lang="es",
         alternates=(("en", "/privacy/"), ("es", "/es/privacy/"))),
)

written += write_if_changed(
    SITE / "developers" / "index.html",
    page("For agents & developers",
         "FreeQuota JSON API and remote MCP server: verified free tiers with verified_at and official source per record, no auth.",
         developers_body, "/developers/",
         alternates=(("en", "/developers/"), ("es", "/es/developers/"))),
)
written += write_if_changed(
    SITE / "es" / "developers" / "index.html",
    page("Para agentes y desarrolladores",
         "API JSON y servidor MCP remoto de FreeQuota: niveles gratuitos verificados con fecha y fuente oficial por registro, sin auth.",
         developers_body_es, "/es/developers/", lang="es",
         alternates=(("en", "/developers/"), ("es", "/es/developers/"))),
)

written += write_if_changed(
    SITE / "es" / "methodology" / "index.html",
    page("Metodología",
         "Cómo verifica FreeQuota los niveles gratuitos en las páginas "
         "oficiales, qué marca el bot diario y cómo funciona la "
         "clasificación.",
         methodology_body_es, "/es/methodology/", lang="es",
         alternates=(("en", "/methodology/"), ("es", "/es/methodology/"))),
)
written += write_if_changed(
    SITE / "es" / "about" / "index.html",
    page("Acerca de",
         f"FreeQuota sigue {len(services)} servicios, {free_count} con "
         "nivel gratuito real, verificados en las páginas oficiales.",
         about_body_es, "/es/about/", lang="es",
         alternates=(("en", "/about/"), ("es", "/es/about/"))),
)

# Dataset + badge pages are generated (not hand-maintained) so counts and
# the verification date can never go stale. The dataset is archived on
# Zenodo (concept DOI 10.5281/zenodo.25769525, version DOI
# 10.5281/zenodo.25769526, creator zorvanx) and mirrored on Hugging Face
# (zorvanx/freequota-free-tiers); the Kaggle package in the repo is not
# claimed as uploaded.
_badge_example = by_id.get("google-gemini-api", {})
data_body = f"""<h1>FreeQuota dataset</h1>
<p class="sub">Every free tier we track, as data you can reuse:
{len(services)} services ({free_count} with a real free tier,
{_part_finite} with a finite free quota, {_part_winding} winding down
with a free tier, {_part_none} with no free tier), verified
against official pricing pages, latest verification {latest_verified},
checked for changes daily by a bot. Dataset compilation CC BY 4.0, attribution required; code MIT. Attribution
appreciated: link back to <a href="{BASE}/">freequota.pages.dev</a>.</p>
<h2>Downloads</h2>
<ul>
<li><a href="/data/services.json"><strong>services.json</strong></a> —
full dataset ({len(services)} services, all fields).</li>
<li><a href="/data/services.csv"><strong>services.csv</strong></a> —
flat table for spreadsheets and pandas.</li>
<li><a href="/data/services.parquet"><strong>services.parquet</strong></a> —
9-column subset in Parquet: id, name, category, has_free_tier (bool), card_required (bool/null), expires, access_type, verified_at, source_url (rest string/null) for pandas/pyarrow.</li>
<li><a href="/data/changes.json"><strong>changes.json</strong></a> —
confirmed free-tier changes and cuts.</li>
<li><a href="/data/schema.md"><strong>schema.md</strong></a> — column
definitions and fill rates.</li>
<li><a href="/data/manifest.json"><strong>manifest.json</strong></a> —
manifest: counts, generated_at, latest verification date and
SHA-256 of every served data/API file, so any copy can be checked for drift.</li>
</ul>
<p>Fields include the real free-tier limits, whether a card is
required, when it expires, free vs paid models, benchmarks, regions and
the official source URL for every claim. Empty means unknown — we never
guess. Source and history:
<a href="{GITHUB}">github.com/Alain314159/freequota</a>; cite it with
the <a href="{GITHUB}/blob/main/CITATION.cff">CITATION.cff</a> in the
repo.</p>
<h2>Mirrors</h2>
<ul>
<li><strong>GitHub</strong> (canonical): <a href="{GITHUB}">{GITHUB}</a></li>
<li><strong>This site</strong>: JSON/CSV above, regenerated from the
same source.</li>
<li><strong>Hugging Face</strong>:
<a href="{HF_DATASET}">huggingface.co/datasets/zorvanx/freequota-free-tiers</a>
(dataset card, CSV, JSON), synced from
<a href="{GITHUB}/tree/main/data/hf-kaggle">data/hf-kaggle</a> in the repo
by <code>scripts/export_dataset.py</code> (<code>--check</code> reports
drift without writing). The same folder is the Kaggle package; no Kaggle
upload is claimed.</li>
<li><strong>Zenodo</strong>: archived dataset by zorvanx, concept DOI
<a href="https://doi.org/{ZENODO_CONCEPT_DOI}">{ZENODO_CONCEPT_DOI}</a>
(always resolves to the latest version; this version:
<a href="https://doi.org/{ZENODO_VERSION_DOI}">{ZENODO_VERSION_DOI}</a>).
Cite the concept DOI unless you need the exact version.</li>
</ul>
<p>Spotted an error? <a href="{GITHUB}/issues/new">Open an issue</a> with
the official page that proves it. See also the
<a href="/developers/">JSON API and MCP server</a> and the
<a href="/badge/">verified badge</a>.</p>
{SUPPORT_LINE}"""
written += write_if_changed(
    SITE / "data" / "index.html",
    page("Dataset downloads",
         f"Download the FreeQuota dataset: {len(services)} AI and "
         "developer services with verified free-tier limits, card "
         "requirements, expiry, models and benchmarks. JSON and CSV, dataset CC BY 4.0.",
         data_body, "/data/", json_ld=dataset_ld,
         alternates=(("en", "/data/"), ("es", "/es/data/"))),
)

data_body_es = f"""<h1>Datos de FreeQuota</h1>
<p class="sub">Cada nivel gratuito que seguimos, como datos reutilizables:
{len(services)} servicios ({free_count} con nivel gratuito real,
{_part_finite} con cuota gratuita finita, {_part_winding} en cierre
con nivel gratuito, {_part_none} sin nivel gratuito), verificados en las páginas oficiales de precios, última
verificación el {latest_verified}, con comprobación diaria de cambios
por un bot. Dataset CC BY 4.0, atribución obligatoria; código MIT enlazando a
<a href="{BASE}/es/">freequota.pages.dev/es</a>. Los datos en sí están en
inglés, como se verifican.</p>
<h2>Descargas</h2>
<ul>
<li><a href="/data/services.json"><strong>services.json</strong></a> —
datos completos ({len(services)} servicios, todos los campos).</li>
<li><a href="/data/services.csv"><strong>services.csv</strong></a> —
tabla plana para hojas de cálculo y pandas.</li>
<li><a href="/data/services.parquet"><strong>services.parquet</strong></a> —
subconjunto de 9 columnas en Parquet: id, name, category, has_free_tier (bool), card_required (bool/null), expires, access_type, verified_at, source_url (resto string/null) para pandas/pyarrow.</li>
<li><a href="/data/changes.json"><strong>changes.json</strong></a> —
cambios y recortes confirmados.</li>
<li><a href="/data/schema.md"><strong>schema.md</strong></a> —
definición de columnas y tasas de relleno (en inglés).</li>
<li><a href="/data/manifest.json"><strong>manifest.json</strong></a> —
manifiesto: conteos, generated_at, fecha de última verificación y
SHA-256 de cada archivo de datos/API servido, para detectar copias desactualizadas.</li>
</ul>
<p>Los campos incluyen los límites reales, si pide tarjeta, cuándo
vence, modelos gratuitos y de pago, benchmarks, regiones y la URL
oficial de cada afirmación. Vacío significa desconocido: nunca se
adivina. Fuente e historial:
<a href="{GITHUB}">github.com/Alain314159/freequota</a>; cita con el
<a href="{GITHUB}/blob/main/CITATION.cff">CITATION.cff</a> del repo.</p>
<h2>Espejos</h2>
<ul>
<li><strong>GitHub</strong> (canónico): <a href="{GITHUB}">{GITHUB}</a></li>
<li><strong>Esta web</strong>: JSON/CSV de arriba, regenerados desde la
misma fuente.</li>
<li><strong>Hugging Face</strong>:
<a href="{HF_DATASET}">huggingface.co/datasets/zorvanx/freequota-free-tiers</a>
(tarjeta de datos, CSV, JSON), sincronizado desde
<a href="{GITHUB}/tree/main/data/hf-kaggle">data/hf-kaggle</a> por
<code>scripts/export_dataset.py</code> (<code>--check</code> avisa de
desajustes sin escribir). Esa misma carpeta es el paquete de Kaggle; no
se afirma ninguna subida a Kaggle.</li>
<li><strong>Zenodo</strong>: datos archivados por zorvanx, DOI de
concepto <a href="https://doi.org/{ZENODO_CONCEPT_DOI}">{ZENODO_CONCEPT_DOI}</a>
(siempre resuelve a la última versión; esta versión:
<a href="https://doi.org/{ZENODO_VERSION_DOI}">{ZENODO_VERSION_DOI}</a>).
Cita el DOI de concepto salvo que necesites la versión exacta.</li>
</ul>
<p>¿Un error? <a href="{GITHUB}/issues/new">Abre un issue</a> con la
página oficial que lo pruebe. Ver también la
<a href="/es/developers/">API JSON y el servidor MCP</a> y la
<a href="/es/badge/">insignia verificada</a>.</p>
{SUPPORT_LINE_ES}"""
written += write_if_changed(
    SITE / "es" / "data" / "index.html",
    page("Descarga de datos",
         f"Descarga los datos de FreeQuota: {len(services)} servicios de "
         "IA y para desarrolladores con límites gratuitos verificados, "
         "tarjeta, vencimiento, modelos y benchmarks. JSON y CSV, dataset CC BY 4.0.",
         data_body_es, "/es/data/", lang="es",
         alternates=(("en", "/data/"), ("es", "/es/data/"))),
)

badge_body = f"""<h1>“Free tier verified” badge</h1>
<p class="sub">Running a service with a genuine free tier? Show it, with
the date it was last verified. FreeQuota tracks {len(services)}
services ({free_count} with a real free tier), latest dataset
verification {latest_verified}. The badge links to your FreeQuota
listing, where the limits are checked against your official pricing
page.</p>
<h2>Live per-service badge (dated)</h2>
<p>The live badge shows <strong>your service's own
<code>verified_at</code> date</strong> from the dataset — the date its
free tier was last checked against your official page — and turns red
if the free tier disappears from the dataset. It updates automatically
when the dataset is re-verified; you never edit the embed. Replace
<code>google-gemini-api</code> with your service id (the slug in your
FreeQuota page URL, <code>/services/&lt;id&gt;/</code>). Example
(the date on it is whatever the dataset currently says):</p>
<p><img src="{WORKER}/badge/google-gemini-api.svg"
onerror="this.onerror=null;this.src='/badge-static/free-tier-unknown.svg'"
alt="free tier badge example"></p>
<p>If the live badge cannot load, the HTML snippet below falls back to a
grey "unknown" badge automatically — never to a green verified claim.
<strong>The live dated badge above is the recommended option:</strong>
it expires/turns red when the dataset changes. The
<a href="#static-badge">static badge</a> below never expires and carries
no date, so it can keep claiming "verified" after a free tier dies.</p>
<p>Markdown (live badge; Markdown has no error fallback, so if the
Worker is unreachable the image may show as broken — use the HTML
snippet below for the automatic grey-unknown fallback, or the static
snapshot further down):</p>
<pre><code>[![Free tier verified by FreeQuota]({WORKER}/badge/google-gemini-api.svg)]({BASE}/services/google-gemini-api/)</code></pre>
<p>HTML:</p>
<pre><code>&lt;a href="{BASE}/services/google-gemini-api/"&gt;&lt;img src="{WORKER}/badge/google-gemini-api.svg" onerror="this.onerror=null;this.src='{BASE}/badge-static/free-tier-unknown.svg'" alt="FreeQuota static badge snapshot, undated"&gt;&lt;/a&gt;</code></pre>
<p>Every service page also carries its own ready-to-copy embed snippet
with its id and date filled in. A badge is never sold and never affects
ranking or verification — it only reports what the dataset already
says, dated.</p>
<h2 id="static-badge">Static badge (snapshot, never expires)</h2>
<p>Undated and dependency-free, but it is a snapshot: it never expires
and will not turn red if the free tier disappears. Prefer the live
dated badge above; use this only if you re-check it yourself:</p>
<p><img src="/badge-static/free-tier-verified.svg"
alt="FreeQuota static badge snapshot (undated, may be stale)"></p>
<pre><code>[![FreeQuota static badge snapshot, undated]({BASE}/badge-static/free-tier-verified.svg)]({BASE}/)</code></pre>
<pre><code>&lt;a href="{BASE}/"&gt;&lt;img src="{BASE}/badge-static/free-tier-verified.svg" alt="FreeQuota static badge snapshot, undated"&gt;&lt;/a&gt;</code></pre>
<h2>Not listed yet?</h2>
<p>If your service is missing or its limits changed, open an issue or PR
on <a href="{GITHUB}">GitHub</a> — every entry needs an official page
proving the free tier. The full dataset is free to reuse (CC BY 4.0, attribution required; code MIT) from the
<a href="/data/">dataset page</a>.</p>
{SUPPORT_LINE}"""
written += write_if_changed(
    SITE / "badge" / "index.html",
    page("Free tier badge",
         "Embed a dated badge showing your service's free tier is "
         "verified by FreeQuota, with its last verification date, or a "
         "static badge.",
         badge_body, "/badge/",
         alternates=(("en", "/badge/"), ("es", "/es/badge/"))),
)

badge_body_es = f"""<h1>Insignia «nivel gratuito verificado»</h1>
<p class="sub">¿Tu servicio tiene un nivel gratuito de verdad?
Muéstralo, con la fecha en que se verificó por última vez. FreeQuota
sigue {len(services)} servicios ({free_count} con nivel gratuito real),
última verificación de los datos el {latest_verified}. La insignia
enlaza a tu ficha en FreeQuota, donde los límites se comprueban en tu
página oficial de precios.</p>
<h2>Insignia viva por servicio (con fecha)</h2>
<p>La insignia viva muestra <strong>la fecha <code>verified_at</code>
propia de tu servicio</strong> en los datos: la fecha en que su nivel
gratuito se comprobó por última vez en tu página oficial, y se pone roja
si el nivel gratuito desaparece de los datos. Se actualiza sola cuando
los datos se reverifican; nunca editas el código insertado. Sustituye
<code>google-gemini-api</code> por el id de tu servicio (el slug de tu
URL en FreeQuota, <code>/services/&lt;id&gt;/</code>). Ejemplo
(la fecha que muestra es la que digan los datos en ese momento):</p>
<p><img src="{WORKER}/badge/google-gemini-api.svg"
onerror="this.onerror=null;this.src='/badge-static/free-tier-unknown.svg'"
alt="ejemplo de insignia de nivel gratuito"></p>
<p>Si la insignia viva no puede cargar, el código HTML de abajo cae
automáticamente a una insignia gris de «desconocido», nunca a una
afirmación verde de verificación. <strong>La insignia viva con fecha
de arriba es la recomendada:</strong> caduca/se pone roja cuando los
datos cambian. La <a href="#insignia-estatica">insignia estática</a>
de abajo nunca caduca y no lleva fecha, así que puede seguir diciendo
«verificado» después de que un nivel gratuito muera.</p>
<p>Markdown:</p>
<pre><code>[![Nivel gratuito verificado por FreeQuota]({WORKER}/badge/google-gemini-api.svg)]({BASE}/services/google-gemini-api/)</code></pre>
<p>HTML:</p>
<pre><code>&lt;a href="{BASE}/services/google-gemini-api/"&gt;&lt;img src="{WORKER}/badge/google-gemini-api.svg" onerror="this.onerror=null;this.src='{BASE}/badge-static/free-tier-unknown.svg'" alt="Insignia estática de FreeQuota, sin fecha"&gt;&lt;/a&gt;</code></pre>
<p>Cada ficha de servicio lleva también su propio código listo para
copiar, con su id y su fecha. La insignia nunca se vende y nunca afecta
la clasificación ni la verificación: solo informa, con fecha, de lo que
los datos ya dicen.</p>
<h2 id="insignia-estatica">Insignia estática (foto fija, nunca caduca)</h2>
<p>Sin fecha y sin dependencia, pero es una foto fija: nunca caduca y no se pondrá roja si el nivel gratuito desaparece. Prefiere la insignia viva con fecha de arriba; usa esta solo si la reverificas tú:</p>
<p><img src="/badge-static/free-tier-verified.svg"
alt="Insignia estática de FreeQuota, sin fecha, puede estar desactualizada"></p>
<pre><code>[![Insignia estática de FreeQuota, sin fecha]({BASE}/badge-static/free-tier-verified.svg)]({BASE}/es/)</code></pre>
<pre><code>&lt;a href="{BASE}/es/"&gt;&lt;img src="{BASE}/badge-static/free-tier-verified.svg" alt="Insignia estática de FreeQuota, sin fecha"&gt;&lt;/a&gt;</code></pre>
<h2>¿Todavía no estás en la lista?</h2>
<p>Si tu servicio falta o sus límites cambiaron, abre un issue o PR en
<a href="{GITHUB}">GitHub</a>: cada entrada necesita una página oficial
que pruebe el nivel gratuito. Los datos completos son reutilizables
(CC BY 4.0, atribución obligatoria) desde la <a href="/es/data/">página de datos</a>.</p>
{SUPPORT_LINE_ES}"""
written += write_if_changed(
    SITE / "es" / "badge" / "index.html",
    page("Insignia de nivel gratuito",
         "Inserta una insignia con fecha que muestra que el nivel "
         "gratuito de tu servicio está verificado por FreeQuota, con su "
         "fecha de última verificación, o una insignia estática.",
         badge_body_es, "/es/badge/", lang="es",
         alternates=(("en", "/badge/"), ("es", "/es/badge/"))),
)

written += write_if_changed(
    SITE / "newsletter" / "index.html",
    page("Weekly newsletter",
         "One email a week at most, only when verified free-tier changes "
         "were published, each with its official source. Double opt-in, "
         "one-click unsubscribe, no ads.",
         newsletter_body("en"), "/newsletter/",
         alternates=(("en", "/newsletter/"), ("es", "/es/newsletter/"))),
)
written += write_if_changed(
    SITE / "es" / "newsletter" / "index.html",
    page("Boletín semanal",
         "Un correo por semana como máximo, solo cuando se hayan "
         "publicado cambios verificados de niveles gratuitos, cada uno "
         "con su fuente oficial. Doble confirmación, baja de un clic.",
         newsletter_body("es"), "/es/newsletter/", lang="es",
         alternates=(("en", "/newsletter/"), ("es", "/es/newsletter/"))),
)
written += write_if_changed(
    SITE / "claim" / "index.html",
    page("Claim your listing (free)",
         "Service owners: prove control of your domain (DNS TXT, domain "
         "inbox or badge embed) for the free owner-claimed completeness "
         "badge. Claiming never affects ranking or verified status.",
         claim_body("en"), "/claim/",
         alternates=(("en", "/claim/"), ("es", "/es/claim/"))),
)
written += write_if_changed(
    SITE / "es" / "claim" / "index.html",
    page("Reclama tu ficha (gratis)",
         "Dueños de servicios: demuestra el control de tu dominio (DNS "
         "TXT, buzón del dominio o insignia) para la insignia gratuita "
         "«owner-claimed». Reclamar nunca afecta la clasificación ni el "
         "estado verificado.",
         claim_body("es"), "/es/claim/", lang="es",
         alternates=(("en", "/claim/"), ("es", "/es/claim/"))),
)

# ---------------------------------------------------------------- 404 + headers
not_found = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Not found | FreeQuota</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="#171221">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css?v={ASSET_VERSION}"></head>
<body><div class="wrap" style="text-align:center;padding:64px 16px">
<h1>404</h1><p class="sub">That page does not exist.</p>
<p><a href="/">← Back to FreeQuota</a> · <a href="/services/">All services</a> · <a href="/changes/">Recent free-tier changes</a></p>
</div><script>document.querySelectorAll('[data-lang-switch]').forEach(function(a){{if(location.search)a.href+=location.search}})</script>{PAGEVIEW_BEACON}</body></html>
"""
written += write_if_changed(SITE / "404.html", not_found)

# CSP compatible with the actual site: same-origin app.js/styles.css and
# data/*.json fetches; inline style attributes and the inline copy-button
# handler + JSON-LD block in index.html need 'unsafe-inline'; service
# favicons come from Google's favicon service (www.google.com, served via
# *.gstatic.com); the header icon is a data: URI.
# Must keep the donations/analytics Worker allowances: regenerating
# without them silently breaks analytics and donation claims.
# script-src keeps 'unsafe-inline': generated pages carry the inline
# aggregate pageview beacon (and index.html its JSON-LD). HSTS without
# includeSubDomains/preload — this is a pages.dev subdomain.
# /data/ caching is narrowed to the data files so the /data/ HTML page
# revalidates like every other page instead of caching for an hour.
headers = """/*
  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://www.google.com https://*.gstatic.com https://free-tier-radar-donations.tienda-ul5r2q.workers.dev; connect-src 'self' https://free-tier-radar-donations.tienda-ul5r2q.workers.dev; font-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
  Strict-Transport-Security: max-age=31536000
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
/data/*.json
  Cache-Control: public, max-age=3600, stale-if-error=86400
  Access-Control-Allow-Origin: *
  Access-Control-Allow-Methods: GET, HEAD, OPTIONS
/data/*.csv
  Cache-Control: public, max-age=3600, stale-if-error=86400
  Access-Control-Allow-Origin: *
  Access-Control-Allow-Methods: GET, HEAD, OPTIONS
/data/*.md
  Cache-Control: public, max-age=3600, stale-if-error=86400
  Access-Control-Allow-Origin: *
  Access-Control-Allow-Methods: GET, HEAD, OPTIONS
/data/*.parquet
  Cache-Control: public, max-age=3600, stale-if-error=86400
  Access-Control-Allow-Origin: *
  Access-Control-Allow-Methods: GET, HEAD, OPTIONS
/api/*.json
  Cache-Control: public, max-age=3600, stale-if-error=86400
  Access-Control-Allow-Origin: *
  Access-Control-Allow-Methods: GET, HEAD, OPTIONS
/app.js
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
/styles.css
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
/analytics.js
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
/search-core.js
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
/retention.js
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
/widget.js
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
/sitemap*.xml
  Cache-Control: public, max-age=3600
/feed.xml
  Cache-Control: public, max-age=3600
/feed.json
  Cache-Control: public, max-age=3600
/llms.txt
  Cache-Control: public, max-age=3600
/llms-full.txt
  Cache-Control: public, max-age=3600
/robots.txt
  Cache-Control: public, max-age=3600
/badge/*.svg
  Cache-Control: public, max-age=604800
/badge-static/*.svg
  Cache-Control: public, max-age=604800
/og.png
  Cache-Control: public, max-age=604800
/favicon.svg
  Cache-Control: public, max-age=604800
"""
written += write_if_changed(SITE / "_headers", headers)

# Static badge lives outside /badge/ so the Pages _redirects rewrite
# (/badge/free-tier-verified.svg -> /badge-static/... 200, before the
# /badge/*.svg Worker splat) serves it same-origin with no Location.
_static_badge = SITE / "badge" / "free-tier-verified.svg"
if _static_badge.exists():
    written += write_if_changed(
        SITE / "badge-static" / "free-tier-verified.svg",
        _static_badge.read_text())
_unknown_badge = SITE / "badge" / "free-tier-unknown.svg"
if _unknown_badge.exists():
    written += write_if_changed(
        SITE / "badge-static" / "free-tier-unknown.svg",
        _unknown_badge.read_text())

# ---------------------------------------------------------------- assets
written += write_if_changed(
    SITE / "favicon.svg",
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>"
    "<rect width='100' height='100' rx='20' fill='#171221'/>"
    "<text x='50' y='72' font-size='58' text-anchor='middle'>📡</text>"
    "</svg>\n",
)
written += write_if_changed(
    SITE / "robots.txt",
    f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n",
)

llms_lines = [
    "# FreeQuota",
    "",
    f"> Verified directory of free tiers for AI APIs and developer "
    f"services: {len(services)} services tracked, {free_count} with a "
    "real free tier. Every entry records the concrete limits, whether a "
    "card is required and when it expires, verified against the "
    "official pricing page (source URL and verification date on every "
    "record). Services with no free tier are listed as such; trials are "
    "never presented as free tiers. Dataset compilation CC BY 4.0, attribution required; code MIT.",
    "",
    "## Key pages",
    "",
    f"- [Search directory]({BASE}/): search all {len(services)} services",
    f"- [All services]({BASE}/services/): every service, by category",
    f"- [Categories]({BASE}/best/): free tiers by category",
]
llms_lines += [
    f"- [{HUBS[slug][1]}]({BASE}/best/{slug}/)" for slug in HUBS
]
llms_lines += [
    f"- [Alternatives]({BASE}/alternatives/): free alternatives to "
    "popular services",
    f"- [Compare]({BASE}/compare/): side-by-side free-tier comparisons",
    f"- [Changes]({BASE}/changes/): tracked free-tier cuts and changes",
    f"- [Free tier changes in 2026]({BASE}/changes/2026/): recap of documented cuts, shutdowns and expansions",
    f"- [Statistics]({BASE}/statistics/): free-tier statistics computed from the dataset",
    f"- [Public SLO]({BASE}/slo/): coverage and freshness targets measured from the real dataset (also in Spanish at {BASE}/es/slo/)",
    f"- [Methodology]({BASE}/methodology/): how verification works",
    f"- [Dataset downloads]({BASE}/data/): JSON and CSV (dataset CC BY 4.0, code MIT)",
    f"- [Badge]({BASE}/badge/): embeddable verified-free-tier badge",
    f"- [Weekly newsletter]({BASE}/newsletter/): one email a week at most, only with verified changes, double opt-in",
    f"- [Claim your listing]({BASE}/claim/): free owner claim by domain proof; never affects ranking or verified status",
    f"- [Deals and startup credits]({BASE}/deals/): labelled credits/trials with expiry, never presented as recurring free tiers",
    f"- [Stack-0 calculator]({BASE}/stack0/) and [quiz]({BASE}/quiz/): build a 0 USD stack from verified fields only",
    f"- [0 USD ceiling calculator]({BASE}/ceiling/): is a stated need covered inside verified free quotas, honest gaps",
    f"- [Account]({BASE}/account/): passwordless magic-link favorites sync and opt-in public stack",
    f"- [Embeddable widget]({BASE}/widget.js): search + latest verified changes widget (docs in repo data/TELEGRAM-WIDGETS-LLMS.md)",
    f"- [Zenodo archive](https://doi.org/{ZENODO_CONCEPT_DOI}): archived dataset, concept DOI {ZENODO_CONCEPT_DOI} (version {ZENODO_VERSION_DOI}), creator zorvanx",
    f"- [Hugging Face dataset]({HF_DATASET}): zorvanx/freequota-free-tiers mirror",
    f"- [Español]({BASE}/es/): Spanish landing, category, alternatives, compare, changes, statistics, dataset, badge, methodology and about pages (per-service data in English, disclosed)",
    f"- [Sponsor]({BASE}/sponsor/): 3 rotating founding slots, 29 USDT/30 days, 50-click guarantee; payment never affects ranking",
    f"- [Privacy]({BASE}/privacy/): first-party analytics with consent, retention max 13 months, DNT/opt-out",
    "",
    "## Data",
    "",
    f"- [services.json]({BASE}/data/services.json): full dataset",
    f"- [services.csv]({BASE}/data/services.csv): flat table",
    f"- [changes.json]({BASE}/data/changes.json): confirmed changes",
    f"- [RSS feed]({BASE}/feed.xml): free-tier changes",
    f"- [JSON Feed]({BASE}/feed.json): verified changes with evidence",
    f"- [GitHub]({GITHUB}): source, dataset history and corrections",
    "",
    "## For agents",
    "",
    f"- [Developer docs]({BASE}/developers/): JSON API + remote MCP, no auth",
    f"- [API v1](https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1): search/filter services, categories, changes, stats (dataset CC BY 4.0, code MIT)",
    f"- [OpenAPI](https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1/openapi.json)",
    f"- MCP endpoint (Streamable HTTP, stateless): https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/mcp — tools buscar_servicios, obtener_servicio, listar_categorias, cambios_recientes, estadisticas, historial_servicio",
    f"- [llms-full.txt]({BASE}/llms-full.txt): every service, one line each with verified_at + source",
    "",
]
written += write_if_changed(SITE / "llms.txt", "\n".join(llms_lines))

llms_full_lines = [
    "# FreeQuota — full service list",
    "",
    f"> {len(services)} services, {free_count} with a real free tier, "
    f"verified up to {latest_verified}. Format: name | category | "
    "free tier | card (yes/no/unknown) | verified_at | official source. "
    "Dataset CC BY 4.0, attribution required: FreeQuota by zorvanx; code MIT. API/MCP: " + WORKER + "/api/v1 , " + WORKER + "/mcp",
    "",
]
for _s in sorted(services, key=lambda x: x["name"].lower()):
    _card = {True: "yes", False: "no"}.get(_s.get("card_required"), "unknown")
    _free = (_s.get("free_tier") or "no free tier").replace("\n", " ")
    llms_full_lines.append(
        f"- {_s['name']} ({BASE}/services/{_s['id']}/) | {_s['category']} | "
        f"{_free} | card: {_card} | verified {_s.get('verified_at','')} | "
        f"source {_s.get('source_url','')}")
written += write_if_changed(SITE / "llms-full.txt", "\n".join(llms_full_lines) + "\n")



def write_og_png():
    """One static 1200x630 og:image, branded text only. PIL optional:
    without it the og:image tags point at a missing file, so warn loudly
    instead of failing the whole generation."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("WARNING: PIL unavailable, site/og.png not generated")
        return 0
    img = Image.new("RGB", (1200, 630), (23, 18, 33))  # #171221
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1200, 14], fill=(124, 58, 237))
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    regular_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    ]

    def load(paths, size):
        for p in paths:
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
        return ImageFont.load_default()

    draw.text((80, 150), "FreeQuota", font=load(font_paths, 110),
              fill=(255, 255, 255))
    draw.text((84, 300), "Verified free tiers for AI APIs",
              font=load(regular_paths, 52), fill=(216, 207, 235))
    draw.text((84, 372), "& developer services",
              font=load(regular_paths, 52), fill=(216, 207, 235))
    draw.text((84, 480),
              f"{len(services)} services · real limits · card required? · expiry",
              font=load(regular_paths, 34), fill=(167, 139, 250))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    data = buf.getvalue()
    path = SITE / "og.png"
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)
        return 1
    return 0


written += write_og_png()

# ---------------------------------------------------------------- prune
# write_if_changed alone leaves removed/renamed services deployed and
# indexable forever; delete generated page dirs no longer expected.
pruned = 0
for parent, expected in [
    (SITE / "services", {s["id"] for s in services}),
    (SITE / "alternatives", {s["id"] for s in TOP_ALTERNATIVES}),
    (SITE / "compare", {compare_slug(a, b) for a, b in COMPARE_PAIRS}),
    (SITE / "best", set(HUBS)),
    (SITE / "es" / "best", set(HUBS)),
    (SITE / "es" / "alternatives", {s["id"] for s in TOP_ALTERNATIVES}),
    (SITE / "es" / "compare", {compare_slug(a, b) for a, b in COMPARE_PAIRS}),
    (SITE / "vs", {compare_slug(a, b) for a, b in COMPARE_PAIRS}),
    (SITE / "changes" / "weekly", {week_id(m) for m, _s, _i in _weekly}),
    (SITE / "es" / "changes" / "weekly", {week_id(m) for m, _s, _i in _weekly}),
]:
    if not parent.is_dir():
        continue
    for child in sorted(parent.iterdir()):
        if child.is_dir() and child.name not in expected:
            shutil.rmtree(child)
            pruned += 1
            print(f"pruned stale page dir: {child.relative_to(ROOT)}")


# ------------------------------------------------------- vs + long-tail
# /vs/<a>-vs-<b>/ is the search-intent alias of /compare/<slug>/:
# canonical points at the compare page (no duplicate indexation), body
# summarises both verified tiers and links the full side-by-side.
vs_rows = []
for a_id, b_id in COMPARE_PAIRS:
    a, b = by_id[a_id], by_id[b_id]
    slug = compare_slug(a_id, b_id)
    def _vs_card(s):
        card = {True: "card required", False: "no card required"}.get(
            s.get("card_required"), "card requirement not stated")
        return (f"<li><a href='/services/{esc(s['id'])}/'><b>{esc(s['name'])}</b></a>"
                f" — {esc(s.get('free_tier') or 'no free tier')} ({card};"
                f" verified {esc(s.get('verified_at'))})</li>")
    body = (f"<h1>{esc(a['name'])} vs {esc(b['name'])}</h1>"
            f"<p class='sub'>Free tiers side by side, verified against "
            f"official pages. No winner is declared and nobody pays for "
            f"position.</p><ul>{_vs_card(a)}{_vs_card(b)}</ul>"
            f"<p><a href='/compare/{slug}/'>Full {esc(a['name'])} vs "
            f"{esc(b['name'])} comparison</a> · <a href='/vs/'>All vs pages</a></p>"
            + SUPPORT_LINE)
    _html = page(f"{a['name']} vs {b['name']}",
                f"{a['name']} vs {b['name']}: verified free tiers, card "
                "requirement and limits side by side.",
                body, f"/compare/{slug}/", indexable=False)
    written += write_if_changed(SITE / "vs" / slug / "index.html", _html)
    vs_rows.append(f"<div class='change'><a href='/vs/{slug}/'>"
                   f"<b>{esc(a['name'])} vs {esc(b['name'])}</b></a></div>")
written += write_if_changed(
    SITE / "vs" / "index.html",
    page("Vs pages: free tiers head to head",
         "Head-to-head free-tier comparisons verified against official pages.",
         "<h1>Vs pages</h1><p class='sub'>Verified free tiers head to "
         "head; canonical detail lives on each compare page.</p>"
         + "".join(vs_rows) + SUPPORT_LINE, "/vs/"))

# Long-tail: one dense page per category with >=8 free tiers, plus a
# no-card variant when >=5 confirmed no-card (unknown never counted).
from collections import defaultdict as _dd
_by_cat = _dd(list)
for _s in services:
    # Real free only (recurring + open): finite/trial/winding offers
    # must not inflate /free/* counts (cycle25; LLM was 19 vs 15 real).
    if derived_offer_type(_s) == "recurring_free" \
            and derived_service_status(_s) == "open":
        _by_cat[_s["category"]].append(_s)
longtail_paths = []
for _cat in sorted(_by_cat):
    _items = sorted(_by_cat[_cat], key=lambda s: s["name"].lower())
    if len(_items) < 8:
        continue
    _label = category_label(_cat)
    for _suffix, _subset, _title in (
            ("", _items, f"Free {_label} services"),
            ("-no-card", [s for s in _items if s.get("card_required") is False],
             f"Free {_label} services, no card required")):
        if _suffix and len(_subset) < 5:
            continue
        _slug = _cat + _suffix
        _rows = "".join(
            f"<li><a href='/services/{esc(s['id'])}/'><b>{esc(s['name'])}</b></a>"
            f" — {esc(s.get('free_tier'))} (verified {esc(s.get('verified_at'))})</li>"
            for s in _subset)
        _body = (f"<h1>{esc(_title)}</h1><p class='sub'>{len(_subset)} "
                 f"verified real (recurring, open) free tiers in {_label}"
                 + (", confirmed no card required (unknown is never "
                    "counted as no-card)" if _suffix else "")
                 + f", verified through {latest_verified}. Nobody pays "
                   f"for position.</p><ul>{_rows}</ul>" + SUPPORT_LINE)
        written += write_if_changed(
            SITE / "free" / _slug / "index.html",
            page(_title, f"{len(_subset)} verified free {_label} services"
                 + (", no card required." if _suffix else "."),
                 _body, f"/free/{_slug}/",
                 json_ld=item_list_ld(_title, _subset)))
        longtail_paths.append(f"/free/{_slug}/")
# Delete stale longtail pages whose category no longer qualifies
# (e.g. video-no-card fell below 5 confirmed no-card): a generated
# hub must never keep claiming a filler list.
import shutil as _shutil
_free_dir = SITE / "free"
if _free_dir.exists():
    _expected = {pth.split("/")[2] for pth in longtail_paths}
    for _d in _free_dir.iterdir():
        if _d.is_dir() and _d.name not in _expected:
            _shutil.rmtree(_d)

# ---------------------------------------------------------------- sitemap
# Segmented by template: sitemap.xml is a sitemap index over
# sitemap-<segment>.xml urlsets, so indexation per template can be
# monitored separately. Noindex (gate-failed) pages are in no segment.
_today = datetime.now(timezone.utc).date().isoformat()
latest_change = min(max((c.get("date") or "" for c in changes), default=latest_verified), _today)
segments = {
    "core": [(BASE + "/", latest_verified),
             (BASE + "/services/", latest_verified),
             (BASE + "/data/", latest_verified),
             (BASE + "/badge/", latest_verified),
             (BASE + "/confidence/", latest_verified)]
            + [(f"{BASE}/{slug}/", latest_verified)
               for slug in ("methodology", "about", "sponsor", "privacy",
                            "developers", "newsletter", "claim", "account",
                            "stack0", "quiz", "slo", "deals", "ceiling",
                            "ending-soon", "guides", "need", "positioning",
                            "transparency", "transparency-report",
                            "quarantine", "core", "discrepancies",
                            "quality", "data-boundary")]
            + [(f"{BASE}/search/{slug}/", latest_verified)
               for slug in ("free-llm-api-no-credit-card",
                            "free-ai-coding-tools", "free-tier-no-card",
                            "free-image-generation",
                            "free-hosting-database")],
    "services": [(f"{BASE}/services/{s['id']}/",
                  s.get("verified_at") or latest_verified)
                 for s in services],
    "hubs": [(BASE + "/best/", latest_verified),
             (BASE + "/es/best/", latest_verified)]
            + [(f"{BASE}/best/{slug}/", latest_verified) for slug in HUBS]
            + [(f"{BASE}/es/best/{slug}/", latest_verified)
               for slug in HUBS],
    "alternatives": [(BASE + "/alternatives/", latest_verified),
                     (BASE + "/es/alternatives/", latest_verified)]
                    + [(f"{BASE}/alternatives/{s['id']}/", latest_verified)
                       for s in TOP_ALTERNATIVES]
                    + [(f"{BASE}/es/alternatives/{s['id']}/",
                        latest_verified) for s in TOP_ALTERNATIVES],
    "compare": [(BASE + "/compare/", latest_verified),
                (BASE + "/es/compare/", latest_verified)]
               + [(f"{BASE}/compare/{compare_slug(a, b)}/", latest_verified)
                  for a, b in COMPARE_PAIRS]
               + [(f"{BASE}/es/compare/{compare_slug(a, b)}/",
                   latest_verified) for a, b in COMPARE_PAIRS],
    "longtail": [(BASE + "/vs/", latest_verified)]
                + [(BASE + pth, latest_verified) for pth in longtail_paths],
    "changes": [(BASE + "/changes/", latest_change),
                (BASE + "/es/changes/", latest_change),
                (BASE + "/changes/2026/", latest_change),
                (BASE + "/statistics/", latest_verified),
                (BASE + "/es/statistics/", latest_verified)]
               + [(BASE + pth, d) for pth, d in weekly_paths],
    "starter": [(f"{BASE}/{_pre}starter-stacks/{_slug}/", latest_verified)
                for _pre in ("", "es/")
                for _slug in ("ai-app-starter", "content-starter",
                              "indie-dev-starter")
                if (SITE / _pre / "starter-stacks" / _slug
                    / "index.html").exists()],
    "es": [(BASE + "/es/", latest_verified)]
          + [(f"{BASE}/es/{slug}/", latest_verified)
             for slug in ("developers", "sponsor", "privacy",
                          "methodology", "about", "data", "badge",
                          "newsletter", "claim", "account", "stack0",
                          "quiz", "slo", "deals", "ceiling",
                          "ending-soon", "guides", "transparency",
                          "transparency-report", "cuarentena", "core",
                          "discrepancias", "calidad", "limite-datos", "apoyar")],
}
urls = []
for _segment, _segment_urls in segments.items():
    _kept = [(u, d) for u, d in _segment_urls
             if u[len(BASE):] not in noindex_paths]
    urls += _kept
    _urlset = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(
            f"<url><loc>{xml_escape(u)}</loc>"
            + (f"<lastmod>{xml_escape(d)}</lastmod>" if d else "")
            + "</url>"
            for u, d in _kept
        )
        + "</urlset>\n"
    )
    written += write_if_changed(SITE / f"sitemap-{_segment}.xml", _urlset)
sitemap = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    + "".join(
        f"<sitemap><loc>{BASE}/sitemap-{_segment}.xml</loc>"
        f"<lastmod>{latest_verified}</lastmod></sitemap>"
        for _segment in segments
    )
    + "</sitemapindex>\n"
)
written += write_if_changed(SITE / "sitemap.xml", sitemap)

print(
    f"services={len(services)} free={free_count} finite={_part_finite} winding={_part_winding} no_free={_part_none} "
    f"hubs={len(HUBS)} hub_members="
    + ",".join(f"{slug}:{len(hub_items[slug])}"
               f"({sum(1 for s in hub_items[slug] if offer_kind(s) == 'free')} free)"
               for slug in HUBS)
    + f" alternatives={len(TOP_ALTERNATIVES)}+index compare={len(COMPARE_PAIRS)}+index"
    + f" es=1+{len(HUBS)}hubs"
    + f" changes={len(sorted_changes)} sitemap_urls={len(urls)}"
    + f" noindex_gate={len(noindex_paths)}:{','.join(sorted(noindex_paths))}"
    + f" files_written={written} pruned={pruned}"
)
