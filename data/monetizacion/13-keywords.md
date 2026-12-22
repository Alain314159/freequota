# 13 — Keywords priorizadas desde el dataset (sin volúmenes inventados)

Fecha: 2026-12-22. Revisor 13/50 (reintento). Solo lectura de
`data/services.json` (628 servicios, 462 con free tier, 166 sin free tier) y
del inventario de páginas en `site/` (6 hubs `best/` EN + 6 ES, 20
`alternatives/`, 15 `compare/`, 628 fichas). Sin tocar código, sin gastar,
sin cuentas, sin publicar. **No hay en el repo Search Console, ni datos de
consultas, ni ninguna herramienta de volumen**: por tanto este informe no
afirma volúmenes, dificultad ni posiciones de ninguna keyword. La prioridad
es de **oferta verificable** (qué puede responder FreeQuota hoy con datos
propios mejor que una lista genérica), no de demanda medida. Cuando exista
Search Console, esta lista se reordena con impresiones reales (ver §7).

## Método de priorización (transparente y reproducible)

Cada clúster se puntúa solo con campos del dataset, contados el 2026-12-22:

1. **Masa gratis**: servicios con `has_free_tier=true` en la categoría.
2. **Diferenciador defendible**: cuántos confirman `card_required=false`
   (250/462 en total; en 201 gratis la tarjeta consta como desconocida y
   **no** se puede prometer «sin tarjeta» para ellos) y cuántos tienen
   `expires="never"` (289/462; 164 cumplen ambas cosas).
3. **Hueco**: si ya existe página que capture la intención (hub/alt/compare)
   o no. Crear donde no hay nada > optimizar donde ya hay.
4. **Intención monetizable**: la consulta implica elegir herramienta para
   usarla (donación plausible, sponsor/afiliación futura plausible) frente a
   curiosidad pura. Es un juicio cualitativo, marcado como tal.

Lo que **no** se usa: volumen de búsqueda, CPC, dificultad, tendencias.
Ninguna cifra de ese tipo aparece abajo porque ninguna se midió.

## P0 — Optimizar lo que ya existe (la intención ya tiene página)

### P0.1 `free llm api` / `free ai api` — hub `/best/free-llm-apis/`
- Oferta: categoría `llm-api` 52 servicios, 24 gratis, 12 sin tarjeta
  confirmado, solo 3 con `expires="never"` (la mayoría resetea o caduca:
  ese matiz es contenido, no defecto). El hub mezcla además `ai-coding`
  (54 gratis en total según su meta description).
- Variantes que la misma página debe cubrir en H2/texto, no en páginas
  nuevas: `free llm api no credit card` (12 confirmados: Gemini API,
  OpenRouter, NVIDIA NIM, Nebius…), `free ai api keys`, `openrouter free
  models`, `gemini api free tier limits` (ficha), `free openai api
  alternative` (ya hay `alternatives/openai-api`).
- Riesgo: es la query más competida del nicho por definición (todo
  directorio la persigue); sin datos de demanda no se promete nada. Se
  defiende con lo que otros no verifican: tarjeta, caducidad, fecha de
  verificación por fila.

### P0.2 `free ai coding tools` — hoy diluida dentro del hub LLM
- Oferta: `ai-coding` es la categoría con más gratis del dataset:
  37 servicios, **30 gratis**, 10 sin tarjeta confirmado, 20 con tarjeta
  desconocida (rellenar ese campo es requisito antes de prometer «sin
  tarjeta» aquí). Nombres con `quality_tier` alto y gratis: Muse
  Free, Cursor, Windsurf, Lovable, Trae, JetBrains AI Assistant.
- Acción keyword: separar hub propio `free-ai-coding-tools` (ya sugerido
  por el revisor 12) y dejar el hub LLM solo para APIs. Una página, una
  intención: «api» (developer que integra) ≠ «coding tool» (developer que
  programa). Es el hueco P0 más claro: masa máxima, página inexistente.

### P0.3 Fichas: `[servicio] free tier` / `[servicio] free plan limits`
- 628 fichas ya tituladas «X free tier» (verificado en muestra). Es la
  cola larga natural del dataset y la intención con mejor encaje: quien
  busca el límite exacto de un servicio concreto es quien más valora la
  verificación con fecha. Prioridad interna: los 166 **sin** free tier
  («does X have a free tier» / «X free alternative») porque la respuesta
  honesta «no, y estas son las alternativas gratis verificadas» es
  contenido que el propio servicio no publica. Ya existen alternatives de
  Midjourney, Notion AI y OpenAI API (sin free tier); faltan de otros
  nombres sin gratis con `quality_tier` alto: Anthropic API, Together AI,
  Fireworks AI, Ideogram, FLUX API, AssemblyAI, PlayHT.
- Modificadores por ficha solo donde el dato consta: `no credit card`
  (293 servicios con `card_required=false` en total), `commercial use`
  (solo 54 fichas lo conocen: 32 sí / 22 no — no generalizar),
  `without watermark` (solo 34 lo conocen: 24 sí / 10 no). Publicar el
  modificador donde el campo es `null` sería inventar el dato.

### P0.4 `free ai chatbots` / `free ai image generators` / `free ai video generators` / `free ai writing tools` / `free ai music generators`
- Hubs existentes. Oferta tras ellos: `ai-app` 22 gratis (chatbots),
  `image`+`ai-image-editing` 15+16 gratis, `ai-video`+`video` 17+11,
  `ai-writing` 10, `music-audio`+parte de `ai-audio` (el más flojo:
  5 gratis en `music-audio`). No crear variantes (`best free ai image
  generator` etc.) como páginas: son la misma intención, van como H2.
- Matiz de oferta: en imagen/video el modificador con dato propio es
  `without watermark` y `commercial use`, pero la cobertura de esos campos
  es baja (34 y 54 fichas en todo el dataset): primero completar datos en
  los miembros del hub, después titular con el modificador.

## P1 — Hubs nuevos con masa y hueco (orden = masa gratis × diferenciador)

| # | Keyword principal | Gratis / total | Sin tarjeta confirmado | `never` expira | Nota de oferta |
|---|---|---|---|---|---|
| 1 | `free ai tools for students` / `free ai study tools` | 27/29 (`ai-education`) | 14 | 22 | Mayor masa sin hub; Khanmigo, Duolingo, Quizlet, Photomath, Elicit, Consensus. Intención de uso diario, retorno alto; monetización débil (estudiantes) pero tráfico y enlaces. |
| 2 | `free text to speech` + `free speech to text api` | 16/19 (`speech`) | 9 | 3 | Dos intenciones distintas en una categoría: TTS (ElevenLabs, Cartesia, Google TTS, Polly) y STT/transcripción (Deepgram, Gladia, Speechmatics, Otter). Separar o H2 claros; no mezclar con `ai-audio`. |
| 3 | `free website builder` / `free ai design tools` | 19/26 (`ai-design`) | 14 | 18 | Framer, Webflow, Uizard, Relume, Adobe Express. «Website builder» y «design tools» son intenciones distintas dentro de la categoría: curar sublistas, no volcar los 19. |
| 4 | `free hosting` / `free web hosting for developers` | 14/15 (`hosting`) | 7 | 7 | Cloudflare Pages/Workers, Vercel, Netlify, Render, Railway, Oracle Always Free. Intención dev clásica; ya hay `compare/vercel-vs-netlify` y `alternatives/vercel` que enlazar. |
| 5 | `free database` / `free postgres hosting` | 13/14 (`database`) | 11 | 10 | Mejor ratio sin-tarjeta del dataset. Supabase, Neon, Turso, MongoDB Atlas, Firebase, Upstash. Sub-intención vectorial: Pinecone, Qdrant (enlaza con embeddings). |
| 6 | `free search api` / `free web search api for llm` | 11/13 (`search-api`) | 7 | 1 | Tavily, Exa, Brave, Serper, SerpApi, Algolia. Nicho pequeño pero intención dev pura y casi sin caducidad «never»: el límite/reset es el contenido. |
| 7 | `free ai agents` / `free ai automation tools` | 14/21 (`ai-agents`) | 2 | 10 | Masa sí, diferenciador no: solo 2 sin tarjeta confirmado y 12 desconocidos. No titular «sin tarjeta» hasta rellenar el campo. Manus, Genspark, n8n, Dify, Flowise. |
| 8 | `free web scraping api` | 7/8 (`scraping`) | 7 | 4 | Único clúster con 100 % sin tarjeta confirmado entre los gratis. Pequeño pero promesa totalmente defendible. |
| 9 | `free embeddings api` | 6/7 (`embeddings`) | 4 | 1 | Voyage, Jina, Weaviate, Zilliz. Demasiado pequeño para hub solo; sección dentro de database/LLM o página combinada «free rag stack» (embeddings + vector DB + search API: 6+13+11 gratis que se solapan en intención). |

Regla de corte propuesta (de oferta, no de demanda): hub nuevo solo con
≥10 gratis relevantes curados y campos de decisión (tarjeta/caducidad)
conocidos en la mayoría. Con esa regla, 1–6 entran, 7 entra sin promesa de
tarjeta, 8–9 quedan como secciones/combinada.

## P2 — Cola larga programática con dato propio (sin páginas nuevas en masa)

Plantillas que las fichas/hubs existentes pueden absorber en título, H2 o
FAQ, siempre condicionadas a que el campo conste:

- `[servicio] free tier limits 2026` — el año solo si `verified_at` es del
  año en curso; el bot re-verifica a diario, la fecha visible es la prueba.
- `[servicio] vs [servicio] free tier` — solo pares ya comparados (15) o
  con ambos `quality_tier` conocido; no generar pares en masa (revisor 12:
  thin/duplicado).
- `alternatives to [servicio sin free tier]` — ver P0.3; es la plantilla
  con mejor encaje oferta/intención de todo el sitio.
- `free [categoría] no credit card` — solo clústeres con ≥5 confirmados:
  database (11), education (14), design (14), llm-api (12), ai-coding
  (10), speech (9), scraping (7), search-api (7), hosting (7).
- `free [categoría] commercial use` / `without watermark` — bloqueadas por
  cobertura de datos (54 y 34 fichas); desbloquear = completar campos en
  miembros de hub, no escribir páginas.

## Español (ES)

- Existen 6 hubs ES espejo de los EN y ninguna ficha ES. Sin datos de
  demanda ES no se prioriza expandir: mantener los 6, y si se crea hub
  nuevo EN de P1, su espejo ES solo cuando el EN demuestre impresiones en
  Search Console. Keywords ES equivalentes a las P0/P1 (`api de ia
  gratuita sin tarjeta`, `herramientas de ia gratis para estudiantes`,
  `texto a voz gratis`, `hosting gratuito`) quedan registradas como
  candidatas, **sin afirmar volumen**: la ventaja ES es competencia
  presumiblemente menor, pero eso es una hipótesis, no una medición.

## Qué NO perseguir (con motivo de oferta, no de demanda)

- `free ai` / `free ai tools` a secas como página: intención difusa, la
  home ya la cubre; una página más compite con la home.
- Keywords de servicios no presentes en el dataset o sin verificar:
  capturarlas exigiría inventar la respuesta.
- Modificadores sin dato (`unlimited`, `no sign up`, `commercial use`
  general): el dataset no los respalda en masa; «unlimited» además suele
  ser falso en free tiers con reset. Prometerlos rompe la propuesta de
  valor (verificado) que justifica donación/sponsor.
- Páginas por cada `use_case` (write 58 gratis, research 61, data 61…):
  los `use_cases` se solapan entre sí y con las categorías; generar 40
  hubs de use_case duplicaría los de categoría. Solo `study` (29 gratis)
  y `code` justifican página, y ya están en P1.1/P0.2 vía categoría.

## Validación gratuita pendiente (necesita sí de Alain)

1. **Search Console** (cuenta Google existente, 0 €): impresiones/CTR por
   página y consulta. Es la única fuente que convierte esta priorización
   de oferta en priorización de demanda. Sin ella, todo lo anterior es
   hipótesis ordenada, no evidencia de tráfico.
2. Con 4–8 semanas de GSC: reordenar P1 por impresiones reales, detectar
   consultas con impresiones y CTR bajo (título/meta), y consultas que
   aterrizan en página equivocada (canibalización hub vs ficha).
3. No comprar herramientas de keywords ni volúmenes de terceros: gasto no
   autorizado y, a 52 pageviews, GSC da la señal que importa (la propia).

## Resumen accionable

1. Separar `free ai coding tools` del hub LLM (30 gratis, hueco total).
2. Alternatives de nombres sin free tier con calidad alta (Anthropic API,
   Ideogram, AssemblyAI, PlayHT…) sobre la plantilla existente.
3. Hubs P1 en orden: estudiantes → TTS/STT → website builder/design →
   hosting → database → search API, con la regla ≥10 gratis curados.
4. Completar `card_required` en ai-coding (20 desconocidos) y
   `commercial_use_free`/`watermark_free` en miembros de hub antes de
   titular con esos modificadores.
5. GSC con sí de Alain para validar; hasta entonces, ninguna keyword de
   esta lista lleva volumen porque ninguno se midió.

Impacto/esfuerzo: todo lo anterior es contenido sobre datos ya verificados
(esfuerzo bajo-medio en el generador, cuando se autorice tocar código);
el impacto en tráfico es **desconocido** sin GSC y no se estima aquí.
Necesita sí de Alain: cualquier creación de páginas, y el alta en
Search Console con su cuenta.
