# Ataque 11 — Accesibilidad (21, 22), print (29), footer (37), navegación (38)

Sitio: https://free-tier-radar-9n5.pages.dev/ · Repo: `~/workspace/free-tier-directory`
Método: inspección de `site/index.html`, `site/app.js`, `site/styles.css`, `scripts/gen_pages.py` y conteo sobre las 635 páginas HTML generadas (1 home + 627 servicios + 6 hubs + 1 cambios). Sin cambios de código. Frentes reclamados en `data/PIZARRA-DISENO.md` como ataque-11.

## Resumen ejecutivo

La base semántica de la home es decente (header/main/footer, h1→h2→h3, `<article>` por tarjeta, botones y enlaces reales, labels en checkboxes), pero el sitio **no tiene navegación** (0 elementos `<nav>` en 635 páginas; los 6 hubs `/best/` y `/changes/` son huérfanos desde la home), **no tiene ningún estilo de foco** (`:focus` aparece 0 veces en el CSS y el buscador lleva `outline:none`), **no anuncia resultados** a lectores de pantalla (0 `aria-live`), y **no tiene CSS de impresión** (0 `@media print`), con el agravante de que en modo oscuro imprimir puede salir texto casi blanco sobre blanco. El footer existe en dos versiones inconsistentes y ninguna sirve como red de seguridad navegable.

---

## 21 · Accesibilidad teclado / foco

### 21.1 [ALTA] Sin indicador de foco propio; el buscador lo elimina explícitamente
- Evidencia: `grep :focus site/styles.css` → 0 resultados. `#q{...outline:none;...}` (styles.css, última regla) y `.searchbar input{outline:0}`. El buscador tiene borde morado permanente de 2px, así que enfocado y sin enfocar se ven idénticos.
- El resto de controles (selects, chips, enlaces de tarjeta) depende del outline por defecto del navegador, inconsistente entre navegadores y fácil de perder sobre tarjetas con sombra.
- Fix: `:focus-visible{outline:3px solid var(--p500);outline-offset:2px}` global; en `#q` cambiar sombra/borde al enfocar en vez de quitar el outline; `.card:focus-within` con el mismo realce que `:hover`.

### 21.2 [ALTA] ~1.263 paradas de Tab en la home, sin skip link ni atajos
- Evidencia: 627 servicios × 2 enlaces por tarjeta (título + «official source», app.js `render()`) = 1.254, más 6 controles, Copy, Star y footer. No hay skip link (0 coincidencias de «skip» en 635 páginas), ni paginación, ni «volver arriba», ni atajo `/` para buscar ni `Esc` para limpiar.
- Un usuario de teclado que quiera llegar a Support o al footer tabula más de mil veces.
- Fix: skip link a `#results-title`/`main`; paginar o «ver más» (frente 33) reduce paradas; atajo `/` enfoca el buscador; enlace «Back to top» tras la rejilla.

### 21.3 [MEDIA] El buscador sticky puede tapar el elemento enfocado
- Evidencia: `#q{position:sticky;top:12px;z-index:10}` sin `scroll-padding-top` en `html` ni `scroll-margin-top` en secciones (0 coincidencias). Al tabular, el navegador desplaza el enlace enfocado a la parte superior, donde queda bajo el buscador pegajoso. Igual al llegar a `/#support` desde las 634 páginas generadas: el título puede quedar tapado.
- Fix: `html{scroll-padding-top:96px}` y `section{scroll-margin-top:96px}`.

### 21.4 [MEDIA] Estado de los toggles casi invisible; CSS `.active` muerto
- Evidencia: styles.css define `.controls .toggle.active` y `.chip.active`, pero app.js nunca añade la clase `active`. El único indicador de «No card required» activado es el checkbox nativo pequeño dentro de la pastilla; al tabular, el foco cae en ese checkbox diminuto, no en la pastilla de 44px.
- Fix: en el handler `change`, alternar `.active` en el label; `.toggle:focus-within` con outline de pastilla completa.

### 21.5 [MEDIA] Botón de vista sin estado programático; Copy sin confirmación accesible
- Evidencia: `#viewtoggle` cambia su texto («Compare as table» ↔ «View as cards») pero no lleva `aria-pressed`. El botón Copy (index.html, `onclick` inline) cambia a «Copied» y nunca revierte ni se anuncia; si `navigator.clipboard` falla (contexto no seguro, permiso denegado) no hay fallback ni mensaje de error: el usuario cree que copió una dirección USDT y puede pegar otra cosa. Esto último es riesgo real con dinero.
- Fix: `aria-pressed` en viewtoggle; Copy con `try/catch`, mensaje en región `aria-live="polite"` y reversión del texto a los 2 s.

### 21.6 [BAJA] Hover sin equivalente de foco; movimiento sin `prefers-reduced-motion`
- Evidencia: `.card:hover{transform:translateY(-2px)}` y `.card h3 a:hover` sin `:focus-within`/`:focus`; 0 `@media (prefers-reduced-motion)` y 0 `forced-colors`. La transición es corta (0,15 s), impacto bajo, pero en modo de colores forzados (Windows HC) badges y botones pierden fondo sin borde de reserva.
- Fix: bloque reduced-motion que anule transform/transición; `border:1px solid` en badges/botones para forced-colors.

### 21.7 [BAJA] Tabla comparativa: región de scroll no enfocable
- Evidencia: `#tablewrap` no tiene `overflow-x:auto` ni `tabindex="0"`/`role="region"`/`aria-label`; la tabla de 8 columnas con `width:100%` se comprime hasta lo ilegible en pantallas estrechas en vez de desplazar, y si desplaza, el teclado no puede desplazarla.
- Fix: envolver con `overflow-x:auto`, `tabindex="0"`, `role="region"`, `aria-label="Services comparison table"`.

**Lo que está bien:** controles con `min-height:44px`; checkboxes envueltos en `<label>`; selects y buscador con `aria-label`; botones reales `<button>`; sin `tabindex` positivos; el foco no se pierde al teclear (el re-render no toca `#q`).

---

## 22 · Lector de pantalla / semántica / ARIA

### 22.1 [ALTA] Filtrar/buscar no anuncia nada
- Evidencia: 0 `aria-live`, 0 `role="status"` en todo el sitio. `render()` actualiza `#results-title` a «Services (N)» y muestra/oculta `#empty`, pero un lector de pantalla no se entera de cuántos resultados quedan ni de que no hay ninguno. Tampoco se anuncia «Loading dataset…» → cargado, ni la aparición de Recent changes.
- Fix: `<p class="sr-only" role="status" aria-live="polite">` actualizado con «N services» (con debounce ~300 ms al teclear); `#empty` dentro de esa región o con `role="status"`.

### 22.2 [ALTA] 634 de 635 páginas sin `<main>` ni `<nav>`
- Evidencia: conteo sobre `site/**/*.html`: `<main>` en 1 archivo, `<nav>` en 0, `<header>` y `<footer>` en 635. La plantilla de `scripts/gen_pages.py` (`page()`) envuelve todo en `<div class="wrap">`: el contenido principal de servicios/hubs/cambios no es un landmark, así que «saltar al contenido principal» no existe donde más falta hace (hubs con 60 enlaces).
- Fix: en `page()`, `<main>` alrededor del cuerpo y `<nav aria-label="Breadcrumb">` o nav principal; regenerar.

### 22.3 [MEDIA] Enlaces repetidos sin contexto: «official source» ×627, «official page» ×627
- Evidencia: app.js genera `<a ...>official source</a>` en cada tarjeta; gen_pages.py `<a>official page</a>` en cada servicio. En la lista de enlaces del lector de pantalla son 627 entradas idénticas. Además el mismo nombre enlaza a sitios distintos según la vista: en tarjetas el título va a `/services/<id>/`, en tabla va a la web externa (`s.url`), sin indicar «externo» en ningún caso.
- Fix: texto tipo «Official source for {name}» o `aria-label`; marcar externos con «(external)» visual o sr-only; unificar destino del nombre entre vistas.

### 22.4 [MEDIA] Tablas sin `scope` ni `<caption>`
- Evidencia: 3.540 `<th>` en 628 archivos, 0 `scope=`, 0 `<caption>`. En páginas de servicio los `<th>` son cabeceras de fila («Free tier», «Access»…) sin `scope="row"`; la tabla comparativa no tiene caption que la describa.
- Fix: `scope="col"` en la comparativa + `<caption class="sr-only">`; `scope="row"` en la plantilla de servicio.

### 22.5 [MEDIA] Hubs y cambios: divs en vez de lista, fechas sin `<time>`, texto cortado a mitad de frase
- Evidencia: `/best/free-llm-apis/` son 60 `<div class='change'>` sin `<ul>/<li>` ni encabezados por ítem; `/changes/` igual con 29 divs y fechas en `<b>` (0 `<time>` en todo el sitio; «Verified 2026-12-17» también texto plano). La home sí usa `<ul id="changes-list">`: inconsistencia. En hubs, `s['free_tier'][:140]` corta sin elipsis: el lector (y cualquiera) recibe frases truncadas a mitad de palabra sin saber que falta texto.
- Fix: `<ul><li>` con `<time datetime>`, elipsis «…» o texto completo, y enlace «details» si se trunca.

### 22.6 [MEDIA] Emoji como único portador de significado y ruido al leer
- Evidencia: app.js antepone 🆓/💳/📊/🌍 a líneas de tarjeta y ✅/❌ en tabla; index.html lleva 📡 en el h1, ⚠️ en el aviso de red y ⭐ en el enlace de GitHub. Los lectores los verbalizan («globo terráqueo», «gratis»…) en cada una de las 627 tarjetas: ruido masivo. La columna «Card?» sí lleva Yes/No, bien; pero 🆓 vs 💳 distingue modelos gratis/de pago solo por emoji + texto «Models:»/«Paid unlocks:» (el texto salva el significado, el emoji sobra).
- Fix: envolver emoji decorativos en `<span aria-hidden="true">`; mantener siempre la etiqueta de texto.

### 22.7 [MEDIA] Contraste de texto pequeño por debajo de AA (4,5:1)
- Evidencia (calculado desde las variables HSL de styles.css): footer 13px `--g500` sobre `--bg` = **3,83:1**; badge «good» 12px = **3,49:1**; badge «warn» = **3,11:1**; en oscuro los badges empeoran (good 3,26:1, warn 3,75:1) porque el color de texto no se redefine en el bloque dark. Enlaces del footer sin estilo propio: azul UA `#0000EE` sobre fondo oscuro = **1,99:1**, visitado `#551A8B` = **1,70:1** (ver 37.2).
- Fix: oscurecer `--g500` en claro (p. ej. L 52%→44%), redefinir `--good/--warn/--bad` en dark con L mayor, y dar color propio a `footer a`.

### 22.8 [BAJA] Detalles semánticos menores
- Buscador y filtros están dentro de `<header>` sin landmark de búsqueda: envolver en `<form role="search">` o `<search>` con `aria-label`.
- Secciones de la home sin `aria-labelledby` (hay h2, así que es navegable por encabezados; el landmark `region` ayudaría).
- Badges como `<span>` sueltos en un `<div>`: se leen como ristra continua; `<ul class="badges">` daría estructura y conteo.
- `lang="en"` correcto para la UI, pero el placeholder mezcla español («crear fotos») sin `lang="es"` en ese fragmento.
- Botón «Copy» sin decir qué copia: `aria-label="Copy USDT address"` / `aria-describedby="addr"`.
- Sin clase `.sr-only` definida (0 coincidencias): cualquier arreglo de los anteriores la necesita.

**Lo que está bien:** `lang="en"`, viewport sin bloquear zoom, orden de encabezados correcto en home, `<article>`+h3 por tarjeta, `hidden` usado correctamente, escape de HTML en app.js/gen_pages, sin imágenes sin alt (no hay imágenes), sin depender de `title=`.

---

## 29 · Print

### 29.1 [ALTA] Cero CSS de impresión; en modo oscuro puede imprimir blanco sobre blanco
- Evidencia: 0 `@media print` en styles.css. En dark, `--g900:hsl(222,24%,92%)` (texto casi blanco) sobre `--bg:hsl(222,30%,8%)`; los navegadores por defecto **no** imprimen fondos, así que el papel recibe texto al 92% de luminosidad sobre blanco: ilegible o invisible. Afecta a las 635 páginas.
- Fix: `@media print{:root{/* forzar paleta clara */} body{background:#fff;color:#000}}`.

### 29.2 [MEDIA] La home imprime la interfaz, no el contenido
- Evidencia: sin reglas print, salen en papel el buscador sticky (con sombra, potencialmente repetido/pegado), los 5 filtros, el botón Copy, la sección de donación con la dirección USDT y 627 tarjetas en rejilla con sombras, partidos entre páginas sin `break-inside:avoid`, títulos h2 huérfanos al final de página y badges cuyo fondo se descarta (queda el texto, bien, pero sin borde se pierde la agrupación).
- Fix: ocultar `.controls`, `#q`, botones y `#support` (o reducirlo a una línea); `.card{break-inside:avoid;box-shadow:none;border:1px solid #ccc}`; rejilla a 1–2 columnas; `h2{break-after:avoid}`.

### 29.3 [MEDIA] Los enlaces pierden su destino en papel
- Evidencia: «official source»/«official page» y los títulos de tarjeta enlazan sin URL visible; impreso, no hay forma de saber la fuente verificada, que es justo el valor del sitio. La tabla comparativa de 8 columnas se comprime/recorta sin `font-size` de impresión ni orientación sugerida; el `<thead>` sí se repite (bien), pero sin control de saltos por fila.
- Fix: `@media print{a[href^="http"]::after{content:" (" attr(href) ")";font-size:11px;word-break:break-all}}` al menos en páginas de servicio; `tr{break-inside:avoid}`; tabla a 11–12px.

### 29.4 [BAJA] Sin cabecera/pie de impresión propios
- No hay `@page` (márgenes), ni título/fecha/URL impresos en el documento (depende de la cabecera del navegador, que muchos desactivan). Para un directorio que presume de «verificado el día X», imprimir sin fecha de verificación visible en cada página de servicio debilita el papel como evidencia — la fecha sí está en el cuerpo («Verified …»), bien, pero sin URL canónica impresa.
- Fix: `@page{margin:18mm}` y línea print-only con URL + fecha en la plantilla de servicio.

**Lo que está bien:** las páginas de servicio son tablas simples que imprimen razonablemente; el texto de badges no depende solo del color.

---

## 37 · Footer

### 37.1 [MEDIA] Dos footers distintos y ninguno completo
- Evidencia: home (index.html): solo «Dataset: services.json (MIT) · Limits verified… always confirm before depending on a free tier in production». Las 634 generadas (gen_pages.py): «Verified against official pages · Support with USDT · Dataset on GitHub (MIT)». La home no enlaza GitHub ni Support desde el footer; las páginas de servicio —donde se toma la decisión— **no llevan el aviso de «confirma antes de producción»** ni enlace al dataset JSON. Inconsistencia de confianza justo al revés de lo deseable.
- Fix: un único footer compartido (misma plantilla) con: dataset JSON, GitHub, Support, Changes, aviso de confirmación y licencia enlazada.

### 37.2 [MEDIA] Enlaces del footer sin estilo: en oscuro, contraste ~2:1
- Evidencia: styles.css no tiene regla `footer a` (sí `.meta a{color:var(--p700)}`, que en oscuro tampoco se redefine: p700 sobre tarjeta oscura = 1,79:1). El footer usa azul/morado UA por defecto: sobre `--bg` oscuro, 1,99:1 y 1,70:1 (ver 22.7). En claro desentona con la paleta morada del sitio.
- Fix: `footer a{color:var(--p700)}` + redefinir `--p700` más claro en dark.

### 37.3 [MEDIA] El footer no funciona como red de seguridad
- Evidencia: un solo párrafo centrado de 13px, sin `<nav>`, sin lista de enlaces. Faltan: hubs `/best/*`, `/changes/`, sitemap, «report a wrong limit» (issue de GitHub: es el mecanismo de corrección que un directorio verificado necesita), fecha de última verificación global, «back to top» tras 627 tarjetas, y declaración de privacidad/sin tracking si aplica. Quien llega al final de la home (o entra por una página de servicio desde Google) no tiene a dónde ir salvo Support/GitHub.
- Fix: footer con nav de 2 columnas (Explorar: hubs+cambios; Proyecto: GitHub, dataset, reportar error, support) + línea legal/fecha.

### 37.4 [BAJA] Detalles
- «(MIT)» dentro del texto del enlace a GitHub en generadas es ambiguo (¿la licencia del dataset o del repo?); en home «(MIT)» va fuera del enlace, sin enlazar la licencia.
- Sin año/copyright ni nombre del proyecto en el footer de la home; el de generadas tampoco nombra «Free Tier Radar» como texto (solo en enlaces).
- Alineación centrada y `padding:32px 0` idénticos en ambos, pero la home usa `footer.wrap` y las generadas meten el footer dentro de `div.wrap`: mismo aspecto por casualidad, frágil si cambia el CSS.

---

## 38 · Navegación

### 38.1 [ALTA] No existe navegación principal; hubs y cambios son huérfanos
- Evidencia: 0 `<nav>` en 635 páginas. La home no contiene ningún enlace a `/best/*` ni a `/changes/` (grep en index.html y app.js: 0); sus únicos enlaces son GitHub, services.json y las tarjetas. Las 6 páginas hub y la de cambios solo se alcanzan por sitemap/buscador externo. Es contenido SEO sin puerta de entrada para humanos, y la sección Support queda enterrada tras 627 tarjetas sin enlace en cabecera (solo se llega desde el footer de las páginas generadas, `/#support`).
- Fix: nav en cabecera de la home (Best free LLM APIs, Image, Video, Music, Writing, Chatbots, Changes, Support, GitHub) y la misma nav en la plantilla generada.

### 38.2 [ALTA] Páginas generadas: solo «← Free Tier Radar», sin breadcrumb ni contexto
- Evidencia: plantilla `page()`: header con un único enlace a `/`. Una página de servicio no enlaza a su(s) hub(s) de categoría, ni a servicios relacionados, ni anterior/siguiente; un hub no enlaza a los otros hubs; cambios no enlaza a los servicios mencionados (texto plano). Sin `aria-current`, sin breadcrumb (ni visual ni schema).
- Fix: breadcrumb Home / Best {categoría} / {Servicio} con `aria-label="Breadcrumb"`; en servicio, enlaces a sus hubs según `use_cases`; en cambios, enlazar el nombre del servicio a su página.

### 38.3 [MEDIA] El estado de búsqueda/filtros no vive en la URL
- Evidencia: app.js guarda estado solo en memoria; sin `history`/`location.hash`/`URLSearchParams`. No se puede compartir «sin tarjeta + imágenes», recargar pierde todo, y el botón Atrás tras abrir una tarjeta puede restaurar el input con texto pero el estado JS vacío (desincronización input/resultados según bfcache).
- Fix: sincronizar `?q=&nocard=1&view=table` con `history.replaceState` y leerlo al iniciar.

### 38.4 [MEDIA] Sin navegación interna en la home larga
- Sin enlaces de salto a Services/Recent changes/Support, sin «back to top», sin índice de categorías. Con 627 tarjetas, la única navegación es el buscador y el scroll.
- Fix: nav de anclas bajo la cabecera + botón «↑ Top» (enlace real a `#top`, no solo JS).

### 38.5 [MEDIA] Sin página 404 propia
- Evidencia: no existe `site/404.html`; un enlace roto o un slug mal tecleado cae en el 404 por defecto de Cloudflare Pages, sin marca ni salida navegable (solapa con frente 28, pero es un callejón de navegación).
- Fix: `404.html` con buscador/enlaces a home, hubs y cambios.

### 38.6 [BAJA] Inconsistencias de destino y señalización
- Título de tarjeta → página interna; nombre en tabla → web externa; «official source» → externa; ninguno marcado como externo. `rel="noopener"` sin `target="_blank"` es inocuo pero revela plantilla copiada. La marca en la home es el h1 sin enlace (correcto en home) pero en generadas es enlace sin indicar «home» más allá de la flecha ←.
- Fix: criterio único (nombre → interna siempre; enlace externo separado y etiquetado «Visit {name} ↗» con sr-only «(external site)»).

**Lo que está bien:** URLs limpias y predecibles (`/services/<id>/`, `/best/<slug>/`), sitemap.xml completo enlazado desde robots.txt, canonical en todas las páginas, enlace de vuelta a home presente en las 634 generadas.

---

## Prioridad sugerida (impacto/esfuerzo)

1. **Nav principal + enlaces a hubs/cambios/support** (38.1) — desbloquea contenido ya existente.
2. **`:focus-visible` global + quitar `outline:none`** (21.1) — 3 líneas de CSS.
3. **Región `aria-live` de resultados** (22.1) + `.sr-only` — hace usable el buscador con lector.
4. **`@media print` con paleta clara forzada** (29.1/29.2) — evita el blanco-sobre-blanco.
5. **Footer único completo** (37.1/37.3) y color de enlaces en oscuro (37.2).
6. **`<main>`+breadcrumb en plantilla generada** (22.2/38.2) — un cambio en `page()` arregla 634 páginas.
7. Skip link + scroll-padding (21.2/21.3), estado en URL (38.3), 404 propia (38.5).
