# Ataque 10 — Rendimiento/CWV (20) · Offline/PWA (47) · Cabeceras de seguridad (48) · Analítica (49)

Sitio: https://free-tier-radar-9n5.pages.dev/ · Repo: `~/workspace/free-tier-directory`
Método: medición local de archivos + `curl` en vivo (cabeceras y bytes en el cable) + simulación Node del parse/búsqueda/render. Solo informe, sin tocar código.
Fecha de medición: 2026-12-17. Dataset en el momento de medir: **627 servicios**, 635 páginas HTML generadas.

> Nota de honestidad sobre tiempos: el `curl` desde esta VM pasa por un proxy que añade ~31 s fijos por petición (TTFB medido 30,8 s en todo). Esos tiempos **no** son del sitio y se descartan. Lo que sí es válido del curl en vivo: códigos de estado, cabeceras y bytes descargados. Los tiempos de usuario se estiman desde el payload.

## Resumen ejecutivo

La base es buenísima y rara: **5 peticiones, 0 de terceros, 0 imágenes, 0 fuentes web, ~156 KB en el cable**. Casi todo el peso y casi todos los problemas vienen de una sola decisión: la home descarga el dataset entero (655 KB crudos, 147,5 KB en el cable = **94 % del payload**) y renderiza las 627 tarjetas de golpe (~10.400 elementos DOM) en cada tecla del buscador. Lo demás es ausencia total, no mala implementación: **sin PWA/offline, sin cabeceras de seguridad propias, sin analítica de ningún tipo** — y un soft-404 que devuelve 200 + la home para cualquier URL inventada, incluido `/manifest.webmanifest`.

| # | Frente | Veredicto | Severidad global |
|---|--------|-----------|------------------|
| 20 | Rendimiento/CWV | Ligero en red, pesado en DOM y en cada tecla | Media |
| 47 | Offline/PWA | Inexistente; y si el fetch falla, la home muere en «Loading dataset…» | Alta (resiliencia) |
| 48 | Cabeceras seguridad | Solo los defaults de Cloudflare; sin HSTS/CSP/anti-frame | Media |
| 49 | Analítica | Cero. Imposible saber si el lanzamiento funciona | Alta (negocio) |

---

## 20 · Rendimiento / CWV

### Mediciones

Primera carga de la home (5 peticiones, todas same-origin):

| Recurso | Crudo | gzip-9 | Brotli-11 (local) | En el cable (medido) |
|---|---:|---:|---:|---:|
| `index.html` | 4.124 B | 1.781 B | 1.333 B | **1.654 B** (br) |
| `styles.css` | 5.028 B | 1.596 B | 1.305 B | — |
| `app.js` | 9.069 B | 3.241 B | 2.825 B | — |
| `data/services.json` | **655.487 B** | 145.035 B | 115.552 B | **147.552 B** (br) |
| `data/changes.json` | 5.461 B | 1.409 B | 1.211 B | — |
| **Total** | **679.169 B** | ~153 KB | 122.226 B | **~156 KB** (estimado) |

- El JSON es el **96,5 % del crudo y ~94 % del cable**. Todo lo demás es ruido.
- Cloudflare sirve Brotli de calidad baja: 147,5 KB frente a los 115,5 KB de un Brotli-11 local (**+28 %**). No se puede forzar la calidad en Pages; la palanca es adelgazar el JSON, no comprimir mejor.
- A 400 kbps (3G lento) solo el JSON son ~3 s; a 1,6 Mbps, ~0,75 s. Hasta que llega, la home es un titular y «Loading dataset…» (verificado: el rastreador sin JS ve exactamente eso, cero servicios).
- Páginas `/services/*` y `/best/*`: HTML estático ~2,4 KB + CSS, **2 peticiones, 0 JS**. Excelentes. El problema es solo la home.
- `sitemap.xml`: 50.358 B, 635 URLs. Irrelevante para CWV.

### Hallazgos

**20.1 — Se envían campos que la UI no usa. Severidad: media.**
El JSON trae 30 campos por servicio; `app.js` usa 22. Los 8 que viajan gratis: `decision_notes` (22.820 B), `benchmark_source_url`, `regions_source_url`, `context_window`, `trains_on_data_free`, `ads_free_tier`, `commercial_use_free`, `watermark_free`. Recortando solo eso: 655.487 → 522.798 B crudos (−20 %), 145.035 → 128.011 B gzip (**−11 % en el cable**) sin perder ni un píxel de UI. El dataset completo sigue en GitHub (MIT); la web no tiene por qué servirlo entero.
*Fix:* generar `site/data/services.json` como vista recortada en `gen_pages.py` (o un paso de build), no copiar el dataset canónico.

**20.2 — Dataset en dos niveles: la home no necesita las notas. Severidad: media (es la gran palanca).**
Los campos más pesados son texto largo: `free_tier` 87.158 B, `notes` 86.047 B, `tagline` 37.451 B, `source_url` 33.259 B. Una versión «tarjeta mínima» (id, nombre, categoría, tagline, límite, tarjeta, expira, acceso, precio, calidad, especialidad) pesa 266.189 B crudos / 60.747 B gzip / 50.289 B Brotli-11: **−57 % en el cable**. El detalle ya existe como página estática `/services/<id>/`, que es donde la tarjeta enlaza.
*Fix:* home con índice ligero + detalle en la página de servicio (ya generada). Si se quieren notas/modelos en la tarjeta, cargarlos bajo demanda al expandir, no por adelantado para 627.

**20.3 — 627 tarjetas = ~10.383 elementos DOM de golpe. Severidad: media-alta en móvil flojo.**
Medido replicando la plantilla: 16,6 elementos/tarjeta (article + h3 + a + ~4,7 párrafos + 5,9 badges + verified), **1.254 enlaces**, ~192.600 caracteres de texto. Sin paginación, sin «ver más», sin `content-visibility`. La vista tabla son 627 filas × 8 celdas = 5.016 `<td>`. Esto castiga memoria, scroll (layout/paint de una página kilométrica) e INP. Y escala lineal: a 1.000 servicios serían ~16.600 elementos y ~1 MB de JSON crudo; a 2.000, ~33.100 elementos y ~2 MB. El dataset creció de 389 a 627 en un día: este diseño tiene fecha de caducidad cercana.
*Fix (en orden de coste/beneficio):* (1) `content-visibility:auto; contain-intrinsic-size:auto 320px` en `.card` — una línea, el navegador deja de pintar lo que no se ve; (2) renderizar las primeras ~60 y «Mostrar más» / IntersectionObserver; (3) virtualización solo si lo anterior no basta (probablemente no haga falta).

**20.4 — Cada tecla reconstruye el mundo. Severidad: media-alta (INP).**
`#q` escucha `input` sin debounce: cada tecla ejecuta `filtered()` + `sort()` + `innerHTML` completo. Y `matchesQuery` reconstruye el haystack normalizado (NFD + regex) y la lista de palabras de **los 627 servicios en cada tecla**, más distancia de edición ≤1 contra cada palabra. Medido en Node (CPU de escritorio, solo haystack+split+includes, sin edit-distance ni DOM): **13–26 ms/tecla**. En un Android flojo, ×3–5, más el rebuild de hasta 10.383 nodos: INP >200 ms es perfectamente alcanzable escribiendo rápido.
*Fix:* precalcular `hay` y `words` una vez al cargar (guardarlos en el objeto), debounce/rAF de ~80–120 ms, y con el límite de render de 20.3 el coste por tecla cae a casi nada.

**20.5 — Cascada secuencial y CLS al insertar «Recent changes». Severidad: media.**
El JSON solo se pide cuando `app.js` ya se descargó y ejecutó (sin `<link rel="preload" as="fetch">`), y `changes.json` se pide **después** de renderizar, en serie. Al llegar, la sección `#changes` se des-oculta **encima** de la rejilla y empuja las 627 tarjetas hacia abajo: si el usuario ya bajó o está leyendo, eso es un salto de layout de manual (CLS). El texto `#meta` también cambia de «Loading dataset…» a una línea larga que en móvil puede envolver a 2–3 líneas y empujar los controles.
*Fix:* pedir ambos JSON en paralelo (`Promise.all`), precargar `services.json`, reservar altura para `#meta` y para `#changes` (o mover cambios debajo de la rejilla / a su página `/changes/`, que ya existe).

**20.6 — Caché: todo `max-age=0, must-revalidate`. Severidad: media en visitas repetidas.**
Medido en vivo en HTML, CSS, JS y JSON: `Cache-Control: public, max-age=0, must-revalidate` con ETag débil. Cada visita repetida revalida las 5 peticiones: el 304 ahorra bytes, no el RTT. En conexiones de alta latencia eso es el coste dominante del retorno, justo el usuario que se quiere fidelizar. No hay nombres con hash que permitan caché larga.
*Fix:* versionar `app.js`/`styles.css` (hash en el nombre o `?v=`) con `Cache-Control: public, max-age=31536000, immutable`; JSON con `max-age=300, stale-while-revalidate=86400` (el bot actualiza a diario, no al minuto); HTML se queda en `max-age=0`. Todo esto va en el mismo `_headers` del punto 48.

**20.7 — Lo que ya está bien (no tocar).**
0 peticiones a terceros, 0 imágenes (`<img>` en las 635 páginas: 0), 0 fuentes web (system-ui), favicon como data-URI (0 peticiones), CSS de 5 KB, JS de 9 KB sin framework ni build, HTTP/3 anunciado (`alt-svc: h3`), Brotli activo. LCP probable: el `<h1>`/subtítulo estáticos, rápido; el problema no es LCP, es «contenido útil» e INP. No meter un framework ni un bundler para «arreglar» esto: empeoraría todo lo anterior.

**20.8 — Parse del JSON. Severidad: baja.**
`JSON.parse` de 655 KB: ~67 ms en Node en frío. En móvil flojo, cientos de ms de hilo principal bloqueado antes del primer render. Se arregla solo con 20.1/20.2.

---

## 47 · Offline / PWA

**47.1 — No hay PWA en absoluto. Severidad: media.**
Sin `manifest.webmanifest`, sin service worker, sin iconos PNG 192/512, sin `theme-color`, sin `apple-touch-icon`. El único icono es un emoji 📡 en data-URI y solo en la home (las 634 páginas generadas ni eso). No instalable, sin presencia en pantalla de inicio, sin splash. Y ojo: pedir `/manifest.webmanifest` o `/sw.js` devuelve **200 con el HTML de la home** (soft-404, ver 48.4), así que cualquier intento futuro de registrar un SW contra una ruta mal escrita «funcionaría» en silencio hasta explotar en el navegador.

**47.2 — Offline = home muerta, y no solo offline. Severidad: alta (resiliencia).**
`init()` hace `await fetch("data/services.json")` sin `try/catch` y sin comprobar `res.ok`. Si el fetch falla (sin red, corte, 500), la promesa rechaza sin capturar y la página se queda para siempre en «Loading dataset…», con la rejilla vacía **y los controles muertos**, porque los listeners se registran después del `await`. El buscador que el usuario ve no hace nada y nada le dice por qué. Lo mismo si el JSON llega corrupto.
*Fix mínimo (antes que cualquier PWA):* `try/catch` con mensaje de error visible + botón de reintento, registrar listeners antes del fetch o deshabilitar controles con explicación, y comprobar `res.ok`.

**47.3 — Es el candidato perfecto a PWA y cuesta poco. Severidad: oportunidad.**
Todo el sitio útil son ~156 KB estáticos y el dataset cambia una vez al día. Un SW con precache del shell (`/`, CSS, JS, iconos) + `stale-while-revalidate` para los dos JSON da: carga instantánea en visitas repetidas, funcionamiento offline completo (buscar/filtrar entre 627 servicios sin red — el caso de uso es literalmente consultar límites, a menudo con mala conexión), e instalabilidad. Las 627 páginas de servicio no hay que precachearlas: runtime-cache al visitarlas.
*Fix:* manifest (nombre, `display: standalone`, iconos 192/512 + maskable, `theme-color` acorde al fondo claro/oscuro) + SW versionado por hash del build, con estrategia de actualización pensada para el bot diario (no servir un dataset de hace una semana sin avisar: SWR + aviso «datos de <fecha>» usando `verified_at`, que ya se muestra). Registrar el SW también en las páginas generadas (`gen_pages.py`), no solo en la home, o quien entre por Google a `/services/groq/` nunca lo instala. Añadir `404.html` real (48.4) para que el fallback offline no se confunda con el soft-404.

---

## 48 · Cabeceras de seguridad

Medido en vivo con `curl -I`/`-D` sobre `/`, `/app.js`, `/styles.css`, `/data/services.json`, `/no-existe-xyz`, `/manifest.webmanifest`:

**Presentes (defaults de Cloudflare, no hay `_headers`/`_redirects`/`wrangler` en el repo):**
`x-content-type-options: nosniff` · `referrer-policy: strict-origin-when-cross-origin` · `Access-Control-Allow-Origin: *` · `Content-Encoding: br` · `alt-svc: h3` · ETag débil.

**Ausentes en todas las respuestas:** `Strict-Transport-Security`, `Content-Security-Policy`, `X-Frame-Options`/`frame-ancestors`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`.

**48.1 — Sin CSP y con tres bloqueos para ponerla estricta. Severidad: media.**
Hoy un XSS tendría vía libre (sin CSP que lo contenga, con `innerHTML` como mecanismo de render). El escape está bien hecho (`esc()` en todo lo que viene del dataset, `html.escape` en el generador), pero hay tres cosas que impiden una CSP estricta tal cual: el `onclick` inline del botón Copy (`index.html:63`), el `style="padding:24px 0"` inline en las 634 páginas generadas, y el JSON-LD inline (este último es bloque de datos, no ejecutable; verificar en modo report-only). Además `esc()` escapa comillas pero **no valida el esquema de las URL**: un `javascript:` colado en `url`/`source_url` del dataset (que se edita por PR/bot) se renderizaría como enlace clicable ejecutable. Hoy el dataset tiene 1.473 URL https y 6 http, ninguna peligrosa, pero nada lo garantiza mañana.
*Fix:* mover el Copy a `addEventListener`, la clase inline a `styles.css`, validar esquema `https:` al generar/renderizar, y desplegar CSP primero en `Content-Security-Policy-Report-Only`, luego en firme.

**48.2 — Sin HSTS ni anti-frame. Severidad: media-baja.**
Sin HSTS, la primera visita puede degradarse a HTTP (en `*.pages.dev` no hay preload posible por ser subdominio compartido, pero el header sigue protegiendo visitas repetidas). Sin `frame-ancestors`, cualquiera puede embeber la página en un iframe: el riesgo concreto aquí no es un panel admin, es enmarcar la sección de donación y superponer otra dirección USDT sobre la real. Es un sitio que pide dinero por copiar-y-pegar una dirección: el anti-frame no es burocracia.
*Fix:* en `site/_headers` (Pages lo sirve tal cual), algo como:

```
/*
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
  Cross-Origin-Opener-Policy: same-origin
  Referrer-Policy: strict-origin-when-cross-origin
  X-Content-Type-Options: nosniff
/data/*
  Access-Control-Allow-Origin: *
  Cache-Control: public, max-age=300, stale-while-revalidate=86400
```

(Ajustar `connect-src`/`script-src` cuando entre la analítica del punto 49; `style-src 'unsafe-inline'` solo como paso transitorio hasta quitar los estilos inline.)

**48.3 — `Access-Control-Allow-Origin: *` en todo. Severidad: baja.**
En `/data/services.json` es correcto y deseable (dataset MIT reutilizable). En el HTML/JS no aporta nada. Dejarlo solo en `/data/*` como en el snippet.

**48.4 — Soft-404: toda URL inventada devuelve 200 + la home. Severidad: media.**
Verificado: `/no-existe-xyz` y `/manifest.webmanifest` devuelven `200`, `text/html`, 1.654 B idénticos a la home (fallback SPA de Pages). Consecuencias: Google indexa basura como duplicados de la home, los errores de enlace nunca se detectan, `/ads.txt` y `/sw.js` «existen» devolviendo HTML (rompe la verificación de ads y enmascara fallos del SW), y cualquier escáner de seguridad lee un sitio que responde 200 a todo.
*Fix:* `site/404.html` real (en Pages, un `404.html` en la raíz desactiva el fallback SPA y devuelve 404 de verdad), con buscador y enlaces a hubs. La home no es una SPA con rutas de cliente: no necesita fallback para nada.

**48.5 — Menores. Severidad: baja.**
Sin `/.well-known/security.txt`; 2 servicios enlazan por `http://` (amplitude, openweather) — corregir a https en el dataset; los enlaces externos llevan `rel="noopener"` (bien) aunque no usan `target="_blank"`.

---

## 49 · Analítica lista

**49.1 — Cero analítica, cero eventos, cero medición. Severidad: alta (negocio).**
Grep sobre todo el código (`index.html`, `app.js`, `styles.css`, `gen_pages.py`, páginas generadas): ni GA, ni Plausible, ni Umami, ni Cloudflare Web Analytics, ni beacon alguno. Tampoco hay eventos propios. Resultado: no se sabe cuántas visitas hay, de dónde vienen, qué se busca, qué búsquedas dan **cero resultados** (la señal más valiosa para decidir qué servicios añadir), en qué servicio se hace clic, ni si alguien copia la dirección de donación o pulsa la estrella de GitHub. Con un lanzamiento preparado (Show HN / Reddit / dev.to), lanzar sin esto es tirar el único pico de tráfico garantizado sin aprender nada de él. Lo único disponible hoy sería el agregado del panel de Cloudflare y el tráfico de GitHub (que solo guarda 14 días).
*Fix:* instalar **antes** del lanzamiento, no después. Recomendación: Cloudflare Web Analytics (gratis, sin cookies, sin banner de consentimiento, un script; se activa en el panel de Pages o con el beacon manual — el manual permite además eventos). Alternativa si se quieren eventos ricos sin terceros: Umami autoalojado. Evitar GA4: peso, consentimiento y fricción innecesarios para este sitio.

**49.2 — Taxonomía de eventos mínima (lo que hay que medir desde el día 1).**
Con un solo listener delegado en `document` se cubre casi todo, sin tocar las 627 tarjetas:

| Evento | Por qué |
|---|---|
| `search` (término, nº resultados) | Qué pide la gente; los cero-resultados = roadmap del dataset |
| `search_zero` | Huecos del catálogo, la métrica más accionable |
| `outbound_click` (id servicio, origen: tarjeta/tabla/página) | Qué servicios valen; prueba de valor para sponsors |
| `filter_change` / `view_table` | Si los filtros y la comparativa se usan o sobran |
| `copy_donation` / `star_click` | El embudo de ingresos, hoy invisible |
| `hub_view` / `service_view` | Qué páginas SEO funcionan (las 634 generadas tampoco miden nada) |

Privacidad: términos de búsqueda solo agregados, sin identificadores; decirlo en una línea en el footer. Sin cookies no hace falta banner.

**49.3 — Preparación para anuncios: a medias y con una trampa. Severidad: media.**
Existe `.ad-slot{min-height:90px;display:none}` en el CSS (reserva de altura pensada para no causar CLS: bien), pero **no hay ningún slot en el HTML**, ni `ads.txt` — y pedir `/ads.txt` devuelve la home con 200 (48.4), que una red publicitaria parseará como ads.txt inválido. Tampoco hay página de privacidad, que las redes exigen. Cuando llegue el tráfico: slot real en el HTML con la altura reservada ya prevista, `ads.txt` de verdad, privacidad de una página, y la CSP del punto 48 ampliada para la red elegida (decidirlo junto, no por separado: Adsterra y similares exigen scripts de terceros que una CSP estricta bloquea).

**49.4 — Atribución. Severidad: baja.**
Los enlaces salientes no llevan `utm_`/`ref` (no se puede demostrar a un servicio cuánto tráfico se le manda: argumento comercial perdido) y las campañas entrantes no se capturan en ningún sitio. Añadir `?ref=free-tier-radar` a los salientes donde no rompa la URL, y UTMs en los enlaces del lanzamiento.

---

## Orden de ataque recomendado

1. **Analítica antes del lanzamiento** (49.1/49.2) — es lo único con fecha de caducidad: el pico de Show HN no se repite.
2. **Error visible si el fetch falla** (47.2) — 10 líneas, evita la home muerta silenciosa.
3. **`_headers` + `404.html`** (48.2/48.4/20.6) — un archivo y una página: HSTS, CSP report-only, anti-frame, caché larga, adiós soft-404.
4. **Recortar el JSON** (20.1, luego 20.2) — −11 % inmediato, −57 % con índice ligero.
5. **`content-visibility` + render por tandas + precalcular búsqueda** (20.3/20.4) — INP y scroll en móvil flojo.
6. **PWA** (47.3) — manifest + SW sobre la base ya cacheada; offline completo por ~156 KB.
7. **CSP en firme** tras quitar inline handlers/estilos (48.1).

Lo que **no** hacer: framework/bundler, GA4, imágenes de logos por servicio (rompería el 0-imágenes que hace esto rápido), ni virtualización compleja antes de probar `content-visibility`.
