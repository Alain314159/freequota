# Front C — use_cases dev-infra + hub contamination

Patch: `data/fix-c.json` = `{id: {use_cases: [...]}}`, 168 entries. `services.json` untouched.
Front C claimed in `data/PIZARRA-FIX-DATA.md`.

## 1. Empty use_cases: 116/116 assigned (>=1 each, primary first)

Based on category + tagline. Primary-term counts: hosting 28, database 16,
monitoring 16, auth 6, cms 6, testing 5, storage 4, email 4, analytics 4,
ci 4, security 4, maps 3, queues 3, realtime 2, design 2, forms 2,
scheduling 2, automation 2, docs 1, payments 1, voice 1.
Simulated after merge: 0 empty entries left in the 627.

Vocabulary: existing 25 terms kept; added dev terms hosting, database, auth,
storage, email, analytics, monitoring, ci, cms, payments, maps, testing,
security, queues, forms, scheduling, docs — plus `realtime` (Ably/Pusher;
no existing term fits pub/sub infra, and `chat` would put them in the
chatbots hub). Mappings where no term exists: feature-flags -> testing
(+analytics), secrets -> security, error-tracking/uptime/observability ->
monitoring, sms (Twilio) -> voice+realtime.
Deliberate: dev-infra entries get NO hub terms (chat/write/code/images/
video/music) as secondary — e.g. Ollama Cloud/E2B/Daytona are
hosting+agents, not chat/code — so filling the 116 adds nobody to any hub.
Multi-function backends list their parts: Supabase database+auth+storage+
hosting, Firebase database+auth+hosting+storage, Appwrite same set,
Convex database+hosting+auth, Upstash/Aiven database+queues.

UI note: new terms only help if the use filter/search synonyms expose them
(site/app.js SYN already has database/hosting/email/payments; auth, cms, ci,
monitoring, analytics, storage, queues, forms, scheduling, maps, testing,
security, docs, realtime have no synonym entries — front web/coordinator).

## 2. Hub contamination (scripts/gen_pages.py HUBS: any use_case match + has_free_tier)

52 extra patches: 46 contaminant fixes + 6 dev-term adoptions
(geoapify/locationiq/opencage -> maps, fillout -> forms, hubspot-crm adds
forms+email, pipedream/activepieces automation primary).
Rule applied: patch use_cases only where the term is factually wrong (proxy
terms: `code` for "dev API", `music` for TTS, template chat/write/research
on non-chat apps); where the term is a true secondary use, keep it for
filtering and gate the hub instead (below).

Member counts before -> after patch (simulated, has_free_tier only):

| hub | before | after | removed by patch |
|---|---|---|---|
| free-ai-image-generators (images) | 48 | 36 | 10web, dora-ai, durable, framer, google-stitch, khroma, mixo, ocr-space, planner-5d, relume, uizard, webflow |
| free-ai-video-generators (video) | 28 | 30 | none; +capcut-app, descript-app (real AI video editors, were hidden under chat template) |
| free-llm-apis (code) | 60 | 53 | jina-ai, loops, mailgun, softr, voyage-ai, weaviate-cloud, zilliz-cloud |
| free-ai-music-generators (music) | 16 | 12 | adobe-podcast, murf, naturalreader, speechify (TTS/voice, now voice-primary) |
| free-ai-writing-tools (write) | 71 | 57 | ahrefs, beehiiv, buffer, canva-ai-app, capcut-app, gamma-app, jobscan, kit, klaviyo, later, marketmuse, metricool, publer, semrush |
| free-ai-chatbots (chat) | 48 | 42 | canva-ai-app, capcut-app, descript-app, gamma-app, grammarly-app, quillbot-app |

Also fixed outside hubs: chroma-cloud (code -> database+data; no free tier,
same vector-DB error as weaviate/zilliz). Mailgun was code-primary,
Loops marketing+code, Softr design+code (no-code builder) — now
email/email/design primaries. Cloudinary/ImageKit (CDN/DAM, not generators)
now storage-primary with images secondary; Daily/LiveKit (call APIs) now
meetings-primary with video secondary — both pairs still enter their hub
under any-match, hence the primary gate below.

## 3. Recommended hub gating in gen_pages.py (coordinator/front D)

Any-match on use_cases is the root cause: secondary uses are correct for
site filtering but wrong for "best X" hubs. Do NOT use primary-only
globally: llm-api entries are chat+write+code+research, so primary-only
would empty free-llm-apis of its 23 real LLM APIs. Gate per hub by
category (and primary where noted), on top of the patch:

- free-llm-apis: category in {llm-api, ai-coding} -> 53, clean already
  after patch; gate prevents regressions (next email/maps API tagged code).
- free-ai-chatbots: category in {ai-app, ai-support} -> 19 (drops 23
  llm-api developer APIs; they are not chatbots). Support builders
  (tidio-lyro, crisp-ai, voiceflow, botpress) stay — they are chatbots.
- free-ai-writing-tools: category in {ai-writing} plus ids grammarly-app,
  quillbot-app -> 12 (drops 23 llm-api, 15 generic chat apps, 7 resume
  builders whose write is a true secondary). If resume/generic-chat are
  wanted, widen deliberately, not by any-match.
- free-ai-image-generators: primary use_case == images -> 29 (drops
  cloudinary, imagekit, kittl, adobe-express, vistacreate, tailor-brands,
  nomi-ai; design-primary graphics tools keep images for filtering).
- free-ai-video-generators: primary use_case == video -> 28 (drops daily,
  livekit). Editors/clippers/caption tools (veed, kapwing, opus-clip,
  sync-labs...) remain: hub is really "AI video tools"; rename or accept.
- free-ai-music-generators: clean after patch (12); optional primary gate
  changes nothing. Stem separation (lalal-ai, moises) and voice conversion
  (kits-ai) remain — music tools, not generators; accept or rename hub.

Residual after patch + gates: none known. Without gates, residual
contaminants are exactly the non-primary/category lists above.
