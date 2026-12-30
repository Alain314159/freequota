# IA2 B — clases, rutas secundarias, tiers, herramientas, orden 30 días

Card unknown: 293/628 (46.7%). Rutas secundarias generadas para todos, estado unknown honesto.

## Clases de revisión
- A-veto: price/limit/card/closure/free/trial: human review, never autopublish (SLA 24h)
- B-mismatch: published vs official mismatch: evidence before/after, separate queue (SLA 72h)
- C-health: fetch/coverage health: retry secondary route, no data change (SLA 168h)
- D-noise: proven noise only: shadow vote may discard, sampled audit 10% (SLA Noneh)

## Tiers de volumen
- high: 20/día, categorías llm-api, ai-coding
- medium: 10/día, categorías image, speech, video, ai-writing, ai-video, ai-audio, ai-design, ai-image-editing, ai-marketing, ai-productivity, ai-agents, ai-education
- low: 5/día, categorías embeddings, storage, database, hosting, other-dev, monitoring, analytics, chat, cms, docs, email, error-tracking, feature-flags, forms, maps, observability, ocr, payments, secrets, security, testing, translation, uptime, music-audio, ai-infra, search-api, ai-app, ai-presentations, ai-ecommerce, ai-support, ai-data, ai-translation, ai-finance, ai-health, ai-legal, ai-real-estate, auth, ci, ai-resume

## Hono / Ruff
- Hono presente: False. not adopted: worker is vanilla modules, adding Hono is migration without measured routing pain; revisit if routes >40 or middleware duplication >3
- Ruff presente: False. adopt as CI lint only when pinned; not installed in this env, do not claim green until CI runs it

## Orden 30 días
- Días 1-7 hygiene: linter/publish gate green, broken links 0, queue classes A-D applied
- Días 8-14 indexation: sitemaps/hreflang/IndexNow verified live, thin pages noindex
- Días 15-21 quality: card unknown <15% explicit-or-inferred-marked, mismatch queue halved
- Días 22-30 traffic: weekly report/newsletter/widget live, north metric weekly outbound-click visitors measured
