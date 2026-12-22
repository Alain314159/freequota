# 12 — SEO: hubs / alternatives / compare, calidad y enlazado interno

Fecha: 2026-12-22. Alcance: solo lectura del repo (sin código, gasto ni publicación).
Método: conteo sobre el HTML generado en `site/` (palabras = texto visible incl.
nav/footer), grafo de enlaces internos estáticos y lectura de `scripts/gen_pages.py`
y `data/services.json` (628 servicios, 462 con free tier). Sin datos de Search
Console ni tráfico por página en el repo: nada de esto prueba indexación ni
posiciones; con 52 pageviews totales, el riesgo es de *no despegar*, no de sanción.

## Inventario

| Tipo | Páginas | Palabras (min/med/max) | Enlaces internos entrantes (mediana) |
|---|---|---|---|
| `/best/` hubs EN | 6 | 338 / 735 / 1.968 | 38 |
| `/es/best/` hubs ES | 6 + landing | 441 / 883 / 2.297 | 2 |
| `/alternatives/` | 20 + índice | 404 / 432 / 509 | 3 |
| `/compare/` | 15 + índice | 301 / 500 / 654 | 3 |
| `/services/` (contexto) | 628 | 162 / 270 / 503 | 3 (135 con 0 estáticos) |

Bien resuelto: canonical, OG/Twitter, hreflang EN↔ES en hubs, robots abierto,
sitemap con 683 URLs, títulos y meta descripciones únicos (0 duplicados en los
tres tipos), breadcrumb visible en alternatives/compare/service. Mal: sin datos
estructurados en hubs/alternatives/compare (0 `ItemList`/`FAQPage`/
`BreadcrumbList`), casi sin H2 (hubs: 1 y solo si hay sección «sin free tier»;
compare: 0), y `lastmod` idéntico (2026-12-19) para todo hub/alt/compare —
señal de frescura diluida. Detalle ajeno pero visible: `/changes/` lleva
`lastmod` 2026-12-28, fecha futura.

## Veredicto thin-page

No es thin por conteo de palabras; es thin por **valor editorial único**:

- **Hubs**: una intro plantilla de ~35 palabras + filas que son el campo
  `free_tier` truncado a 140 caracteres, copiado de la ficha del servicio. Sin
  criterios de selección por hub, sin fecha de verificación en la página, sin
  columnas de decisión (tarjeta, uso comercial, marca de agua, «best for»)
  pese a existir en el dataset (`card_required` en 332/628,
  `commercial_use_free` 54, `watermark_free` 34, `best_for` 113). El slug dice
  «best» pero el orden es free-first → `quality_tier` → alfabético, y la
  cobertura de `quality_tier` es baja: imagen 5/45, música 3/13, escritura
  5/20, video 12/36, chatbots 11/19, LLM 43/89. La cola alfabética sin puntuar
  no es un ranking «best» defendible ante el usuario ni ante Google.
- **Alternatives**: el tipo más débil. 19/20 páginas <500 palabras; ~70 son
  boilerplate idéntico de metodología y el resto 12 filas truncadas a 180
  caracteres. Peor: **casi duplicadas entre sí**. La similitud Jaccard de la
  lista de 12 es 0,85 (11/12 compartidos) en todo el clúster chatbots
  (ChatGPT/Claude/Gemini/Perplexity/DeepSeek/Kimi/Notion) y en
  Midjourney↔Leonardo y Groq↔OpenAI API. Google puede indexar una y filtrar
  el resto como duplicadas; el usuario ve la misma lista con otro título.
- **Compare**: el tipo más sólido (11–21 filas de datos reales, fecha de
  verificación, enlaces salientes «Visit»). Pero intro idéntica en las 15, sin
  resumen de diferencias ni «para quién gana cada uno», y filas de relleno
  cuando ambos coinciden (Category/Use cases/Specialty) o con «—» (Figma vs
  Canva: 9 celdas vacías; ElevenLabs vs PlayHT: 5). Vercel vs Netlify y
  Supabase vs Firebase bajan a 301/338 palabras y 11 filas: son las más thin.

## Calidad/relevancia: el problema real es el matching, no la longitud

`alternatives()` empareja por use_cases/categoría sin curaduría, y se nota:

- **Notion AI** → alternativas = chatbots (Poe, Claude, DeepSeek…), no
  herramientas de notas/productividad. Intención de búsqueda fallida.
- **Figma** → Speechify, Adobe Podcast, Airtable, Asana, Cal.com (entran por
  «productivity»). **Canva** → Chromatic (testing visual) y DatoCMS.
- **Midjourney/Leonardo** → Cloudinary e ImageKit (infra de imagen, no
  generadores; el hub de imagen sí los excluye, alternatives no).
- **Runway** → Daily y LiveKit (infra de video en tiempo real).
  **ElevenLabs** mezcla TTS con transcripción/reuniones (Otter, Fireflies).
  **Suno** incluye Krisp (supresión de ruido, y encima sin free tier).
- Hubs con intención diluida: «Free LLM & coding APIs» (89 miembros, 54
  gratis) mezcla APIs con IDEs y app builders (Cursor, Lovable, v0, Bolt);
  «image generators» incluye editores/fondos/headshots; «video generators»,
  avatares y clipping (HeyGen, Opus Clip); «music generators», separación de
  stems (LALAL.AI, Moises); «writing tools», detectores y gramática. La
  amplitud da cobertura pero debilita la promesa del título.
- Los hubs ES son traducción parcial honesta (declarada en página), pero las
  filas siguen en inglés: riesgo de página «traducida a medias» para queries
  ES, y solo reciben 2 enlaces internos cada uno.

Esto es exactamente el patrón que los sistemas de contenido útil penalizan en
agregado (páginas programáticas sin valor añadido), aunque a esta escala
(41 páginas) lo probable no es una penalización sino no indexar/no rankear.

## Enlazado interno

- La home enlaza solo **4 de 6 hubs** (faltan writing y chatbots) y **ningún**
  índice de alternatives ni compare; el enlace visible a `/es/` tampoco está
  (solo hreflang). Profundidad estática desde home: hubs enlazados 1, writing/
  chatbots 3, alternatives 3–5, compare 4–5. Los índices `/alternatives/` y
  `/compare/` solo reciben enlaces de los breadcrumbs de sus propias hijas:
  clúster circular sin entrada desde el resto del sitio.
- **Los clústeres no se cruzan**: hubs → solo servicios (0 enlaces a hubs
  hermanos, alternatives o compare); alternatives → servicio + compare si
  existe, pero no a su hub; compare → servicio + alternatives si el sujeto
  está en el top-20, pero no a su hub; las 628 fichas de servicio enlazan a
  su hub solo si están en uno (222/628 = 35%), a alternatives solo en 20
  casos y a compare **en ninguno** — ni siquiera los sujetos comparados.
  Resultado: `google-gemini-api-vs-openrouter-free` tiene 1 solo enlace
  entrante (el índice); la mediana de alternatives/compare es 3.
- 135 fichas con 0 enlaces entrantes estáticos y 210 inalcanzables en el
  grafo estático. Matiz: la home renderiza tarjetas vía JS (`app.js`) que
  enlazan a cada `/services/…/`, así que hay descubrimiento si Google
  renderiza; pero 628 enlaces desde una página diluyen y no dan relevancia
  temática. El enlazado temático real cubre solo el 35% del catálogo.
- Anchor text: en hubs, solo el nombre del servicio (correcto pero sin
  contexto); en alternatives/compare, descriptivo («Alternatives to X») — bien.
- Monetización en estas páginas (las de mayor intención): **sin CTA de
  donación en el cuerpo** (solo «Sponsor» en footer), y hubs/alternatives ni
  siquiera tienen enlace saliente «Visit» — exigen un clic extra a la ficha.
  Compare sí lo tiene (30 enlaces). Si algún día hay afiliación, estas son
  las páginas, pero hoy ni capturan donación ni salida.

## Qué haría, por impacto/esfuerzo

1. **Arreglar el matching antes de crear páginas** (impacto alto, esfuerzo
   bajo-medio): exclusiones por sujeto como ya hace el hub de imagen
   (Cloudinary/ImageKit/Daily/LiveKit fuera de alternatives), y curaduría
   manual de las 20 listas o ponderar categoría exacta sobre use_case
   genérico («productivity» no debería meter Asana en Figma). Reescribir
   Notion AI con alternativas reales de notas/IA documental. Sin esto, cada
   página nueva multiplica el problema.
2. **Dar a cada hub valor único con datos ya existentes** (alto, bajo):
   tabla con tarjeta/comercial/marca de agua/best-for donde consten,
   3–5 destacados «para quién» usando `best_for`, fecha «verificado» visible,
   H2 por sub-intención (p. ej. en LLM: APIs vs coding), y enlaces a
   alternatives/compare relacionados. Renombrar la promesa si el orden no es
   editorial: o se cura el top, o el título dice «verified free tiers», no
   «best». Corregir de paso «1 further services» (hub música).
3. **Alternatives: diferenciar o fusionar** (alto, medio): en el clúster
   chatbots, cada página necesita ángulo propio (qué pierdes/ganas frente a
   X, límites comparados en tabla, no solo lista) o sobran páginas. Priorizar
   las de intención «sin free tier → alternativa» (Midjourney, Notion,
   OpenAI API), que son las que un buscador realmente teclea.
4. **Compare: resumen de diferencias** (medio, bajo): 3–5 bullets generados
   desde las filas que difieren (tarjeta, expiración, límites, precio) +
   «elige A si…, B si…» desde `best_for`. Quitar filas idénticas de relleno.
5. **Enlazado** (alto, bajo): home → 6 hubs + alternatives + compare + ES
   visible; cada hub → hubs hermanos y sus alternatives/compare; cada ficha
   → su compare/alternatives si existen; alternatives/compare → su hub.
   Objetivo: todo hub/alt/compare a ≤2 clics y ≥5 entrantes temáticos.
6. **CTA en cuerpo** (medio, bajo): bloque breve de apoyo/donación al final
   de hubs/alt/compare y enlace «Visit» en filas de hub/alt. Cualquier
   afiliación futura: solo con divulgación y `rel="sponsored"`.
7. **Expansión solo después de 1–5** (medio, medio): separar «free AI coding
   tools» del hub LLM (ya hay masa: 37 ai-coding) y valorar hubs con datos
   densos ya en el dataset — TTS/voz (19 speech), hosting (15), bases de
   datos (14), search APIs (13). Cada hub nuevo: ≥10 miembros relevantes
   curados y campos de decisión razonablemente cubiertos, o no se crea.
   No generar alternatives/compare en masa para los 628: eso sí sería
   contenido escalado thin.
8. **Medir** (necesario para decidir): Search Console por plantilla
   (indexadas vs descubiertas-no-indexadas, impresiones/CTR por tipo) antes
   de expandir. Hoy no hay esa evidencia en el repo.

## Qué necesita el sí de Alain

- Todo cambio de código/publicación (puntos 1–7) y cualquier CTA de
  donación/afiliación en estas páginas.
- La decisión editorial de fondo: ¿«best» curado a mano (más trabajo, más
  confianza) o listas verificadas sin ranking (honesto con lo que hay)?
- Acceso/lectura de Search Console para el punto 8, si existe propiedad.
- Nada de esto requiere gastar, dominio pago ni publicar fuera del sitio.
