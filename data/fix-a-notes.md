# Fix A — evidence (checked 2026-12-17, official pages; services.json NOT edited)

Patch: `data/fix-a.json` (16 ids). Convention: paid_from = monthly-billed price first, billed-yearly in parentheses.

## fish-audio — expires never → monthly reset
- Source: https://fish.audio/plan/
- Evidence (fetched): Free Tier "$0/month, No credit card needed, 8,000 credits monthly"; FAQ: "Credits get replenished and reset each month." / "Monthly quotas reset at the beginning of each billing cycle. Unused minutes do not roll over to the next month."
- Patch: expires = monthly reset, no rollover (was "never").

## kilo-code — outdated 5% note
- Source: https://kilo.ai/pricing
- Evidence (fetched full page): FAQ "Provider rates are passed through without markup; cloud compute is a separate cost." No mention of a 5% processing fee anywhere on the current official pricing page (secondary pages from Oct–15 Dec 2026 still quoted an older FAQ with the 5% fee, hence outdated).
- Patch: notes remove the 5% claim, state it is no longer stated on the official page (not asserted abolished). free_tier unchanged (still accurate: free platform, Auto Free/BYOK/local).

## google-flow — peak-hours restriction omitted
- Source: https://support.google.com/flow/answer/16526234
- Evidence: "During peak hours, roughly 2 PM to 5 PM UTC, you may not be able to generate videos without a subscription." / "You can still generate images and use the Google Flow Agent." / "With or without a subscription, you receive 50 Google Flow credits per day."
- Patch: free_tier + notes add the 2–5 PM UTC peak-hours video restriction for non-subscribers.

## dify / canva-ai-app — paid_from annual vs monthly
- Dify source: https://dify.ai/pricing/dify-cloud — fetched: annual view "Professional $590 per workspace / year", comparison table "Professional $59 Per workspace/month Save $118 with annual billing". So $59 is the monthly-billed price, NOT billed annually (old text was wrong).
  - Patch: paid_from = "$59/workspace/month billed monthly ($590/workspace/year billed annually, Professional)".
- Canva source: https://www.canva.com/learn/canva-pro-vs-canva-enterprise/ (official; pricing page itself blocked the fetcher with "Unsupported client", search index of canva.com/en_gb/pricing shows Pro US$18/month) — "US$12/month per person billed yearly (US$144/year), or US$18 month-to-month" (US prices).
  - Patch: id is `canva-ai-app` (no plain `canva` id); paid_from = "US$18/month Pro billed monthly (US$12/month billed yearly, US$144/year)".

## make — access_type api → app (API excluded from free)
- Source: https://www.make.com/pricing
- Evidence (fetched): Free includes 1,000 credits/month, visual builder, 3,500+ apps, 15-min interval; "Access to the Make API" appears under Core ("Everything in Free, plus: … Access to the Make API"); comparison row "Access to 300+ Make API endpoints" = "Not included" for Free, 60/min Core.
- Patch: access_type api → app; free_tier/notes state no Make API on Free.

## kaiber — source_url third-party → official
- Source: https://helpcenter.kaiber.ai/articles/6291249-kaiber-plans-what-you-need-to-know (official help center, fetched; updated 2026-06-17)
- Evidence: "$5 5-Day Trial … 500 credits … convert to a Creator Monthly plan"; "Starter is $10/mo. (or $8/mo. on an annual plan), with 500 credits per month"; Creator $29/mo ($23 annual) 1,500; Pro $99/mo ($79 annual) 5,000; "Credits don't expire and roll over month to month".
- Patch: source_url saaspic.com → official help center; notes rewritten from it, UNCERTAIN marker removed; paid_from normalized with annual note; expires stays null (help center vs terms conflict retained).

## koyeb — free-tier text unsupported by source
- Source: https://www.koyeb.com/docs/faqs/pricing (official pricing FAQ, fetched)
- Evidence: "Is there a free tier? Each organization has access to: One free web Service in the Frankfurt or Washington, D.C. regions with 512MB of RAM, 0.1 vCPU, and 2GB of SSD. One free PostgreSQL database limited to 5 hours of active time and 1GB of storage." Also: card required, "$29 pre-authorization hold", "Pro plan costs $29, with $10 of compute usage included per month", and FAQ still says downgrade to Starter is possible (conflicts with Feb 2026 Mistral announcement closing Starter to new sign-ups).
- Patch: source_url blog announcement → pricing FAQ (which actually supports the free service/DB wording); notes cite FAQ wording + flag the Starter conflict. free_tier text itself was accurate.

## pika — free_models "All models" but 0 credits
- Source: https://pika.art/pricing
- Evidence: Free "$0", "Monthly credits: 0 · credit packs only", "Try all models with credit packs", "All models".
- Patch: free_models → null; notes: all models open only with purchased credits, nothing generates free.

## ideogram / venice-ai — free_models vs no free
- Ideogram source: https://docs.ideogram.ai/plans-and-billing/available-plans (existing source_url; entry already verified: new accounts since 2026-11-26 zero free credits, legacy 30/week).
  - Patch: free_models → null for new users; legacy exception stays in notes.
- Venice source: https://venice.ai/pricing — Free: "Base AI models, 10 text prompts per day, 15 image prompts per day, API Access (pay with credits)", monthly credits 0. So Venice DOES have a recurring free app allowance; the entry is framed as llm-api with has_free_tier=false.
  - Patch: free_models qualified as app-only, no free API models. NOTE for coordinator: has_free_tier left false (API framing); if the directory counts service-level free app access, Venice would flip to true under the criterion below — decision needed, not assumed here.

## brave-search-api vs coze — ONE criterion
Criterion: recurring free allowance usable without paying = free tier; one-time/trial credit (incl. requiring card/payment) alone = not free.
- Brave source: https://api-dashboard.search.brave.com/documentation/pricing (existing source_url) — each plan includes $5 free credit every month (recurring, no rollover), Search $5/1,000 requests, card required to activate, prepaid can be $0. Recurring + usable without paying (card ≠ payment) ⇒ has_free_tier false → **true**; free_tier/notes/decision_notes/paid_from updated, "no standalone free plan" kept explicit.
- Coze sources: https://docs.coze.com/guides/token ("Each account is granted 30 free API calls and 100 Web SDK calls" — one-time) and https://docs.coze.com/guides/workflow_limits ("Each workflow offers 10 free test runs per day" — recurring daily).
  - Coze has_free_tier=true **stands**, but on the recurring daily test runs, not the one-time API/SDK quota; free_tier/notes reworded to say so.

## chatgpt-app — GPT-6 Luna vs GPT-5.6 Luna
- Source: https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq
- Evidence (official FAQ, current): "Free users have access to GPT-5.6 Luna." Pricing/marketing pages say GPT-6 Luna — official pages conflict.
- Patch: free_models now leads with GPT-5.6 Luna per the FAQ (source of record) and flags the pricing-page conflict; notes updated. (benchmark field still says GPT-6 Luna — coordinator may want to align it.)

## adobe-express — generative credits in free?
- Source: https://www.adobe.com/express/pricing (official compare table)
- Evidence: compare row "Generative credits: – (Free), 250 per month (Premium), 4,000 per month"; Free instead: "Free daily generations" / "Limited free use" for specific AI features. The plan tagline "limited generative AI credits and assets" conflicts with Adobe's own table.
- Patch: free_tier/notes: no monthly generative-credits allocation on Free; free daily generations, number unpublished.

## zapier — Forms in free?
- Source: https://help.zapier.com/hc/en-us/articles/32337438839565-What-s-included-in-Zapier-s-Free-plan (official help)
- Evidence: Free plan: "Unlimited assets: Create as many Zap workflows, tables, and forms as you want", "100 tasks", "2,500 records", "10 pages: Create up to 10 form project pages", single user.
- Patch: yes, Forms included; free_tier adds unlimited assets + 2,500 records / 10 form pages; notes cite it.
