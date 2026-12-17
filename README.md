# 📡 Free Tier Radar

**Verified free tiers for AI APIs and developer services** — real limits,
whether a card is required, and when they expire. Every entry is checked
against the official pricing page, and a bot re-checks every source weekly
and flags pages that changed (see `data/changes.json`).

🌐 **Browse & filter:** https://free-tier-radar-9n5.pages.dev/  
📦 **Dataset:** [`data/services.json`](data/services.json) (MIT, 55 services, last verified 2026-12-17)

## Why

Free-tier lists rot fast: limits get cut, cards become mandatory, credits
expire. This directory records the limit, the card requirement, the expiry
and the official source for every entry — and watches those sources so
changes surface instead of silently breaking your project.

## analytics

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [PostHog](https://posthog.com/pricing) | Per month, resetting: 1M analytics events; 5K session replay recordings; 1M feature flag requests; 100K error-tracking exceptions; 1,500 survey responses; 10 GB logs ingested; 1 project; unlimited team members; 1-year data retention | ✅ no | — |

## auth

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Auth0](https://auth0.com/pricing) | Free: up to 25,000 monthly active users; 1 tenant; 3 admins; unlimited social connections; passwordless and passkeys; 5 organizations; 1,000 machine-to-machine authentications; 1-day log retention; 1 custom domain | ✅ no | — |
| [Clerk](https://clerk.com/pricing) | Hobby (Free): 50,000 monthly retained users per app; unlimited applications; up to 3 dashboard seats; up to 3 social connections; 100 monthly retained organizations; custom domain; fixed 7-day session lifetime; 1-day log retention | ✅ no | — |
| [WorkOS](https://workos.com/pricing) | AuthKit user management free for first 1M monthly active users (then $2,500/month per additional 1M); staging environments free; Radar free for first 1,000 checks | ⚠️ yes | — |

## ci

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard GitHub-hosted runners free in public repositories and for self-hosted runners; GitHub Free private repos: $12 USD/month included compute usage (about 2,000 standard Linux 2-core minutes), 500 MB artifact storage, 10 GB cache per repository | ✅ no | — |
| [GitLab CI](https://about.gitlab.com/pricing) | GitLab.com Free: 400 compute minutes/month per top-level group on GitLab-hosted runners; 5 users per private top-level group; 10 GiB storage per project; self-hosted runners unlimited | ⚠️ yes | — |

## database

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cloudflare D1](https://developers.cloudflare.com/d1/platform/pricing) | 5 million rows read/day, 100,000 rows written/day, 5 GB total storage, 10 databases, 500 MB max per database, 7-day point-in-time recovery | ❔ | — |
| [Convex](https://www.convex.dev/pricing) | 1M function calls/month, 0.5 GB database storage, 1 GB database I/O/month, 20 GB-hours action compute/month, 1 GB file storage, 0.5 GB search storage; query/mutation compute free | ❔ | — |
| [Firebase](https://firebase.google.com/pricing) | Spark (no-cost): Firestore Standard 1 GiB stored, 50K document reads/day, 20K writes/day, 20K deletes/day, 10 GiB egress/month; Auth no-cost up to 50K MAU; Hosting 10 GB storage, 360 MB/day transfer; Realtime Database 1 GB stored, 360 MB/day downloaded, 100 simultaneous connections | ✅ no | — |
| [MongoDB Atlas](https://www.mongodb.com/pricing) | Free cluster (M0): 512 MB storage, shared RAM and shared vCPU; max 100 read/write operations/sec and 500 concurrent connections per official free-cluster limits | ✅ no | — |
| [Neon](https://neon.com/docs/introduction/plans) | 100 projects; 100 CU-hours compute per project/month (autoscaling up to 2 CU / 8 GB RAM); 1 GB Postgres storage per project, 20 GB account total; 5 GB public network transfer per project/month; 10 branches per project; auth up to 60k MAU per project; 5 GB object storage per project | ❔ | — |
| [Pinecone](https://www.pinecone.io/pricing/) | Starter (free): up to 2 GB storage, 2M write units/month, 1M read units/month, 1 GB egress/month, up to 5 indexes, 100 namespaces/index, 1 project, up to 2 users; 5M embedding tokens/month per included model and 500 rerank requests/month | ✅ no | — |
| [Qdrant Cloud](https://qdrant.tech/pricing/) | Free Tier: single node with 0.5 vCPU, 1 GB RAM, 4 GB disk, plus free Cloud Inference on selected Qdrant-hosted models | ❔ | — |
| [Supabase](https://supabase.com/pricing) | 2 active projects; 500 MB database per project (shared CPU, 500 MB RAM); 50,000 monthly active users; 5 GB egress + 5 GB cached egress; 1 GB file storage; unlimited API requests | ❔ | — |
| [Turso](https://turso.tech/pricing) | 100 databases; 5 GB storage; 500 million rows read/month; 10 million rows written/month; 3 GB monthly syncs; 1-day point-in-time restore | ✅ no | — |
| [Upstash](https://upstash.com/pricing/redis) | Redis Free: 1 database; 250 MB data size; 500K commands/month; 10 GB monthly bandwidth; 10,000 max commands/sec | ✅ no | — |

## email

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Brevo](https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans) | 300 email sends/day; storage for up to 100,000 contacts; 1 marketing seat; marketing automation up to 2,000 contacts | ✅ no | — |
| [Resend](https://resend.com/pricing) | 3,000 emails/month, max 100 emails/day; 3 domains; 3 inboxes; 30-day data retention; marketing free up to 1,000 contacts | ❔ | — |

## embeddings

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Jina AI](https://jina.ai/reader) | 10M free tokens with each new API key (non-commercial use); Reader 20 req/min without a key, 500 req/min with free key; Search 100 req/min; Embeddings/Reranker free key 100 req/min and 100K tokens/min | ✅ no | — |
| [Voyage AI](https://docs.voyageai.com/docs/pricing) | First 200M tokens free per account on voyage-4-large, voyage-4, voyage-4-lite, voyage-context-4, voyage-code-4, rerank-3 and rerank-3-lite; 50M free on voyage-finance-2 and voyage-law-2; multimodal: 200M text tokens + 150B pixels free | ❔ | — |

## hosting

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits) | 500 builds/month, 1 concurrent build, 20-minute build timeout, 20,000 files/site, 25 MiB max file size, 100 projects/account; static requests and bandwidth unlimited; Pages Functions share Workers Free quota of 100,000 requests/day | ❔ | — |
| [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/pricing) | 100,000 requests/day, 10 ms CPU time per invocation, 128 MB memory, 50 subrequests/request, up to 100 Workers; static asset requests free and unlimited | ❔ | — |
| [Deno Deploy](https://deno.com/deploy/pricing) | 1M requests/month, 20 GiB egress/month, 10 Active CPU-hours/month, 150 GiB-hours memory time/month, 10 apps, 5 custom domains, 1 GiB KV storage with 1M read units and 500K write units/month | ✅ no | Service shutdown announced for around April 2027 |
| [Fly.io](https://docs.fly.io/about/pricing) | $5 of usage/month with a card on file, up to 3 Machines and 3 Sprites, 5 GB volumes, 1 member; without a card, one-time $1 credit | ⚠️ yes | No-card $1 credit expires after 7 days; the $5/month Free plan itself does not expire |
| [Netlify](https://docs.netlify.com/manage/billing/billing-for-credit-based-plans/how-credits-work/) | 300 credits/month hard limit; production deploy 15 credits, bandwidth 20 credits/GB, compute 10 credits/GB-hour, web requests 2 credits/10,000, preview/branch deploys free, 1 concurrent build | ❔ | — |
| [Oracle Cloud Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) | Ampere A1 Arm: 1,500 OCPU-hours + 9,000 GB-hours/month (equivalent to 2 OCPUs/12 GB RAM, 1-2 VMs); up to 2 AMD micro VMs (1/8 OCPU, 1 GB RAM each); 200 GB block volume storage total; plus Always Free databases, object storage and load balancer allowances | ⚠️ yes | — |
| [Railway](https://railway.com/pricing) | $5 of resource usage/month, 1 project with up to 3 services, up to 1 vCPU/0.5 GB RAM per service, 0.5 GB volume, 1 bucket (10 GB), one-click Postgres/Redis/MySQL/MongoDB, free static websites with unmetered static bandwidth | ✅ no | — |
| [Render](https://render.com/pricing) | Hobby workspace $0: 5 GB outbound bandwidth/month, 500 build pipeline minutes/month, up to 25 services; 750 free instance hours/workspace/month; free web service 512 MB RAM/0.1 CPU; free Postgres 1 GB; free Key Value 25 MB; free static sites | ✅ no | Free Postgres expires 30 days after creation, with a 14-day grace period to upgrade before deletion |
| [Vercel](https://vercel.com/pricing) | 100 GB Fast Data Transfer/month, 1M CDN requests/month, 10 GB Fast Origin Transfer/month, 1M function invocations/month, 4 Active CPU-hours/month, 360 GB-hours provisioned memory/month, 200 projects, 100 deployments/day | ❔ | — |

## image

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cloudinary](https://cloudinary.com/pricing) | 25 monthly credits, 3 users / 1 account; 1 credit = 1,000 transformations OR 1 GB managed storage OR 1 GB image bandwidth | ✅ no | — |
| [ImageKit](https://imagekit.io/plans/) | Forever Free: 20 GB bandwidth/month, 3 GB DAM storage (fixed), 2 users, 500 video processing units/month, 650 extension units/month, 500 purge requests/month | ❔ | — |
| [Replicate](https://replicate.com/pricing) | No published recurring free tier or free-credit amount; select models can be run free for a limited time before billing setup is required | ✅ no | One-time limited free runs; no monthly reset published |

## llm-api

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cerebras Inference](https://www.cerebras.ai/pricing) | No permanent free tier. One-time $5 Free Trial credit; gpt-oss-120b trial limits 5 RPM, 30K uncached TPM, 90K total TPM, 1M tokens/hour and 1M tokens/day | ⚠️ yes | 30 days after credit is granted/activated |
| [Cohere](https://docs.cohere.com/docs/rate-limits) | Free trial key: 1,000 API calls/month; Chat 20 req/min per model, Rerank 10 req/min, Embed 2,000 text inputs/min | ❔ | — |
| [Fireworks AI](https://docs.fireworks.ai/faq-new/billing-pricing/what-happens-when-i-finish-my-1-dollar-credit) | No advertised standing free tier; official billing FAQ implies a $1 starter credit, after which accounts without a payment method are suspended. Accounts with no payment method or no credits are capped at 10 RPM | ✅ no | — |
| [GitHub Models](https://docs.github.com/en/github-models) | None: fully retired as of 2026-07-30; playground, model catalog, inference API and BYOK are no longer available | ❔ | Retired 2026-07-30 |
| [Google AI Studio / Gemini API](https://ai.google.dev/gemini-api/docs/pricing) | Free input/output tokens on limited models (e.g. Gemini 4 Hydrogen, Gemini 3.8 Flash, Flash-Lite models); per-project RPM/TPM/RPD limits are shown in AI Studio, not published as one public table | ✅ no | — |
| [Groq](https://console.groq.com/docs/rate-limits) | Main chat models (gpt-oss-120b, gpt-oss-20b, qwen3.8-27b): 10 requests/min, 100 requests/day, 8K tokens/min, 200K tokens/day per organization; Whisper: 10 req/min, 100 req/day, 1,800 audio sec/hour, 7,200/day | ✅ no | — |
| [Hugging Face Inference Providers](https://huggingface.co/docs/inference-providers/pricing) | No free inference credits for free accounts: monthly credits = None, purchase required. PRO ($9/month) includes $2.00/month compute credits | ⚠️ yes | — |
| [Mistral La Plateforme / Studio](https://mistral.ai/pricing/) | No free API usage: Free mode includes a monthly allowance for trying Vibe/Studio only; API model requests fail with HTTP 402 until pay-as-you-go prepaid credits or a Pro/Team plan is enabled | ⚠️ yes | — |
| [NVIDIA NIM / build.nvidia.com](https://build.nvidia.com/ibm) | All models free to prototype with; free tier up to 40 requests/min for most models, no per-token billing; personal limit shown in dashboard | ✅ no | — |
| [OpenRouter (free models)](https://openrouter.ai/collections/free-models) | :free models: 20 requests/min and 50 requests/day; 1,000 requests/day after buying at least $10 of credits in total | ✅ no | — |
| [SambaNova Cloud (SambaCloud)](https://cloud.sambanova.ai/plans/pricing) | Free tier (no payment method linked): 20 requests/min, 20 requests/day and 200,000 tokens/day per model | ✅ no | — |
| [Together AI](https://docs.together.ai/docs/administration/billing) | No free trial or standing free tier. First credit purchase minimum $15 per organization before API key creation; prepaid credits do not expire | ⚠️ yes | — |

## monitoring

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Sentry](https://sentry.io/pricing/) | Developer (Free): 1 user; 5,000 errors; 5M spans; 50 session replays; 5 GB logs; 1 GB attachments; 1 uptime monitor; 1 cron monitor; 10 custom dashboards; unlimited projects | ❔ | — |

## other-dev

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Appwrite Cloud](https://appwrite.io/pricing) | 2 projects (shared resources), 5 GB bandwidth/month, 2 GB storage, 750K function executions/month, 75K monthly active users, 1 database/1 bucket/2 functions per project, 500K database reads + 250K writes/month, unlimited sites | ❔ | — |

## search-api

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Algolia](https://www.algolia.com/pricing/free-plan) | Free plan: 10K search requests/month, 50K records included, 5K recommendation requests/month, 5K crawls/month | ✅ no | — |
| [Brave Search API](https://api-dashboard.search.brave.com/documentation/pricing) | No standalone free plan. Each plan includes $5 free credit every month; Search plan is $5 per 1,000 requests at 50 req/sec, so credit covers about 1,000 searches/month | ⚠️ yes | Free monthly credit does not roll over |
| [Tavily](https://www.tavily.com/pricing) | Researcher plan: 1,000 API credits/month free, no credit card; basic search = 1 credit, advanced search = 2 credits; 100 req/min on free plan | ✅ no | Credits reset on the 1st of each month; no rollover |
| [Typesense Cloud](https://cloud.typesense.org/pricing) | One-time free allowance reported as first 720 cluster hours + 10 GB bandwidth for eligible configurations; no recurring monthly free tier | ✅ no | One-time allowance; does not replenish monthly |

## speech

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [AssemblyAI](https://www.assemblyai.com/docs/billing-and-pricing) | $50 free credits for new accounts for Pre-recorded STT, Real-time STT, Speech Understanding and Streaming TTS | ✅ no | Credits do not expire |
| [Deepgram](https://deepgram.com/pricing) | $200 free credit for new accounts (roughly 43,000 minutes / 700+ hours of Nova-3 transcription), then pay-as-you-go | ✅ no | Free credit does not expire |
| [ElevenLabs](https://elevenlabs.io/pricing) | 10,000 credits/month shared across products (about 10,000 TTS characters on the website); no rollover | ✅ no | — |

## storage

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cloudflare R2](https://developers.cloudflare.com/r2/pricing) | 10 GB-month Standard storage/month, 1 million Class A operations/month, 10 million Class B operations/month, free egress | ⚠️ yes | — |
| [UploadThing](https://uploadthing.com/#pricing) | 2GB App plan: $0/month for 2 GB storage | ❔ | — |

## Contributing

Found a free tier that's missing, or a limit that changed? Open a PR editing
`data/services.json` — every entry needs an official `source_url` proving the
limit. No source, no merge.

## Support

If this saved you from a surprise bill, a star helps others find it.
Donations in USDT on **BNB Smart Chain (BEP-20) only**:

`0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372`

⚠️ Send only BNB Smart Chain assets to this address; other networks will be lost.

## License

MIT. Limits belong to their respective services; always confirm on the
official page before depending on a free tier in production.
