# Ataque 09 — Estados vacíos (18), carga/loading (19), 404/errores (28), formularios/inputs (36)

Método: inspección de `site/index.html` (73 líneas), `site/app.js` (153), `site/styles.css` (44), `scripts/gen_pages.py` y conteos sobre `site/data/services.json` (627 servicios, 655.487 B); simulación en Node de `filtered()` con el dataset real; snapshot crawleado de la home en vivo (2026-12-17 20:52 UTC). Sin cambios de código (solo reclamo en la pizarra y este informe).

**Limitación de red, declarada:** `curl` desde esta VM no sale — timeout sin TTFB tanto a `free-tier-radar-9n5.pages.dev` (home, `/robots.txt`, `/no-existe-xyz-ataque09`, http y http2) como a `example.com`, o sea es el proxy de la VM, no el sitio. Por tanto el **status HTTP en vivo de las URLs malas no quedó verificado**; lo de 28 se apoya en el árbol del repo (qué archivos existen o no en `site/`), que es lo que Cloudflare Pages sirve. Conviene re-verificar 28.1/28.2 con un curl desde fuera o el navegador en vivo.

**Veredicto en una frase:** la home es un único punto de fallo sin red de seguridad — si el JSON tarda, el usuario teclea en controles muertos que luego se desincronizan; si el JSON falla, la página se queda en «Loading dataset…» para siempre sin error ni reintento; y cuando por fin carga, el estado vacío es una frase sin botón, sin explicación y sin salida, mientras que cualquier URL mala cae en un 404 por defecto sin marca ni buscador.

---

## 18 · Estados vacíos

### 18.1 ALTA — El vacío es un callejón: una frase, sin botón, sin causa, sin sugerencias
Evidencia: `index.html:57` es todo el estado vacío: `<p id="empty" hidden>No services match. Try clearing filters.</p>`. Dice «prueba a limpiar los filtros» pero **no hay ningún botón de limpiar** en toda la página (ni en el vacío ni en los controles): hay que desmarcar 2 checkboxes, resetear 2 selects y borrar la búsqueda a mano. Tampoco dice qué buscaste, qué filtros están activos, ni sugiere alternativas (sinónimos, hubs `/best/`, populares). En CSS no existe ni una regla `#empty` (0 coincidencias en `styles.css`): es texto plano sin caja, icono ni jerarquía, fácil de no ver bajo el título «Services (0)». Sin `aria-live`/`role="status"`: un lector de pantalla no anuncia que la lista se vació.
Es alcanzable en 3 clics sin teclear nada raro, con combinaciones que los propios controles ofrecen: «No free tier» + «No card required» + «Never expires» = **0**; «No free tier» + «App / web only» + «Never expires» = **0** (conteos sobre el dataset real). Los selects no muestran conteos ni deshabilitan combinaciones imposibles.
Fix: panel de vacío con la consulta («No matches for “xyz”»), chips de filtros activos quitables uno a uno, botón **Clear all**, 3–4 sugerencias clicables (p. ej. «crear fotos», «code», hubs) y enlace «¿Falta un servicio? Pídelo en GitHub» con la consulta prellenada. `role="status"` para anunciarlo.

### 18.2 ALTA — En modo tabla, el vacío muestra una tabla fantasma
Evidencia: `app.js:93-95` muestra `#empty` si no hay resultados, pero también muestra `#tablewrap` siempre que `state.table` sea true, sin importar que la lista sea 0. Resultado: cabecera de 8 columnas (Service, Topic, Free tier, Access, Card?, Paid from, Free models, Benchmark) sobre un `tbody` vacío y la frase de vacío debajo. Parece una página rota, no un «sin resultados».
Fix: si `list.length === 0`, ocultar también la tabla (o una fila `colspan=8` con el mensaje y el botón de limpiar dentro).

### 18.3 MEDIA — Falso lleno: consultas sin tokens devuelven los 627 como si nada
Evidencia (Node, dataset real): `q="a"` → 627; `q="!!!"` → 627; `q="crear para una"` → 627. Causa: `app.js:66` descarta tokens de ≤1 letra y stopwords, y `app.js:68` `if (!tokens.length) return true`. El usuario teclea algo, la lista no cambia ni avisa: parece que el buscador ignora lo escrito. Es el espejo del estado vacío y erosiona la misma confianza.
Fix: si hay texto pero ningún token útil, mostrar aviso inline («Escribe al menos 2 letras o prueba “fotos”, “code”, “music”…») en vez de fingir que no hay consulta.

### 18.4 MEDIA — El vacío no distingue «no existe» de «no lo sabemos»
Evidencia: «No card required» excluye a los **320 de 627 (51%)** con `card_required: null` (desconocido), y «Never expires» excluye a los **237** sin `expires`. Un vacío con esos filtros puede significar «no hay» o «no está verificado», y la interfaz no lo dice; tampoco las tarjetas muestran badge de «card unknown» (simplemente no hay badge), así que el dato ausente es invisible en ambos sentidos.
Fix: copy honesto bajo los filtros («272 confirmados sin tarjeta · 320 sin verificar, excluidos») y/o tercer estado «incluir desconocidos». Es el sitio que presume de verificación: el desconocido debería verse.

### 18.5 MEDIA — Cambios y páginas generadas: vacío y error son invisibles
Evidencia: la sección «Recent changes» nace `hidden` y solo se muestra si `changes.json` trae un array no vacío (`app.js:143-150`); si el array está vacío **o** el fetch falla, el resultado visual es idéntico: nada, sin «sin cambios recientes» ni enlace a `/changes/`. En `gen_pages.py` no hay rama de vacío: un hub sin ítems diría «0 services with a real free tier» y una ficha sin filas mostraría una tabla vacía (hoy latente: los 6 hubs tienen 16–71 y las fichas tienen datos, pero el generador no protege).
Fix: estado vacío explícito en cambios con enlace al feed completo; en el generador, fallar o avisar si un hub queda a 0.

---

## 19 · Carga / loading

### 19.1 CRÍTICA — Si el dataset falla, «Loading dataset…» es para siempre
Evidencia: `app.js:125-127` — `init()` hace `fetch("data/services.json")` y `res.json()` **sin `try/catch`, sin comprobar `res.ok`, sin timeout**. Si la red cae, el JSON 404ea (HTML de error → `res.json()` lanza), viene corrupto o con forma inesperada, la promesa muere sin manejar y la página queda exactamente como nació: meta en «Loading dataset…», título «Services» sin conteo, grid en blanco, `#empty` oculto y controles muertos (los listeners se registran después del fetch, `app.js:131-140`). Cargando y muerto son indistinguibles; no hay mensaje de error ni botón de reintento. El único `catch` del archivo es el de cambios, y traga el error en silencio (18.5).
Fix: `try/catch` + `if (!res.ok) throw`, `AbortController` con timeout (~10 s), y estado de error visible con causa breve y botón **Retry** que re-llame a `init()`.

### 19.2 CRÍTICA — Controles que parecen vivos durante la carga y luego se desincronizan
Evidencia: los inputs no están `disabled` y los listeners se enganchan **después** de descargar y parsear 655 KB de JSON (`app.js:126` → `131-140`). Quien teclea «fotos» o marca «No card required» mientras carga no dispara ningún handler; al terminar, `render()` pinta los 627 ignorando lo que se ve en la caja/el checkbox: la pantalla dice una cosa y el estado otra, hasta la siguiente tecla, cuando de golpe se aplica todo. En conexión lenta (el público de un directorio de tiers gratis incluye mucho móvil y red mala) esta ventana es de segundos, no milisegundos.
Fix: registrar los listeners antes del fetch y sincronizar `state` desde el DOM justo antes del primer `render()`; o deshabilitar controles con `aria-busy` hasta estar listo. Lo primero es mejor: la búsqueda puede incluso aplicarse al llegar los datos.

### 19.3 ALTA — Sin skeleton ni señal de progreso; sin JS la home está vacía
Evidencia: el único indicador es el texto pequeño `#meta` «Loading dataset…». No hay skeleton, spinner, `aria-busy` ni `aria-live` (0 coincidencias en HTML/CSS/JS). El grid en blanco con «Support the radar» y el footer ya visibles hace que la página parezca terminada y vacía, no cargando. El snapshot crawleado en vivo lo confirma tal cual: hero + «Loading dataset…» + dos checkboxes, **cero servicios en el HTML** (todo es render cliente). Sin JS, con JS bloqueado o para un crawler que no ejecute, la home no contiene ni un solo servicio ni enlace a los hubs.
Fix: 6–9 tarjetas skeleton reservando altura (también mata el salto de layout), `aria-busy="true"` en la sección hasta el primer render, y `<noscript>` con mensaje + enlaces a `/best/…` y `/changes/` (que sí son HTML estático). Ideal: pre-renderizar los primeros N servicios en el HTML.

### 19.4 ALTA — Todo o nada: 655 KB y 627 tarjetas de golpe, con salto de layout
Evidencia: `site/data/services.json` = 655.487 B; el primer `render()` inyecta las 627 tarjetas de una vez vía `innerHTML` (~630 KB de HTML generado, >5.600 elementos). No hay tope inicial, «ver más», paginación ni virtualización en el `app.js` actual. Después, la sección de cambios se inserta **encima** de los resultados (`app.js:143-149`, segundo fetch secuencial), empujando la lista hacia abajo justo cuando el usuario empieza a leer (CLS). En un teléfono modesto: blanco largo → tirón de pintado → salto.
Fix: render inicial con tope (p. ej. 60 + «Show all 627»), reservar el hueco de cambios o moverlo bajo resultados, y servir el JSON con compresión/caché agresiva (no verificable desde aquí por la limitación de red; revisar cabeceras en vivo).

### 19.5 MEDIA — Segundo fetch en cascada y sin estrategia visible
Evidencia: `changes.json` se pide solo después de renderizar servicios y enganchar listeners: dos waterfalls en serie para contenido que está en el mismo origen. No hay `_headers` en `site/` ni `preload` del dataset en el HTML, así que la caché/compresión depende del default de Pages.
Fix: pedir ambos en paralelo (`Promise.allSettled`), `<link rel="preload" as="fetch">` del dataset, y `_headers` con caché larga para assets versionados / `stale-while-revalidate` para el JSON.

---

## 28 · 404 / errores

### 28.1 ALTA — No hay 404 propio: URL mala = página por defecto de Cloudflare, sin salida
Evidencia: en `site/` no existe `404.html`, ni `_redirects`, ni `_headers` (búsqueda en el árbol: 0 resultados). Con 627 URLs `/services/<id>/` + 6 hubs, cualquier enlace compartido con typo, servicio renombrado/retirado o slug mal copiado cae en el 404 genérico de Pages: sin marca, sin buscador, sin enlaces a hubs ni a la home, sin sugerencia del servicio parecido. Es el error más probable del sitio (los enlaces externos a fichas son justo el tráfico que las 627 páginas buscan) y hoy es un callejón. Status en vivo sin verificar por la limitación de red declarada arriba.
Fix: `site/404.html` con la marca, buscador que lleve a `/?q=…` (requiere 36.2), enlaces a los 6 hubs y a la home; y `_redirects` para ids renombrados cuando un servicio cambie de slug.

### 28.2 ALTA — `/services/` y `/best/` no existen como páginas
Evidencia: `site/services/` contiene 627 subdirectorios pero ningún `index.html` propio; `site/best/` igual (6 subdirectorios, sin índice). Son las dos URLs que un humano teclea o recorta al compartir («…/services/», «…/best/») y ambas caen en el 404 por defecto de 28.1 en vez de listar algo útil. Ídem `/data/`.
Fix: índice generado para `/best/` (los 6 hubs con conteos) y redirect o índice para `/services/` → home con buscador (o listado alfabético, que además enlaza las 627 fichas).

### 28.3 MEDIA — Errores dentro de la app: mudos o sin vía de reporte
Evidencia: el fallo del dataset (19.1) y el de cambios (18.5) no producen ningún mensaje; el botón Copy puede fallar sin decirlo (36.8). Y cuando un enlace «official source» de una tarjeta muere — pasará, son 627 URLs ajenas — no hay «reportar enlace roto» ni en la tarjeta ni en la ficha: el usuario que descubre el error no tiene dónde decirlo, en un sitio cuyo valor es estar verificado.
Fix: mensajes de error con reintento (19.1) y enlace «Report» por servicio a un issue de GitHub prellenado con el id.

### 28.4 MEDIA — Variantes de URL sin red de seguridad
Evidencia: sin `_redirects`, las variantes dependen del default de Pages: mayúsculas (`/Services/Groq/`), slug con guion distinto o sin barra final en rutas profundas pueden 404ear en vez de corregir. Sin verificar en vivo (red), pero el repo no aporta ninguna regla propia.
Fix: reglas en `_redirects` para las variantes conocidas y, en el 404 propio, sugerir el servicio por similitud de slug.

### 28.5 BAJA — `/favicon.ico` 404 y fichas sin favicon
Evidencia: la home usa favicon `data:` SVG inline, pero no hay `favicon.ico` en `site/` (los navegadores y algunos clientes lo piden igual → 404 ruidoso) y la plantilla de `gen_pages.py` ni siquiera incluye el `<link rel="icon">`: las 634 páginas generadas abren con icono por defecto en la pestaña.
Fix: añadir el mismo link de icono a la plantilla y un `favicon.ico`/`favicon.svg` real en raíz.

---

## 36 · Formularios / inputs

Nota: no hay ningún `<form>`; los controles son: buscador `type=search`, 2 checkboxes, 2 selects, botón de vista y botón Copy de la dirección USDT. Todo el filtrado es en cliente sobre los 627.

### 36.1 ALTA — Cada tecla re-filtra y re-pinta todo, sin debounce: lag medible
Evidencia (Node, dataset real, solo `filtered()`, sin contar el `innerHTML`): `q="fotos"` ≈ 65 ms/tecla (20× = 1.291 ms); `q="deepseek"` 68 ms; galimatías `zzzzqqqq` **193 ms**; pegar 5.000 caracteres **559 ms**. Causa: `matchesQuery` reconstruye el haystack y la lista de palabras de cada servicio en cada tecla (`app.js:63-64`) y prueba `edit1` contra cada palabra; encima, `render()` reconstruye el DOM de hasta 627 tarjetas por tecla. Sin debounce, sin `maxlength`, sin pre-cómputo. En escritorio se nota; en un Android modesto, teclear se siente a tirones y las teclas parecen perderse.
Fix: debounce 120–150 ms, precomputar haystack/palabras una vez al cargar, `maxlength` ~80 en el buscador, y tope de render (19.4). Con eso el coste por tecla cae a un dígito de ms.

### 36.2 ALTA — El estado no vive en la URL: ni compartir, ni refrescar, ni volver
Evidencia: 0 usos de `URLSearchParams`, `history` o `location` en `app.js`. `/?q=fotos` se ignora; refrescar pierde búsqueda y filtros; el botón atrás no deshace un filtro; no se puede compartir «APIs de imagen gratis sin tarjeta» como enlace — justo el tipo de enlace que un directorio vive de que le compartan. También bloquea el buscador del 404 (28.1).
Fix: leer `q`/filtros de la URL al arrancar y sincronizar con `history.replaceState` al cambiar (con el debounce de 36.1).

### 36.3 ALTA — Foco invisible en el buscador
Evidencia: `#q` tiene `outline:none` (`styles.css`, regla `#q`) y hay **0 reglas `:focus`** en toda la hoja. Como el borde del buscador ya es morado en reposo, al tabular hasta él no cambia nada visible: quien navega con teclado no sabe dónde está. Selects y botones quedan al outline por defecto del navegador, inconsistente con el buscador.
Fix: `:focus-visible` con anillo claro (2–3 px, offset) para buscador, selects, toggles y botones; quitar el `outline:none` sin sustituto.

### 36.4 MEDIA — Sin etiquetas visibles; placeholder que se trunca y desaparece
Evidencia: buscador y selects solo tienen `aria-label` (bien para lector de pantalla, invisible para el ojo); el placeholder «Search anything: crear fotos, make music, code for free, DeepSeek…» se corta en móvil y desaparece al teclear, llevándose los ejemplos que enseñan a buscar por intención. Los selects se auto-etiquetan dentro de la opción («Free tier: all», «Access: all»), ambiguo una vez cambiado el valor.
Fix: micro-etiquetas visibles sobre cada control o placeholder más corto («crear fotos, make music, DeepSeek…») + ejemplos como chips clicables bajo el buscador (que además alimentan el estado vacío, 18.1).

### 36.5 MEDIA — El estado activo de los toggles casi no se ve
Evidencia: existe CSS `.controls .toggle.active` (pastilla morada) pero el JS nunca aplica la clase `active` y hay 0 reglas `:checked`/`accent-color`: marcar «No card required» solo rellena el checkbox nativo diminuto dentro de una pastilla que no cambia. El botón de vista tampoco lleva `aria-pressed` (solo cambia su texto) y ningún botón declara `type="button"` (latente: si algún día se envuelven en un `<form>`, enviarían).
Fix: `.toggle:has(:checked)` con fondo morado y texto blanco, `accent-color` de marca, `aria-pressed` en el toggle de vista, `type="button"` en ambos botones.

### 36.6 MEDIA — Enter no hace nada y no hay forma de limpiar todo
Evidencia: sin `<form>` ni handler de submit/teclas, pulsar Enter en el buscador no confirma ni desplaza a resultados; no hay botón «Clear»/reset en ninguna parte (ver 18.1); salir de un filtrado profundo es deshacer 5 controles uno a uno. El `type=search` da una × nativa en algunos navegadores, no en todos.
Fix: envolver en `<form role="search">` con submit que haga scroll a resultados, y botón **Clear all** visible solo cuando hay algún filtro/consulta activo.

### 36.7 MEDIA — Zoom de iOS en selects y atributos de input ausentes
Evidencia: los selects van a 14 px (`styles.css .controls select`) — bajo los 16 px que disparan el auto-zoom de Safari iOS al enfocar; el buscador (18 px) está bien. El buscador no declara `autocomplete`, `autocapitalize`, `spellcheck` ni `enterkeyhint`: el autocorrector móvil puede «arreglar» nombres como DeepSeek o términos de código, y el teclado no muestra tecla de buscar.
Fix: selects a 16 px en móvil; `autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search"` en `#q`.

### 36.8 ALTA — Botón Copy de la dirección USDT: si falla, calla (y es dinero)
Evidencia: `index.html:63` — `onclick` inline con `navigator.clipboard.writeText(...)` sin `await`/`catch`, y pone el texto a «Copied» **antes** de saber si copió, para siempre (nunca revierte). Si el permiso se deniega, el contexto no es seguro o el navegador es viejo, el usuario ve «Copied», pega lo que tuviera antes en el portapapeles y puede enviar USDT a una dirección equivocada. Sin `aria-live`, el lector de pantalla tampoco confirma.
Fix: handler async con `try/catch`; éxito → «Copied ✓» que revierte a los 2 s; fallo → seleccionar el texto de la dirección y avisar «Copy failed — copy it manually». Nada de `onclick` inline.

### 36.9 BAJA — Detalles menores
Checkbox nativo sin tamaño ni color de marca (la etiqueta sí cumple 44 px de alto, bien); selects sin conteos por opción («Has free tier (463)») que ayudarían a no caer en el vacío de 18.1; `state.cat` y `state.use` existen en `app.js:1` y filtran (`app.js:77,82`) pero ningún control los toca: código muerto que sugiere filtros que la UI no ofrece.

---

## Orden de arreglo sugerido (impacto/esfuerzo)

1. **19.1 + 19.2** — `try/catch` con reintento y listeners antes del fetch: elimina la página muerta silenciosa y la desincronización. Pocas líneas.
2. **18.1 + 18.2 + 36.6** — botón Clear all + panel de vacío con causa y sugerencias; ocultar la tabla fantasma.
3. **36.1** — debounce + pre-cómputo de haystacks: teclear deja de ir a tirones.
4. **28.1 + 28.2** — `404.html` con buscador y hubs; índices `/best/` y `/services/`.
5. **36.2** — estado en la URL (compartir/refrescar/404 con búsqueda).
6. **36.8** — Copy seguro con fallback (es la dirección de donación).
7. **19.3 + 19.4** — skeleton, `<noscript>`, tope de render inicial.
8. **36.3 + 36.5 + 36.7** — foco visible, toggles que se ven, 16 px en selects y atributos del buscador.
