#!/usr/bin/env python3
"""Generate the static service/hub/alternatives/compare/Spanish/change/info
pages, RSS, sitemap, _headers, 404.html, llms.txt, robots.txt, favicon.svg
and og.png for FreeQuota from data/*.json.

Run from anywhere:  python3 scripts/gen_pages.py
Only writes under site/ (generated pages/assets + feed.xml + sitemap.xml +
_headers + 404.html), and prunes stale generated page directories.
Never touches site/index.html, app.js or styles.css.
"""
import hashlib
import html
import io
import json
import re
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlparse
import sys
sys.path.insert(0, str(Path(__file__).parent))
from weekly_report import LABELS as WEEKLY_LABELS, TYPES as WEEKLY_TYPES, reports as weekly_reports, summary_counts, week_id
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
# TODO(domain): buy freequota.dev and point BASE/canonical/sitemap there; pages.dev stays until then.
BASE = "https://freequota.pages.dev"
GITHUB = "https://github.com/Alain314159/freequota"
WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev"
# Donation address: must match site/index.html exactly (checked below).
DONATION_ADDRESS = "0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372"

services = json.loads((ROOT / "data/services.json").read_text())
# Defense in depth: bot flags belong in data/pending-flags.json (unreviewed,
# never published); even if a type=flagged entry leaks into changes.json,
# it must not reach /changes/, the RSS feed or the sitemap.
changes = [c for c in json.loads((ROOT / "data/changes.json").read_text())
           if c.get("type") != "flagged"]
by_id = {s["id"]: s for s in services}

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


def write_if_changed(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != content:
        path.write_text(content)
        return 1
    return 0


written = 0

# Shared first-party analytics + rotating sponsor card (site/analytics.js):
# consent-gated random cookie ID, DNT/opt-out, aggregate dimensions.
PAGEVIEW_BEACON = '<script defer src="/analytics.js"></script>'
SPONSOR_SLOT = ('<section class="sponsor-slot" data-sponsor-slot hidden '
                'aria-label="Sponsored"></section>')
SPONSOR_SLOT_ES = ('<section class="sponsor-slot" data-sponsor-slot hidden '
                   'aria-label="Patrocinado"></section>')

# One support ask in the value path (conversion D2); donations never rank.
SUPPORT_LINE = (
    '<p>Saved you a dead free tier? <a href="/#support">♥ Support '
    "FreeQuota</a> — donations never affect ranking.</p>"
)
SUPPORT_LINE_ES = (
    '<p>¿Te ahorró un nivel gratuito muerto? <a href="/#support">'
    "♥ Apoyar FreeQuota</a> — las donaciones nunca afectan la "
    "clasificación.</p>"
)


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


def page(title, desc, body, path, lang="en", alternates=(), json_ld=None):
    """Full HTML page with canonical + Open Graph + Twitter meta.

    `alternates` is a sequence of (hreflang, path) pairs for the same page
    in other languages; the English version doubles as x-default. Only
    generated pages carry these — site/index.html is hand-maintained, so
    its hreflang tags must be added there separately.
    """
    desc = trunc(desc, 160)
    url = BASE + path
    hreflang = "".join(
        f'<link rel="alternate" hreflang="{esc(code)}" href="{esc(BASE + alt_path)}">'
        for code, alt_path in alternates
    )
    en_path = next((p for code, p in alternates if code == "en"), None)
    if en_path:
        hreflang += (
            f'<link rel="alternate" hreflang="x-default" href="{esc(BASE + en_path)}">'
        )
    switcher = ""
    if alternates:
        links = " · ".join(
            f'<a href="{esc(alt_path)}" hreflang="{esc(code)}" lang="{esc(code)}">'
            f"{'English' if code == 'en' else 'Español'}</a>"
            for code, alt_path in alternates if code != lang
        )
        if links:
            switcher = f' <span style="float:right">{links}</span>'
    if lang == "es":
        footer = (
            'Verificado en las páginas oficiales · <a href="/services/">Servicios</a> '
            '· <a href="/best/">Categorías</a> '
            '· <a href="/alternatives/">Alternativas</a> '
            '· <a href="/compare/">Comparar</a> '
            '· <a href="/data/">Datos</a> · <a href="/es/developers/">API/MCP</a> · <a href="/badge/">Insignia</a> '
            '· <a href="/methodology/">Metodología</a> '
            '· <a href="/about/">Acerca de</a> · <a href="/es/sponsor/">Patrocinar</a> '
            '· <a href="/es/privacy/">Privacidad</a> '
            '· <a href="/#support">♥ Apoyar</a> '
            '· <a href="/changes/">Cambios</a> · <a href="/feed.xml">RSS</a> '
            '· <a href="/" hreflang="en" lang="en">English</a> '
            f'· <a href="{GITHUB}">Datos en GitHub (MIT)</a>'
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
            '· <a href="/privacy/">Privacy</a> '
            '· <a href="/#support">♥ Support</a> '
            '· <a href="/changes/">Changes</a> · <a href="/feed.xml">RSS</a> '
            '· <a href="/es/" hreflang="es" lang="es">Español</a> '
            f'· <a href="{GITHUB}">Dataset on GitHub (MIT)</a>'
        )
        home = "/"
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | FreeQuota</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#171221">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="{esc(url)}">{hreflang}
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
{json_ld_script(json_ld)}<link rel="stylesheet" href="/styles.css"></head>
<body><div class="wrap"><header style="padding:24px 0"><a href="{home}">← FreeQuota</a>{switcher}</header>
{body}
<footer>{footer}</footer>
</div>{PAGEVIEW_BEACON}</body></html>
"""


# ---------------------------------------------------------------- hubs
# slug -> (use_case, title, allowed categories, excluded ids, excluded tagline terms)
# The category gate decontaminates hubs: e.g. the LLM hub takes only
# llm-api / ai-coding (no email, marketing, embeddings or design tools that
# merely list "code"), and the music hub drops pure TTS / speech / podcast
# tools that list "music" alongside "voice".
HUBS = {
    "free-llm-apis": (
        "code", "Free LLM & coding APIs",
        {"llm-api", "ai-coding"}, set(), (),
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


def category_label(category):
    # Word-wise acronym handling: a blanket replace("ai", "AI") would
    # mangle e.g. "email" into "emAIl".
    return " ".join(_ACRONYMS.get(w, w)
                    for w in (category or "service").split("-"))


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


def yes_no(value):
    if value is True:
        return "Yes"
    if value is False:
        return "No"
    return None


def has_real_free_models(s):
    models = (s.get("free_models") or "").strip()
    return bool(models) and not models.lower().startswith(("none", "no "))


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
            'border-radius:8px;padding:12px 16px"><strong>No free tier.</strong> '
            f"{esc(s['name'])} does not currently offer a free tier. "
            "Any trial, credit or paid details below are listed so you can "
            'compare — see the <a href="#alternatives">alternatives</a> '
            "for options with a real free tier.</p>"
        )

    rows = [
        ("Free tier" if free else "Free tier status", s.get("free_tier")),
        ("Card required", yes_no(s.get("card_required")) or "Not stated on the official page"),
        ("Expires", s.get("expires") or "Unknown (not stated on the official page)"),
        ("Free models", s.get("free_models")),
        ("Paid unlocks", s.get("paid_models")),
        ("Paid from", s.get("paid_from") or "Unknown (not stated on the official page)"),
        ("Benchmark", s.get("benchmark")),
        ("Quality tier", s.get("quality_tier")),
        ("Best for", s.get("best_for")),
        ("Regions", s.get("regions")),
        ("Context window", s.get("context_window")),
        ("Access", access_label(s)),
        ("Category", category_label(s.get("category"))),
        ("Use cases", ", ".join(s.get("use_cases") or [])),
        ("Specialty", s.get("specialty")),
        ("Commercial use on free tier", decision_value(s, "commercial_use_free")),
        ("Trains on free-tier data", decision_value(s, "trains_on_data_free")),
        ("Ads on free tier", decision_value(s, "ads_free_tier")),
        ("Watermark on free tier", decision_value(s, "watermark_free")),
        # Both notes fields are shown: decision_notes used to be hidden
        # whenever notes existed (151 entries).
        ("Notes", s.get("notes")),
        ("Decision notes", s.get("decision_notes")),
    ]
    table = "<table>" + "".join(
        f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in rows if v
    ) + "</table>"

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
    trust = (
        '<section aria-label="Verified free-tier facts" style="border:1px solid '
        'currentColor;border-radius:8px;padding:12px 16px;margin:16px 0">'
        "<h2>Verified facts</h2><ul>"
        f"<li><strong>Exact free quota:</strong> {esc(s.get('free_tier'))}</li>"
        f"<li><strong>Card required:</strong> {esc(card_label)}</li>"
        f"<li><strong>Over the limit:</strong> {esc(over_limit)}</li>"
        f"<li><strong>Verified:</strong> {esc(s.get('verified_at'))} against the "
        + (f'<a href="{esc(safe_https_url(s["source_url"]))}" rel="noopener">official source</a>'
           if safe_https_url(s.get("source_url")) else "official source")
        + "</li></ul>"
        f'<p>Embed the dated verified badge: <code>[![{esc(s["name"])} free tier '
        f'verified {esc(s.get("verified_at"))}]'
        f'(https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/badge/{esc(s["id"])}.svg)]'
        f'({BASE}/services/{esc(s["id"])}/)</code></p>'
        f'<form data-follow-form data-service="{esc(s["id"])}">'
        f'<p><strong>Follow {esc(s["name"])}</strong> — get an alert only '
        "when a <em>verified</em> free-tier change is published (before/"
        "after when stated, official source, date). No newsletter, no "
        "spam; one-click unsubscribe in every alert.</p>"
        '<label>Channel <select name="channel">'
        '<option value="email">Email</option>'
        '<option value="webhook">Webhook (https)</option></select></label> '
        '<label>Address <input name="target" required '
        'placeholder="you@example.com or https://…"></label> '
        '<label><input type="checkbox" name="consent" required> '
        "I consent to alerts for this service only</label> "
        '<button type="submit">Follow</button> '
        '<span data-follow-status role="status"></span></form></section>'
    )
    body = (
        breadcrumb(s)
        + f"<h1>{esc(h1)}</h1><p class='sub'>{esc(s.get('tagline'))}</p>"
        + banner + trust + table
        + f"<p>{' · '.join(source_bits)}</p>"
        + SUPPORT_LINE
        + alt_html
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
    free_items = [s for s in items if s.get("has_free_tier")]
    paid_items = [s for s in items if not s.get("has_free_tier")]

    def hub_row(s):
        quality = f" · {esc(s['quality_tier'])}" if s.get("quality_tier") else ""
        badge = "" if s.get("has_free_tier") else " · <strong>no free tier</strong>"
        return (
            f"<div class='change'><a href='/services/{esc(s['id'])}/'>"
            f"<b>{esc(s['name'])}</b></a>{quality}{badge} — "
            f"{esc(trunc(s.get('free_tier'), 140))}</div>"
        )

    body = (
        f"<h1>{esc(title)}</h1>"
        f"<p class='sub'>{len(free_items)} services with a real free tier, "
        "verified against official pages, ranked free-first by quality "
        "(frontier, then strong, then good)."
        + (f" {len(paid_items)} further services in this category have no "
           "free tier and are listed separately below for comparison."
           if paid_items else "")
        + "</p>"
        + "".join(hub_row(s) for s in free_items)
    )
    if paid_items:
        body += "<h2>No free tier</h2>" + "".join(hub_row(s) for s in paid_items)
    body += SPONSOR_SLOT + SUPPORT_LINE
    desc = (
        f"{len(free_items)} verified free options: "
        + ", ".join(s["name"] for s in free_items[:5])
    )
    written += write_if_changed(
        SITE / "best" / slug / "index.html",
        page(title, desc, body, f"/best/{slug}/",
             alternates=(("en", f"/best/{slug}/"), ("es", f"/es/best/{slug}/")),
             json_ld=[breadcrumb_ld([("Home", "/"), ("Categories", "/best/"),
                                     (title, None)]),
                      item_list_ld(title, items)]),
    )

# ------------------------------------------------------- index pages
# /services/ links every service statically (132 were orphans reachable
# only via the JS home grid + sitemap); /best/ indexes the hubs.
free_total = sum(1 for s in services if s.get("has_free_tier"))
by_category = {}
for s in services:
    by_category.setdefault(s.get("category") or "other", []).append(s)
services_index_body = (
    "<h1>All services</h1>"
    f"<p class='sub'>All {len(services)} services tracked by FreeQuota "
    f"({free_total} with a real free tier, "
    f"{len(services) - free_total} honestly listed with none), grouped "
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
        f"{sum(1 for s in hub_items[slug] if s.get('has_free_tier'))} "
        "services with a real free tier</div>"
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
        f"({esc(', '.join(s.get('use_cases') or []))}) and category "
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
    ),
)

# ------------------------------------------------------------ compare pages
COMPARE_FIELDS = [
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
    ("Use cases", lambda s: ", ".join(s.get("use_cases") or [])),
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
    ),
)

# ------------------------------------------------------------- Spanish /es/
# Partial translation on purpose: landing + hub pages in Spanish, while the
# per-service data (limits, taglines) stays in English and says so. Hub
# slugs are shared with the English pages so hreflang pairs line up.
HUB_TITLES_ES = {
    "free-llm-apis": "APIs gratuitas de LLM y programación",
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

es_free_count = sum(1 for s in services if s.get("has_free_tier"))
es_hub_rows = "".join(
    f"<div class='change'><a href='/es/best/{slug}/'>"
    f"<b>{esc(HUB_TITLES_ES[slug])}</b></a> — "
    f"{sum(1 for s in hub_items[slug] if s.get('has_free_tier'))} "
    "servicios con nivel gratuito real</div>"
    for slug in HUBS
)
es_landing_body = (
    "<h1>Niveles gratuitos verificados, en español</h1>"
    f"<p class='sub'>FreeQuota sigue {len(services)} servicios de IA y "
    f"para desarrolladores: {es_free_count} tienen un nivel gratuito real "
    f"y {len(services) - es_free_count} se listan con honestidad como sin "
    "nivel gratuito. Cada dato se verifica en la página oficial del "
    "servicio, con los límites concretos, si pide tarjeta y cuándo vence.</p>"
    + ES_DATA_NOTE
    + '<form action="/" method="get" role="search">'
      '<label>Buscar en el directorio (buscador en inglés) '
      '<input type="search" name="q" placeholder="p. ej. crear fotos, '
      'make music, code for free"></label> '
      '<button type="submit">Buscar</button></form>'
    + "<h2>Explorar por categoría</h2>" + es_hub_rows
    + "<h2>Más en FreeQuota (en inglés)</h2><ul>"
      "<li><a href=\"/\">Directorio completo y buscador</a></li>"
      "<li><a href=\"/alternatives/\">Alternativas gratuitas a servicios "
      "populares</a></li>"
      "<li><a href=\"/compare/\">Comparaciones lado a lado</a></li>"
      "<li><a href=\"/changes/\">Cambios y recortes de niveles "
      "gratuitos</a></li>"
      "<li><a href=\"/methodology/\">Metodología de verificación</a></li>"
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
    free_items = [s for s in items if s.get("has_free_tier")]
    paid_items = [s for s in items if not s.get("has_free_tier")]

    def hub_row_es(s):
        quality = f" · {esc(s['quality_tier'])}" if s.get("quality_tier") else ""
        badge = "" if s.get("has_free_tier") else " · <strong>sin nivel gratuito</strong>"
        return (
            f"<div class='change'><a href='/services/{esc(s['id'])}/' "
            f"hreflang='en' lang='en'>"
            f"<b>{esc(s['name'])}</b></a>{quality}{badge} — "
            f"{esc(trunc(s.get('free_tier'), 140))} "
            "<span>(ficha en inglés)</span></div>"
        )

    body = (
        f"<h1>{esc(HUB_TITLES_ES[slug])}</h1>"
        f"<p class='sub'>{len(free_items)} servicios con un nivel gratuito "
        "real, verificados en las páginas oficiales, ordenados primero los "
        "gratuitos y luego por nivel de calidad (frontier, strong, good)."
        + (f" Otros {len(paid_items)} servicios de esta categoría no tienen "
           "nivel gratuito y se listan aparte, abajo, para comparar."
           if paid_items else "")
        + "</p>"
        + ES_DATA_NOTE
        + "".join(hub_row_es(s) for s in free_items)
    )
    if paid_items:
        body += "<h2>Sin nivel gratuito</h2>" + "".join(
            hub_row_es(s) for s in paid_items)
    body += SPONSOR_SLOT_ES + SUPPORT_LINE_ES
    desc = (
        f"{len(free_items)} opciones gratuitas verificadas: "
        + ", ".join(s["name"] for s in free_items[:5])
    )
    written += write_if_changed(
        SITE / "es" / "best" / slug / "index.html",
        page(HUB_TITLES_ES[slug], desc, body, f"/es/best/{slug}/", lang="es",
             alternates=(("en", f"/best/{slug}/"),
                         ("es", f"/es/best/{slug}/"))),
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
    return name_to_id.get((c.get("service") or "").strip().lower())


sorted_changes = sorted(
    changes,
    key=lambda c: (c.get("date") or "", (c.get("service") or "").lower()),
    reverse=True,
)

change_rows = []
for c in sorted_changes:
    sid = change_service_id(c)
    name = esc(c.get("service"))
    if sid:
        name = f"<a href='/services/{esc(sid)}/'><b>{name}</b></a>"
    else:
        name = f"<b>{name}</b>"
    source = ""
    if safe_https_url(c.get("source_url")):
        source = f" · <a href=\"{esc(safe_https_url(c['source_url']))}\" rel=\"noopener\">source</a>"
    change_rows.append(
        f"<div class='change'><b>{esc(c.get('date'))}</b> · {name} — "
        f"{esc(c.get('summary') or c.get('change') or '')}{source}</div>"
    )
changes_body = (
    "<h1>Free tier changes &amp; cuts</h1>"
    "<p class='sub'>Tracked free-tier changes, newest first. "
    "Subscribe via <a href='/feed.xml'>RSS</a>. See also the "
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
         changes_body, "/changes/"),
)



# ------------------------------------------------------- weekly reports
# Completed ISO weeks only, from verified published changes (never bot
# flags). Latest completed week is published even at zero (honest zero);
# older empty weeks get no page.
_weekly = weekly_reports(
    [{**c, "_date": datetime.strptime(c["date"], "%Y-%m-%d").date(),
      "kind": __import__("weekly_report").classify(c.get("summary") or c.get("change"))}
     for c in changes if c.get("date")],
    today=datetime.now(timezone.utc).date())
weekly_paths = []
for _mon, _sun, _items in _weekly:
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
            source = ""
            if safe_https_url(c.get("source_url")):
                source = (f" · <a href=\"{esc(safe_https_url(c['source_url']))}\" "
                          f"rel=\"noopener\">{'fuente oficial' if _lang=='es' else 'official source'}</a>")
            _rows.append(f"<div class='change'><b>{esc(c.get('date'))}</b> · {name} "
                         f"[{esc(_labels[c['kind']])}] — {esc(c.get('summary') or c.get('change') or '')}{source}</div>")
        _summary = "".join(f"<li>{esc(_labels[t])}: {_counts[t]}</li>"
                           for t in WEEKLY_TYPES if _counts[t])
        if _lang == "es":
            _body = (f"<h1>Cambios de niveles gratuitos: semana {_wid}</h1>"
                     f"<p class='sub'>{_mon} a {_sun}. Solo cambios verificados y "
                     f"publicados, cada uno con su fuente oficial; los avisos del bot "
                     f"sin revisar nunca se publican aquí. Resúmenes en su texto "
                     f"original en inglés.</p>"
                     + (f"<p><strong>{len(_items)} cambios verificados.</strong></p><ul>{_summary}</ul>"
                        if _items else "<p><strong>Cero cambios verificados esta semana.</strong> "
                        "Ese es el conteo honesto.</p>")
                     + "".join(_rows) + SUPPORT_LINE_ES)
            _path = f"/es/changes/weekly/{_wid}/"
            _title = f"Cambios semanales {_wid}"
        else:
            _body = (f"<h1>Free tier changes: week {_wid}</h1>"
                     f"<p class='sub'>{_mon} to {_sun}. Verified published changes "
                     f"only, each with its official source; unreviewed bot flags "
                     f"are never published here.</p>"
                     + (f"<p><strong>{len(_items)} verified changes.</strong></p><ul>{_summary}</ul>"
                        if _items else "<p><strong>Zero verified changes this week.</strong> "
                        "That is the honest count.</p>")
                     + "".join(_rows) + SUPPORT_LINE)
            _path = f"/changes/weekly/{_wid}/"
            _title = f"Weekly free tier changes {_wid}"
        weekly_paths.append((_path, _sun.isoformat()))
        written += write_if_changed(
            SITE / _path.strip("/") / "index.html",
            page(_title, f"{len(_items)} verified free-tier changes, {_mon} to {_sun}, with official sources.",
                 _body, _path, lang=_lang,
                 alternates=(("en", f"/changes/weekly/{_wid}/"),
                             ("es", f"/es/changes/weekly/{_wid}/"))))
for _lang, _path, _title in (("en", "/changes/weekly/", "Weekly free tier change reports"),
                             ("es", "/es/changes/weekly/", "Informes semanales de cambios")):
    _links = "".join(
        f"<li><a href='{'/es' if _lang=='es' else ''}/changes/weekly/{week_id(m)}/'>"
        f"{week_id(m)} ({m} to {su})</a> — {len(it)} "
        f"{'cambios verificados' if _lang=='es' else 'verified changes'}</li>"
        for m, su, it in _weekly)
    _body = f"<h1>{esc(_title)}</h1><ul>{_links}</ul>" + (SUPPORT_LINE_ES if _lang == "es" else SUPPORT_LINE)
    weekly_paths.append((_path, _weekly[0][1].isoformat() if _weekly else latest_verified))
    written += write_if_changed(
        SITE / _path.strip("/") / "index.html",
        page(_title, "Weekly verified free-tier change reports with official sources.",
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
_no_card = sum(1 for s in _free if s.get("card_required") is False)
_card = sum(1 for s in _free if s.get("card_required") is True)
_card_unknown = len(_free) - _no_card - _card
_never_expires = sum(1 for s in _free if s.get("expires") == "never")
_trains_known = [s for s in _free if s.get("trains_on_data_free") is not None]
_trains_yes = sum(1 for s in _trains_known if s["trains_on_data_free"])
_ads_known = [s for s in _free if s.get("ads_free_tier") is not None]
_ads_yes = sum(1 for s in _ads_known if s["ads_free_tier"])
_access = {}
for s in _free:
    _access[s.get("access_type") or "unknown"] = (
        _access.get(s.get("access_type") or "unknown", 0) + 1)
_cat_rows = []
for category in sorted(by_category, key=lambda c: -len(by_category[c]))[:15]:
    members = by_category[category]
    free_n = sum(1 for s in members if s.get("has_free_tier"))
    _cat_rows.append(
        f"<tr><td>{esc(category_label(category))}</td><td>{len(members)}</td>"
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
<li><strong>{len(_free)} of {len(services)} services
({pct(len(_free), len(services))}) have a real free tier.</strong>
The other {len(services) - len(_free)} are listed honestly as having
none — a trial or one-time credit is never counted as a free tier.</li>
<li><strong>No credit card:</strong> {_no_card} free tiers are confirmed
card-free and {_card} require a card; for {_card_unknown} the official
page does not say, so FreeQuota records "not stated" instead of
guessing. Among the {_no_card + _card} where it is stated,
{pct(_no_card, _no_card + _card)} need no card.</li>
<li><strong>Expiry:</strong> {_never_expires} free tiers are recorded as
never expiring; the rest reset, are one-time allowances, carry another
stated expiry, or state none on the official page.</li>
<li><strong>Access:</strong> of the {len(_free)} free tiers,
{_access.get('api', 0)} are API-only, {_access.get('app', 0)} app-only
and {_access.get('both', 0)} offer both.</li>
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
(MIT) from the <a href="/data/">dataset page</a>; methodology is on the
<a href="/methodology/">methodology page</a>.</p>
{SUPPORT_LINE}"""
written += write_if_changed(
    SITE / "statistics" / "index.html",
    page("Free tier statistics",
         f"{len(_free)} of {len(services)} tracked services have a real "
         f"free tier; {_no_card} confirmed card-free. Free-tier "
         "statistics by category, computed from the verified dataset.",
         statistics_body, "/statistics/",
         json_ld=breadcrumb_ld([("Home", "/"),
                                ("Free tier statistics", None)])),
)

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
for c in _events_2026:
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
        f"{esc(c.get('summary') or '')}{source}</div>")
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


rss_items = []
for _mon, _sun, _items in _weekly:
    _wid = week_id(_mon)
    rss_items.append(
        "<item>"
        f"<title>Weekly free tier changes {_wid}: {len(_items)} verified</title>"
        f"<link>{BASE}/changes/weekly/{_wid}/</link>"
        f"<guid isPermaLink=\"false\">weekly-{_wid}</guid>"
        f"<pubDate>{rfc822(_sun.isoformat())}</pubDate>"
        f"<description>{len(_items)} verified published free-tier changes "
        f"{_mon} to {_sun}, each with its official source.</description></item>")
for c in sorted_changes:
    sid = change_service_id(c)
    link = f"{BASE}/services/{sid}/" if sid else (safe_https_url(c.get("source_url")) or BASE + "/changes/")
    summary = c.get("summary") or c.get("change") or ""
    description = summary
    if safe_https_url(c.get("source_url")):
        description += f" Source: {safe_https_url(c['source_url'])}"
    # GUID must be unique per entry: same-day same-service changes used to
    # collide (date+service only), so append a short summary hash.
    digest = hashlib.sha1(
        f"{c.get('date')}|{c.get('service')}|{summary}|{link}".encode()
    ).hexdigest()[:8]
    guid = re.sub(r"[^a-z0-9]+", "-", f"{c.get('date')}-{c.get('service')}".lower()).strip("-") + "-" + digest
    rss_items.append(
        "<item>"
        f"<title>{xml_escape(str(c.get('service') or ''))}: {xml_escape(summary)}</title>"
        f"<link>{xml_escape(link)}</link>"
        f"<guid isPermaLink=\"false\">{xml_escape(guid)}</guid>"
        f"<pubDate>{rfc822(c.get('date'))}</pubDate>"
        f"<description>{xml_escape(description)}</description>"
        "</item>"
    )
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

# ---------------------------------------------------------------- static pages
free_count = sum(1 for s in services if s.get("has_free_tier"))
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

about_body = f"""<h1>About FreeQuota</h1>
<p class="sub">A verified directory of free tiers for AI APIs and developer
services — with the real limits, whether a card is required, and when they
expire.</p>
<p>The dataset currently tracks <strong>{len(services)} services</strong>,
of which <strong>{free_count} have a real free tier</strong> and
{len(services) - free_count} are listed honestly as having none. Every
entry is verified against the official pricing page, and a bot watches
official pages for changes daily where they can be fetched (see the
coverage split in the <a href="/methodology/">methodology</a>).</p>
<p>The dataset is open source under the MIT licence on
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
<h2>What you get</h2>
<ul>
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
50 counted clicks in your first 30 days, the next 30 days in the same
slot are free, automatically. Clicks are counted in aggregate,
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
dated and sourced; open dataset (MIT) with DOI, JSON API and MCP for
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
<li>No other paid placement exists. If a new tier is ever added, it is
written here first, with its trigger, before it is sold.</li>
</ul>
<h2>What we never sell</h2>
<ul>
<li>Ranking, position, score or “#1” anything — in lists, search,
alternatives, compare or the API/MCP.</li>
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
<h2>How to sponsor</h2>
<ol>
<li>Open an issue on <a href="{GITHUB}/issues/new?title=Sponsorship">GitHub</a> with the name, tagline,
link and logo you want on the card. Do not pay yet.</li>
<li>Wait for the sponsorship and copy to be accepted in that issue. If it
is not a fit, you are told before any money moves.</li>
<li>Send 29 USDT (BNB Smart Chain, BEP-20) to the address below and post
the transaction hash in the issue.</li>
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
<h2>Qué recibes</h2>
<ul>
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
mismo espacio son gratis, automáticamente. Los clics se cuentan de forma
agregada, sin duplicar por visitante y día UTC; no se comparte ningún
dato personal.</li>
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
dato con fecha y fuente; datos abiertos (MIT) con DOI, API JSON y MCP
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
<li>No existe otra colocación de pago. Si algún día se añade un nivel,
se escribe aquí primero, con su disparador, antes de venderse.</li>
</ul>
<h2>Qué nunca vendemos</h2>
<ul>
<li>Clasificación, posición, puntuación ni ningún «n.º 1»: en listas,
buscador, alternativas, comparador o la API/MCP.</li>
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
<h2>Cómo patrocinar</h2>
<ol>
<li>Abre un issue en <a href="{GITHUB}/issues/new?title=Sponsorship">GitHub</a> con nombre, frase,
enlace y logo. No pagues todavía.</li>
<li>Espera la aceptación del patrocinio y del texto en ese issue.</li>
<li>Envía 29 USDT (BNB Smart Chain, BEP-20) a la dirección de abajo y
publica el hash de la transacción en el issue.</li>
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
<li><strong>Aggregate counters</strong> per UTC day: pageviews by path and
page type, referrer <em>host only</em> (never the full referring URL),
primary browser language, coarse viewport bucket (mobile/tablet/desktop),
country (coarse, from the network edge), searches and zero-result
searches (normalized text, email/phone-like queries rejected), filter and
feature use, outbound-link hosts, dataset/badge/GitHub clicks, donation
and sponsor funnel steps, sponsor card views/clicks, and error types
(never error messages or stack traces).</li>
<li><strong>Unique and returning visitors, and sessions</strong>, only if
you accept analytics: a first-party random cookie ID
(<code>fq_id</code>, 13 months maximum) and a per-tab session ID. The raw
IDs are never stored on the server — only salted hashes — and are used
solely to count uniques today/7/30 days, new vs returning, sessions,
pages per session and return rate.</li>
<li><strong>IP addresses are never stored raw.</strong> They are processed
transiently and only as a salted hash whose salt rotates daily, for rate
limiting and sponsor-click deduplication.</li>
</ul>
<h2>Consent, DNT and opt-out</h2>
<p>The analytics cookie is set only after you accept the notice. If your
browser sends Do Not Track, or you decline or opt out, no cookie ID is
set and no analytics events are recorded for you. Sponsor card clicks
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
</ul>
<p>Questions or corrections: open an issue on
<a href="https://github.com/Alain314159/freequota">GitHub</a>.</p>"""

privacy_body_es = """<h1>Privacidad</h1>
<p class="sub">Solo analítica propia. Sin huella digital, sin rastreo
entre sitios, sin venta ni cesión de datos.</p>
<h2>Qué se cuenta</h2>
<ul>
<li><strong>Contadores agregados</strong> por día UTC: visitas por ruta y
tipo de página, <em>solo el dominio</em> de procedencia (nunca la URL
completa), idioma principal del navegador, tamaño de pantalla grueso
(móvil/tableta/escritorio), país (grueso, desde el borde de red),
búsquedas y búsquedas sin resultados (texto normalizado, se rechaza lo
que parezca correo/teléfono), uso de filtros y funciones, dominios de
enlaces salientes, clics a datos/insignia/GitHub, pasos del embudo de
donación y patrocinio, vistas/clics de tarjetas de patrocinador y tipos
de error (nunca mensajes ni trazas).</li>
<li><strong>Visitantes únicos y que vuelven, y sesiones</strong>, solo si
aceptas la analítica: una cookie propia con ID aleatorio
(<code>fq_id</code>, máximo 13 meses) y un ID de sesión por pestaña. Los
ID en claro nunca se guardan en el servidor, solo hashes con sal, y se
usan únicamente para contar únicos hoy/7/30 días, nuevos frente a los que
vuelven, sesiones, páginas por sesión y tasa de retorno.</li>
<li><strong>Las IP nunca se guardan en claro.</strong> Se procesan de
forma transitoria y solo como hash con sal que rota a diario, para
límites de ritmo y deduplicación de clics de patrocinador.</li>
</ul>
<h2>Consentimiento, DNT y exclusión</h2>
<p>La cookie de analítica solo se crea si aceptas el aviso. Si tu
navegador envía Do Not Track, o rechazas o te excluyes, no se crea ID ni
se registran eventos de analítica tuyos. Los clics en tarjetas de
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
    "license": "https://opensource.org/licenses/MIT",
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
guess. Dataset MIT-licensed; attribution to FreeQuota appreciated.</p>
<h2>JSON API (v1)</h2>
<ul>
<li><code>GET {WORKER}/api/v1</code> — index + stats</li>
<li><code>GET {WORKER}/api/v1/services?q=llm&amp;category=llm-api&amp;card=false&amp;free=true&amp;limit=20&amp;offset=0</code></li>
<li><code>GET {WORKER}/api/v1/services/&lt;slug&gt;</code> — one service</li>
<li><code>GET {WORKER}/api/v1/categories</code> · <code>/api/v1/changes?limit=20&amp;since=2026-12-01</code> · <code>/api/v1/stats</code></li>
<li><code>GET {WORKER}/api/v1/openapi.json</code> — OpenAPI 3.1</li>
</ul>
<p>Soft limit 120 requests/minute per client; responses cache 1 hour —
please cache too. Example:</p>
<pre>curl "{WORKER}/api/v1/services?q=image&amp;card=false&amp;free=true&amp;limit=5"</pre>
<h2>MCP server (remote, Streamable HTTP)</h2>
<p>Endpoint <code>{WORKER}/mcp</code> — stateless JSON-RPC, no auth.
Tools: <code>buscar_servicios</code>, <code>obtener_servicio</code>,
<code>listar_categorias</code>, <code>cambios_recientes</code>,
<code>estadisticas</code> (all read-only).</p>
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
no lo dice — nunca se adivina. Datos MIT; se agradece atribución a
FreeQuota.</p>
<h2>API JSON (v1)</h2>
<ul>
<li><code>GET {WORKER}/api/v1</code> — índice y estadísticas</li>
<li><code>GET {WORKER}/api/v1/services?q=llm&amp;category=llm-api&amp;card=false&amp;free=true&amp;limit=20&amp;offset=0</code></li>
<li><code>GET {WORKER}/api/v1/services/&lt;slug&gt;</code> — un servicio</li>
<li><code>GET {WORKER}/api/v1/categories</code> · <code>/api/v1/changes?limit=20&amp;since=2026-12-01</code> · <code>/api/v1/stats</code></li>
<li><code>GET {WORKER}/api/v1/openapi.json</code> — OpenAPI 3.1</li>
</ul>
<p>Límite suave de 120 peticiones/minuto por cliente; las respuestas se
cachean 1 hora, cachea tú también. Ejemplo:</p>
<pre>curl "{WORKER}/api/v1/services?q=image&amp;card=false&amp;free=true&amp;limit=5"</pre>
<h2>Servidor MCP (remoto, Streamable HTTP)</h2>
<p>Endpoint <code>{WORKER}/mcp</code> — JSON-RPC sin estado, sin auth.
Herramientas de solo lectura: <code>buscar_servicios</code>,
<code>obtener_servicio</code>, <code>listar_categorias</code>,
<code>cambios_recientes</code>, <code>estadisticas</code>.</p>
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
             alternates=((("en", "/sponsor/"), ("es", "/es/sponsor/")) if slug == "sponsor"
                         else (("en", "/privacy/"), ("es", "/es/privacy/")) if slug == "privacy"
                         else ())),
    )
written += write_if_changed(
    SITE / "es" / "sponsor" / "index.html",
    page("Patrocinar", "Patrocinio fundador de FreeQuota: 3 espacios en rotación, 29 USDT por 30 días, garantía de 50 clics. El pago nunca afecta la clasificación.",
         sponsor_body_es, "/es/sponsor/", lang="es",
         alternates=(("en", "/sponsor/"), ("es", "/es/sponsor/"))),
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

# ---------------------------------------------------------------- 404 + headers
not_found = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Not found | FreeQuota</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="#171221">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css"></head>
<body><div class="wrap" style="text-align:center;padding:64px 16px">
<h1>404</h1><p class="sub">That page does not exist.</p>
<p><a href="/">← Back to FreeQuota</a> · <a href="/services/">All services</a> · <a href="/changes/">Recent free-tier changes</a></p>
</div>{PAGEVIEW_BEACON}</body></html>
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
  Cache-Control: public, max-age=3600
/data/*.csv
  Cache-Control: public, max-age=3600
/data/*.md
  Cache-Control: public, max-age=3600
/app.js
  Cache-Control: public, max-age=300
/styles.css
  Cache-Control: public, max-age=300
/sitemap.xml
  Cache-Control: public, max-age=3600
/feed.xml
  Cache-Control: public, max-age=3600
/llms.txt
  Cache-Control: public, max-age=3600
/llms-full.txt
  Cache-Control: public, max-age=3600
/robots.txt
  Cache-Control: public, max-age=3600
/badge/*.svg
  Cache-Control: public, max-age=604800
/og.png
  Cache-Control: public, max-age=604800
/favicon.svg
  Cache-Control: public, max-age=604800
"""
written += write_if_changed(SITE / "_headers", headers)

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
    "never presented as free tiers. Dataset is MIT-licensed.",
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
    f"- [Methodology]({BASE}/methodology/): how verification works",
    f"- [Dataset downloads]({BASE}/data/): JSON and CSV (MIT)",
    f"- [Badge]({BASE}/badge/): embeddable verified-free-tier badge",
    f"- [Español]({BASE}/es/): Spanish landing and category pages",
    f"- [Sponsor]({BASE}/sponsor/): 3 rotating founding slots, 29 USDT/30 days, 50-click guarantee; payment never affects ranking",
    f"- [Privacy]({BASE}/privacy/): first-party analytics with consent, retention max 13 months, DNT/opt-out",
    "",
    "## Data",
    "",
    f"- [services.json]({BASE}/data/services.json): full dataset",
    f"- [services.csv]({BASE}/data/services.csv): flat table",
    f"- [changes.json]({BASE}/data/changes.json): confirmed changes",
    f"- [RSS feed]({BASE}/feed.xml): free-tier changes",
    f"- [GitHub]({GITHUB}): source, dataset history and corrections",
    "",
    "## For agents",
    "",
    f"- [Developer docs]({BASE}/developers/): JSON API + remote MCP, no auth",
    f"- [API v1](https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1): search/filter services, categories, changes, stats (MIT)",
    f"- [OpenAPI](https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1/openapi.json)",
    f"- MCP endpoint (Streamable HTTP, stateless): https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/mcp — tools buscar_servicios, obtener_servicio, listar_categorias, cambios_recientes, estadisticas",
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
    "MIT; attribution FreeQuota. API/MCP: " + WORKER + "/api/v1 , " + WORKER + "/mcp",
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

# ---------------------------------------------------------------- sitemap
_today = datetime.now(timezone.utc).date().isoformat()
latest_change = min(max((c.get("date") or "" for c in changes), default=latest_verified), _today)
urls = [(BASE + "/", latest_verified), (BASE + "/changes/", latest_change),
        (BASE + "/changes/2026/", latest_change),
        (BASE + "/statistics/", latest_verified),
        (BASE + "/services/", latest_verified),
        (BASE + "/best/", latest_verified),
        (BASE + "/data/", latest_verified),
        (BASE + "/badge/", latest_verified),
        (BASE + "/confidence.html", latest_verified)]
urls += [(BASE + pth, d) for pth, d in weekly_paths]
urls += [(f"{BASE}/best/{slug}/", latest_verified) for slug in HUBS]
urls += [(f"{BASE}/{slug}/", latest_verified)
         for slug in ("methodology", "about", "sponsor", "privacy", "developers")]
urls += [(BASE + "/es/developers/", latest_verified),
         (BASE + "/es/sponsor/", latest_verified),
         (BASE + "/es/privacy/", latest_verified)]
urls += [(f"{BASE}/services/{s['id']}/", s.get("verified_at") or latest_verified)
         for s in services]
urls += [(BASE + "/alternatives/", latest_verified)]
urls += [(f"{BASE}/alternatives/{s['id']}/", latest_verified)
         for s in TOP_ALTERNATIVES]
urls += [(BASE + "/compare/", latest_verified)]
urls += [(f"{BASE}/compare/{compare_slug(a, b)}/", latest_verified)
         for a, b in COMPARE_PAIRS]
urls += [(BASE + "/es/", latest_verified)]
urls += [(f"{BASE}/es/best/{slug}/", latest_verified) for slug in HUBS]
sitemap = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    + "".join(
        f"<url><loc>{xml_escape(u)}</loc>"
        + (f"<lastmod>{xml_escape(d)}</lastmod>" if d else "")
        + "</url>"
        for u, d in urls
    )
    + "</urlset>\n"
)
written += write_if_changed(SITE / "sitemap.xml", sitemap)

print(
    f"services={len(services)} free={free_count} no_free={len(services) - free_count} "
    f"hubs={len(HUBS)} hub_members="
    + ",".join(f"{slug}:{len(hub_items[slug])}"
               f"({sum(1 for s in hub_items[slug] if s.get('has_free_tier'))} free)"
               for slug in HUBS)
    + f" alternatives={len(TOP_ALTERNATIVES)}+index compare={len(COMPARE_PAIRS)}+index"
    + f" es=1+{len(HUBS)}hubs"
    + f" changes={len(sorted_changes)} sitemap_urls={len(urls)}"
    + f" files_written={written} pruned={pruned}"
)
