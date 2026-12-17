# Free-tier dataset research notes

Verified 2026-12-17 against official pricing/docs pages (source_url per entry in
`services.json`). 55 entries. Where an official page blocked the text fetcher or
did not render a table, limits were corroborated by multiple Dec 2026 secondary
sources citing the official page and the entry is flagged below as uncertain.

## High confidence (read directly from official pricing/docs)

- LLM/search: Groq, Cerebras, OpenRouter, Mistral, Cohere, Hugging Face,
  Together, SambaNova, NVIDIA NIM, GitHub Models, Voyage, Tavily, Brave.
- Speech/image/vector: Deepgram, AssemblyAI, Replicate, Cloudinary, ImageKit,
  UploadThing, Pinecone, Qdrant, Algolia.
- Hosting/storage: Cloudflare Workers/Pages/R2/D1, Vercel, Netlify, Railway,
  Deno Deploy, Fly.io, Oracle Always Free, Convex.
- Database/auth/etc: Supabase, Neon, Turso, Upstash, MongoDB Atlas, Firebase,
  Resend, Brevo, PostHog, Sentry, GitHub Actions, Clerk, Auth0, WorkOS.

## Uncertain / needs a manual re-check before publishing claims

- **Google Gemini API**: exact free RPM/RPD per model is not published as a
  public table; only qualitative limits + AI Studio dashboard. Entry is
  qualitative on purpose.
- **Fireworks AI**: $1 starter credit is implied by the official billing FAQ,
  not advertised on the pricing page. Treat as unconfirmed for new accounts.
- **Jina AI**: jina.ai blocked the fetcher; 10M free tokens etc. corroborated
  by Dec 2026 secondary checks quoting the official Reader page.
- **ElevenLabs**: pricing page blocked; 10,000 credits/month corroborated by
  Dec 2026 sources citing elevenlabs.io/pricing.
- **Typesense Cloud**: 720 cluster hours + 10 GB one-time allowance did not
  render in fetched official pricing text; corroborated by secondary sources.
- **GitLab CI**: about.gitlab.com/pricing blocked; 400 min / 5 users / 10 GiB
  and shared-runner card verification corroborated by secondary sources.
- **Appwrite Cloud**: pricing compare table did not render; figures from
  official Appwrite posts (2026-09-21), not the table itself.
- **Render**: figures from official Render articles/docs summarizing pricing,
  not the pricing table directly.
- **Railway**: current docs say $5/month free credit; some older Railway pages
  still say $1/month (treated as outdated). Re-check at signup.
- **Sentry**: official table prints no period next to volumes; monthly cadence
  is from secondary sources.
- **Upstash**: same official page shows 250 MB (plan card/FAQ) and 256 MB
  (compare table).
- **card_required = null** (not stated on official pages checked): Cohere,
  Voyage, ImageKit, UploadThing, Qdrant, Cloudflare Workers/Pages/D1, Vercel,
  Netlify, Convex, Appwrite, Supabase, Neon, Resend, Sentry, GitHub Models
  (retired). Secondary sources generally say no card for Supabase/Neon/Vercel,
  but that was not verified officially, so null stands.

## Entries with NO current free tier (kept deliberately for the changes feed)

Mistral (Experiment tier removed), Hugging Face Inference (free credit
removed), Together AI (never had one; $15 first purchase), GitHub Models
(retired), Replicate (limited free runs only, no published amount).
fal.ai was dropped from the dataset: no standing free API tier and no signup
credit could be verified on an official page.

## 2026 free-tier cuts / removals (changes-feed material)

- **Groq** (2026-12-14): main chat models 30 RPM / 1,000 RPD -> 10 RPM /
  100 RPD. https://console.groq.com/docs/rate-limits
- **Mistral** (early Nov 2026): free Experiment API tier removed; Free mode
  has no API usage (HTTP 402).
  https://docs.mistral.ai/admin/billing-usage/usage-limits
- **Hugging Face** (by Nov 2026): free monthly inference credit (~$0.10)
  removed; free accounts get None.
  https://huggingface.co/docs/inference-providers/pricing
- **GitHub Models** (2026-07-30): fully retired (playground, catalog,
  inference API, BYOK). https://docs.github.com/en/github-models
- **Brave Search API** (Feb 2026): free 2,000 queries/month plan removed,
  replaced by $5/month credit with card required.
  https://api-dashboard.search.brave.com/documentation/pricing
- **Cerebras** (2026): permanent free tier replaced by $5 / 30-day trial
  credit requiring a verified payment method.
  https://inference-docs.cerebras.ai/support/rate-limits
- **Together AI** (2026): first-purchase minimum raised $5 -> $15, no trial.
  https://docs.together.ai/docs/administration/billing
- **Algolia** (Aug 2026): included records 1,000,000 -> 50,000;
  recommendation requests/crawls 10,000 -> 5,000/month.
  https://www.algolia.com/pricing/free-plan
- **Firebase** (2026-02-03): Cloud Storage removed from Spark plan; Blaze
  required (no-cost quota remains on Blaze). Remote Config fetches billed
  beyond 100K/day from 2026-09-01. https://firebase.google.com/pricing
- **Oracle Always Free** (2026): Ampere A1 halved, 4 OCPU/24 GB -> 2 OCPU/
  12 GB. https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- **Netlify** (2026-04-14): bandwidth/compute credit rates doubled
  (10->20 credits/GB, 5->10 credits/GB-hour), halving what 300 free credits
  buy. https://www.netlify.com/changelog/tag/billing/
- **Deno Deploy** (2026): free limits reduced vs GA (egress 100 GB -> 20 GiB,
  CPU 15h -> 10h); service shutdown announced ~April 2027 after Cloudflare
  acquisition. https://deno.com/deploy/pricing
- **Appwrite** (2026): Free projects pause after 1 week inactivity; Education
  plan projects 10 -> 2 (2026-04-07). https://appwrite.io/changelog/entry/2026-04-07
- **Upstash** (unconfirmed, secondary only): free Redis databases reportedly
  10 -> 1 and data cap 256 -> 250 MB between Sep-Nov 2026.

## 2026 increases (also feed-worthy)

- **Clerk** (2026-02-05): free 10,000 -> 50,000 monthly retained users.
- **Neon**: Free raised to 100 projects / 100 CU-hours / 1 GB per project.
- **Railway**: Free credit $1 -> $5/month. **Fly.io**: new $5/month Free plan
  (card required) replacing the old no-free-tier model.
- **GitHub Actions** (Oct 2026): allowance restated minutes -> dollars
  ($12 Free, equivalent value, not a cut).
