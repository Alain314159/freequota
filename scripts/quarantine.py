#!/usr/bin/env python3
"""Generate the FreeQuota quarantine pages (EN /quarantine/, ES
/es/cuarentena/) from the dataset alone.

Quarantine is a watchlist, not a deletion: a service is listed here when
its own record says we cannot fully vouch for it right now — dead or
expired wording in `expires`, a recorded conflict, a flagged (unverified)
change, a verification older than STALE_DAYS, or an uncertain field
(card requirement unknown / expiry not stated / expiry explicitly
unconfirmed). Every entry shows the honest reason(s) derived from
data/services.json, data/changes.json and data/conflicts.json; nothing
is re-verified or invented here, and flagged-change summaries are never
republished as fact (only that a flag exists and its date).

Run from anywhere:  python3 scripts/quarantine.py [--today YYYY-MM-DD]
Only writes site/quarantine/index.html and site/es/cuarentena/index.html.
"""
import argparse
import html
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = "https://freequota.pages.dev"
WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev"
STALE_DAYS = 90

# Section order on the page, most serious first.
KINDS = ("dead", "expired", "conflict", "stale", "uncertain")

_DEAD_RE = re.compile(
    r"\b(shuts?\s+down|shutdown|retired|sunset|winding down|service end|"
    r"discontinued|end of life)\b", re.I)
_EXPIRY_DATE_RE = re.compile(
    r"\b(through|until|ends?|ended|expir\w*|valid|claimable|only)\b", re.I)
_UNCERTAIN_EXPIRY_RE = re.compile(
    r"\b(unconfirmed|unknown|not stated|unpublished|not published|"
    r"none listed|length unpublished)\b", re.I)
_ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_MONTHS = {m: i + 1 for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"))}
_MONTH_YEAR_RE = re.compile(
    r"\b(" + "|".join(_MONTHS) + r")\s+(\d{4})\b", re.I)
_YEAR_MONTH_RE = re.compile(r"\b(\d{4})-(\d{2})\b")


def esc(x):
    return html.escape(str(x or ""), quote=True)


def safe_https_url(value):
    if not isinstance(value, str):
        return None
    p = urlparse(value.strip())
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        return None
    return value.strip()


def parse_day(value):
    """YYYY-MM-DD -> date, else None (never guess)."""
    if not isinstance(value, str):
        return None
    m = _ISO_RE.fullmatch(value.strip())
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def dates_in(text):
    """Explicit dates mentioned in free text: ISO, YYYY-MM, Month YYYY.
    Month-precision dates resolve to the 1st (stated as such in reasons)."""
    out = []
    for m in _ISO_RE.finditer(text or ""):
        d = parse_day(m.group(0))
        if d:
            out.append(d)
    rest = _ISO_RE.sub(" ", text or "")
    for m in _YEAR_MONTH_RE.finditer(rest):
        try:
            out.append(date(int(m[1]), int(m[2]), 1))
        except ValueError:
            pass
    for m in _MONTH_YEAR_RE.finditer(rest):
        # "December 2026 reads" is a read date, not an expiry: a
        # month-year only counts with end/expiry wording just before it
        # (e.g. "shutdown announced for around April 2027").
        before = rest[max(0, m.start() - 48):m.start()]
        if _DEAD_RE.search(before) or _EXPIRY_DATE_RE.search(before):
            out.append(date(int(m[2]), _MONTHS[m[1].lower()], 1))
    return sorted(set(out))


def _conflict_ids(conflicts):
    """conflicts.json may be a list of entries or a dict keyed by id;
    entries name the service as service_id / id / service. Returns
    {service_id: [field names mentioned]} — values are not republished."""
    out = {}
    entries = conflicts.values() if isinstance(conflicts, dict) else conflicts
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        sid = e.get("service_id") or e.get("id") or e.get("service")
        if not sid:
            continue
        fields = e.get("field") or e.get("fields") or []
        if isinstance(fields, str):
            fields = [fields]
        out.setdefault(str(sid), []).extend(str(f) for f in fields)
    return out


def classify(services, changes, conflicts, today):
    """{service_id: [(kind, reason_en, reason_es), ...]} for every
    quarantined service. Pure: same inputs, same output."""
    conflict_by_id = _conflict_ids(conflicts)
    flagged, changed_after = {}, {}
    by_id = {s["id"]: s for s in services}
    for c in changes or []:
        sid = c.get("service_id")
        if sid not in by_id or not parse_day(c.get("date")):
            continue
        if c.get("type") in ("flagged", "conflict"):
            flagged.setdefault(sid, []).append(c["date"])
        elif c["date"] > str(by_id[sid].get("verified_at") or ""):
            changed_after.setdefault(sid, []).append(c["date"])

    result = {}
    for s in services:
        reasons = []
        expires = s.get("expires")
        expires_text = expires if isinstance(expires, str) else ""
        mentioned = dates_in(expires_text)
        past = [d for d in mentioned if d < today]
        future = [d for d in mentioned if d >= today]
        if _DEAD_RE.search(expires_text):
            if future and not past:
                reasons.append(("uncertain",
                    f"Shutdown/end announced for {future[0].isoformat()} "
                    f"(record says: “{expires_text}”); still listed until "
                    "that date is re-verified.",
                    f"Cierre/fin anunciado para el {future[0].isoformat()} "
                    f"(la ficha dice: «{expires_text}»); sigue listado "
                    "hasta reverificar esa fecha."))
            else:
                reasons.append(("dead",
                    f"Record says the service/tier ended: “{expires_text}”.",
                    f"La ficha dice que el servicio/nivel terminó: "
                    f"«{expires_text}»."))
        elif past and _EXPIRY_DATE_RE.search(expires_text):
            reasons.append(("expired",
                f"Expiry date in the record has passed "
                f"({past[-1].isoformat()}): “{expires_text}”.",
                f"La fecha de caducidad de la ficha ya pasó "
                f"({past[-1].isoformat()}): «{expires_text}»."))
        if s["id"] in conflict_by_id:
            fields = sorted(set(conflict_by_id[s["id"]]))
            detail = (" Fields in conflict: " + ", ".join(fields) + "."
                      if fields else "")
            detail_es = (" Campos en conflicto: " + ", ".join(fields) + "."
                         if fields else "")
            reasons.append(("conflict",
                "A conflict between sources is recorded for this service "
                "and not yet resolved." + detail,
                "Hay un conflicto entre fuentes registrado para este "
                "servicio y aún sin resolver." + detail_es))
        for d in sorted(flagged.get(s["id"], [])):
            reasons.append(("conflict",
                f"An unverified change was flagged on {d} and is held "
                "for review; it is not published as fact.",
                f"Un cambio sin verificar se marcó el {d} y está en "
                "revisión; no se publica como hecho."))
        verified = parse_day(s.get("verified_at"))
        if verified is None:
            reasons.append(("stale",
                "No valid verification date on the record.",
                "La ficha no tiene una fecha de verificación válida."))
        elif (today - verified).days > STALE_DAYS:
            reasons.append(("stale",
                f"Last verified {verified.isoformat()} "
                f"({(today - verified).days} days ago; quarantine "
                f"threshold is {STALE_DAYS} days).",
                f"Última verificación el {verified.isoformat()} "
                f"(hace {(today - verified).days} días; el umbral de "
                f"cuarentena es {STALE_DAYS} días)."))
        # Uncertain fields only quarantine a record when they can change
        # a reader's decision: a service with a real free tier.
        if s.get("has_free_tier"):
            if s.get("card_required") is None:
                reasons.append(("uncertain",
                    "Card requirement unknown: the official page was "
                    "silent about a card at verification time.",
                    "Tarjeta desconocida: la página oficial no decía "
                    "nada de tarjeta al verificar."))
            if expires is None:
                reasons.append(("uncertain",
                    "Expiry not stated on the record (unknown whether "
                    "the free tier expires).",
                    "Caducidad no indicada en la ficha (se desconoce "
                    "si el nivel gratuito caduca)."))
            elif _UNCERTAIN_EXPIRY_RE.search(expires_text):
                reasons.append(("uncertain",
                    f"Expiry explicitly uncertain in the record: "
                    f"“{expires_text}”.",
                    f"Caducidad explícitamente incierta en la ficha: "
                    f"«{expires_text}»."))
        for d in sorted(changed_after.get(s["id"], [])):
            reasons.append(("uncertain",
                f"A verified change was published on {d}, after this "
                f"record's verification date "
                f"({s.get('verified_at')}); the record itself is due "
                "for re-verification.",
                f"Un cambio verificado se publicó el {d}, después de "
                f"la fecha de verificación de esta ficha "
                f"({s.get('verified_at')}); la ficha debe "
                "reverificarse."))
        if reasons:
            result[s["id"]] = reasons
    return result


def primary_kind(reasons):
    kinds = {k for k, _, _ in reasons}
    return next(k for k in KINDS if k in kinds)


_TEXT = {
    "en": {
        "title": "Quarantine — records we cannot fully vouch for",
        "desc": "FreeQuota quarantine: services whose own record is "
                "dead, expired, in conflict, stale or uncertain, with "
                "the honest reason for each.",
        "h1": "Quarantine",
        "sub": "Records we cannot fully vouch for right now, with the "
               "reason for each. Quarantine is a watchlist, not a "
               "deletion: these services stay in the directory, flagged "
               "exactly as shown here, until re-verification against "
               "the official page clears or confirms them.",
        "how": "Derived only from the published dataset (services, "
               "changes and conflicts records) on {today}; nothing here "
               "is a new verification. “Card unknown” means the "
               "official page was silent about a card when checked — "
               "not that a card is required. “Stale” means last "
               "verified more than {stale} days ago. Flagged changes "
               "are listed by date only; their unverified content is "
               "never published as fact.",
        "counts": "{total} of {all} services are in quarantine: {parts}.",
        "none": "None recorded right now.",
        "verified": "verified",
        "source": "official source",
        "notify_h": "Notify me when one of these resolves",
        "notify_p": "Double opt-in email for one quarantined service: "
                    "when its quarantine/card-unknown status resolves, "
                    "or when a verified change for it is published. "
                    "Nothing is sent before you click the confirmation "
                    "link; every email has a one-click unsubscribe "
                    "that deletes your address.",
        "service": "Service", "topic": "Tell me when",
        "topics": [("quarantine_resolution", "its quarantine resolves"),
                   ("card_unknown", "its card requirement becomes known"),
                   ("service_change", "a verified change is published")],
        "email": "Email",
        "consent": "I consent to this one notification email stream "
                   "(confirmation first, unsubscribe in every email).",
        "submit": "Notify me",
        "sending": "Sending…", "neterr": "Network error; please retry.",
        "kinds": {"dead": "Dead (record says it ended)",
                  "expired": "Expired (date in the record has passed)",
                  "conflict": "Conflict / flagged change under review",
                  "stale": f"Stale (not verified in over {STALE_DAYS} days)",
                  "uncertain": "Uncertain field (card / expiry / pending "
                               "re-verification)"},
        "home": "/", "other": "/es/cuarentena/", "other_label": "Español",
        "footer": 'Verified against official pages · '
                  '<a href="/services/">All services</a> · '
                  '<a href="/changes/">Changes</a> · '
                  '<a href="/methodology/">Methodology</a> · '
                  '<a href="/privacy/">Privacy</a> · '
                  '<a href="/es/cuarentena/" hreflang="es" lang="es">'
                  'Español</a>',
    },
    "es": {
        "title": "Cuarentena — fichas que no podemos avalar del todo",
        "desc": "Cuarentena de FreeQuota: servicios cuya ficha está "
                "muerta, caducada, en conflicto, vieja o incierta, con "
                "el motivo honesto de cada uno.",
        "h1": "Cuarentena",
        "sub": "Fichas que ahora mismo no podemos avalar del todo, con "
               "el motivo de cada una. La cuarentena es una lista de "
               "vigilancia, no un borrado: estos servicios siguen en el "
               "directorio, marcados tal como se muestra aquí, hasta "
               "que la reverificación en la página oficial los limpie "
               "o los confirme.",
        "how": "Derivado solo de los datos publicados (servicios, "
               "cambios y conflictos) el {today}; nada de esto es una "
               "verificación nueva. «Tarjeta desconocida» significa que "
               "la página oficial no decía nada de tarjeta al "
               "comprobarla, no que pida tarjeta. «Vieja» significa "
               "verificada hace más de {stale} días. Los cambios "
               "marcados se listan solo por fecha; su contenido sin "
               "verificar nunca se publica como hecho.",
        "counts": "{total} de {all} servicios están en cuarentena: {parts}.",
        "none": "Ninguno registrado ahora mismo.",
        "verified": "verificado",
        "source": "fuente oficial",
        "notify_h": "Avísame cuando uno se resuelva",
        "notify_p": "Correo con doble confirmación para un servicio en "
                    "cuarentena: cuando se resuelva su estado de "
                    "cuarentena/tarjeta desconocida, o cuando se "
                    "publique un cambio verificado suyo. Nada se envía "
                    "antes de hacer clic en el enlace de confirmación; "
                    "cada correo lleva baja de un clic que borra tu "
                    "dirección.",
        "service": "Servicio", "topic": "Avísame cuando",
        "topics": [("quarantine_resolution", "se resuelva su cuarentena"),
                   ("card_unknown", "se sepa si pide tarjeta"),
                   ("service_change",
                    "se publique un cambio verificado")],
        "email": "Correo",
        "consent": "Acepto este único aviso por correo (confirmación "
                   "primero, baja en cada correo).",
        "submit": "Avísame",
        "sending": "Enviando…", "neterr": "Error de red; inténtalo de nuevo.",
        "kinds": {"dead": "Muerto (la ficha dice que terminó)",
                  "expired": "Caducado (la fecha de la ficha ya pasó)",
                  "conflict": "Conflicto / cambio marcado en revisión",
                  "stale": f"Vieja (sin verificar hace más de "
                           f"{STALE_DAYS} días)",
                  "uncertain": "Campo incierto (tarjeta / caducidad / "
                               "reverificación pendiente)"},
        "home": "/es/", "other": "/quarantine/",
        "other_label": "English",
        "footer": 'Verificado en las páginas oficiales · '
                  '<a href="/services/">Servicios</a> · '
                  '<a href="/es/changes/">Cambios</a> · '
                  '<a href="/es/methodology/">Metodología</a> · '
                  '<a href="/es/privacy/">Privacidad</a> · '
                  '<a href="/quarantine/" hreflang="en" lang="en">'
                  'English</a>',
    },
}


def _notify_form(t, entries, lang):
    options = "".join(
        f'<option value="{esc(s["id"])}">{esc(s["name"])}</option>'
        for s, _ in entries)
    topics = "".join(
        f'<option value="{esc(v)}">{esc(label)}</option>'
        for v, label in t["topics"])
    return f"""<h2>{esc(t['notify_h'])}</h2>
<p>{esc(t['notify_p'])}</p>
<form data-notify-form data-locale="{lang}">
<p><label>{esc(t['service'])} <select name="service_id" required>{options}</select></label></p>
<p><label>{esc(t['topic'])} <select name="topic">{topics}</select></label></p>
<p><label>{esc(t['email'])} <input type="email" name="email" required
autocomplete="email" placeholder="you@example.com"></label></p>
<p style="display:none" aria-hidden="true"><label>Website
<input name="website" tabindex="-1" autocomplete="off"></label></p>
<p><label><input type="checkbox" name="consent" required> {esc(t['consent'])}</label></p>
<p><button type="submit">{esc(t['submit'])}</button>
<span data-notify-status role="status"></span></p></form>
<script>
document.querySelector("[data-notify-form]").addEventListener("submit", async function (e) {{
  e.preventDefault();
  var f = e.target, st = f.querySelector("[data-notify-status]");
  st.textContent = "{esc(t['sending'])}";
  try {{
    var r = await fetch("{WORKER}/api/notify/subscribe", {{method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{email: f.email.value, service_id: f.service_id.value,
        topic: f.topic.value, consent: f.consent.checked,
        locale: f.dataset.locale, website: f.website.value}})}});
    var d = await r.json();
    st.textContent = d.note || d.error || ("HTTP " + r.status);
  }} catch (err) {{ st.textContent = "{esc(t['neterr'])}"; }}
}});
</script>"""


def render(services, quarantine, today, lang):
    t = _TEXT[lang]
    path = "/quarantine/" if lang == "en" else "/es/cuarentena/"
    by_id = {s["id"]: s for s in services}
    grouped = {k: [] for k in KINDS}
    for sid, reasons in quarantine.items():
        grouped[primary_kind(reasons)].append((by_id[sid], reasons))
    for entries in grouped.values():
        entries.sort(key=lambda e: e[0]["name"].lower())
    parts = ", ".join(f"{t['kinds'][k].split(' (')[0].lower()}: "
                      f"{len(grouped[k])}" for k in KINDS)
    body = [f"<h1>{esc(t['h1'])}</h1>",
            f'<p class="sub">{esc(t["sub"])}</p>',
            f"<p>{esc(t['counts'].format(total=len(quarantine), all=len(services), parts=parts))}</p>",
            f"<p>{esc(t['how'].format(today=today.isoformat(), stale=STALE_DAYS))}</p>"]
    all_entries = [e for k in KINDS for e in grouped[k]]
    if all_entries:
        body.append(_notify_form(t, all_entries, lang))
    for kind in KINDS:
        entries = grouped[kind]
        body.append(f"<h2>{esc(t['kinds'][kind])} ({len(entries)})</h2>")
        if not entries:
            body.append(f"<p>{esc(t['none'])}</p>")
            continue
        items = []
        for s, reasons in entries:
            src = safe_https_url(s.get("source_url"))
            src_html = (f' · <a href="{esc(src)}" rel="noopener">'
                        f"{esc(t['source'])}</a>") if src else ""
            why = "".join(
                f"<li>{esc(en if lang == 'en' else es)}</li>"
                for _, en, es in reasons)
            items.append(
                f'<li><a href="/services/{esc(s["id"])}/">'
                f"{esc(s['name'])}</a> "
                f"({esc(t['verified'])} {esc(s.get('verified_at'))})"
                f"{src_html}<ul>{why}</ul></li>")
        body.append("<ul>" + "".join(items) + "</ul>")
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(t['title'])} | FreeQuota</title>
<meta name="description" content="{esc(t['desc'])}">
<meta name="theme-color" content="#171221">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="{BASE}{path}">
<link rel="alternate" hreflang="en" href="{BASE}/quarantine/">
<link rel="alternate" hreflang="es" href="{BASE}/es/cuarentena/">
<link rel="alternate" hreflang="x-default" href="{BASE}/quarantine/">
<meta property="og:title" content="{esc(t['title'])}">
<meta property="og:description" content="{esc(t['desc'])}">
<meta property="og:type" content="website">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:site_name" content="FreeQuota">
<meta property="og:image" content="{BASE}/og.png">
<link rel="stylesheet" href="/styles.css?v=25"></head>
<body><div class="wrap"><header style="padding:24px 0"><a href="{t['home']}">← FreeQuota</a> <span style="float:right"><a href="{t['other']}" hreflang="{'es' if lang == 'en' else 'en'}">{esc(t['other_label'])}</a></span></header>
{chr(10).join(body)}
<footer>{t['footer']}</footer>
</div><script defer src="/analytics.js?v=25"></script></body></html>
"""


def load(root=ROOT):
    services = json.loads((root / "data/services.json").read_text())
    changes = json.loads((root / "data/changes.json").read_text())
    conflicts_path = root / "data/conflicts.json"
    conflicts = (json.loads(conflicts_path.read_text())
                 if conflicts_path.exists() else [])
    return services, changes, conflicts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--today", type=parse_day, default=date.today(),
                    help="reference date YYYY-MM-DD (default: today)")
    args = ap.parse_args(argv)
    if args.today is None:
        ap.error("--today must be YYYY-MM-DD")
    services, changes, conflicts = load()
    quarantine = classify(services, changes, conflicts, args.today)
    for lang, rel in (("en", "quarantine/index.html"),
                      ("es", "es/cuarentena/index.html")):
        out = SITE / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(services, quarantine, args.today, lang))
        print(f"wrote {out.relative_to(ROOT)}")
    counts = {k: 0 for k in KINDS}
    for reasons in quarantine.values():
        counts[primary_kind(reasons)] += 1
    print(f"quarantine: {len(quarantine)}/{len(services)} services "
          f"({', '.join(f'{k}={v}' for k, v in counts.items())}) "
          f"as of {args.today.isoformat()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
