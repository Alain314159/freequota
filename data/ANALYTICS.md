# Analytics — FreeQuota (free, no new accounts, no spending)

Two complementary, privacy-friendly layers. Neither uses cookies.

## 1. Cloudflare Web Analytics (token obtained 2026-12-18)

Created via the existing `custom.cloudflare` connector
(`cloudflare.py rum-site-create <account> freequota.pages.dev`).
The site token is public by design (it ships in the page HTML):

- Host: `freequota.pages.dev`
- Site token: `aa6c26a72302488187c3aa22e56b210f`
- Site tag: `a4cb225b3b704b219781f4c602f55a22`

Exact snippet for agent B to wire into `site/index.html` before `</body>`
(and any other static page that should count):

```html
<!-- Cloudflare Web Analytics -->
<script defer src="https://static.cloudflareinsights.com/beacon.min.js"
  data-cf-beacon='{"token": "aa6c26a72302488187c3aa22e56b210f"}'></script>
<!-- End Cloudflare Web Analytics -->
```

Dashboard: Cloudflare → Analytics → Web Analytics → freequota.pages.dev.

## 2. Own aggregate counters in the donations Worker

Worker: `https://free-tier-radar-donations.tienda-ul5r2q.workers.dev`
(code in `worker/`, migration `worker/migrations/0002_analytics.sql`;
the handler also creates the table lazily, so no manual D1 step is required
before the next Worker deploy).

- `POST /api/event` — body JSON (sent as `text/plain` to stay CORS-simple):
  `{"type":"pageview","path":"/services/x/"}` ·
  `{"type":"search","query":"free llm"}` ·
  `{"type":"search_zero","query":"no such thing"}`
  Paths/queries are normalized server-side (lowercase, capped, path depth ≤ 3,
  query ≤ 60 chars, email/phone-like queries rejected). Stored: one aggregate
  counter per (UTC day, type, normalized key) in D1. **No cookies, no IP
  addresses, no user agents, no PII.** Rate limit: 60 events/min per hashed IP,
  kept only in isolate memory.
- `GET /api/stats` — JSON totals: `totals`, `today`, `top_paths`,
  `top_searches`, `top_zero_searches` (top 20 each), `daily_pageviews_30d`.

Site wiring (agent B already has `ANALYTICS_URL` + `track()` in `site/app.js`;
the payload shape above matches it). Minimal standalone equivalent:

```html
<script>
const FQ_ANALYTICS = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/event";
const fqTrack = (type, extra) => fetch(FQ_ANALYTICS, { method: "POST", mode: "cors",
  keepalive: true, headers: { "Content-Type": "text/plain" },
  body: JSON.stringify(Object.assign({ type, path: location.pathname }, extra || {})) }).catch(() => {});
fqTrack("pageview");
// on search submit:      fqTrack("search", { query: q });
// on zero-result search: fqTrack("search_zero", { query: q });
</script>
```

## 3. Badge endpoints (same Worker)

- `GET /badge/<service-id>.svg` — live badge: green `free tier | verified
  YYYY-MM-DD`, red `free tier | none`, 404 grey for unknown ids. Data bundled
  from `data/services.json` by `scripts/export_dataset.py`
  (`worker/src/services-badge.js`); re-run the exporter + redeploy the Worker
  to refresh dates.
- Static badge + embed instructions: https://freequota.pages.dev/badge/
  (`site/badge/`).

## Deploy note

Nothing here is deployed yet. Next Worker deploy activates `/api/event`,
`/api/stats` and `/badge/*.svg`; the Pages deploy publishes `/badge/`,
`/data/services.csv` and `/data/schema.md`.
