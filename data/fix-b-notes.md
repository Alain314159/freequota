# Fix B — sources and notes

Scope: 60 popular entries (selection in selection order below). Only fields that were
`null` in `data/services.json` were filled; existing values were not touched.
`services.json` was not edited. Output: `data/fix-b.json` (`{id:{field:value}}`).

Rules applied:
- Official pages only. `card_required` filled only on an explicit official statement
  (or official pricing/checkout terms); if the official page is silent, left `null`
  even when third parties say "no card".
- `expires`: `never` = ongoing free plan; `monthly reset`/`daily reset` = recurring
  allowance; otherwise a short descriptive value.
- ⚠ = value could not be extracted from the official page itself (JS-rendered price
  cards or domain blocked to the fetcher) but multiple independent Dec-2026 readings
  of that official page agree unanimously, and the official page confirms the plan
  structure. Coordinator: please verify ⚠ values in a real browser before merging.

## Counts (the 60 selected entries)

| field | nulls before | filled | nulls after |
|---|---|---|---|
| card_required | 56 | 8 | 48 |
| expires | 35 | 31 | 4 |
| paid_from | 33 | 32 | 1 |
| **total** | **124** | **71** | **53** |

48 of 60 entries received at least one value. Most remaining nulls are
`card_required`, where official pages simply do not state it.

## Per entry

- **figma** — paid_from `$3/month` (Professional Collab seat; Full seat $16/mo).
  Source: https://www.figma.com/pricing/ . card_required left null: no explicit
  official statement found (site search only surfaced community plugins).
- **vercel** — expires `never` (Hobby free plan, ongoing), paid_from `$20/month`
  (Pro developer seat). Source: https://vercel.com/pricing . card null (only
  community posts mention it).
- **netlify** — expires `monthly reset` (300 credits/month, Free $0 forever),
  paid_from `$9/month` (Personal). Sources: https://www.netlify.com/pricing/ and
  Netlify credits docs. card null (FAQ only says paid plans accept cards).
- **supabase** — expires `never` (Free $0/mo plan; projects pause after 1 week of
  inactivity), paid_from `$25/month` (Pro). Sources: https://supabase.com/pricing ,
  https://supabase.com/llms-full.txt . card null (billing FAQ only lists paid methods).
- **cloudflare-workers** — card_required `false` ("You only need an email and a
  password" to create an account, https://www.cloudflare.com/plans ), expires
  `daily reset` (100k requests/day, limits reset 00:00 UTC), paid_from `$5/month`
  (Workers Paid minimum). Source: https://developers.cloudflare.com/workers/platform/pricing
- **cloudflare-pages** — card_required `false` (same account-creation statement),
  expires `monthly reset` (500 builds/month on Free;
  https://developers.cloudflare.com/pages/platform/limits ), paid_from
  `$20/month billed yearly` (Pro; $25 monthly). Source: https://www.cloudflare.com/plans/pro/
- **airtable** — card_required `false` ("Airtable's free plan requires no credit
  card to start", https://www.airtable.com/articles/ai-workflow-automation-tools ),
  paid_from `$20/user/month billed yearly` (Team). Source: https://airtable.com/pricing
- **midjourney** — card_required `true` (no free tier/trial; an active subscription
  must keep a payment method on file). Source:
  https://docs.midjourney.com/hc/en-us/articles/25385791792781-Editing-Your-Payment-Information .
  expires left null: nothing free that could expire.
- **chatgpt-app** — expires `never` (Free tier ongoing, limits reset). Source:
  https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq . card null (FAQ silent).
- **claude-app** — expires `never` ($0 Free plan), paid_from
  `$17/month billed yearly` (Pro; $20 billed monthly). Source: https://claude.com/pricing
- **gemini-app** — expires `never` (standard no-plan limits, refreshing). Source:
  https://support.google.com/gemini/answer/16275805
- **cursor** — expires `never` (Free $0 limited plan, ongoing; entry currently
  points at Grok Build pricing). Source: https://grok.com/pricing . card null
  (official page silent; third-party "no card" claims not used).
- **github-copilot-free** — expires `monthly reset` (2,000 completions/month on
  Free; page also says "No credit card required", card was already false).
  Source: https://github.com/features/copilot/plans
- **notion-ai-app** — expires `one-time trial allowance` (Limited Trial AI
  responses, amount unpublished; Notion help "complimentary AI responses"),
  paid_from `$20/user/month billed yearly` (Business, cheapest plan with full AI)
  ⚠ price not extractable from the JS pricing page; unanimous Dec-2026 readings of
  https://www.notion.com/pricing . card null.
- **leonardo-ai** — paid_from `$12/month` (Essential). Source:
  https://leonardo.ai/pricing . card null (page silent). Note for front A: existing
  expires `never` while tokens reset daily — not touched here.
- **elevenlabs** — expires `monthly reset` (10,000 credits/month, no rollover),
  paid_from `$5/month billed yearly` (Starter; $6 monthly) ⚠ elevenlabs.io blocked
  to the fetcher; values from multiple Dec-2026 readings of
  https://elevenlabs.io/pricing — verify before merge.
- **suno** — paid_from `$8/month billed yearly` (Pro; $10 monthly) ⚠ suno.com
  blocked to the fetcher; per revision note + multiple Dec-2026 readings of
  https://suno.com/pricing . card null.
- **cohere** — expires `monthly reset` (trial keys: 1,000 API calls/month),
  paid_from `pay-as-you-go per token` (production keys). Source:
  https://docs.cohere.com/docs/rate-limits . card null.
- **voyage-ai** — expires `one-time allowance; does not replenish` (first 200M
  tokens free per account/model), paid_from
  `pay-as-you-go per token, from $0.02 per 1M tokens`. Source:
  https://docs.voyageai.com/docs/pricing . card null.
- **recraft** — paid_from `$10/month billed yearly` (Basic; $12 monthly) ⚠ price
  not extractable from JS pricing page; unanimous Dec-2026 readings of
  https://recraft.ai/pricing . card null.
- **kling-ai** — expires `never` (Basic $0, free forever, no monthly credits),
  paid_from `$8.80/month` (Standard renewal; $10 list). Source:
  https://kling.ai/blog/kling-video-3-0-credit-cost-guide . card null.
- **windsurf** — expires `never` (Free $0 plan). Source: https://devin.ai/pricing .
  card null.
- **jetbrains-ai-assistant** — expires `monthly reset` (AI Free: 3 credits per
  30 days, quota resets every 30 days). Source: JetBrains help, licensing page.
  card null.
- **amazon-q-developer** — expires `never` ("perpetual Free Tier with monthly
  limits"). Source: https://aws.amazon.com/q/developer/pricing . card null.
- **google-jules** — expires `daily reset` (15 tasks/day, rolling 24h), paid_from
  `$19.99/month` (Google AI Pro). Sources: https://jules.google/docs/usage-limits ,
  Google One AI plans page. card null.
- **v0-by-vercel** — nothing filled: card null (pricing docs silent on card for Free).
- **lovable** — paid_from `$21/month billed yearly` (Pro, 100 credits; $25
  monthly). Source: https://docs.lovable.dev/introduction/subscription-plans . card null.
- **kiro** — expires `monthly reset` (perpetual Free, 50 credits/month), paid_from
  `$20/month` (Pro). Source: https://kiro.dev/pricing/ . card null (page says
  upgrading requires a valid card; silent on Free signup).
- **perplexity-app** — expires `never` (Free/Standard plan ongoing; 3 Pro
  Searches/day, 1 Research/month). Source:
  https://www.perplexity.ai/help-center/en/articles/11187416 . card null (page only
  requires a card for trials/promos, silent on standard Free).
- **huggingchat-app** — paid_from `$9/month` ⚠ (Hugging Face PRO; HuggingChat has
  no plan of its own — PRO is the paid tier; readings of
  https://huggingface.co/pricing , Nov-2026). expires/card left null: no published
  monthly allowance for the app itself (Inference Providers free credit is a
  separate surface), no official card statement.
- **synthesia** — nothing filled: card null (no "credit card" mention on
  https://www.synthesia.io/pricing ).
- **veed** — nothing filled: card null (https://www.veed.io/pricing only states
  accepted payment methods for paid plans).
- **manus** — nothing filled: card null (help.manus.im pricing article: Free $0,
  Pro from $20/mo; no card statement).
- **serpapi** — nothing filled: card null (serpapi.com blocked to the fetcher and
  `site:serpapi.com "credit card"` returns no official statement).
- **otter-ai** — paid_from `$8.33/user/month billed yearly` (Pro; $16.99 monthly)
  ⚠ price cards not extractable from https://otter.ai/pricing , but the official
  FAQ's student price ($6.67/mo billed $79.99/yr at 20% off) corroborates it and
  Dec-2026 readings of the official page agree. card null.
- **sentry** — expires `monthly reset` (Developer free plan baseline volume per
  billing cycle, e.g. 5,000 errors), paid_from `$29/month` (Team; pricing-page
  calculator shows $26/mo on annual/prepaid). Source: https://sentry.io/pricing/ .
  card null.
- **resend** — expires `monthly reset` (Free: 3,000 emails/month, "free-forever
  plan"), paid_from `$20/month` (Pro). Source: https://resend.com/pricing .
  card null (FAQ only says major cards accepted for payment).
- **neon** — expires `monthly reset` (Free: 100 CU-hours/project/month), paid_from
  `pay-as-you-go, no minimum monthly fee (Launch)`. Source:
  https://neon.com/docs/introduction/plans . card null.
- **convex** — expires `monthly reset` (Free included usage per month, hard caps),
  paid_from `pay-as-you-go beyond free limits (Starter, $0/month base)`
  (Professional is $25/developer/month). Source: https://www.convex.dev/pricing .
  card null.
- **appwrite-cloud** — expires `monthly reset` (official FAQ: on hitting Free
  limits, "wait for the next billing cycle, which resets usage limits"), paid_from
  `$25/month (Pro; Start $10/month in limited countries)` ⚠ plan cards not
  extractable from https://appwrite.io/pricing ; unanimous Dec-2026 readings of the
  official page. card null.
- **todoist-ai** — nothing filled: card null (no explicit official statement found).
- **asana-ai** — card_required `false` ("Try Asana for free. No credit card
  required", asana.com; help.asana.com trial article: "There's no credit card
  required, and no commitment to pay").
- **bitbucket-pipelines** — expires `monthly reset` (Free: 50 build minutes per
  month, shared per workspace). Source:
  https://www.atlassian.com/software/bitbucket/pricing . card null (FAQ only states
  cards accepted on the order form).
- **fal-ai** — nothing filled: card null (fal.ai "no credit card required"
  statements found refer to its free browser tools, not the API free runs).
- **sanity** — paid_from `$15/seat/month` (Growth). Source:
  https://www.sanity.io/pricing . card null.
- **framer** — nothing filled: card null (pricing FAQ only lists payment methods;
  "no credit card" hits are marketplace plugins, not Framer itself).
- **buffer** — card_required `false` ("Buffer has a free plan you can start on
  today, with no credit card required", https://buffer.com/made-for/publishers ;
  also buffer.com/integrations/canva).
- **mailchimp** — expires `monthly reset` (Free: 250 contacts, max 500 sends/month
  / 250 per day), paid_from `$13/month` (Essentials at 500 contacts) ⚠ price not
  extractable from https://mailchimp.com/pricing/marketing/ ; unanimous Dec-2026
  readings of the official page. card null.
- **calendly** — paid_from `$10/seat/month billed yearly` (Standard; $12 monthly)
  ⚠ price cards not extractable from https://calendly.com/pricing ; unanimous
  Dec-2026 readings of the official page. card null (FAQ only lists accepted cards).
- **cal-com** — paid_from `$12/user/month billed yearly` (Teams). Source:
  https://cal.com/pricing . card null.
- **deepl-api-developer** — nothing filled: card null and paid_from null (official
  help describes API Growth as fixed monthly/yearly price with included characters
  but does not state the amount; pricing page price not extractable). Sources:
  https://support.deepl.com/hc/en-us/articles/360021200939-DeepL-API-plans
- **hailuo-minimax** — card_required `false` ("sign up, no credit card required.
  You'll receive generation credits immediately", official blog
  https://blog.hailuoai.video/blog/seedream-5-review-ai-image-generator ).
- **cartesia** — paid_from `$5/month` (Pro; official FAQ: "Commercial use needs a
  paid plan, from $5 a month"). Source: https://www.cartesia.ai/pricing . card null.
- **novita-ai** — expires `never` (rotating $0-per-token open models as a standing
  catalog feature, not a time-boxed promo), paid_from `pay-as-you-go per token`.
  Source: https://blogs.novita.ai/are-there-any-open-source-llm-api-keys-available/
  (official blog). card null (blog states no-card only for OpenRouter/Groq).
- **siliconflow** — nothing filled: expires null ($1 free credits to start, no
  expiry stated on https://www.siliconflow.com/pricing ), card null.
- **zhipu-glm-zai** — expires `never` (GLM-4.7-Flash, GLM-4.5-Flash and
  GLM-4.6V-Flash listed as Free in the official pricing table). Source:
  https://docs.z.ai/guides/overview/pricing . card null.
- **gladia** — card_required `false` ("The free tier gives you 10 hours per month
  with all features enabled and no credit card required", official blog
  https://www.gladia.io/blog/how-to-build-an-ai-note-taker-complete-architecture-guide-with-async-transcription-and-llm-integration ;
  product pages: "No expiry, no credit card"). Note for front A: existing expires
  says free credits valid one year, which conflicts with the current 10h/month +
  no-expiry wording — not touched here.
- **rev-ai** — nothing filled: expires/card null (https://www.rev.ai/pricing lists
  pay-as-you-go rates with no free allowance; help.rev.ai only describes adding a
  card to buy credits).
- **ai21** — nothing filled: card null (no explicit official statement found).
- **reka** — expires `one-time allowance (3 hours indexed video)` (Vision free
  tier; storage auto-deletes after 30 days). Source:
  https://docs.reka.ai/vision/pricing . card null.

## ⚠ values to verify in a real browser before merging

notion-ai-app paid_from, elevenlabs expires+paid_from, suno paid_from,
recraft paid_from, huggingchat-app paid_from, otter-ai paid_from,
appwrite-cloud paid_from, mailchimp paid_from, calendly paid_from.
(10 fields across 9 entries; all other 61 filled fields come straight from an
official page read in this pass.)
