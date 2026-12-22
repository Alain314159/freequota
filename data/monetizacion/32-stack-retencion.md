# 32 — Mi Stack / favoritos: retención y viralidad al compartir

Revisor 32/50 · 2026-12-22 · Solo informe, sin código, sin gasto.
Estado de partida (PIZARRA.md): 628 servicios / 462 gratis, 52 pageviews, 0 donaciones.

## Veredicto corto

Mi Stack **ya está construido y bien pensado** — estrella por tarjeta, guardado en
`localStorage`, enlace compartible `?stack=ids`, guardar el stack ajeno con un clic y
aviso de «cambios desde tu última visita» filtrado a tu stack. No falta la función;
faltan tres cosas alrededor: **que se descubra** (hoy es una ☆ sin etiqueta y la
explicación vive en el pie de página), **que traiga de vuelta** (el aviso solo se ve
si el usuario regresa por iniciativa propia; no hay ningún canal de retorno) y **que
se pueda medir** (la analítica no registra ni una estrella, ni una copia de enlace,
ni una llegada por stack compartido). Con 52 pageviews, la viralidad no va a salir de
cuentas ni notificaciones push: sale de convertir el stack en un artefacto que el
usuario quiera enseñar («mi stack a $0») y de que compartirlo sea un toque, no copiar
una URL pelada. Todo lo propuesto es gratis y sin backend nuevo salvo donde se indica.

Por qué importa para monetizar: un directorio se visita una vez y se olvida; un stack
guardado es la única razón estructural para volver, y cada retorno es inventario para
ads/sponsor y una segunda oportunidad de donación — justo en el momento de máximo
valor percibido, cuando FreeQuota le avisa de que un free tier de *su* stack cambió.
El enlace compartido, además, trae al visitante con más intención posible: alguien a
quien un par le recomendó una combinación concreta, no un directorio genérico.

## Evidencia (repo, 2026-12-22)

### Lo que ya existe y funciona

- **Estrella por tarjeta** (`site/app.js:601-607`): ☆/★ con `aria-pressed` y
  `aria-label` correctos, 44px de zona táctil (`site/styles.css:112`). Toggle en
  `toggleStack` (`app.js:129`), persistido en `freequota.stack.v1` con guardas para
  modo privado/`file://` (`app.js:97-109`).
- **Vista Mi Stack** (`app.js:779-804`): contador en el botón (`★ Mi Stack (n)`,
  `site/index.html:45`), estado vacío con explicación y salida («Browse all
  services», `app.js:661-665`), botón «Clear Mi Stack» y «Copy share link».
- **Compartir sin cuentas**: `shareUrl("stack", ids)` genera `?stack=id1,id2,…`
  (`app.js:689`, `1034-1035`); al abrirlo, el stack ajeno **no** se guarda solo
  (`state.sharedStack`, `app.js:22`, `1240-1244`) y se ofrece «Save to Mi Stack»,
  que fusiona sin duplicar (`app.js:1041-1047`). Ids muertos de enlaces viejos se
  descartan en silencio (`app.js:1189-1192`). Compare (máx. 4) comparte igual.
- **Bucle de retorno, primera versión**: `changes.json` (62 cambios) cruzado con la
  última visita (`freequota.lastVisit.v1` / `seenChanges.v1`); insignia «n new» en el
  botón y lista «Changed since your last visit» filtrada a tu stack
  (`app.js:729-741`, `785-793`). La primera visita es línea base, no «todo nuevo»
  (`app.js:1216-1223`). Es exactamente el gancho correcto: vigilancia personalizada.
- **Privacidad coherente**: sin cookies ni cuentas; el pie lo dice (`index.html:105`).
  Esto es vendible como ventaja frente a directorios con registro obligatorio.

### Los huecos, en orden de daño

1. **No se mide nada del bucle.** `sendEvent` solo emite `pageview` y `search_zero`
   (`app.js:1247`, `noteSearchZero`); el worker solo acepta
   `pageview|search|search_zero` (`worker/src/lib.js:37`) y `normalizePath` **tira la
   query** (`lib.js:39`), así que una llegada por `?stack=` es indistinguible de una
   visita normal. Hoy es imposible saber cuántos guardan, cuántos comparten, cuántos
   llegan por un stack y cuántos de esos lo guardan — es decir, imposible saber si
   hay viralidad o retención, y cualquier mejora sería a ciegas.
2. **Descubribilidad casi nula.** La estrella no lleva texto; el `title` («Add to Mi
   Stack») no existe en móvil. La única explicación está en el pie (`index.html:105`)
   y en el estado vacío, que solo se ve tras pulsar «Mi Stack (0)» sin saber qué es.
   Nada en el hero ni tras una búsqueda sugiere guardar. Un usuario que encuentra su
   servicio y se va no ha recibido ninguna invitación a quedarse.
3. **Solo existe en la home.** Grep de `Mi Stack`/`data-star`: 0 en
   `site/services/*/index.html`, 0 en `site/best/*/`, 0 en `site/compare/`, 0 en
   `site/es/`. Pero las páginas SEO (`/best/…`, `/services/…`) son la puerta de
   entrada natural desde buscadores: quien aterriza ahí no puede guardar nada sin ir
   a la home y re-buscar. La función de retención está ausente justo donde llega el
   tráfico frío que hay que retener.
4. **Compartir es copiar una URL pelada.** Solo «Copy share link» vía portapapeles
   (`app.js:696-701`); no hay `navigator.share` (hoja nativa en móvil, donde vive
   WhatsApp/Telegram), ni texto prellenado, ni botones de red, ni exportar a
   Markdown. Y la vista previa del enlace es genérica: `og:title` es solo «FreeQuota»
   y **no hay `og:image` en ninguna página revisada**, pese a declarar
   `twitter:card=summary_large_image` (`index.html:12-16`). Un stack compartido en un
   chat se ve como un enlace más, no como «el stack $0 de alguien: Groq + Supabase +
   Cloudflare…». El receptor tampoco ve autor, motivo ni contexto: solo «Shared
   stack (n)» (`app.js:794-802`).
5. **El retorno es pasivo y frágil.** La insignia «n new» solo premia a quien ya
   volvió; no hay RSS por stack (sí hay `site/feed.xml` global de cambios), ni
   manifiesto PWA/service worker (grep: ninguno en `index.html`/`app.js`), ni
   invitación a marcar favorito del navegador. Peor: abrir Mi Stack marca **todos**
   los cambios como vistos (`app.js:829-833`), así que un toque accidental borra la
   insignia para la próxima visita aunque no haya leído nada. Y el aviso depende de
   `changes.json`, que solo recoge cambios ya verificados por humano (62 entradas,
   última tanda 2026-12-19): honesto, pero el usuario no sabe que «estamos vigilando
   tu stack» hasta que algo cambia; mientras tanto el stack parece una lista muerta.
6. **Un solo stack plano, sin red de seguridad.** Sin nombre, sin notas, sin varias
   listas («producción» vs «probando»), sin reordenar ni agrupar por categoría, sin
   exportar/importar. «Clear Mi Stack» borra todo sin confirmación ni deshacer
   (`app.js:1036-1040`). Y como vive solo en ese navegador, cambiar de móvil o borrar
   datos lo pierde: el enlace compartido serviría de copia de seguridad/sincronización
   entre dispositivos, pero nada lo presenta así. En modo privado el guardado falla en
   silencio (`lsSet` traga el error), el usuario cree que guardó y no guardó.
7. **Sin plantillas.** El stack vacío exige que el usuario ya sepa qué quiere. No hay
   stacks de arranque («App IA a $0»: LLM + hosting + BD + auth + email) que den algo
   que guardar/compartir en el primer minuto — y que, de paso, son enlaces
   compartibles ya hechos para publicar donde sea.

## Arreglos seguros (sin gastar, sin cuentas, sin publicar nada nuevo)

| # | Arreglo | Impacto | Esfuerzo |
|---|---|---|---|
| 1 | **Medir el bucle con eventos agregados y sin PII**: `stack_add`, `stack_share_copy`, `shared_stack_view`, `shared_stack_save`, con tamaño en rangos (1, 2-4, 5-9, 10+), nunca ids ni identidad. Requiere ampliar `EVENT_TYPES` en el worker y su test. Sin esto, todo lo demás es fe. | Alto (habilita decidir) | Bajo-medio |
| 2 | **Etiquetar la acción**: «☆ Save» junto a la estrella (o en la primera tarjeta) y una línea en el hero: «Star services into Mi Stack — we flag changes to your stack on your next visit». La promesa de vigilancia es el motivo para guardar, hoy invisible. | Alto | Bajo (copy) |
| 3 | **Estrella en páginas de servicio y `/best/`**: mismo `localStorage`, mismo origen; un enlace «★ Add to Mi Stack» que escribe el id sin pasar por la home. Retiene donde aterriza el tráfico SEO. | Alto | Medio (plantillas del generador) |
| 4 | **Compartir de un toque**: `navigator.share` con texto prellenado («My $0 stack on FreeQuota: Groq, Supabase, Cloudflare — free tiers verified, card/expiry included») y fallback a copiar; botón «Copy as Markdown» (lista con enlaces a cada `/services/<id>/`, lista para README/issues). El Markdown convierte cada stack en backlinks. | Alto | Bajo-medio |
| 5 | **`og:image` estática** (una imagen 1200×630 generada una vez, gratis) en home y plantillas: hoy `summary_large_image` sin imagen degrada **todos** los compartidos, no solo stacks. | Medio-alto | Bajo |
| 6 | **Nombre opcional del stack en la URL** (`?stack=…&name=Mi+app+IA`, escapado al pintar): el receptor ve «Stack compartido: Mi app IA (6)» en vez de «Shared stack». Contexto = clic y guardado. Sin backend, sin cuentas. | Medio | Bajo |
| 7 | **Stacks plantilla enlazables**: 3-5 combinaciones curadas con ids reales del dataset («$0 AI app», «$0 LLM API», «$0 hosting+BD») como enlaces `?stack=…` desde la home y el estado vacío. Dan el primer guardado y material compartible ya hecho. Deben ser editoriales, nunca pagadas (coherente con «paid placement never affects ranking»). | Medio-alto | Bajo (curar ids + enlaces) |
| 8 | **No quemar la insignia al abrir**: marcar visto solo al pulsar «Mark as read» o tras ver la lista; y en la vista del stack, línea de estado aunque no haya cambios: «No changes in your stack since <fecha> · 628 services re-checked daily». La vigilancia visible retiene aunque no pase nada. | Medio | Bajo |
| 9 | **Red de seguridad local**: confirmación o «Undo» al limpiar; aviso si `localStorage` no persiste («this browser won't keep your stack — copy your share link to keep it»); presentar el enlace como copia entre dispositivos («open this link on your phone to carry your stack»). | Medio | Bajo |
| 10 | **Contexto al receptor**: en un stack compartido, «Save to Mi Stack» ya existe; añadir «Build your own» (a la home) y, si el stack tiene huecos evidentes (p. ej. sin hosting), nada de recomendaciones automáticas dudosas: mejor enlazar `/best/` genérico. Y petición de donación contextual **solo** en la vista de cambios del propio stack («this alert is why FreeQuota exists»), nunca en el stack ajeno. | Medio | Bajo |

## Qué no construir (todavía)

- **Cuentas, email o push**: rompen la promesa «no account, no cookies», añaden
  coste operativo y superficie legal (consentimiento, bajas) para una audiencia de
  52 pageviews. El RSS global ya existe; un RSS por stack exigiría backend por
  usuario. Si algún día hay miles de stacks guardados (medido con el punto 1), se
  revisita.
- **OG dinámica por stack** (imagen con los nombres generada en el worker): es la
  versión buena del punto 5, pero es trabajo de worker + caché; primero la estática
  y medir si alguien comparte.
- **Varias listas, notas, reordenar**: solo si la medición muestra stacks grandes
  (10+) que vuelven. Antes, es complejidad sin evidencia.
- **Incentivos por compartir** (sorteos, «invita y gana»): sin presupuesto y con
  riesgo de spam; la viralidad aquí debe ser el artefacto útil, no el premio.

## Cómo saber si funciona (con el tráfico actual)

Con 52 pageviews no habrá significación estadística; se buscan señales, no p-valores:
primeros `stack_add` por semana, ratio copias/guardados, llegadas `shared_stack_view`
y cuántas acaban en `shared_stack_save` (ese es el coeficiente viral en miniatura:
guardados que nacen de un compartido ÷ compartidos). Si en un mes hay guardados pero
cero copias, el problema es el artefacto (puntos 4-7); si hay copias pero cero
guardados del receptor, el problema es la landing compartida (puntos 6 y 10); si no
hay ni guardados, el problema es descubrimiento (puntos 2-3). Cada diagnóstico tiene
arreglo distinto: por eso medir va primero.

## Necesita sí de Alain

- **Tocar el worker** para los eventos nuevos (punto 1): es código en producción con
  su test; sin su sí, la medición se queda en pageviews.
- **Las plantillas curadas** (punto 7): elegir servicios es posicionamiento editorial
  suyo; se proponen ids, él aprueba la lista. Nunca stacks patrocinados sin etiquetar.
- **Texto de compartir y nombre público del artefacto** («My $0 stack» u otro): es
  voz pública de FreeQuota; el copy exacto lo aprueba él.
- **Petición de donación dentro de Mi Stack** (punto 10): monetizar el momento de
  valor es decisión de tono suya; sin su sí, el stack queda libre de asks.
- **Cualquier canal de retorno con identidad** (email/push/cuentas) si en el futuro
  se plantea: cambia la promesa de privacidad del sitio, no se hace sin orden expresa.

## Lo que no hacer

Contadores de «X personas guardaron esto» inventados o inflados, stacks plantilla
pagados sin etiquetar, guardar el stack ajeno sin que el receptor lo pida (hoy se
hace bien: no se guarda solo), pedir registro para compartir, ni oscurecer que el
stack vive solo en el navegador: esa honestidad («saved only in your browser») es
parte de por qué alguien confiaría en compartirlo.
