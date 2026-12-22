# 41 — Accesibilidad como conversión y confianza (WCAG 2.2 AA)

Revisor 41/50 · 2026-12-22 · Solo informe: sin código, sin gasto, sin publicar/contactar, sin Gemini.
Estado de partida (PIZARRA.md): 628 servicios / 462 gratis, 52 pageviews, 0 donaciones.

Método y límite honesto: auditoría estática de `site/index.html`, `site/app.js`,
`site/styles.css` y plantillas generadas (687 HTML; muestra: home, Groq,
about/methodology/sponsor/es/confidence), con ratios de contraste calculados
desde los HSL del CSS. **No** se probó con lector de pantalla, teclado real ni
navegador: los fallos de foco/lectura se deducen del DOM/JS y deben confirmarse
con NVDA/JAWS + VoiceOver antes de declarar conformidad. Con 52 pageviews no
hay datos para atribuir donaciones a la accesibilidad; el argumento es de
fricción eliminable y de confianza, no una promesa de ingresos.

## Veredicto corto

FreeQuota ya hace bien lo difícil de fingir: texto real (no imágenes de texto),
badges con palabra y no solo color («No card», «Card: unknown»), fecha +
«official source» por tarjeta, estrella con `aria-pressed` y nombre completo
(«Add Groq to Mi Stack», `app.js:606`), foco visible de 3px con contraste
5,8–6,5:1, modo oscuro que **sí** pasa contraste, favicons decorativos con
`alt=""`, breadcrumb con `aria-current` en fichas, y páginas de servicio que
funcionan sin JS. Eso es confianza accesible de verdad.

Lo que bloquea conversión es más prosaico y está concentrado en tres sitios:
(1) el **tema claro** deja el texto de confianza (verificado, badges, aviso de
red) por debajo de 4,5:1; (2) la **home exige atravesar 60 tarjetas** sin
salto, con nombres repetidos («Compare», «official source») y re-renders que
tiran el foco al `body`; (3) el **bloque de donación** —la única conversión—
tiene estado contradictorio para lector de pantalla, errores sin asociar al
campo, el aviso irreversible *después* de los botones de copiar y un
`autocomplete="name"` que invita a publicar el nombre real en el muro.
Ningún arreglo exige gasto, cuentas ni publicar nada nuevo: son plantilla,
CSS y copy.

## Evidencia

### 1. Contraste: el tema claro castiga justo el texto que vende confianza

Calculado desde `:root` de `styles.css:1` (claro) y `:2` (oscuro). Umbral AA
para texto normal: 4,5:1 (WCAG 1.4.3); los badges son 12px/600, no texto
grande, así que no les aplica el 3:1.

| Par (claro) | Ratio | Dónde |
|---|---:|---|
| `--warn` sobre `--warnbg` | **3,11** | badge «Card required», expiraciones, `.support-warning` (14px) |
| `--good` sobre `--goodbg` | **3,49** | badge «Free tier» / «No card» |
| `--bad` sobre `--badbg` | **4,36** | badge `bad` |
| `--g500` sobre `--bg` / `--card` | **3,83 / 4,03** | «Verified <fecha>» 12px, footer 13px, `.meta`, «report an error», fuente de benchmark |
| `--good` sobre `--p100` | **3,25** | `.copy-status`: la confirmación «Address copied…» |
| borde `--g300` sobre `--card` | **1,66** (oscuro 2,16) | borde que identifica selects, chips, presets e inputs de donación (1.4.11 pide 3:1) |

En oscuro los mismos pares dan 6,1–10,2:1: el problema es solo el tema claro,
que es el que ve quien no ha activado modo oscuro. Es decir, hoy «Verified
2026-12-17 · official source» y «Only USDT on BNB Smart Chain; other networks
will be lost» son literalmente lo menos legible de la página para baja visión,
pantalla al sol o móvil barato. Un donante que no puede leer el aviso de red
no dona: o dona mal, que es peor para la confianza.

Lo que ya pasa y no hay que tocar: `--g700` 8,2–8,6, `--p700` 8,0–9,6,
blanco sobre `--p500` 6,12 (botones y preset elegido), foco `:focus-visible`
(`styles.css:48`) 5,8–6,5 en ambos temas.

### 2. Teclado y lector de pantalla: 60 tarjetas sin atajo, foco que se pierde

- **Sin skip link en ninguna página** (0 en 687 HTML) y solo 2 `<main>` en
  todo el sitio: home y una más; las ~685 generadas no tienen landmark
  principal. En la home, `PAGE_SIZE = 60` (`app.js:7`) y cada tarjeta aporta
  ~5 paradas de tabulación (título, estrella, Compare, fuente, reportar; más
  benchmark/regiones cuando existen): del orden de **300 paradas** entre los
  filtros y «Show more»/Support. El enlace «♥ Support» de la nav
  (`index.html:48`) es el único atajo, pero `#support` no tiene
  `tabindex="-1"`, así que el salto visual no garantiza que el foco ni el
  lector aterricen en el bloque. WCAG 2.4.1 (bypass) incumplido en la práctica
  para teclado vidente; el lector sí puede saltar por encabezados/landmarks,
  pero las fichas generadas ni siquiera ofrecen `main`.
- **Nombres repetidos**: el checkbox de cada tarjeta se anuncia solo como
  «Compare» (`app.js:608-611`), 60 veces idénticas, mientras la estrella sí
  incluye el servicio. Igual con «official source», «benchmark source»,
  «report an error» por tarjeta y «source» ×288 en páginas generadas: en la
  lista de enlaces de un lector son indistinguibles y ninguno avisa de que
  abre pestaña nueva (`target="_blank"` en `app.js:640-644`, sin texto ni
  `aria-label`). En contexto puede pasar 2.4.4, pero como experiencia de
  confianza es mala: verificar la fuente —el gesto central del producto—
  exige adivinar qué enlace es de qué servicio.
- **Foco destruido al re-renderizar**: quitar un servicio desde la bandeja o
  la tabla comparativa, cerrar/limpiar la comparación o Mi Stack, o
  desmarcar la estrella dentro de Mi Stack regeneran el `innerHTML` del
  contenedor que tenía el foco (`renderTray`/`renderCompareSection`/
  `renderStackBar`, `app.js:746-806`; `render()` en stack, `:1009-1013`):
  el foco cae al `body` y el usuario de teclado vuelve al principio de la
  página. «Compare side by side» hace `scrollIntoView({behavior:"smooth"})`
  (`:1027-1028`) sin mover el foco a la sección y sin respetar
  `prefers-reduced-motion` (el CSS solo lo aplica al hover de tarjeta,
  `styles.css:107`). «Show more» conserva el foco en el botón, pero las
  tarjetas nuevas se insertan *antes* que él: para leerlas hay que retroceder.
- **Estados que no se anuncian** (4.1.3): el contador «Services (N)», la
  nota de «card unknown» (`#unknown-count`, la advertencia de honestidad más
  importante del filtro) y «Compare 1/4» de la bandeja no son regiones
  `status`; solo `#search-note` y los mensajes de copiar lo son. Quien filtra
  con lector no sabe cuántos quedan ni que se ocultaron los de tarjeta
  desconocida. La bandeja lleva `aria-label` sobre un `<div>` sin rol
  (`index.html:107`): se ignora. Con 1 servicio, «Compare side by side» está
  `disabled` sin explicación visible de que hacen falta 2; igual el checkbox
  Compare deshabilitado al llegar a 4: el motivo vive solo en `title`
  (`app.js:609,724`), invisible para tacto, teclado y la mayoría de lectores,
  y la etiqueta atenuada al 45% (`styles.css:117`) baja aún más su contraste.
  Mismo patrón `title`-only en la explicación de calidad/benchmark
  (`app.js:544-547`), el «≠» de filas que difieren (`:195`) y el badge
  «N new» (`:738`): información de confianza solo al pasar el ratón.
- **Foco tapado**: la bandeja fija inferior (`styles.css:121`) y el buscador
  `sticky` (`:43`) pueden cubrir el elemento enfocado al tabular (2.4.11);
  el `padding-bottom` del body solo protege el final de la página, no las
  tarjetas intermedias. No hay `scroll-margin` en ningún destino.

### 3. Donación: el embudo final, paso a paso

Orden actual (`index.html:66-100`): presets → nombre → importe custom →
«Get my exact amount» → «Send X USDT to:» → dirección → Copy address / Copy
amount / Star → estado → **aviso de red** → claim. Problemas:

1. **Estado contradictorio**: escribir un importe custom actualiza el total
   pero no desmarca el preset; visualmente y por `aria-pressed` sigue elegido
   «$5» mientras se envían 7 (`app.js:1092` no toca los presets). Para un
   pago irreversible, que la UI afirme dos importes a la vez es un fallo de
   confianza, no solo de 4.1.2.
2. **Errores sin asociar** (3.3.1): importe inválido, hash inválido o fallo
   de red se escriben en `#copy-status`, que está *encima* del aviso y fuera
   del `<details>` del claim; no hay `aria-invalid`, `aria-describedby` ni
   movimiento de foco al campo. El lector lo oye (es `role="status"`), pero
   el usuario vidente con zoom puede no verlo nunca: está fuera de su
   viewport justo cuando mira el botón que pulsó.
3. **Aviso después de la acción**: «Only USDT on BNB Smart Chain (BEP-20);
   other networks/assets will be lost» va tras los botones de copiar y con
   contraste 3,11:1. El estado al copiar la dirección sí repite la red
   (`app.js:1100`); al copiar el importe, no.
4. **`autocomplete="name"` en un nombre público** (`index.html:77`): el
   navegador ofrecerá el nombre real completo para un muro público, cuando el
   placeholder sugiere «Alex» o anónimo. Es el tipo de detalle que convierte
   una donación en exposición no deseada; debe ser `autocomplete="off"` o
   `nickname`, con la advertencia «esto se publica tal cual» junto al campo.
5. **Doble copia, doble cambio de app**: dirección e importe exacto se copian
   por separado y el portapapeles guarda uno; en móvil eso es copiar → wallet
   → pegar → volver → copiar → wallet → pegar, con decimales exactos que no
   se pueden teclear de memoria. No hay QR ni enlace de pago (y no se propone
   inventarlos sin verificar compatibilidad de wallet), pero tampoco una
   lista de comprobación numerada (1 red, 2 importe exacto, 3 dirección) que
   reduzca el error. La dirección en `/about/` y `/sponsor/` ni siquiera
   tiene botón de copiar: hay que seleccionarla a mano, 42 caracteres con
   `word-break:break-all`.
6. **Entrada redundante** (3.3.7): quien puso nombre en el pledge debe
   reescribirlo en el claim; se puede precargar. Y «Get my exact amount» se
   exige también al anónimo sin explicar antes por qué (la explicación,
   `#pledge-note`, va debajo del botón y del importe).
7. Lo bueno, a conservar: presets de 48px con `aria-pressed`, inputs de 44px
   y fuente heredada (sin zoom forzado en iOS), `inputmode="numeric"`,
   confirmaciones por `role="status"`, muro oculto si está vacío, y la
   dirección visible en HTML estático aunque falle JS.

### 4. Estructura, idioma y reflujo en las páginas que captan tráfico

- Las fichas de servicio (628) son la puerta SEO y funcionan sin JS, pero su
  tabla no tiene `<caption>` ni `scope` (0 en todo el sitio; la comparativa
  de la home sí usa `scope="col/row"`, `app.js:187-195`, prueba de que el
  patrón ya existe), y la home tampoco enlaza Methodology/About/Sponsor en
  nav ni footer (`index.html:48,103-106`): quien llega por buscador y navega
  por landmarks no tiene ruta a las páginas de confianza sin adivinar la URL.
  Las generadas sí llevan ese footer: navegación inconsistente (3.2.3).
- `confidence.html` no carga `styles.css`, ni nav, ni `main`: la página que
  prueba el rigor parece abandonada y su tabla usa nombres crudos de campo
  («card_required, expires, paid_from») sin traducir a lenguaje llano.
- Idioma: la home es `lang="en"` pero mezcla «Mi Stack», placeholder con
  «crear fotos» y ejemplos en español sin `lang="es"` (3.1.2), y no ofrece
  enlace visible a `/es/` (solo `hreflang` en el `<head>`). Las páginas
  `/es/best/*` sí marcan `lang="en"` en el enlace a la ficha, pero la
  descripción en inglés que sigue al enlace queda fuera de ese marcado: un
  lector en español la pronuncia como español. Y `/es/` no tiene bloque de
  apoyo: el público hispanohablante no tiene ni la opción de donar sin pasar
  a la home en inglés.
- Reflujo/zoom: la tabla de la home (9 columnas) no tiene contenedor con
  scroll horizontal —la comparativa sí, `.compare-scroll`— y las celdas no
  tienen `overflow-wrap`; a 400% o en móvil estrecho se aplasta o desborda
  (1.4.10). Lo mismo en la tabla de ficha con regiones/URLs largas.
- Sin `<noscript>` en ninguna página: sin JS la home dice «Loading dataset…»
  para siempre, con buscador muerto y rejilla vacía, aunque la dirección de
  donación sí se ve. Un mensaje honesto («el buscador necesita JS; el dataset
  y las fichas no») cuesta una línea y evita la impresión de sitio roto.
- Objetivos táctiles: Support 36px y enlaces de nav ~34px, botón × de la
  bandeja 32px: pasan el mínimo AA de 24px (2.5.8) pero quedan bajo los 44px
  que el resto de controles ya cumple; justo el CTA de donación es el más
  pequeño. Emojis sin `aria-hidden` en H1 (📡), ♥/⭐ de CTAs y 🆓💳📊🌍 de
  tarjetas: cada lector los anuncia distinto y ensucian el nombre accesible.

## Arreglos seguros (sin gastar, sin publicar nada nuevo, sin inventar datos)

| # | Arreglo | Impacto conversión/confianza | Esfuerzo |
|---|---|---|---|
| 1 | Tema claro: oscurecer `--g500`, `--good`, `--warn`, `--bad` hasta ≥4,5:1 sobre sus fondos y `--g300` hasta ≥3:1 (o borde de 2px). Solo variables CSS; el oscuro no se toca. | Alto: «Verified», badges y aviso de red legibles | Bajo |
| 2 | Skip link «Skip to services / Support» en home y plantillas; `<main>` en las generadas; `#support` y `#results-title` con `tabindex="-1"`. | Alto teclado | Bajo (plantilla) |
| 3 | Nombres completos: «Compare Groq», «Official source for Groq (opens in new tab)», idem benchmark/report; `aria-hidden` en emojis decorativos. | Alto lector / verificación | Bajo |
| 4 | Anunciar resultados: `role="status"` en contador + nota de unknown (con debounce) y en «Compare N/4»; motivo visible cuando Compare está deshabilitado (sustituir `title`-only por texto o `aria-describedby`). | Alto | Bajo-medio |
| 5 | No perder el foco: tras quitar/cerrar/limpiar, devolver foco a un destino estable (bandeja, botón Compare de la tarjeta, encabezado de sección con `tabindex="-1"`); `scrollIntoView` sin smooth si `prefers-reduced-motion`; `scroll-margin-top/bottom` para sticky/bandeja. | Alto teclado | Medio |
| 6 | Donación: desmarcar presets al teclear custom (y viceversa); aviso de red **antes** de copiar y repetido en ambos estados de copia; errores junto al campo con `aria-describedby`/`aria-invalid` y foco al primer error; `autocomplete="off"` + «se publica tal cual»; precargar nombre en claim; checklist numerada red→importe→dirección. | Alto: es el embudo | Bajo-medio |
| 7 | Footer de home = footer de generadas (Methodology/About/Sponsor/Changes/RSS) y enlace visible «Español» a `/es/`; bloque de apoyo enlazado desde `/es/` (aunque sea a `/#support`). | Medio | Bajo |
| 8 | `scope`/`caption` en tablas de ficha, home y confidence; `styles.css` + nav en `confidence.html` y campos en lenguaje llano; contenedor scroll para tabla home/ficha. | Medio | Bajo (generador) |
| 9 | `<noscript>` honesto en home; Support/nav/× a 44px; `lang` en fragmentos ES de la home y en descripciones EN de `/es/*`; `:focus-within` en toggles para ver el foco en la píldora entera. | Medio-bajo | Bajo |
| 10 | `forced-colors`: borde/outline para preset elegido y badges, para que el estado no dependa solo del fondo. | Bajo (nicho Windows HC) | Bajo |

Verificación propuesta antes de darlo por hecho (gratis, en la VM): contraste
recalculado desde el CSS final; recorrido solo-teclado home→filtro→tarjeta→
comparar→support→copiar; NVDA/Firefox o VoiceOver/Safari en home, una ficha y
el bloque de donación; zoom 400% en tabla y ficha. Declarar «WCAG AA» en la
web solo tras esa pasada, y aun así como objetivo, no como certificación.

## Necesita sí de Alain

- **QR o enlace de pago** para la dirección/importe exacto: reduce el doble
  copiar-pegar en móvil, pero exige verificar qué wallets lo interpretan bien
  en BEP-20 y que el importe con decimales viaje intacto; un QR mal generado
  en un pago irreversible es peor que no tenerlo. Sin su sí y esa prueba, no.
- **Declaración de accesibilidad pública** (página o línea en About con
  estado y vía de contacto para barreras): es una promesa pública y un canal
  que hay que atender; el texto lo aprueba él.
- **Reducir tarjetas por página o paginar** para acortar el recorrido de
  teclado: cambia la experiencia de descubrimiento/SEO interno; el skip link
  (punto 2) resuelve sin tocar `PAGE_SIZE` si prefiere no moverlo.
- **Traducir el bloque de donación al español** en `/es/`: copy público nuevo;
  enlazar a `/#support` no necesita sí, traducirlo sí.

## Lo que no hacer

No comprar un «widget de accesibilidad»/overlay (gasto, y la evidencia es que
no arregla contraste ni foco y puede empeorar el lector), no declarar
conformidad WCAG sin prueba con tecnología asistiva, no esconder el aviso de
red tras un tooltip para «limpiar» el bloque, y no usar la accesibilidad como
argumento comercial («dona porque somos accesibles») antes de que los puntos
1–6 estén hechos y verificados: hoy sería exactamente el tipo de afirmación
sin verificar que FreeQuota existe para desmentir.
