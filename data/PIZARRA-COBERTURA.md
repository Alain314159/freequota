# Pizarra cobertura 100% (2026-12-17)
Estado inicial: 575/627 (91,7%), uncheckable 52.
Reglas: nadie edita data/services.json directamente salvo el coordinador; cada frente escribe su patch JSON. URLs oficiales solamente, sin trucos de evasión (UA normal del bot). Verificar con la lógica de scripts/check.py (fetch_html/extract_text/rejection_reason, texto >=200 chars, sin marcadores shell).
- [x] Frente A (11/17 resueltos, 6 imposibles documentados) (17): brevo, contentful, leonardo-ai, deepl-api-developer, openai-api, udio, midjourney, tensordock, perplexity-app, kimi-app, qwen-chat-app, poe-app, character-ai-app, gamma-app, canva-ai-app, quillbot-app, you-com-app -> data/coverage-patch-a.json
- [ ] Frente B (17): playht, looka, google-stitch, craiyon, describely, drift-salesloft, duolingo, quizlet, brainly, jobscan, fitbod, realtor-com, tensor-art, seaart-ai, stable-audio, boomy, loudly -> data/coverage-patch-b.json
- [x] Frente C (18) — 13/18 en patch, 5 imposibles (turboscribe, dora-ai, coze, course-hero, zety): turboscribe, iflytek-spark-api, scaleway-generative-apis, read-ai, vistacreate, dora-ai, mixo, flowise, coze, scispace, gauth, course-hero, nomic-atlas, finnhub, hubspot-crm, mailgun, solvely, zety -> data/coverage-patch-c.json
- [ ] Frente D: fallback honesto para los que queden (check secundario oficial / cola revisión) en scripts/check.py + workflow
- [ ] Frente E: datos populares incompletos + 4 pending inciertos -> data/coverage-patch-e.json
