# FreeQuota — readiness audit (2026-12-18)

Checked live (curl) + code: home, /es/, sponsor, methodology, about, badge,
changes, feed.xml, sitemap (682 URLs), robots, alternatives, compare, hubs,
service page, dataset CSV/schema, 404, canonical, viewport, CSP headers,
worker health/stats/donors/badge. Dataset live: 627 services.

## Blockers (fix before announcing)
1. **CSP blocked analytics + donations worker** — `connect-src 'self'` and
   script-src excluded Cloudflare beacon and workers.dev; badge images too.
   FIXED in repo (`site/_headers`), needs Pages redeploy to go live.
2. **Donation name form + donors wall not wired in home UI** — worker
   /api/pledge, /api/claim, /api/donors live and healthy, but index.html only
   has presets + address copy. Donations work; automatic public name does not
   yet from the site. Wire form+wall or don't promise it at launch.
3. **Pages redeploy pending** for latest build + CSP fix (parent deploy).

## Nice-to-have (free, post-launch ok)
- /data/ index page (files live, directory 404s).
- Real-browser/mobile test (only curl+code checked; viewport present).
- E2E donation test ~2–3 USDT; Healthchecks lag alert.
- Chegg/ElevenLabs uncertain flags; Dora decision; TurboScribe manual review.
- Search Console submission; OG image check on social debuggers.
- Adsterra only at 5–10k pv/mo; domain/sponsor outreach need Alain's yes/money.

## Verified OK
All main routes 200; real 404; canonical freequota.pages.dev; robots+sitemap;
RSS; /es/; alternatives/compare indexes; badge SVG live; analytics stats
endpoint live (aggregate, no PII); worker cron cursor advancing; donors
endpoint 200 (0 donations); security headers present.

## Next step
Redeploy Pages (CSP+latest) → wire donation form/wall → soft free launch
(dev.to/Reddit; Show HN written by Alain, mid-January per growth playbook).
No spending, no domain required.
