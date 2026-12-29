# Newsletter + claim-your-listing — integration (Task C, 2026-12-29)

Modules implemented and unit-tested, **not yet wired**: nothing below is
live until the parent does the integration steps. No commit was made.

- `worker/src/newsletter.js` — weekly digest, double opt-in, outbox.
- `worker/src/claim.js` — free claim by domain verification, completeness
  badge, 1-click reconfirm, owner report, correction suggestions.
- `worker/test/newsletter-claim.test.js` — 10 tests, all passing
  (`cd worker && node --test test/newsletter-claim.test.js`).

## Policy baked into the code (do not weaken in integration)

Newsletter (no spam):

- `consent: true` required; nothing is sent before the confirmation
  click (double opt-in); confirmation re-sends throttled to 1 per
  15 min per address; unconfirmed rows pruned after 30 days.
- At most **one issue per ISO week**, built only for the last completed
  week, and **zero email in a week with zero verified changes**.
  Flagged/unverified changes never appear (`isAlertableChange` reuse);
  every entry links its official source. No ads, no paid placement.
- Optional category filter + `en`/`es` locale per subscriber.
- One-click unsubscribe (GET link and `List-Unsubscribe-Post` POST)
  deletes the subscriber row and its queued mail. Unknown tokens also
  return success, so links never leak who is subscribed.
- Sending is outbox-only (Himalaya), exactly like follow alerts. The
  Worker never sends mail itself. Admin stats are counts only, never
  an address list.

Claim (free, never sells ranking/verified):

- Three proofs of control of the **service's own domain** (hosts of
  `url`/`source_url` + their registrable domains; lookalikes rejected):
  DNS TXT `freequota-claim=<token>` at `_freequota-claim.<domain>`
  (apex also checked, via DNS-over-HTTPS), an inbox on that domain
  (confirmation link mailed to it), or the completeness badge /
  `freequota-claim` meta embedded on an https page of that domain
  (final URL after redirects re-checked, fail closed).
- Any `payment`/`amount`/`boost`/`rank`/`sponsored`/`featured` field in
  a claim request is rejected: claiming buys no ranking, order, score
  or "verified" wording. The existing free-tier `verified <date>`
  badge stays tied to FreeQuota's own check of the official page.
- Completeness badge says `owner-claimed · NN% complete` **only** after
  verification passed and the claim is inside its reconfirm window
  (90 days + 30 days grace, then `claim stale`); otherwise `unclaimed`.
  It never says "verified". Completeness itself (tagline, free_tier,
  card_required known, expires, paid_from, url, source_url,
  access_type, category, verified_at ≤ 90 days) is identical claimed
  or not.
- First verified claim wins; other pending claims are superseded.
  Pending claims expire in 7 days. Owner token shown once, hashed at
  rest; reconfirm link rotates on use. Admin `revoke` is the dispute
  path.
- Owner report: completeness + missing-field fixes, listing facts,
  recent verified changes, aggregate-only counters (pageviews/badge
  fetches 30d, active followers — read from existing tables when
  present, `null` when absent), suggestion history, ranking note.
- Owner correction suggestions are stored `pending_review` with a
  required https official `source_url`; nothing auto-edits the
  dataset, ranking or badges. Review them like any other correction.

## Integration step 1 — routes in `worker/src/index.js` (parent)

Add imports and two router lines before the final 404 JSON. Note:
`/api/claim` already exists (donation claim) — service claims live
under `/api/service-claim/*` on purpose; do not merge them.

```js
import { handleNewsletter, queueWeeklyIssue } from "./newsletter.js";
import { handleClaim } from "./claim.js";
```

Inside `fetch`, after the follow routes:

```js
      const nl = await handleNewsletter(req, env);
      if (nl) return nl;
      const cl = await handleClaim(req, env);
      if (cl) return cl;
```

Also add the new endpoints to the root JSON `endpoints` list, and in
`poll(env)` (existing 5-minute cron) queue the weekly issue — dedupe
makes every tick safe, it queues at most once per subscriber/week:

```js
  await queueWeeklyIssue(env).catch(e => console.error("newsletter", e.message));
```

Routes provided:

| Route | Auth | Purpose |
|---|---|---|
| `POST /api/newsletter/subscribe` | consent | `{email, consent:true, categories?, locale?, website?}` (honeypot) → `pending_confirmation` |
| `GET /api/newsletter/confirm?token=` | token | activates (double opt-in) |
| `GET\|POST /api/newsletter/unsubscribe?token=\|d=` | token/signed | one-click, deletes row |
| `GET\|POST /api/newsletter/outbox` | admin | Himalaya dispatch (like follow outbox) |
| `POST /api/newsletter/queue-weekly` | admin | manual queue trigger (cron does it too) |
| `GET /api/newsletter/stats` | admin | counts only |
| `POST /api/service-claim/start` | consent | `{service_id, method, contact_email, domain?, page_url?, consent:true}` |
| `POST /api/service-claim/verify` | claim token | DNS TXT / badge embed check → `owner_token` once |
| `GET /api/service-claim/email-confirm?token=` | token | email-domain activation |
| `GET /api/service-claim/reconfirm?token=` / `POST` + owner token | token | 1-click, rotates link |
| `GET /api/service-claim/report?service_id=` | `X-Owner-Token` | owner report data |
| `POST /api/service-claim/suggest` | `X-Owner-Token` | correction suggestion → review |
| `GET /api/service-claim/status?service_id=` | public | claimed?, completeness, embed snippet (no email) |
| `GET /api/service-claim/badge/<id>.svg` | public | completeness badge |
| `GET\|POST /api/service-claim/outbox` | admin | Himalaya dispatch |
| `POST /api/service-claim/revoke` | admin | dispute path `{claim_id}` |

Tables (`newsletter_subscribers`, `newsletter_outbox`,
`service_claims`, `claim_outbox`, `claim_suggestions`) are created
lazily by the modules, same as follows/sponsors. Optional belt-and-
braces migration: the exact DDL is exported as `NEWSLETTER_DDL` /
`CLAIM_DDL` from the modules — paste into
`worker/migrations/0006_newsletter_claim.sql` if desired. No new
secrets: admin endpoints reuse `SPONSOR_ADMIN_SECRET`, signed
unsubscribe links reuse `ANALYTICS_SALT` (set it if not already).

## Integration step 2 — mail dispatch (parent, scripts/)

Extend `scripts/follow_dispatch.py` (or clone it) to also drain:

- `GET /api/newsletter/outbox` and `GET /api/service-claim/outbox`
  with `X-Admin-Secret`, send each item via Himalaya from the same
  From address, then `POST` `{"sent_ids":[...]}` back.
- Payloads already contain `to`, `subject`, `body`. For newsletter
  items also set headers `List-Unsubscribe: <unsubscribe_url>` and
  `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (payload flags
  this with `list_unsubscribe_post: true`), same as follow alerts.
- Run it on the same schedule as the follow dispatch. The weekly
  issue is queued by the Worker cron on/after Monday UTC; dispatch
  latency only delays, never duplicates (outbox status + UNIQUE
  subscriber/week).

## Integration step 3 — pages (parent, site/ via gen_pages)

1. Newsletter form (home + `/changes/` + footer, EN/ES): email input,
   unchecked consent checkbox with exact text "One email a week at
   most, only when verified free-tier changes were published.
   Unsubscribe in every issue.", optional category multi-select,
   hidden honeypot field named `website`. POST to
   `/api/newsletter/subscribe`; show the `note` from the response.
   Never pre-check consent; never subscribe from any other flow.
2. Claim page (`/claim/` + ES): service picker, method choice with
   plain instructions per method (TXT record name/value from the
   start response, domain inbox, badge embed snippet), consent
   checkbox ("claim contact + reconfirmation mail only"), and the
   free/no-ranking-effect note verbatim. After verify, show the
   owner token once with a copy button and a save-it warning.
3. Service pages: completeness badge image
   (`/api/service-claim/badge/<id>.svg`) + "Claim this listing (free)"
   link; owner-claimed state comes from `/api/service-claim/status`.
   Keep it visually separate from the verified free-tier badge so the
   two meanings never blur.
4. Privacy page (EN/ES): add newsletter (email stored only with
   consent, deleted on unsubscribe, unconfirmed deleted in 30 days,
   no tracking pixels) and claim (contact email for claim/reconfirm
   only, domain + method public, suggestions reviewed by a human).

## Verification checklist before announcing

- `cd worker && node --test test/` — whole suite green, not only the
  new file.
- Deploy Worker, then live-check with a throwaway address: subscribe →
  confirmation arrives via Himalaya → confirm → admin
  `queue-weekly` after a week with changes queues exactly one issue →
  unsubscribe link and one-click POST both delete.
- Claim a listing you control (e.g. a test service entry or your own
  domain service) by each method; confirm badge flips to
  `owner-claimed` only after verification, report needs the owner
  token, and a second claim gets 409.
- Confirm no page/copy anywhere implies claim or newsletter affects
  ranking, scores or the verified badge.

## Known limits (honest)

- DNS check uses Cloudflare DoH only; a TXT record visible elsewhere
  but not yet there fails closed with a propagation hint — retry works.
- Badge-embed check reads up to 512 KB of HTML; JS-rendered badges
  won't be seen (meta marker is the fallback).
- Registrable-domain logic covers common multi-label suffixes
  (`co.uk`, `com.au`, …), not the full public-suffix list; exotic
  suffixes may need the exact host, which is always acceptable.
- Owner-token recovery is manual (admin revoke + re-claim) by design;
  there is no password/account system to attack.
