# Revisión total Free Tier Radar — 60 frentes, 12 grupos (2026-12-17)

Dataset 627 (463 free / 164 sin free), 59 categorías. Sin cambios de código/datos en la revisión.

## Veredicto
Datos e idea por delante de la superficie y de la maquinaria. El diferenciador (términos verificados: tarjeta/expira/modelos/benchmark/regiones) es real pero está a medio llenar, y la afirmación central «verified, re-checked daily» supera lo que el bot garantiza hoy. Nada de esto es fatal; todo es arreglable en horas/días. El orden importa: credibilidad → medición → producto de datos → dinero.

## P0 — Credibilidad (antes de promocionar/lanzar)
1. **Cobertura bot 110/627 (17,5%)**; 517 sin baseline; fallos de fetch silenciosos, exit 0 siempre; páginas JS hashean cascarón (falso negativo permanente); hash de página entera sin diff (falsos positivos). Fix: baseline supervisado de 627 rechazando cascarones/captcha, contador ok/failed/changed, umbral de fallo que rompa el job, diff/extracto guardado, dedup/cooldown, proteger entradas curadas del truncado a 200, concurrencia 8–16 + timeout-minutes + concurrency group + rebase antes de push.
2. **Claim honesto** en hero/README/meta: «checked against official pages; bot flags changed pages daily» + cobertura publicada X/627. `verified_at` 627/627 mismo día (pico único): no re-estampar en masa, escalonar re-verificación por tiers.
3. **Benchmark/quality engaña en presentación**: 30/112 sin free tier, 20 strong/frontier describen modelo de pago, badge frontier sin matiz y +3 en ranking, `benchmark_source_url`/`regions_source_url` no se renderizan. Fix: benchmark_scope free|paid|platform|rating, quality_tier_free separado, renderizar fuentes, bajar/re-etiquetar suno/voyage/copilot.
4. **free_models contradicciones**: pika «All models» con 0 créditos, ideogram lista 6 sin free, venice «Base models» sin free, chatgpt GPT-6 Luna vs FAQ oficial GPT-5.6 Luna, deepseek fuente 2025 no sostiene V4.1. Fix puntual + free_models_source_url.
5. **Changelog**: desordenado, flags sin confirmar mezclados con recortes, sin service_id/type/old/new, source_url no renderizada, home slice muestra cierres viejos/futuros. Fix schema v2 + carriles + orden + enlaces.
6. **Metodología/confianza**: no existe /methodology ni /about ni /sponsor; anonimato + USDT pelado = mayor negativo; definiciones ausentes (free vs trial/crédito/self-hosted, null≠no). Página con reglas de dinero pre-comprometidas.
7. **Errores de datos confirmados (muestra 70)**: fish-audio expires never→reset mensual; kilo-code nota 5% desactualizada; google-flow omite restricción horas punta; dify/canva paid_from anual mal; make access_type api (API excluida del free); brave vs coze criterio has_free_tier inconsistente; kaiber source de terceros; koyeb texto sin respaldo en fuente; adobe-express créditos generativos no en free; zapier Forms no consta. Núcleo free exacto en la gran mayoría.

## P0 — Superficie que rompe
8. **use_cases plantilla**: 116 vacíos (todo dev-infra), 38/59 categorías con conjunto único, vocabulario 25 sin tareas dev; 16 consultas comunes dan 0 («desplegar web», «auth login», «transcribir», «quitar fondo»…); hubs contaminados (llm-apis contiene Mailgun/Loops/Softr; music contiene TTS). Fix vocabulario ~45 + backfill + puerta de categoría en hubs + validación CI.
9. **specialty sin definición**: badge en 627 tarjetas, predice categoría; Grammarly/Canva/Character.AI «Generalist», Replicate/Supabase/Firefly «Specialist». Definir 3 valores con regla o retirar badge.
10. **Páginas SEO huérfanas y thin**: home no enlaza hubs/changes/servicios; servicio no enlaza hub/relacionados; título promete models&benchmark en 627 (solo 112/114); 164 sin free titulados «X free tier»; faltan card/expires/category en la ficha; sin OG/JSON-LD; sitemap sin lastmod. gen_pages.py NO corre en el workflow diario → páginas congeladas.
11. **Perf**: services.json 641KB pretty, render completo, búsqueda sin debounce ni índice precomputado, sin manejo de error de fetch, sin versionado caché. Fix JSON slim cliente separado del dataset descarga, haystack precomputado, cap 60+ver más, try/catch.
12. **Seguridad**: esc() cubre texto pero no esquema URL (javascript: en PR) ni id (path traversal en gen_pages, inyección XML sitemap); sin _headers/CSP; onclick inline bloquea CSP estricta. Privacidad excelente: cero terceros/trackers/storage.
13. **README generado**: alcance «AI APIs» ya falso (~234 consumo/negocio), símbolos sin leyenda, 164 sin free sin marca, enlace a url no source_url, fila Wolfram|Alpha rota por pipe sin escapar, inyección Markdown posible desde PR. Todo fix en build_readme.py.
14. **CONTRIBUTING/plantillas**: esquema documentado 5 campos vs ~25 reales, sin validación CI en PR, regeneración no explicada, issue template Markdown sin campos obligatorios. Fix esquema completo + JSON Schema CI + formularios YAML + plantilla PR.
15. **Licencia**: MIT en bloque código+dataset+benchmarks terceros sin carve-out; MIT mala para datos (UE sui generis); atribución no viaja con el JSON. Separar código MIT / dataset CC BY 4.0 (o CC0) + ejemplo atribución + inbound=outbound.

## P1 — Datos a medio llenar (el diferenciador)
16. card_required null 320/627 (51%; 222/463 con free) rompe filtro estrella. Oleada 60 populares (52 enriquecidos null + figma/vercel/netlify/supabase/cloudflare/airtable/midjourney) + mostrar «?» en vez de excluir.
17. expires null 237 (146 con free), 95 valores libres. Enum cerrado + rellenar 146.
18. paid_from null 193 (30 sin free); 12 categorías 0% cobertura; convención mensual vs anual inconsistente (leonardo/elevenlabs/suno null con precio conocido). Valores explícitos quote-only/shut down.
19. access_type api en productos-app (figma/zapier/mailchimp/airtable, hosting 13/15): definir «free se consume por API» y normalizar.
20. regions 113/627, semántica mezclada (~21 deployment/pagos, 56 cláusula genérica); spot-check 11/11 correctos. regions_type + limpiar 6 URLs.
21. Schema: 78 keysets, missing-vs-null ambiguo, free_models "None" string ×5, notes ausentes 17, duplicados sanos (0; vigilar cursor/grok-app), enlaces: 517 sin evidencia de vida, chequeo debe correr en GitHub Actions (egress VM inválido).
22. Taxonomía: 59 categorías planas, pares ai-*/sin prefijo solapados, huérfanas monitoring/payments/sms=1, other-dev cajón, slugs crudos en UI. Dos niveles + secundaria + etiquetas legibles.
23. Huecos vs competidores: categorías dev enteras ausentes (repos, artefactos, CDN/DNS, colaboración Slack/Linear, browser testing, 3D) y ~25 nombres buscados (Stripe, Linear, Plausible, Postmark, StackBlitz, Docker Hub, WordPress/Ghost/Strapi, Stability AI). No perseguir 50k de TAAFT.

## P1 — Crecimiento/dinero
24. **Marca**: colisión exacta anterior «FreeTier Radar» (workers.dev, sept–oct 2026) en el mismo nicho; dominio -9n5.pages.dev resta confianza; sin OG image. Decisión nombre/dominio antes de promocionar. Dominio ~11,17 USD Cloudflare (sin cripto) / Porkbun 11,81 USDC / Dynadot USDT; disponibilidad freetierradar.com NO verificada.
25. **Lanzamiento**: borradores dicen 55 servicios y 17 desconocidos (hoy 627/320), orden contrario al playbook, Show HN debe escribirlo Alain a mano. Reescribir, dev.to→HN→X→Reddit, mediados enero, evitar 24dic–1ene.
26. **Analítica cero**: Umami Cloud free + CF Web Analytics + Search Console + UTM; métrica oro zero-result search asentada.
27. **Alternativas/compare**: top 20 objetivos listados (OpenAI API, Midjourney, Claude Code, ChatGPT vs Claude vs Gemini, Cursor, Supabase vs Firebase…); piloto 5 con listas curadas, nunca combinatorio.
28. **Sponsor**: founding featured 29 USDT/30d primeros 5, luego 49/99/199; reglas publicadas; 1 founding 100 = meta. Donaciones: 10 donantes ×10, conversión fría cripto 0,05–0,3% → 3.300–20.000 visitantes. Ads: primer cobro 100 USD = 50k–200k pv, Adsterra paga TRC20/ERC20 no BEP20, activar 5–10k pv/mes.
29. **Alertas**: RSS/Atom cambios verificados + feed-cuts + digest semanal GitHub Releases ($0); Kit free captura tras dominio; Buttondown $9 solo con ingresos.
30. **Comunidad**: corrección 1 clic desde ficha → issue form YAML, Discussions, CI validación, SLA triaje 72h, crédito visible, good first issues de re-verificación.
31. **Donación presentación**: aviso «only USDT (BEP-20)» (hoy «assets»), publicar contrato USDT BSC, QR, fuente única de dirección (hoy 3 copias), propósito/irreversibilidad, segundo enlace FUNDING.
32. **i18n ES**: sí en fases tras dominio/lanzamiento EN; /es/ mínimo hubs+top50, hreflang correcto, riesgo alterar cifras; mantenimiento +30–50%.

## P2 — Futuro
33. Badge/embed SVG verificado (tras metodología+veredicto en ficha+dominio; nunca vender badge), claim/reconfirm proveedores.
34. Producto de datos: /data/ + CSV + DATA.md + schema.json + CITATION.cff; API estática /api/v1 + OpenAPI; MCP remoto Worker 5 tools + registry; HF primero, Zenodo DOI paralelo, Kaggle si CC BY.
35. Mantenimiento: 12.500 valores, decaimiento 10–20%/año (63–125 entradas), triage flags es el cuello (1%/día cosmético = 1–1,5h/día); diff-based triage + LLM clasificador + tiers re-verificación; presupuesto 3–6 h/semana sin automatizar.
36. Riesgos: bus factor 1, concentración GitHub/Cloudflare, workflow auto-disable 60 días, legal bajo (scraping educado, marcas nominativas), dataset espejos como backup.
37. Plan 30 días: semana1 confianza+medición+dominio; semana2 datos+RSS; semana3 badge+sponsor outreach 20–30; semana4 estadísticas+alternativas+lanzamiento. Metas medibles en grupo L.

## Decisiones que necesitan a Alain
Dominio sí/no y cuál (y nombre ante colisión) · identidad pública mantenedor en metodología · precio piloto sponsor 19–49 · licencia dataset CC BY vs CC0 vs MIT.
