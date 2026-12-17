# Free Tier Radar — What's missing (12-front audit, 2026-12-17)

389 services, https://free-tier-radar-9n5.pages.dev/ · Report only, no code changed by the audit.
Fronts: search, comparison, data, trust, SEO, performance, mobile, accessibility, monetization, retention, i18n, community.

## Headline verdict

The **data and the idea are ahead of the surface**. Verified free-tier terms (card? expiry? models? benchmark? regions?) is a real differentiator no competitor leads with. But: the design CSS never reaches the markup (controls unstyled, search not sticky, support block unstyled), search has zero ranking and "gratis" returns paid tools, the 389 SEO pages are orphaned (no internal links), there is no comparison picker, no retention channel, no analytics, and the donation ask sits below ~266 phone screens of cards. Most P0 fixes are hours, not days.

## DO NOW (before/at launch — hours each, high impact)

### Broken basics (found independently by 5 fronts)
1. **Reconcile HTML/CSS class names** — `.controls/.chip/.toggle/.btn/.tagline/.verified` in markup vs `.searchbar/.filters/.stats/.tag/.support` in CSS. Search renders as a default browser input (iOS zoom, <44px targets), no sticky search, support/copy unstyled, dark-mode links 1.79:1 contrast.
2. **`[hidden]{display:none!important}`** — table view currently shows grid + table together (~778 tab stops).
3. **Dark-mode contrast tokens** (`--p700/--good/--warn/--bad` never overridden; badges fail AA in both themes) + `color-scheme: light dark`.
4. **Stop overclaiming verification** — hero says "re-checked automatically every day"; bot hashes pages and flags changes, snapshots cover only 110/389. Reword + publish coverage honestly. This is the brand claim; it must be defensible.

### Search correctness (the promised feature)
5. **Intent tokens → structured filters**: "gratis/free" must set `has_free_tier`, not text-match ("free tier" query → 110 results, 24 actually free; "code for free" → 25 no-free). "sin tarjeta/no card" → `card_required=false` (today: 0 results / noise).
6. **Relevance ranking**: exact name ≫ use-case synonym > tagline > free-tier text; boost free/no-card/quality/specialist. Today "DeepSeek" → DeepSeek API is #11; "crear fotos" → #1 is Replicate (no free tier); "hacer videos" top-5 are image tools.
7. **Spanish stopwords + task synonyms**: de/en/sin/por/la/el… + editar/generar/quitar fondo/resumir/transcribir/clonar voz/tarea/pdf. Today 12 common phrases return 0 ("quitar fondo", "transcribir audio", "sin tarjeta"…). One unknown word zeroes the query (hard AND).
8. **Empty-state rescue**: relax query, closest matches, did-you-mean, example queries, clear-all button. Currently a dead end — and the most-hit failure state.
9. **Access filter semantics**: "API" must mean api ∪ both (227), not api-only (150). Show counts; "card unknown" (182/389!) must be visible, not silently dropped.

### Rendering / mobile / performance (one fix, four fronts)
10. **Cap initial render ~48–60 cards + "Show more"**, debounce search 120ms, precompute haystacks once. Today: 389 cards / ~6,300 DOM nodes rebuilt per keystroke (16–28ms match alone in Node; INP risk on low-end Android), ~266 viewport-heights of scroll, support/footer unreachable.
11. **Compact cards on mobile** (name + clamped tagline/limit + ≤3 badges; detail on internal page), sticky search, ≥48px targets, hero compressed so search is above the fold.
12. **Table survival kit**: overflow-x wrapper, min-width, sticky header + first column, hide columns <640px, "?"→"Unknown", name links to `/services/<id>/`, scope/aria-pressed. (Real compare picker = later, below.)
13. **CLS + payload**: reserve space for meta/grid/changes; preload services.json; slim homepage JSON (−18%, 97.5→~80KB br); `_headers` cache rules (repeat visits revalidate all 5 resources today). Shell is already exemplary: 5 requests, 0 third-party, ~6.3KB HTML+CSS+JS.

### SEO structure (one generator pass)
14. **Internal linking**: home static links to hubs/changes/top services; card titles → internal pages (+ separate Visit ↗); breadcrumb + hub backlink + 5–8 related/alternatives per service page; changes entries link to services. Today all 389 pages are orphans; non-JS crawlers see an empty directory.
15. **Render the differentiators on service pages**: card/expiry/has-free/verdict box ("✅ Free · No card · Never expires · Verified date") — generator currently drops them. Fix title/meta templates (incl. "Does X have a free tier? No — free alternatives" for the 96 no-free). Shared head: OG/Twitter/image/favicon. Sitemap `lastmod`.
16. **Wire `gen_pages.py` into the daily workflow** (bot updates data; static pages currently go stale).

### Trust + community on-ramps
17. **"Report an error" link per card/service page** → prefilled GitHub issue (convert template to YAML forms: correction + new-service, with affiliation disclosure). Header CTAs: ⭐ GitHub + Submit a service; empty-search state → submit prefilled with query.
18. **Surface proof**: styled `✓ Verified {date} · official source` badge; benchmark/regions source links rendered (in data, invisible today); explicit "Card: unknown" badges; sort changes by date, render sources, link home → `/changes/`.
19. **/about + methodology + money disclosure** ("no paid placements, no affiliate links"), named maintainer. Anonymous USDT ask + no identity is the biggest trust negative.
20. **README fixes**: badges + support/contribute near top (currently line ~713), CONTRIBUTING full field table + example + PR template.

### Monetization readiness
21. **Move support into the value path**: header ♥ link, compact card after results, full block on /changes/ and hubs, inline block on service pages. Add tiers $3/$5/$10/$25, explicit $100 goal with honest progress, static QR (plain address, BEP-20 labeled), robust copy with fallback.
22. **Analytics** (privacy-friendly) + outbound/copy events — prerequisite for sponsor sales and judging placement. Currently zero measurement.
23. **Real ad-slot elements** in 5 positions (service page, below search, in-feed native after card ~9–12, hub after 5th, changes), hidden until Adsterra, reserved heights, "Advertisement" labels. `.ad-slot` CSS exists; zero elements in HTML. Adsterra USDT minimum is $100 — ads are the slow lane; donations/sponsor the fast lane.

### Retention wedge (zero-backend)
24. **RSS/Atom feeds of changes** (/feed.xml, cuts-only, per-hub, per-service) generated in daily workflow + autodiscovery. Requires changes.json schema upgrade (id, service_id, type, severity, old/new, announced/effective, confirmed-vs-flagged lanes — never push unconfirmed flags).
25. **"My Stack" localStorage** (star = favorite + watch), recently viewed, **last-visit diff** ("Since your last visit: 3 changes, 1 affects your stack"), shareable `?stack=` URL. Plus URL state for search/filters/compare and share buttons with per-service OG tags.

### Data P0 (derivation/backfill, no new research programme)
26. **Close card/expiry unknowns** (182 + 143) — they power the headline filters; every unknown is a false negative.
27. **Logos from domain favicons** (0%→~100% mechanically) + **alternatives derived from category+use_cases** — instant visual parity with Futurepedia/SaaSHub.
28. `expires_type` enum + trial_days parsed from text (36 trial entries blur "free tier"); backfill `use_cases` for 97 dev-infra entries (phrase search blind to ¼ of catalog) + notes for 17.

## LATER (next 1–4 weeks)

- **Real compare**: checkbox max-4 → sticky tray → transposed side-by-side, differences-only toggle, `?compare=id,id,id`, winner badges on safe boolean/ordinal cells only, copy Markdown/CSV. (Don't crown benchmark/price winners until data normalized.)
- **Static /compare/a-vs-b/ + /alternatives/x/**: 15–25 curated pairs (SaaSHub/AlternativeTo playbook), not mass-generated. Plus indexable filter pages: /best/free-llm-apis-no-card/, /best/free-tiers-that-never-expire/.
- **Hubs**: category-gate existing 6 (image hub contains Cloudinary/OCR; video contains WebRTC), comparison tables + intro/FAQ, add ~10 dev hubs (hosting, database, auth, email… — strongest "free tier" intent, weakest competition), /best/ and /services/ indexes. JSON-LD: SoftwareApplication+Offer (price 0 only if free), ItemList, BreadcrumbList, Dataset, visible FAQ. Never fake aggregateRating.
- **Structured quotas** (numeric amount+unit+period; RPM/RPD/TPM APIs; GB/build-min/MAU infra) — biggest data unlock: sorting, "most generous" pages, honest winners. Start llm-api + hosting + database. `paid_from` for hosting/database (0% today). decision_notes/best_for for dev-infra (0% today — two-tier dataset: 191 entries have none of the enrichment).
- **Spanish /es/ partial** (~1 day): UI + keyword hubs + translated tagline/free_tier for 389, overlay file with source-hash staleness check, numeric-multiset CI diff (1,168 numeric tokens), hreflang + switcher, new /es/ia-gratis-sin-tarjeta/ hub. Direct rivals aifree.dev + freetierfinder already rank in Spanish; giants are English-only. Gate full translation on Search Console evidence.
- **Telegram channel** for confirmed cuts only (Actions bot post) + weekly GitHub Release (= free email/Atom to watchers) + generated weekly digest page reused for email/RSS/Telegram. Email via hosted provider (MailerLite/Brevo in own dataset — verify limits), category tags, no popup.
- **/sponsor page**: one labeled Sponsored card + hub slot, founding ~$19–29/mo in USDT, "rankings never sold" stated. Dataset/API docs page (endpoint, schema, CSV, RSS) + per-service embeddable "Free tier verified" badge (backlink flywheel). Discussions enabled with seeded threads; contributor recognition.
- **Accessibility completion**: aria-live result count, skip link, focus-visible ring, visible labels, landmarks on generated pages, reduced-motion/forced-colors. (~Half day to defensible AA after DO-NOW items.)
- **Autocomplete** (names + ES/EN task phrases, recents, `/` shortcut), "alternativa a X" search intent, sort control, matched-term explanation.
- **PWA** (manifest + offline stack, with "offline copy from {date}" banner) after save/share exists.

## SKIP / DEFER

- Popunders/interstitials/social bar — destroy the trust donations depend on.
- Ratings/reviews — never fabricate; competitors' weakest field. Screenshots — licensing/staleness; logos cover it. Full pricing_tiers/pros-cons for all — maintenance sink, top-traffic only.
- Accounts/sync/comments/gamification; web push and per-service email alerts (backend) until demand proven — Telegram + RSS + category email cover it.
- Client-side translate widget / `?lang=` / es. subdomain / moving EN to /en/ — all SEO-negative.
- Virtualization at 389 items (overkill, breaks find-in-page); paid listing submissions (conflicts with verified brand); affiliates until a collectable USDT/crypto rail is verified (PartnerStack/Rewardful pay Stripe/PayPal + tax docs).
- Category buttons in UI (owner rule — search-first stands; hubs are pages, not buttons).

## Competitor map (what to steal)

- **There's An AI For That**: task-first search, "Free mode" structured filter, sort modes. Lesson: free-ness is a filter, never a text match.
- **Futurepedia**: rating+saves ranking signal, pricing tag per card, compare. Lesson: order must never look arbitrary. (Paid verified listings = trust weakness to beat.)
- **AlternativeTo**: alternatives graph + Versus pages with differences-only + verdict; named operator; paid review ≠ approval.
- **SaaSHub**: alternatives/compare/category pages are the traffic; verified badge with quarterly re-confirmation; labeled featured slot, rankings not for sale.
- **Product Hunt**: Cmd-K search, newsletters with cadence, embeddable badge backlinks, dense scannable rows.
- **free-for-dev** (1,300+): breadth rival; <3% mention no-card. Radar's verified terms win where fields are filled — gap is breadth + structured quotas.
- **aifree.dev / freetierfinder**: closest free-tier rivals, already in Spanish.

## One-line summary

Fix the class mismatch, make "gratis" mean free, rank results, link the 389 pages together, put the donation ask where value happens, and ship RSS + My Stack — that converts a verified dataset into a product people can find, trust, return to, and pay for.
