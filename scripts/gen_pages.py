#!/usr/bin/env python3
"""Generate the static service/hub/change/info pages, RSS, sitemap,
_headers and 404.html for FreeQuota from data/*.json.

Run from anywhere:  python3 scripts/gen_pages.py
Only writes under site/ (generated pages + feed.xml + sitemap.xml +
_headers + 404.html). Never touches site/index.html, app.js or styles.css.
"""
import html
import json
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
# TODO(domain): buy freequota.dev and point BASE/canonical/sitemap there; pages.dev stays until then.
BASE = "https://freequota.pages.dev"
GITHUB = "https://github.com/Alain314159/freequota"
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


def page(title, desc, body, path):
    """Full HTML page with canonical + Open Graph + Twitter meta."""
    desc = trunc(desc, 160)
    url = BASE + path
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | FreeQuota</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(url)}">
<meta property="og:site_name" content="FreeQuota">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<link rel="alternate" type="application/rss+xml" title="FreeQuota — free tier changes" href="/feed.xml">
<link rel="stylesheet" href="/styles.css"></head>
<body><div class="wrap"><header style="padding:24px 0"><a href="/">← FreeQuota</a></header>
{body}
<footer>Verified against official pages · <a href="/methodology/">Methodology</a> · <a href="/about/">About</a> · <a href="/sponsor/">Sponsor</a> · <a href="/changes/">Changes</a> · <a href="/feed.xml">RSS</a> · <a href="{GITHUB}">Dataset on GitHub (MIT)</a></footer>
</div></body></html>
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


def category_label(category):
    return (category or "service").replace("-", " ").replace("ai", "AI")


def breadcrumb(s):
    slug = service_hub.get(s["id"])
    if slug:
        middle = f'<a href="/best/{slug}/">{esc(HUBS[slug][1])}</a>'
    else:
        middle = esc(category_label(s.get("category")))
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
        ("Expires", s.get("expires")),
        ("Free models", s.get("free_models")),
        ("Paid unlocks", s.get("paid_models")),
        ("Paid from", s.get("paid_from")),
        ("Benchmark", s.get("benchmark")),
        ("Quality tier", s.get("quality_tier")),
        ("Best for", s.get("best_for")),
        ("Regions", s.get("regions")),
        ("Context window", s.get("context_window")),
        ("Access", s.get("access_type")),
        ("Category", category_label(s.get("category"))),
        ("Specialty", s.get("specialty")),
        ("Commercial use on free tier", yes_no(s.get("commercial_use_free"))),
        ("Trains on free-tier data", yes_no(s.get("trains_on_data_free"))),
        ("Ads on free tier", yes_no(s.get("ads_free_tier"))),
        ("Watermark on free tier", yes_no(s.get("watermark_free"))),
        ("Notes", s.get("notes") or s.get("decision_notes")),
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
        alt_html = (
            f'<section id="alternatives"><h2>Alternatives to {esc(s["name"])}</h2>'
            f"<ul>{items}</ul></section>"
        )

    body = (
        breadcrumb(s)
        + f"<h1>{esc(h1)}</h1><p class='sub'>{esc(s.get('tagline'))}</p>"
        + banner + table
        + f"<p>{' · '.join(source_bits)}</p>"
        + alt_html
    )
    written += write_if_changed(
        SITE / "services" / s["id"] / "index.html",
        page(title, desc, body, f"/services/{s['id']}/"),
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
    desc = (
        f"{len(free_items)} verified free options: "
        + ", ".join(s["name"] for s in free_items[:5])
    )
    written += write_if_changed(
        SITE / "best" / slug / "index.html",
        page(title, desc, body, f"/best/{slug}/"),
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
    "Subscribe via <a href='/feed.xml'>RSS</a>.</p>"
    + "".join(change_rows)
)
written += write_if_changed(
    SITE / "changes" / "index.html",
    page("Free tier changes 2026",
         "Tracked free-tier cuts and changes, newest first, with sources.",
         changes_body, "/changes/"),
)


def rfc822(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        dt = datetime.now(timezone.utc)
    return format_datetime(dt)


rss_items = []
for c in sorted_changes:
    sid = change_service_id(c)
    link = f"{BASE}/services/{sid}/" if sid else (safe_https_url(c.get("source_url")) or BASE + "/changes/")
    summary = c.get("summary") or c.get("change") or ""
    description = summary
    if safe_https_url(c.get("source_url")):
        description += f" Source: {safe_https_url(c['source_url'])}"
    guid = re.sub(r"[^a-z0-9]+", "-", f"{c.get('date')}-{c.get('service')}".lower()).strip("-")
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
    f"<lastBuildDate>{last_build}</lastBuildDate>"
    + "".join(rss_items)
    + "</channel></rss>\n"
)
written += write_if_changed(SITE / "feed.xml", feed)

# ---------------------------------------------------------------- static pages
free_count = sum(1 for s in services if s.get("has_free_tier"))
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
it. Recent free-tier cuts and changes are tracked on the
<a href="/changes/">changes page</a> and in the
<a href="/feed.xml">RSS feed</a>.</p>
<h2>Support</h2>
<p>FreeQuota is free and carries no paywall. If it saved you from a
surprise bill or a dead free tier, you can support its maintenance:</p>
{donation_block}
<p>Businesses can also <a href="/sponsor/">sponsor the radar</a>.</p>"""

sponsor_body = f"""<h1>Sponsor FreeQuota</h1>
<p class="sub">Founding sponsorship: <strong>29 USDT for 30 days</strong>.</p>
<p>FreeQuota is a verified directory of {len(services)} AI and
developer services, checked against official pages and watched daily
by a bot where those pages can be fetched.
Sponsorship keeps that verification work going.</p>
<h2>What sponsorship is — and is not</h2>
<ul>
<li>A founding sponsorship costs <strong>29 USDT for 30 days</strong>,
paid in USDT on BNB Smart Chain (BEP-20) to the address below.</li>
<li>Sponsored placement is always <strong>clearly labelled</strong> as
sponsored.</li>
<li><strong>Paid placement never affects ranking.</strong> It does not
change a service's position in any list, its recorded limits, its
free-tier status, or how it is verified. Rankings follow the
<a href="/methodology/">methodology</a> only.</li>
<li>Sponsorship does not buy inclusion: a service is listed only if it
belongs in the dataset and can be verified against an official page.</li>
</ul>
<h2>How to sponsor</h2>
<p>Open an issue on <a href="{GITHUB}">GitHub</a> saying you want the
founding sponsorship, then send 29 USDT (BNB Smart Chain, BEP-20) to:</p>
{donation_block}
<p>Not a business? A plain donation to the same address also helps, in any
amount.</p>"""

for slug, title, desc, body in [
    ("methodology", "Methodology",
     "How FreeQuota verifies free tiers against official pages, what the daily bot flags, and how ranking works.",
     methodology_body),
    ("about", "About",
     f"FreeQuota tracks {len(services)} services, {free_count} with a real free tier, verified against official pages.",
     about_body),
    ("sponsor", "Sponsor",
     "Founding sponsorship of FreeQuota: 29 USDT for 30 days. Paid placement never affects ranking.",
     sponsor_body),
]:
    written += write_if_changed(
        SITE / slug / "index.html", page(title, desc, body, f"/{slug}/")
    )

# ---------------------------------------------------------------- 404 + headers
not_found = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Not found | FreeQuota</title>
<meta name="robots" content="noindex">
<link rel="stylesheet" href="/styles.css"></head>
<body><div class="wrap" style="text-align:center;padding:64px 16px">
<h1>404</h1><p class="sub">That page does not exist.</p>
<p><a href="/">← Back to FreeQuota</a> · <a href="/changes/">Recent free-tier changes</a></p>
</div></body></html>
"""
written += write_if_changed(SITE / "404.html", not_found)

# CSP compatible with the actual site: same-origin app.js/styles.css and
# data/*.json fetches; inline style attributes and the inline copy-button
# handler + JSON-LD block in index.html need 'unsafe-inline'; service
# favicons come from Google's favicon service (www.google.com, served via
# *.gstatic.com); the header icon is a data: URI.
headers = """/*
  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://www.google.com https://*.gstatic.com; connect-src 'self'; font-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
/data/*
  Cache-Control: public, max-age=3600
"""
written += write_if_changed(SITE / "_headers", headers)

# ---------------------------------------------------------------- sitemap
latest_verified = max((s.get("verified_at") or "" for s in services), default="")
latest_change = max((c.get("date") or "" for c in changes), default=latest_verified)
urls = [(BASE + "/", latest_verified), (BASE + "/changes/", latest_change)]
urls += [(f"{BASE}/best/{slug}/", latest_verified) for slug in HUBS]
urls += [(f"{BASE}/{slug}/", latest_verified)
         for slug in ("methodology", "about", "sponsor")]
urls += [(f"{BASE}/services/{s['id']}/", s.get("verified_at") or latest_verified)
         for s in services]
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
    + f" changes={len(sorted_changes)} sitemap_urls={len(urls)} files_written={written}"
)
