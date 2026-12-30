# 📡 FreeQuota

[![Daily check](https://github.com/Alain314159/freequota/actions/workflows/weekly-check.yml/badge.svg)](https://github.com/Alain314159/freequota/actions/workflows/weekly-check.yml) [![Services](https://img.shields.io/badge/services-628-blue)](data/services.json) [![License: MIT](https://img.shields.io/badge/code-MIT%20%7C%20dataset-CC%20BY%204.0-green)](LICENSE)

**Verified free tiers for AI APIs and developer services** — real limits,
whether a card is required, and when they expire. Every entry is checked
against its official page, and a bot re-checks source pages daily where
they can be fetched, flagging pages that changed for human
re-verification (unreviewed flags are not published).

🌐 **Browse & filter:** https://freequota.pages.dev/  
📰 **Changes:** https://freequota.pages.dev/changes/ · **En español:** https://freequota.pages.dev/es/ (categorías, alternativas, comparaciones, cambios, estadísticas, datos, insignia, metodología; fichas en inglés) · **Methodology:** https://freequota.pages.dev/methodology/  
📦 **Dataset:** [`data/services.json`](data/services.json) (dataset CC BY 4.0, attribution required; code MIT, 628 services: 417 with a real free tier (recurring, open), 11 with a finite free quota (open, does not renew), 2 with a free tier but winding down, 198 with no free tier; last verified 2026-12-30) · CSV/schema/manifest https://freequota.pages.dev/data/ · Hugging Face dataset [zorvanx/freequota-free-tiers](https://huggingface.co/datasets/zorvanx/freequota-free-tiers) (package [`data/hf-kaggle/`](data/hf-kaggle/), synced by `scripts/export_dataset.py`, `--check` reports drift) · Zenodo archive by zorvanx, concept DOI [10.5281/zenodo.25769525](https://doi.org/10.5281/zenodo.25769525) (version DOI 10.5281/zenodo.25769526)  
📰 **Weekly newsletter:** https://freequota.pages.dev/newsletter/ (one email a week at most, only with verified changes, double opt-in) · **Claim your listing (free):** https://freequota.pages.dev/claim/ (domain proof; never affects ranking or verified status)  
🏷️ **Verified badge:** embed the dated per-service badge (shows its `verified_at` date) — docs https://freequota.pages.dev/badge/ · en español https://freequota.pages.dev/es/badge/  
🤖 **Bot coverage:** 610 primary + 17 secondary = 627/628 entries have an automated check. Primary means the
bot hashes the official pricing/source page; secondary means that page blocks
the bot, so it hashes a secondary official page instead (`check_url`: docs,
changelog, status page or official releases) — a weaker signal, counted
separately. Coverage counts entries with a stored snapshot; on 2026-12-29 the bot actually fetched 609 pages (592 primary + 17 secondary), 23 failed, 66 flagged pending review. The other 1 entries have no automated check yet and are
queued for manual review in the weekly `coverage-review` issue. A flagged
change means the checked page changed and the entry needs human
re-verification — it does not by itself prove the limit changed.

💛 **Donate:** if this saved you from a surprise bill, a star helps others
find it. Donations (any amount, optional public donors wall) at https://freequota.pages.dev/#support.
Donations are voluntary and irreversible, with no live total or progress bar claimed.
🤖 **For agents:** read-only JSON API `https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1` and remote MCP (Streamable HTTP, no auth) `https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/mcp` — tools buscar_servicios/obtener_servicio/listar_categorias/cambios_recientes/historial_servicio/estadisticas; docs https://freequota.pages.dev/developers/ · llms.txt https://freequota.pages.dev/llms.txt · llms-full.txt https://freequota.pages.dev/llms-full.txt  
🏢 **Sponsor (businesses):** https://freequota.pages.dev/sponsor/ — founding sponsorship is
separate from donations: 3 rotating labelled slots, 29 USDT for 30 days,
50-click guarantee (next month free under 50 clicks), logo/link here and
on the sponsors page, price locked 6 months for founders. Paid placement
never affects ranking, inclusion or recorded limits.
USDT on **BNB Smart Chain (BEP-20) only**: `0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372` — send only BNB Smart Chain assets to this address;
other networks/assets will be lost.

## Why

Free-tier lists rot fast: limits get cut, cards become mandatory, credits
expire. This directory records the limit, the card requirement, the expiry
and the official source for every entry — and watches those sources so
changes surface instead of silently breaking your project.

🚫 marks entries with **no free tier** (trial-only, credits-only or cut),
kept so the absence is documented instead of rediscovered. Card column:
✅ no card, ⚠️ card required, ❔ not stated on the official page.
Card requirement is unknown (official page silent, never guessed) for 242 of 628 tracked services (38.5%), including 149 of the 417 with a real free tier.

## ai-agents

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [AgentGPT](https://agentgpt.reworkd.ai/plan) 🚫 no free tier | Free Trial plan: 5 demo agents/day, GPT-3.5-Turbo, limited plugins/web search | ❔ | trial plan; end date not stated | [official](https://agentgpt.reworkd.ai/plan) |
| [AutoGPT](https://agpt.co/pricing) 🚫 no free tier | No free tier on hosted cloud; 7-day Pro trial, card required. Self-hosted Platform is free to run with your own infrastructure/model keys | ⚠️ yes | trial 7 days | [official](https://agpt.co/pricing) |
| [Axiom.ai](https://axiom.ai/pricing/) 🚫 no free tier | No free tier (official FAQ): free trial of up to 2 hours successful runtime, does not renew, no card to start | ✅ no | trial 2 hours runtime | [official](https://axiom.ai/docs/faq/subscriptions-and-accounts/) |
| [Bardeen](https://www.bardeen.ai/pricing) | Free plan: 100 credits/month (standard actions 1 credit/row, enrichment 3 credits/row) | ❔ | never | [official](https://www.bardeen.ai/pricing) |
| [Browse AI](https://www.browse.ai/pricing) | Free forever: 50 credits/month (up to 50 pages and/or 2,500 rows), 2 domains, 3 team members, unlimited robots, REST API/webhooks and residential proxies included, no card | ✅ no | never | [official](https://www.browse.ai/pricing) |
| [Coze](https://docs.coze.com/guides/token) | Free to build with recurring daily allowance: 10 free workflow test runs per day per workflow; plus one-time quotas of 30 free API calls and 100 free Web SDK calls per account, after which model/plugin usage is billed in Coze tokens | ❔ | unknown | [official](https://docs.coze.com/guides/token) |
| [CrewAI](https://crewai.com/pricing) | Basic free (hosted): visual editor, AI copilot, GitHub integration, 50 workflow executions/month; open-source framework also free | ❔ | never | [official](https://crewai.com/pricing) |
| [Dify](https://dify.ai/pricing/dify-cloud) | Sandbox free: 500 app runs/month, 200 one-time AI credits (basic models), 1 team member, up to 5 apps, 50 knowledge documents, 50 MB vector storage, 1,000 trigger events total | ❔ | never | [official](https://dify.ai/pricing/dify-cloud) |
| [Dust](https://dust.tt/home/pricing) 🚫 no free tier | No standing free tier: Free seat is $0 with 500 credits lifetime that never renew, then an upgrade is required | ✅ no | 500 lifetime credits, no renewal | [official](https://dust.tt/home/pricing) |
| [Flowise](https://flowiseai.com/) | Cloud Free $0/mo: 2 flows & assistants, 100 predictions/month, 5 MB storage; self-hosted open-source edition free | ❔ | unknown | [official](https://github.com/FlowiseAI/Flowise) |
| [Genspark](https://jpw.genspark.ai/helpcenter/membership-plans) 🚫 no free tier | Free: 100 credits/day only up to an unpublished lifetime free-credit allowance (refill then stops permanently), 1 GB AI Drive, limited models/agents | ✅ no | 100 credits/day up to an unpublished lifetime free-credit allowance; refill then stops permanently | [official](https://jpw.genspark.ai/helpcenter/membership-plans) |
| [Gumloop](https://www.gumloop.com/pricing) 🚫 no free tier | No free tier or Pro trial listed; Enterprise custom pricing only (Book a demo) | ⚠️ yes | none listed | [official](https://www.gumloop.com/pricing) |
| [IFTTT](https://ifttt.ai/plans) | Free: unlimited Applets, all services/features including AI steps and MCP, 1,000 credits/month, hourly polling | ❔ | never | [official](https://ifttt.ai/plans) |
| [Langflow](https://www.langflow.org/) | Free and MIT-licensed: full platform self-hosted (pip/Docker) or free Desktop app, no usage caps on flows or users; you pay only hosting and model API costs | ❔ | never | [official](https://www.langflow.org/) |
| [Lindy](https://www.lindy.ai/pricing) 🚫 no free tier | No free tier; eligible new workspace owners can start a 7-day trial (credits/price/billing terms shown at checkout) | ✅ no | 7-day trial; billing after trial unless cancelled if paid checkout completed | [official](https://www.lindy.ai/pricing) |
| [Manus](https://help.manus.im/en/articles/11711111-what-is-the-current-membership-pricing-for-manus) | Free plan: free credits to start (1,000 for new users per official playbook), 300 daily refresh credits, one task at a time | ✅ no | never | [official](https://help.manus.im/en/articles/11711111-what-is-the-current-membership-pricing-for-manus) |
| [MindStudio](https://mindstudio.ai/pricing) | Free $0/mo plus AI usage: 1 agent, 1,000 runs/month, 200+ models via service router with no API keys required, or bring your own keys | ❔ | never | [official](https://mindstudio.ai/pricing) |
| [n8n](https://n8n.io/pricing) | Self-hosted Community Edition free permanently on your own infrastructure (unlimited workflows/executions, Sustainable Use License); n8n Cloud has only a 14-day trial, no free cloud plan | ✅ no | never (self-hosted) | [official](https://support.n8n.io/article/can-i-get-n-8-n-for-free) |
| [Relay.app](https://relay.app) 🚫 no free tier | No free tier: service shut down in September 2026; free accounts deleted after 2026-08-15, paid after 2026-09-14 | ❔ | shut down 2026-09-14 | [official](https://relay.app) |
| [Relevance AI](https://relevanceai.com/docs/get-started/pricing) 🚫 no free tier | No free tier: Free plan retired for new signups and existing accounts; existing Free orgs must upgrade | ✅ no | unknown | [official](https://relevanceai.com/docs/get-started/pricing) |
| [StackAI](https://www.stackai.com/pricing) | Free $0/mo: 500 runs/month, 2 projects, 1 seat, community support on Discord | ❔ | never | [official](https://www.stackai.com/pricing) |

## ai-app

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Canva AI free (Magic Studio)](https://www.canva.com) | Canva Free $0 with limited shared monthly AI allowance (exact generations unpublished); no Ultra AI tools | ✅ no | never | [official](https://www.canva.com/en_gb/pricing/) |
| [CapCut free](https://www.capcut.com) | Free $0: basic editing and free templates; no recurring AI credits listed for Free; 7-day Pro trial for new users, no card to begin | ✅ no | never | [official](https://www.capcut.com/pricing) |
| [Character.AI](https://character.ai) | Free unlimited messaging with ads, basic memory (15 pins), slow mode/feature limits | ✅ no | unknown | [official](https://character.ai/subscribe) |
| [ChatGPT Free](https://chatgpt.com) | Unlimited everyday text messages (abuse safeguards) on GPT-5.6 Luna; separate unpublished limits for images, uploads, voice; 512MB Library storage; ads may appear in some countries | ❔ | never | [official](https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq) |
| [Claude Free](https://claude.com) | $0 free for everyone; limited usage every 5 hours and weekly, exact count unpublished; up to 5 Projects | ✅ no | never | [official](https://claude.com/pricing) |
| [DeepSeek Chat](https://chat.deepseek.com) | Chat for free; official app page: 100% free, no ads, no in-app purchases; no published message cap | ✅ no | never | [official](https://www.deepseek.com/en/news/deepseek-app/) |
| [Descript free](https://www.descript.com) | Free $0: 1 media hour/month, 100 AI credits one-time, 720p export with watermark, limited AI tools | ✅ no | never | [official](https://www.descript.com/pricing) |
| [Gemini app](https://gemini.google.com) | $0 with Google Account; compute-based limits refreshing every 5 hours until weekly cap, exact count unpublished; 32k-token context without AI plan | ✅ no | never | [official](https://support.google.com/gemini/answer/16275805?hl=en) |
| [Grammarly free](https://www.grammarly.com) | Free $0: spelling/grammar/punctuation, tone detection, 100 generative AI prompts/month | ✅ no | never | [official](https://www.grammarly.com/plans) |
| [Grok free](https://grok.com) | Free $0 on The X Subscription: limited chat and Grok Build agent requests, exact counts unpublished | ✅ no | never | [official](https://grok.com/help/account-and-billing/pricing) |
| [HuggingChat](https://huggingface.co/chat) | Uses Inference Providers credits; free accounts small monthly credit ($0.10/month per HF docs as cited in forums), PRO 20x | ❔ | unknown | [official](https://huggingface.co/spaces/huggingchat/chat-ui/discussions/764) |
| [Kimi](https://www.kimi.ai) | Free $0: 1 agent concurrent task, 2 scheduled tasks, 2 projects, 500MB project storage; basic agent credits, chat cap unpublished | ✅ no | never | [official](https://www.kimi.ai/resources/kimi-k3-pricing) |
| [Kindroid](https://kindroid.ai) 🚫 no free tier | No ongoing free tier since 2026-10-01: one-time preview of about 50 messages (15 in some regions) and 5 selfies, then read-only; 3-day trial requires a payment method and auto-converts (14 days only with a gift code on web) | ❔ | one-time preview; 3-day trial with payment method auto-converts (14 days only via gift code on web) | [official](https://kindroid.ai/v2/docs/subscriptions/) |
| [Meta AI](https://meta.ai) | Free at meta.ai, Meta AI app and WhatsApp/Instagram/Messenger/Facebook; limits being tested on compute-intensive features, cap unpublished | ✅ no | unknown | [official](https://ai.meta.com/meta-ai/assistant/) |
| [Microsoft Copilot free](https://copilot.cloud.microsoft) | No cost; chat, real-time web answers, Edge page summaries; sign-in adds history, image creation, longer conversations, voice; no published daily number | ✅ no | never | [official](https://support.microsoft.com/en-us/microsoft-365-copilot/what-s-the-difference-between-microsoft-copilot-free-and-copilot-in-microsoft-365) |
| [Muse](https://muse.ai) | Free with a weekly usage limit that refreshes (exact free token allowance not published on Meta's official subscription help page); at the limit, upgrade to a paid plan or wait for the refresh | ❔ | unknown | [official](https://www.meta.com/help/subscriptions/1021145227643680/) |
| [Nomi AI](https://nomi.ai) | Free: about 50 messages/day (up to 400 characters each), 2 selfie/art images/day, no credit card required | ✅ no | never | [official](https://nomi.ai) |
| [Notion AI](https://www.notion.com) 🚫 no free tier | No free tier: Free/Plus get limited trial AI responses (amount unpublished); then Business/Enterprise required | ✅ no | one-time trial allowance | [official](https://www.notion.com/en-gb/help/complimentary-ai-responses) |
| [Perplexity free](https://www.perplexity.ai) | Practically unlimited basic searches; 3 Pro Searches/day; 1 Research query/month; no advanced model choice or image generation | ✅ no | never | [official](https://www.perplexity.ai/help-center/en/articles/11187416-which-perplexity-subscription-plan-is-right-for-you) |
| [Pi](https://hey.pi.ai) | Free chat/voice on web and mobile; no paid tier or pricing page found officially; exact cap unpublished | ❔ | unknown | [official](https://hey.pi.ai/) |
| [Poe](https://poe.com) | Daily compute points resetting every 24h, no rollover; exact daily amount unpublished; bots charge variable points per message | ✅ no | daily reset (points reset after 24 hours, no rollover) | [official](https://poe.com/subscription_plans) |
| [QuillBot free](https://quillbot.com) | Paraphrase up to 125 words in 2 modes, Summarizer up to 1,200 words, Humanize up to 125 words limited; unlimited paraphrases | ✅ no | unknown | [official](https://quillbot.com/blog/writing/quillbot-vs-grammarly/) |
| [Qwen Chat (Qwen Studio)](https://chat.qwen.ai) | Free to use, open to all per official Qwen page; no published message cap or consumer pricing page | ✅ no | never | [official](https://qwen.ai/news/2025/04/29/qwen3.html) |
| [Replika](https://replika.com/pricing) 🚫 no free tier | Free start only: around 100 messages, a short voice call and a few selfies, then a paid plan is required to keep talking | ❔ | unknown | [official](https://replika.com/pricing) |
| [Venice AI](https://venice.ai/pricing) | No free tier for the API (free app plan: 10 text prompts/day, 15 image prompts/day, API access pay-with-credits) | ✅ no | daily reset | [official](https://venice.ai/pricing) |
| [You.com](https://you.com) 🚫 no free tier | No free consumer tier: from 2026-08-04 chat is paid-subscribers only; free/trial users lost access | ❔ | unknown | [official](https://support.you.com/kb/s/article/Changes-to-You-Chat-Subscriptions) |

## ai-audio

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Adobe Podcast](https://podcast.adobe.com/en/plans) | Free: Enhance Speech for audio up to 30 min/500 MB per file, 1 hour/day; Studio projects up to 30 minutes, 2 downloads/day, branded audiograms | ❔ | never | [official](https://podcast.adobe.com/en/plans) |
| [AIVA](https://www.aiva.ai/pricing) | Free Forever: 3 downloads/month, tracks up to 3 minutes, MP3 & MIDI, non-commercial, credit required, copyright owned by AIVA | ✅ no | never | [official](https://www.aiva.ai/pricing) |
| [Auphonic](https://auphonic.com/pricing) | Auphonic Free: 2 hours of processed audio per month; free productions include a short Auphonic jingle | ✅ no | never | [official](https://auphonic.com/pricing) |
| [Beatoven.ai](https://beatoven.ai/pricing) 🚫 no free tier | Free Trial: limited monthly generations per model (official reads conflict: 1 vs 10 each for Composer, Maestro music and Maestro SFX), no downloads, no commercial licence | ❔ | trial; limited monthly generations, end date not stated | [official](https://www.beatoven.ai/) |
| [Cleanvoice AI](https://cleanvoice.ai/pricing) 🚫 no free tier | No ongoing free plan; free trial of 30 minutes of processed audio with all features, no credit card required | ✅ no | One-time trial minutes; expiry not stated on pricing page | [official](https://cleanvoice.ai/pricing) |
| [Kits AI](https://www.kits.ai/pricing) | Free: 15 conversion minutes/month, voice designer/blender and generative vocals, 0 voice slots, 0 download minutes | ✅ no | never | [official](https://www.kits.ai/pricing) |
| [Krisp](https://krisp.ai/pricing) 🚫 no free tier | No free tier (permanent free plan removed in 2026); 7-day free trial with no card, then Core from $8/user/month billed yearly | ✅ no | trial 7 days | [official](https://krisp.ai/pricing) |
| [LALAL.AI](https://www.lalal.ai/pricing) | Free Starter: 10 processing minutes, result previews only (no downloads), 200 MB upload limit, no card | ✅ no | never | [official](https://www.lalal.ai/pricing) |
| [LANDR](https://landr.com/pricing) 🚫 no free tier | No free plan for downloads; unlimited free mastering previews before paying | ❔ | unknown | [official](https://landr.com/pricing) |
| [Moises](https://moises.ai/) | Free: up to 5 track uploads/month, max 5 minutes per track, 2-stem or 4-stem separation; chord/lyrics view limited to the first minute | ❔ | never | [official](https://moises.ai/features/ai-audio-transcription/) |
| [Mubert](https://mubert.com/render/pricing) | Free Ambassador: 25 tracks/month, 5 MP3 downloads/month, audible watermark, attribution required, non-commercial only | ❔ | never | [official](https://mubert.com/render/pricing) |
| [Murf](https://murf.ai/pricing) | Free Studio: 10 minutes of voice generation, 10 projects, no downloads, no commercial rights; API trial includes $10 free credit, no card | ✅ no | never | [official](https://murf.ai/pricing) |
| [NaturalReader](https://www.naturalreaders.com/webapp.html) | Free: unlimited listening with free device voices, 20,000 Lite AI-voice characters/day and 4,000 Plus characters/day, no MP3 download or OCR, no card | ✅ no | never | [official](https://www.naturalreaders.com/webapp.html) |
| [PlayHT](https://play.ht/pricing) 🚫 no free tier | PlayHT shut down on 2025-12-31. No free tier; service closed. | ❔ | shut down 2025-12-31 | [official](https://play.ht/pricing) |
| [Resemble AI](https://www.resemble.ai/pricing) 🚫 no free tier | No free tier for voice generation: TTS/voice cloning withdrawn for new customers in 2026; Flex plan is $0/month pay-as-you-go for detection (audio $0.035/sec), 4 free extension scans/day | ✅ no | unknown | [official](https://www.resemble.ai/pricing) |
| [Riverside](https://riverside.com/pricing) 🚫 no free tier | No free tier (free plan replaced by trial in 2026); 14-day free trial with card required, then Pro from $24/month billed yearly | ⚠️ yes | trial 14 days | [official](https://riverside.com/pricing) |
| [Soundraw](https://soundraw.io/pricing) | Free account: generate, edit and save tracks, but no downloads and no licence | ✅ no | never | [official](https://soundraw.io/pricing) |
| [Speechify](https://speechify.com/pricing) | Free reader: 10 basic (robotic) voices, speeds up to 1.5x; Studio Free: 600 credits, no downloads/commercial use; API Free: 500,000 characters/month | ✅ no | never | [official](https://speechify.com/pricing) |
| [Voicemod](https://voicemod.net) | Free version: daily rotating selection of voices, one soundboard, clean-mic effect; full voice library and VoiceLab are Pro-only | ✅ no | never | [official](https://voicemod.net) |

## ai-coding

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Aider](https://aider.chat/) | Free and open source (Apache-2.0) with no account or hosted service; bring your own API key for cloud models or run local models | ✅ no | unknown | [official](https://aider.chat/docs/llms.html) |
| [Amazon Q Developer](https://aws.amazon.com/q/developer/pricing) | Perpetual Free Tier: 50 chat/agentic interactions/month in IDE, autocomplete and CLI completions, 1,000 LOC/month code transformation, 10 agent code-generation tasks. | ❔ | never | [official](https://aws.amazon.com/q/developer/pricing) |
| [Amp](https://ampcode.com/docs/pricing) | Hobby $0: all features, bring your own ChatGPT/Claude subscription or API keys with no Amp token fees. No included credits. | ❔ | unknown | [official](https://ampcode.com/docs/pricing) |
| [Augment Code](https://www.augmentcode.com/pricing) 🚫 no free tier | No free tier | ✅ no | unknown | [official](https://www.augmentcode.com/pricing) |
| [Base44](https://base44.com/pricing) | Free plan ($0): 25 message credits/month (capped at 5/day), 100 integration credits/month, up to 5 apps, with authentication, database and analytics | ❔ | unknown | [official](https://base44.com/pricing) |
| [Bolt.new](https://bolt.new/~/pricing) | Free forever: 300K tokens/day, 1M tokens/month, public/private projects, Bolt branding on published sites. | ✅ no | never | [official](https://bolt.new/~/pricing) |
| [Claude Code](https://claude.com/product/claude-code) 🚫 no free tier | No free tier: the Claude Free plan does not include Claude Code; it requires a paid Claude plan, a Claude Console (API) account, or a supported cloud provider | ❔ | unknown | [official](https://claude.com/pricing?currency=USD) |
| [Cline](https://docs.cline.bot/getting-started/free-models) | Existing Cline accounts only (new sign-ups closed Dec 16, 2026): rotating free models with a limited, unpublished usage quota in the IDE extension/CLI (not the Cline API) until Cline credits/ClinePass end Jan 15, 2027; open-source Cline remains usable with your own API key or local models via Ollama/LM Studio | ❔ | New sign-ups closed 2026-12-16; rotating free models for existing accounts until 2027-01-15 | [official](https://docs.cline.bot/getting-started/free-models) |
| [CodeRabbit](https://www.coderabbit.ai/pricing) | Free plan: unlimited public/private repositories, PR summaries, and reviews in the VS Code extension and CLI, limited to 3 IDE reviews and 3 CLI reviews per developer per hour, up to 150 files per review | ✅ no | unknown | [official](https://docs.coderabbit.ai/management/plans) |
| [Continue](https://continue.dev/) | Free open-source software: bring your own model API key or local models; no included model usage. Hosted Continue Hub discontinued. | ❔ | unknown | [official](https://continue.dev/) |
| [Cursor (Grok Build)](https://grok.com/pricing) | Free $0: limited Grok Build agent requests and limited Chat requests; no third-party models, no Cloud Agents. Exact count unpublished. | ❔ | never | [official](https://docs.grok.com/x-subscription/pricing) |
| [Dyad](https://www.dyad.sh/plans) | Free local app builder with no sign-up required and bring-your-own API key; Basic Agent mode is free for 20 messages/day | ✅ no | unknown | [official](https://www.dyad.sh/plans) |
| [Emergent](https://emergent.sh/ai-app-builder) | Free plan ($0/month): 10 free monthly credits, core platform features, web and mobile building; no credit card required. Deploying/publishing an app requires a paid plan | ✅ no | unknown | [official](https://emergent.sh/ai-app-builder) |
| [Factory (Droid)](https://docs.factory.com/pricing/individuals) | Free plan ($0/month per individual) with bring-your-own inference: sign in with ChatGPT, GitHub Copilot, OpenRouter or Vercel AI Gateway, or connect your own API keys/custom endpoint | ❔ | unknown | [official](https://docs.factory.com/pricing/individuals) |
| [GitLab Duo](https://about.gitlab.com/pricing) 🚫 no free tier | No free AI tier: the GitLab Free plan includes no Duo AI credits; Duo requires purchased GitLab Credits or a paid plan | ❔ | unknown | [official](https://about.gitlab.com/pricing) |
| [Google Antigravity](https://antigravity.google/pricing/) | Free individual plan ($0) with a baseline agent quota refreshed weekly, Gemini 4 Hydrogen and unlimited Tab completions; exact request/token numbers are not published; access on desktop, mobile, CLI, IDE extensions and SDK with remote control/cloud agents | ❔ | unknown | [official](https://antigravity.google/pricing/) |
| [Google Jules (Gemini Code Assist)](https://jules.google/docs/usage-limits) | Free Jules plan: 15 tasks/day, 3 concurrent tasks, Gemini 2.5 Pro access. Must be 18+. | ❔ | daily reset | [official](https://jules.google/docs/usage-limits) |
| [Goose](https://goose-docs.ai/) | Free and open source with no account; bring your own LLM provider, or run local models inside Goose with no API key or account | ✅ no | unknown | [official](https://goose-docs.ai/docs/getting-started/providers/) |
| [Greptile](https://www.greptile.com/pricing) 🚫 no free tier | No recurring free tier: start with 100 free credits valid 2 weeks, then pay-as-you-go $1/credit (Pro); Core $100/month unlimited lite reviews | ❔ | one-time 100 credits, valid 2 weeks | [official](https://www.greptile.com/pricing) |
| [JetBrains AI Assistant](https://www.jetbrains.com/help/ai-assistant/licensing-and-subscriptions.html) | AI Free $0: 3 AI credits per 30 days for cloud-model features (1 credit = $1); resets every 30 days; no extra credit purchases on Free. | ❔ | monthly reset | [official](https://www.jetbrains.com/help/ai-assistant/licensing-and-subscriptions.html) |
| [Kilo Code](https://kilo.ai/pricing) | Free individual platform (extensions and CLI); use Auto Free models, bring your own API keys, or local models via Ollama/LM Studio; no included paid credits and no published free-model quota | ❔ | unknown | [official](https://kilo.ai/pricing) |
| [Kiro (AWS)](https://kiro.dev/pricing/) | Perpetual Free $0: 50 credits/month, open-weight models, Claude Sonnet 4.5 and Claude Haiku 4.5 with limits. No add-on purchases on Free. | ❔ | monthly reset | [official](https://kiro.dev/pricing/) |
| [Lovable](https://docs.lovable.dev/introduction/subscription-plans) | Free: 5 build credits/day capped at 30/month, 20 Cloud credits/month, 4 AI credits/month, 1 connector credit/month, 10 simulator credits/week, daily chat allowance. No rollovers, code download or custom domains on Free. | ✅ no | Daily build credits expire end of day | [official](https://docs.lovable.dev/introduction/subscription-plans) |
| [Muse Free](https://github.com/features/copilot/plans) | Free $0: 2,000 inline completions/month, limited chat and agent usage (allowance unpublished), entry-level models, agent mode and CLI included. | ✅ no | monthly reset | [official](https://github.com/features/copilot/plans) |
| [OpenAI Codex](https://openai.com/codex) | Limited free access in the desktop app for quick coding tasks (GPT-6 Luna at Standard speed, subject to rollout); no cloud tasks or image generation, and no published allowance | ❔ | unknown | [official](https://learn.chatgpt.com/docs/pricing) |
| [OpenCode](https://opencode.ai) | 100% free to use with a set of free models and no account needed; the free model roster rotates and no official quota is published | ✅ no | unknown | [official](https://opencode.ai/docs/console/models) |
| [OpenHands](https://app.all-hands.dev/) | Free open-source Agent Canvas (MIT) to self-host with your own LLM key, plus a small set of free OpenHands-provided models (DeepSeek V4 Flash variants) when run through OpenHands Cloud | ❔ | unknown | [official](https://docs.openhands.dev/openhands/usage/llms/openhands-llms) |
| [Poolside](https://www.poolside.ai/models) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://poolside.ai/blog/introducing-laguna-xs-2-1) |
| [Qodo](https://www.qodo.ai/pricing/) 🚫 no free tier | No permanent free tier; 14-day free trial with unlimited reviews/credits and no credit card required. Qualified open-source projects can apply for free access | ✅ no | trial 14 days | [official](https://www.qodo.ai/pricing/) |
| [Roomote (formerly Roo Code)](https://roomote.dev/) | Self-hosted Roomote is free and open source (Apache-2.0), model-agnostic/BYOK; you supply infrastructure and model access. Roomote Cloud offers a 7-day free trial for the first workspace with no payment method required | ✅ no | unknown | [official](https://roomote.dev/legal/cloud-terms) |
| [Sourcegraph Cody](https://sourcegraph.com/blog/changes-to-cody-free-pro-and-enterprise-starter-plans) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://sourcegraph.com/blog/changes-to-cody-free-pro-and-enterprise-starter-plans) |
| [Tabnine](https://www.tabnine.com/contact) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://www.tabnine.com/contact) |
| [Trae](https://www.trae.ai/pricing) 🚫 no free tier | Free $0: Auto mode only, limited AI usage allowance (one-time, does not reset monthly), limited autocomplete, 2 concurrent cloud tasks. SOLO not included. | ❔ | Free AI allowance one-time/non-resetting per official FAQ | [official](https://www.trae.ai/pricing) |
| [v0 by Vercel](https://v0.app/pricing) | Free $0: 7 messages/day; new users get $5 credits once (non-renewing). Deploys, Design Mode, GitHub sync included. | ❔ | $5 new-user credit is one-time | [official](https://v0.app/docs/pricing) |
| [Warp](https://www.warp.dev/pricing) | Free plan ($0/month) with core terminal features but no included agent usage; agent use requires purchased usage or your own inference (OpenAI/Anthropic/Google API key, SuperGrok, or custom OpenAI-compatible endpoint) | ❔ | unknown | [official](https://www.warp.dev/pricing?product=warp) |
| [Windsurf (Devin Desktop)](https://devin.ai/pricing) | Free $0: light quota to code with agents (size unpublished), limited models, unlimited inline edits and Tab completions. Separate free offer with ChatGPT Free: $0, no card needed, $200 Devin Cloud credit for 30 days, access to Devin Bots, requires connected GitHub. | ✅ no | never | [official](https://devin.ai/pricing) |
| [Zed AI](https://zed.dev/pricing) | Zed Free $0: full editor, AI via your own API keys, external agents. No Zed-hosted models or Edit Predictions on Free. | ✅ no | unknown | [official](https://zed.dev/docs/account/plans-and-pricing.md) |

## ai-data

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Akkio](https://www.akkio.com/app-terms) | One-week free trial, then a Free Tier with monthly usage limitations (limits not published in official terms) | ❔ | never (after 7-day trial) | [official](https://www.akkio.com/app-terms) |
| [DataRobot](https://www.datarobot.com/trial/) 🚫 no free tier | No free tier; one-time 14-day self-service SaaS trial (official docs): batch predictions only, 15 vector databases, 1,000 LLM calls, no GPUs; data deleted 30 days after expiry | ❔ | trial 14 days | [official](https://docs.datarobot.com/11.1/en/get-started/troubleshooting/trial-faq) |
| [GNews API](https://gnews.io/pricing) | Free plan: 100 requests/day, up to 10 articles/request, 12-hour delay, last 30 days of history, content cut to 250 characters; non-commercial use only | ✅ no | never | [official](https://gnews.io/pricing) |
| [H2O.ai](https://h2o.ai/pricing) | H2O-3 open source free permanently (Apache 2.0, self-hosted, Python/R/REST); commercial H2O AI Cloud is quote-only with no self-serve trial | ✅ no | never (open source) | [official](https://h2o.ai/pricing) |
| [Levity](https://levity.ai/en/faq) 🚫 no free tier | No free tier; custom pricing scoped to volume, starts with a POC after a demo | ❔ | unknown | [official](https://levity.ai/en/faq) |
| [MonkeyLearn](https://monkeylearn.com/pricing) | Free plan: 300 queries/month, pre-built models, API access (per Dec 2026 checks) | ✅ no | never | [official](https://monkeylearn.com/pricing) |
| [NewsAPI.org](https://newsapi.org/pricing) | Developer plan free for development/testing only (100 requests/day per official-plan comparisons); not for staging or production use | ✅ no | never | [official](https://newsapi.org/pricing) |
| [Obviously AI (now Zams)](https://zams.com/pricing) 🚫 no free tier | No free tier: former no-code ML product discontinued, company now operates as Zams; access via early-access request and guided trial | ❔ | unknown | [official](https://zams.com/pricing) |
| [OpenWeather](https://openweathermap.org/) | Free access APIs (current weather, 5-day/3-hour forecast, air pollution, geocoding): 60 calls/minute, 1,000,000 calls/month; One Call includes 1,000 free calls/day | ❔ | never | [official](https://openweathermap.org/price) |
| [Polymer Search](https://polymersearch.com/pricing) 🚫 no free tier | No free tier for businesses; 7-day free trial, no card required (free classroom offering for students/educators) | ✅ no | trial 7 days | [official](https://polymersearch.com/pricing) |
| [WeatherAPI.com](https://www.weatherapi.com/pricing) | Free plan $0 forever: 100,000 calls/month, 3-day forecast | ✅ no | never | [official](https://www.weatherapi.com/pricing) |

## ai-design

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [10Web](https://10web.io/pricing) | Free plan: 5 AI credits/day up to 30/month, 1 project on a 10Web subdomain, 7% store transaction fee | ✅ no | never | [official](https://10web.io/pricing) |
| [Adobe Express](https://www.adobe.com/express/pricing) | Free: $0 with Adobe account, no credit card required, essential tools, limited free daily generations (number unpublished; no monthly generative-credits allocation on Free), limited assets, 5 GB storage | ✅ no | never | [official](https://www.adobe.com/express/pricing) |
| [Brandmark](https://brandmark.io/pricing/) 🚫 no free tier | No free tier: generating and previewing logos is free, downloadable files require purchase | ❔ | unknown | [official](https://brandmark.io/pricing/) |
| [Designs.ai](https://designs.ai/en/pricing?annual=true) 🚫 no free tier | No free tier: no free plan on official pricing; cheapest is Go at $8.30/month billed annually ($99/year) with 1,000 credits/month in current promotional presentation | ❔ | unknown | [official](https://designs.ai/en/pricing?annual=true) |
| [Dora AI](https://www.dora.run) | Free Starter: 120 AI credits at signup, full editor access, dora.run subdomain with Dora banner, SSL, about 1,000 visitors/month | ❔ | finite: 120 AI credits at signup, no refill stated | [official](https://www.dora.run) |
| [Dorik](https://dorik.com/pricing) 🚫 no free tier | No free plan; 7-day free trial with full access, then a paid plan is required to keep the site online | ✅ no | trial 7 days | [official](https://dorik.com/pricing) |
| [Durable](https://durable.com/pricing) | Free plan: private preview only on durable.site, 300 AI credits total, CRM for up to 10 customers; publishing properly requires a paid plan | ✅ no | finite: 300 AI credits total, no refill stated | [official](https://durable.com/pricing) |
| [Framer](https://www.framer.com/pricing) | Free plan: 500 AI credits/month, 5 GB bandwidth, 10 CMS collections, 1,000 pages, 5 MB file uploads, 1 free locale, up to 3 editors, Framer subdomain, no custom domain, non-commercial positioning | ❔ | never | [official](https://www.framer.com/pricing) |
| [Google Stitch](https://stitch.google.com) | Free with a Google account: daily AI design credit allowance that resets at 00:00 UTC (reported around 400 credits/day; Google does not publish a stable official number) | ✅ no | never | [official](https://discuss.ai.google.dev/t/request-for-a-higher-stitch-daily-credit-limit/210687) |
| [Hostinger AI Builder](https://www.hostinger.com/horizons-ai) 🚫 no free tier | Trial only: no standing free plan; both building modes can be tested free with 500 free Hostinger credits to start; publishing requires a paid hosting plan | ✅ no | unknown | [official](https://www.hostinger.com/horizons-ai) |
| [Interior AI](https://interiorai.com/pricing) 🚫 no free tier | No free plan or free trial listed | ❔ | unknown | [official](https://interiorai.com/pricing) |
| [Khroma](https://www.khroma.co) | Completely free: train it by picking 50 colors, then unlimited palette generation, search and favorites with WCAG ratings; no account needed | ✅ no | never | [official](https://www.khroma.co) |
| [Kittl](https://www.kittl.com/pricing) | Free plan: 100 AI tokens once (not monthly), 5 projects, 500 MB storage, PNG/JPG exports up to 800 px at 72 dpi; personal/non-commercial use | ✅ no | never | [official](https://www.kittl.com/pricing) |
| [Looka](https://looka.com/pricing) 🚫 no free tier | No free tier: generating, editing and previewing logos is free, but downloads require purchase; Basic Logo Package $35 one-time (one low-resolution PNG) | ❔ | unknown | [official](https://help.looka.com/llms.txt) |
| [Mixo](https://www.mixo.io/pricing) | Free forever, no credit card: publish a one-page site on a Mixo-branded subdomain with hosting, SSL and contact form; Mixo badge shown | ✅ no | never | [official](https://www.mixo.io/help/how-to-create-a-website-for-free-with-mixo/) |
| [Piktochart](https://piktochart.com/pricing/) | Free forever: 60 AI credits, 2 PNG downloads, 1 GB uploads, 1 visual folder, up to 4 members | ✅ no | never | [official](https://piktochart.com/pricing/) |
| [Planner 5D](https://planner5d.com/use/ai-interior-design) | Free $0: unlimited design projects, 2D/3D editing on web and mobile, 25 one-time AI credits for new accounts, 0 recurring AI credits/month | ✅ no | never | [official](https://planner5d.com/use/ai-interior-design) |
| [Relume](https://www.relume.ai/pricing) | Free plan: AI usage for about one small website (exact allowance unpublished), free hosting on relumesite.ai subdomain with badge, 1,500 page views/month, 20 form submissions/month, 7-day analytics; export limited to 1 project/1 page | ✅ no | never | [official](https://www.relume.ai/pricing) |
| [Softr](https://www.softr.io/pricing) | Free forever: unlimited apps, up to 3 builders, 5 app users, 5,000 database records, 500 workflow actions/month, 5 AI credits/month, Softr badge, no custom domain | ✅ no | never | [official](https://www.softr.io/pricing) |
| [Tailor Brands](https://www.tailorbrands.com/products/logo-maker) | Free: design a logo with AI and download a low-resolution version; high-resolution and vector files require a paid branding subscription | ❔ | unknown | [official](https://www.tailorbrands.com/products/logo-maker) |
| [Uizard](https://uizard.io/pricing) | Free plan: 3 AI generations/month, 2 projects, 5 screens per project, 400 components per organization, 10 templates, 1x exports, unlimited viewers/commenters | ✅ no | never | [official](https://uizard.io/pricing) |
| [Venngage](https://venngage.com/pricing) | Free: 5 designs, 80 daily AI credits (up to 2,400/month), 6 image uploads, public link sharing only, no downloads | ❔ | never | [official](https://venngage.com/pricing) |
| [Visily](https://www.visily.ai/pricing) 🚫 no free tier | No free tier: service shut down; shutdown announced for 2026-10-31 with stored data deletion on 2026-11-30. Former Starter had 300 AI credits/month and 2 editable boards | ❔ | unknown | [official](https://www.visily.ai/pricing) |
| [Visme](https://www.visme.co/pricing/) | Free Basic: unlimited projects, drag-and-drop editor, most templates, 500 MB storage, 10 AI credits/month, up to 5 collaborators; no downloads or public sharing, Made with Visme watermark | ✅ no | never | [official](https://www.visme.co/pricing/) |
| [VistaCreate](https://create.vista.com/plans/) | Free Starter with no time limit: 1 seat, 100K+ templates, 1M+ photos/videos/vectors, 1 brand kit, 10 GB project storage | ✅ no | never | [official](https://create.vista.com/plans/) |
| [Webflow](https://webflow.com/pricing) | Free Starter: webflow.io domain, 2 static pages, 50 CMS items, 1 GB bandwidth, 50 form submissions, Webflow AI included; Starter Workspace adds 2 staging sites and 200 AI credits | ✅ no | never | [official](https://webflow.com/pricing) |

## ai-ecommerce

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [CopyMonkey](https://copymonkey.ai/pricing) 🚫 no free tier | Free starter access: starter points to try the platform without a credit card; no standing free plan with published limits (now transitioning into Jinnify workspace) | ✅ no | unknown | [official](https://copymonkey.ai/pricing) |
| [Describely](https://describely.com/pricing) 🚫 no free tier | First 5 products free with no credit card, unlimited generations per product; then pay-as-you-go with no subscription | ✅ no | one-time: first 5 products only | [official](https://describely.ai/pricing) |
| [Hypotenuse AI](https://hypotenuse.ai/pricing) 🚫 no free tier | No free tier: no free plan or self-serve trial on current pricing page; Basic and Ecommerce Enterprise are both custom quote-based and start with a sales demo | ❔ | unknown | [official](https://hypotenuse.ai/pricing) |
| [Shopify (Sidekick/Magic)](https://www.shopify.com/pricing) | Free Agentic plan ($0/month) for selling in AI channels only, plus 3-day free trial of full plans with no card; Sidekick/Magic AI included on every paid plan at no extra charge, no free full store | ✅ no | never (3-day trial of full plans) | [official](https://www.shopify.com/pricing) |
| [Squarespace AI](https://www.squarespace.com/pricing) 🚫 no free tier | Trial only: no free plan; every site starts with a 14-day free trial, no card required, publishing requires a paid plan. Paid Basic includes only 10 one-time AI credits | ✅ no | trial 14 days | [official](https://www.squarespace.com/pricing) |
| [Wix AI](https://www.wix.com/website-builder) | Free forever: publish on a wixsite.com subdomain with Wix branding/ads, 500 MB storage, 1 GB bandwidth, AI website creation and editor included; accepting payments needs Core plan or higher | ✅ no | never | [official](https://www.wix.com/website-builder) |

## ai-education

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Anki](https://apps.ankiweb.net/) | Fully free on desktop, Android (AnkiDroid) and AnkiWeb sync; no subscription | ✅ no | never | [official](https://apps.ankiweb.net/) |
| [Brainly](https://brainly.com/) | Free Basic with ads and limited AI answers; exact daily cap not published | ✅ no | never | [official](https://brainly.com/) |
| [Brainscape](https://brainscape.com/pricing) | Basic free forever: unlimited typed/imported flashcards, sharing, spaced repetition, limited AI flashcard creation, 2,500 pre-loaded flashcards | ❔ | never | [official](https://brainscape.com/pricing) |
| [Brilliant](https://brilliant.org/subscribe/) | Free: 2 concepts/practice sets per day, sequential topics, ads, limited Koji tutor preview | ✅ no | never | [official](https://brilliant.org/subscribe/) |
| [ChatPDF](https://chatpdf.com) | Free: 2 documents/chats and 20 messages per day, files up to 120 pages or 10 MB, usable without an account | ✅ no | Daily limits reset each day | [official](https://chatpdf.com) |
| [Chegg Study](https://www.chegg.com/) 🚫 no free tier | No free tier; cheapest entry Chegg Study $15.95/month | ❔ | unknown | [official](https://www.chegg.com/) |
| [Connected Papers](https://www.connectedpapers.com/pricing) | Free: 5 graphs per month, all features included | ❔ | Monthly graph quota | [official](https://www.connectedpapers.com/pricing) |
| [Consensus](https://consensus.app/pricing) | Free: unlimited basic paper search, 10 Pro messages, 3 Deep reviews and 10 Study Snapshots/month | ✅ no | never | [official](https://consensus.app/pricing) |
| [Course Hero](https://support.coursehero.com/hc/en-us/articles/200350884-What-s-the-difference-between-a-Premier-Membership-and-a-Basic-free-Membership) | Basic free membership: browse study documents, full access to free literature infographics, pay-per-question homework help; earn document unlocks by contributing original materials | ❔ | Earned unlocks/questions usable for 30 days | [official](https://support.coursehero.com/hc/en-us/articles/200350884-What-s-the-difference-between-a-Premier-Membership-and-a-Basic-free-Membership) |
| [Duolingo](https://www.duolingo.com/) | All courses free with ads and Energy limit on lessons per day | ✅ no | never | [official](https://blog.duolingo.com/duolingo-energy/) |
| [Elicit](https://elicit.com/pricing) | Basic free: unlimited paper search, summaries and chat with papers; limited Research Agent/Reports | ✅ no | never | [official](https://elicit.com/pricing) |
| [Gauth](https://gauthmath.com/plus) | Free with limits: limited answers and AI queries on web/app; exact daily cap not published on the official site | ✅ no | never | [official](https://www.gauth.com/plus) |
| [Gemini Notebook (formerly NotebookLM)](https://support.google.com/gemininotebook/answer/16213268) | Free without an AI plan: 100 notebooks, 50 sources per notebook (plus 500 note sources); sign up at no charge with a Gmail account | ✅ no | never | [official](https://support.google.com/gemininotebook/answer/16213268) |
| [Khanmigo](https://www.khanmigo.ai/pricing) | Free for teachers (teacher tools, no student access); no free learner/parent tier or trial listed | ❔ | never | [official](https://www.khanmigo.ai/pricing) |
| [Knowunity](https://knowunity.com/pro-plan) | Free core tools and shared notes with ads; AI answers, study plans, scans and attachments limited; test grading is Pro-only | ❔ | never | [official](https://knowunity.com/pro-plan) |
| [Litmaps](https://www.litmaps.com/pricing) | Free: monthly alerts, basic search with up to 20 inputs, 2 Litmaps, 100 articles per map, no collaboration | ❔ | never | [official](https://www.litmaps.com/pricing) |
| [Memrise](https://www.memrise.com) | Free with ads: unlimited new words/day, every existing word list, unlimited Learn with Locals videos, 1 pronunciation session/day, up to 50 word reviews/day | ❔ | never | [official](https://play.google.com/store/apps/details/Memrise_AI_Language_Learning?id=com.memrise.android.memrisecompanion) |
| [Numerade](https://www.numerade.com) | Free: 1 video unlock per day for registered users, ad-supported videos and limited Ace AI access | ❔ | Daily free unlock resets each day | [official](https://www.numerade.com) |
| [Photomath](https://photomath.com/) | Basic free: scan problems with step-by-step explanations | ✅ no | never | [official](https://photomath.com/) |
| [Quizlet](https://quizlet.com/upgrade) | Free flashcards/games with ads; limited Learn rounds per set and 1 practice test per set | ✅ no | never | [official](https://quizlet.com/upgrade) |
| [RemNote](https://www.remnote.com/pricing) | Free forever: unlimited notes and flashcards, unlimited synced devices, 3 annotated PDFs, 5 image-occlusion cards, 1 handwritten document, limited AI runs | ✅ no | never | [official](https://www.remnote.com/pricing) |
| [ResearchRabbit](https://www.researchrabbit.ai/) | Free Forever: unlimited search/collections, up to 50 seed papers per search, 1 project | ✅ no | never | [official](https://www.researchrabbit.ai/) |
| [SciSpace](https://scispace.com/credits-guide) | Basic free: 100 Agent credits/month, Lite model; stand-alone tools outside the Agent do not consume credits | ✅ no | Credits expire at end of each monthly cycle, no rollover | [official](https://scispace.com/llms.txt) |
| [Scite](https://docs.scite.ai/pricing-and-plans) 🚫 no free tier | No free Assistant/Search plan; Free $0 account covers trying Scite and public Papers/Tallies API endpoints without a key | ❔ | unknown | [official](https://docs.scite.ai/pricing-and-plans) |
| [Semantic Scholar](https://www.semanticscholar.org/) | Entirely free: search, library, feeds, alerts and public API (introductory key 1 request/sec) | ✅ no | never | [official](https://www.semanticscholar.org/) |
| [Solvely](https://solvely.ai) | Starter free: limited solutions (pricing page lists 2 solves) plus free AI humanizer up to 500 words/day | ✅ no | never | [official](https://solvely.ai/) |
| [StudyFetch](https://studyfetch.com) | Free: 1 study set, 1 upload, 10 chats with Sparky tutor, 1 generated practice test or flashcard set; no audio/video upload | ❔ | never | [official](https://studyfetch.com) |
| [Symbolab](https://www.symbolab.com/) | Free solver with basic steps; free limits not published | ❔ | never | [official](https://www.symbolab.com/) |
| [Wolfram\|Alpha](https://www.wolframalpha.com/pro/pricing) | Free answers/graphs for personal use; Basic account free with sign-in, no step-by-step solutions | ✅ no | never | [official](https://www.wolframalpha.com/pro/pricing) |

## ai-finance

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Alpha Vantage](https://www.alphavantage.co/) | Free API key: 25 API requests/day covering most datasets (unlimited for verified open-source/educational projects) | ❔ | never | [official](https://www.alphavantage.co/support/) |
| [CoinGecko API](https://data.coingecko.com/en/api) | Demo free plan: 10,000 call credits/month, 50+ market data endpoints, 1 API key | ✅ no | never | [official](https://data.coingecko.com/en/api) |
| [Digits](https://digits.com/pricing) 🚫 no free tier | No free tier for businesses found; cheapest Essentials $65/month | ❔ | unknown | [official](https://digits.com/pricing) |
| [Finnhub](https://api.finnhub.io/) | Free plan: $0/month, 60 API calls/minute, personal use | ❔ | never | [official](https://finnhub.io/static/swagger.json) |
| [Pilot](https://pilot.com/pricing) 🚫 no free tier | No free tier; cheapest Bookkeeping Essentials $99/month | ❔ | unknown | [official](https://pilot.com/pricing) |
| [QuickBooks Online](https://quickbooks.intuit.com/pricing/) | Free $0 plan: 1 user, 2 invoices/month, 1 bank connection, no accountant access; AI mainly on paid plans | ✅ no | never | [official](https://quickbooks.intuit.com/pricing/) |
| [Ramp](https://ramp.com/pricing) | Free $0/user/month: cards, expense, bill pay and basic accounting automation for smaller teams | ❔ | never | [official](https://ramp.com/pricing) |
| [Twelve Data](https://twelvedata.com/pricing) | Basic free plan: 800 API credits/day, 8 credits/minute, real-time US equities/ETFs, forex and crypto | ✅ no | never | [official](https://twelvedata.com/pricing) |
| [Xero](https://www.xero.com/us/pricing-plans/) 🚫 no free tier | No free tier; 30-day trial / one month free offers, cheapest Early $27/month | ✅ no | trial 30 days | [official](https://www.xero.com/us/pricing-plans/) |

## ai-health

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Fitbod](https://fitbod.me/) 🚫 no free tier | No free tier; 7-day trial only, then $15.99/month or $95.99/year | ✅ no | trial 7 days | [official](https://fitbod.me/) |
| [Flo](https://flo.health/flo-premium) | Free basic: period/ovulation predictions, symptom logging and community, usable indefinitely | ✅ no | never | [official](https://flo.health/flo-premium) |
| [Freeletics](https://www.freeletics.com/) | Free version: set of HIIT/bodyweight workouts, single exercises and runs; AI Coach paid | ✅ no | never | [official](https://www.freeletics.com/) |
| [MyFitnessPal](https://www.myfitnesspal.com/premium) | Free: food/exercise/weight logging and macro goals with ads; barcode scan and AI features paid | ✅ no | never | [official](https://www.myfitnesspal.com/premium) |
| [Wysa](https://www.wysa.com/) | Free core AI chat including tools suggested in chat; wider tool library paid | ✅ no | never | [official](https://www.wysa.com/) |

## ai-image-editing

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Adobe Firefly](https://www.adobe.com/products/firefly/plans.html) | Firefly Free: limited free daily generations for images, video and audio on curated models, refreshed daily, 1 concurrent generation; Adobe does not publish a stable daily number | ❔ | never | [official](https://www.adobe.com/products/firefly/plans.html) |
| [Aragon AI](https://www.aragon.ai/pricing) 🚫 no free tier | No recurring free tier: free credits are offered on the image generator account (amount not stated officially); headshots are paid one-time packages | ✅ no | unknown | [official](https://www.aragon.ai/pricing) |
| [Artbreeder](https://www.artbreeder.com/pricing) | Free plan: 3 credits/month for credit tools, Splicer mixing and slow Collager renders usable, images public and CC0, no private mode or 2048px downloads | ✅ no | never | [official](https://www.artbreeder.com/pricing) |
| [Bing Image Creator](https://www.bing.com/create) | Free with a personal Microsoft account: 10 free creations in Fast mode, then unlimited creations in Standard mode | ✅ no | never | [official](https://www.bing.com/create) |
| [Claid](https://claid.ai/pricing) 🚫 no free tier | No free tier: free trial with 50 web credits plus 50 API credits | ✅ no | unknown | [official](https://claid.ai/pricing) |
| [Clipdrop](https://clipdrop.co/pricing) | Free plan: 20 uses/24h each for background removal, Cleanup, Relight and x2 upscaler; 50/24h for text remover | ❔ | never | [official](https://clipdrop.co/pricing) |
| [Craiyon](https://www.craiyon.com/pricing) | Free: limited number of images, free daily edit credits (amount unpublished), watermarked public images, attribution required for commercial use, possible queues | ✅ no | never | [official](https://www.craiyon.com/llms.txt) |
| [Erase.bg](https://www.erase.bg/pricing) 🚫 no free tier | No free tier: 3 free trial credits on signup to download 3 HD images | ❔ | unknown | [official](https://www.erase.bg/pricing) |
| [FaceApp](https://apps.apple.com/us/app/faceapp-perfect-face-editor/id1180884341?at=110lqC&ct=subsee&ls=1) | Free download with a limited set of filters; watermarked saves, all filters/tools need PRO | ❔ | never | [official](https://apps.apple.com/us/app/faceapp-perfect-face-editor/id1180884341?at=110lqC&ct=subsee&ls=1) |
| [Facetune](https://www.facetuneapp.com/pricing) 🚫 no free tier | Free to download with a 7-day free trial of premium tools; after the trial continued access requires a subscription | ❔ | unknown | [official](https://www.facetuneapp.com/pricing) |
| [Flair AI](https://flair.ai/pricing) | Free plan: 5 generated images, 1 custom model, 1 video generation (instant/ad generation costs 4x quota) | ❔ | unknown | [official](https://flair.ai/pricing) |
| [Fotor](https://www.fotor.com/pricing) | Free Basic: basic editing/templates/collages, limited free credits (exact amount unpublished), 50 AI Agent chats, 512 MB storage, normal-quality exports, 1 concurrent generation, no commercial use | ✅ no | never | [official](https://www.fotor.com/pricing) |
| [HeadshotPro](https://www.headshotpro.com) 🚫 no free tier | No free tier; one-time packages only, no subscription | ✅ no | unknown | [official](https://www.headshotpro.com/docs/individual/billing/credits-and-pricing) |
| [Lensa AI](https://lensa.app) | Free: basic photo/video tools, manual retouching/filters, 1 saved edited photo per 24 hours; Magic Avatars are paid/trial features | ❔ | never | [official](https://lensa.app) |
| [LetsEnhance](https://letsenhance.io/pricing) 🚫 no free tier | 10 one-time free credits; upscale up to 8 megapixels, watermarked output | ✅ no | unknown | [official](https://letsenhance.io/pricing) |
| [NightCafe](https://creator.nightcafe.studio/pricing) | Free: 5 credits/day for logging in, 3 more for daily challenge entry/voting, 10 credits every 5 days from streak, plus zero-credit base model generations; earned credits run in Relax mode with ads | ✅ no | never | [official](https://creator.nightcafe.studio/pricing) |
| [Pebblely](https://www.pebblely.com/pricing/) 🚫 no free tier | No free tier listed on the official pricing page | ❔ | unknown | [official](https://www.pebblely.com/pricing/) |
| [Photoroom](https://www.photoroom.com/pricing) | Free plan: 100 exports/month (effectively 25/week), personal/non-commercial use only, limited AI credits (exact amount unpublished), lower daily limits on core tools | ❔ | never | [official](https://www.photoroom.com/pricing) |
| [Picsart](https://picsart.com/pricing) | Free plan: standard photo/video editing tools, selection of templates/fonts/stickers, 100 MB cloud storage; AI credits were listed as 5/week in earlier 2026 plan data but no number is published in Dec 2026 checks | ✅ no | never | [official](https://picsart.com/pricing) |
| [PicWish](https://picwish.com/pricing) | Free plan: limited core-feature downloads (free previews / limited non-HD downloads); API signup includes 50 free credits | ❔ | unknown | [official](https://picwish.com/pricing) |
| [Pixelcut](https://www.pixelcut.ai/pricing) | Free plan: limited background removal and upscaling, limited Magic Eraser/Generative Fill/Expand (generative tools around 3 uses/day reported; exact credit amount unpublished), exports without watermark | ✅ no | never | [official](https://www.pixelcut.ai/pricing) |
| [Reface](https://reface.ai) 🚫 no free tier | No free tier on web: face swaps cost tokens (1 token per face); limited demo/intro offers may be shown to new users | ❔ | unknown | [official](https://reface.ai/unboring/pricing) |
| [Remini](https://remini.ai) | Free app/web access is ad-supported and limited; exact allowance unpublished. Web free result is a watermarked preview and video enhancement is locked on free accounts | ❔ | never | [official](https://remini.ai) |
| [SnapEdit](https://snapedit.app/pricing) | Free plan: 10 credits/month, standard-quality export (max 1600px), unlimited non-AI features, watermarked exports | ✅ no | unknown | [official](https://snapedit.app/pricing) |
| [Topaz Photo](https://topazlabs.com/pricing) 🚫 no free tier | No free plan and no trial mode listed | ❔ | unknown | [official](https://topazlabs.com/pricing) |

## ai-infra

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Akash Network](https://akash.network/docs/getting-started/) 🚫 no free tier | One-time trial: $1 free credits for 30 days; trial deployments auto-close after 24 hours; top GPUs excluded | ⚠️ yes | 30 days | [official](https://akash.network/docs/getting-started/) |
| [Baseten](https://www.baseten.co/pricing/) 🚫 no free tier | One-time starting credits for new workspaces (amount not stated in current billing docs; blog said $30); no perpetual free plan | ✅ no | unknown | [official](https://docs.baseten.co/organization/billing) |
| [Daytona](https://www.daytona.io/pricing) | Advertised $200 free compute included, no card for trial; free credits not usable for GPU sandboxes | ✅ no | unknown | [official](https://www.daytona.io/pricing) |
| [E2B](https://e2b.dev/pricing) 🚫 no free tier | Hobby $0 with one-time $100 usage credit; sessions up to 1 hour, 10 concurrent sandboxes | ✅ no | one-time $100 credit; workspace blocked once credits run out without a payment method | [official](https://docs.e2b.dev/billing) |
| [io.net](https://io.net/docs/guides/payment/io-intelligence-payments) | IO Intelligence Standard: free light daily access then pay-as-you-go; daily amount unpublished. No free GPU credits. | ❔ | Daily allowance | [official](https://io.net/docs/guides/payment/io-intelligence-payments) |
| [Lambda](https://lambda.com/pricing) 🚫 no free tier | No free tier — paid on-demand instances only | ❔ | unknown | [official](https://lambda.com/pricing) |
| [Ollama Cloud](https://ollama.com/pricing) 🚫 no free tier | No free tier for cloud models — $0 subscription but every cloud request paid per token from purchased credits | ❔ | unknown | [official](https://ollama.com/pricing) |
| [Prime Intellect](https://www.primeintellect.ai/compute) 🚫 no free tier | No free tier — prepaid wallet, no signup credits found | ❔ | unknown | [official](https://docs.primeintellect.ai/sandboxes/overview) |
| [RunPod](https://www.runpod.io/pricing) 🚫 no free tier | No free tier — prepaid credits only | ✅ no | unknown | [official](https://docs.runpod.io/accounts-billing/billing) |
| [SaladCloud](https://salad.com/pricing/) 🚫 no free tier | No free tier — official FAQ: no free trial; pay-as-you-go per second | ❔ | unknown | [official](https://salad.com/pricing/) |
| [TensorDock](https://tensordock.com/) 🚫 no free tier | No free tier — pay-as-you-go from prepaid balance; deposit from $5 | ⚠️ yes | unknown | [official](https://console.tensordock.com/faq) |
| [Vast.ai](https://vast.ai/launch-your-gpu) 🚫 no free tier | No free tier — official page: no free trial currently; start with $5 credits | ⚠️ yes | unknown | [official](https://vast.ai/launch-your-gpu) |

## ai-legal

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [CoCounsel (Thomson Reuters)](https://legal.thomsonreuters.com/en/products/cocounsel) 🚫 no free tier | No free tier; free trial on request, otherwise demo/quote only (small-firm configurator prices reported, not a public list) | ❔ | unknown | [official](https://legal.thomsonreuters.com/en/products/cocounsel) |
| [DoNotPay](https://donotpay.com/) 🚫 no free tier | No free tier found; subscription reported about $18/month | ❔ | unknown | [official](https://donotpay.com/) |
| [Harvey](https://www.harvey.ai/) 🚫 no free tier | No free tier; demo/quote only, no published price | ❔ | unknown | [official](https://www.harvey.ai/) |
| [Lexis+ with Protégé (formerly Lexis+ AI)](https://www.lexisnexis.com/en-us/products/lexis-plus.page) 🚫 no free tier | No free tier; demo/quote only, no public seat price | ❔ | unknown | [official](https://www.lexisnexis.com/en-us/products/lexis-plus.page) |
| [Spellbook](https://www.spellbook.legal/) 🚫 no free tier | No free tier; short trial reported, pricing quote-based (formerly ~$89-100/user/month, pulled from site) | ❔ | trial 7 days | [official](https://www.spellbook.legal/) |

## ai-marketing

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [AdCreative.ai](https://www.adcreative.ai) 🚫 no free tier | Trial only: no free plan; 7-day free trial with 20 credits (credits spent on download) | ❔ | trial 7 days | [official](https://www.adcreative.ai) |
| [Ahrefs](https://ahrefs.com/free) | Ahrefs Free: unlimited verified websites, Site Audit 5,000 crawl credits/project/month, Site Explorer up to 1,000 backlinks and 1,000 keywords visible at once for verified sites, Web Analytics up to 1M events/project, AI Content Helper 1 free doc/month | ✅ no | never | [official](https://ahrefs.com/free) |
| [beehiiv](https://www.beehiiv.com/pricing) | Free (formerly Launch): up to 2,500 subscribers, unlimited sends, website and podcast included, 1 publication/seat | ❔ | never | [official](https://www.beehiiv.com/blog/beehiiv-pricing-2026) |
| [Buffer](https://buffer.com/pricing) | Free forever: up to 3 channels, 10 scheduled posts/channel at a time, 100 ideas, 1 user, AI Assistant, Insights, community inbox; API access with 5 keys and 1,000 requests/channel/month up to 3,000 | ✅ no | never | [official](https://buffer.com/pricing) |
| [Clearscope](https://www.clearscope.io/pricing) 🚫 no free tier | No free tier; 14-day free trial offered on pricing page | ❔ | trial 14 days | [official](https://www.clearscope.io/pricing) |
| [Frase](https://www.frase.io/pricing) 🚫 no free tier | Trial only: no free plan; 7-day trial of Professional features capped at 5 articles, 50 audit pages, 25 AI prompts and up to 3 seats | ✅ no | trial 7 days | [official](https://www.frase.io/pricing) |
| [Hootsuite](https://www.hootsuite.com/plans) 🚫 no free tier | Trial only: no free plan (retired in 2023); 14-day trial on self-serve plans, limited to 10-20 posts/day per organization, no bulk scheduling | ❔ | trial 14 days | [official](https://www.hootsuite.com/plans) |
| [Instantly](https://instantly.ai/blog/instantly-vs-apollo-vs-smartlead-comparison/) 🚫 no free tier | No free tier; 14-day free trial, no credit card required (250 uploaded contacts, 1,000 emails, 100 credits) | ✅ no | trial 14 days | [official](https://instantly.ai/blog/instantly-vs-apollo-vs-smartlead-comparison/) |
| [Kit (formerly ConvertKit)](https://kit.com/pricing) | Free: up to 10,000 subscribers, unlimited forms/landing pages and unlimited email broadcasts | ❔ | never | [official](https://help.kit.com/en/articles/16627071-the-kit-free-plan) |
| [Klaviyo](https://www.klaviyo.com/pricing) | Free: up to 250 active profiles, 500 emails/month, $5 mobile messages and $10 Composer usage/month, Reviews for 50 orders/month, Customer Agent 10 resolutions/month, Helpdesk 10 tickets/month | ❔ | never | [official](https://www.klaviyo.com/pricing) |
| [Later](https://later.com/pricing) | Free plan (in help centre, not on pricing page): limited scheduling, reported 12 posts/profile/month, 1 YouTube Short/month, calendar visibility 2 weeks back/ahead, Link in Bio, introductory analytics, no AI credits | ✅ no | never | [official](https://later.com/pricing) |
| [MarketMuse](https://marketmuse.com/pricing) | Free: 1 user, 10 queries/month, Topic Navigator, Keywords, SERP X-ray/Heatmap; no site inventory, tracked topics, Content Briefs or strategy documents | ❔ | never | [official](https://marketmuse.com/pricing) |
| [Metricool](https://metricool.com/pricing) | Free plan: 1 brand with one profile per network (no LinkedIn or X), 20 published posts/month, 30 days of analytics with watermark, 5 competitor profiles, 5 AI assistant credits/month | ✅ no | never | [official](https://metricool.com/pricing) |
| [NEURONwriter](https://neuronwriter.com/pricing/) 🚫 no free tier | No free tier; 7-day free trial on Gold plan terms, no credit card required | ✅ no | trial 7 days | [official](https://neuronwriter.com/pricing/) |
| [Predis.ai](https://predis.ai/pricing) 🚫 no free tier | Trial only: free plan removed in 2026; 3-day trial, card required, charged when trial ends, payments non-refundable | ⚠️ yes | trial 3 days | [official](https://predis.ai/pricing) |
| [Publer](https://publer.com/plans) | Free forever: 1 user, 1 workspace, 3 social accounts (X excluded), 10 scheduled posts/account, 25 drafts, 24-hour post history | ✅ no | never | [official](https://publer.com/plans) |
| [Scalenut](https://www.scalenut.com/pricing) 🚫 no free tier | No free tier; 7-day free trial on monthly Starter/Plus/Professional plans | ✅ no | trial 7 days | [official](https://www.scalenut.com/pricing) |
| [SE Ranking](https://seranking.com/subscription.html) 🚫 no free tier | No free tier; 14-day free trial (up to 10 projects, 750 tracked keywords/day, 20 AI prompts/day, 100K API credits), no credit card required; some free daily tool checks without an account | ✅ no | trial 14 days | [official](https://seranking.com/subscription.html) |
| [Semrush](https://www.semrush.com/prices) | Free plan: 1 demo project, 10 reports/day across core tools, up to 10 results/report, Site Audit 100 pages, Position Tracking 10 keywords, limited AI Visibility features | ✅ no | never | [official](https://www.semrush.com/prices) |
| [SocialBee](https://socialbee.com/pricing/) 🚫 no free tier | No free tier; 14-day free trial of Pro, no credit card required | ✅ no | trial 14 days | [official](https://socialbee.com/pricing/) |
| [Sprout Social](https://sproutsocial.com/plans-and-pricing/) 🚫 no free tier | No free tier; 30-day free trial, no credit card required | ✅ no | trial 30 days | [official](https://sproutsocial.com/insights/which-sprout-social-plan-is-right-for-you/) |
| [Surfer](https://surfer.ai/pricing) 🚫 no free tier | Trial only: no free plan; 7-day Pro trial, card required, auto-renews into chosen plan unless cancelled. Free standalone tools exist but are not a free plan | ⚠️ yes | trial 7 days | [official](https://surfer.ai/pricing) |
| [Ubersuggest](https://neilpatel.com/blog/is-ubersuggest-worth-it/) | Free limited use: 3 free searches/day unsubscribed; free Chrome extension | ❔ | never | [official](https://neilpatel.com/blog/is-ubersuggest-worth-it/) |
| [Vista Social](https://vistasocial.com/pricing/) 🚫 no free tier | No free tier; 14-day free trial, no credit card required | ✅ no | trial 14 days | [official](https://vistasocial.com/llms.txt) |

## ai-presentations

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Alai](https://getalai.com/pricing) | Free forever: unlimited presentations, 300 AI credits with no renewals, up to 10 AI slides per prompt, PDF/PPT export, watermarks cannot be removed | ✅ no | AI credits finite: 300 with no renewals (presentations unlimited) | [official](https://getalai.com/pricing) |
| [Beautiful.ai](https://www.beautiful.ai/pricing) | Free: 50 slides free, no credit card; 14-day Pro/Team trial also offered; students with .edu email get a free year | ✅ no | never | [official](https://www.beautiful.ai/pricing) |
| [Decktopus](https://decktopus.com/pricing) 🚫 no free tier | No free plan; new users get signup credits for a first deck (about a 3-slide presentation) that cannot be exported and carries a Decktopus watermark | ❔ | signup credits only | [official](https://decktopus.com/pricing) |
| [Gamma](https://gamma.app) 🚫 no free tier | Free: 400 credits at signup (one-time, no refresh; more via referrals), up to 10 slides per prompt, PDF/PPTX import and export | ✅ no | one-time signup credits, do not refresh | [official](https://help.gamma.app/en/articles/7834324-how-do-credits-work-in-gamma) |
| [Pitch](https://pitch.com/pricing) | Free: unlimited presentations for up to 5 members, 500 one-time AI credits (do not renew), 10 GB storage, branded exports, no PowerPoint export | ✅ no | never | [official](https://pitch.com/pricing) |
| [Plus AI](https://plusai.com/pricing) 🚫 no free tier | No free tier; 7-day free trial of a paid plan with 1,000 AI credits, credit card required and charged automatically when the trial ends | ⚠️ yes | trial 7 days | [official](https://plusai.com/pricing) |
| [Presentations.AI](https://presentations.ai) | Free Starter: 200 credits, about 20 slides at 10 credits/slide, no card needed; PowerPoint export with each slide as an image | ✅ no | unknown | [official](https://presentations.ai) |
| [Prezi](https://prezi.com/pricing) | Free Basic (not shown on main pricing page): up to 5 public presentations, 500 one-time AI credits, watermark, no PDF export or offline access | ✅ no | never | [official](https://prezi.com/pricing) |
| [Slidebean](https://slidebean.com/pricing) | Free account with no card and no time limit: unlimited presentations from scratch or selected templates, but no sharing, downloading or brand customization | ✅ no | never | [official](https://slidebean.com/pricing) |
| [SlidesAI](https://www.slidesai.io/pricing) | Free Basic: 200 AI credits/month (expire monthly), Lite & Balanced models, decks up to 10 slides, 1 Brand Kit, up to 2 members + 2 guests | ✅ no | never | [official](https://www.slidesai.io/pricing) |
| [Storydoc](https://www.storydoc.com/pricing) 🚫 no free tier | No free tier; 14-day free trial with full editor, templates and 750 AI credits, no credit card required | ✅ no | trial 14 days | [official](https://www.storydoc.com/pricing) |
| [Tome](https://tome.app/pricing) 🚫 no free tier | No free tier: Tome Slides shut down on 30 Apr 2025, files deleted, tome.app offline; nothing to sign up for | ❔ | unknown | [official](https://theproofdesk.com/tome-app-review) |

## ai-productivity

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Akiflow](https://akiflow.com/pricing) 🚫 no free tier | No free plan. 7-day full-access trial of Pro, card required; subscription starts after the trial unless cancelled | ⚠️ yes | trial 7 days | [official](https://akiflow.com/llms.txt) |
| [Asana](https://asana.com/pricing) | Personal free forever: up to 2 users, unlimited tasks/projects, 100 MB max file size; no Asana AI included on Free | ✅ no | never | [official](https://asana.com/pricing) |
| [Avoma](https://www.avoma.com/pricing) 🚫 no free tier | No free recording plan. 14-day unrestricted trial of Organization with all add-ons, no credit card; viewer/collaborator seats are always free but cannot record | ✅ no | trial 14 days | [official](https://www.avoma.com/pricing) |
| [Circleback](https://circleback.ai/pricing) | Free: unlimited online and in-person meetings and members, AI notes/action items, speaker-labeled transcripts, Ask Circleback, limited automations, API/MCP/CLI access, 2 teams, 30-day meeting and recording history | ❔ | never | [official](https://circleback.ai/pricing) |
| [Claap](https://www.claap.io/pricing) | Basic $0/license: 10 videos per user and 300 recording minutes in total (not per month), 3 uploads total, 3 months storage, basic AI summary, calendar/conference sync, Chrome recorder, Claap MCP; free workspace up to 20 members, max 5 Basic licenses | ❔ | Finite totals, not per month: 10 videos/user, 300 recording minutes total, 3 uploads total | [official](https://www.claap.io/pricing) |
| [ClickUp](https://clickup.com/pricing) | Free Forever: unlimited members/tasks, 60 MB storage, 5 Spaces, 100 automation actions/month; no AI Credits or Brain AI included on Free | ✅ no | never | [official](https://clickup.com/pricing) |
| [Fathom](https://www.fathom.ai/pricing) | Free forever: unlimited recordings and transcriptions, instant AI summaries, clips, playlists and search; API keys/webhooks included | ✅ no | never | [official](https://www.fathom.ai/pricing) |
| [Fellow](https://fellow.ai/pricing) | Free for up to 5 seats: 5 AI notes and 5 AI recordings per user for the lifetime of the account (not per month), 5 audio/video uploads per user lifetime, AI summary/transcription/action items, Ask Fellow, Meet/Zoom/Teams/Slack integrations, limited note history | ❔ | finite lifetime totals, no refill | [official](https://fellow.ai/pricing) |
| [Gong](https://www.gong.io/pricing) 🚫 no free tier | No free plan and no self-serve free trial; pricing is by quote (per-user licenses plus a platform fee based on users supported). Free collaborator access exists only inside a paid account | ❔ | unknown | [official](https://www.gong.io/pricing) |
| [Grain](https://grain.com/pricing) | Free forever for individuals: unlimited meetings up to 45 minutes each, AI notes/action items and recaps, live transcripts, clips, bot or bot-free desktop recording, basic MCP, 30-day meeting history, 5 manual uploads in total | ❔ | never | [official](https://grain.com/pricing) |
| [Granola](https://www.granola.ai/pricing) | Basic free: AI meeting notes and chat across meetings, shared folders, custom templates, Slack integration; only last 30 days of meeting history visible | ✅ no | never | [official](https://www.granola.ai/pricing) |
| [Hex](https://hex.tech/pricing) | Community free: 5 AI credits/editor/month, any data source, all cell types, small compute (4 GB RAM), up to 5 published apps, 7-day version history | ❔ | never | [official](https://hex.tech/pricing) |
| [Julius AI](https://julius.ai/pricing) | Free: 25 daily credits (reset 00:00 UTC, no rollover) plus 75 one-time welcome credits for eligible new web accounts; Lite models only; files deleted after 1h inactivity | ✅ no | never | [official](https://julius.ai/pricing) |
| [MeetGeek](https://meetgeek.ai/pricing) | Basic free forever: 3 hours of transcription/month, recordings up to 2 hours, 3 months transcript storage, 1 month audio storage, AI summary per meeting, AI Chat/search, bot or bot-free recording, uploads, API and MCP access | ✅ no | never | [official](https://meetgeek.ai/pricing) |
| [Mem](https://get.mem.ai/pricing) 🚫 no free tier | No free tier for new users: Mem is winding down, no new paid subscriptions, notes read-only from 2026-12-18 and shutdown 2027-01-15 | ❔ | shuts down 2027-01-15 | [official](https://get.mem.ai/pricing) |
| [monday.com](https://monday.com/pricing) | Free: up to 2 seats, 3 boards, 3 docs, 200 items; no AI credits/features, automations or integrations on Free | ✅ no | never | [official](https://monday.com/pricing) |
| [Motion](https://www.usemotion.com/pricing) 🚫 no free tier | No free tier; 7-day free trial only | ⚠️ yes | trial 7 days | [official](https://www.usemotion.com/pricing) |
| [Notta](https://www.notta.ai/en/pricing) | Free for 1 seat: 120 transcription minutes/month but only up to 3 minutes per conversation, 50 file uploads/month, 10 AI summaries/month, 1,000 Notta Brain credits/month, speaker identification | ✅ no | never | [official](https://www.notta.ai/en/pricing) |
| [Read AI](https://www.read.ai/plans-pricing) | Free: 5 meeting reports/transcripts per month, meetings up to 1 hour, summaries, transcription, personalized meeting coach, unlimited Ask Read search and basic integrations; no audio/video uploads | ✅ no | never | [official](https://www.read.ai/plans-pricing) |
| [Recall](https://www.recall.it/pricing) | Free forever: 10 AI summaries/month, unlimited saved articles/videos/PDFs, unlimited block notes with tables and to-do lists, visual knowledge graph linking, API and MCP access | ✅ no | never | [official](https://www.recall.it/pricing) |
| [Reclaim.ai](https://reclaim.ai/pricing) | Lite free forever for 1 user: 1-week scheduling range, 2 connected calendars, 1 Calendar Sync, 1 Scheduling Link, 5 AI Agents, limited AI Assistant | ✅ no | never | [official](https://reclaim.ai/pricing) |
| [Rows](https://rows.com/pricing) | Free forever: unlimited spreadsheets, 5 AI tasks/month, 1 MB import limit, 10 integration accounts, up to 3 guests, 500 API calls/month | ✅ no | never | [official](https://rows.com/pricing) |
| [Saner.AI](https://saner.ai/pricing) | Free: limited basic AI usage, storage for about 100 tasks and notes, with the full feature set (task system, note system, Smart Search, OCR, connectors, calendar, inbox, mobile apps, Chrome extension, external AI access) | ❔ | never | [official](https://saner.ai/pricing) |
| [Sembly AI](https://www.sembly.ai/pricing/) | Free for 1 user: 5 meeting hours, transcription in 45+ languages, meeting notes/summaries, tasks, basic AI chat, 1 month meeting history, 2 clients, one-time 1,500 Studio credit bonus (0 monthly credits) | ❔ | never | [official](https://www.sembly.ai/pricing/) |
| [Sunsama](https://www.sunsama.com/pricing) 🚫 no free tier | No free tier; 14-day free trial with all features, no card required | ✅ no | trial 14 days | [official](https://www.sunsama.com/pricing) |
| [Supernormal](https://supernormal.com/pricing) | Free forever: meeting notetaker, 5 daily credits and 15 monthly credits, unlimited rooms, generate presentations/images/databases, connect your own agents (Claude, ChatGPT) | ✅ no | never | [official](https://supernormal.com/pricing) |
| [Tactiq](https://tactiq.io/buy) | Free forever for 1 user: 10 transcripts/month, 5 AI credits/month, AI-generated insights, in-meeting AI, share and export transcripts | ✅ no | never | [official](https://tactiq.io/buy) |
| [Tana](https://tana.inc/pricing) | Free forever: botless meeting agent for Zoom, Teams and Google Meet, unlimited meetings (fair use), 30 days of searchable meeting history (older meetings archived, never deleted), share anything from a meeting, 1 external agent per person, basic AI for search/usage; paid plans have a 14-day free trial, no credit card required | ❔ | never | [official](https://tana.inc/pricing) |
| [tl;dv](https://tldv.io/pricing) | Free: unlimited recordings/transcription (100+ languages, 3h per recording, 40 web recordings/week); full AI notes on only 10 meetings lifetime, then first 10 minutes; 10 Ask AI queries and 5 uploads lifetime; recordings kept up to 3 months | ✅ no | never | [official](https://tldv.io/pricing) |
| [Todoist](https://todoist.com/pricing) | Beginner free: 5 personal + 5 team projects, 3 filter views, 1 connected calendar, 5 MB uploads, 10 AI task-capture sessions/month (Ramble + Task Capture Assist combined) | ❔ | never | [official](https://todoist.com/pricing) |

## ai-real-estate

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [EliseAI](https://www.eliseai.com/) 🚫 no free tier | No free tier; quote/demo only, no published price | ❔ | unknown | [official](https://www.eliseai.com/) |
| [Lofty](https://www.lofty.com/) | Free Sales Agent tier for 10 leads reported in help center, inside quote-priced platform; no standalone free plan | ❔ | never | [official](https://www.lofty.com/) |
| [Realtor.com](https://www.realtor.com/) | Free for consumers: search, save homes, alerts and agent connection | ✅ no | never | [official](https://www.realtor.com/pro) |
| [Redfin](https://www.redfin.com/) | Free search, Redfin Estimate, saved searches, alerts and tour booking | ✅ no | never | [official](https://www.redfin.com/) |
| [Zillow](https://www.zillow.com/) | Free for buyers/renters/sellers: search, saved homes, alerts, Zestimates, agent contact | ✅ no | never | [official](https://www.zillow.com/) |

## ai-resume

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Enhancv](https://enhancv.com/pricing/) 🚫 no free tier | No permanent free tier; 7-day free plan with Enhancv branding, then editing locks | ✅ no | trial 7 days | [official](https://enhancv.com/pricing/) |
| [Jobscan](https://www.jobscan.co/pricing) | Free: 5 resume scans/month plus builder with PDF/Word downloads | ✅ no | never | [official](https://jobscansupport.frontkb.com/en/articles/11538113) |
| [Kickresume](https://www.kickresume.com/en/pricing/) | Free: 4 basic templates, unlimited downloads; AI writer is paid | ✅ no | never | [official](https://www.kickresume.com/en/pricing/) |
| [Novoresume](https://novoresume.com) | Basic free: 1 one-page resume, 8 templates, 2 AI credits/month, Novoresume branding on the PDF | ✅ no | never | [official](https://novoresume.com/page/pricing) |
| [Resume Worded](https://resumeworded.com/get-pro) | Free account: resume score, a sample of the feedback and previews of the AI tools | ❔ | never | [official](https://resumeworded.com/get-pro) |
| [Resume.io](https://resume.io/pricing) | Free: 1 resume, TXT download only (PDF free in one template per reports) | ✅ no | never | [official](https://resume.io/pricing) |
| [Rezi](https://www.rezi.ai/pricing) | Free: 1 resume, 3 PDF downloads, limited AI/score/keyword tools, PDFs with no watermark or logo on any plan (free forever) | ✅ no | never | [official](https://www.rezi.ai/pricing) |
| [Teal](https://www.tealhq.com/pricing) | Free Forever: unlimited resumes/job tracking, 10 templates, limited one-time AI credits (5 bullets, 2 summaries, 2 cover letters) | ✅ no | never | [official](https://www.tealhq.com/pricing) |
| [Zety](https://zety.com/pricing) | Basic free: resume/cover letter builders and templates, unlimited edits, download in TXT format only | ❔ | never | [official](https://zety.com/pricing) |

## ai-support

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Botpress](https://botpress.com/pricing) | Free: 100 conversations/month hard-capped (no top-ups), 3 seats, 3 AI agents, AI usage included, storage caps | ✅ no | never | [official](https://botpress.com/blog/pricing-update-may-2026) |
| [Chatbase](https://www.chatbase.com/pricing) 🚫 no free tier | No free tier; 7-day trial on self-serve plans, card required (Hobby trial capped at 500 message credits) | ⚠️ yes | trial 7 days | [official](https://www.chatbase.com/pricing) |
| [Crisp AI (Hugo)](https://help.crisp.chat/en/article/how-does-hugo-ai-pricing-and-billing-works-h78hkv/) | Free plan: 2 seats, SDKs included; no Hugo AI credits included on Free | ✅ no | never | [official](https://help.crisp.chat/en/article/how-does-hugo-ai-pricing-and-billing-works-h78hkv/) |
| [CustomGPT.ai](https://customgpt.ai/customgpt-pricing-explained/) 🚫 no free tier | No free tier; 7-day free trial, credit card required, auto-charged unless cancelled | ⚠️ yes | trial 7 days | [official](https://customgpt.ai/faq/) |
| [Drift (Salesloft)](https://www.drift.com) 🚫 no free tier | No free tier and no public trial or price; sales quote only, product sunsetting with 1mind as successor | ❔ | sunset announced 2026-03 | [official](https://www.salesloft.com/company/newsroom/1-mind-partnership) |
| [Freshdesk](https://www.freshworks.com/freshdesk/helpdesk-system/) 🚫 no free tier | No permanent free plan: 14-day free trial, then an optional Free Program for 1-2 agents for 6 months (ticketing, knowledge base, pre-built reports) activated from inside the account; after 6 months a paid plan is required | ✅ no | trial 14 days; Free Program 6 months | [official](https://crmsupport.freshworks.com/support/solutions/articles/50000011778-understanding-freshdesk-pricing-plans) |
| [Intercom Fin](https://www.intercom.com/pricing) 🚫 no free tier | No free tier; 14-day free trial, no card required; Fin priced per outcome on paid plans | ✅ no | trial 14 days | [official](https://www.intercom.com/pricing) |
| [SiteGPT](https://sitegpt.ai/pricing) 🚫 no free tier | No free tier; 7-day free trial, credit card required, trial includes 4,000 messages (advanced message counts as 10) | ⚠️ yes | trial 7 days | [official](https://sitegpt.ai/pricing) |
| [Tidio Lyro](https://www.tidio.com/pricing/) | Free forever: 50 human conversations/month, 100 Flows visitors/month, and 50 one-time Lyro AI conversations per project (lifetime, do not renew) | ✅ no | never | [official](https://www.tidio.com/pricing/) |
| [Voiceflow](https://www.voiceflow.com/pricing) 🚫 no free tier | Free plan with a one-time credit grant that does not renew (amount not stated on public pricing page; Dec 2026 in-app checks reported $1-$5); agencies get a separate no-card trial | ✅ no | one-time credits | [official](https://www.voiceflow.com/pricing) |
| [Zendesk AI](https://www.zendesk.com/pricing) 🚫 no free tier | No free tier; 14-day free trial | ✅ no | trial 14 days | [official](https://www.zendesk.com/pricing) |

## ai-translation

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Google Translate](https://translate.google.com/) | Free app/web translation with camera, voice, conversation and offline packs; limits not published as a tier | ✅ no | never | [official](https://translate.google.com/) |
| [Lingvanex](https://lingvanex.com/) | Free basic app/web translation (web text limit reported 3,000 chars); fuller offline use paid | ❔ | never | [official](https://lingvanex.com/) |
| [Microsoft Translator](https://www.microsoft.com/en-us/translator) | Free consumer app for text, voice, camera and conversation translation | ✅ no | never | [official](https://www.microsoft.com/en-us/translator) |
| [Papago (Naver)](https://papago.naver.com/) | Free text, voice, image and offline translation; no paid consumer plan needed | ✅ no | never | [official](https://papago.naver.com/) |
| [Yandex Translate](https://translate.yandex.com/) | Free personal text, voice, image and document translation; text limit reported 10,000 chars | ✅ no | never | [official](https://translate.yandex.com/) |

## ai-video

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Arcads](https://arcads.ai) 🚫 no free tier | No free tier: 72-hour free trial with 1,000 credits and all features unlocked; card required (hold, not charged) and Starter starts automatically unless cancelled | ⚠️ yes | Trial lasts 72 hours from sign-up | [official](https://help.arcads.ai/en/articles/17595066-how-does-arcads-pricing-work) |
| [Captions](https://captions.ai/pricing) 🚫 no free tier | No recurring free tier. One-time package: 60-200 one-time credits (no refresh), one caption template, basic editing, no watermark on free features | ❔ | one-time credits, no refresh; expiry not stated | [official](https://captions.ai/pricing) |
| [Colossyan](https://www.colossyan.com/pricing) | Free Starter: 20 NEO avatar minutes/month + 0.5 NEO2 minutes/month, 1 editor, 15 auto-translations/month, watermark, no SCORM | ✅ no | never | [official](https://www.colossyan.com/pricing) |
| [Creatify](https://creatify.ai/pricing) | Free $0: 10 credits/month, up to 2 video ads or 20 image ads, 300 AI actors, 40 ad templates, watermarked exports | ✅ no | Unused paid-plan credits roll over for one extra month; free-plan credits do not carry into a paid upgrade | [official](https://creatify.ai/pricing) |
| [D-ID](https://www.d-id.com/pricing) 🚫 no free tier | No free tier; 14-day trial with 3 minutes across videos, agents, Video Translate and API, full-screen watermark, personal use only; then Lite from $5.90/month | ❔ | trial 14 days | [official](https://www.d-id.com/pricing) |
| [Fliki](https://fliki.ai/pricing) | Free: 3 credits/month, 300 voices, 3 minutes of 720p video/month with watermark (or up to 12 minutes of voiceover), no commercial rights | ✅ no | never | [official](https://fliki.ai/pricing) |
| [HeyGen](https://www.heygen.com/pricing) | Free: up to 3 watermarked videos/month, up to 1 minute each, 500+ presenters, 1 custom avatar, personal/non-commercial use only | ✅ no | never | [official](https://www.heygen.com/pricing) |
| [invideo AI](https://invideo.io/pricing/) | Free plan with a limited weekly credit allowance (amount not published), watermarked downloads; editor, edits and exports use no credits | ✅ no | never | [official](https://invideo.io/pricing/) |
| [Kapwing](https://www.kapwing.com/pricing) | Free: 10 AI credits for the life of the account (about 10 min auto-subtitles), watermarked 720p exports up to 4 minutes, 30 export minutes/month, 5 GB storage, projects kept 3 days | ❔ | never | [official](https://www.kapwing.com/pricing) |
| [Klap](https://klap.app/pricing) 🚫 no free tier | No free tier: one free try on 1 video with no credit card, preview and edit only; downloading or posting requires a paid plan | ✅ no | unknown | [official](https://klap.app/pricing) |
| [Lumen5](https://lumen5.com/pricing/) | Free $0/forever: 5 videos/month, max 2-minute videos, 720p, Lumen5 branded outro, 2 AI voiceover minutes | ✅ no | never | [official](https://lumen5.com/pricing/) |
| [Opus Clip](https://www.opus.pro/pricing) | Free Forever: 60 credits/month (1 credit = 1 minute of source video), up to 1080p, watermark, no editing, clips exportable for 3 days | ✅ no | never | [official](https://www.opus.pro/pricing) |
| [Pictory](https://pictory.ai/pricing/) 🚫 no free tier | No free tier; 14-day free trial with 300 credits (up to ~10 min), 3 videos, 720p with branding, then Starter from $25/month billed yearly | ✅ no | trial 14 days | [official](https://pictory.ai/pricing/) |
| [Rask AI](https://www.rask.ai/pricing) 🚫 no free tier | No free tier: free trial only with 3 minutes of localization, no credit card, voice cloning and built-in editor; no lip-sync on trial | ✅ no | Trial minutes expire 7 days after account creation (per terms summarized in December 2026 reads) | [official](https://www.rask.ai/pricing) |
| [Reka](https://docs.reka.ai/vision/pricing) 🚫 no free tier | Vision API only: 3 hours (180 minutes) of indexed video including indexing, search and Q&A | ❔ | one-time allowance (3 hours indexed video) | [official](https://docs.reka.ai/vision/pricing) |
| [Runway](https://runway.com) 🚫 no free tier | Free plan: 125 one-time credits, selection of generative models, 5GB asset storage. Credits do not refill monthly. | ✅ no | one-time credits; do not expire, do not refill | [official](https://runway.com/pricing) |
| [Steve AI](https://app.steve.ai/pricing) | Free plan with limited monthly AI video/image credits and watermarked, non-HD exports (exact allowance conflicts across official pages) | ❔ | never | [official](https://app.steve.ai/pricing) |
| [Submagic](https://www.submagic.co/pricing) 🚫 no free tier | Free: 15 credits (about 5 captioned uploads), watermarked exports, no card; official help pages disagree on whether credits are one-time or monthly | ✅ no | unknown: official pages disagree on whether the 15 free credits are one-time or monthly | [official](https://www.submagic.co/pricing) |
| [sync. labs (sync.so)](https://sync.so) | Free $0, no credit card: 3 lip-sync video generations/month up to 15 seconds each (watermarked), plus a shared pool of 10 text-to-speech/dubbing generations/month (up to 3 dubbing) | ✅ no | unknown | [official](https://sync.so/docs/product/billing) |
| [Synthesia](https://www.synthesia.io/pricing) | Free Basic: 500 credits/month, 10 minutes of Studio video or dubbing/month, 9 avatars, watermark, share-by-link only (no downloads) | ✅ no | never | [official](https://www.synthesia.io/pricing) |
| [Tavus](https://www.tavus.io/pricing) | Developer Basic free, no upfront payment: 25 minutes/month of AI conversational video, 5 minutes/month of AI video generation, access to 25 stock replicas, 30+ languages | ❔ | unknown | [official](https://www.tavus.io/pricing) |
| [VEED](https://www.veed.io/pricing) | Free: 50 AI credits/month (some regions only), 10 minutes of auto subtitles/month, watermarked 720p exports up to 10 minutes, 2 GB storage | ✅ no | never | [official](https://www.veed.io/pricing) |
| [Vizard](https://vizard.ai/pricing) | Free $0/mo: 60 credits/month, full editor, 720p, projects expire after 3 days; Clipping exports have no watermark, Agent videos are watermarked | ✅ no | Free projects expire after 3 days (official help center) | [official](https://vizard.ai/pricing) |
| [Vyond](https://www.vyond.com/faqs/) 🚫 no free tier | No free tier: free trial only, max 3 videos, 2,000 credits, watermarked exports, no downloads; AI avatars not included in free trial | ❔ | Videos created during a free trial are kept for 90 days | [official](https://www.vyond.com/faqs/) |
| [Wisecut](https://www.wisecut.ai/pricing) | Free: 30 credits/month (30 min Editor time), 480p exports up to 3 minutes, no watermark per pricing page, no Autopilot/Social Hub | ❔ | never | [official](https://www.wisecut.ai/pricing) |

## ai-writing

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Anyword](https://anyword.com/pricing) 🚫 no free tier | No free tier; 7-day free trial capped at 2,500 words, then Starter from $39/month billed yearly (unlimited words, 50-100 predictions/month) | ❔ | trial 7 days | [official](https://anyword.com/pricing) |
| [Byword](https://byword.ai/pricing/) 🚫 no free tier | Free: 5 one-time article credits on signup, no credit card required, solo use, up to 3 domains | ✅ no | one-time credits, no time limit stated | [official](https://byword.ai/pricing/) |
| [Copy.ai](https://www.copy.ai/pricing) 🚫 no free tier | No free tier (free plan sunset after Fullcast acquisition); cheapest entry is Chat at $24/month billed yearly (5 seats, unlimited words in Chat, no Workflow credits) | ✅ no | unknown | [official](https://www.copy.ai/pricing) |
| [GPTZero](https://gptzero.me/pricing) | Free: 10,000 words/month, basic AI scan, 1 free Advanced Scan, 5 AI highlights in Chrome extension | ✅ no | never | [official](https://gptzero.me/pricing) |
| [HyperWrite](https://www.hyperwriteai.com/pricing) | Free account: limited monthly credits on the basic AI model (amount not published), limited TypeAhead, basic features | ❔ | never | [official](https://www.hyperwriteai.com/pricing) |
| [Jasper](https://www.jasper.ai/pricing) 🚫 no free tier | No free tier; 7-day free trial of Pro (1 seat, 2 Brand Voices, 5 Knowledge assets), then Pro from $59/month billed yearly | ⚠️ yes | trial 7 days | [official](https://www.jasper.ai/pricing) |
| [Junia AI](https://www.junia.ai/pricing) | Free plan, no credit card required (limits not published on pricing page) | ✅ no | never | [official](https://www.junia.ai/compare/junia-vs-frase) |
| [Koala AI](https://koala.sh/blog/best-ai-writers-for-seo) 🚫 no free tier | Free account: 5,000 one-time words, no credit card; free site analysis without an account | ✅ no | one-time allowance; does not replenish monthly | [official](https://koala.sh/blog/best-ai-writers-for-seo) |
| [LanguageTool](https://languagetool.org/) | Free version on the website, no sign-up required: spelling, simple punctuation and some style checks in 30+ languages | ✅ no | never | [official](https://languagetool.org/onboarding-premium?force_language=1) |
| [Lex](https://lex.page/pricing) 🚫 no free tier | No free tier for new users: Lex closed to new customers in Sep 2026 and is winding down by end of 2026; existing free accounts had smaller-model AI with daily caps | ❔ | unknown | [official](https://www.aiignitions.com/lex-page-review) |
| [ProWritingAid](https://prowritingaid.com/en/Appclick/Desktop/App/Purchase) | Free: 500-word limit per check, grammar/spelling/punctuation, 10 rephrases/day, 3 Sparks/day, 2 runs per report | ❔ | never | [official](https://help.prowritingaid.com/article/95-what-is-the-difference-between-free) |
| [Rytr](https://rytr.me/pricing) | Free forever: 1 connected source, 25 active relationships, 25 Engage actions/month, 3 person research runs/month, daily briefing; writing allowance not published on the Dec 2026 pricing page (was 10,000 characters/month in Nov 2026) | ✅ no | never | [official](https://rytr.me/pricing) |
| [Sudowrite](https://www.sudowrite.com/pricing) 🚫 no free tier | No free tier; free trial with no credit card (length/credits not stated on pricing page; 7-day refund window), then Hobby & Student from $10/month billed yearly | ✅ no | trial (length unpublished) | [official](https://www.sudowrite.com/pricing) |
| [TextCortex](https://textcortex.com/pricing) 🚫 no free tier | No free tier (former 20-creations/day free plan removed); 14-day free trial, then Premium from $23.99/user/month billed yearly | ✅ no | trial 14 days | [official](https://textcortex.com/pricing) |
| [Undetectable AI](https://undetectable.ai/pricing) | AI detector free without sign-up; humanizer only a 250-word free trial | ✅ no | never | [official](https://undetectable.ai/pricing) |
| [Wordtune](https://www.wordtune.com/pricing) | Free Basic: 10 rewrites & AI suggestions/day, 3 AI summaries/month, unlimited spelling and grammar checks | ✅ no | never | [official](https://www.wordtune.com/pricing) |
| [WRITER](https://writer.com/plans/) 🚫 no free tier | No free tier; 14-day free trial of Starter (up to 5 users, 5 Playbooks, 3 active connectors), no credit card required | ✅ no | trial 14 days | [official](https://writer.com/plans/) |
| [Writesonic](https://writesonic.com/pricing) 🚫 no free tier | No free tier; 7-day free trial (card required, temporary $1 hold), then Essentials from $79/month billed annually (50 prompts, 4,500 AI answers/month, 1 project, 1 country) | ⚠️ yes | trial 7 days | [official](https://writesonic.com/pricing) |

## analytics

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Amplitude](https://www.amplitude.com/pricing) | 2M events/month, 10k session replays/month, unlimited seats, unlimited feature flags, 10 saved charts per org, 1-year data access | ✅ no | never | [official](https://www.amplitude.com/pricing) |
| [Mixpanel](https://mixpanel.com/pricing) | Up to 1M events/month, 10k session replays/month, 1k monthly experiment users, up to 10 active feature flags, unlimited seats | ✅ no | never | [official](https://mixpanel.com/m/free-plan/) |
| [PostHog](https://posthog.com/pricing) | Per month, resetting: 1M analytics events; 5K session replay recordings; 1M feature flag requests; 100K error-tracking exceptions; 1,500 survey responses; 10 GB logs ingested; 1 project; unlimited team members; 1-year data retention | ✅ no | never | [official](https://posthog.com/pricing) |
| [Umami Cloud](https://umami.is/pricing) | Hobby: up to 100k events/month, 1 website, 6-month data retention, community support | ❔ | unknown | [official](https://umami.is/pricing) |

## auth

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Auth0](https://auth0.com/pricing) | Free: up to 25,000 monthly active users; 1 tenant; 3 admins; unlimited social connections; passwordless and passkeys; 5 organizations; 1,000 machine-to-machine authentications; 1-day log retention; 1 custom domain (credit-card verification required for custom domains) | ✅ no | never | [official](https://auth0.com/pricing) |
| [Clerk](https://clerk.com/pricing) | Hobby (Free): 50,000 monthly retained users per app; unlimited applications; up to 3 dashboard seats; up to 3 social connections; 100 monthly retained organizations (up to 20 members per organization); custom domain; fixed 7-day session lifetime; 1-day log retention | ✅ no | never | [official](https://clerk.com/pricing) |
| [Kinde](https://www.kinde.com/pricing/) | Free forever: 10,500 monthly active users, 5 monthly active organizations, MFA, custom domain, 10 feature flags, 1 enterprise SSO connection, unlimited dashboard seats | ✅ no | never | [official](https://www.kinde.com/pricing/) |
| [Logto Cloud](https://logto.io/pricing) | Free: up to 50,000 MAU, 50K access tokens/month, 3 applications, 1 machine-to-machine app, 3 social connectors, 1 custom domain, 1 webhook, 3-day audit log retention | ✅ no | unknown | [official](https://logto.io/pricing) |
| [Stytch](https://stytch.com/pricing) | Pay-as-you-go from $0: always free 10,000 monthly active users/AI agents, unlimited organizations, 5 SSO or SCIM connections, 1,000 M2M tokens, 10,000 device fingerprints | ❔ | unknown | [official](https://stytch.com/pricing) |
| [WorkOS](https://workos.com/pricing) | AuthKit user management free for first 1M monthly active users (then $2,500/month per additional 1M); staging environments free; Radar free for first 1,000 checks | ⚠️ yes | unknown | [official](https://workos.com/pricing.md) |

## chat

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Ably](https://ably.com/pricing) | Free package: 500 monthly active users, 6,000,000 messages/month, 500 concurrent connections, 500 concurrent channels, full platform access | ✅ no | never | [official](https://ably.com/docs/platform/pricing/free.md) |
| [Pusher Channels](https://pusher.com/channels/pricing) | Sandbox free: 200,000 messages/day, 100 concurrent connections, standard support | ❔ | never | [official](https://pusher.com/channels/use-cases/chat/) |

## ci

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Bitbucket Pipelines](https://www.atlassian.com/software/bitbucket/pricing?tab=) | Free plan (up to 5 users): unlimited public/private repositories, 50 Pipelines build minutes/month, 1 GB Git LFS storage | ❔ | monthly reset | [official](https://www.atlassian.com/software/bitbucket/pricing?tab=) |
| [CircleCI](https://circleci.com/pricing/) | 30,000 credits/month, up to 5 active users/month, 30x concurrency, Docker/Windows/Linux/Arm/macOS/self-hosted runners; open source up to 400,000 credits/month for Linux/Arm/Docker | ✅ no | never | [official](https://circleci.com/pricing/) |
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard GitHub-hosted runners free in public repositories and for self-hosted runners; GitHub Free private repos: $12 USD/month included compute usage (about 2,000 standard Linux 2-core minutes), 500 MB artifact storage, 10 GB cache per repository | ✅ no | monthly reset | [official](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |
| [GitLab CI](https://about.gitlab.com/pricing) | GitLab.com Free: 400 compute minutes/month per top-level group on GitLab-hosted runners (card/debit verification required to use hosted runners on Free; not required with your own runners); 5 users per private top-level group; 10 GiB storage per project; self-hosted runners unlimited | ⚠️ yes | never | [official](https://about.gitlab.com/pricing) |

## cms

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Contentful](https://www.contentful.com/pricing/) | 10 users, 2 roles, 2 locales, 100,000 API calls/mo, 50 GB CDN bandwidth/mo, 1 Starter Space (25 content types, 2 environments, 10,000 records) | ✅ no | never | [official](https://www.contentful.com/pricing/) |
| [DatoCMS](https://www.datocms.com/pricing) | Free plan: up to 3 projects, 300 records, 200 MB file storage, 10 GB traffic/month, 100k Content Delivery API calls/month, 25k Content Management API calls/month, no overages | ❔ | unknown | [official](https://www.datocms.com/pricing) |
| [Hygraph](https://hygraph.com/pricing) | Hobby: 3 seats, 2 locales, 2 roles, 20 models, 10 components, 1,000 entries, 500,000 API calls/mo, 100 GB asset traffic/mo, unlimited asset storage (50 MB max upload), 1 environment | ✅ no | never | [official](https://hygraph.com/pricing) |
| [Prismic](https://prismic.io/pricing) | Free per repository: 1 user, 2 locales, unlimited documents/types/assets, 4 million API calls/month, 100 GB CDN bandwidth/month, no overages | ❔ | unknown | [official](https://prismic.io/pricing) |
| [Sanity](https://www.sanity.io/pricing) | 20 seats, 2 roles, 2 public datasets, 10,000 documents, 1M API CDN requests/mo, 250k API requests/mo, 100 GB assets, 100 GB bandwidth/mo | ✅ no | never | [official](https://www.sanity.io/pricing) |
| [Storyblok](https://www.storyblok.com/pricing) | Starter: 1 space, 1 seat included (max 2), 100,000 API requests/mo, 100 GB traffic/mo, 2 locales, 20,000 stories, 2,000 assets, 25,000 AI credits/month | ✅ no | never | [official](https://www.storyblok.com/pricing) |

## database

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Aiven](https://aiven.io/free-tier) | One free service per type: PostgreSQL (1 GB storage, 1 GB RAM), OpenSearch (20 GB storage, 4 GB RAM, up to 20 shards), Valkey (1 GB RAM) | ✅ no | never | [official](https://aiven.io/free-tier) |
| [Cloudflare D1](https://developers.cloudflare.com/d1/platform/pricing) | 5 million rows read/day, 100,000 rows written/day, 5 GB total storage, 10 databases, 500 MB max per database, 7-day point-in-time recovery | ✅ no | never | [official](https://developers.cloudflare.com/d1/platform/pricing) |
| [CockroachDB Cloud (Cockroach Continuum)](https://www.cockroachlabs.com/pricing.md) 🚫 no free tier | No permanent free tier for new organizations (since Sep 15, 2026): $400 in free trial credits for the first 30 days on Cockroach Continuum | ✅ no | 30-day trial ($400 credits) for new organizations | [official](https://www.cockroachlabs.com/pricing.md) |
| [Convex](https://www.convex.dev/pricing) | 1M function calls/month, 0.5 GB database storage, 1 GB database I/O/month, 20 GB-hours action compute/month, 1 GB file storage, 0.5 GB search storage; query/mutation compute free | ✅ no | monthly reset | [official](https://docs.convex.dev/production/state/limits) |
| [Firebase](https://firebase.google.com/pricing) | Spark (no-cost): Firestore Standard 1 GiB stored, 50K document reads/day, 20K writes/day, 20K deletes/day, 10 GiB egress/month; Auth no-cost up to 50K MAU; Hosting 10 GB storage, 360 MB/day transfer; Realtime Database 1 GB stored, 360 MB/day downloaded, 100 simultaneous connections | ✅ no | never | [official](https://firebase.google.com/pricing) |
| [MongoDB Atlas](https://www.mongodb.com/pricing) | Free cluster (M0): 512 MB storage, shared RAM and shared vCPU; max 100 read/write operations/sec and 500 concurrent connections per official free-cluster limits | ✅ no | never | [official](https://www.mongodb.com/pricing) |
| [Neon](https://neon.com/docs/introduction/plans) | 100 projects; 100 CU-hours compute per project/month (autoscaling up to 2 CU / 8 GB RAM); 1 GB Postgres storage per project, 20 GB account total; 5 GB public network transfer per project/month; 10 branches per project; auth up to 60k MAU per project; 5 GB object storage per project | ❔ | monthly reset | [official](https://neon.com/docs/introduction/plans) |
| [Pinecone](https://www.pinecone.io/pricing/) | Starter (free): up to 2 GB storage, 2M write units/month, 1M read units/month, 1 GB egress/month, up to 5 indexes, 100 namespaces/index, 1 project, up to 2 users; 5M embedding tokens/month per included model and 500 rerank requests/month | ✅ no | never | [official](https://www.pinecone.io/pricing/) |
| [Qdrant Cloud](https://qdrant.tech/pricing/) | Free Tier: single node with 0.5 vCPU, 1 GB RAM, 4 GB disk, plus free Cloud Inference on selected Qdrant-hosted models | ❔ | never | [official](https://qdrant.tech/pricing/) |
| [Redis Cloud](https://redis.io/docs/latest/operate/rc/subscriptions/view-essentials-subscription/essentials-plan-details/) | Free Essentials database: 30 MB, 30 concurrent connections, 100 ops/sec, 5 GB monthly bandwidth, single database | ✅ no | unknown | [official](https://redis.io/docs/latest/operate/rc/subscriptions/view-essentials-subscription/essentials-plan-details/) |
| [Supabase](https://supabase.com/pricing) | 2 active projects; 500 MB database per project (shared CPU, 500 MB RAM); 50,000 monthly active users; 5 GB egress + 5 GB cached egress; 1 GB file storage; unlimited API requests | ❔ | never | [official](https://supabase.com/llms-full.txt) |
| [TiDB Cloud Starter](https://docs.pingcap.com/tidbcloud/serverless-faqs.md) | Always-free quota for up to 5 Starter instances per organization; each instance: 5 GiB row storage + 5 GiB columnar storage + 50 million Request Units/month | ❔ | never | [official](https://docs.pingcap.com/tidbcloud/serverless-faqs.md) |
| [Turso](https://turso.tech/pricing) | 100 databases; 5 GB storage; 500 million rows read/month; 10 million rows written/month; 3 GB monthly syncs; 1-day point-in-time restore | ✅ no | never | [official](https://turso.tech/pricing?frequency=monthly) |
| [Upstash](https://upstash.com/pricing/redis) | Redis Free: 1 database; 250 MB data size; 500K commands/month; 10 GB monthly bandwidth; 10,000 max commands/sec | ✅ no | never | [official](https://upstash.com/pricing/redis) |

## design

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Figma](https://www.figma.com/pricing/) | Starter: unlimited drafts, 1 folder with 3 Design/Sites files, 3 FigJam files, 3 Slides files, 30-day version history, 500 AI credits/month (150/day) | ✅ no | never | [official](https://help.figma.com/hc/en-us/articles/13838684089751-Starter-plan-overview) |
| [Penpot Cloud](https://penpot.app/pricing) | Professional $0: up to 8 team members, unlimited viewers, 10 GB storage, 7 days version history/file recovery, all design/prototyping tools | ✅ no | never | [official](https://penpot.app/pricing) |

## docs

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Airtable](https://airtable.com/pricing) | Unlimited bases, 1,000 records/base, 1 GB attachments/base, up to 5 editors, 100 automation runs/workspace/month, 1,000 API calls/workspace/month, 500 AI credits/editor/month | ✅ no | never | [official](https://support.airtable.com/articles/2277136852-airtable-plans-overview) |
| [Baserow Cloud](https://baserow.io/pricing?version=hosted) | 3,000 rows/workspace, 2 GB storage/workspace, 2,000 usage credits/month, 2 snapshots/workspace | ✅ no | never | [official](https://baserow.io/pricing?version=hosted) |

## email

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Brevo](https://help.brevo.com/hc/en-us/articles/208589409-About-Brevo-s-pricing-plans) | 300 email sends/day; storage for up to 100,000 contacts; 1 marketing seat; marketing automation up to 2,000 contacts | ✅ no | never | [official](https://www.brevo.com/features/email-api/) |
| [Loops](https://loops.so/pricing) | Free plan: unlimited stored contacts, up to 4,000 total marketing + transactional emails to the first 1,000 subscribed contacts in any rolling 30-day window, every feature included, Loops branding on emails, up to 10 emails/second | ❔ | never | [official](https://loops.so/pricing) |
| [Mailchimp](https://mailchimp.com/pricing/marketing/) | 250 contacts, max 500 email sends/month or 250/day | ❔ | monthly reset | [official](https://mailchimp.com/pricing/marketing/) |
| [MailerLite](https://www.mailerlite.com/pricing) | 250 subscribers, 2,500 monthly emails, 2 user seats | ✅ no | never | [official](https://www.mailerlite.com/pricing.md) |
| [Mailgun](https://www.mailgun.com/pricing/) | Free plan: 100 emails/day, 1 custom sending domain, 1 inbound route, 1 user, 1 API key and 1 day of log/event retention; hard daily cap with no overage option | ✅ no | never | [official](https://www.mailgun.com/pricing/) |
| [Resend](https://resend.com/pricing) | 3,000 emails/month, max 100 emails/day; 3 domains; 3 inboxes; 30-day data retention; marketing free up to 1,000 contacts | ❔ | monthly reset | [official](https://resend.com/pricing) |

## embeddings

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Chroma Cloud](https://www.trychroma.com/cloud-wind-down) 🚫 no free tier | No free tier — Chroma Cloud winding down: writes disabled 2026-12-07, reads end 2026-12-22 | ❔ | 2026-12-22 (service end) | [official](https://www.trychroma.com/cloud-wind-down) |
| [Jina AI](https://jina.ai/reader) | 10M free tokens with each new API key (non-commercial use); Reader 20 req/min without a key, 500 req/min with free key; Search 100 req/min; Embeddings/Reranker free key 100 req/min and 100K tokens/min | ✅ no | unknown | [official](https://jina.ai/reader) |
| [Mixedbread](https://www.mixedbread.com/pricing) | Starter free plan with $5 one-time credits, 3 workspace users, 3 stores | ✅ no | unknown | [official](https://www.mixedbread.com/pricing) |
| [Nomic Atlas](https://atlas.nomic.ai/pricing) | Starter free plan: one public dataset, file uploads, limited assistant queries; private datasets and retrieval/query API are paid features | ❔ | never | [official](https://docs.nomic.ai/api/getting-started/rate-limits) |
| [Voyage AI](https://docs.voyageai.com/docs/pricing) 🚫 no free tier | First 200M tokens free per account on voyage-4-large, voyage-4, voyage-4-lite, voyage-context-4, voyage-code-4, rerank-3 and rerank-3-lite; 50M free on voyage-finance-2 and voyage-law-2; multimodal: 200M text tokens + 150B pixels free | ❔ | one-time allowance; does not replenish | [official](https://docs.voyageai.com/docs/pricing) |
| [Weaviate Cloud](https://weaviate.io/pricing) | Free Forever $0: 1 database, 100,000 objects, 1GB memory, 10GB disk, embeddings up to 2,000 requests/day, Query Agent 1,000 requests/month | ✅ no | Never (suspended after 7 days inactivity, data preserved) | [official](https://weaviate.io/pricing) |
| [Zilliz Cloud](https://zilliz.com/pricing) | Free $0: 5GB storage, 2.5M vCUs/month, up to 5 collections | ✅ no | Never (monthly vCU allowance) | [official](https://zilliz.com/pricing) |

## error-tracking

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Bugsnag](https://www.bugsnag.com/pricing/) | 1 user, 7,500 events/month, 1M spans/month, 7-day data retention, 50+ platforms | ❔ | unknown | [official](https://www.bugsnag.com/pricing/) |
| [Honeybadger](https://www.honeybadger.io/plans/) | Developer: 1 user, unlimited projects, 5,000 errors/month, 50 MB/day performance & logging, 1 uptime monitor, 1 status page, 15-day error retention | ✅ no | never | [official](https://www.honeybadger.io/plans/) |
| [Rollbar](https://www.rollbar.com/pricing) | Permanent Free: 5,000 occurrences/month, 1,000 session replays/month, 30-day retention, unlimited users and projects | ✅ no | never | [official](https://www.rollbar.com/pricing) |

## feature-flags

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [ConfigCat](https://configcat.com/blog/top-launchdarkly-alternatives/) | Forever Free: 10 feature flags, 2 environments, 2 products, 5M config JSON downloads/month, 20 GB traffic/month, unlimited seats, 99% uptime SLA | ❔ | never | [official](https://configcat.com/pricing/) |
| [Flagsmith](https://www.flagsmith.com/pricing) | 50,000 API requests/mo, 1 team member, 1 project, unlimited feature flags, environments, identities and segments | ✅ no | never | [official](https://www.flagsmith.com/pricing) |
| [GrowthBook](https://www.growthbook.io/pricing) | Cloud Starter: up to 3 users, 1 project, unlimited feature flags, experiments and traffic, 1M managed-warehouse events/mo, 1M CDN requests/mo, 5 GB CDN bandwidth/mo | ✅ no | never | [official](https://www.growthbook.io/pricing) |

## forms

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Fillout](https://www.fillout.com/pricing) | Free forever: unlimited forms, unlimited seats and 1,000 responses/month, with conditional logic, calculations, Stripe payments, scheduling forms, PDF generation, workflows and REST API; Fillout badge on forms, no CAPTCHA | ❔ | never | [official](https://www.fillout.com/pricing) |
| [Formspree](https://formspree.io/plans) | 50 submissions/mo, unlimited forms/projects, 30-day submission archive, 2 linked emails, no file uploads | ❔ | never | [official](https://formspree.io/plans) |
| [Web3Forms](https://web3forms.com/pricing) | 250 submissions/mo, unlimited forms and domains, 1 email recipient, 30-day submission history, hCaptcha and spam protection, custom redirect | ✅ no | never | [official](https://web3forms.com/pricing) |

## hosting

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [alwaysdata](https://www.alwaysdata.com/en/offers/) | 1 GB SSD, 256 MB RAM, 1/4 CPU, 3 days of backups, alwaysdata.net site address, email on own domain | ❔ | never | [official](https://www.alwaysdata.com/en/offers/) |
| [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits) | 500 builds/month, 1 concurrent build, 20-minute build timeout, 20,000 files/site, 25 MiB max file size, 100 projects/account; static requests and bandwidth unlimited; Pages Functions share Workers Free quota of 100,000 requests/day | ✅ no | monthly reset | [official](https://developers.cloudflare.com/pages/platform/limits) |
| [Cloudflare Workers](https://developers.cloudflare.com/workers/platform/pricing) | 100,000 requests/day, 10 ms CPU time per invocation, 128 MB memory, 50 subrequests/request, up to 100 Workers; static asset requests free and unlimited; Vectorize free: 30M queried vector dimensions/month, 5M stored, 100 indexes | ❔ | daily reset | [official](https://developers.cloudflare.com/workers/platform/pricing) |
| [Deno Deploy](https://deno.com/deploy/pricing) | 1M requests/month, 20 GiB egress/month, 10 Active CPU-hours/month, 150 GiB-hours memory time/month, 10 apps, 5 custom domains, 1 GiB KV storage with 1M read units and 500K write units/month | ✅ no | Service shutdown announced for around April 2027 | [official](https://deno.com/deploy/pricing) |
| [Fly.io](https://docs.fly.io/about/pricing) | $5 of usage/month with a card on file, up to 3 Machines and 3 Sprites, volumes up to 5 GB each, 1 member, 1 Managed Postgres cluster on the $4 Developer Postgres plan (counts toward the $5); without a card, one-time $1 credit | ⚠️ yes | No-card $1 credit expires after 7 days; the $5/month Free plan itself does not expire | [official](https://docs.fly.io/about/free-plan) |
| [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) | Free for public repositories on GitHub Free; published site up to 1 GB, soft bandwidth limit 100 GB/month, soft limit 10 builds/hour, 1 user/organization site per account | ❔ | unknown | [official](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) |
| [Koyeb](https://www.koyeb.com/docs/faqs/pricing) 🚫 no free tier | No free plan for new users: new sign-ups must subscribe to Pro ($29/month, $10 compute included) or above; each organization still gets one free web service (512 MB RAM, 0.1 vCPU, 2 GB SSD, Frankfurt or Washington D.C.) and one free PostgreSQL database (5 hours active time, 1 GB storage) inside its account | ⚠️ yes | unknown | [official](https://www.koyeb.com/docs/faqs/pricing) |
| [Modal](https://modal.com/pricing) | Starter $0/month plus compute: $30/month free compute credits, 3 workspace seats, 250 containers, 10 GPU concurrency, 1 TiB/month free egress | ⚠️ yes | never | [official](https://modal.com/pricing) |
| [Netlify](https://docs.netlify.com/manage/billing/billing-for-credit-based-plans/how-credits-work/) | 300 credits/month hard limit; production deploy 15 credits, bandwidth 20 credits/GB, compute 10 credits/GB-hour, web requests 2 credits/10,000, preview/branch deploys free, 1 concurrent build | ✅ no | monthly reset | [official](https://docs.netlify.com/manage/billing/billing-for-credit-based-plans/how-credits-work/) |
| [Northflank](https://northflank.com/pricing) | Sandbox: up to $20/month of Northflank Cloud resources across 2 services, 2 jobs and 1 database; 1 BYOC cluster up to 12 vCPU/48 GB; always on; valid payment method required | ⚠️ yes | never | [official](https://northflank.com/pricing) |
| [Oracle Cloud Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) | Ampere A1 Arm: 1,500 OCPU-hours + 9,000 GB-hours/month (equivalent to 2 OCPUs/12 GB RAM, 1-2 VMs); up to 2 AMD micro VMs (1/8 OCPU, 1 GB RAM each); 200 GB block volume storage total; plus Always Free databases, object storage and load balancer allowances | ⚠️ yes | never | [official](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) |
| [Railway](https://railway.com/pricing) | $5 of resource usage/month, 1 project with up to 3 services, up to 1 vCPU/0.5 GB RAM per service, 0.5 GB volume, 1 bucket (10 GB), one-click Postgres/Redis/MySQL/MongoDB, free static websites with unmetered static bandwidth | ✅ no | never | [official](https://docs.railway.com/pricing/free-plan) |
| [Render](https://render.com/pricing) | Hobby workspace $0: 5 GB outbound bandwidth/month, 500 build pipeline minutes/month, up to 25 services; 750 free instance hours/workspace/month; free web service 512 MB RAM/0.1 CPU; free Postgres 1 GB; free Key Value 25 MB; free static sites | ✅ no | Free Postgres expires 30 days after creation, with a 14-day grace period to upgrade before deletion | [official](https://render.com/articles/how-much-does-cloud-application-hosting-cost-for-small-businesses) |
| [Replit](https://replit.com/discover/lp) | Starter $0: free daily Agent usage, built-in database, publish 1 live project | ✅ no | never | [official](https://replit.com/discover/lp) |
| [Vercel](https://vercel.com/pricing) | 100 GB Fast Data Transfer/month, 1M CDN requests/month, 10 GB Fast Origin Transfer/month, 1M function invocations/month, 4 Active CPU-hours/month, 360 GB-hours provisioned memory/month, 200 projects, 100 deployments/day | ❔ | never | [official](https://vercel.com/pricing) |

## image

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Black Forest Labs FLUX API](https://bfl.ai) 🚫 no free tier | No free tier. Pay as you go only, no subscriptions; e.g. FLUX 3 Image Klein from $0.008/image. | ❔ | unknown | [official](https://bfl.ai/pricing) |
| [Civitai](https://civitai.com/pricing) | Free account: upload, download, generate and earn Buzz for free; new accounts get 100 Blue Buzz during onboarding, plus daily Blue Buzz rewards | ❔ | unknown | [official](https://education.civitai.com/civitais-guide-to-membership-tiers/) |
| [Cloudinary](https://cloudinary.com/pricing) | 25 monthly credits, 3 users / 1 account; 1 credit = 1,000 transformations OR 1 GB managed storage OR 1 GB image bandwidth | ✅ no | never | [official](https://cloudinary.com/pricing) |
| [fal.ai](https://fal.ai) 🚫 no free tier | Trial only: new fal Agent signups get 3 free images/day and 3 free H3 Max videos/day for the first 7 days, no subscription needed. No standing free tier for the API (pay-as-you-go credits). | ❔ | 7 days after signup (daily generations during first 7 days) | [official](https://fal.ai/learn/tools/how-to-use-seedance-for-free) |
| [getimg.ai](https://getimg.ai/pricing) 🚫 no free tier | No free tier: getimg states it has no free plan or free monthly credits | ✅ no | unknown | [official](https://getimg.ai/pricing) |
| [Ideogram](https://ideogram.ai) 🚫 no free tier | No free tier for new accounts: new accounts without a creator badge start with zero free credits (browsing only). | ❔ | unknown | [official](https://docs.ideogram.ai/plans-and-billing/available-plans) |
| [ImageKit](https://imagekit.io/plans/) | Forever Free: 20 GB bandwidth/month, 3 GB DAM storage (fixed), 2 users, 500 video processing units/month, 650 extension units/month, 500 purge requests/month | ❔ | never | [official](https://imagekit.io/plans/) |
| [ImagineArt](https://docs.imagine.art/account/subscription-plans) | Free plan: 1 credit/day refreshed daily (credit unit rescaled Dec 2026: 1 new credit = 100 old credits), select/in-house image models only, no video | ✅ no | unknown | [official](https://docs.imagine.art/account/subscription-plans) |
| [Krea AI](https://www.krea.ai/pricing?plan=creator_pro&period=monthly) | Free plan: 100 compute units/day, Krea 3 and real-time models, limited image upscaling | ✅ no | unknown | [official](https://www.krea.ai/pricing?plan=creator_pro&period=monthly) |
| [Leonardo.Ai](https://leonardo.ai/pricing) | 150 fast tokens/day, reset daily with no rollover, Auto model only, public creations | ❔ | Daily token reset; unused tokens do not roll over | [official](https://leonardo.ai/pricing) |
| [Magnific (formerly Freepik)](https://www.magnific.com/pricing) | Free plan: up to 20 AI image generations/day with the in-house model, 10 stock downloads/day | ❔ | unknown | [official](https://www.magnific.com/pricing) |
| [Midjourney](https://www.midjourney.com) 🚫 no free tier | No free tier. No free trial on midjourney.com or Discord. | ⚠️ yes | unknown | [official](https://docs.midjourney.com/hc/en-us/articles/27870399340173-Free-Trials) |
| [OpenArt](https://openart.ai/suite/pricing?interval=month) 🚫 no free tier | No free tier: new accounts get 40 one-time trial credits, watermarked output | ✅ no | unknown | [official](https://openart.ai/suite/pricing?interval=month) |
| [PixAI](https://docs.pixai.art/docs/pricing/membership) | Free plan: 10,000 credits/day on daily claim, up to 3 LoRAs per generation, community models | ✅ no | unknown | [official](https://docs.pixai.art/docs/pricing/membership) |
| [Playground AI](https://playground.com/pricing) | Free plan: up to 5 Playground v3 images every 3 hours, 6 credits/month for other models, 2 downloads/day, commercial license included | ❔ | unknown | [official](https://playground.com/blog/best-ai-design-tools-print-on-demand) |
| [Recraft](https://recraft.ai/pricing) | Limited free credits resetting daily, 3 generations per style/day, 3 image uploads/day, up to 2 images per generation, Recraft models only | ✅ no | never | [official](https://recraft.ai/pricing) |
| [Replicate](https://replicate.com/pricing) 🚫 no free tier | No published recurring free tier or free-credit amount; select models can be run free for a limited time before billing setup is required | ✅ no | One-time limited free runs; no monthly reset published | [official](https://replicate.com/pricing) |
| [Runware](https://runware.ai) 🚫 no free tier | $2 in free credits for new users who sign up with a business email; otherwise pay-as-you-go per generation. | ✅ no | unknown | [official](https://runware.ai/pricing) |
| [SeaArt AI](https://www.seaart.ai/mall) | Free plan: 130 Stamina/day for image/video generation, refreshed daily | ✅ no | unknown | [official](https://www.seaart.ai/) |
| [Segmind](https://www.segmind.com) 🚫 no free tier | No free tier. Cheapest entry: pay-as-you-go credit top-ups from $10; subscriptions from Pro $39/month. | ✅ no | unknown | [official](https://www.segmind.com/pricing) |
| [starryai](https://starryai.com/en/stable-diffusion) | Free plan: up to 5 free artworks/day, no watermarks; new accounts topped up with 5 credits (25 images) | ✅ no | unknown | [official](https://starryai.com/en/stable-diffusion) |
| [Tensor.Art](https://tensor.art/purchase/vip) | Free (Standard): daily credits topped up to 50/day, max 1536x1024, 25 sampling steps, 3 concurrent tasks | ❔ | unknown | [official](https://tensor.art/purchase/vip) |

## llm-api

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [AI/ML API (AIMLAPI)](https://aimlapi.com/) 🚫 no free tier | No free plan (official help centre: 'we don't offer a free plan'; sandbox mode is free but simulated) | ❔ | Unused Service Credits expire after 12 consecutive months without Qualifying Use (consumption or buying new credits) | [official](https://help.aimlapi.com/article/22-managing-your-subscription) |
| [AI21](https://docs.ai21.com/docs/usage-cost) 🚫 no free tier | $10 free trial credit for new accounts, valid 3 months, usable for APIs, SDK and playground | ✅ no | $10 credit, three months (official docs) | [official](https://docs.ai21.com/docs/usage-cost) |
| [Alibaba Qwen / DashScope (Model Studio)](https://www.alibabacloud.com/help/en/model-studio/model-pricing) | 1 million free tokens per eligible model, Singapore region only | ❔ | free quota valid 90 days from activation | [official](https://www.alibabacloud.com/help/en/model-studio/model-pricing) |
| [Amazon Bedrock](https://aws.amazon.com/bedrock/pricing) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://aws.amazon.com/bedrock/pricing) |
| [Anthropic API](https://platform.claude.com/docs/en/about-claude/pricing) 🚫 no free tier | No free tier | ⚠️ yes | unknown | [official](https://platform.claude.com/docs/en/about-claude/pricing) |
| [Azure OpenAI Service](https://azure.microsoft.com/pricing/details/azure-openai/) 🚫 no free tier | No free tier | ⚠️ yes | unknown | [official](https://azure.microsoft.com/pricing/details/azure-openai/) |
| [Baichuan AI API](https://platform.baichuan-ai.com/prices) 🚫 no free tier | No ongoing free tier; new accounts get CNY 80 gift credit valid 3 months | ❔ | CNY 80 gift credit, 3 months from registration | [official](https://platform.baichuan-ai.com/prices) |
| [Baidu Qianfan (ERNIE API)](https://cloud.baidu.com/doc/qianfan/s/wmh4sv6ya) 🚫 no free tier | No ongoing free tier; new users get a CNY 20 voucher after real-name verification, valid 1 month | ❔ | CNY 20 new-user voucher, 1 month | [official](https://cloud.baidu.com/doc/qianfan/s/wmh4sv6ya) |
| [Cerebras Inference](https://www.cerebras.ai/pricing) 🚫 no free tier | No permanent free tier. One-time $5 Free Trial credit after adding a verified payment method, expires 30 days after grant; trial limits: gpt-oss-120b 5 RPM, 30K uncached TPM, 90K total TPM, 1M tokens/hour and 1M tokens/day; inkling-2-small 15 RPM, 30K uncached TPM, 150K total TPM, 1M tokens/hour and 1M tokens/day; qwen-3.8-27b 300 RPM, 150K uncached TPM, 750K total TPM, no hourly/daily token caps | ⚠️ yes | 30 days after credit is granted/activated | [official](https://inference-docs.cerebras.ai/support/rate-limits) |
| [Chutes](https://chutes.ai/pricing/) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://chutes.ai/pricing/) |
| [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai) | 10,000 Neurons per day at no charge on Workers Free and Workers Paid plans | ❔ | daily reset | [official](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| [Cohere](https://docs.cohere.com/docs/rate-limits) 🚫 no free tier | Free trial key: 1,000 API calls/month; Chat 20 req/min per model, Rerank 10 req/min, Embed 2,000 text inputs/min | ❔ | trial key: 1,000 API calls/month with monthly reset; not for production or commercial use | [official](https://docs.cohere.com/docs/rate-limits) |
| [DeepInfra](https://deepinfra.com/pricing) 🚫 no free tier | No free tier; add a card or pre-pay to start | ⚠️ yes | unknown | [official](https://deepinfra.com/pricing) |
| [DeepSeek API](https://api-docs.deepseek.com/quick_start/pricing/) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://api-docs.deepseek.com/quick_start/pricing/) |
| [Eden AI](https://www.edenai.co/) 🚫 no free tier | No free tier for real calls (free sandbox keys return simulated responses only) | ✅ no | unknown | [official](https://www.edenai.co/) |
| [Featherless AI](https://featherless.ai/pricing) 🚫 no free tier | No free tier on the official pricing page | ⚠️ yes | unknown | [official](https://featherless.ai/pricing) |
| [Fireworks AI](https://docs.fireworks.ai/faq-new/billing-pricing/what-happens-when-i-finish-my-1-dollar-credit) 🚫 no free tier | No advertised standing free tier; official billing FAQ implies a $1 starter credit, after which accounts without a payment method are suspended. Accounts with no payment method or no credits are capped at 10 RPM | ✅ no | unknown | [official](https://docs.fireworks.ai/faq-new/billing-pricing/what-happens-when-i-finish-my-1-dollar-credit) |
| [GitHub Models](https://docs.github.com/en/github-models) 🚫 no free tier | None: fully retired as of 2026-07-30; playground, model catalog, inference API and BYOK are no longer available | ❔ | Retired 2026-07-30 | [official](https://docs.github.com/en/github-models) |
| [GMI Cloud](https://www.gmicloud.ai/en/blog/best-gpu-cloud-free-trials-for-llm-inference-in-2026) | Free inference on select open-source models, account required (quota unpublished) | ✅ no | unknown | [official](https://www.gmicloud.ai/en/blog/best-gpu-cloud-free-trials-for-llm-inference-in-2026) |
| [Google AI Studio / Gemini API](https://ai.google.dev/gemini-api/docs/pricing) | Free input/output tokens on limited models (e.g. Gemini 4 Hydrogen, Gemini 3.8 Flash, Flash-Lite models); per-project RPM/TPM/RPD limits are shown in AI Studio, not published as one public table | ✅ no | never | [official](https://ai.google.dev/gemini-api/docs/pricing) |
| [Groq](https://console.groq.com/docs/rate-limits) | Main chat models (gpt-oss-120b, gpt-oss-20b, qwen3.8-27b): 10 requests/min, 100 requests/day, 8K tokens/min, 200K tokens/day per organization; Whisper: 10 req/min, 100 req/day, 1,800 audio sec/hour, 7,200/day | ✅ no | unknown | [official](https://console.groq.com/docs/rate-limits) |
| [Hugging Face Inference Providers](https://huggingface.co/docs/inference-providers/pricing) 🚫 no free tier | No free inference credits for free accounts: monthly credits = None, purchase required. PRO ($9/month) includes $2.00/month compute credits | ⚠️ yes | unknown | [official](https://huggingface.co/docs/inference-providers/pricing) |
| [Hyperbolic](https://www.hyperbolic.ai/docs/faq/account-billing) 🚫 no free tier | No free tier; $1 credit for phone verification, spendable only once balance reaches $5 | ⚠️ yes | unknown | [official](https://www.hyperbolic.ai/docs/faq/account-billing) |
| [IBM watsonx.ai](https://www.ibm.com/products/watsonx-ai/pricing) | Free Toolbox / Lite plan: up to 300,000 foundation-model tokens per month, 20 Compute Usage Hours per month, 100 text-extraction documents per month | ❔ | unknown | [official](https://www.ibm.com/products/watsonx-ai/pricing) |
| [iFlytek Spark API (Xinghuo / Xingchen MaaS)](https://xinghuo.xfyun.cn/sparkapi) | Free small models on the official price list: Spark-X2.5-1.7B listed free, Spark-X2.6-4B free for a limited time; MaaS homepage also advertises a 1B-token free quota claim for Spark-X2.6 | ❔ | unknown | [official](https://www.xfyun.cn/doc/spark/Web.html) |
| [Inception Labs Mercury](https://docs.inceptionlabs.ai/get-started) 🚫 no free tier | No free tier — Mercury API wound down after 2026-12-28 (was 100M free tokens per new account) | ✅ no | ended 2026-12-28 | [official](https://docs.inceptionlabs.ai/get-started) |
| [Infomaniak AI Services](https://www.infomaniak.com/en/hosting/ai-services/prices) 🚫 no free tier | No free LLM tier on the official price list (only the All-MiniLM-L12-v2 embedding model is listed free) | ⚠️ yes | unknown | [official](https://www.infomaniak.com/en/hosting/ai-services/prices) |
| [MiniMax API](https://platform.minimax.io/docs/pricing/overview) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://platform.minimax.io/docs/pricing/overview) |
| [Mistral La Plateforme / Studio](https://mistral.ai/pricing/) 🚫 no free tier | No free API usage: Free mode monthly allowance for Vibe/Studio only; API requests fail HTTP 402 until prepaid credits or Pro/Max/Team plan (Max = 5x Pro usage in Vibe and API; Pro/Max Vibe has weekly limit) | ⚠️ yes | unknown | [official](https://docs.mistral.ai/admin/billing-usage/usage-limits) |
| [Moonshot Kimi API](https://platform.kimi.ai/docs/pricing/limits) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://platform.kimi.ai/docs/pricing/limits) |
| [Nebius AI Studio (Token Factory)](https://dev.nebius.com/builders) | Free Builder Program membership with $25 Token Factory credit (plus $25 AI Cloud and partner credits) | ✅ no | $25 credit, 90 days from issuance | [official](https://nebius.com/builders-terms-and-conditions) |
| [Novita AI](https://blogs.novita.ai/qwen-3-now-available-on-novita-ai-claim-your-10-free-credits/) | Rotating set of open-weight models priced at $0 per token; referral program gives $10 LLM API credit to both sides | ❔ | unknown | [official](https://blogs.novita.ai/qwen-3-now-available-on-novita-ai-claim-your-10-free-credits/) |
| [NVIDIA NIM / build.nvidia.com](https://build.nvidia.com/ibm) | All models free to prototype with; free tier up to 40 requests/min for most models, no per-token billing; personal limit shown in dashboard | ✅ no | unknown | [official](https://build.nvidia.com/ibm) |
| [OpenAI API](https://platform.openai.com/pricing) 🚫 no free tier | No free tier | ⚠️ yes | unknown | [official](https://developers.openai.com/api/docs/pricing) |
| [OpenRouter (free models)](https://openrouter.ai/collections/free-models) | :free models: 20 requests/min and 50 requests/day (failed attempts count toward daily cap); 1,000 requests/day after buying $10 of credits in total (higher cap starts at $9 to absorb top-up fees) | ✅ no | daily reset | [official](https://openrouter.ai/collections/free-models) |
| [Opper AI](https://opper.ai/pricing) | Free models work in the playground and API with no credit card (e.g. gemini/gemma-4-31b named as a free model in official docs) | ✅ no | unknown | [official](https://opper.ai/pricing) |
| [OVHcloud AI Endpoints](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/) | Free models in the catalogue (Olala-v1.0-mini-7A1B, Olala-v1.0-summarise, Olala-v1.0-translate, stable-diffusion-xl-base-v10, NVIDIA Riva TTS voices); catalogue/playground usable with no sign-up | ✅ no | unknown | [official](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/) |
| [Perplexity API / Sonar](https://docs.perplexity.ai/docs/getting-started/projects) 🚫 no free tier | Some new accounts receive a one-time sign-up credit (amount unpublished) | ⚠️ yes | sign-up credit, 60 days | [official](https://docs.perplexity.ai/docs/getting-started/projects) |
| [Requesty](https://www.requesty.ai/pricing) | Free plan: 200 requests/day on free models, no card | ✅ no | unknown | [official](https://www.requesty.ai/pricing) |
| [SambaNova Cloud (SambaCloud)](https://cloud.sambanova.ai/plans/pricing) | Free tier (no payment method linked): 20 requests/min, 20 requests/day and 200,000 tokens/day per model | ✅ no | daily reset | [official](https://docs.sambanova.ai/docs/en/models/rate-limits.md) |
| [Scaleway Generative APIs](https://www.scaleway.com/en/pricing/model-as-a-service/) 🚫 no free tier | Free tier on the first 1,000,000 tokens (one-off), then charged from token 1,000,001 | ⚠️ yes | unknown | [official](https://github.com/scaleway/docs-content/blob/HEAD/pages/generative-apis/faq.mdx) |
| [SiliconFlow](https://www.siliconflow.com/pricing) | $1 in free credits to start | ❔ | unknown | [official](https://www.siliconflow.com/pricing) |
| [StepFun](https://platform.stepfun.ai/docs/en/guides/pricing/details) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://platform.stepfun.ai/docs/en/guides/pricing/details) |
| [Tencent Cloud TokenHub (Hunyuan)](https://console.cloud.tencent.com/tokenhub/models) 🚫 no free tier | New-user package: 1M free tokens per language model, claimable until 2026-12-31, valid 1 year from claim | ❔ | Free package claimable until 2026-12-31; tokens valid 1 year | [official](https://cloud.tencent.com/document/product/1729/97731) |
| [Together AI](https://docs.together.ai/docs/administration/billing) 🚫 no free tier | No free trial or standing free tier. First credit purchase minimum $15 per organization before API key creation; prepaid credits do not expire | ⚠️ yes | unknown | [official](https://docs.together.ai/docs/administration/billing) |
| [Upstage Solar API](https://console.upstage.ai/docs/models/solar-pro-4) 🚫 no free tier | No free API tier; free Playground chat with Solar Pro 4, no API key needed | ❔ | unknown | [official](https://console.upstage.ai/docs/models/solar-pro-4) |
| [Vercel AI Gateway](https://vercel.com/docs/ai-gateway/pricing) | $5/month in free credits for free-tier-eligible models (subset of catalogue, rate-limited); monthly free credit stops once credits are purchased | ⚠️ yes | monthly reset | [official](https://vercel.com/docs/ai-gateway/pricing) |
| [Volcano Engine Ark (Doubao API)](https://www.volcengine.com/docs/82379/1544106) 🚫 no free tier | 500,000 free inference tokens per base model (one-off, opt-in free-tokens mode) | ❔ | unknown | [official](https://www.volcengine.com/docs/82379/1544106) |
| [xAI Grok API](https://docs.grok.com/developers/pricing) 🚫 no free tier | No free tier | ❔ | unknown | [official](https://docs.grok.com/developers/pricing) |
| [Zhipu GLM / Z.ai](https://docs.z.ai/guides/overview/pricing) | GLM-4.7-Flash, GLM-4.5-Flash and GLM-4.6V-Flash (vision) listed Free for input, cached input and output | ❔ | never | [official](https://docs.z.ai/guides/overview/pricing) |

## maps

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Geoapify](https://www.geoapify.com/pricing/) | Free plan: 3,000 credits/day shared across APIs (e.g. 3,000 geocoding requests or ~12,000 map tiles/day), 5 requests/second | ✅ no | never | [official](https://www.geoapify.com/free-maps-api/) |
| [LocationIQ](https://www.locationiq.com/pricing) | Free plan: 5,000 requests/day, 2 requests/second, geocoding/routing APIs and street/static maps | ❔ | never | [official](https://www.locationiq.com/pricing) |
| [Mapbox](https://www.mapbox.com/pricing) | Per-product monthly free allowances, e.g. 50,000 GL JS map loads, 25,000 mobile Maps MAU, 100,000 temporary geocoding requests, 100,000 Directions requests, 50,000 Static Images requests | ⚠️ yes | never | [official](https://www.mapbox.com/pricing) |
| [MapTiler](https://www.maptiler.com/cloud/pricing/) | 5,000 sessions/mo, 1,000 search sessions/mo, 2,000 3D sessions/mo, 100,000 API requests/mo, 5 GB storage (1 file), 5 custom styles, 1 API key | ✅ no | never | [official](https://www.maptiler.com/cloud/pricing/) |
| [OpenCage Geocoding API](https://opencagedata.com/pricing) 🚫 no free tier | No free tier for ongoing/production use; free trial for testing: 2,500 requests/day, 1 request/second | ✅ no | unknown | [official](https://opencagedata.com/pricing) |
| [openrouteservice](https://account.heigit.org/info/plans) | Standard (free for everyone): Directions 2,000/day (40/min), Geocoding 3,000/day (100/min), Matrix 500/day, Isochrones 500/day, Optimization 500/day, POIs 500/day, Elevation/Snap 2,000/day each, Export 100/day | ❔ | never | [official](https://account.heigit.org/info/plans) |

## monitoring

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Sentry](https://sentry.io/pricing/) | Developer (Free): 1 user; 5,000 errors; 5M spans; 50 session replays; 5 GB logs; 1 GB attachments; 1 uptime monitor; 1 cron monitor; 10 custom dashboards; unlimited projects; 5 GB Application Metrics | ❔ | monthly reset | [official](https://sentry.io/pricing/) |

## music-audio

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Boomy](https://boomy.com/pricing) | Free: create/edit songs with basic tools, 25 song saves, no downloads, no commercial use | ❔ | never | [official](https://boomy.com/pricing) |
| [Loudly](https://loudly.com/music/pricing) | Free: limited track creations, 0.5-minute previews, 1 download/day basic-quality MP3, limited stem splitter minutes, non-commercial basic licence for 1 social channel | ✅ no | never | [official](https://loudly.com/) |
| [Stable Audio](https://stableaudio.com/pricing) | Free: 50 credits/month (about 12 full-mix or 8 multi-track generations), commercial license, unlimited downloads, web app and DAW plugin | ❔ | Credits reset monthly (free plan renews on the 1st); no rollover | [official](https://stability.ai/explainers/make-music-online-with-ai-stable-audio-in-browser) |
| [Suno](https://suno.com) | Free plan: 50 song credits per day (about 10 songs), renewed daily, access to free models only, no monthly downloads, non-commercial use only. | ❔ | Daily credits do not carry over | [official](https://suno.com/pricing) |
| [Udio](https://www.udio.com) | Free plan: 10 credits per day and 100 credits per month (no rollovers), up to 4 songs at once, max 3 full-length (2:10) songs per day. | ✅ no | Credits do not roll over | [official](https://help.udio.com/en/articles/10739134-credits-and-credit-limits) |

## observability

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Axiom](https://axiom.co/pricing) | Personal: 500 GB/month data loading, 10 GB-hours/month query compute, 25 GB storage, 30-day retention, 1 user, 3 datasets, 3 monitors | ✅ no | never | [official](https://axiom.co/pricing) |
| [Grafana Cloud](https://grafana.com/pricing) | 10k metrics series, 50 GB logs, 50 GB traces, 50 GB profiles, 50k frontend sessions, 500 k6 virtual-user-hours/month, 3 users, 14-day retention | ✅ no | never | [official](https://grafana.com/grafana/deployment-options/) |
| [Honeycomb](https://www.honeycomb.io/pricing) | Free forever: up to 20M events/month and 100M metrics data points/month, distributed tracing, BubbleUp, OpenTelemetry support, 2 triggers | ❔ | never | [official](https://www.honeycomb.io/pricing) |
| [Langfuse Cloud](https://langfuse.com/pricing) | Hobby: 50k units/month, 30 days data access, 2 users, all platform features with limits, 1,000 ingestion requests/min | ✅ no | never | [official](https://langfuse.com/pricing) |
| [New Relic](https://newrelic.com/pricing) | Free tier per month: 100 GB data ingest, 1 full platform user, unlimited basic users, 500 synthetic checks, at least 8 days default retention | ✅ no | never | [official](https://newrelic.com/pricing/free-tier) |
| [Weights & Biases](https://wandb.ai/site/pricing) | Free: up to 5 model seats, 5 GB storage/month, 1 GB Weave data ingestion/month, experiment tracking, registry, tracing and evals | ❔ | never | [official](https://wandb.ai/site/privately-hosted-pricing/) |

## ocr

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [LlamaParse (LlamaIndex)](https://www.llamaindex.ai/pricing) | Pay-as-you-go $0/month with 10,000 free credits every month (1-25 credits per page by parse tier) | ❔ | never | [official](https://www.llamaindex.ai/pricing) |
| [Mathpix OCR API](https://mathpix.com/pricing/all) 🚫 no free tier | No free tier or free trial for the OCR API; $19.99 one-time setup fee includes $29 testing credit | ⚠️ yes | unknown | [official](https://mathpix.com/docs/convert/billing) |
| [Mindee](https://www.mindee.com/pricing) 🚫 no free tier | No permanent free plan; 14-day free trial with 200 credits, documents up to 10 pages | ✅ no | trial 14 days | [official](https://www.mindee.com/lps/document-ai) |
| [OCR.Space](https://ocr.space/ocrapi) | Free API: 25,000 requests/month (Engines 1/2) plus 1,000 Engine 3 conversions/month, 1 MB file limit, 3 PDF pages, 500 requests/day per IP | ❔ | never | [official](https://ocr.space/ocrapi) |

## other-dev

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Appwrite Cloud](https://appwrite.io/pricing) | 2 projects (shared resources), 5 GB bandwidth/month, 2 GB storage, 750K function executions/month, 75K monthly active users, 1 database/1 bucket/2 functions per project, 500K database reads + 250K writes/month, unlimited sites | ❔ | monthly reset | [official](https://appwrite.io/pricing) |
| [Helicone](https://helicone.ai/pricing) | Hobby free: 10,000 requests/month, 1GB storage, 1 seat, 7-day retention | ✅ no | Monthly request allowance | [official](https://helicone.ai/pricing) |
| [HubSpot CRM (Free Tools)](https://www.hubspot.com/pricing/crm) | Free tools for up to 2 users and 1,000 contacts (1,000 records across other standard object types), no time limit; includes live chat, meeting scheduling (1 personal link), 2,000 marketing email sends/month and 10 reporting dashboards, with HubSpot branding | ❔ | never | [official](https://www.hubspot.com/products/crm) |
| [LangSmith](https://www.langchain.com/pricing) | Developer $0/seat: 1 seat, up to 5,000 base traces/month included | ✅ no | Monthly trace allowance | [official](https://www.langchain.com/pricing) |
| [ngrok](https://ngrok.com/pricing) | Free: $5 one-time included usage credit, up to 3 online endpoints, 1 GB data transfer/month, 20,000 HTTP/S requests/month, 5,000 TCP connections/month, 1 team member, assigned dev domain with interstitial page | ❔ | $5 one-time credit lasts one year | [official](https://ngrok.com/docs/pricing-limits) |
| [Portkey](https://portkey.ai/docs/virtual_key_old/product/product-feature-comparison) | Dev plan free forever per official docs: 10,000 requests/month, no overage, 3-day retention | ❔ | Monthly request allowance | [official](https://portkey.ai/docs/virtual_key_old/product/product-feature-comparison) |
| [Zoho CRM](https://www.zoho.com/crm/zohocrm-pricing-free.html) | Free Edition forever for up to 3 users: contact management, workflow automation, up to 10 custom email templates, tasks/meetings/calls, data import, standard reports, mobile apps and 5,000 API calls/day | ✅ no | never | [official](https://www.zoho.com/crm/zohocrm-pricing-free.html) |

## payments

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Paddle](https://www.paddle.com/pricing) 🚫 no free tier | No monthly, migration or setup fee; 5% + 50c per Checkout transaction | ❔ | never (no monthly fee; per-transaction fee from the first sale) | [official](https://www.paddle.com/pricing) |

## queues

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Inngest](https://www.inngest.com/pricing) | 50k executions/month, 500k events ingested/month, 5 concurrent steps, 5 seats, 100k queue depth, 50 realtime connections, 24-hour trace history | ✅ no | unknown | [official](https://www.inngest.com/pricing) |
| [Svix](https://www.svix.com/pricing/) | Free: up to 50,000 messages/month, 50 messages/second, 7-day payload retention, embeddable webhooks UI, Dispatch/Stream/Ingest | ✅ no | unknown | [official](https://www.svix.com/pricing/) |
| [Trigger.dev](https://trigger.dev/pricing) | $5 usage credits/month, 20 concurrent runs, 5 team members, 10 schedules, 1-day log retention | ❔ | never | [official](https://trigger.dev/pricing) |

## scheduling

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Cal.com](https://cal.com/pricing) | Individuals: 1 user, unlimited booking links and calendar connections, unlimited meetings, Stripe/PayPal payments, 100+ app integrations | ✅ no | never | [official](https://cal.com/pricing) |
| [Calendly](https://calendly.com/pricing) | 1 user, 1 event type, 1 connected calendar, unlimited one-on-one meetings | ✅ no | never | [official](https://calendly.com/pricing) |

## scraping

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Apify](https://apify.com/pricing) | Free plan: $5 of prepaid platform usage/month, $0.20/compute unit, 16 GB Actor RAM, 5 concurrent runs, community support | ✅ no | never | [official](https://apify.com/pricing) |
| [Browserbase](https://www.browserbase.com/pricing) | Free $0, no credit card: 1 browser hour/month, 3 concurrent sessions, 15-minute max session duration, 1,000 Search and 1,000 Fetch calls/month, 3 Agent calls/month | ✅ no | Monthly reset | [official](https://docs.browserbase.com/account/billing/plans) |
| [Browserless](https://www.browserless.io/pricing) | Free: 1,000 units/month (~8 browser hours, 1 unit = up to 30s), 2 concurrent browsers, 2-minute max session, CAPTCHA solving included | ✅ no | never | [official](https://www.browserless.io/pricing) |
| [Firecrawl](https://www.firecrawl.dev/pricing) | Free $0: 1,000 credits/month (about 1,000 pages or 500 searches), 2 concurrent requests; optional pay-as-you-go top-ups on free (single-team): 2,500 credits per $5 | ✅ no | Monthly refresh, no rollover | [official](https://www.firecrawl.dev/pricing) |
| [ScraperAPI](https://www.scraperapi.com/pricing/) | Free plan: 1,000 API credits/month, 5 concurrent threads; new accounts also get a 7-day trial with 5,000 credits | ✅ no | never | [official](https://www.scraperapi.com/pricing/) |
| [ScrapingBee](https://www.scrapingbee.com/pricing) 🚫 no free tier | No permanent free plan; 1,000 free API credits on sign-up (trial grant) | ✅ no | unknown | [official](https://www.scrapingbee.com/pricing) |
| [Steel.dev](https://steel.dev/pricing) 🚫 no free tier | Launch $0 + usage with one-time $30 free credits; 10 concurrent sessions up to 15 minutes | ✅ no | Credits expire 90 days after receipt | [official](https://steel.dev/docs/platform/pricing) |
| [ZenRows](https://www.zenrows.com/pricing) | Free plan: 5,000 credits/month, 5 concurrent requests | ✅ no | never | [official](https://www.zenrows.com/pricing) |

## search-api

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Algolia](https://www.algolia.com/pricing/free-plan) | Free plan: 10K search requests/month, 50K records included, 5K recommendation requests/month, 5K crawls/month | ✅ no | never | [official](https://www.algolia.com/pricing/free-plan) |
| [Brave Search API](https://api-dashboard.search.brave.com/documentation/pricing) | No standalone free plan, but each plan includes $5 free credit every month (recurring); Search plan is $5 per 1,000 requests at 50 req/sec, so credit covers about 1,000 searches/month. Card required to activate a plan; prepaid amount can be set to $0 | ⚠️ yes | Free monthly credit does not roll over | [official](https://api-dashboard.search.brave.com/documentation/pricing) |
| [Exa](https://exa.ai/pricing) | Starter Free: $10 credits every month (resets 1st, no carryover), 10 Search QPS; plus one-time $10 onboarding bonus that never expires | ✅ no | Monthly reset; onboarding bonus never expires | [official](https://exa.ai/pricing) |
| [Kagi Search](https://kagi.com/pricing?plan=individual&period=annual) 🚫 no free tier | No free tier; Trial plan is 100 searches and 100 Assistant interactions total, free | ❔ | Trial allowance is a one-time total, not monthly | [official](https://kagi.com/pricing?plan=individual&period=annual) |
| [Linkup](https://docs.linkup.so/pages/documentation/platform/pricing) | $20 credit on signup with a professional email, topped back up to $20 each month for eligible accounts (about 4,000 standard searches) | ❔ | Monthly top-up to $20 for eligible accounts | [official](https://docs.linkup.so/pages/documentation/platform/pricing) |
| [Meilisearch Cloud](https://meilisearch.dev/pricing) 🚫 no free tier | No permanent free Cloud tier; 14-day free trial with no credit card. Self-hosted Community Edition is free under MIT with no usage limits | ✅ no | 14-day Cloud trial | [official](https://meilisearch.dev/pricing) |
| [OpenAlex](https://help.openalex.org/access/example-costs/) | $1 of API usage per day free with a free API key (about 1,000 searches or 10,000 filtered list calls/day); $0.10/day without a key; single-entity lookups free | ✅ no | Daily budget resets at midnight UTC | [official](https://help.openalex.org/access/example-costs/) |
| [Parallel](https://parallel.ai/pricing) | Launch: free hosted Search MCP with variable personal-use limits and no billing; Build accounts get up to $80 signup credit plus $5 free credit per month | ✅ no | Monthly $5 allowance; unused Scale credits do not roll over | [official](https://parallel.ai/pricing) |
| [SerpApi](https://serpapi.com/pricing) | Free $0: 250 searches/month, up to 50 searches/hour; only successful searches count | ❔ | Monthly reset | [official](https://serpapi.com/pricing) |
| [Serper](https://serper.dev) 🚫 no free tier | One-time 2,500 free queries on signup; no recurring free plan | ✅ no | unknown | [official](https://serper.dev) |
| [Tavily](https://www.tavily.com/pricing) | Researcher plan: 1,000 API credits/month free, no credit card; basic search = 1 credit, advanced search = 2 credits; 100 req/min on free plan | ✅ no | Credits reset on the 1st of each month; no rollover | [official](https://docs.tavily.com/documentation/api-credits) |
| [Typesense Cloud](https://cloud.typesense.org/pricing) 🚫 no free tier | One-time free allowance reported as first 720 cluster hours + 10 GB bandwidth for eligible configurations; no recurring monthly free tier | ✅ no | One-time allowance; does not replenish monthly | [official](https://cloud.typesense.org/pricing) |
| [Valyu](https://docs.valyu.ai/pricing) | Free credits monthly: 2,000 with a work email and no card; 1,000 with a personal/university email (card needed after first month to keep them) | ✅ no | Free credits reset monthly, no rollover; top-ups last 12 months | [official](https://docs.valyu.ai/pricing) |

## secrets

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Doppler](https://www.doppler.com/pricing) | Developer plan free for 3 users ($8/mo per additional user): 10 projects, 4 environments, 10 configs/environment, 5 config syncs, 50 service tokens, 3 days activity logs | ❔ | never | [official](https://www.doppler.com/pricing) |
| [Infisical](https://infisical.com/pricing) | Free $0 forever: 5 identities (human + machine), unlimited projects, 3 environments, 10 secret syncs | ❔ | never | [official](https://infisical.com/ai/pricing) |

## security

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Snyk](https://snyk.io/plans/) | Free: 5 projects; 200 Open Source, 100 Code, 300 IaC and 100 Container tests/month; IDE, CLI and SCM integrations | ❔ | never | [official](https://snyk.io/plans/) |
| [SonarQube Cloud](https://www.sonarsource.com/plans-and-pricing/) | Free: private projects up to 50k lines of code, unlimited scanning of public repositories, up to 5 users, main branch and PR analysis, 30+ languages | ✅ no | never | [official](https://www.sonarsource.com/products/sonarqube/cloud/new-pricing-plans-old/) |

## sms

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Twilio](https://www.twilio.com/docs/usage/trials) 🚫 no free tier | Trial: 100 SMS messages, 100 WhatsApp messages, 75 voice minutes, 3,000 emails, 10,000 Video participant minutes | ✅ no | trial 30 days | [official](https://www.twilio.com/docs/usage/trials) |

## speech

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Amazon Polly](https://aws.amazon.com/polly/pricing/) | Free tier for the first 12 months: 5M Standard characters/month, 1M Neural characters/month, 500k Long-Form characters/month, 100k Generative characters/month | ❔ | Free tier amounts run for the first 12 months | [official](https://aws.amazon.com/polly/pricing/) |
| [AssemblyAI](https://www.assemblyai.com/docs/billing-and-pricing) 🚫 no free tier | $50 free credits for new accounts for Pre-recorded STT, Real-time STT, Speech Understanding and Streaming TTS | ✅ no | Credits do not expire | [official](https://www.assemblyai.com/docs/billing-and-pricing) |
| [Azure AI Speech](https://azure.microsoft.com/en-us/pricing/details/speech/) | Free (F0): 5 audio hours/month realtime speech-to-text, 0.5 million neural TTS characters/month, 5 audio hours/month speech translation | ❔ | never | [official](https://azure.microsoft.com/en-us/pricing/details/speech/) |
| [Cartesia](https://www.cartesia.ai/pricing) | 20,000 credits/month for TTS/STT plus $1/month prepaid voice-agent usage (about 33 agent minutes), 2 concurrent TTS requests, 1 phone number | ❔ | never | [official](https://www.cartesia.ai/pricing) |
| [Deepgram](https://deepgram.com/pricing) 🚫 no free tier | $200 free credit for new accounts (roughly 43,000 minutes / 700+ hours of Nova-3 transcription), then pay-as-you-go | ✅ no | Free credit does not expire | [official](https://deepgram.com/pricing) |
| [ElevenLabs](https://elevenlabs.io/pricing) | 10,000 credits/month shared across products (about 10,000 TTS characters on the website); no rollover | ✅ no | monthly reset | [official](https://elevenlabs.io/pricing) |
| [Fireflies.ai](https://fireflies.ai) | Free forever plan: unlimited transcription for shared bot meetings/Chrome extension/mobile app, limited AI summaries, 400 minutes storage/team, 20 AI credits one-time at signup. | ✅ no | 20 AI credits are a one-time signup allocation | [official](https://fireflies.ai/pricing) |
| [Fish Audio](https://fish.audio/plan/) | Free Tier: 8,000 credits/month (up to about 7 minutes of generation), up to 500 characters per generation, 3 public voice slots, no credit card needed | ✅ no | Monthly credits reset each month; unused credits/minutes do not roll over | [official](https://fish.audio/plan/) |
| [Gladia](https://www.gladia.io) 🚫 no free tier | New accounts get 50 EUR in free credits (roughly 294 hours async or 142 hours real-time at list rates); Free plan allows 5 concurrent async and 5 concurrent real-time requests. | ✅ no | Free credits valid for one year | [official](https://www.gladia.io/pricing) |
| [Google Cloud Text-to-Speech](https://cloud.google.com/text-to-speech) | First 1 million WaveNet characters free each month; first 4 million Standard characters free each month | ⚠️ yes | never | [official](https://cloud.google.com/text-to-speech) |
| [Inworld AI](https://inworld.ai/pricing) | On-Demand $0 pay-as-you-go: up to 70 minutes of TTS or 600 minutes of STT included for free; free accounts limited to 5 custom voices | ❔ | unknown | [official](https://inworld.ai/pricing) |
| [Narakeet](https://www.narakeet.com/docs/pricing/) 🚫 no free tier | Free account: 20 conversions total, audio scripts up to 1 KB, no commercial use, no API/SSML | ❔ | One-time allowance; does not replenish monthly | [official](https://www.narakeet.com/docs/pricing/) |
| [Otter.ai](https://otter.ai) | Basic plan free: 300 transcription minutes/user/month, 30 minutes max per conversation, 3 lifetime file imports, 20 AI Chat queries/month. | ✅ no | Monthly minutes do not roll over | [official](https://otter.ai/pricing) |
| [Rev AI](https://www.rev.ai) 🚫 no free tier | New accounts get free credits equivalent to 5 hours of Reverb ASR, usable on all Rev AI products; then pay-as-you-go ($0.20/hour). | ❔ | unknown | [official](https://www.rev.ai/pricing) |
| [Rime](https://www.rime.ai/pricing) | Free: $50 of usage every month across Prism, Mist v3, Coda v2 and Rime STT, no card required | ✅ no | Free usage renews monthly; does not roll over | [official](https://www.rime.ai/pricing) |
| [Soniox](https://soniox.com/soniox-app/pricing) | Soniox App Free: Smart Scribe, Translator and Voice Typing with free credits added every week (amount not published); the API itself has no free tier or signup credits | ❔ | App free credits added weekly | [official](https://soniox.com/soniox-app/pricing) |
| [Speechmatics](https://www.speechmatics.com) 🚫 no free tier | New accounts get $100 in credit; Free tier allows 2 concurrent real-time sessions. Text-to-speech: first 1 million characters free. | ✅ no | Sign-up bonus credits last 12 months | [official](https://www.speechmatics.com/pricing) |
| [TurboScribe](https://turboscribe.ai/pricing) | Free: 3 transcripts/day, files up to 30 minutes, 1 upload at a time, lower-priority queue, no credit card required | ✅ no | Daily allowance | [official](https://turboscribe.ai/pricing) |
| [WellSaid Labs](https://wellsaid.io/pricing) 🚫 no free tier | No free plan; every plan is custom-scoped (talk to sales for a quote) and trials are demo-based with your own content | ✅ no | unknown | [official](https://wellsaid.io/pricing) |

## storage

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Backblaze B2](https://www.backblaze.com/cloud-storage/pricing) | First 10 GB storage always free; free egress up to 3x average monthly storage; Class A/B/C API calls free, first 2,500 Class D calls/day free | ❔ | never | [official](https://www.backblaze.com/cloud-storage/transaction-pricing) |
| [Cloudflare R2](https://developers.cloudflare.com/r2/pricing) | 10 GB-month Standard storage/month, 1 million Class A operations/month, 10 million Class B operations/month, free egress | ⚠️ yes | monthly reset | [official](https://developers.cloudflare.com/r2/pricing) |
| [Tigris](https://www.tigrisdata.com/pricing/) | Every month on every account: 5 GB Standard storage, 10,000 Class A (PUT/COPY/POST/LIST) requests, 100,000 Class B (GET and other) requests; egress free | ✅ no | unknown | [official](https://www.tigrisdata.com/pricing/) |
| [UploadThing](https://uploadthing.com/#pricing) | 2GB App plan: $0/month for 2 GB storage | ❔ | never | [official](https://uploadthing.com/) |

## testing

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Chromatic](https://www.chromatic.com/pricing) | Free: 5,000 billed snapshots/month (about 9,000 effective snapshots with TurboSnap), Chrome only, unlimited projects, users and collaborators | ✅ no | never | [official](https://hpe.chromatic.com/pricing) |
| [Codecov](https://about.codecov.io/pricing/) | Developer free: 1 user for private repos, 250 private repo uploads/month, unlimited public repo uploads, unlimited public/private repositories | ❔ | never | [official](https://about.codecov.io/pricing/) |

## translation

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [DeepL API Developer](https://www.deepl.com/pricing) 🚫 no free tier | Free Developer plan: 1,000,000 characters total translation limit; does not reset | ❔ | until 1,000,000 characters used | [official](https://developers.deepl.com/docs/resources/usage-limits) |
| [Lara Translate API](https://app.laratranslate.com/pricing) | Free API allowance: 10,000 characters/month (shared between text translation and language identification) | ✅ no | never | [official](https://developers.laratranslate.com/docs/pricing-page) |

## uptime

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Better Stack](https://betterstack.com/pricing) | 10 monitors and heartbeats, 3-minute checks, 1 status page, Slack and email alerts | ❔ | unknown | [official](https://betterstack.com/community/comparisons/opsgenie-alternatives/) |
| [Healthchecks.io](https://healthchecks.io/pricing/) | Hobbyist free: monitor 20 jobs, 100 log entries per job | ❔ | unknown | [official](https://healthchecks.io/pricing/) |
| [UptimeRobot](https://uptimerobot.com/pricing/) | 50 monitors, 5-minute monitoring interval, basic status pages, 5 integrations | ✅ no | never | [official](https://uptimerobot.com/pricing/) |

## video

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Daily](https://www.daily.co/pricing/video-sdk/) | First 10,000 participant-minutes/month free; then $0.004/participant-minute video+audio, $0.00099 audio-only | ❔ | never | [official](https://www.daily.co/pricing/video-sdk/) |
| [Dreamina (by CapCut)](https://dreamina.capcut.com) | Free: 120 credits/day on US free web accounts (daily allowance varies by region); watermark-free downloads are a paid benefit | ✅ no | Free daily credits expire at the end of the day | [official](https://dreamina.capcut.com/ai-video/ai-animation-generators-workflow-comparison) |
| [Google Flow](https://support.google.com/flow/answer/16526234) | Free with a Google account, no subscription: 50 Flow credits/day; a Veo 3.1 Lite clip (4, 6 or 8s, 720p) costs 10 credits. Peak-hours restriction: during peak hours, roughly 2 PM to 5 PM UTC, non-subscribers may not be able to generate videos (images and the Flow Agent still work) | ❔ | Daily credits do not roll over | [official](https://support.google.com/flow/answer/16526234) |
| [Hailuo AI (MiniMax)](https://hailuoai.video) 🚫 no free tier | Trial only: Free plan with 0 monthly credits; new users receive a one-time welcome package of free credits (amount not published in official terms), watermarked downloads. | ✅ no | Welcome credits expire 3 days after being granted | [official](https://hailuoai.video/doc/payment-policy.html) |
| [Hedra](https://www.hedra.com/play/pricing) 🚫 no free tier | No free tier listed on the official Hedra Play pricing page; after cancellation only limited watermarked generations remain available | ❔ | Monthly Play credits do not roll over; credit-pack balances do not expire | [official](https://www.hedra.com/play/pricing) |
| [Higgsfield AI](https://higgsfield.ai) | Free $0: limited set of models, no monthly credits included, 1 generation at a time, visible watermark can appear, no commercial use | ❔ | never | [official](https://higgsfield.ai/blog/higgsfield-pricing-explained) |
| [Kaiber](https://kaiber.ai) 🚫 no free tier | No free tier: paid $5 trial for 5 days with 500 credits and full access, converting to Creator at $29/mo unless cancelled | ❔ | unknown | [official](https://helpcenter.kaiber.ai/articles/6291249-kaiber-plans-what-you-need-to-know) |
| [Kling AI](https://kling.ai) | Basic plan $0 free forever with no monthly credits; free credits granted on registration and through monthly logins (amount not published by Kling). | ❔ | never | [official](https://kling.ai/llms.txt) |
| [LiveKit Cloud](https://livekit.com/pricing) | Build free: 5,000 WebRTC participant-minutes/month, 1,000 agent session minutes/month, 50 GB downstream data, 100 concurrent connections, 5 concurrent agent sessions, $2.50 inference credits | ❔ | never | [official](https://livekit.com/pricing) |
| [LTX Studio](https://ltx.io/studio/pricing) 🚫 no free tier | No recurring free tier. One-time package: 800 one-time credits (no billing for the package), LTX-2.5/LTX-2.3 video models, personal use license only (no business, marketing or paid work) | ✅ no | Free credits do not expire but do not reset or renew; unused free credits are replaced when upgrading (official help center) | [official](https://ltx.io/studio/pricing) |
| [Luma Dream Machine (Luma)](https://lumalabs.ai) 🚫 no free tier | No free tier. Cheapest entry: Plus $30/month ($25/month billed yearly) with 10,000 credits/month. Free trial credits are included on paid plans, amount not published. | ❔ | unknown | [official](https://lumalabs.ai/pricing) |
| [Pika](https://pika.art) 🚫 no free tier | No free tier. Free plan ($0) includes 0 monthly credits (credit packs only); generation requires buying credits. | ❔ | unknown | [official](https://pika.art/pricing) |
| [PixVerse](https://pixverse.ai/en) | Basic $0: 60 initial credits plus 30 daily credits; Basic output up to 540p with PixVerse watermark | ❔ | Daily credits renew at 00:00 UTC and expire at the end of the day if unused; membership credits expire at the next 30-day cycle | [official](https://pixverse.ai/en/ai-info-page) |
| [Vidu AI](https://www.vidu.com/pricing) | Free $0/mo: sign-up trial credits plus daily-login credits (amount not published on the pricing page read), 10 references/month, Q4 model at 540p costing 2 credits/sec | ❔ | Subscription credits valid 30 days; purchased and bonus credits valid 2 years (official pricing FAQ) | [official](https://www.vidu.com/pricing) |

## workflow-automation

| Service | Free tier | Card? | Expires | Source |
|---|---|---|---|---|
| [Activepieces](https://www.activepieces.com/pricing) | 1,000 credits/month, unlimited flows, up to 5 users, chat-to-automation, agents, tables, MCPs and API access; free forever, no card | ✅ no | never | [official](https://www.activepieces.com/pricing) |
| [Make](https://www.make.com/pricing) | 1,000 credits/month, 2 active scenarios, 15-minute minimum interval between scheduled runs, 3,500+ apps; no access to the Make API on Free (API access starts on Core) | ✅ no | never | [official](https://www.make.com/pricing) |
| [Pipedream](https://pipedream.com/pricing) | Free $0 development-only plan, no card required, all features in development, unlimited team; production use requires a paid plan | ✅ no | unknown | [official](https://pipedream.com/pricing) |
| [Zapier](https://zapier.com/pricing) | 100 tasks/month, 1 user, unlimited Zaps/Tables/Forms assets (Tables up to 2,500 records, Forms up to 10 form project pages) | ✅ no | never | [official](https://zapier.com/pricing) |

## Contributing

Found a free tier that's missing, or a limit that changed? Open a PR editing
`data/services.json` — every entry needs an official `source_url` proving the
limit. No source, no merge. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
full schema, then run `python3 scripts/validate.py` and
`python3 scripts/build_readme.py`.

## Donations

If this saved you from a surprise bill, a star helps others find it.
Donate any amount at https://freequota.pages.dev/#support — donations are voluntary and
irreversible, no live total or progress bar is claimed, and donors can
join the public donors wall.

## Sponsorship

Sponsorship is separate business support, not a donation: 3 rotating,
clearly labelled founding slots at https://freequota.pages.dev/sponsor/ (29 USDT for
30 days, 50-click guarantee with the next month free under 50 clicks,
logo/link on the sponsors page and here, changes-feed mention,
aggregate views/clicks report, founding price locked 6 months). Paid
placement never affects ranking, inclusion or recorded limits.


Donations in USDT on **BNB Smart Chain (BEP-20) only**:

`0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372`

⚠️ Send only BNB Smart Chain assets to this address; other networks/assets will be lost.

Maintained by zorvanx. Built with AI assistance; entries are checked
against the official pages linked above, and bot-flagged changes are
re-verified by a human before the recorded limit is updated.

## License

Dataset compilation CC BY 4.0, attribution required (FreeQuota by zorvanx); code MIT. CC BY is additional and does not revoke the MIT grant. Limits belong to their respective services; always confirm on the
official page before depending on a free tier in production.
