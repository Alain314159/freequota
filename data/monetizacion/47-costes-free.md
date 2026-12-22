# 47 — Techos gratuitos Cloudflare/GitHub: dónde rompe FreeQuota al crecer

Fecha: 2026-12-22. Alcance: solo análisis, sin código y sin gasto. Estado de partida
(PIZARRA.md): 628 servicios, 52 pageviews acumulados, 0 donaciones. Es decir, hoy el
consumo es ~0% de cualquier techo; este informe es para saber qué se agota primero
si el tráfico llega, y qué NO hay que temer.

## Resumen en una frase

El sitio estático es prácticamente infinito gratis; el primer muro real es el
Worker compartido (100.000 peticiones/día para TODA la cuenta), y se llega a él
con ~50.000 visitas/día a la portada, con un badge viral, o con abuso de los
endpoints públicos — no con tráfico SEO a las páginas de servicio, que no tocan
el Worker. Al romper, no llega factura: el Worker devuelve error 1027 hasta
medianoche UTC y caen donaciones/analytics/badges, pero el sitio sigue en pie.

## Arquitectura actual medida en el repo

- `site/`: 699 ficheros, 4,66 MB. 628 páginas de servicio estáticas puras
  (ninguna carga `app.js` ni llama al Worker: verificado por grep).
- Portada: ~185 KB gzip por visita fría, de los que 154 KB son
  `data/services.json` (665 KB sin comprimir), 19 KB `app.js`, resto HTML/CSS/
  `changes.json`. Con caché del navegador, visitas repetidas pesan mucho menos.
- Portada = 2 peticiones al Worker por visita: `POST /api/event` (pageview,
  `site/app.js:1248`) y `GET /api/donors` al cargar (`loadDonors()`), más un
  `search_zero` ocasional. Cada `/api/event` = 1 escritura D1 (upsert en
  `analytics_counters`).
- Worker `free-tier-radar-donations` (`worker/wrangler.toml`): cron `*/5`
  = 288 invocaciones/día aunque no entre nadie, con ≥2 escrituras D1 por poll
  (cursor + last_poll) ≈ 576 escrituras/día de base. Endpoints públicos sin
  autenticación: `/api/donors`, `/api/stats`, `/api/health`, `/badge/<id>.svg`
  (Cache-Control 3600, pero en `workers.dev` no hay caché de borde de
  Cloudflare delante: cada hit que no cachee el navegador/proxy llega al Worker).
- GitHub: repo público, 1 workflow diario (`weekly-check.yml`, timeout 60 min),
  sin artifacts ni caché de Actions. `.git` 54 MB en disco, pack 4,5 MB;
  `data/snapshots.json` 8,5 MB reescrito a diario por el bot.

## Techos oficiales (verificados 2026-12-22)

Cloudflare Pages Free: peticiones estáticas y ancho de banda ilimitados;
500 builds/mes (1 concurrente, timeout 20 min); 20.000 ficheros/sitio;
25 MiB/fichero; 100 proyectos/cuenta.
(https://developers.cloudflare.com/pages/platform/limits/ vía resúmenes que citan
la doc oficial actualizada sep–nov 2026.)

Cloudflare Workers Free: 100.000 peticiones/día por CUENTA (compartido entre
todos los Workers y Pages Functions de la cuenta, resetea 00:00 UTC, error 1027
al pasar), 10 ms CPU/invocación, 50 subrequests.
D1 Free: 5 M filas leídas/día, 100.000 filas escritas/día, 5 GB totales,
500 MB por base de datos, 10 bases.
(https://developers.cloudflare.com/workers/platform/pricing — resultado oficial.)

GitHub: repo público = Actions en runners estándar gratis sin límite de minutos
(privado sería $12/mes incluidos ≈ 2.000 min Linux en Free); job máx. 6 h,
20 concurrentes en Free; artifacts 500 MB, caché 10 GB/repo (no usados aquí).
Repo: recomendado <1 GB, fuertemente <5 GB, fichero bloqueado >100 MiB.
GitHub Pages (no se usa): 100 GB/mes soft, sitio ≤1 GB.
(https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

## Escenarios de tráfico (portada vs páginas de servicio)

Supuesto: visita a portada = 2 peticiones Worker + 1 escritura D1 + 185 KB;
visita a página de servicio = 0 Worker + ~1,5 KB gzip. Base fija: 288 cron/día.

| Visitas/día | Si todo es portada: Worker/día | D1 escritas/día | Ancho banda/mes | Veredicto |
|---|---|---|---|---|
| 1.000 | ~2.300 (2 %) | ~1.600 (2 %) | ~5,6 GB | Nada |
| 10.000 | ~20.300 (20 %) | ~10.600 (11 %) | ~56 GB | Nada en CF; ya rozaría el soft de GitHub Pages |
| 50.000 | ~100.300 (100 %) | ~50.600 (51 %) | ~278 GB | **Rompe el Worker** |
| 100.000 | ~200.300 (200 %) | ~100.600 (101 %) | ~555 GB | Worker y D1 escritos rotos |

Si el tráfico es SEO a páginas de servicio (lo esperable: 628 páginas indexables
contra 1 portada), 100.000 visitas/día no consumen ni una petición de Worker ni
una escritura D1, y el ancho de banda estático no se mide. El crecimiento bueno
es gratis de verdad; el crecimiento «viral a la portada» tiene techo en ~50k/día.

## Puntos de ruptura, en orden probable

1. **Worker 100k/día compartido (el muro principal).** No solo portada: un badge
   `/badge/*.svg` embebido en un README popular, o el dataset/API si se expone
   vía Worker (ver informe 18), consume la misma cuota que donaciones. Y es por
   cuenta: cualquier otro Worker del mismo account (el subdominio
   `tienda-ul5r2q.workers.dev` sugiere que la cuenta aloja más cosas) resta del
   mismo saco — verificar en el dashboard cuánto consumen los demás antes de
   fiarse del 100 % para FreeQuota. Al agotarse: 1027 hasta medianoche UTC;
   pledge/claim/donors/event/badge caídos, sitio estático intacto. Falla
   degradada, no catastrófica, y sin factura sorpresa en plan Free.
2. **Abuso de endpoints públicos (antes que el tráfico legítimo).** `/api/stats`
   hace 6 consultas con GROUP BY sobre `analytics_counters` sin autenticación:
   cuando la tabla tenga ~10.000 filas (días × claves), ~500 llamadas a stats
   agotan los 5 M de filas leídas/día. El rate-limit de `/api/event` es por IP
   (60/min) y en memoria por isolate: un bot distribuido quema los 100k en
   minutos. En `workers.dev` no hay WAF/rate-limiting de zona que lo frene.
3. **D1 escrituras 100k/día.** Llega casi a la vez que el Worker si cada visita
   escribe su pageview (~99k eventos/día). Las lecturas (5 M/día) sobran salvo
   abuso de stats (punto 2). Almacenamiento: contadores agregados crecen
   lentísimo; 500 MB por base no es un problema en años.
4. **Builds de Pages 500/mes.** El bot diario = ~30/mes (6 %). El riesgo es el
   trabajo en ráfagas: el 17–18 dic hubo 57 commits en 2 días en local; si cada
   push a producción dispara build y se sostienen >16 pushes/día, se agota el
   mes y los despliegues esperan. También es cuota de cuenta si hay otros
   proyectos Pages. Mitigación gratis: agrupar pushes.
5. **Ficheros 20.000/sitio.** Hoy 699 (3,5 %). A ~1,11 ficheros/servicio, el
   techo llega a ~18.000 servicios (28× el catálogo actual). Lejos, pero es el
   techo que convierte «añadir idiomas/páginas por servicio» en multiplicador:
   cada idioma completo suma ~628 ficheros.
6. **Tamaño de repo / snapshots.** Pack 4,5 MB hoy; `snapshots.json` (8,5 MB)
   reescrito a diario es el motor de crecimiento del historial. El recomendado
   de GitHub es 1 GB: hay margen de ~200× el pack actual, pero conviene mirar
   el tamaño cada trimestre; si el catálogo crece 10×, snapshots ~85 MB sigue
   bajo el bloqueo de 100 MiB/fichero, pero el historial engordará rápido.
   Actions en repo público no es techo (minutos ilimitados); si el repo se
   hiciera privado, el workflow diario a 60 min de timeout podría acercarse a
   los 2.000 min/mes incluidos — **mantenerlo público es estructural**, no solo
   marketing.
7. **Lo que NO rompe:** ancho de banda y peticiones estáticas en Cloudflare
   (ilimitados), CPU del Worker en uso normal (badge/sha/JSON caben en 10 ms;
   la espera de RPC no cuenta), GitHub Pages no se usa — y menos mal: con
   185 KB/visita, su soft de 100 GB/mes se alcanzaría a ~18.000 visitas/día a
   portada. No migrar el hosting a GitHub Pages.

## Mitigaciones gratuitas (para cuando haga falta, ninguna urgente hoy)

Ordenadas por impacto/esfuerzo; todas necesitan sí de Alain antes de tocar código:

1. Quitar el pageview propio y quedarse con Cloudflare Web Analytics (el beacon
   ya está en `site/index.html`): elimina 1 petición Worker + 1 escritura D1 por
   visita y duplica el techo de portada a ~100k/día. Se pierde el contador
   propio por path/search_zero, que es justo el dato útil… alternativa: muestrear
   1 de cada 10 eventos cuando el tráfico pase de ~10k/día.
2. Cargar `/api/donors` solo al hacer scroll/clic en la zona de donaciones, o
   cachear la respuesta en el Worker (Cache API): hoy se paga 1 petición por
   visita para un muro que casi nadie mira.
3. Cachear badges de verdad (Cache API en el Worker) antes de promocionar el
   badge: es la vía más probable de quemar la cuota sin ganar visitas.
4. Proteger `/api/stats` (token o caché de 1 h): cierra el vector de filas
   leídas más barato de abusar.
5. Adelgazar la portada: `services.json` es el 83 % del peso. No es coste
   (CF no mide), pero sí conversión en conexiones lentas; y si algún día se
   sirve el dataset a terceros, que sea el fichero estático de Pages, nunca el
   Worker.
6. Vigilancia gratis: revisar 1 vez/mes en el dashboard de Cloudflare
   (Workers → peticiones/día, D1 → filas, Pages → builds) y tamaño del repo en
   GitHub. Umbrales de aviso: Worker >30k/día sostenido, builds >300/mes,
   repo >200 MB.

## Qué necesita sí de Alain

- Nada hoy: a 52 pageviews, todos los techos están al ~0–6 %.
- Confirmar (solo mirar el dashboard, sin gastar) qué otros Workers/Pages
  comparten la cuenta de Cloudflare y cuánto consumen: es el único número que
  puede bajar el techo real por debajo de lo calculado aquí.
- Antes de promocionar badges/API o de una campaña que pueda traer >10k
  visitas/día a la portada: aprobar las mitigaciones 1–4.
- Ninguna opción de pago se propone: al llegar a un techo, el sistema se degrada
  unas horas (Worker) o espera (builds), no factura.
