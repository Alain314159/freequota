# 26 — UX móvil y conversión

Reviewer 26/50 · 2026-12-22 · Solo lectura: sin código, sin gasto, sin
publicar/contactar.
Alcance: home/buscador, tarjetas, tabla, comparar/Mi Stack, fichas e hubs
generados, donación y sponsor en pantallas estrechas.
Estado de partida (pizarra): 628 servicios / 462 con free tier, 52 pageviews,
0 donaciones.

Método y límite: auditoría estática del repo (`site/index.html`,
`site/styles.css`, `site/app.js` y HTML generado en `site/`), no prueba en
dispositivo real ni en navegador. Las alturas de «primer pantallazo» de abajo
son estimaciones por modelo de cajas CSS para 360×740 y 390×844, no
mediciones; hay que confirmarlas en Android/iOS reales antes de darlas por
buenas. Complementa a 25-funnel (dónde falta el ask), 27-performance (peso/
CWV) y 43-pwa (instalación/offline); aquí no se repiten esos frentes.

## Veredicto en una frase

La base móvil es sana (una columna, viewport en las 687 páginas, objetivos
táctiles principales de 44–48 px), pero **el recorrido de conversión está
pensado en vertical de escritorio**: en el móvil el primer resultado queda
bajo el pliegue, al teclear el teclado tapa justo el momento de valor, el
buscador «sticky» en realidad no acompaña el scroll, y donar exige dos
copias y dos cambios de app; las fichas e hubs —la landing probable desde
Google en el móvil— no tienen ni botón de visita ni de apoyo con tamaño de
dedo.

Con 52 pageviews y 0 donaciones no hay tasas que analizar: todo es fricción
estructural observable en el código.

## Lo que ya está bien (no tocar sin motivo)

- `viewport width=device-width, initial-scale=1` en 687/687 HTML; rejilla a
  1 columna bajo 640 px (`styles.css:38`); modo oscuro y
  `prefers-reduced-motion` contemplados.
- Objetivos principales correctos: controles/filtros/chips `min-height:44px`,
  presets de donación 48 px y flexibles en móvil (`styles.css:106`), estrella
  y checkbox Compare 44 px, `.btn` 44 px.
- Buscador a 18 px (evita el zoom automático de iOS al enfocar) y campo de
  importe custom con `inputmode="numeric"`; nombre del donante con
  `autocomplete="name"`.
- Comparar lado a lado sí tiene scroll horizontal contenido
  (`.compare-scroll{overflow-x:auto}`, tabla `min-width:640px`): no rompe la
  página, aunque falte pista visual de que se puede desplazar.
- Las 686 páginas generadas son HTML+CSS sin JS: en móvil cargan casi al
  instante (detalle en 27). El problema móvil no es peso en esas páginas, es
  jerarquía y tamaño de los enlaces.

## Hallazgos por etapa del recorrido

### 1. Home: el valor empieza bajo el pliegue

Orden en `index.html`: H1 (36 px en móvil) + subtítulo de 18 px (~5 líneas a
360 px) + línea de metadatos + 6 controles + nav de categorías con la
pastilla «♥ Support» + título de resultados + tarjetas. Los 6 controles
(buscador, 2 toggles, 2 selects, «Compare as table», «★ Mi Stack») envuelven
en unas 4 filas de 44 px más el buscador (~58 px) a 360 px de ancho.

Estimación por cajas CSS: la primera tarjeta empieza a ~950–1.100 px del
top, es decir, **fuera del primer pantallazo tanto a 740 como a 844 px de
alto**, y la pastilla Support queda también bajo el pliegue o pegada a su
borde. El visitante móvil ve promesa y filtros, pero ningún servicio ni
ningún ask sin hacer scroll. Para un directorio cuyo valor es «encuentra tu
free tier», el primer pantallazo debería contener buscador + al menos el
inicio de un resultado (o de las categorías).

### 2. Buscar con el teclado abierto: el momento de valor queda tapado

- Al enfocar `#q`, el teclado ocupa ~40–50 % del alto útil. Entre el
  buscador y los resultados quedan los otros 5 controles y la nav: el
  usuario teclea, la lista se re-renderiza (debounce 150 ms, bien), pero
  **no ve ni el conteo ni la primera tarjeta sin cerrar el teclado o hacer
  scroll a ciegas**. No hay scroll a resultados al enviar, ni
  `enterkeyhint="search"`, ni conteo pegado al buscador.
- El placeholder («Search anything: crear fotos, make music, code for free,
  DeepSeek…») se trunca a 360 px: se pierde justo el ejemplo en español.
- `#q{position:sticky;top:12px}` **no funciona como buscador persistente**:
  su bloque contenedor es `.controls`, así que solo puede pegarse dentro de
  la altura de ese contenedor; al bajar por las tarjetas, el buscador se va
  con el header. Quien ha bajado 20 tarjetas y quiere refinar tiene que
  volver arriba del todo (y al volver pierde su posición de lectura). La
  clase `.searchbar` sticky que sí serviría existe en CSS pero ningún HTML
  la usa.
- Los toggles «No card required» / «Never expires» tienen CSS `.active`
  pero el JS nunca lo aplica a esos dos controles: el único indicador de
  filtro activo es el checkbox nativo pequeño dentro de la pastilla. En
  móvil, con sol o prisa, es fácil no saber qué filtro está puesto; y no hay
  «limpiar filtros» visible fuera del estado vacío/rescate.

### 3. Tarjetas: densas para escanear con el pulgar

- Orden interno: título → fila de acciones (estrella + Compare, 44 px) →
  tagline → límite gratuito → modelos → decisión → benchmark → regiones →
  hasta 7–8 badges que envuelven en 2–3 filas → notas → «verified / official
  source / report an error» a 12 px. **La acción (estrella/comparar) va
  antes que el dato que decide (el límite)**, y cada tarjeta ocupa
  fácilmente 380–650 px de alto en móvil.
- `PAGE_SIZE=60` fijo también en móvil: sin buscar, llegar al bloque
  `#support` exige atravesar 60 tarjetas (estimación: 30–50 pantallazos).
  «Show more» inserta otras 60 **antes** de `#support`, alejándolo más, y
  no hay atajo de vuelta («↑ buscar» / «♥ apoyar») desde el fondo de la
  lista. La única entrada a donar en la home sigue siendo la pastilla de la
  nav superior y el bloque final (ver 25).
- Solo el título es enlace a la ficha (~30 px de alto de línea, bajo el
  mínimo táctil de 44); el resto de la tarjeta no es tappable. Los enlaces
  secundarios («official source», «report an error», fuentes de benchmark)
  van a 12 px en línea, pegados entre sí: objetivo real de ~18 px de alto,
  con riesgo de tocar el de al lado y salir del sitio sin querer.
- La vista «Compare as table» es la peor superficie móvil: tabla de 9
  columnas y `#tablewrap` **sin `overflow-x`** (a diferencia de la tabla de
  comparar). A 360 px las columnas se estrujan o la página desborda en
  horizontal, y el nombre de cada servicio enlaza directo fuera, saltándose
  ficha y donación. En móvil esta vista resta más de lo que suma.

### 4. Comparar y Mi Stack: la bandeja tapa y desorienta

- `.compare-tray` es fija abajo (`bottom:8px` en móvil) sin
  `env(safe-area-inset-bottom)` ni `viewport-fit=cover`: puede quedar sobre
  la barra de gestos/home indicator. Con 4 servicios, los chips + 3 botones
  envuelven en varias filas y la bandeja puede superar los 120 px de
  `padding-bottom` reservados en `body`, tapando «Show more», el bloque de
  apoyo o el footer.
- El botón de quitar de cada chip (`.icon-btn`) es de 32×32 px, el único
  objetivo principal por debajo de 44.
- Al pulsar «Compare side by side» se hace scroll suave hasta la sección de
  comparación (bien), pero al cerrarla **no se vuelve a la posición de la
  lista** donde estaba el usuario: entre 60 tarjetas, se pierde el sitio.
  Igual al entrar/salir de Mi Stack.
- Compartir es solo «Copy link» (`navigator.clipboard`); no se usa
  `navigator.share`. En móvil la hoja nativa de compartir (WhatsApp,
  Telegram…) es el gesto natural de difusión y hoy exige copiar, cambiar de
  app y pegar a mano: la misma fricción que en donar.

### 5. Fichas e hubs generados: landing móvil sin botones

- Ficha de servicio (628 páginas): breadcrumb que envuelve, H1 a 36 px,
  subtítulo y tabla de 2 columnas (mediana 9 filas, máximo 20 en las
  fichas generadas). La tabla en sí se lee bien a 360 px, pero **«Visit X»
  va al final, en un párrafo en línea mezclado con «official page»,
  «source» ×2 y la fecha de verificación**, todo a tamaño de texto corrido.
  No hay botón de visita ni caja de apoyo; el único «Sponsor» es un enlace
  de footer a 13 px entre otros seis. Quien aterriza de Google, lee el
  límite (valor entregado) y quiere actuar, tiene que cazar el enlace
  correcto con el dedo.
- Hubs `/best/*` (hasta 89 ítems en free-llm-apis, 45 en imágenes): cada
  ítem es un bloque `.change` donde **solo el nombre en negrita es enlace**;
  el resto del bloque, que es lo que el pulgar tiende a tocar, no hace nada.
  Sin buscador, sin filtro y sin nav pegajosa dentro del hub: bajar 89
  ítems y volver arriba es todo scroll manual. Mismo patrón en
  `/alternatives/`, `/compare/`, `/changes/` y `/es/`.
- Footer y nav de categorías: enlaces a 13–15 px con `padding:6px 4px`
  (~34 px de alto; la pastilla Support, 36 px de mínimo). Por debajo de 44
  y muy juntos: en la práctica, la nav es difícil de acertar a la primera.

### 6. Donar desde el móvil: dos copias, dos cambios de app

Lo bueno: presets 48 px en fila flexible, botones de copiar a ancho casi
completo en móvil, aviso de red repetido en el mensaje de «Address copied».

La fricción que mata la conversión impulsiva en el móvil:

1. El bloque llega tras las 60 tarjetas (punto 3) y es largo: lede, párrafo
   de «no hay total en vivo», presets, nombre, importe custom, botón
   «Get my exact amount», dirección, dos botones de copiar y «⭐ Star on
   GitHub» compitiendo en la misma fila visual. Con el teclado abierto para
   nombre/importe, el botón de copiar queda fuera de pantalla.
2. **El portapapeles solo guarda una cosa**: copiar dirección → cambiar a la
   wallet → pegar → volver al navegador → copiar importe (con decimales
   exactos si hay pledge) → cambiar a la wallet → pegar. Cuatro cambios de
   app para 5 USDT, y el importe exacto con decimales es justo lo que no se
   puede teclear de memoria sin error. No hay QR ni enlace a wallet (ver 25,
   propuesta 8: necesita sí expreso por el riesgo de red equivocada).
3. El aviso «Only USDT on BNB Smart Chain (BEP-20)» va **después** de los
   botones de copiar; quien copia y salta a la wallet puede no haberlo
   leído (el mensaje de éxito lo repite solo para la dirección, no para el
   importe).
4. El estado de copia (`#copy-status`) aparece bajo los botones: si el
   usuario ha hecho scroll o el teclado tapa la zona, no ve la confirmación.
5. Claim por TXID: pegar 66 caracteres en un campo sin
   `autocapitalize="off"`/`autocomplete="off"` (solo `spellcheck="false"`).
   Riesgo menor, pero es el paso de quien ya donó y quiere su nombre: no
   debería fallar por autocorrección.

### 7. Sponsor y About en móvil: dirección sin copiar

`/sponsor/` y `/about/` muestran la dirección USDT como `<code>` en texto
plano, sin botón de copiar (las páginas generadas no cargan JS). En móvil
eso es pulsación larga + seleccionar 42 caracteres hexadecimales a mano:
lento y propenso a copiar de menos. El alta de sponsor exige además abrir
un issue de GitHub, que en móvil suele implicar login o salto a la app.
Para un patrocinador que llega desde su propia ficha, es el peor momento
para pedirle eso sin alternativa (ver 25).

### 8. Medición móvil: hoy no se puede saber nada

La analítica solo emite en la home y sin dimensión de dispositivo/viewport
(ver 19/25). No se puede distinguir «el móvil no convierte» de «nadie llega
en móvil», ni ver si la gente toca Support, copia la dirección o abandona
en la tabla. Cualquier rediseño móvil sin eventos de intención por tramo de
ancho (bucket agregado, sin PII) es a ciegas.

Nota de anuncios (solo el ángulo móvil; detalle en 05/06/27): si entra un
anuncio, que no sea sticky inferior —competiría con la bandeja de comparar
y con el pulgar sobre «Copy address»— ni entre buscador y resultados. El
`.ad-slot` actual reserva 90 px de leaderboard de escritorio, no un formato
móvil.

## Propuestas ordenadas por impacto/esfuerzo

Todo es propuesta; nada aplicado. Esfuerzo: S = CSS/plantilla en una sesión,
M = plantilla + JS, sin gasto en ningún caso.

| # | Cambio | Dónde | Impacto móvil | Esfuerzo |
|---|---|---|---|---|
| 1 | Primer pantallazo útil: en ≤640 px, header compacto (padding 48→20, subtítulo recortado a 2 líneas o tras «más», nav de categorías como fila deslizable horizontal) para que buscador + inicio del primer resultado entren a 740 px | `index.html`/`styles.css` | Alto: el valor se ve sin scroll | S |
| 2 | Buscador de verdad persistente y útil con teclado: sacar `#q` de `.controls` a una barra sticky propia (con fondo y `safe-area`), conteo de resultados pegado a la barra, `enterkeyhint="search"`, placeholder corto («crear fotos, make music, DeepSeek…») y al enviar, scroll al primer resultado | `index.html`/`styles.css`/`app.js` | Alto: arregla buscar, que es la conversión de valor | M |
| 3 | Filtros tras un botón «Filtros (n)» en móvil que despliega los 5 controles; estado activo visible en toggles (aplicar el `.active` que ya existe) y «Limpiar» siempre que haya filtro/búsqueda activa | `index.html`/`app.js` | Alto: devuelve ~180 px al primer pantallazo y elimina filtros invisibles | M |
| 4 | Tarjeta compacta en móvil: título + estrella en la misma fila, límite justo debajo, máximo 3 badges clave (free tier, tarjeta, expira) y el resto (benchmark, regiones, notas, decisión) en la ficha o tras «detalles»; título con área táctil de 44 px y enlaces secundarios con padding vertical | `app.js`/`styles.css` | Alto: escanear 60 deja de ser 40 pantallazos; el ask tras resultados se acerca | M |
| 5 | `PAGE_SIZE` menor en pantallas estrechas (p. ej. 20) + tira de apoyo contextual tras la primera tanda cuando hay búsqueda/filtro activo (una línea → `#support`), sin popup ni barra fija permanente | `app.js`/`index.html` | Medio-alto: captura el «encontré» sin castigar al que explora (coordina con 25#4) | M |
| 6 | Ficha móvil con acciones de dedo: botón «Visit X» a ancho completo tras el resumen de límites y caja compacta de apoyo/sponsor antes de Alternativas (25#1), con enlaces de fuente separados y ≥44 px | Plantilla en `gen_pages.py` → 628 págs. | Alto: es la landing de Google en móvil | S |
| 7 | Hubs tappables: todo el bloque `.change` como enlace (o enlace estirado), nombre + límite en 2 líneas máximo con elipsis, y nav de categorías pegajosa o «volver arriba» tras 15 ítems | `gen_pages.py`/`styles.css` | Medio-alto: 45–89 ítems dejan de ser una pared de texto | S |
| 8 | Vista tabla en móvil: o se oculta el toggle bajo 640 px, o `#tablewrap{overflow-x:auto}` con primera columna fija y pista de desplazamiento; y el nombre enlaza a la ficha, no fuera | `styles.css`/`app.js` | Medio: elimina la superficie que hoy puede desbordar la página | S |
| 9 | Bandeja de comparar segura: `bottom:calc(8px + env(safe-area-inset-bottom))`, chips en una fila deslizable, quitar a 44 px, `padding-bottom` de body según alto real de la bandeja, y restaurar la posición de scroll al cerrar comparar/Mi Stack | `styles.css`/`app.js` | Medio: deja de tapar CTAs y de perder al usuario | M |
| 10 | Donación en un solo gesto de copia guiada: aviso BEP-20 antes de copiar, orden «1. Copia la dirección · 2. Copia el importe exacto» con estado junto a cada botón, «Star on GitHub» degradado a enlace de texto, `autocapitalize/autocomplete=off` en el TXID. QR/deep-link solo con sí expreso (25#8) | `index.html`/`app.js` | Medio-alto en el checkout que ya existe | S |
| 11 | Botón «Copy address» también en `/sponsor/` y `/about/` (JS mínimo en plantilla o reutilizar el patrón de la home) | `gen_pages.py` | Medio: quita la selección manual de 42 caracteres | S |
| 12 | `navigator.share` con fallback a copiar en Mi Stack/comparar (y, si se quiere, en ficha) | `app.js` | Medio: difusión con el gesto nativo del móvil | S |
| 13 | Eventos de intención con bucket de ancho (≤640 / >640), agregados y sin PII: búsqueda con resultados, toque en Support, preset, copiar dirección/importe, salida «Visit», vista de ficha/hub | `app.js`, plantilla, Worker | Alto como habilitador: sin esto no se sabe si lo anterior funcionó | M |

Secuencia sugerida con el tráfico actual: 13 + 6 + 7 (medir y arreglar las
landings que ya reciben visitas) en el mismo despliegue; después 1 + 2 + 3
(primer pantallazo y búsqueda); luego 4 + 5 + 10 (tarjetas y checkout);
8, 9, 11, 12 cuando se toque esa zona. Sin A/B testing posible con 52
pageviews: cambios secuenciales y lectura de eventos de intención.

Verificación mínima antes de dar cualquier cambio por bueno (gratis, sin
publicar nada nuevo): matriz 320 / 360 / 390 / 430 px en Android Chrome e
iOS Safari, con teclado abierto buscando, bandeja con 4 comparados, vista
tabla, bloque de donación completo y una ficha + un hub generados. Criterio:
primer resultado visible sin scroll a 360×740, ningún desborde horizontal,
ningún objetivo principal bajo 44 px, y copiar dirección+importe sin perder
el aviso de red. Verde en emulador no prueba teléfono real: si Alain puede
mirarlo en su Redmi, esa es la prueba que manda.

## Lo que no recomiendo

- Barra fija permanente de «♥ Donate» abajo: compite con la bandeja de
  comparar, tapa contenido con el pulgar y quema la confianza que es el
  activo del directorio. El ask contextual tras buscar (propuesta 5) captura
  el mismo momento sin invadir.
- Popup/interstitial de donación o de instalación al llegar en móvil, y
  anuncios sticky inferiores o entre buscador y resultados.
- Esconder datos de la tarjeta sin dejarlos a un toque (ficha/detalles): la
  propuesta 4 reordena, no recorta la verificación que diferencia a
  FreeQuota.
- «Optimizar para móvil» rehaciendo la home como app con framework: el sitio
  estático ligero es la ventaja (27); todo lo de arriba es CSS/plantilla/JS
  menor sobre lo que hay.

## Necesita sí de Alain

- **Todo cambio público de layout/copy móvil** (propuestas 1–12): nada se ha
  tocado; en especial recortar el subtítulo del header, plegar filtros tras
  un botón y compactar tarjetas cambia qué se ve primero y es decisión suya.
- **Ocultar la vista tabla en móvil** (propuesta 8, alternativa a arreglarla):
  es quitar una función en pantallas estrechas, aunque hoy pueda desbordar.
- **QR o enlace a wallet** para donar y cualquier red de cobro adicional:
  toca el flujo de dinero y el riesgo de envío a red equivocada.
- **Ampliar la analítica** con bucket de ancho y eventos de intención
  (propuesta 13): sigue agregada y sin cookies/PII, pero cambia lo que se
  mide y el texto de privacidad debe seguir siendo exacto.
- **Probar en su teléfono real** la matriz de verificación: es el único paso
  que solo él puede hacer, y sin él las alturas de pantallazo de este
  informe quedan como estimación de código, no como hecho.
