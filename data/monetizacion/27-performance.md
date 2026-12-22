# 27 — Performance / Core Web Vitals y preparación para anuncios sin dañarlos

Reviewer 27/50 · 2026-12-22 · Solo lectura: sin código, sin gasto, sin publicar/contactar.
Alcance: sitio estático en Cloudflare Pages (`site/`, 687 HTML, 6,2 MB) y qué pasaría al meter anuncios.

## Veredicto en una línea

El sitio es hoy de los más ligeros posibles (subpáginas sin nada de JS) y **ese es un activo de monetización**: se puede meter **un** anuncio bien puesto sin perder Core Web Vitals, pero la portada ya gasta casi todo el presupuesto en el dataset (154 KB gzip) y el CSS ya trae una trampa de CLS (`.ad-slot{display:none}`); si el anuncio se mete «como viene» de la red (script en el `<head>`, tamaño responsive sin reservar, auto-ads), se pierde justo la ventaja que hoy diferencia a FreeQuota.

## Evidencia (medida en el repo hoy, no estimada de memoria)

### Peso real por plantilla (gzip local; Cloudflare sirve brotli, algo menos)

| Plantilla | HTML | CSS | JS | Datos | Total aprox. | Peticiones |
|---|---|---|---|---|---|---|
| Portada `/` | 8,1 KB (3,1 gz) | 14,5 KB (3,7 gz) | `app.js` 65,1 KB (19,5 gz) + beacon CF | `services.json` 680 KB (**154,5 gz**) + `changes.json` 4,5 gz | **~185 KB gz** | ~8 + **60 favicons** |
| `/services/<id>/` (ej. groq) | ~5,9 KB (~1,8 gz) | 3,7 gz | **0** | 0 | **~5,5 KB gz** | 2 |
| `/best/<hub>/` (ej. free-llm-apis) | 20,8 KB (6,3 gz) | 3,7 gz | **0** | 0 | **~10 KB gz** | 2 |
| `/es/` | 4,3 KB (1,5 gz) | 3,7 gz | 0 | 0 | ~5 KB gz | 2 |

- **Solo 1 de 687 HTML tiene `<script>`**: la portada. Las 686 páginas generadas por `scripts/gen_pages.py` son HTML+CSS puros, sin beacon siquiera. Fuentes del sistema (`system-ui`), cero imágenes propias, favicon SVG inline en data-URI. Esto es, en la práctica, LCP de texto casi instantáneo y CLS ~0 en todo lo que Google indexa como landing (`/best/*`, `/services/*`, `/compare/*`, `/alternatives/*`).
- La portada es la excepción: todo el contenido útil depende de una cadena secuencial — parsear `app.js` (sin `defer`, aunque va al final del body) → `fetch(data/services.json)` → indexar 628 servicios → `innerHTML` de 60 tarjetas. Sin JS o con red lenta, la portada es un buscador vacío («Loading dataset…»); las subpáginas no tienen ese problema.
- Terceros actuales en portada: beacon de Cloudflare (con `defer`, bien), POST de analytics al worker, `fetch /api/donors`, y **60 favicons a `www.google.com/s2/favicons`** (uno por tarjeta visible). Los favicons van con `loading="lazy"`, `width/height=24` y `referrerpolicy="no-referrer"` (bien para CLS), pero son 60 peticiones a un tercero y Google ve la IP del visitante 60 veces — choca con el «no cookies, no personal data» del footer más que cualquier anuncio discreto.
- Caché (`site/_headers`): solo `/data/*` tiene `Cache-Control: public, max-age=3600`. `app.js` y `styles.css` no tienen cabecera propia ni nombre con hash: en visitas repetidas se revalidan (barato con ETag, pero es una ida y vuelta antes de pintar). Tampoco hay `preload` del JSON, así que su descarga espera a que `app.js` se descargue y ejecute.
- **No hay medición**: ni Lighthouse CI, ni PageSpeed en el workflow (`weekly-check.yml` es del bot de datos), ni RUM de web-vitals. Con 52 pageviews no existe dato de campo (CrUX necesita mucho más tráfico), así que hoy **nadie puede afirmar un número de LCP/INP/CLS real**; lo de abajo son riesgos leídos del código, no mediciones. Cualquier afirmación «estamos en verde» sin correr Lighthouse sería inventada.

### Riesgos CWV actuales, por métrica

**LCP** — Subpáginas: sin riesgo serio (texto, 2 peticiones, CDN). Portada: el H1 estático pinta pronto, pero el contenido que el usuario vino a ver (tarjetas) espera a ~185 KB gz + parseo de 680 KB de JSON; en un Android gama baja con 4G floja eso es el LCP *percibido* aunque el LCP medido salga «bien» por el H1. El JSON es el 83 % del peso: los campos más gordos son `notes` (~91 KB crudos), `free_tier` (~81 KB), `regions` y `benchmark` (~26 KB c/u) — varios ni se pintan en la tarjeta.

**CLS** — Subpáginas: ~0 (sin JS, sin imágenes sin tamaño, sin fuentes web). Portada: tres saltos programados: (1) `#meta` pasa de «Loading dataset…» al conteo; (2) la sección `#changes` nace `hidden` y se desoculta tras el segundo fetch, empujando resultados si el usuario ya bajó; (3) la rejilla vacía se llena con 60 tarjetas y empuja `#support` miles de píxeles — si el usuario hizo scroll o tocó un preset de donación antes de que cargue el JSON, eso cuenta como shift y además es un fallo de UX justo en el bloque que monetiza hoy. No hay `min-height`/esqueleto reservado para rejilla ni para cambios.

**INP** — Solo portada: cada pausa de tecleo (debounce 150 ms, bien) re-puntúa 628 servicios y re-renderiza 60 tarjetas con `innerHTML` completo, favicons incluidos. En escritorio sobra; en gama baja es el candidato a INP >200 ms. No hay `content-visibility` en tarjetas ni paginación menor en móvil (`PAGE_SIZE=60` fijo).

## Preparación para anuncios: qué hay y qué falta

Lo que ya existe: `.ad-slot{min-height:90px;display:none}` en `styles.css:37` con comentario «reserved: enable when ads go live» — **pero ningún HTML usa la clase**, y tal como está es una trampa: `display:none` no reserva nada; el día que se active, el hueco aparecerá de golpe (CLS) y 90 px solo cuadra con leaderboard de escritorio (728×90); en móvil el formato típico es 320×50/100 o 300×250, así que el anuncio o desborda o deja hueco distinto al reservado en cada breakpoint.

Bloqueo técnico real: la CSP de `_headers` (`default-src 'self'`, `script-src` solo self+inline+cloudflareinsights, `img-src` acotado, sin `frame-src`) **impide cargar cualquier red publicitaria** (Adsterra, A-ADS, EthicalAds, Carbon…): script, iframe, imágenes y conexiones del anuncio serían bloqueados. Meter anuncios exige abrir la CSP a los dominios de la red elegida — decisión de seguridad/privacidad, no solo de rendimiento: un script de red de anuncios en la página puede leer el DOM (incluida la dirección de donación y lo que el usuario teclee en el buscador). Un iframe sandboxed de tamaño fijo (estilo A-ADS) limita eso mucho más que un script con acceso total (estilo Adsterra).

## Plan propuesto (orden impacto/esfuerzo, todo $0, nada aplicado)

### Antes de cualquier anuncio (protege lo que ya monetiza: SEO + donación)

1. **Pre-renderizar las primeras tarjetas en el HTML de portada** al generar (o un esqueleto con `min-height` realista de rejilla + reservar `#meta` y `#changes`). Arregla a la vez LCP percibido, CLS del bloque de donación y portada sin JS. Impacto alto / esfuerzo medio.
2. **Adelgazar el payload de portada**: servir un JSON «de búsqueda» sin `notes`/`regions`/`benchmark_source_url`/`regions_source_url` (el dataset completo sigue publicado para descarga/API) o truncar campos largos. Objetivo: de 154 KB gz a <80 KB. Y `<link rel="preload" as="fetch">` del JSON para que descargue en paralelo con `app.js`. Impacto alto / esfuerzo bajo-medio.
3. **Caché con versión**: `app.js?v=<hash>` y `styles.css?v=<hash>` + `Cache-Control: public, max-age=31536000, immutable` para esos assets; `/data/*` con `stale-while-revalidate`. Visita repetida ≈ 0 red. Impacto medio / esfuerzo bajo.
4. **Favicons sin Google**: avatar de letra con CSS o sprite generado en build. Quita 60 peticiones y la fuga de IP a Google; de paso hace creíble el «no personal data» cuando haya anuncios. Impacto medio / esfuerzo bajo.
5. **INP**: `content-visibility:auto` + `contain-intrinsic-size` en `.card`, y `PAGE_SIZE` 24–30 en pantallas estrechas. Impacto medio / esfuerzo bajo.
6. **Medir antes de tocar**: Lighthouse (móvil, throttling) sobre `/`, un `/best/*` y un `/services/*`, guardado como línea base en el repo; repetir tras cada cambio y tras meter el anuncio. Sin línea base, «el anuncio no daña» es una opinión. PageSpeed Insights es gratis y no exige cuenta para consultas sueltas. Impacto alto (decisión) / esfuerzo mínimo.

### El anuncio, si Alain dice sí (presupuesto y reglas duras)

- **Dónde**: primero en subpáginas estáticas (`/best/*` y `/services/*`, bajo el contenido principal / antes del footer), que es donde aterriza el tráfico SEO y donde hoy sobra presupuesto (5–10 KB). **No en la portada** en la primera fase: es la única página con JS, CLS e INP en juego y contiene el bloque de donación; si luego va, que sea tras `#support`, nunca entre buscador y resultados ni entre tarjetas (rompe el escaneo y el INP al re-renderizar).
- **Cuántos**: uno por página al principio. Cada slot extra multiplica peticiones, CLS potencial y ruido; con el tráfico actual el segundo slot no paga ni el riesgo.
- **Cómo carga**: nunca en el `<head>` ni síncrono; `defer`/async como mínimo, idealmente carga diferida con `IntersectionObserver` cuando el slot se acerca al viewport (bajo el pliegue = coste cero para LCP si el usuario no baja) o tras `load`+idle. Nada de auto-ads, viñetas/interstitials, popunders ni sticky que empuje contenido: son los formatos que destruyen CLS/INP y la confianza, y varios violan políticas de buscadores.
- **Reserva de espacio**: el contenedor nace visible con el tamaño exacto por breakpoint (`min-height`/`aspect-ratio` para 728×90 escritorio y 320×100 o 300×250 móvil, centrado, fondo neutro y etiqueta «Ad»/«Publicidad» que ya ocupa su línea). Si la red no rellena, el hueco se queda (o colapsa solo si está fuera del viewport): colapsar a la vista es CLS igual que aparecer.
- **Presupuesto**: anuncio ≤ ~50 KB gz de JS propio y ≤ ~10 peticiones, sin fuentes web ni vídeo autoplay; si la red no puede garantizar tamaño fijo e iframe, no encaja con este sitio. Preferir redes de iframe fijo y sin cookies de rastreo (encaja con el posicionamiento «sin cookies» y evita banner de consentimiento, que él solo ya es un golpe de CLS/INP y de conversión).
- **CSP mínima**: abrir solo los dominios exactos de la red elegida en `script-src`/`frame-src`/`img-src`/`connect-src`, nada de `*` ni `'unsafe-eval'` si se puede evitar; documentar en `_headers` por qué cada dominio está. Revisar también `ads.txt` si la red lo pide (archivo estático, coste cero).
- **Verificación**: Lighthouse antes/después en las 3 plantillas + prueba en Android real gama baja si se puede; criterio de aceptación previo: LCP móvil <2,5 s, CLS <0,1, INP <200 ms en laboratorio, y sin desplazamiento visible del contenido al cargar el anuncio. Si no pasa, se quita el slot, no se «optimiza» a ciegas.

### Lo que no recomiendo

- Meter el script de la red «para probar» en producción sin línea base ni reserva de espacio: el daño CLS/SEO se hace en el primer despliegue.
- Anuncios en la portada entre tarjetas o pegados al buscador sticky: compiten con la única acción que convierte (buscar → donar/star).
- Redes que exigen script con acceso total al DOM en páginas con la dirección USDT y formularios de claim: superficie de riesgo desproporcionada para el ingreso esperable con 52 pageviews.
- Perseguir 100/100 de Lighthouse como fin: el objetivo es CWV en verde con margen y que la donación no salte; el resto es vanidad.

## Necesita sí de Alain

1. Correr la línea base de Lighthouse/PageSpeed (gratis, sin cuenta; pero es salir a un servicio externo con la URL pública — sí/no).
2. Aplicar los arreglos previos 1–5 (son código: `gen_pages.py`, `app.js`, `styles.css`, `_headers`; este informe no toca nada).
3. Elegir red publicitaria y formato (decisión suya con los datos de otros revisores) y, con ella, aprobar la apertura concreta de la CSP y si el anuncio va también en portada.
4. Criterio de aceptación CWV anterior como condición para mantener el anuncio, o el umbral que él prefiera.

Sin ese sí: no se ha modificado código, no se ha gastado nada y no se ha contactado a ninguna red.
