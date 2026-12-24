# FreeQuota — Conversion audit: donations / sponsor (2026-12-24)

Scope: read-only. Live checks 2026-12-24: `/api/health` ok; `/api/donors` = `{"donors":[],"total_usdt":"0.000000","donations":0}`; `/api/stats` = 67 pageviews, all path `/`, today 1. No pledge/claim created, no crypto sent. Skills used: `checkout-ux` (cut fields, total before pay, trust next to pay, errors beside field), `page-cro` (one primary goal, CTA at decision points, no invented lift at low traffic), `pricing-page` (reduce uncertainty, FAQ/objections, risk reduction).
Labels: **[DEFECT]** = confirmed in code/live. **[OPINION]** = practice-based hypothesis, unproven at 67 visits — do not A/B test yet; fix defects, measure funnel, test only after traffic.

Baseline honesty: 67 visits / 0 donations cannot distinguish "flow broken" from "no audience yet". The binding constraint is traffic + measurability, not preset values. Everything below is ordered accordingly.

## Confirmed defects (12)

### D1. Funnel is unmeasurable — no donation/sponsor events, generated pages uncounted [DEFECT, P0]
- `worker/src/lib.js:37` — `EVENT_TYPES = pageview|search|search_zero` only. No `support_view`, `preset_click`, `pledge_ok/fail`, `copy_address`, `copy_amount`, `claim_ok/fail`, `sponsor_click`.
- `site/app.js:1248` sends pageview only from homepage app; generated pages (628 service, best, sponsor, about, es) load neither `app.js` nor the Cloudflare beacon (beacon only `site/index.html:110-112`; `scripts/gen_pages.py` `page()` emits no beacon). Live proof: stats `top_paths` = only `/` ×67 — sponsor/service visits are invisible, so sponsor demand can never be evidenced to a prospect.
- Fix (minimal): add event types `support_view|pledge_ok|pledge_fail|copy_address|copy_amount|claim_ok|claim_fail|sponsor_view` to the allowlist (key = fixed label, no PII), fire from `bindSupport()` (`site/app.js:1067+`) and an IntersectionObserver on `#support`; emit the same aggregate pageview snippet (or CF beacon) from `gen_pages.py:page()`. Keep privacy copy true: aggregate only.

### D2. Ask sits after the value, not in it [DEFECT, P0]
- `site/index.html:67` support section is after the full results grid (`:57-66`); only entry above is nav `♥ Support` (`:49`). Service/best/compare/changes pages — where value is actually received — carry only a footer `Sponsor` link (`scripts/gen_pages.py:110-118`); zero `#support` links in 628 service pages (grep). ES home has no support section at all, footer `Patrocinar` only (`site/es/index.html:18`).
- Fix: one line under each service page's verified line and at end of best/compare/changes: `Saved you a dead free tier? ♥ Support FreeQuota — donations never affect ranking.` → `/#support`. Add `♥ Apoyar` → `/#support` (or ES block) to ES footer/nav. Keep one primary ask per page (page-cro).

### D3. Two competing paths shown at once; exact-amount step is skippable by accident [DEFECT, P0]
- `site/index.html:81-88`: `Get my exact amount` button, then immediately `Send 5 USDT to: <address>` + Copy buttons — before any pledge. A named donor who copies/sends the round 5 USDT never appears on the wall automatically and must discover the claim form (`:92`). The identifying-decimals explanation (`:83`) is below the amount it explains; 24h expiry is revealed only after pledging (`site/app.js:1123-1124`).
- Fix: numbered 3 steps above presets: `1 Pick an amount. 2 (Optional) add a public name and tap "Get my exact amount" — the decimals identify you; send within 24 hours. Anonymous? Skip to step 3. 3 Send USDT (BEP-20 only) to the address.` Until pledge succeeds, label output `5 USDT + your identifying decimals` when name field is non-empty; never present a round amount as final for a named donor.

### D4. Network warning after the copy actions [DEFECT, P1]
- `site/index.html:85-91`: Copy address/amount + Star come before `⚠️ Only USDT on BNB Smart Chain (BEP-20)…`. Checkout-ux: risk/total before the pay click, trust next to pay. Copy-status repeats it (`site/app.js:1101`) but only after copying.
- Fix: move warning directly under the address (`:84`), before copy buttons; add token contract short-form? No — keep one line: `⚠️ USDT on BNB Smart Chain (BEP-20) only — USDT on Tron/Ethereum or any other asset will be lost and cannot be recovered.`

### D5. Self-contradicting goal copy kills the reason to give [DEFECT, P1]
- `site/index.html:70`: "No live total or progress bar is shown here, so we won't claim a goal is partly funded…" — meta/defensive, and false once donors exist: wall shows `Total received: X USDT in N donation(s)` (`site/app.js:1167`). No concrete use of funds anywhere (what does 5 USDT cover?).
- Fix copy: `Donations cover the daily verification checks and keep the dataset open (MIT). No paywall, no ads-for-ranking: payment never changes a listing. Donations are voluntary and irreversible.` If a real monthly cost exists, state it (`Running costs ≈ $N/month`) — only if true; do not invent a goal.

### D6. Presets labelled `$`, custom/name order and rules unclear [DEFECT, P1]
- `site/index.html:72-75` presets `$3/$5/$10/$25` while everything else is USDT; name field (`:77`) sits between presets and custom amount (`:79`), splitting the amount decision; whole-USDT-only and min 1 stated, but name rules (letters/numbers/space `._-'`, no links, max 40 — `worker/src/lib.js:6-13`) are not: invalid names fail only after tapping pledge, error lands in `#copy-status` far from the field (checkout-ux: errors beside field).
- Fix: presets `3 USDT` etc. (or `≈$5` secondary); order = presets → custom → name; hint under name: `Letters, numbers, spaces and . _ - ' only. Shown publicly with amount + transaction link.` Validate client-side beside the field before fetch.

### D7. Public-name privacy not disclosed; `autocomplete="name"` nudges real name [DEFECT, P1]
- `site/index.html:78` `autocomplete="name"`, placeholder "e.g. Alex". Wall publishes name + amount + tx link permanently (`site/app.js:1160-1165`). No line says so before pledging.
- Fix: `autocomplete="off"`, placeholder `e.g. alex_dev — a nickname is fine`, plus D6 hint. Claim form same hint.

### D8. Exchange-fee tolerance exists but is hidden — exact-amount fear [DEFECT, P1]
- Worker accepts received = pledge − whole cents up to 0.10 USDT (`worker/src/lib.js:24-28` `matchesPledge`), but UI says "Send exactly …" (`site/app.js:1123`) with no fee guidance. Donors sending from an exchange that deducts a fee will assume failure / not try.
- Fix copy under pledge result: `Sending from an exchange? If it deducts a small fee (up to 0.10 USDT in whole cents), we still match you. Sending from your own wallet, paste the amount exactly.` (Verify wording against matcher before shipping.)

### D9. Donors wall empty state = invisible; first donor gets no invitation [DEFECT, P2]
- `site/app.js:1160` hides wall when empty; live donors = []. No "be the first" line, no total. [OPINION] Showing `0 USDT` may depress giving; hiding removes social proof slot entirely.
- Fix (cheap, reversible): static line under claim details: `♥ Donors wall — no donations yet. The first name here could be yours.` Remove automatically once donors > 0. Measure `support_view → pledge_ok` before/after only descriptively.

### D10. Sponsor offer: placement undefined, attribution ambiguous, GitHub-account gate [DEFECT, P0 for sponsor]
- `scripts/gen_pages.py:934-958` / `site/sponsor/index.html:17-41`: price/duration/label/ranking-independence are clear (good), but nowhere: where placement appears (homepage? service pages? size/format), how many slots, when 30 days start, response time, what the issue must contain, receipt/invoice, renewal, refund if never placed, audience size. "How to sponsor" = open a GitHub issue (requires account, public) then send exactly 29 USDT to the same donation address — indistinguishable on-chain from a 29 USDT donation; no exact-amount pledge for sponsors, no tx-hash step.
- Fix copy (fill brackets with true values only): `What you get: a labelled "Sponsored" slot on [pages], [format], for 30 days from the day it goes live, max [N] sponsors at once. Founding price 29 USDT while traffic is small ([67 visits to date — founding sponsors are buying early, cheap]). How: 1) Open a GitHub issue titled "Founding sponsorship" with your service name, link and the tx hash after paying. 2) Send 29 USDT (BEP-20) to the address below. We reply within [X days]; if we cannot place it, we refund to the sending address.` Add copy-address button (sponsor page currently has none; `donation_block` `gen_pages.py:862-867` is bare `<code>`), and rename its heading on sponsor page from "Donations in USDT…" to "Send 29 USDT (BEP-20 only) to:".
- Honesty note: publishing current traffic is a trust asset at founding price; hiding it while charging is the risk. [OPINION]

### D11. Trust signals exist but are not at the point of payment [DEFECT, P1]
- Methodology/about/open dataset/verified dates are strong (`gen_pages.py:869-932`, card verified line `site/app.js:637`, meta `last verified` `site/app.js:1188`, footer MIT dataset `site/index.html:105`) — but support block links only GitHub star (`:88`); sponsor page footer links methodology. No operator/contact identity near either ask; sponsor page shows `628 services` but no verified-date or traffic proof.
- Fix: one line in support block: `Open dataset (MIT) · verified against official pages · payment never affects ranking — [Methodology] [Dataset]`. Sponsor: add `Dataset last verified [date] · [N] services · open on GitHub`.

### D12. Claim flow duplicates work; errors generic [DEFECT, P2]
- Claim name not prefilled from `#donor-name` (`site/app.js:1130-1135`); failure = `Claim failed: <server error>` in copy-status, not beside fields; "already named?" guess (`:1142`). No guidance where to find tx hash in wallet/exchange.
- Fix: prefill claim name from donor name; hint `In your wallet/exchange history, open the USDT (BEP-20) send and copy its transaction hash (starts 0x).`; map known errors to next step (`already claimed → that tx already has a name; open a GitHub issue if it's yours`).

## Opinions / experiments (prioritized, after D1 instrumentation)
1. [OPINION] Default preset 5 with 3/10/25 is reasonable anchoring; do not tune until ≥200 support views. Test later: `5` default vs `10` "most common" label — only once true.
2. [OPINION] One-off BEP-20-only is the structural ceiling (no card/PayPal/recurring). Within rules (no new accounts/KYC), cheapest widening is copy, not rails: state plainly `Only USDT (BEP-20) for now — no card option yet.` so non-crypto visitors stop hunting. Any new rail = owner decision.
3. [OPINION] QR code for address (mobile wallet scan) likely cuts copy errors; generate client-side/static SVG, no third-party service. Measure copy_address rate.
4. [OPINION] "Star on GitHub" beside Copy amount (`index.html:88`) competes with the pay action; demote below warning as free alternative: `Can't donate? A GitHub star helps others find it.`
5. [OPINION] Sponsor: founding scarcity (`first 3 sponsors`) only if a real cap exists; never fake countdown/slots.
6. Do NOT add Adsterra/ads to support/sponsor pages when threshold hits — would tax the exact trust the ask depends on. [OPINION]

## Checked OK
- Worker live: health ok, donors empty/0, stats coherent (67 pageviews, aggregate-only privacy line matches implementation `worker/src/lib.js:37-61`).
- Ranking-independence stated on sponsor + methodology; labelled placement; no inclusion-for-pay (`gen_pages.py:940-952`).
- Presets: 48px targets, `aria-pressed`, custom whole amount with min/max/inputmode (`index.html:71-80`, `styles.css:91-94`); address `word-break:break-all` mobile-safe (`styles.css:99`).
- Copy buttons with live-region status and manual-copy fallback (`site/app.js:1093-1104`); pledge/claim buttons disable while pending; pledge failure keeps anonymous path open (`:1126`).
- Name filtering server-side (reserved/profanity/links) and claim tx format validated client+server.
- Irreversible/voluntary disclosed (`index.html:70`); BEP-20 warning present on home, about, sponsor (placement is D4, existence OK).
- No fake goal/progress/social proof anywhere — correct at 0 donations; keep it that way.
- E2E donation still untested (needs owner yes + his money) — unchanged, not attempted here.

## Counts
12 confirmed defects (P0: D1, D2, D3, D10; P1: D4-D8, D11; P2: D9, D12), 6 opinion/experiment items, 8 checked-OK groups. Top fixes: instrument funnel incl. generated pages (D1); put ask in value path (D2); 3-step flow so named donors can't send round amount (D3); define sponsor placement/attribution/traffic honesty (D10).
