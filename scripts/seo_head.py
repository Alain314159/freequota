#!/usr/bin/env python3
"""Shared SEO head for secondary pages (cycle16).

One classification, enforced by scripts/test_gen_pages_seo.py:
indexable secondary pages carry description + canonical + Open Graph +
hreflang pairs with x-default and appear in a sitemap segment;
noindex pages (jobs, review-console) carry robots noindex,follow and
appear in no sitemap. Generators must not hand-roll heads again.
"""
import html

BASE = "https://freequota.pages.dev"


def esc(x):
    return html.escape(str(x or ""), quote=True)


def seo_head(title, description, path, lang="en", alternates=(),
             indexable=True):
    """Meta block (no <title>; caller keeps its own title format).

    alternates: (hreflang, path) pairs; the English one doubles as
    x-default. An English-only indexable page gets x-default=self.
    """
    desc = str(description or "")[:160]
    url = BASE + path
    parts = [
        f'<meta name="description" content="{esc(desc)}">',
        '<meta name="theme-color" content="#171221">',
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        f'<link rel="canonical" href="{esc(url)}">',
    ]
    for code, alt_path in alternates:
        parts.append(
            f'<link rel="alternate" hreflang="{esc(code)}" '
            f'href="{esc(BASE + alt_path)}">')
    en_path = next((p for code, p in alternates if code == "en"), None)
    if en_path:
        parts.append(
            f'<link rel="alternate" hreflang="x-default" '
            f'href="{esc(BASE + en_path)}">')
    elif indexable and lang == "en" and not alternates:
        parts.append(
            f'<link rel="alternate" hreflang="x-default" href="{esc(url)}">')
    if not indexable:
        parts.append('<meta name="robots" content="noindex,follow">')
    parts += [
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:url" content="{esc(url)}">',
        '<meta property="og:site_name" content="FreeQuota">',
        f'<meta property="og:image" content="{BASE}/og.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="FreeQuota — verified '
        'free tiers for AI APIs and developer services">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(desc)}">',
        f'<meta name="twitter:image" content="{BASE}/og.png">',
    ]
    return "".join(parts)
