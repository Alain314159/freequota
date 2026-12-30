# FreeQuota commercial steps — round C (2026-12-29)

None of these buys ranking, inclusion, verdict, link value, or faster/
slower publication of verified data changes. Basic data updates and
corrections are always free and never delayed by payment. Fulfilment:
GitHub issue first, acceptance before payment, USDT on BNB Smart Chain
(BEP-20) to the sponsor address. Logic: `worker/src/sponsor-steps.js`,
tests: `worker/test/sponsor-steps.test.js`. Public terms EN/ES on
`/sponsor/` and `/es/sponsor/` (note: port into `scripts/gen_pages.py`
sponsor bodies when that file's current owner merges — sponsor pages
are generated).

- Fast-track review: 9 USDT one-time, new listing submission only, same
  criteria as free queue, 48 h decision SLA, full refund to sending
  address if rejected OR SLA missed.
- Category sponsor: 19 USDT / 30 days, 1 labelled slot per /best/
  category (6), outside the list, rel="sponsored nofollow noopener".
  Rendering on category/service pages pending analytics.js/gen_pages
  owner integration; do not sell a category until its card renders.
- Relaunch: 15 USDT one-time, only within 30 days after a verified
  published free-tier change; labelled changes-feed + newsletter
  mention. Pending flags never qualify.
- Verified coupon/offer: 19 USDT / 90 days, labelled Offer block with
  code, expiry, checked date from official page; expired/false removed.
- CPA/affiliation: only with adjacent disclosure (EN/ES text in
  sponsor-steps.js) + rel="sponsored nofollow noopener"; commission
  never changes order/limits/verdicts. No CPA link is live yet.
