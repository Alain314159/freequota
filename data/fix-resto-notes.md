# Front D — data fixes, 2026-12-18

Unknown-field fills (`card_required` / `expires` / `paid_from`) from official
pages only. Null stays where the official page is silent; nothing invented.

## Counts (free-tier services, 465 of 627)

| field | nulls before | nulls after |
|---|---|---|
| card_required | 208 | 202 |
| expires | 104 | 82 |
| paid_from | 122 | 89 |
| total | 434 | 373 |

61 fields filled. `python3 scripts/validate.py`: 0 errors.

Note on `expires: "never"`: used where the official page says free
forever/permanent/no time limit, or lists a standing $0 free plan tier
(dataset convention, cf. Vercel/Figma). Explicit-wording cases are marked *.

## Filled fields and official sources

- clerk: expires=never, paid_from=$20/mo billed annually (Pro) — clerk.com/pricing
- auth0: expires=never, paid_from=$35/mo (Essentials) — auth0.com/pricing
- pinecone: expires=never, paid_from=$20/mo flat (Builder) — pinecone.io/pricing
- cloudinary: expires=never*, paid_from=$89/mo yearly / $99 monthly (Plus) — cloudinary.com/pricing ("Free forever")
- qdrant-cloud: expires=never*, paid_from=usage-based hourly (Standard) — qdrant.tech/pricing ("Free forever"); card not stated, left null
- imagekit: expires=never*, paid_from=$9/mo (Lite) — imagekit.io/plans ("Forever free"); card not stated, left null
- mongodb-atlas: expires=never, paid_from=pay-as-you-go (Flex lowest) — mongodb.com/pricing
- posthog: expires=never*, paid_from=pay-as-you-go, no minimum — posthog.com/pricing ("renews every month… forever")
- algolia: expires=never, paid_from=Grow $0.50/additional 1K after 10K — algolia.com/pricing/free-plan
- turso: expires=never, paid_from=$5.99/mo (Developer) — turso.tech/pricing
- upstash: expires=never, paid_from=$0.20/100K commands PAYG — upstash.com/pricing/redis
- brevo: expires=never*, paid_from=$9/mo — brevo.com/features/email-api ("no time limit")
- resend: card_required=false — resend.com/pricing ("No credit card required")
- neon: card_required=false — neon.com/pricing ("no credit card required"; AI Gateway on Free excluded)
- convex: card_required=false — news.convex.dev Starter announcement (card only for PAYG beyond free)
- circleci: paid_from=$15/mo starting (Performance) — circleci.com/pricing
- contentful: paid_from=$300/mo (Lite) — contentful.com/pricing
- storyblok: paid_from=$99/mo, $90.75/mo annual (Growth) — storyblok.com/pricing
- mapbox: paid_from=PAYG per product after free tiers — mapbox.com/pricing
- hygraph: paid_from=$199/mo (Growth) — hygraph.com/pricing
- penpot-cloud: paid_from=$7/editor/mo capped $175 (Unlimited) — penpot.app/pricing
- mailerlite: paid_from=$12/mo, $10.80 annual (Comfort) — mailerlite.com/pricing
- honeybadger: paid_from=$26/mo (Team) — honeybadger.io/plans
- growthbook: paid_from=$40/seat/mo (Pro) — growthbook.io/pricing
- calendly: card_required=false — calendly.com/pricing
- cal-com: card_required=false — cal.com official pages ("No credit card needed")
- otter-ai: card_required=false — otter.ai official pages ("no credit card required")
- grammarly-app: expires=never* — grammarly.com / support.grammarly.com ("as long as you'd like")
- poe-app: expires=daily reset — help.poe.com FAQ (points reset after 24h)
- gamma-app: expires=one-time signup credits, do not refresh — help.gamma.app
- zapier: paid_from=$19.99/mo billed annually (Professional) — zapier.com/pricing
- uptimerobot: paid_from=$144/year (Solo) — uptimerobot.com/pricing
- langfuse-cloud: paid_from=$29/mo (Core) — langfuse.com/pricing
- axiom: paid_from=$25/mo platform fee + usage — axiom.co/pricing
- assemblyai: paid_from=PAYG from $0.15/hr (Universal-2) — assemblyai.com/pricing
- deepgram: paid_from=PAYG after $200 credit, no minimums — deepgram.com/pricing
- railway: expires=never* — railway.com/pricing ("The Free plan does not expire"); Hobby price figure not in fetched text, paid_from left null
- tavily: paid_from=PAYG $0.008/credit — tavily.com/pricing
- oracle-cloud-always-free: expires=never* — oracle.com/cloud ("no time limits"); paid_from left null (no single figure)
- bolt-new: expires=never* — bolt.new/pricing ("Free forever, no card required")
- openrouter-free: expires=daily reset, paid_from=PAYG credits + 5.5% purchase fee, no minimum — openrouter.ai/pricing
- github-actions: expires=monthly reset, paid_from=per-minute beyond included (Linux 2-core $0.006/min) — docs.github.com billing
- redfin: paid_from=1.5% listing fee (1% buy+sell) — redfin.com official pages (see flags)
- workos: paid_from=$99/mo custom-domain add-on; AuthKit free to 1M MAUs then $2,500/mo per additional 1M — workos.com/pricing
- amplitude: paid_from=Plus starts at $0, scales with volume, card required — amplitude.com/pricing
- descript-app: expires=never (standing Free $0 plan) — descript.com pricing
- capcut-app: expires=never (standing Free $0 plan) — capcut.com pricing

## Checked, left null (official page silent / blocked / ambiguous)

- make paid_from: official pricing fetch renders no figures; $9/$10.59 Core
  only from third parties — left null.
- apify paid_from: pricing fetch blocked by policy — left null, not retried.
- mixpanel paid_from: official free-plan page states no paid price.
- render, groq paid_from: fetched official pages contain no price figures.
- card_required: chatgpt-app, todoist-ai, suno, vercel, sentry,
  appwrite-cloud, mailchimp, livekit, weights-and-biases, google-jules —
  no explicit official statement found; left null.
- character-ai-app expires: only old (2023) official blog evidence; left null.

## The 10 uncertain pending flags

Resolved and discarded (8) — verified unchanged or corrected on official pages:

- google-jules: jules.google/docs/usage-limits confirms 15 tasks/day,
  3 concurrent — matches entry. Noise.
- livekit: docs.livekit.io quotas confirm Build 5,000 participant-min,
  1,000 agent-min, 100 participants — matches entry. Noise.
- weights-and-biases: wandb.ai pricing confirms Free 5 model seats,
  5 GB/mo storage, 1 GB/mo Weave — matches entry. Noise (Pro price not shown).
- mailchimp: mailchimp.com/pricing confirms Free 250 contacts / 500 sends,
  Essentials from $13/mo — matches entry. Noise.
- brilliant: official subscribe pages show holiday −20% and regional list
  prices ($17.50–$20/mo annual); free tier (daily lessons) confirmed.
  No verified change to entry. Noise.
- wolfram-alpha: Basic free with sign-in confirmed; Pro shown in EUR
  (regional) — USD paid_from not contradicted. Noise.
- tencent-tokenhub-hunyuan: official doc
  cloud.tencent.com/document/product/1823/130053 confirms 1M tokens/model,
  claimable until 2026-12-31, valid 1 year. USD balance-freeze claim not
  found there — removed from entry; changes.json entry added.
- redfin: real change — official pages now state 1.5% listing fee
  (1% buy+sell), entry said 2%/1%. Entry corrected, paid_from filled,
  changes.json entry added.

Still uncertain, kept with updated triage_note (2, duplicates removed):

- chegg: no public Study price obtainable from official pages.
- elevenlabs: official pricing not obtainable via fetch/search this run.

Pending flags: 98 → 85 (13 removed: 8 resolved services incl. duplicates,
plus 2 duplicate flags of the kept services). Unrelated newer flags untouched.

## Dora AI / TurboScribe

- Dora AI: re-checked 2026-12-18. dora.run domain does not resolve; no
  official shutdown announcement found (only third-party reports of a
  2026-05-01 shutdown). Closure is officially unverifiable, so
  `has_free_tier` left unchanged and the uncertainty noted in the entry.
  Needs an official source or a decision to remove on third-party evidence.
- TurboScribe: manual-review note added to entry notes (uncheckable by the
  bot, weekly manual-review queue).
