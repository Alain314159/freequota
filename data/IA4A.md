# IA4 A — contradictions, badge, generosity, watch window, payments Worker, CC BY, HN/SE, CT, vantages, ambiguity

Generated data: `data/ia4a.json` via `python3 scripts/ia4a.py` (read-only; findings for human review, nothing auto-corrected).

## Intra-service contradictions
Rules cross structured fields against the service's own quota/notes text: card false vs "payment method required", card true vs "no card", free tier vs trial-only text, never-expires vs trial text, benchmark/regions without source, expired-but-free, future verification date. Counts and evidence snippets in `ia4a.json`. A hit is a review flag, not proof — text can describe a different plan; a human checks the official page before any edit.

## Official badge vs provider seal
- Official badge eligibility (computed): verified within 90 days against a source on the same domain as the service URL.
- Provider-confirmed seal (existing, `worker/src/trust.js`): claim with proven domain + current reconfirmation; says "provider-confirmed <date>", never "verified".
- Neither is sold; neither changes ranking, inclusion or recorded limits.

## Generosity audit
Distribution, coverage and the card-unknown sensitivity (5/20, between no-card 20 and card 0) in `ia4a.json`. Score ships with coverage; low-coverage scores must not be compared as if equal. Formula: `data/TRAP-FIELDS-METHODOLOGY.md`.

## Post-change watch window
Services with an accepted change in the last 14 days are listed with a recheck-due date (change + 14d): limits often move again right after a change. Rechecks go through the normal official-source queue; no autopublish.

## Separate payments Worker (design, not deployed)
Split money handling out of the main Worker so a payments bug cannot take down data/API, and vice versa:
- `freequota-payments` Worker: donation pledges/claims, sponsor orders, click-guarantee counting. Own D1 (`freequota-payments`), own secrets, own cron.
- Main Worker keeps: dataset API/MCP, badges, analytics, follow/newsletter/claim/account.
- Contract: payments Worker exposes read-only `GET /status` (slots, guarantee) consumed by the site; main Worker never holds payment secrets. Sponsor card rendering stays client-side from that status.
- Migration order: create payments D1 + copy tables, dual-read, flip site status URL, then remove payment routes from main Worker. Rollback = flip URL back. No payment behaviour changes during the split; prices/guarantee unchanged.
- Not deployed in this round: needs its own deploy + live verification batch.

## Dataset licence: CC BY 4.0
Code stays MIT (`LICENSE`). The dataset (`data/services.json`, CSV/schema exports, history/changes) is additionally offered under **CC BY 4.0**: reuse with attribution "FreeQuota by zorvanx — https://freequota.pages.dev". See `data/DATASET-LICENSE.md`. Facts themselves are not copyrighted; CC BY covers the compilation/selection. Existing MIT grant is not revoked.

## HN / Stack Exchange (prepared, not sent)
- Show HN: only Alain's own text (standing rule); draft exists in `data/SHOW-HN-DRAFT.md`, suggested 12–14 Jan 2027. Nothing posted by Muse.
- Stack Exchange: prepare answers only where a real question asks for free-tier limits, disclose affiliation (zorvanx/FreeQuota), link the specific service page with verified date, never astroturf. No accounts created, nothing posted in this round.

## CT-style log
`ia4a.json: ct_log` — append-only SHA-256 hash chain over the 111 accepted changes (Certificate-Transparency style). Recompute in date order; head must match. Tampering with any past change breaks the head. Publish head in weekly report so third parties can pin it.

## Vantages (prepared, not live)
Before accepting region/card claims, fetch the official page from at least two vantages (Cloudflare colo + a second region) and record vantage + date per evidence item. Disagreement between vantages = publish as conflict, never pick silently. Not live: single-vantage today, declared as such.

## Ambiguity / missing fields
Census in `ia4a.json`: missing-or-unknown per field (card 293/628 is the big one) and ambiguous quota terms (unlimited/unpublished/varies/fair use…). Rule: missing = not stated on the official page, never inferred; ambiguous terms keep the exact quote and source link.
