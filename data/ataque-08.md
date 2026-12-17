# Ataque 08 — Feed de cambios (15), hubs /best/ (16), páginas de servicio (17), arquitectura/enlazado interno (39)

Método: páginas en vivo (`/changes/`, `/best/free-llm-apis/`, `/services/groq/`, crawleadas 2026-12-17) + `scripts/gen_pages.py` (36 líneas, genera las 627+6+1 páginas) + conteos sobre `data/services.json` (627) y `data/changes.json` (29). Sin cambios de código.

**Veredicto en una frase:** las tres plantillas son volcados de datos sin capa editorial — el feed está desordenado y sin enlaces, los hubs prometen "best" sin ranking ni criterio y cortan el texto a media palabra, y las páginas de servicio son callejones sin salida; encima, 423 de 627 servicios (67%) no pertenecen a ningún hub y la home no enlaza ni a `/best/` ni a `/changes/`, así que la arquitectura solo existe en el sitemap.

---

## 15 · Feed de cambios `/changes/`

### 15.1 CRÍTICA — No está ordenado por fecha (ni en la página ni en la home)
Evidencia en vivo, orden literal: `2026-12-18 Mem → 2026-10-31 Visily → 2026-09-30 → 2026-09-01 → 2026-07-01 Gumloop → 2026-12-28 Inception → 2026-12-22 Chroma → 2026-11-23 → … → 2026-12-14 Groq` (el recorte más importante, enterrado en la posición 22 de 29). Causa: `gen_pages.py` itera `changes` en orden de archivo, sin `sort`. La home agrava el daño: `site/app.js` hace `ch.slice(0,10)` sobre el mismo array sin ordenar, así que "Recent changes" muestra cierres de julio–octubre y **oculta** el recorte de Groq (2026-12-14) y los de Mistral/Hugging Face.
Fix: ordenar desc por fecha en el generador y en `app.js` (o pre-ordenar `site/data/changes.json` al generarlo). Una línea; es el fallo más visible del sitio porque contradice la promesa "radar".

### 15.2 ALTA — Fechas futuras presentadas como hechos pasados
3 de 29 entradas son posteriores a hoy (2026-12-17): Mem 2026-12-18, Chroma 2026-12-22, Inception 2026-12-28, renderizadas igual que un cierre ya ocurrido ("Cloud service closing; reads until 2026-12-22"). Un radar debería destacarlas como "upcoming / actúa antes de", que además es el contenido más accionable.
Fix: sección o insignia "Upcoming" para `date > hoy`; el resto "Already happened".

### 15.3 ALTA — Cero enlaces: ni al servicio ni a la fuente
La página no contiene ni un solo enlace interno ni externo (solo el logo a `/` y el footer). Sin embargo `changes.json` trae `source_url` en las 29 entradas y el generador lo descarta. 20 de 29 nombres coinciden exactamente con un servicio del dataset (Groq, Fly.io, Tavily, Ideogram…) y podrían enlazar a `/services/<id>/`; los otros 9 (Youper, Stability AI, Remove.bg, Lemon Squeezy, CockroachDB, Strapi Cloud, Mistral, Hugging Face, Inception Mercury API) no coinciden por nombre y quedarían sin destino — señal de que falta un campo `service_id` en el esquema.
Fix: añadir `service_id` a `changes.json`, enlazar nombre→ficha y añadir "source" por entrada. Sin fuente, el feed pide confianza ciega justo donde el sitio presume de verificación.

### 15.4 MEDIA — Mezcla tipos incompatibles sin etiqueta ni filtro
En la misma lista, con el mismo estilo `.change` (borde ámbar de aviso para todo): cierres totales (Visily), recortes (Groq 1.000→100), una **mejora** (Clerk 10.000→50.000, última fila, con borde de alarma) y ruido interno del bot: 4 entradas "Official pricing page changed — limits flagged for re-verification" (Fly.io, Tavily, SambaNova, OpenRouter, 2026-12-17). Eso último es jerga de pipeline, no un cambio para el usuario: no dice qué cambió ni si el límite subió o bajó, y diluye los recortes reales.
Fix: campo `type` (shutdown/cut/increase/verify) con color e icono por tipo y filtro; las entradas "verify" o se resuelven antes de publicar o van a una nota menor, nunca al mismo nivel que un cierre.

### 15.5 MEDIA — Sin contexto ni jerarquía
Sin párrafo introductorio (qué se vigila, cada cuánto, desde cuándo), sin agrupar por mes, fechas ISO crudas `2026-12-14` en vez de "14 dic 2026 · hace 3 días", título hardcodeado "Free tier changes 2026" (caducará el 1 de enero y ya excluye mentalmente 2027, cuando Mem cierra el 2027-01-15). Tampoco hay anclas por entrada (`#groq-2026-12-14`) para compartir un cambio concreto, que es justo lo que se comparte en redes.
Fix: intro de 2 líneas, grupos por mes, fecha humana + relativa, `id` ancla por entrada, título sin año o dinámico.

---

## 16 · Hubs `/best/` (6 páginas: chatbots 48, imágenes 48, música 16, vídeo 28, escritura 71, LLM APIs 60)

### 16.1 CRÍTICA — Texto cortado a media palabra, sin elipsis
El generador hace `free_tier[:140]` a cuchillo. En vivo en `/best/free-llm-apis/`: "…per organizatio", "CLI includ", "No Devin Cloud sess", "adverti", "purchas", "image ge", "also bri", "no inclu", "Softr b", "rolli". Afecta a ~180 de los 271 ítems de hubs. Es el defecto que más "barato" hace parecer el sitio y está en la primera pantalla de cada hub.
Fix: cortar en el último espacio antes de 140 y añadir "…", o mejor: campo corto curado `free_tier_short` (el límite es el dato que el usuario compara; merece redacción, no tijera).

### 16.2 ALTA — "Best" sin ranking, criterio ni explicación
El orden es: `frontier` primero y después orden de inserción en el dataset (`sort` de un solo bit). En el hub LLM, 29 de 60 no tienen `quality_tier` (515 de 627 en todo el dataset carecen de él), así que la mitad de la lista está en orden arbitrario de archivo: Voyage AI (embeddings) aparece 2º, por encima de Groq y OpenRouter; Perplexity API ("some accounts receive a credit, amount unpublished") va 10º. Ningún hub explica cómo se ordena, qué significa "real free tier" ni cuándo se verificó cada uno. Una página `/best/` sin metodología es una lista, no una recomendación, y Google/usuarios la tratan como tal.
Fix: intro con criterio (orden = calidad del modelo gratis + generosidad del límite, verificado en fecha X), numeración visible 1..N, y completar `quality_tier` o usar un score derivado (benchmark + límite) para ordenar de verdad.

### 16.3 ALTA — Contaminación de categoría: el hub no es lo que dice el título
`/best/free-llm-apis/` ("Free LLM & coding APIs") incluye Mailgun y Loops (email), Weaviate y Zilliz (bases vectoriales), Reka (visión), Voyage/Jina (embeddings/búsqueda), Softr/Base44/Emergent (app builders). Causa: el hub se define por `use_cases ∋ code`, no por categoría; de los 60, solo 23 son `llm-api` y 30 `ai-coding`. Quien busca una API LLM gratuita se encuentra un directorio generalista disfrazado.
Fix: definir hubs por `category` (+ sub-hubs), o renombrar honestamente ("Free AI coding & API tools") y separar LLM APIs de coding tools, que son dos intenciones de búsqueda distintas metidas en una URL.

### 16.4 MEDIA — Lista plana ilegible a esa escala
71 ítems en escritura, 60 en LLM: una columna de cajas `.change` (clase reutilizada del feed, con borde ámbar de aviso en cada servicio — semántica visual equivocada) sin buscador, filtro (API/app, sin tarjeta), orden alternativo, tabla comparativa ni badges. Faltan en cada ítem los datos que deciden: acceso (api/app), `paid_from`, fecha de verificación, si exige tarjeta. Comparar dos opciones obliga a abrir dos fichas y memorizar.
Fix: reutilizar el componente tarjeta de la home o una tabla (nombre | límite gratis | acceso | pago desde | verificado); filtros mínimos por acceso; quitar el borde ámbar.

### 16.5 MEDIA — Lo desplegado va por detrás del repo
En vivo el hub LLM lista 56 servicios; el HTML local generado lista 60 (faltan en vivo p. ej. Alibaba Qwen, Google Jules, Inception Labs, Alibaba…). `gen_pages.py` no aparece referenciado en `.github/` ni en scripts: regenerar y desplegar es manual, así que hubs/fichas/sitemap pueden quedar viejos sin que nada avise — veneno para un sitio cuyo valor es estar al día.
Fix: paso en CI/deploy que ejecute el generador y falle si `site/` difiere de lo generado.

---

## 17 · Páginas de servicio `/services/<id>/` (627)

### 17.1 CRÍTICA — Callejón sin salida: ningún enlace interno de salida
Cada ficha enlaza solo a `/` (cabecera), a la fuente oficial y a "Visit X". No hay breadcrumb (Inicio › categoría › servicio), no enlaza al hub al que pertenece, ni a alternativas similares, ni a cambios que le afectan (la ficha de Groq menciona el recorte en Notes pero no enlaza al feed; el feed tampoco enlaza a Groq). Quien aterriza desde Google en una ficha — el tráfico que estas 627 páginas existen para captar — no tiene ningún siguiente paso dentro del sitio salvo volver a la home y empezar de cero.
Fix: breadcrumb con categoría/hub, bloque "Alternatives with a free tier" (misma categoría, 4–6), y "Recent changes" si el servicio aparece en `changes.json`.

### 17.2 ALTA — 164 fichas "free tier" de servicios sin free tier, sin distintivo
164 de 627 (26%) tienen `has_free_tier=false` y aun así su H1 dice "X free tier" y su title "X free tier, models & benchmark" (Cerebras, OpenAI API: "Free tier: No free tier"; GitHub Models, retirado en julio, sigue con ficha indistinguible de una viva). Es defendible como registro histórico, pero sin un banner "No free tier / removed on <fecha>" en la parte superior engaña al que llega de Google y compite en el sitemap con el mismo peso que las vivas.
Fix: banner de estado según `has_free_tier` (y fecha de retirada si consta), title distinto ("X pricing — no free tier"), y enlazar esas fichas al cambio correspondiente.

### 17.3 ALTA — Plantilla única para datos desiguales: fichas ricas vs. fichas esqueleto
Solo 112 servicios tienen `free_models`/`benchmark`/`best_for`/`regions`; 473 fichas (75%) muestran ≤5 filas y 130 solo 4 (Free tier, Access, Specialty, Notes). El title promete "models & benchmark" en las 627 aunque 515 no tengan benchmark. Y dos filas son ruido de base de datos crudo: `Access: api`, `Specialty: specialist` (543 de 627 dicen "specialist": no informa de nada). La meta description es solo el tagline (~47 caracteres: "Very fast hosted open-model inference"), sin el límite gratuito, que es lo que el usuario busca y lo que haría clicable el resultado.
Fix: title/description generados desde los datos reales (incluir el límite: "Groq free tier: 100 req/day…"), traducir `access_type` a texto humano ("API", "Web app", "API + app"), eliminar la fila Specialty o sustituirla por categoría, y no prometer benchmark donde no hay.

### 17.4 MEDIA — La tabla como único componente, sin jerarquía de decisión
Todo es una tabla clave-valor de 14px: el límite gratuito (el dato principal) pesa lo mismo que "Context window"; no hay resumen tipo veredicto ("¿Merece la pena? Para quién"), ni CTA diferenciado (Visit vs. Source son dos enlaces de texto en la misma línea final, junto a "Verified 2026-12-17"), ni fecha de verificación visible arriba. Todas las fichas dicen verificadas el mismo día (2026-12-17 en las 627), lo que a la larga parecerá fecha de generación, no de verificación.
Fix: bloque superior con límite + acceso + verificado + botón Visit; tabla debajo para el detalle; `verified_at` real por servicio cuando el bot re-verifique.

### 17.5 BAJA — Sin identidad visual del servicio
Ni logo/favicon del servicio, ni categoría, ni insignias: 627 páginas tipográficamente idénticas. (El frente 34 cubre logos en general; aquí importa porque la ficha es la landing de Google y no se distingue de un volcado.)

---

## 39 · Arquitectura de información y enlazado interno

### 39.1 CRÍTICA — La home no enlaza a hubs ni al feed: la arquitectura es invisible
`site/index.html` no contiene ningún enlace a `/best/*` ni a `/changes/` (verificado por grep; `app.js` solo enlaza tarjetas→ficha y carga cambios por JSON sin enlazar a la página del feed). Las únicas vías a hubs/feed son el sitemap y teclear la URL. Es decir: las 7 páginas pensadas para SEO y descubrimiento no reciben ni un enlace interno desde la página con más autoridad, y el usuario humano nunca las encuentra.
Fix: nav en cabecera (Best free AI tools ▾ / Changes / GitHub) + sección de hubs en la home + "See all changes →" bajo Recent changes.

### 39.2 CRÍTICA — 67% del catálogo fuera de todo hub
Solo 204 de 627 servicios aparecen en algún hub; 423 quedan huérfanos de navegación temática (solo alcanzables por buscador de la home o sitemap). 116 ni siquiera tienen `use_cases`. Y hay demanda sin hub: research (60 con free tier, tantos como el hub LLM), data (35), voice (29), productivity (27), study (27), design (25), meetings (22), marketing (21), automation (19), agents (16) — mientras música tiene hub con 16. Las 56 categorías tampoco tienen página. El mapa del sitio refleja 6 intuiciones iniciales, no el catálogo real de 627.
Fix: hubs generados desde `use_cases`/`category` con umbral (≥8 servicios con free tier → hub), enlazados desde home y desde cada ficha; completar `use_cases` en los 116.

### 39.3 ALTA — Grafo de enlaces de una sola dirección y un solo nivel
Home → ficha (vía JS, invisible para crawlers sin render), hub → ficha, y nada más: ficha ↛ hub, ficha ↛ ficha, cambios ↛ ficha, home ↛ hub/cambios. Sin breadcrumbs en ninguna plantilla generada. Resultado: PageRank interno concentrado en la home, fichas sin contexto y hubs sin autoridad entrante.
Fix: el paquete 17.1 + 39.1; además, enlaces a fichas en HTML estático (hubs ya lo hacen; la home depende de JS).

### 39.4 MEDIA — Sitemap plano y sin señales de frescura
635 URLs sin `lastmod`, `priority` ni `changefreq`: las 164 fichas sin free tier y los servicios retirados pesan igual que los hubs y que Groq recién recortado. Para un sitio que vende frescura, `lastmod = verified_at` por ficha y fecha del último cambio para `/changes/` es señal gratuita.
Fix: emitir `lastmod` desde los datos; bajar prioridad (o excluir) fichas retiradas.

### 39.5 MEDIA — Taxonomía inconsistente entre URL, título y datos
Slug `free-llm-apis` ≠ título "Free LLM & coding APIs" ≠ contenido (incluye email y vector DBs, 16.3); `use_cases` mezcla tareas (write, code) con dominios (finance, legal) y `category` mezcla `image`/`ai-image-editing`, `video`/`ai-video`, `chat` (2) con 88 servicios de use_case chat. Sin una taxonomía única, cada hub nuevo heredará la contaminación.
Fix: decidir un eje (categoría para hubs, use_cases para filtros/búsqueda) y normalizar valores antes de crear más hubs.

### 39.6 BAJA — Plantillas generadas sin los elementos de la home
Las páginas generadas no tienen favicon, ni OG/meta social, ni el buscador, ni tema oscuro heredado más allá de `styles.css` compartido; la cabecera es un enlace "← Free Tier Radar" con estilo inline. Se sienten como otro sitio (detalle en frentes 23/26/27; aquí cuenta como ruptura de arquitectura percibida).

---

## Orden de arreglo sugerido (impacto/esfuerzo)
1. **Ordenar cambios** desc en generador + home (15.1) — una línea, arregla la promesa central.
2. **Nav + enlaces home→hubs/cambios** (39.1) y **breadcrumb/alternativas en fichas** (17.1) — convierte 635 páginas sueltas en un sitio.
3. **Corte de texto con elipsis** en hubs (16.1) y **enlaces+fuente en el feed** (15.3).
4. **Banner "no free tier"** (17.2) y **title/description desde el límite real** (17.3).
5. **Hubs desde datos** con umbral + criterio de orden publicado (39.2, 16.2, 16.3).
6. Generador en CI (16.5), `lastmod` en sitemap (39.4), tipos de cambio (15.4).
