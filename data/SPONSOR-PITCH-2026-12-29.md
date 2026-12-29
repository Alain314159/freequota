# Founding sponsor pitch — prepared 2026-12-29, DO NOT SEND today

Follow-up date: **2027-01-05** (7 days after the 2026-12-29 badge outreach).
Send only via Himalaya, signed zorvanx, AI assistance disclosed. Reuse the
verified official addresses from the badge outreach sent mail — do not
guess new addresses. One follow-up per service, no second chase.

## Candidates (the 10 badge-outreach services, first)

1. Honeybadger
2. Umami
3. Upstash
4. Kinde
5. ImageKit
6. Tavily
7. Fillout
8. Logto
9. Northflank
10. alwaysdata

## Subject

FreeQuota founding sponsor: 29 USDT/30 days, 50-click guarantee

## Body (personalise the first line with their verified free tier)

Hi [team],

Following up on the verified free-tier badge I sent last week: [Service]
is listed on FreeQuota (https://freequota.pages.dev), a directory of 628
AI/developer services whose free tiers are re-checked daily against
official pages, with the real limits, card requirement and expiry.

We are opening 3 rotating founding sponsor slots for businesses —
separate from donations. One slot is 29 USDT for 30 days and includes:

- a clearly labelled Sponsored card (logo, name, one factual tagline,
  one link) rotating on the homepage, Spanish homepage and category pages;
- a 50-click guarantee: fewer than 50 counted clicks in the first
  30 days and the next 30 days in the same slot are free, automatically;
- logo and link on the sponsors page and in the GitHub README, a
  permanent founding-sponsor archive entry, and a mention in the
  changes feed when the period starts;
- an aggregate views/clicks/pageviews report at the end of the period;
- the 29 USDT founding price locked for 6 months for the first three
  sponsors.

Payment never affects ranking, inclusion, recorded limits or
verification — that is the point of the directory, and the card is
labelled and outside the service lists. Full terms:
https://freequota.pages.dev/sponsor/

If it is a fit, reply here or open the GitHub issue linked on that page
with the name, tagline, link and logo you would want. Copy is approved
before any payment; if the card is not displayed within 7 days of
confirmed payment, the full amount is refunded.

— zorvanx (FreeQuota maintainer; built with AI assistance, entries
verified against official pages)

## Ops checklist when a sponsor accepts

1. Approve copy manually (factual, checkable, no superlatives).
2. Admin register: `POST /api/sponsor/register` with `copy_approved:true`,
   name/tagline/link/logo_url (logo file committed to `site/sponsors/`
   for the card; https logo URL is used in README/archive text).
   Rotate `SPONSOR_ADMIN_SECRET` and use it in the same process — nobody
   knows the current value outside the Worker.
3. Give the sponsor the one-time `confirm_token`; payment of exactly
   29 USDT (BEP-20) is confirmed automatically on-chain, excluded from
   donations/donors wall.
4. `POST /api/sponsor/live` when the card is deployed; 30 days start then.
5. Add the sponsor to `data/sponsors.json` (name, link, logo_url, period),
   regenerate README, add the changes-feed mention, deploy site.
6. Guarantee/extension is automatic in the Worker (cron + status);
   verify with `GET /api/sponsor/report?sponsor_id=<id>` (admin) and send
   the aggregate report at period end. Manual extension if ever needed:
   `POST /api/sponsor/extend` — it is recorded in the registry row.
