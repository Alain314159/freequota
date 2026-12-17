# Ataque 13 — Competidores (41/42) + README/GitHub (50)

Fecha de captura: 2026-12-17. Solo informe, sin cambios de código.
Fuentes leídas en vivo: nuestro sitio y repo, TAAFT, Futurepedia (home + /discover),
AlternativeTo, free-for.dev + repo `ripienaar/free-for-dev`, README local.

## Veredicto en una frase

Nuestro diferenciador es real y nadie lo lidera —límite exacto + tarjeta + caducidad +
fuente oficial + re-chequeo diario—, pero la superficie lo esconde: los competidores
ganan en los primeros 5 segundos (conteo, logos, ratings, actividad) y en monetización
visible, mientras nosotros abrimos con «Loading dataset…», 0 estrellas y una dirección
USDT al final de 627 tarjetas. No hay que copiar su escala ni su pay-to-rank; hay que
copiar su *prueba inmediata*.

## Comparativa por dimensión

| Dimensión | TAAFT | Futurepedia | AlternativeTo | free-for-dev | Nosotros |
|---|---|---|---|---|---|
| Primera impresión | «Front page of AI», conteos por entidad (Tools 100,241; Tasks 10,618…), feed vivo con horas | «Your AI Operating System for Work», logos Trusted By (Harvard, Nvidia, Meta…), 700.000+ profesionales/150+ países | «167,314 Apps — Ranked by 2,869,573 User Opinions», actividad «12 minutes ago» | Web: solo «Loading…»; GitHub: 145.845 ★, 15.861 forks | H1 + promesa buena, pero meta = «Loading dataset…» hasta que JS trae el JSON; sin conteo ni tarjetas en el HTML inicial |
| Buscador | Por tarea/job/lenguaje natural, Cmd+K, filtros Free mode/100% free/Freemium/Trial | Search + tabs Popular/New, «Showing 360 tools» | «Find an alternative to…» (intención clarísima), filtros plataforma/licencia/precio | Ctrl+F / TOC; sin buscador real en README | Placeholder ES/EN con intención («crear fotos, make music…») y sinónimos ES — ventaja propia — pero sin chips de ejemplo, sin Cmd+K, sin autocompletado, sin tabs Popular/New/Trending |
| Tarjetas | Filas densas: logo, precio/modelo, tarea, fecha, views, saves, comentarios | Logo, rating (4.6), pricing tag, saves (6.831), 1 línea | Icono, likes, descripción, tags precio/licencia/plataformas, screenshot | Línea de texto: nombre + cuota exacta | Nombre, tagline, límite, modelos, benchmark, badges, «Verified fecha · official source» — más útil que todos, pero sin logo, sin rating/saves, sin screenshot: parece lista, no producto |
| Confianza | 90M+ visitantes, newsletter 1,8M+, listings reclamados por makers | Marca HubSpot, editores, ratings con desglose, «verified tools» | 2,87M opiniones, listas de usuarios, actividad en vivo, desde 2009 | 1.600+ contribuidores, criterios de inclusión estrictos y públicos, 10+ años | Fuente oficial por entrada (627/627 con `source_url`) y bot diario — el argumento más fuerte — pero 0 ★/0 forks/20 commits, sin About, sin criterios de inclusión, sin quién mantiene |
| Monetización | Listings de pago, sponsorships, PPC, datos; slots «Ad» marcados en el feed | Cursos Skill Leap, plan personalizado, (submit de pago hoy 404) | Ads/partners visibles, sponsored marcado, priority review $5 | Ninguna visible: reputación/estrellas | Solo USDT BEP-20 al final + botón Star; FUNDING.yml existe pero apunta al mismo bloque; sin sponsor slot, sin submit/launch, sin newsletter, sin ads |

## Fallos y huecos (evidencia + severidad + arreglo)

### P0 — La prueba no se ve sin JS / en 5 segundos
- Evidencia: el fetch de nuestra home devuelve 9 líneas: H1, promesa, «Loading
  dataset…», dos toggles. Ni «627», ni una tarjeta, ni un logo. TAAFT abre con 14
  conteos; AlternativeTo con 167.314 apps y 2,87M opiniones; Futurepedia con logos
  Trusted By. free-for.dev también carga vacío, pero su GitHub (145.845 ★) hace el
  trabajo de confianza que nuestra web no hace.
- Arreglo: prerenderizar en el HTML el hero-stats («627 services · 463 with a free
  tier · 272 no-card · verified 2026-12-17 · re-checked daily») y las primeras 12
  tarjetas; `<noscript>` con enlace al README/dataset. La promesa ya existe en
  `app.js` (`#meta`), solo llega tarde.

### P0 — «Verified» convive con 51% de tarjeta desconocida y 26% sin free tier
- Evidencia: dataset local 627; `card_required`: 320 ❔ (51%), 272 no, 35 sí;
  `has_free_tier=false`: 164 (26%). En el README eso se lee como filas «No free
  tier… ❔» bajo un título «Verified free tiers». free-for-dev gana aquí por
  criterio público y duro: solo as-a-Service, free tier real (no trial), ≥1 año si
  hay ventana, TLS no puede ser de pago. TAAFT/Futurepedia etiquetan
  Free/Freemium/Trial/Paid sin prometer verificación.
- Arreglo: publicar criterios de inclusión/exclusión tipo free-for-dev (qué entra,
  qué es «no free tier» y por qué se queda: «cut/trial-only, kept so you don't
  waste a signup»), y bajar el ❔ visible: o se verifica la tarjeta o la badge dice
  «card: not stated on official page». Nunca dejar que el titular prometa más que
  la fila.

### P1 — Tarjetas sin identidad visual ni prueba social
- Evidencia: nuestras tarjetas (app.js) no tienen logo/favicon, rating, saves ni
  screenshot; Futurepedia pone logo+4.6+Freemium+6.831 saves en una línea;
  AlternativeTo icono+likes+plataformas; TAAFT logo+precio+views. Escanear 627
  tarjetas de solo texto cansa y no se recuerda ninguna.
- Arreglo: favicon/logo por servicio (ya hay `url`), una métrica honesta por
  tarjeta (p. ej. «limit generosity» o quality_tier ya existente) y orden por
  defecto con criterio visible (frontier/no-card primero), no orden del dataset.
  No inventar ratings: si no hay votos, no hay estrellas falsas.

### P1 — Buscador bueno por dentro, mudo por fuera
- Evidencia: hay sinónimos ES/EN, tolerancia a typos e intención «sin tarjeta»
  (app.js) — mejor que el Ctrl+F de free-for-dev — pero la UI solo lo insinúa en
  el placeholder. TAAFT vende «describe the task»; Futurepedia tabs
  Popular/New; AlternativeTo una sola pregunta («alternative to…»). Sin chips
  («LLM API sin tarjeta», «crear fotos gratis», «hosting never expires»), sin
  Cmd+K, sin sugerencias al teclear, el usuario no descubre la ventaja ES.
- Arreglo: 6-8 chips de ejemplo bajo el buscador (mitad ES), Cmd+K, y conteo de
  resultados ya existente («Services (N)») más visible. Mantener el placeholder.

### P1 — Monetización invisible y sin inventario vendible
- Evidencia: TAAFT monetiza listings/sponsorship/PPC con «Ad» marcado en el feed;
  AlternativeTo ads+partners+sponsored marcado; Futurepedia cursos/plan. Nosotros:
  bloque USDT tras todas las tarjetas + Star; FUNDING.yml → `/#support`. No hay
  «Submit a service», «Sponsor this category», newsletter ni hueco de anuncio
  etiquetado. Quien quiera pagar (maker o donante) no encuentra la puerta.
- Arreglo: tres puertas visibles sin ensuciar resultados: (1) Submit/correct a
  listing (issue template ya existe), (2) Sponsor slot único y marcado «Sponsored»
  fuera del ranking, (3) donación con chips 10/25/50/100 + QR además de copiar.
  Regla dura: nada pagado altera el orden ni el veredicto «no free tier» — esa es
  la diferencia vendible frente a TAAFT.

### P1 — Sin canal de retención; los competidores viven de él
- Evidencia: TAAFT newsletter 1,8M+; Futurepedia plan en 3 min + workflows;
  AlternativeTo cuentas/listas/RSS por app y actividad en vivo. Nosotros tenemos
  lo más «suscribible» de todos —cambios de límites detectados a diario
  (`changes.json`, sección Recent changes)— y no hay RSS, email ni «follow this
  service». El bot genera el contenido; nadie lo recibe.
- Arreglo: RSS/Atom de cambios + digest semanal («3 free tiers cut this week»)
  como CTA en hero y footer; es a la vez retención e inventario sponsor futuro.

### P2 — README/GitHub: muro de 958 líneas sin escaparate
- Evidencia: README 130 KB, 958 líneas, 63 H2 en minúscula cruda (`ai-agents`,
  `other-dev`…), 627 filas, 0 imágenes, sin TOC, sin badges, sin screenshot/GIF,
  sin «how it works» del bot. free-for-dev: TOC completo, criterios arriba,
  «1600+ people», badge Track Awesome List, logo.webp en el repo. Nuestro repo:
  descripción buena y topics correctos (ai-api, awesome-list, dataset…), pero
  0 ★/0 forks/0 releases y Support enterrado tras la última tabla.
- Arreglo: cabecera de escaparate antes de las tablas: screenshot de la web,
  badges (services count, last verified, daily check workflow, MIT), TOC por
  categoría con conteos, «Why trust this» en 4 bullets (fuente oficial, bot
  diario, criterios, dataset MIT), y Support/Star arriba además de abajo.
  Categorías con nombre humano («AI agents», no `ai-agents`) en README y web.
- Nota: la descripción del repo ya dice «Re-checked daily» (correcto; el workflow
  es `weekly-check.yml` pero cron diario 06:17 UTC — renombrar el archivo para
  que nadie lea «weekly» en Actions).

### P2 — Futurepedia se fue del directorio; TAAFT se volvió portal: hueco libre
- Evidencia: Futurepedia home ya no es el directorio («Your AI Operating System
  for Work», plan personalizado; submit/enhanced/verified devuelven 404 según
  reseñas de dic-2026) y el directorio dice «5,000+» mostrando 360. TAAFT es
  feed de todo (robots, fundraisers, noticias) con ads entre filas. AlternativeTo
  no sabe de límites ni tarjetas. free-for-dev es infra/DevOps y texto plano.
- Arreglo (posicionamiento, no código): decirlo en el hero/README sin nombrar
  rivales: «Not another AI-tools list: the exact free limit, card and expiry,
  checked against the official page every day.» Ese hueco —verificación de
  términos, no descubrimiento— es el que nadie ocupa.

### P2 — Confianza sin rostro ni método
- Evidencia: sin About/mantenedor, sin página de método, sin cobertura del bot
  (¿cuántas fuentes se re-chequean de verdad?), sin changelog visible en home más
  allá de Recent changes. AlternativeTo muestra actividad y listas con autor;
  free-for-dev firma criterios y contribuidores.
- Arreglo: bloque «How verification works» (fuente oficial → snapshot → bot diario
  → flag en changes) con números reales de cobertura, y enlace a
  Contributing ya existente. Honestidad de cobertura > claim absoluto.

## Qué NO copiar

- Escala inflada («5,000+» mostrando 360; 100.241 tools) ni ratings sin votos.
- Pay-to-rank o listings que compran veredicto; si hay sponsor, marcado y fuera
  del orden (TAAFT marca «Ad»: copiar la etiqueta, no el modelo).
- Portal generalista (noticias/robots/fundraising) ni pivote a cursos/planes:
  diluye el único diferenciador.
- Ads entre tarjetas estilo AlternativeTo antes de tener tráfico: rompen la
  lectura de límites, que es el producto.

## Orden sugerido de ataque

1. Prerender hero-stats + 12 tarjetas + noscript (P0, horas).
2. Criterios de inclusión públicos + tratar el ❔ (P0, copy/datos).
3. Chips de búsqueda ES/EN + Cmd+K; logos en tarjetas (P1).
4. RSS/digest de cambios + puertas Submit/Sponsor/donación con chips+QR (P1).
5. README escaparate: screenshot, badges, TOC, categorías humanas (P2).
