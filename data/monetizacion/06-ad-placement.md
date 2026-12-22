# 06 — Inventario de ubicaciones publicitarias (sin activar anuncios)

Fecha: 2026-12-22 · Alcance: solo inventario y especificación de huecos reservados,
CLS, móvil y etiquetado. No se activó ninguna red, no se editó código, no se gastó
ni se publicó nada.

## Veredicto

FreeQuota **no tiene hoy ningún hueco publicitario real**: tiene una clase CSS
huérfana. La preparación útil no es «dejar slots ocultos», sino decidir ahora
**dónde** iría como máximo un anuncio por plantilla, con **qué caja exacta** y con
**qué etiqueta**, para que el día de la activación el marcador ya nazca en el HTML
con su altura ocupada y el script de la red solo rellene ese hueco.

Con el tráfico registrado en `data/monetizacion/PIZARRA.md` (52 pageviews, 0
donaciones), esto es trabajo de preparación, no de ingresos cercanos: incluso a
2 huecos por página serían ~104 oportunidades de impresión antes de aplicar
visibilidad real, relleno de la red y bloqueadores. El valor inmediato de un
marcador visible sería otro: probar posiciones sin red (house ad de
donación/GitHub/RSS) y enseñar al posible sponsor dónde iría su marca. Si Alain
no quiere ver huecos todavía, la alternativa correcta es **no insertar nada** y
meter el marcador visible en el mismo despliegue que active la red — nunca un
slot `display:none` esperando.

## Evidencia del estado actual

- Única mención en todo `site/`: `site/styles.css:37`
  `.ad-slot{min-height:90px;display:none}` con el comentario «reserved: enable
  when ads go live». Ningún elemento HTML usa esa clase en home, fichas, hubs ni
  changes (verificado por búsqueda en `site/` y `scripts/`).
- `display:none` anula el `min-height`: la reserva actual es **0 px**. Al mostrar
  el anuncio, todo lo que esté debajo saltaría. Además 90 px solo encaja con un
  leaderboard de escritorio; no dice nada de ancho, etiqueta, márgenes ni móvil.
- No hay red cargada ni rastro de ella: sin `ads.txt`, sin página de privacidad y
  con una CSP estricta (`site/_headers`) que solo permite scripts propios y el
  beacon de Cloudflare; un script/iframe/img de una red publicitaria quedaría
  bloqueado tal cual. Activar anuncios exige tocar CSP, `ads.txt` y privacidad a
  la vez que el hueco, no por separado (ya señalado en `data/ataque-10.md`).
- Inventario de plantillas hoy (687 HTML): 628 fichas de servicio, 6 hubs
  `/best/` + 6 en `/es/best/`, 20 `/alternatives/<servicio>/` + índice, 15
  `/compare/<a-vs-b>/` + índice, home EN + home ES, 1 `/changes/`, y páginas
  cortas de confianza/utilidad (`/sponsor/`, `/about/`, `/methodology/`,
  `/data/`, `/badge/`, `confidence.html`, 404).
- Las páginas generadas salen de una sola plantilla `page()` en
  `scripts/gen_pages.py:79` (que no toca home, `app.js` ni `styles.css`), así que
  un marcador en fichas/hubs/alternatives/compare/changes se inserta en un sitio
  del generador por tipo de página, no en 628 archivos a mano.
- La home es distinta: rejilla dinámica. `site/app.js:7` fija tandas de 60
  tarjetas y `site/app.js:932` reescribe `#grid` entero en cada búsqueda, filtro
  y «Show more». Un anuncio dentro de `#grid` sería destruido y recreado en cada
  tecla: impresiones inválidas, recargas y saltos. Ver §Home.
- Ya existe una promesa pública de etiquetado que hay que extender a anuncios:
  `/sponsor/` dice que la colocación pagada va «clearly labelled as sponsored» y
  que nunca afecta al ranking. Cualquier slot debe cumplir lo mismo.
- Auditorías previas ya pedían esto (`data/AUDIT-MISSING.md` punto 23,
  `data/ataque-12.md` §44): huecos reales con altura reservada y etiqueta
  «Advertisement». Este informe concreta posiciones y cajas, y corrige una cosa:
  **nada de slot bajo el buscador ni entre el título y el primer resultado**.

## Inventario propuesto (máximos, no obligación de llenarlos)

Regla general: máximo **1 anuncio en páginas cortas y 2 en listas largas**,
separados por al menos 8 elementos de contenido, nunca dos seguidos, nunca
sticky/fijo, nunca pop-up, intersticial o anchor inferior.

| Plantilla | Págs. | Huecos máx. | Posición exacta | Formato escritorio / móvil |
|---|---:|---:|---|---|
| Ficha `/services/<slug>/` | 628 | 1 | Tras la tabla de datos y la línea de fuente, antes de «Alternatives to …» | Banner 728×90 / rectángulo 300×250 |
| Hub `/best/<hub>/` y `/es/best/<hub>/` | 12 | 2 | 1.º tras el 8.º servicio; 2.º tras el 28.º o justo antes de la sección «sin nivel gratuito», lo que llegue antes; el 2.º solo si la lista tiene ≥30 elementos | Banner 728×90 / rectángulo 300×250 |
| `/alternatives/<slug>/` | 20 | 1 | Tras la 6.ª de las 12 alternativas | Banner 728×90 / rectángulo 300×250 |
| `/compare/<a-vs-b>/` | 15 | 1 | Tras la tabla comparativa **y** tras los enlaces a cada ficha, antes del footer | Banner 728×90 / rectángulo 300×250 |
| `/changes/` | 1 | 2 | Tras el 12.º y el 36.º cambio (hoy hay 62) | Banner 728×90 / rectángulo 300×250 |
| Home `/` | 1 | 1 | In-feed tras la 9.ª tarjeta, solo con la condición de §Home; si no se cumple, 0 pagados y como mucho un house ad tras el bloque de apoyo | Rectángulo 300×250 / 300×250 |
| Home `/es/` | 1 | 1 | Tras la lista de hubs, antes del footer | Banner 728×90 / rectángulo 300×250 |
| `/sponsor/`, `/about/`, `/methodology/`, `/data/`, `/badge/`, índices de alternatives/compare, `confidence.html`, 404 | 9 | 0 | Páginas de confianza, transacción o demasiado cortas: un anuncio ahí cuesta más credibilidad de la que paga | — |

Total teórico: hasta ~691 instancias de hueco repartidas por el sitio, de las
que 628 son fichas. Es inventario potencial, no impresiones: sin datos de
tráfico por plantilla no se puede afirmar qué página vería más anuncios, y con
52 pageviews la inmensa mayoría de huecos no se vería nunca. Por eso el orden de
prueba recomendado es ficha → hub → changes, y la home al final.

Posiciones **prohibidas** en todas las plantillas:

- Sobre el buscador, entre el H1 y el primer resultado, o entre el título de una
  ficha y su tabla: es donde el usuario decide y donde un clic accidental parece
  un resultado más.
- Dentro o pegado al bloque de donación `#support` de la home
  (`site/index.html:66`) ni junto a «Copy address» / «Visit <servicio>»: mezcla
  dinero de donantes con publicidad y dispara clics por error.
- Fijo abajo (anchor): colisiona con la bandeja de comparación fija
  (`site/styles.css:121`, `bottom:16px`, z-index 30) y con el buscador sticky
  (`#q`, `site/styles.css:43`). En móvil, además, tapa contenido en pantallas
  cortas.
- Disfrazado de tarjeta de servicio: nada de in-feed que copie el aspecto de
  `.card` con estrella, «Compare» o badges. Si parece un servicio más del
  ranking, rompe la promesa de `/sponsor/` aunque lleve etiqueta pequeña.

## La caja reservada: especificación anti-CLS

El error a no repetir es reservar solo `min-height`. La caja debe nacer en el
HTML estático (o en el primer pintado de la home) con su tamaño final ya
ocupado, antes de que cargue ningún script de red:

- **Altura total fija por breakpoint, etiqueta incluida.** Banner: 106 px en
  escritorio (16 px de etiqueta + 90 px de creatividad) y 266 px en móvil
  (16 + 250). Rectángulo in-feed: 266 px en ambos. El cambio de altura entre
  breakpoints lo decide el CSS en el primer pintado, no la red al responder: así
  no hay salto. Si la red elegida no puede servir 728×90 en escritorio y
  300×250 en móvil en la misma unidad, se elige un solo formato por hueco y se
  reserva ese, no «lo que venga».
- **Ancho acotado y centrado**: `width:100%` con máximo 728 px (banner) o 300 px
  (rectángulo), márgenes verticales fijos (24 px) fuera de la caja. Ojo en
  móvil: `.wrap` deja 16 px por lado (`site/styles.css:4`), así que en una
  pantalla de 360 px el contenido mide 328 px y en una de 320 px, 288 px: un
  320×50 o un 300×250 rígido desbordaría o quedaría recortado por el borde. La
  creatividad debe escalar a `max-width:100%` **dentro** de la altura reservada,
  centrada sobre fondo neutro, sin que escalar cambie la altura de la caja.
- **Sin expansión ni colapso posteriores.** Si la red no rellena, tarda o el
  usuario bloquea el script, el hueco se queda con el house ad de relleno
  (donación, estrella en GitHub, RSS) a la misma altura. Colapsar el hueco al
  vencer un timeout mueve todo lo de abajo justo cuando el usuario está leyendo
  ahí: es el CLS que se quiere evitar. Lo mismo con formatos «nativos» de altura
  variable: altura máxima fijada y texto truncado, o no se usan.
- **Fondo y borde propios** con los tokens de color existentes, correctos en
  modo oscuro (`prefers-color-scheme` ya definido en `styles.css`), para que el
  hueco vacío no parezca un error de carga ni un bloque de contenido más.
- **Carga diferida solo bajo el fold**: el marcador va en el HTML desde el
  principio (eso es lo que reserva), pero el script de la red puede esperar a
  que el hueco se acerque al viewport. Diferir el marcador, no: insertarlo tarde
  es exactamente el salto. Sin refresco automático de anuncios al principio:
  cada refresco es una oportunidad de salto y de clic accidental.
- **Separación de controles**: al menos 24 px entre el hueco y cualquier botón,
  tarjeta, estrella, checkbox de comparar o «Show more». En móvil la rejilla es
  de 1 columna bajo 640 px (`site/styles.css:38`), así que el hueco in-feed
  queda entre tarjetas a todo ancho: la separación vertical es la única defensa
  contra el toque accidental al hacer scroll.

Objetivo de aceptación: contribución del hueco al CLS = 0 en las pruebas de
§Verificación, y CLS total de la página ≤0,1 con el anuncio cargando tarde, sin
relleno y con el script bloqueado.

## Home: el caso especial

La rejilla se reescribe entera en cada render (`site/app.js:932`), también al
teclear en el buscador (con debounce), cambiar filtros, ver como tabla y pulsar
«Show more» (tandas de 60, `site/app.js:7`). Por tanto:

- Un slot in-feed solo es viable si el render **preserva el nodo** del anuncio
  fuera del `innerHTML` de `#grid` (por ejemplo, rejilla partida en dos
  contenedores con el hueco estático entre ambos) y no lo recarga al filtrar. Si
  al filtrar quedan menos de 9 resultados, el hueco no debe quedar flotando
  sobre el estado vacío ni sobre el mensaje de rescate: se oculta con su caja
  solo cuando el contenido que lo rodeaba desaparece por acción del usuario, no
  por respuesta de la red.
- En vista de tabla (`#tablewrap`, `site/index.html:60`) no va anuncio entre
  filas: o se omite o va tras la tabla, nunca dentro.
- Si preservar el nodo complica el render, la decisión barata es **home sin
  anuncio pagado** al principio: es 1 página de 687 y la que más daño hace si el
  buscador se siente sucio. Un house ad estático tras `#support` prueba el hueco
  sin tocar `app.js`.

## Etiquetado y confianza

- Etiqueta visible **encima** de la creatividad, dentro de la caja reservada:
  «Advertisement» en páginas EN y «Publicidad» en páginas ES. Para sponsor
  directo, «Sponsored» / «Patrocinado», que es lo que `/sponsor/` ya promete.
  Nada de «Recommended», «Featured» o «Partner» para contenido pagado: en un
  directorio que ordena por calidad, esas palabras se leen como veredicto.
- El house ad propio no se etiqueta como publicidad: «Support FreeQuota» /
  «Apoya FreeQuota». Etiquetar como anuncio lo propio entrena al usuario a
  ignorar la etiqueta cuando llegue el anuncio de verdad.
- Semántica: contenedor `aside` con `aria-label` equivalente a la etiqueta
  visible, la etiqueta como texto (no como encabezado, para no ensuciar el
  índice del lector de pantalla), iframe con `title` descriptivo si la red lo
  permite, y orden de foco natural tras el contenido que precede al hueco.
  Etiqueta de 11–12 px mínimo, con contraste suficiente en claro y oscuro: si
  hay que entrecerrar los ojos para verla, no es etiquetado, es decoración.
- Enlaces pagados directos (sponsor) con `rel="sponsored nofollow noopener"`.
  Y la regla editorial ya publicada se mantiene literal: el hueco nunca compra
  posición, inclusión ni veredicto; un anuncio de un servicio listado no puede
  aparecer pegado a su propia ficha sin la etiqueta, ni dentro de su tabla.
- Nombre interno estable por hueco para poder medir y vender sin ambigüedad:
  `fq-<plantilla>-<posición>` (p. ej. `fq-service-after-table`,
  `fq-hub-1`, `fq-changes-2`). Sin ese nombre, «el anuncio de la ficha» no se
  puede ni vender ni apagar selectivamente.

## Bloqueos que no son de ubicación pero deciden si el hueco sirve

Solo se nombran; los resuelven los frentes de red/privacidad, no este:

1. CSP (`site/_headers`): habrá que añadir los dominios exactos de la red a
   `script-src`, `frame-src`, `img-src` y `connect-src`. Nada de comodines
   amplios «por si acaso»: la CSP actual es un activo de confianza del sitio.
2. `ads.txt` real en la raíz al activar (hoy no existe) y página de privacidad
   que diga qué recoge la red, porque la home promete hoy «no cookies, no
   personal data» (`site/index.html:105`) y eso dejará de ser verdad con la
   mayoría de redes. Esa frase hay que cambiarla en el mismo despliegue.
3. Consentimiento/cookies según la red y la audiencia: decidirlo con la red
   elegida, no antes.

## Plan por fases (todo requiere sí de Alain antes de tocar código)

1. **Decidir** (este informe): densidad máxima, formatos, páginas excluidas y si
   se quieren house ads visibles ya o ningún hueco hasta activar.
   Esfuerzo: nulo. Impacto: desbloquea todo lo demás sin coste.
2. **House ads en 3 plantillas** (ficha, hub, changes): marcador con caja exacta
   y etiqueta de apoyo, sin red ni script externo. Prueba CLS, móvil y aspecto
   real, y el hueco empieza a trabajar para donaciones/sponsor. Esfuerzo: bajo
   (un punto en el generador por plantilla + CSS). Impacto: medio-bajo en
   ingresos, alto en preparación: es la única forma de saber si la posición
   molesta antes de que haya un anunciante.
3. **Activación con red en 1 solo hueco** (ficha, el de mayor inventario):
   CSP + `ads.txt` + privacidad + etiqueta «Advertisement» en el mismo
   despliegue, midiendo relleno y CLS real antes de extender a hubs/home.
   Esfuerzo: medio. Impacto: depende entero del tráfico; con 52 pageviews
   seguirá siendo testimonial hasta que el tráfico crezca.

## Verificación propuesta antes de dar un hueco por bueno

- Capturas a 320, 360, 390, 768 y 1280 px, claro y oscuro, con el hueco vacío,
  con house ad y con una creatividad de prueba del tamaño máximo.
- Carga simulada tardía (script que rellena a los 3 s), sin relleno y bloqueado:
  nada de lo que esté bajo el hueco se mueve en ninguno de los tres casos.
- Home: teclear en el buscador, filtrar a 0 resultados, vista tabla, «Show
  more» y bandeja de comparación abierta, sin que el hueco se recargue, flote o
  tape controles.
- Teclado y lector de pantalla: la etiqueta se anuncia, el foco no entra en un
  hueco vacío y no hay trampas de foco en el iframe.
- Lighthouse local (sin gasto) en ficha y hub: CLS total ≤0,1 y sin regresión
  de LCP por el marcador.

## Qué necesita el sí de Alain

1. ¿House ads visibles ya (fase 2) o ningún hueco visible hasta que haya red?
2. Densidad: ¿vale el máximo propuesto (1 en cortas, 2 en listas largas) o
   prefiere 1 por página en todas al principio?
3. ¿Home con anuncio in-feed si el render puede preservar el nodo, o home limpia
   de publicidad pagada pase lo que pase?
4. Formato móvil: rectángulo 300×250 (más visible, más intrusivo entre tarjetas)
   frente a banner bajo 320×50 escalado (menos intrusivo, probablemente menos
   ingreso por impresión). Sin red elegida no hay dato de ingreso que lo decida;
   es una decisión de experiencia.
