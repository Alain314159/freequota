# 43 — PWA, instalación y offline como retención (gratis)

Fecha: 2026-12-22 · Alcance: solo lectura del repo (`site/`, `scripts/gen_pages.py`,
`worker/src/lib.js`, `data/monetizacion/PIZARRA.md`). Sin editar código, sin
gastar, sin publicar. Estado de partida según la pizarra: 628 servicios /
462 gratis, 52 pageviews, 0 donaciones.

## Veredicto

**Hacer una PWA mínima sí; esperar que traiga usuarios, no.** La PWA es un
multiplicador de retención, no un canal de adquisición: con 52 pageviews,
instalará ~0 gente hoy. Pero el producto encaja de forma inusualmente buena
con instalar/offline, el coste es cero (estático en Cloudflare Pages, sin
tiendas ni cuotas) y el esfuerzo es pequeño porque las piezas de retención
ya existen (Mi Stack, cambios no vistos). El riesgo principal no es técnico:
es **servir datos viejos en un producto cuyo valor es «verificado y
actualizado»**. Si la estrategia de caché no garantiza frescura visible,
la PWA destruye confianza en vez de retener. Orden recomendado: MVP de
instalación + offline del buscador cuando haya un empujón de tráfico en
marcha, no antes como prioridad única; push, no (ver §6).

## 1. Evidencia: estado actual

- **No hay PWA en absoluto**: ningún `manifest` enlazado en los 687 HTML de
  `site/`, ningún service worker, ningún `beforeinstallprompt`, sin
  `theme-color` ni `apple-touch-icon`. El favicon es un emoji 📡 en un
  `data:` SVG inline (`site/index.html:13`), insuficiente como icono de
  instalación (Chrome pide PNG de 192 y 512 px; iOS, 180 px).
- **El sitio es ideal para cachear**: todo estático, sin backend propio
  salvo el worker de donaciones/analytics. Tamaños reales medidos:
  `index.html` 8,1 KB, `styles.css` 14,5 KB, `app.js` 65 KB (19 KB gzip),
  `site/data/services.json` 680 KB (**154 KB gzip**), `changes.json` 15 KB.
  Shell + dataset completo ≈ 200 KB gzip: precachear todo el buscador es
  viable incluso en conexiones malas. En cambio `site/` entero pesa 6,2 MB
  con 628 fichas de servicio: precachear las 687 páginas no compensa.
- **La retención ya está construida, solo falta el envoltorio**:
  - Mi Stack (favoritos) persiste en `localStorage`
    (`freequota.stack.v1`, `site/app.js:11`) y se comparte por URL
    `?stack=`.
  - Hay lógica de «cambios desde tu última visita»: `lastVisit` +
    `seenChanges` + `unseenChanges()` (`site/app.js:12-13, 141-144`) y una
    sección «Changed since your last visit» en Mi Stack.
  - Existe feed de cambios (`/changes/`, `changes.json`, `feed.xml`).
  Es decir: el motivo para volver (¿recortaron el free tier que uso?) ya
  está programado; lo que falta es estar en la pantalla de inicio y abrir
  al instante sin red.
- **Sin red hoy el buscador muere**: `load()` hace `fetch("data/services.json")`
  y si falla muestra «Could not load the dataset. Check your connection…»
  (`site/app.js:1176-1200`). Para un público dev que consulta cuotas desde
  el móvil, con datos caros o cobertura irregular, eso es la visita perdida
  que la PWA rescata.
- **CSP y cabeceras no bloquean**: `site/_headers` pone
  `default-src 'self'` (cubre `worker-src` y `manifest-src` por defecto) y
  `Cache-Control: public, max-age=3600` para `/data/*`. Ojo: `_headers` lo
  **regenera `scripts/gen_pages.py`**, igual que las páginas generadas
  (fichas, hubs, `/es/`, `/changes/`); `site/index.html`, `app.js` y
  `styles.css` son manuales. Todo cambio PWA debe tocar el generador o la
  siguiente regeneración lo borra.
- **La analítica no puede medir instalación hoy**: el worker solo acepta
  eventos `pageview|search|search_zero` (`worker/src/lib.js:37`) y
  `normalizePath` descarta la query string, así que ni un `start_url` con
  parámetro se distinguiría. Medir exige ampliar esa lista blanca
  (agregado, sin cookies ni PII, coherente con lo actual).
- **Dependencias externas que no se cachean**: favicons de servicios vía
  `google.com/s2/favicons` y el worker de donaciones. Offline, las tarjetas
  pierden el favicon (degradación aceptable si hay texto alternativo) y
  donar/pledge/claim debe seguir exigiendo red: nunca cachear respuestas
  del worker ni peticiones POST.

## 2. Por qué retiene aquí (y su techo honesto)

El caso de uso es recurrente por naturaleza: las cuotas gratuitas se
agotan, se recortan y caducan; el usuario vuelve a comprobar «¿sigue
gratis X?» o a buscar sustituto. Cada vuelta es pageview para ads,
oportunidad de donación y argumento para sponsor. La PWA ataca tres
fricciones de esa vuelta: (1) **presencia** — icono en pantalla de inicio
junto a las apps dev, sin recordar la URL ni depender de Google;
(2) **velocidad** — shell y dataset desde caché, apertura casi instantánea
frente a descargar 154 KB gzip en cada visita; (3) **offline** — buscar y
consultar Mi Stack sin conexión, p. ej. en transporte o con el wifi caído.

Techo: nada de esto crea la primera visita. Con el tráfico actual el
retorno monetario directo es ~0; el valor es que **cuando** llegue tráfico
(SEO, directorios, comunidades), una fracción se quede en vez de evaporarse.
Por eso es trabajo de «dejarlo listo barato», no el frente principal.
Estimación sin inventar: en directorios de consulta, la instalación
realista es un porcentaje bajo de los visitantes recurrentes, no de los
totales; cualquier cifra más precisa sería humo con 52 pageviews.

## 3. Opciones comparadas

| Opción | Qué da | Esfuerzo | Riesgo |
|---|---|---|---|
| A. Solo manifest + iconos | «Añadir a pantalla de inicio» en iOS y parte de Android; sin offline real | Muy bajo (1–2 h) | Promete app y abre una web lenta sin red: decepción |
| B. **Manifest + service worker (shell + dataset) + CTA de instalación contextual** | Instalable en Chrome/Android, buscador y Mi Stack offline, apertura instantánea | Bajo (medio día–1 día con pruebas) | Datos viejos si la caché se diseña mal (§4) |
| C. B + precache de las 628 fichas | Todo el sitio offline | Bajo-medio | 6,2 MB de caché, actualizaciones pesadas, evicción en iOS; beneficio marginal: el buscador ya contiene los datos |
| D. B + push de recortes | Avisos «recortaron X de tu Stack» | Medio-alto (VAPID, suscripciones en el worker, permisos) | Fricción de permiso, spam percibido, mantenimiento; sin audiencia que avisar |
| E. TWA / tiendas (Play, Microsoft Store) | Presencia en tienda | Medio | Play cuesta 25 USD de cuenta: **descartado por la regla de no gastar**; además revisión y mantenimiento |

Recomendada: **B ahora como MVP**, con dos extras baratos de la fase 2
(shortcuts y badge, §5). C y D quedan fuera hasta que haya usuarios
instalados que los justifiquen.

## 4. Diseño del MVP (especificación, sin código)

**Manifest**: nombre/short_name «FreeQuota», `display: standalone`,
`start_url` a la home, colores de tema/fondo tomados de `styles.css`,
iconos PNG 192 + 512 (uno `maskable` con margen de seguridad) y
`apple-touch-icon` 180. El icono puede salir del 📡 actual renderizado a
PNG con fondo sólido: coste cero, sin diseñador. Enlazar manifest y
`theme-color` en la home manual **y** en la plantilla `page()` de
`gen_pages.py`, para que quien aterrice en una ficha SEO también pueda
instalar sin pasar por la home.

**Service worker** (alcance `/`, registrado desde home y plantillas):

- *Precache* al instalar: home, `styles.css`, `app.js`, manifest, iconos y
  `data/services.json` + `data/changes.json`. Total ≈ 200 KB gzip.
- *Datos (`/data/*.json`): network-first con timeout corto y caída a
  caché.* Es la decisión crítica: el dataset se actualiza a diario por el
  bot; servirlo cacheado sin intentar red contradice la promesa del
  producto. Con red, siempre fresco; sin red, la última copia **etiquetada
  como tal** (ver abajo). Esto además puentea el `max-age=3600` de
  `_headers`, que hoy ya puede servir datos de hasta 1 h.
- *Shell (HTML/CSS/JS): stale-while-revalidate* o cache-first con versión:
  abre al instante y se actualiza en segundo plano.
- *Fichas y hubs visitados: runtime cache* con límite de entradas; las no
  visitadas, sin red, caen a una página offline mínima que ofrece el
  buscador cacheado (que contiene los mismos datos).
- *Nunca cachear*: worker de donaciones/analytics, POST, favicons de
  Google. La dirección de donación es estática y puede verse offline, pero
  el flujo de pledge/claim debe decir claramente que necesita conexión.
- *Versionado*: nombre de caché con versión; al activar, borrar cachés
  viejas. Actualización del SW con aviso discreto «Nueva versión —
  recargar» en vez de `skipWaiting` silencioso que mezcle shell nuevo con
  datos viejos a mitad de sesión. `sw.js` servido con `Cache-Control:
  no-cache` vía `_headers` (editando el generador) para que las
  actualizaciones no queden atrapadas 1 h.
- *Transparencia offline*: si se sirve desde caché, banner visible
  «Sin conexión — datos del {fecha de la copia}» reutilizando el
  `verified_at` que la home ya muestra («last verified …»). Sin este
  banner, no lanzar: es lo que separa retención de engaño.

**CTA de instalación**: capturar `beforeinstallprompt` y **no** mostrarlo
al llegar. Momentos con intención demostrada: tras añadir el primer
servicio a Mi Stack, en la segunda visita, o al ver cambios no vistos.
Texto atado al beneficio («Instala FreeQuota: tu Stack y los recortes, sin
conexión»), botón de descartar con enfriamiento de semanas en
`localStorage`, y nunca mostrarlo si ya se ejecuta en `standalone`
(`display-mode` / `navigator.standalone`). En iOS no existe ese evento:
instrucción breve «Compartir → Añadir a pantalla de inicio» solo en
Safari iOS y con la misma regla de momento oportuno. Nada de banners
permanentes ni popups al entrar: con tan poco tráfico, espantar a un
visitante cuesta más que una instalación.

**Medición** (requiere tocar la lista blanca del worker, agregado y sin
PII como lo actual): eventos `install_prompt_shown`, `install_accepted`,
`app_installed` y pageview con marca de `standalone` para saber si los
instalados vuelven más. Sin esto no se podrá decir si la PWA retiene o es
decoración; con el tráfico actual, interpretar solo como conteos, no tasas.

## 5. Fase 2 barata (solo si el MVP se usa)

- **Shortcuts del manifest**: «Mi Stack» y «Recent cuts» (`/changes/`) como
  accesos directos al mantener pulsado el icono. Casi gratis, refuerza el
  hábito de revisión. (Mi Stack vive en `localStorage`: el shortcut abre la
  home y el usuario toca el botón; si se quiere deep-link real hace falta
  un parámetro que `app.js` interprete — cambio pequeño, opcional.)
- **Badge de cambios no vistos** (Badging API, solo Chromium): número en
  el icono con los recortes sin ver de Mi Stack, reutilizando
  `unseenChanges()`. Es el recordatorio sin push y sin permisos. En iOS no
  existe: degradación silenciosa.
- **Share target / Web Share**: compartir el Stack ya funciona por URL;
  recibir compartidos no aporta a este producto. Saltar.

## 6. Lo que no hacer

- **Push ahora no**: exige VAPID, guardar suscripciones (nuevo estado en el
  worker/D1), pedir permiso (fricción alta, aceptación baja en frío) y
  una política de envío; en iOS solo funciona instalada y desde 16.4.
  Sin base instalada, es infraestructura para nadie. Reconsiderar solo si
  hay instalaciones y usuarios que pidan avisos de recortes; el badge de
  la fase 2 cubre gran parte del valor sin permisos.
- **Periodic Background Sync**: soporte limitado a Chromium instalado y
  con heurísticas de engagement; no diseñar nada que dependa de él.
- **Cachear todo el sitio** (opción C) ni datos sin etiqueta de fecha.
- **Tiendas de apps** (opción E): gasto y mantenimiento contra las reglas.
- **Prompt de instalación en la primera visita** o repetido tras descartar.

## 7. Riesgos y trampas conocidas

1. **Datos viejos = pérdida de confianza** (el riesgo nº 1): mitigado con
   network-first en datos + banner con fecha (§4). Probar explícitamente:
   modo avión tras una visita → busca, muestra Stack y fecha de la copia.
2. **SW atrapado**: un service worker mal versionado puede servir un shell
   roto indefinidamente. Mitigación: `no-cache` en `sw.js`, versión en
   nombres de caché, y probar el ciclo actualizar→aviso→recargar antes de
   desplegar. Tener a mano un SW «kill-switch» que se desregistre, por si
   hay que revertir en producción.
3. **El generador pisa cambios**: manifest/`theme-color`/registro del SW en
   plantillas y `_headers` deben salir de `gen_pages.py`; si se editan solo
   los HTML generados, la próxima regeneración los borra en silencio.
   Añadir una comprobación en los tests existentes que falle si falta el
   enlace al manifest (barato, evita regresión).
4. **iOS**: sin `beforeinstallprompt`, almacenamiento más frágil (Safari
   puede evictar caché/`localStorage` tras semanas sin uso, y el Stack de
   Safari no siempre se comparte con la app instalada). Mitigación honesta:
   el enlace `?stack=` compartible ya es la copia de seguridad; decirlo en
   la ayuda de instalación de iOS sin dramatizar.
5. **CSP**: `default-src 'self'` ya permite SW y manifest propios; si en el
   futuro entran ads (Adsterra), su script/iframes offline fallarán: el SW
   no debe intentar cachearlos ni bloquear la página por ellos.
6. **Icono**: un emoji renderizado puede verse pobre a 512 px; si el
   resultado no convence, alternativa gratuita: monograma «FQ» sobre el
   color de marca con cualquier editor. Es la única decisión estética que
   necesita ojo de Alain.

## 8. Impacto / esfuerzo y qué necesita sí de Alain

- **Impacto**: nulo hoy (sin tráfico), medio como retención cuando haya
  adquisición: convierte visitas sueltas en hábito comprobable (Stack +
  recortes) y suma pageviews recurrentes para ads/donaciones/sponsor.
  No es un frente de ingresos por sí mismo.
- **Esfuerzo**: MVP (manifest, iconos, SW, CTA contextual, banner offline,
  eventos) ≈ medio día–1 día de agente incluyendo pruebas offline y de
  actualización; fase 2, horas. Coste monetario: **0** (Pages estático,
  sin tiendas, sin servicios nuevos).
- **Necesita sí de Alain**: (1) desplegar/publicar el cambio cuando esté
  (regla general), (2) aprobar el icono si se genera uno nuevo,
  (3) el momento/texto del CTA si quiere opinar; por defecto, la propuesta
  de §4. No necesita dominio, cuentas ni gasto.
- **Orden sugerido dentro del plan de monetización**: después o en
  paralelo a cualquier empujón de tráfico, antes que push o dataset
  offline completo. Si hay que elegir entre esto y conseguir las primeras
  visitas, primero las visitas: la PWA retiene lo que el tráfico traiga.
