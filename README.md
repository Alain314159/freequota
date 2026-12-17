# 📡 Free Tier Radar

**Verified free tiers for AI APIs and developer services** — real limits,
whether a card is required, and when they expire. Every entry is checked
against the official pricing page, and a bot re-checks every source daily
and flags pages that changed (see `data/changes.json`).

🌐 **Browse & filter:** https://free-tier-radar-9n5.pages.dev/  
📦 **Dataset:** [`data/services.json`](data/services.json) (MIT, 115 services, last verified 2026-12-17)

## Why

Free-tier lists rot fast: limits get cut, cards become mandatory, credits
expire. This directory records the limit, the card requirement, the expiry
and the official source for every entry — and watches those sources so
changes surface instead of silently breaking your project.

## analytics

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Amplitude](http://www.amplitude.com/pricing) | 2M events/month, 10k session replays/month, unlimited seats, unlimited feature flags, 10 saved charts per org, 1-year data access | ✅ no | never |
| [Mixpanel](https://mixpanel.com/pricing) | Up to 1M events/month, 10k session replays/month, 1k monthly experiment users, up to 10 active feature flags, unlimited seats | ✅ no | never |
| [PostHog](https://posthog.com/pricing) | Per month, resetting: 1M analytics events; 5K session replay recordings; 1M feature flag requests; 100K error-tracking exceptions; 1,500 survey responses; 10 GB logs ingested; 1 project; unlimited team members; 1-year data retention | ✅ no | — |
| [Umami Cloud](https://umami.is/pricing) | Hobby: up to 100k events/month, 1 website, 6-month data retention, community support | ❔ | — |

## auth

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Auth0](https://auth0.com/pricing) | Free: up to 25,000 monthly active users; 1 tenant; 3 admins; unlimited social connections; passwordless and passkeys; 5 organizations; 1,000 machine-to-machine authentications; 1-day log retention; 1 custom domain | ✅ no | — |
| [Clerk](https://clerk.com/pricing) | Hobby (Free): 50,000 monthly retained users per app; unlimited applications; up to 3 dashboard seats; up to 3 social connections; 100 monthly retained organizations; custom domain; fixed 7-day session lifetime; 1-day log retention | ✅ no | — |
| [WorkOS](https://workos.com/pricing) | AuthKit user management free for first 1M monthly active users (then $2,500/month per additional 1M); staging environments free; Radar free for first 1,000 checks | ⚠️ yes | — |

## chat

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Ably](https://ably.com/pricing) | Free package: 500 monthly active users, 6,000,000 messages/month, 500 concurrent connections, 500 concurrent channels, full platform access | ✅ no | never |
| [Pusher Channels](https://pusher.com/channels/pricing) | Sandbox free: 200,000 messages/day, 100 concurrent connections, standard support | ❔ | never |

## ci

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [CircleCI](https://circleci.com/pricing/) | 30,000 credits/month, up to 5 active users/month, 30x concurrency, Docker/Windows/Linux/Arm/macOS/self-hosted runners; open source up to 400,000 credits/month for Linux/Arm/Docker | ✅ no | never |
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard GitHub-hosted runners free in public repositories and for self-hosted runners; GitHub Free private repos: $12 USD/month included compute usage (about 2,000 standard Linux 2-core minutes), 500 MB artifact storage, 10 GB cache per repository | ✅ no | — |
| [GitLab CI](https://about.gitlab.com/pricing) | GitLab.com Free: 400 compute minutes/month per top-level group on GitLab-hosted runners; 5 users per private top-level group; 10 GiB storage per project; self-hosted runners unlimited | ⚠️ yes | — |

## cms

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Contentful](https://www.contentful.com/pricing/) | 10 users, 2 roles, 2 locales, 100,000 API calls/mo, 50 GB CDN bandwidth/mo, 1 Starter Space (25 content types, 2 environments, 10,000 records) | ✅ no | never |
| [Hygraph](https://hygraph.com/pricing) | Hobby: 3 seats, 2 locales, 2 roles, 20 models, 10 components, 1,000 entries, 500,000 API calls/mo, 100 GB asset traffic/mo, unlimited asset storage (50 MB max upload), 1 environment | ✅ no | never |
| [Sanity](https://www.sanity.io/pricing) | 20 seats, 2 roles, 2 public datasets, 10,000 documents, 1M API CDN requests/mo, 250k API requests/mo, 100 GB assets, 100 GB bandwidth/mo | ❔ | never |
| [Storyblok](https://www.storyblok.com/pricing) | Starter: 1 space, 1 seat included (max 2), 100,000 API requests/mo, 100 GB traffic/mo, 2 locales, 20,000 stories, 2,000 assets | ✅ no | never |

## database

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Aiven](https://aiven.io/free-tier) | One free service per type: PostgreSQL (1 GB storage, 1 GB RAM), OpenSearch (20 GB storage, 4 GB RAM, up to 20 shards), Valkey (1 GB RAM) | ✅ no | never |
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

## design

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Figma](https://www.figma.com/pricing/) | Starter: unlimited drafts, 1 folder with 3 Design/Sites files, 3 FigJam files, 3 Slides files, 30-day version history, 500 AI credits/month (150/day) | ❔ | never |
| [Penpot Cloud](https://penpot.app/pricing) | Professional $0: up to 8 team members, unlimited viewers, 10 GB storage, 7 days version history/file recovery, all design/prototyping tools | ✅ no | never |

## docs

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Airtable](https://airtable.com/pricing) | Unlimited bases, 1,000 records/base, 1 GB attachments/base, up to 5 editors, 100 automation runs/workspace/month, 1,000 API calls/workspace/month, 500 AI credits/editor/month | ❔ | never |
| [Baserow Cloud](https://baserow.io/pricing?version=hosted) | 3,000 rows/workspace, 2 GB storage/workspace, 2,000 usage credits/month, 2 snapshots/workspace | ❔ | never |

## email

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Brevo](https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans) | 300 email sends/day; storage for up to 100,000 contacts; 1 marketing seat; marketing automation up to 2,000 contacts | ✅ no | — |
| [Mailchimp](https://mailchimp.com/pricing/marketing/) | 250 contacts, max 500 email sends/month or 250/day | ❔ | — |
| [MailerLite](https://www.mailerlite.com/pricing) | 250 subscribers, 2,500 monthly emails, 2 user seats | ✅ no | never |
| [Resend](https://resend.com/pricing) | 3,000 emails/month, max 100 emails/day; 3 domains; 3 inboxes; 30-day data retention; marketing free up to 1,000 contacts | ❔ | — |

## embeddings

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Jina AI](https://jina.ai/reader) | 10M free tokens with each new API key (non-commercial use); Reader 20 req/min without a key, 500 req/min with free key; Search 100 req/min; Embeddings/Reranker free key 100 req/min and 100K tokens/min | ✅ no | — |
| [Voyage AI](https://docs.voyageai.com/docs/pricing) | First 200M tokens free per account on voyage-4-large, voyage-4, voyage-4-lite, voyage-context-4, voyage-code-4, rerank-3 and rerank-3-lite; 50M free on voyage-finance-2 and voyage-law-2; multimodal: 200M text tokens + 150B pixels free | ❔ | — |

## error-tracking

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Bugsnag](https://www.bugsnag.com/pricing/) | 1 user, 7,500 events/month, 1M spans/month, 7-day data retention, 50+ platforms | ❔ | — |
| [Honeybadger](https://www.honeybadger.io/plans/) | Developer: 1 user, unlimited projects, 5,000 errors/month, 50 MB/day performance & logging, 1 uptime monitor, 1 status page, 15-day error retention | ✅ no | never |

## feature-flags

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Flagsmith](https://www.flagsmith.com/pricing) | 50,000 API requests/mo, 1 team member, 1 project, unlimited feature flags, environments, identities and segments | ❔ | never |
| [GrowthBook](https://www.growthbook.io/pricing) | Cloud Starter: up to 3 users, 1 project, unlimited feature flags, experiments and traffic, 1M managed-warehouse events/mo, 1M CDN requests/mo, 5 GB CDN bandwidth/mo | ✅ no | never |

## forms

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Formspree](https://formspree.io/plans) | 50 submissions/mo, unlimited forms/projects, 30-day submission archive, 2 linked emails, no file uploads | ❔ | never |
| [Web3Forms](https://web3forms.com/pricing) | 250 submissions/mo, unlimited forms and domains, 1 email recipient, 30-day submission history, hCaptcha and spam protection, custom redirect | ❔ | never |

## hosting

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [alwaysdata](https://www.alwaysdata.com/en/offers/) | 1 GB SSD, 256 MB RAM, 1/4 CPU, 3 days of backups, alwaysdata.net site address, email on own domain | ❔ | never |
| [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits) | 500 builds/month, 1 concurrent build, 20-minute build timeout, 20,000 files/site, 25 MiB max file size, 100 projects/account; static requests and bandwidth unlimited; Pages Functions share Workers Free quota of 100,000 requests/day | ❔ | — |
| [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/pricing) | 100,000 requests/day, 10 ms CPU time per invocation, 128 MB memory, 50 subrequests/request, up to 100 Workers; static asset requests free and unlimited | ❔ | — |
| [Deno Deploy](https://deno.com/deploy/pricing) | 1M requests/month, 20 GiB egress/month, 10 Active CPU-hours/month, 150 GiB-hours memory time/month, 10 apps, 5 custom domains, 1 GiB KV storage with 1M read units and 500K write units/month | ✅ no | Service shutdown announced for around April 2027 |
| [Fly.io](https://docs.fly.io/about/pricing) | $5 of usage/month with a card on file, up to 3 Machines and 3 Sprites, 5 GB volumes, 1 member; without a card, one-time $1 credit | ⚠️ yes | No-card $1 credit expires after 7 days; the $5/month Free plan itself does not expire |
| [Modal](https://modal.com/pricing) | Starter $0/month plus compute: $30/month free compute credits, 3 workspace seats, 250 containers, 10 GPU concurrency, 1 TiB/month free egress | ⚠️ yes | never |
| [Netlify](https://docs.netlify.com/manage/billing/billing-for-credit-based-plans/how-credits-work/) | 300 credits/month hard limit; production deploy 15 credits, bandwidth 20 credits/GB, compute 10 credits/GB-hour, web requests 2 credits/10,000, preview/branch deploys free, 1 concurrent build | ❔ | — |
| [Northflank](https://northflank.com/pricing) | Sandbox: up to $20/month of Northflank Cloud resources across 2 services, 2 jobs and 1 database; 1 BYOC cluster up to 12 vCPU/48 GB; always on | ⚠️ yes | never |
| [Oracle Cloud Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) | Ampere A1 Arm: 1,500 OCPU-hours + 9,000 GB-hours/month (equivalent to 2 OCPUs/12 GB RAM, 1-2 VMs); up to 2 AMD micro VMs (1/8 OCPU, 1 GB RAM each); 200 GB block volume storage total; plus Always Free databases, object storage and load balancer allowances | ⚠️ yes | — |
| [Railway](https://railway.com/pricing) | $5 of resource usage/month, 1 project with up to 3 services, up to 1 vCPU/0.5 GB RAM per service, 0.5 GB volume, 1 bucket (10 GB), one-click Postgres/Redis/MySQL/MongoDB, free static websites with unmetered static bandwidth | ✅ no | — |
| [Render](https://render.com/pricing) | Hobby workspace $0: 5 GB outbound bandwidth/month, 500 build pipeline minutes/month, up to 25 services; 750 free instance hours/workspace/month; free web service 512 MB RAM/0.1 CPU; free Postgres 1 GB; free Key Value 25 MB; free static sites | ✅ no | Free Postgres expires 30 days after creation, with a 14-day grace period to upgrade before deletion |
| [Replit](https://replit.com/discover/lp) | Starter $0: free daily Agent usage, built-in database, publish 1 live project | ✅ no | never |
| [Vercel](https://vercel.com/pricing) | 100 GB Fast Data Transfer/month, 1M CDN requests/month, 10 GB Fast Origin Transfer/month, 1M function invocations/month, 4 Active CPU-hours/month, 360 GB-hours provisioned memory/month, 200 projects, 100 deployments/day | ❔ | — |

## image

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cloudinary](https://cloudinary.com/pricing) | 25 monthly credits, 3 users / 1 account; 1 credit = 1,000 transformations OR 1 GB managed storage OR 1 GB image bandwidth | ✅ no | — |
| [ImageKit](https://imagekit.io/plans/) | Forever Free: 20 GB bandwidth/month, 3 GB DAM storage (fixed), 2 users, 500 video processing units/month, 650 extension units/month, 500 purge requests/month | ❔ | — |
| [Leonardo.Ai](https://leonardo.ai/pricing) | 150 fast tokens/day, reset daily with no rollover, Auto model only, public creations | ❔ | never |
| [Recraft](https://recraft.ai/pricing) | Limited free credits resetting daily, 3 generations per style/day, 3 image uploads/day, up to 2 images per generation, Recraft models only | ❔ | never |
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

## maps

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Mapbox](https://www.mapbox.com/pricing) | Per-product monthly free allowances, e.g. 50,000 GL JS map loads, 25,000 mobile Maps MAU, 100,000 temporary geocoding requests, 100,000 Directions requests, 50,000 Static Images requests | ⚠️ yes | never |
| [MapTiler](https://www.maptiler.com/cloud/pricing/) | 5,000 sessions/mo, 1,000 search sessions/mo, 2,000 3D sessions/mo, 100,000 API requests/mo, 5 GB storage (1 file), 5 custom styles, 1 API key | ✅ no | never |
| [openrouteservice](https://account.heigit.org/info/plans) | Standard (free for everyone): Directions 2,000/day (40/min), Geocoding 3,000/day (100/min), Matrix 500/day, Isochrones 500/day, Optimization 500/day, POIs 500/day, Elevation/Snap 2,000/day each, Export 100/day | ❔ | never |

## monitoring

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Sentry](https://sentry.io/pricing/) | Developer (Free): 1 user; 5,000 errors; 5M spans; 50 session replays; 5 GB logs; 1 GB attachments; 1 uptime monitor; 1 cron monitor; 10 custom dashboards; unlimited projects | ❔ | — |

## observability

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Axiom](https://axiom.co/pricing) | Personal: 500 GB/month data loading, 10 GB-hours/month query compute, 25 GB storage, 30-day retention, 1 user, 3 datasets, 3 monitors | ✅ no | never |
| [Grafana Cloud](https://grafana.com/pricing) | 10k metrics series, 50 GB logs, 50 GB traces, 50 GB profiles, 50k frontend sessions, 500 k6 virtual-user-hours/month, 3 users, 14-day retention | ✅ no | never |
| [Langfuse Cloud](https://langfuse.com/pricing) | Hobby: 50k units/month, 30 days data access, 2 users, all platform features with limits, 1,000 ingestion requests/min | ✅ no | never |
| [Weights & Biases](https://wandb.ai/site/pricing) | Free: up to 5 model seats, 5 GB storage/month, 1 GB Weave data ingestion/month, experiment tracking, registry, tracing and evals | ❔ | never |

## ocr

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [OCR.Space](https://ocr.space/ocrapi) | Free API: 25,000 requests/month (Engines 1/2) plus 1,000 Engine 3 conversions/month, 1 MB file limit, 3 PDF pages, 500 requests/day per IP | ❔ | never |

## other-dev

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Appwrite Cloud](https://appwrite.io/pricing) | 2 projects (shared resources), 5 GB bandwidth/month, 2 GB storage, 750K function executions/month, 75K monthly active users, 1 database/1 bucket/2 functions per project, 500K database reads + 250K writes/month, unlimited sites | ❔ | — |

## payments

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Paddle](https://www.paddle.com/pricing) | No monthly, migration or setup fee; 5% + 50c per Checkout transaction | ❔ | never |

## queues

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Inngest](https://www.inngest.com/pricing) | 50k executions/month, 500k events ingested/month, 5 concurrent steps, 5 seats, 100k queue depth, 50 realtime connections, 24-hour trace history | ✅ no | — |
| [Trigger.dev](https://trigger.dev/pricing) | $5 usage credits/month, 20 concurrent runs, 5 team members, 10 schedules, 1-day log retention | ❔ | — |

## scheduling

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Cal.com](https://cal.com/pricing) | Individuals: 1 user, unlimited booking links and calendar connections, unlimited meetings, Stripe/PayPal payments, 100+ app integrations | ❔ | never |
| [Calendly](https://calendly.com/pricing) | 1 user, 1 event type, 1 connected calendar, unlimited one-on-one meetings | ❔ | never |

## scraping

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Apify](https://apify.com/pricing) | Free plan: $5 of prepaid platform usage/month, $0.20/compute unit, 16 GB Actor RAM, 5 concurrent runs, community support | ❔ | never |
| [Browserless](https://www.browserless.io/pricing) | Free: 1,000 units/month (~8 browser hours, 1 unit = up to 30s), 2 concurrent browsers, 2-minute max session, CAPTCHA solving included | ✅ no | never |

## search-api

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Algolia](https://www.algolia.com/pricing/free-plan) | Free plan: 10K search requests/month, 50K records included, 5K recommendation requests/month, 5K crawls/month | ✅ no | — |
| [Brave Search API](https://api-dashboard.search.brave.com/documentation/pricing) | No standalone free plan. Each plan includes $5 free credit every month; Search plan is $5 per 1,000 requests at 50 req/sec, so credit covers about 1,000 searches/month | ⚠️ yes | Free monthly credit does not roll over |
| [Tavily](https://www.tavily.com/pricing) | Researcher plan: 1,000 API credits/month free, no credit card; basic search = 1 credit, advanced search = 2 credits; 100 req/min on free plan | ✅ no | Credits reset on the 1st of each month; no rollover |
| [Typesense Cloud](https://cloud.typesense.org/pricing) | One-time free allowance reported as first 720 cluster hours + 10 GB bandwidth for eligible configurations; no recurring monthly free tier | ✅ no | One-time allowance; does not replenish monthly |

## secrets

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Doppler](https://www.doppler.com/pricing) | Developer plan free for 3 users ($8/mo per additional user): 10 projects, 4 environments, 10 configs/environment, 5 config syncs, 50 service tokens, 3 days activity logs | ❔ | never |
| [Infisical](https://infisical.com/pricing) | Free $0 forever: 5 identities (human + machine), unlimited projects, 3 environments, 10 secret syncs | ❔ | never |

## security

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Snyk](https://snyk.io/plans/) | Free: 5 projects; 200 Open Source, 100 Code, 300 IaC and 100 Container tests/month; IDE, CLI and SCM integrations | ❔ | never |
| [SonarQube Cloud](https://www.sonarsource.com/plans-and-pricing/) | Free: private projects up to 50k lines of code, unlimited scanning of public repositories, up to 5 users, main branch and PR analysis, 30+ languages | ✅ no | never |

## sms

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Twilio](https://www.twilio.com/docs/usage/trials) | Trial: 100 SMS messages, 100 WhatsApp messages, 75 voice minutes, 3,000 emails, 10,000 Video participant minutes | ✅ no | trial 30 days |

## speech

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [AssemblyAI](https://www.assemblyai.com/docs/billing-and-pricing) | $50 free credits for new accounts for Pre-recorded STT, Real-time STT, Speech Understanding and Streaming TTS | ✅ no | Credits do not expire |
| [Cartesia](https://www.cartesia.ai/pricing) | 20,000 credits/month for TTS/STT plus $1/month prepaid voice-agent usage (about 33 agent minutes), 2 concurrent TTS requests, 1 phone number | ❔ | never |
| [Deepgram](https://deepgram.com/pricing) | $200 free credit for new accounts (roughly 43,000 minutes / 700+ hours of Nova-3 transcription), then pay-as-you-go | ✅ no | Free credit does not expire |
| [ElevenLabs](https://elevenlabs.io/pricing) | 10,000 credits/month shared across products (about 10,000 TTS characters on the website); no rollover | ✅ no | — |

## storage

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Backblaze B2](https://www.backblaze.com/cloud-storage/pricing) | First 10 GB storage always free; free egress up to 3x average monthly storage; Class A/B/C API calls free, first 2,500 Class D calls/day free | ❔ | never |
| [Cloudflare R2](https://developers.cloudflare.com/r2/pricing) | 10 GB-month Standard storage/month, 1 million Class A operations/month, 10 million Class B operations/month, free egress | ⚠️ yes | — |
| [UploadThing](https://uploadthing.com/#pricing) | 2GB App plan: $0/month for 2 GB storage | ❔ | — |

## testing

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Chromatic](https://www.chromatic.com/pricing) | Free: 5,000 billed snapshots/month (equivalent to 25,000 TurboSnaps), Chrome only, unlimited projects, users and collaborators | ✅ no | never |
| [Codecov](https://about.codecov.io/pricing/) | Developer free: 1 user for private repos, 250 private repo uploads/month, unlimited public repo uploads, unlimited public/private repositories | ❔ | never |

## translation

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [DeepL API Developer](https://www.deepl.com/pricing) | Free Developer plan: 1,000,000 characters total translation limit; does not reset | ❔ | until 1,000,000 characters used |

## uptime

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Better Stack](https://betterstack.com/pricing) | 10 monitors and heartbeats, 3-minute checks, 1 status page, Slack and email alerts | ❔ | — |
| [UptimeRobot](https://uptimerobot.com/pricing/) | 50 monitors, 5-minute monitoring interval, basic status pages, 5 integrations | ✅ no | never |

## video

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Daily](https://www.daily.co/pricing/video-sdk/) | First 10,000 participant-minutes/month free; then $0.004/participant-minute video+audio, $0.00099 audio-only | ❔ | never |
| [LiveKit Cloud](https://livekit.com/pricing) | Build free: 5,000 WebRTC participant-minutes/month, 1,000 agent session minutes/month, 50 GB downstream data, 100 concurrent connections, 5 concurrent agent sessions, $2.50 inference credits | ❔ | never |

## workflow-automation

| Service | Free tier | Card? | Expires |
|---|---|---|---|
| [Make](https://www.make.com/pricing) | 1,000 credits/month, 2 active scenarios, 15-minute minimum interval between scheduled runs, 3,500+ apps | ✅ no | never |
| [Zapier](https://zapier.com/pricing) | 100 tasks/month, 1 user, Zaps/Tables/Forms included | ✅ no | never |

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
