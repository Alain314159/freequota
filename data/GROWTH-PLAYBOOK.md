# Free Tier Radar — Growth Playbook (10-front research, 2026-12-17)

Consolidated from 10 parallel research fronts. Concrete, sourced, ranked.
Asset base: 389 verified services (limits, free/paid models, benchmarks, regions),
MIT dataset, daily change-checker bot, static site + per-service pages + hubs.

## The money ladder (all fronts agree)

Display ads are the WEAKEST line. Order of value:
1. **Featured/sponsor slots sold to listed providers** (TAAFT $49–437 listings + $99/mo highlight; Futurepedia $497; SaaSHub $99/mo featured; OpenAlternative ~$6.5k MRR, featured $197/mo; awesome-free-llm-apis sponsor logos from listed providers)
2. **Newsletter sponsorship** (TAAFT newsletter slot is the real product: listing fee discounts to sell it; 1.8M subs claimed)
3. **Donations** (passive = slow: median top-1000 maintainer has 0 sponsors; most gifts $5–10)
4. **Affiliate** (Futurepedia; secondary, disclosed)
5. **Display ads last** (Adsterra banner/native only; never popunder)

**First 100 USDT math:** 10 donors × $10 needs 625–10,000 visitors depending on conversion (0.1–1.6%). ONE founding sponsor at 100 USDT = goal, zero traffic dependency. Sell outreach, not hope.

## Ranked action plan

### Now (pre-launch, zero traffic needed)
1. **Custom domain.** SaaSHub rejects free subdomains; vendor verification, badges, AADS (domain ≥3 months) all need it. Clock starts when registered — do it early.
2. **Programmatic pages from dataset** (done: 389 service pages + 6 hubs + changes). Add: alternatives pages for ~50 known services (≥4 real alternatives), curated X-vs-Y for 30–50 compared pairs (NEVER combinatorial: 75,466 pairs = spam), category pages with modifier long-tails ("no credit card", "API included"). Alternatives pages convert 8.43% avg vs 0.5–2% blog content.
3. **Trust rules published** (/methodology): paid = labeled Sponsored in fixed slot, payment never moves organic rank, affiliate never affects ranking, how verification works. This is the brand vs TAAFT/Futurepedia (pay-for-placement unlabeled = their biggest criticism).
4. **Analytics:** Umami Cloud Hobby (free, 100k events/mo, events+UTM, no cookies) + Cloudflare Web Analytics (free, CWV) + Google Search Console (queries). Events: search (with zero-result terms = missing-services list), outbound_click (the conversion), filter_apply, compare_add, donate/github/share clicks. Export monthly (6-mo retention).
5. **Alerts channel $0:** bot → RSS/Atom + GitHub Release on material change (weekly digest otherwise; daily email churns). follow.it Publisher free for email capture from RSS (ads in email, list not exportable — bridge only). Test Kit free API (10k subs free; if broadcast API works on free it becomes email home). Buttondown $9/mo = first paid step (API/RSS, per-service tags). Avoid Substack/beehiiv free (manual sending).
6. **Donation block rebuild:** preset chips 10/25/50/100 USDT (second preselected; anchoring up raises conversion+gift), QR + copy, BEP-20 warning, one line: "keeps the daily bot verifying 389 free tiers", founding-backer wall. Thermometer only AFTER first gift (0% = negative proof). FUNDING.yml Sponsor button + README badge top + sponsors grid bottom.
7. **Priced sponsor page** (pay without a meeting): Backer 10 / Supporter 25 / Sponsor 100 per 30d logo / Gold 250/mo. Founding featured pilot when traffic measurable: $19–49 one-time 15–30d labeled Sponsored + views/clicks report (AIToolHunt prices, not Futurepedia).
8. **README/GitHub layer** (free-for-dev lessons): Contents ToC, human category names, hook section first ("Recently cut/changed" from bot — original content), prune dead/no-free to GRAVEYARD.md (23% of 50k+ lists shrank ≥10%; pruning = trust), PR template with evidence checklist, CI validating schema/dupes/source_url, 3–5 badges (daily-check workflow first), topics awesome-list/free-tier. Position as differentiated neighbor ("verified daily, card?, expires?"), NOT free-for-dev clone (late clones get 1–7% of leader stars). Awesome index admission after ≥30 days + lint (×1.29 stars association).
9. **AI-citation hygiene:** static entity pages with self-contained first paragraph (yes/no free tier, numeric limits, card?, paid_from, verified date, official source link) — Perplexity ranks passages, ChatGPT titles must match subqueries literally. Allow OAI-SearchBot/PerplexityBot/Googlebot in robots, check Cloudflare bot rules, sitemap lastmod real, Bing Webmaster. llms.txt + Dataset schema = cheap hygiene, no citation lift expected (97% of llms.txt get zero requests; JSON-LD test showed ~0 lift). Freshness visible per entity (cited pages 25.7% newer). Stats+source citations are the one controlled-experiment lever (+41%/+31% visibility, GEO paper).

### Launch (sequenced, NOT same day)
- **HN Show HN = main event**, but: curated lists are excluded + LLM-written text banned (Mar 2026) → Alain writes it by hand, link straight to usable comparator, angle = tool + open dataset + daily bot. Median Show HN = 2 points; front page 5–20k visits is 1–3% scenario.
- **Product Hunt deprioritized:** directories/lists not featured (Mar 2026 guidelines); expect <500 visits unfeatured. Optional, ≥2 months later with a product feature (alerts/API).
- Order: warm accounts → dev.to data article (findings, not announcement) → HN → X amplifier same day → Reddit staggered (r/SideProject video, r/webdev Showoff Saturday) → Indie Hackers with real numbers → PH last/optional. Avoid Dec 24–Jan 1 for conversation-dependent posts; soft launch Dec + main mid-Jan is solid. Never lead with USDT/ads in posts. UTM per channel from day 1.

### Linkable assets (compounding)
1. **"State of Free Tiers" report + /statistics**: computed stats nobody else has (% card-required, % cut in 2026, median paid_from by category), per-stat anchors, copy-citation, CC BY charts. Stats pages earn 4.25× referring domains per page (Foundation).
2. **Permanent change pages** /changes/<vendor>-<date> with before/after + vendor source + migration alternative + RSS. Incumbent tracker (StacksFree/AgentDeals) lacks verifiability — that's the wedge.
3. **Dataset syndication:** Hugging Face + Kaggle (+1 notebook) + Zenodo DOI + CITATION.cff + Dataset schema (Google Dataset Search). Consider data CC BY (attribution-forcing) / code MIT.
4. **Static JSON API + OpenAPI** → Public APIs/APIs.guru/APIs.io. **MCP server** (search_free_tiers, recent_changes) → Official MCP Registry; value = cited inside AI clients (TAAFT built one; verified data is better positioned).
5. **Claim + badge loop:** vendors claim listing (domain email/meta), "Verified free tier" embeddable badge with last-verified date, quarterly reconfirmation or badge stales (SaaSHub freshness engine). Every embed = backlink. Branded, nofollow-safe (Google widget-link policy).
6. **Freshness surfaces:** changed this week / recently cut / newly verified; weekly digest = newsletter + sponsor inventory later.

### Ads (when traffic steady, ~5–10k pv/mo trigger)
- **Adsterra banner+native only** (no popunder/Social Bar): no traffic minimum, USDT $100 min (TRC20/ERC20 — NOT BEP20, need TRC20 address), no doc KYC for crypto rail. Planning RPM $0.50–2.00/1k pv → first $100 = 50k–200k cumulative pv.
- AADS second slot after domain ≥3 months (BTC Lightning any amount, no KYC, tiny earnings).
- Carbon (10k pv/mo, $1.50–2.30 CPM, exclusive, PayPal only) / EthicalAds (50k pv/mo, ~$2.50/1k, fiat, possible ID) only if fiat route ever acceptable.
- Rejected: Monetag + Coinzilla (ID+selfie KYC).

### Don't do
- Sell organic rank / unlabeled placement / guaranteed clicks; combinatorial vs-pages; fake thermometer progress; daily emails; popunders; submit to AlternativeTo (directories = named decline category); count on PH feature; launch everything same day; LLM-written Show HN text.

## Key sources
TAAFT/Futurepedia/AIToolHunt pricing & scale: semrush.com, aitoolsync.com, effecthub.net, aitoolhunt.co/pricing, plumblineintelligence.com. AlternativeTo/SaaSHub/PH: alternativeto.net/faq, saashub.com/featured-products, practicalprogrammatic.com. Awesome lists study (1,291 lists): depuschm.github.io/awesome-lists-research. Launch rules: news.ycombinator.com Show HN guidelines, launchrepo.dev PH rules. Linkable assets: foundationinc.co, ahrefs.com/blog/linkable-assets. AI citations: developers.google.com AI optimization guide, ahrefs freshness study, arxiv.org/abs/2311.09735 (GEO). Donations: endler.dev OSS money, Open Collective study, awesome-oss-sponsorship, OpenAlternative indiehustle.co. Ads: help-publishers.adsterra.com, carbonads.net/faq, ethicalads.io/publishers. Newsletter: buttondown/beehiiv/kit pricing, follow.it. Analytics: umami.is/pricing, Cloudflare Web Analytics FAQ.
