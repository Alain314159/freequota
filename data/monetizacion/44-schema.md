# 44 — Datos estructurados (schema.org) para rich results, sin inventar

Fecha: 2026-12-22. Alcance: revisión de solo lectura del repo
(`site/` completo, `scripts/gen_pages.py`, `data/services.json`,
`README.md`, `LICENSE`) y documentación oficial de Google Search
Central consultada hoy. Sin editar código, sin gasto, sin publicar.
Estado de partida (pizarra): 628 servicios / 462 con free tier,
52 pageviews, 0 donaciones.

## Veredicto en una frase

Para FreeQuota el schema honesto rinde **poco y concreto**: hoy solo
1 de 687 páginas HTML lleva JSON-LD, y de todo el catálogo de rich
results de Google solo tres piezas encajan sin falsear nada —
`BreadcrumbList` (663 páginas ya muestran el breadcrumb visible),
`Dataset` en `/data/` (para Google Dataset Search, no para el
buscador general) y el `WebSite` que ya existe en la home para el
nombre del sitio—. Todo lo demás que un directorio querría
(estrellas, precio 0, FAQ, carrusel de «best») exige reseñas,
ratings o precios que FreeQuota **no tiene**; fabricarlos a partir
de `quality_tier` o de los benchmarks sería spam estructurado y
pondría en riesgo justo el activo que se vende: «verificado, sin
inventar».

Expectativa honesta de monetización: el schema no trae tráfico por
sí solo ni mejora el ranking; como mucho mejora cómo se ve el
resultado en escritorio (breadcrumb) y abre un canal de descubrimiento
de nicho (Dataset Search) que puede traer enlaces y usuarios de
datos. Con 52 pageviews, esto es higiene barata de una tarde, no una
palanca de ingresos. No prometer otra cosa.

## Evidencia: foto del 2026-12-22

| Señal | Dato medido en el repo | Lectura |
|---|---|---|
| Páginas HTML en `site/` | 687 (628 `services/`, 21 `alternatives/`, 16 `compare/`, 7 `es/`, 6 `best/`, resto sueltas) | Superficie grande, generada: el schema se emite desde plantilla o no se emite |
| Páginas con JSON-LD | **1 / 687**: solo `site/index.html`, un `WebSite` mínimo (name, url, description) | No hay nada que «arreglar»: hay que añadir, o decidir no añadir |
| Breadcrumb visible (`aria-label="Breadcrumb"`) | **663 / 687**: 628/628 servicios, 20/21 alternatives, 15/16 compare; 0/6 best, 0/7 es, 0 en about/methodology/changes/data/sponsor/badge | La materia prima del único rich result seguro ya está renderizada y sin marcar |
| FAQ visible | 0 páginas con sección FAQ | `FAQPage` sería marcar contenido que no existe (y el rich result ya no existe, ver abajo) |
| Ratings/reseñas visibles | Ninguna página muestra estrellas, puntuaciones de usuarios ni reseñas con autor | Bloquea `SoftwareApplication`, `Product` y review snippets: todos exigen rating/review real |
| `quality_tier` | Solo 112/628 fichas (frontier/strong/good/basic); 29 de esas 112 son de servicios **sin** free tier | Convertirlo a `aggregateRating` sería inventar una escala y un conteo de reseñas |
| `paid_from` | Texto libre en 522/628 («pay-as-you-go per token…», «$5/month billed yearly») | No es un precio numérico con moneda: no se puede mapear a `offers.price` sin inventar |
| `card_required` | `null` en 296/628 (47 %) | Casi la mitad del catálogo no puede afirmar «sin tarjeta»; un `offers` genérico lo ocultaría |
| `has_free_tier=false` | 166/628 (trial, créditos únicos o tier recortado) | `offers.price: 0` en todas las fichas sería falso en 1 de cada 4 |
| Dataset descargable | `/data/` ofrece `services.json`, `services.csv`, `changes.json`, `schema.md`, licencia MIT | Encaje real y único con `Dataset` + `DataDownload` |
| Inconsistencia previa | `/data/` dice «627 services» (meta, og y cuerpo); about/README dicen 628; `services.json` tiene 628 | Corregir **antes** de marcar: el schema amplifica el dato que lleve |
| Logo / imagen social | 0/687 páginas con `og:image`; favicon = emoji 📡 en data URI; la home declara `summary_large_image` sin imagen | No hay logo que declarar en `Organization`; el data URI no sirve como logo |
| Canonical + hreflang + OG/Twitter | Presentes en páginas generadas (`page()` en `gen_pages.py`) y en la home | La base SEO técnica ya está; el schema es el hueco, no el cimiento |

Detalle que importa en el breadcrumb actual: en las fichas de
servicio el nivel intermedio es enlace al hub solo si el servicio
pertenece a uno de los 6 hubs (`service_hub`); si no, es texto plano
con la categoría (p. ej. «LLM API» sin enlace). El marcado debe
reflejar eso: niveles enlazados con `item`, y nunca inventar una URL
de categoría que no existe como página.

## Qué rich results existen hoy y cuáles encajan (Google, 2026-12)

La galería oficial de Google lista las funciones soportadas
(Article, Breadcrumb, Carousel, Dataset, Organization, Product,
Review snippet, Software app, etc.); `FAQPage` y `HowTo` ya no
están en ella — el rich result de FAQ dejó de aparecer en Google
Search el 2026-05-07 y su documentación se retiró en junio de 2026,
y HowTo se retiró en 2023—. El sitelinks search box (`SearchAction`)
también se retiró (noviembre de 2024). Fuentes al final.

| Tipo | ¿Rich result hoy? | ¿Encaja en FreeQuota? | Motivo |
|---|---|---|---|
| `BreadcrumbList` | Sí, **solo escritorio** (en móvil Google muestra el dominio) | **Sí — prioridad 1** | 663 páginas ya muestran la ruta; marcarla es espejo, no invención |
| `Dataset` | Solo en **Google Dataset Search**, no en el buscador general (aclarado 2025-11) | **Sí — prioridad 2** | Hay dataset real, descargable, MIT; es el único tipo donde FreeQuota es el autor del contenido |
| `WebSite` (site name) | Sí, nombre del sitio en resultados | Ya está; pulir | Solo en la home raíz; Google admite un nombre por dominio/subdominio, no por subdirectorio (`/es/` no lleva el suyo) |
| `Organization` | Knowledge panel / atribución, sin garantía | Opcional, mínimo | FreeQuota es un proyecto, no una empresa con dirección/teléfono/logo; declarar solo name/url/sameAs reales (GitHub) o no declarar |
| `SoftwareApplication` / `WebApplication` | Sí, pero exige `name`, `offers.price` **y** `aggregateRating` o `review` | **No** | Sin reseñas propias no hay elegibilidad; y el «precio» de un free tier de tercero no es una oferta de FreeQuota (ver abajo) |
| `Product` + `Offer` | Sí (product snippets / merchant) | **No** | FreeQuota no vende los servicios; no hay precio numérico, moneda, disponibilidad ni checkout propios |
| Review snippet (`Review`/`AggregateRating`) | Sí, para tipos elegibles con reseñas reales visibles | **No** | No hay reseñas; `decision_notes` es nota editorial sin autor ni puntuación, y los benchmarks son de terceros con escalas distintas |
| `ItemList` (carrusel) | Carrusel solo combinado con Recipe/Course list/Restaurant/Movie; la beta de carruseles (Product/LocalBusiness/Event) es EEA/Türkiye/Sudáfrica | No como rich result; opcional como semántica | Un `ItemList` pelado en `/best/` no produce carrusel; como mucho ayuda a máquinas a leer el orden visible. Prioridad baja |
| `FAQPage` | **Retirado** (2026-05-07) | **No** | No hay FAQ visible y ya no produce nada en Google |
| `HowTo`, `QAPage`, `Article` en fichas, `Event`, `LocalBusiness`, `JobPosting` | Varios, según tipo | **No** | No describen el contenido: una ficha no es un artículo con autor/fecha, ni una pregunta con respuestas aceptadas |
| `SearchAction` | Retirado (2024) | **No** | Además el buscador de la home es un filtro en cliente, no una URL de búsqueda indexable |

Regla general de Google que gobierna todo lo anterior: el marcado
debe representar contenido visible y veraz de la página; violar las
directrices de calidad puede costar la elegibilidad para rich
results y una acción manual de datos estructurados (no afecta al
ranking, pero sí a la apariencia). Y aun marcando perfecto, Google
no garantiza que el rich result se muestre.

## La trampa central: precio 0 y estrellas «gratis»

Es tentador marcar cada ficha como `SoftwareApplication` con
`offers.price: 0` para cazar el rich result de app. Sería
deshonesto por cuatro motivos medibles:

1. **166 fichas no tienen free tier.** Precio 0 ahí es falso sin
   matices; son trial/créditos/recortes, y la propia página lo dice.
2. **«Gratis» con condiciones no es precio 0 a secas.** Tarjeta
   obligatoria (39 fichas lo afirman, 296 no lo saben), caducidad,
   créditos únicos que no renuevan, límites por minuto: el `Offer`
   no tiene dónde poner eso sin deformarlo, y el resultado en
   Google mostraría «0» pelado.
3. **La oferta no es de FreeQuota.** `offers` describe quién vende
   y a qué precio; FreeQuota no vende Groq ni Supabase. Marcar
   ofertas de terceros como si la página las ofreciera es justo el
   patrón que las directrices de spam persiguen.
4. **Sin rating no hay elegibilidad de todos modos.** El rich
   result de software app exige `aggregateRating` o `review`. La
   única forma de «cumplirlo» hoy sería inventar estrellas desde
   `quality_tier` (112 fichas, escala editorial de 4 niveles, sin
   conteo de reseñadores) o desde benchmarks ajenos (escalas
   incompatibles entre sí, a menudo del modelo de pago, no del
   free tier). Eso es exactamente un rating fabricado.

Lo mismo aplica a `Product`: sin precio propio, sin disponibilidad
propia y sin reseñas, no hay product snippet honesto que ganar.
Si algún día FreeQuota recoge reseñas reales de usuarios, visibles
en la ficha, con autor y fecha, se reabre esta conversación; hoy
no.

## Plan recomendado (por página, todo generado desde la misma fuente)

Principio: el JSON-LD se genera en `scripts/gen_pages.py` desde
`data/services.json` y desde el mismo breadcrumb/lista que ya se
renderiza, para que marcado y visible no puedan divergir. Nada
escrito a mano por ficha. (Esto es especificación; no se ha tocado
código en esta revisión.)

### 1. Fichas de servicio (628) + alternatives (20) + compare (15): `BreadcrumbList`

Espejo exacto del `<nav aria-label="Breadcrumb">` visible: Home →
hub (si hay enlace) → servicio actual. Si el nivel intermedio es
categoría en texto plano, se omite ese nivel en el marcado (o se
incluye sin `item`); nunca se inventa URL de categoría. Ejemplo con
la ficha real de Groq (breadcrumb visible: Home › Free LLM &
coding APIs › Groq):

```json
{
  "@context": "https://schema.org",
  "@type": "BreadcrumbList",
  "itemListElement": [
    {"@type": "ListItem", "position": 1, "name": "Home",
     "item": "https://freequota.pages.dev/"},
    {"@type": "ListItem", "position": 2, "name": "Free LLM & coding APIs",
     "item": "https://freequota.pages.dev/best/free-llm-apis/"},
    {"@type": "ListItem", "position": 3, "name": "Groq"}
  ]
}
```

Impacto esperado: ruta legible en resultados de escritorio en vez
de URL cruda; posible mejora menor de CTR en consultas de marca de
tercero («groq free tier»). En móvil, nada. Esfuerzo: bajo (una
función en el generador + tests). Es la única pieza con retorno
visible en el buscador general.

Opcional y de prioridad baja en la misma plantilla: `WebPage` con
`name`, `url` (canonical), `inLanguage`, `isPartOf` el `WebSite`.
No aporta rich result; solo orden semántico para máquinas. Si se
añade, **no** usar `verified_at` como `dateModified` sin pensarlo:
`verified_at` (2026-12-17…19 en todo el catálogo) es fecha de
verificación contra la fuente, no de modificación de la página;
confundirlas en el marcado repetiría el problema de sobredeclarar
frescura. Si se quiere declarar la verificación, que sea con una
propiedad que diga eso y con el texto visible al lado («Verified
2026-12-17», que ya está en la ficha).

### 2. `/data/`: `Dataset` (la pieza con más valor diferencial)

Requisitos de Google: `name` y `description` (50–5.000 caracteres);
recomendados: `url`, `creator`, `license`, `distribution`,
`keywords`, `isAccessibleForFree`, `variableMeasured`,
`dateModified`. FreeQuota puede rellenarlos todos con datos reales:

- `name`: «FreeQuota dataset — verified free tiers for AI APIs and
  developer services» (descriptivo y único, como pide Google).
- `description`: qué contiene (628 servicios, 462 con free tier,
  límites, tarjeta, caducidad, fuente oficial por ficha), cómo se
  verifica y que vacío = desconocido. Debe coincidir con el texto
  visible de `/data/`; primero corregir el «627» de esa página.
- `license`: URL de la licencia MIT del repo (el `LICENSE` actual);
  enlazar el texto de licencia, no solo escribir «MIT».
- `distribution`: dos `DataDownload` reales —
  `https://freequota.pages.dev/data/services.json`
  (`application/json`) y `.../services.csv` (`text/csv`) — con
  `contentUrl` directo al archivo, que ya existe en `site/data/`.
- `creator`/`publisher`: FreeQuota con `sameAs` al repo de GitHub
  (único perfil real; no inventar redes sociales).
- `isAccessibleForFree: true`, `keywords` sobrias (free tier, AI
  API, developer services), `variableMeasured` con los campos
  reales (`free_tier`, `card_required`, `expires`, `verified_at`,
  `source_url`…).
- `dateModified`: fecha real de regeneración del dataset, emitida
  por el generador; nunca «hoy» automático si el archivo no cambió.
- No declarar `spatialCoverage` global ni `temporalCoverage` de
  cobertura mundial: la disponibilidad por país varía por servicio
  (campo `regions` solo en ~114 fichas) y afirmarlo sería falso.

Impacto esperado: elegibilidad en Google Dataset Search y mejor
descubrimiento por herramientas de datos/agentes; canal plausible
de enlaces y de usuarios que luego donan o patrocinan, pero de
nicho y sin garantía de aparición. Esfuerzo: bajo-medio (una
página, pero exige corregir el conteo y automatizar la fecha).

### 3. Home: mantener y pulir `WebSite`; nada más

El `WebSite` actual ya cumple lo que Google pide para el nombre del
sitio (`name` + `url` canónica en la raíz). Mejoras menores:
`@id` estable, `inLanguage`, y `publisher` solo si se decide la
identidad `Organization` mínima (punto 4). **No** añadir
`SearchAction` (retirado y sin URL de búsqueda real). **No** replicar
`WebSite` en `/es/`: Google admite un nombre por dominio, no por
subdirectorio; la versión española se apoya en el hreflang que ya
existe.

### 4. `Organization`: opcional, mínimo o nada

Solo tendría sentido como entidad editora enlazada desde `WebSite`
y `Dataset`: `name: FreeQuota`, `url`, `sameAs` al GitHub. Sin
`logo` (no hay archivo; el emoji en data URI no es un logo
declarable), sin dirección, sin teléfono, sin `contactPoint`
inventado. Si en el futuro hay logo real (que además arreglaría el
`og:image` ausente en 687/687 páginas y el `summary_large_image`
sin imagen de la home), se añade entonces. Impacto: panel de
conocimiento improbable a este tamaño; valor principal, coherencia
de entidad para Dataset Search. Decisión de identidad: necesita el
sí de Alain (¿FreeQuota se presenta como organización/proyecto con
ese nombre en schema, sí o no?).

### 5. `/best/` (6), `/alternatives/` índice, `/changes/`, `/es/` (7): breadcrumb visible primero, `ItemList` solo como semántica

Las 6 páginas `/best/` y las 7 `/es/` no muestran breadcrumb; si se
quiere marcarlo, primero se renderiza visible (Home › Free LLM &
coding APIs) y luego se espeja — no al revés. En `/es/`, nombres del
breadcrumb en español y `inLanguage: "es"`, coherentes con el texto.

`ItemList` en `/best/` y `/alternatives/`: no produce carrusel
(solo Recipe/Course/Restaurant/Movie, y la beta no cubre
directorios de software). Como semántica para máquinas es defendible
si espeja el orden visible exacto, incluidos los servicios sin free
tier listados aparte en `/best/` — o se marca solo la lista con
free tier y el `name` de la lista lo dice («54 services with a real
free tier…», como ya dice el texto visible de
`/best/free-llm-apis/`). Lo que no vale: una lista «best» en schema
que oculte que parte de la página es «no free tier», ni posiciones
que no coincidan con lo renderizado. Prioridad: baja; hacerlo solo
si sale gratis del generador que ya ordena la lista.

`/changes/`: es un registro fechado con fuentes, no artículos con
autor; `CollectionPage`/`ItemList` semántico como mucho. Nada de
`Article` por cambio ni de fechas futuras sin explicar (hay entradas
con fecha 2026-12-28, un cierre anunciado: en schema eso parecería
error; otra razón para no marcarlo como publicación).

### 6. About / methodology / sponsor / badge: `WebPage` o nada

Sin rich result disponible para su contenido. `AboutPage` en
`/about/` es semánticamente correcto y barato si ya se emite
`WebPage` en el resto; si no, omitir. En `/sponsor/` **no** marcar
`Offer`/`Product` del patrocinio: no hay precio público ni checkout,
y un `offers` sin precio real sería ruido o invención.

## Lista negra explícita (no hacer, aunque «otros directorios lo hagan»)

- `aggregateRating` derivado de `quality_tier`, de benchmarks o de
  la posición en un hub; `reviewCount` inventado.
- `Review` construido desde `decision_notes`/`best_for` sin autor,
  sin fecha y sin puntuación real.
- `offers.price: 0` (o cualquier precio) en fichas de terceros;
  `priceCurrency`, `availability: InStock`, `seller` FreeQuota.
- `Product` para servicios que FreeQuota no vende.
- `FAQPage` con preguntas generadas desde los campos («¿Groq pide
  tarjeta?») aunque la respuesta sea cierta: el rich result ya no
  existe y no hay FAQ visible; es trabajo para nada con riesgo de
  parecer spam. Si se quiere responder eso, que sea texto visible
  en la ficha, que además sirve al lector.
- `Article`/`NewsArticle` en fichas o cambios, con autor o fechas
  decorativas.
- `Organization` con logo, dirección, redes o contacto inventados;
  `Person` como autor si no se quiere firmar con nombre real.
- Marcar en schema cualquier dato que la página no muestre o que el
  dataset tenga en `null` (p. ej. afirmar tarjeta sí/no donde
  `card_required` es `null` en el 47 % del catálogo).
- Fechas `dateModified`/`datePublished` que se renueven solas en
  cada despliegue sin cambio real de contenido.

## Validación y despliegue seguros (cuando Alain dé el sí)

1. Generar el JSON-LD desde la misma fuente que el HTML visible
   (breadcrumb renderizado, lista renderizada, conteos del dataset);
   prohibido mantener copias a mano.
2. Tests en el generador: todo JSON-LD parsea; nombres/URLs del
   breadcrumb coinciden con el nav visible y con el canonical; no
   aparecen claves prohibidas (`aggregateRating`, `review`,
   `offers`, `FAQPage`) en ninguna página; conteo de `/data/`
   coincide con `len(services.json)`; escape correcto de texto de
   terceros (`free_tier`/`name` con comillas o `</script>` no deben
   romper el bloque).
3. Muestra manual con Rich Results Test y validador de schema.org:
   una ficha con hub (Groq), una sin hub (categoría en texto), una
   sin free tier, `/data/`, una `/best/`, la home. Google recomienda
   desplegar primero en pocas páginas y revisar con URL Inspection.
4. Tras desplegar: Search Console → mejoras (Breadcrumbs, Dataset)
   vigilando inválidos; sitemap ya existe y `robots.txt` permite
   todo, no hay que tocarlos para esto.
5. Medición honesta: con 52 pageviews no habrá señal estadística de
   CTR en semanas. El éxito se mide como «válido en Search Console
   y visible en escritorio al buscar una ficha», no como tráfico
   atribuido. No vender internamente un uplift que no se puede
   medir.

## Impacto / esfuerzo y qué necesita sí de Alain

| Pieza | Impacto esperado | Esfuerzo | Riesgo si se hace mal |
|---|---|---|---|
| `BreadcrumbList` en 663 páginas | Bajo-medio: apariencia en escritorio, posible CTR menor | Bajo (generador + tests) | Nulo si espeja lo visible |
| `Dataset` en `/data/` | Medio de nicho: Dataset Search, descubrimiento por agentes/datos | Bajo-medio (corregir 627→628, fecha automática) | Bajo; el riesgo es declarar cobertura/licencia falsas |
| Pulir `WebSite` home | Bajo: nombre de sitio correcto | Mínimo | Nulo |
| `Organization` mínima | Bajo: coherencia de entidad | Mínimo | Medio si se inventan logo/contacto — por eso mínimo o nada |
| `ItemList` semántico en best/alternatives | Muy bajo en Google; algo para máquinas | Bajo si sale del generador | Bajo si espeja el orden visible |
| Estrellas / precio 0 / FAQ | **Negativo**: inelegible o spam | — | Acción manual de datos estructurados y daño a la marca «verificado» |

Necesita sí de Alain antes de tocar código/publicar (regla de la
pizarra): (1) implementar y desplegar el paquete breadcrumb +
Dataset + WebSite; (2) identidad `Organization` mínima sí/no;
(3) corregir el conteo 627 de `/data/` como parte del cambio.
Sin gasto, sin dominio, sin cuentas nuevas: todo sale del repo
actual. Lo que **no** necesita decisión porque la respuesta es no:
ratings, ofertas y FAQ fabricados.

## Fuentes

Repo (2026-12-22): conteos propios sobre `site/` (687 HTML, 1 con
JSON-LD, 663 con breadcrumb visible, 0 con `og:image`),
`data/services.json` (628; 462 con free tier; `card_required` nulo
en 296; `quality_tier` en 112), `scripts/gen_pages.py`
(`page()`, `breadcrumb()`), `site/data/index.html` («627»),
`README.md`, `LICENSE` (MIT).

Google Search Central (consultado 2026-12-22):

- Galería de funciones soportadas (FAQ/HowTo ya no figuran):
  https://developers.google.com/search/docs/appearance/structured-data/search-gallery
- Directrices generales y de calidad / acción manual:
  https://developers.google.com/search/docs/appearance/structured-data/sd-policies
- Breadcrumb (disponible en escritorio):
  https://developers.google.com/search/docs/appearance/structured-data/breadcrumb
- Dataset (Dataset Search):
  https://developers.google.com/search/docs/appearance/structured-data/dataset
- Software app (exige precio y rating/review):
  https://developers.google.com/search/docs/appearance/structured-data/software-app
- Carrusel ItemList (solo Recipe/Course list/Restaurant/Movie):
  https://developers.google.com/search/docs/appearance/structured-data/carousel
- Nombre del sitio con WebSite (un nombre por dominio, en la raíz):
  https://developers.google.com/search/docs/appearance/site-names

Retirada del rich result de FAQ el 2026-05-07 y de HowTo en 2023:
constatada en la galería actual de Google (ya no aparecen) y en
resúmenes de terceros del changelog de Search Central consultados
hoy; no se encontró la entrada oficial del changelog en la búsqueda,
así que la fecha exacta se cita con esa cautela. La conclusión
práctica no depende de la fecha: hoy no hay función FAQ que ganar.
