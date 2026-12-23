# FreeQuota — lanzamiento gratuito: estado y textos finales (2026-12-23)

Autorizado por Alain: lanzamiento GRATIS cuando esté listo. Sin dominio de
pago, sin gasto, sin post en Hacker News (ese texto lo escribe Alain), sin
identidad falsa, divulgación de IA donde la plataforma lo exija. Firma
pública: zorvanx. **Nada se ha publicado todavía**; este archivo es la
preparación y el parte de bloqueos por canal.

- Web: https://freequota.pages.dev/
- Repo: https://github.com/Alain314159/freequota (público, MIT)

## 1. Verificación en vivo (2026-12-23, ~17:43 UTC)

| Qué | Estado |
|---|---|
| Portada | OK. Formulario de donación visible: presets 3/5/10/25 USDT, nombre público opcional, importe exacto por pledge, claim por hash de transacción, aviso BEP-20 |
| /sponsor/ | OK, ya dice 628 servicios; founding sponsorship 29 USDT/30 días, placement etiquetado, nunca afecta ranking |
| /changes/ | OK, historial 2026 completo con fuentes (último: Chroma Cloud, 2026-12-22) |
| Worker /api/donors | OK: `{"donors":[],"total_usdt":"0.000000","donations":0}` — muro de donantes cableado, oculto mientras haya 0 donantes |
| Worker /api/stats | OK, ver línea base abajo |
| Dataset | 628 servicios (462 con free tier, 166 documentados sin free tier), 59 categorías, última verificación 2026-12-19 |
| Bot diario | 2026-12-23: cobertura 627/628 (610 primaria + 17 secundaria), 613 páginas descargadas, 16 fallos, **145 marcadas pendientes de revisión humana** |
| GitHub | Público, MIT, 0 estrellas / 0 forks / 0 watchers, topics: ai-api, awesome-list, dataset, developer-tools, free-tier |
| /es/ y /methodology/ | Archivos locales presentes y auditados OK el 2026-12-18; la re-comprobación en vivo de hoy falló por límite de velocidad de la herramienta (429), no por la web. Reconfirmar antes de anunciar |

### Línea base de analítica (worker /api/stats, agregada, sin cookies/PII)

- Pageviews totales: **52**, todos en `/`
- Por día: 12-18: 1 · 12-19: 10 · 12-20: 35 · 12-21: 4 · 12-22: 2 · hoy 12-23: 0 registrados aún
- Búsquedas registradas: 0 (ni con ni sin resultados)
- Donaciones: **0** (0 USDT)

Es decir: línea base prácticamente cero. Cualquier canal que funcione se
notará de inmediato en /api/stats.

### Arreglos antes de anunciar (menores, ninguno bloquea)

1. **Descripción del repo en GitHub dice «627»** — actualizar a 628.
   (El README y la web ya dicen 628.)
2. Donación de prueba E2E (~2–3 USDT) sigue sin hacerse: el flujo
   pledge → pago → muro está cableado y los endpoints responden, pero
   nunca ha entrado una donación real. No prometer el muro como probado
   hasta hacerla; el texto de lanzamiento no lo promete.
3. Las 145 páginas marcadas pendientes: los textos dicen «el bot marca,
   un humano verifica» — es la verdad y no hay que esconderlo.

**Veredicto: listo para lanzamiento gratuito.** Los bloqueos reales no son
del producto, son de cuenta/reglas en cada canal (sección 3).

## 2. Textos finales (628 servicios, firmados zorvanx)

### 2.1 dev.to — artículo completo

> Regla que manda aquí (guidelines oficiales de IA de DEV, actualizadas
> 2024-04-08): los artículos asistidos por IA deben divulgarlo **y no
> deben promocionar un negocio propio**. Por eso este texto está escrito
> como artículo educativo sobre los recortes de 2026, con FreeQuota
> mencionado una vez como fuente de los datos — y aun así, para publicarlo
> sin riesgo Alain debe reescribirlo/hacerlo suyo de verdad (tier
> «AI-Assisted» de DEV) o asumir el riesgo de retirada. No publicar tal
> cual generado por IA promocionando el proyecto: es justo lo que la
> guideline prohíbe. Tags (máx. 4): #showdev #ai #opensource #webdev.
> Divulgación incluida al final, como exige DEV.

Title:
2026 was a bloodbath for free tiers. I tracked 628 of them so the next cut doesn't break your project

Body:

On December 14, Groq cut its free tier for its main chat models from 1,000
to 100 requests per day. No long warning, no grandfathering — if your side
project was built on that limit, it broke that week.

Groq was not an exception. It was the pattern of 2026:

- **Feb 1** — Brave Search API removed its free 2,000 queries/month plan;
  the replacement credit requires a card.
- **Feb 3** — Firebase removed Cloud Storage from the free Spark plan.
- **Apr 14** — Netlify doubled its bandwidth/compute credit rates, halving
  what the 300 free credits buy.
- **Jul 30** — GitHub Models was fully retired: playground, catalog and
  inference API shut down.
- **Aug 1** — Algolia cut free-plan included records from 1,000,000 to 50,000.
- **Nov 1** — Mistral removed its free Experiment API tier; Hugging Face
  removed the free monthly inference credit the same day.
- **Dec 14** — Groq, 1,000 → 100 requests/day.
- **Dec 22** — Chroma Cloud announced it is closing.

There was exactly one raise worth celebrating: Clerk went from 10,000 to
50,000 monthly retained users in February. One raise against that list
tells you the direction of travel.

## Why every "awesome free tier" list is already rotting

The problem is not that lists are wrong on the day they are written. The
problem is that nothing watches them afterwards. Limits get cut, cards
become mandatory, credits gain expiry dates — and the list keeps stating
the old number with total confidence. The three fields that actually
decide whether a free tier fits your project are the ones lists record
worst: the real limit, whether a card is required, and when it expires.

## What I built

FreeQuota is a verified directory of 628 AI APIs and developer services —
462 with a free tier, and 166 documented as having none (trial-only,
credits-only or cut), kept so the absence is recorded instead of
rediscovered. Every entry links its official pricing page, and records
the limit, the card requirement (yes / no / not stated — unknown means
unknown, I would rather mark it than guess) and the expiry.

A bot re-checks the official pages daily where they can be fetched —
627 of the 628 entries have an automated check — and flags the ones that
changed. Honest limitation: flagging is automatic, verifying the new
number is human. A flagged page means "this changed, re-verify it", not
"the limit definitely moved". The change history above is public, with
sources, at https://freequota.pages.dev/changes/ and the whole dataset is
open (MIT) at https://github.com/Alain314159/freequota — browse and
filter at https://freequota.pages.dev/ , no signup.

## The lesson I took from 2026

Treat a free tier as data with an expiry date, not as infrastructure.
Record the limit you depend on, the date you verified it, and what you
will do when it is cut — because in 2026, "when" was usually the right
word.

Which free tier burned you this year, and which service should I add next?

— zorvanx

*Disclosure: this article was drafted with AI assistance and checked
against the official pages linked above before publishing.*

### 2.2 Reddit r/SideProject

> Reglas: el sub existe para enseñar proyectos propios (autopromoción
> permitida, es su propósito); sin reglas escritas de karma/antigüedad
> según las guías revisadas en nov–dic 2026, pero mandan las normas
> generales de Reddit: nada de spam, nada de repetir el mismo post en
> muchos subs, transparencia de que es tu proyecto, y reciprocidad
> (comentar en proyectos de otros). Formato de título que pide el sub:
> «[Project name] - [Short description]». Releer sidebar/pinned el día de
> publicar. Incluir captura de pantalla: multiplica la respuesta.

Title:
FreeQuota - a radar that checks 628 free tiers daily, because 2026 kept cutting them without warning

Body:

Groq cut its free tier from 1,000 to 100 requests/day on Dec 14. Mistral
removed its free API tier in November. GitHub Models shut down entirely
in July. Every "awesome free tier" list I found was already rotting, so I
built the thing I needed:

**FreeQuota** — 628 AI APIs and dev services with the real limit,
card-required or not, and expiry, each verified against the official
pricing page with the source linked. 462 have a free tier; 166 are
documented as having none, so you don't waste an afternoon rediscovering
that. A bot re-checks the official pages daily (627/628 entries covered)
and flags changes for human re-verification — the full 2026 cut history is
public.

It's free, no signup, and the dataset is open source (MIT):
https://freequota.pages.dev/
Repo: https://github.com/Alain314159/freequota

Honest limits: the bot flags changed pages, a human still verifies the
new number; where the official page doesn't say if a card is required,
the entry says unknown instead of guessing.

I'd love feedback: which services am I missing, and would a "changed this
week" feed be useful to you?

— zorvanx

(Divulgación para el post: el proyecto se construyó con ayuda de IA; si se
pregunta en comentarios, decirlo tal cual. No usar IA para escribir las
respuestas en Reddit: responder Alain.)

### 2.3 Directorios gratuitos (reglas y encaje)

Comprobado en guías de diciembre 2026; releer la página de envío el día de
cada envío. Nada de pago: si un directorio pide dinero, se salta.

| Directorio | Gratis | Reglas / encaje para FreeQuota |
|---|---|---|
| Launching Next | Sí (revisión rápida $99 opcional, no pagar) | Formulario: nombre, URL, titular de 5–8 palabras, descripción ≤2.500 caracteres, 5–10 tags. Encaje directo, sin evento de lanzamiento |
| SaaSHub | Sí, revisión humana | Exige producto lanzado, categorías y competidores listados; verificación con email de dominio sube prioridad — con subdominio pages.dev puede ir a la cola lenta o ser rechazado. Intentarlo, sin prometer nada |
| AlternativeTo | Sí, cuenta necesaria | Cola de revisión de miles de apps, sin fecha; rechaza wrappers finos de IA y herramientas web de un solo uso — FreeQuota es un directorio/dataset, encaje dudoso. Prioridad baja |
| FutureTools | Sí, revisión personal | Directorio de herramientas IA; envío gratuito revisado a mano. Encaje razonable como herramienta para devs |
| Product Hunt | Sí | Cuenta personal (no de empresa); cuentas nuevas esperan ~1 semana antes de publicar; lanzamiento 12:01 AM Pacific, featuring editorial; solo se relanza tras actualización mayor. Guardar para cuando haya algo que enseñar con capturas y el primer comentario escrito por Alain |
| Indie Hackers | Sí | Comunidad; post de proyecto con historia y números honestos (52 pageviews, 0 donaciones: eso ES la historia build-in-public). Cuenta necesaria |
| Peerlist Launchpad | Sí | Lanzamiento semanal, cuenta necesaria |
| StartupBase | Sí, con cola | ~1.900 startups esperando (13 dic 2026); apuntarse y esperar turno |
| TinyLaunch | Sí (Standard) | Listado gratuito varios días en portada |
| Uneed / Fazier | Gratis con condiciones | Uneed: cola ≥50 días y necesita votos el día del lanzamiento para quedarse; Fazier: exige backlink en la web. Solo si Alain acepta el backlink/condición |
| BetaList | **No** | De pago según su FAQ (nov 2026). Excluido por la regla de no gastar |

Texto corto reutilizable para directorios:

- Nombre: FreeQuota
- Titular (5–8 palabras): Verified free tiers, checked daily for changes
- Descripción: FreeQuota tracks 628 AI APIs and developer services with
  their real free-tier limits, card requirements and expiry dates, each
  verified against the official pricing page. A bot re-checks sources
  daily and flags changes, so cuts surface instead of silently breaking
  your project. Open dataset (MIT), free, no signup.
- Tags: free-tier, ai-api, developer-tools, dataset, open-source
- Firma/autor: zorvanx. Donde pregunten por IA en la creación: sí, con
  divulgación.

Orden sugerido (no todo el mismo día): día 1 Reddit r/SideProject →
día 2–3 Launching Next + FutureTools + SaaSHub (formularios, sin evento)
→ artículo dev.to cuando Alain lo haya hecho suyo → Product Hunt e Indie
Hackers con capturas preparadas. Show HN queda fuera: texto de Alain.

## 3. Ruta exacta de publicación y bloqueo por canal

Comprobado sin imprimir ningún secreto (solo metadatos de la bóveda):

- **dev.to**: en la bóveda hay **un login** (usuario+contraseña) para
  dev.to; **no consta ningún token de API guardado** como conector. El
  usuario guardado aparece enmascarado como un correo personal, no como
  «zorvanx»: no está confirmado que la cuenta pública sea zorvanx.
  Bloqueos: (1) confirmar/renombrar el usuario a zorvanx antes de
  publicar (nunca como la cuenta personal); (2) la guideline de IA de DEV
  prohíbe artículos asistidos por IA que promocionen un negocio propio —
  Alain debe reescribir el artículo como suyo con divulgación
  AI-Assisted, o no publicarlo ahí. Ruta si se cumple: navegador en vivo
  con el login de la bóveda (o generar token API en dev.to → Settings →
  Extensions y guardarlo como conector; hoy no existe).
- **Reddit r/SideProject**: en la bóveda hay un login de reddit.com,
  también con usuario enmascarado de correo personal — identidad pública
  no confirmada como zorvanx, y Reddit estaba pausado en memoria para
  referidos. Bloqueo: Alain confirma qué cuenta es y si quiere usarla
  para esto; publicar desde el navegador en vivo respondiendo él a los
  comentarios. Sin cuenta zorvanx verificada no se publica.
- **Directorios con formulario** (Launching Next, FutureTools, SaaSHub,
  TinyLaunch, StartupBase): ruta = navegador en vivo, envío gratuito con
  el texto de 2.3 firmado zorvanx; si piden cuenta, crearla solo con el
  sí de Alain y sin datos falsos; si piden pago o backlink no aceptado,
  se salta.
- **Product Hunt / Indie Hackers / Peerlist**: necesitan cuenta personal
  y material (capturas, primer comentario). Bloqueo: cuenta no confirmada
  + texto de Alain para el primer comentario. No lanzar aún.
- **Hacker News**: excluido por orden de Alain (su propio texto).
- **GitHub**: único arreglo pendiente, descripción 627 → 628 (lo puede
  hacer el agente padre con gh; no hecho en esta preparación).

## 4. Qué falta de Alain (una sola lista)

1. Confirmar usuario público en dev.to y Reddit (¿zorvanx o renombrar?).
2. Reescribir/hacer suyo el artículo de dev.to (o descartar dev.to).
3. Sí/no a crear cuentas zorvanx en directorios que las exijan.
4. Captura(s) de la web para Reddit/Product Hunt (o que las haga Muse).
5. Opcional pero recomendado: donación de prueba 2–3 USDT para probar el
   muro de donantes de punta a punta antes de anunciarlo.
