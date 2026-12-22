# 10 — Sponsor slot: diseño de producto

Revisor de monetización 10/50 · 2026-12-22 · Solo diseño: sin código, sin
contactar a nadie, sin gastar.

## Veredicto en una línea

Vender **un único slot exclusivo "Founding Sponsor"** (home + 6 páginas
`/best/` + línea en el README), claramente etiquetado y **fuera** de todas
las listas ordenadas, a los 29 USDT/30 días que ya anuncia `/sponsor/`.
Los slots por categoría son fase 2, solo si hay demanda o tráfico que los
justifique. Con 52 pageviews y 0 donaciones (PIZARRA.md), esto no se vende
como publicidad por impresiones: se vende como patrocinio fundador de un
directorio verificado con audiencia de nicho. A 29 USDT, llegar a 100 son
**4 pagos** (116 USDT); no hay matemática honesta que lo acorte sin subir
precio o multiplicar compradores, y multiplicar compradores hoy es la
opción menos realista de las dos.

## Evidencia: el problema actual

- `/sponsor/` ya existe y anuncia "29 USDT for 30 days", pago USDT BEP-20,
  etiqueta de patrocinado y "paid placement never affects ranking"
  (`site/sponsor/index.html`, generado desde `scripts/gen_pages.py`).
- **Pero el producto no está definido en ninguna parte**: la página no dice
  dónde aparece el patrocinador, en qué páginas, con qué formato, tamaño,
  texto, enlace ni durante cuánto tiempo exacto. Revisado `site/app.js`,
  `site/styles.css` y `scripts/gen_pages.py`: no existe ningún slot
  implementado ni especificado; solo enlaces "Sponsor/Patrocinar" en el pie.
  Hoy un comprador pagaría 29 USDT sin saber qué recibe. Eso, y no el
  precio, es el primer bloqueo de venta.
- La promesa de integridad ya está escrita en dos sitios coherentes:
  `/sponsor/` y `/methodology/` ("Paid placement never affects ranking,
  inclusion, limits or verification"). El diseño de abajo convierte esa
  promesa en reglas operativas comprobables.
- Inventario real del sitio hoy: home (EN + ES), 6 páginas `/best/`,
  20 `/alternatives/`, 15 `/compare/`, 628 páginas `/services/`
  (628 servicios, 462 con free tier, 59 categorías en
  `data/services.json`), `/changes/`, `/badge/`, feed RSS y README de GitHub.
- Tráfico: 52 pageviews totales según PIZARRA (sin periodo especificado) y
  0 donaciones. Cualquier precio se defiende por escasez + nicho +
  patrocinio, no por CPM (ver matemática).

## El producto recomendado (v1)

**Founding Sponsor — 1 slot, exclusivo, 29 USDT / 30 días.**

Qué recibe el comprador, dicho explícitamente en `/sponsor/`:

1. Un bloque patrocinado en la home, entre la navegación y el título
   "Services" (debajo de los controles de búsqueda/filtros, encima de la
   rejilla de resultados, **fuera** de la rejilla).
2. El mismo bloque en las 6 páginas `/best/` (chatbots, image, music,
   video, writing, LLM APIs), entre el párrafo introductorio y la primera
   entrada de la lista.
3. Una línea de texto en el README de GitHub, bajo el bloque de soporte:
   "Founding sponsor: [Nombre] — [tagline]. Sponsored; ranking unchanged."
4. Mención permanente en un archivo público de patrocinadores en
   `/sponsor/` (nombre, periodo, slot) una vez terminado el mes. Esto es
   parte del valor "fundador": queda registrado aunque no renueve.
5. Informe al final del periodo: pageviews agregadas de las páginas con
   slot y clics salientes agregados, si el contador existe para entonces
   (ver "Medición"). Sin garantías de impresiones ni de clics, escrito así.

Qué **no** recibe, también explícito: posición en ninguna lista, inclusión
en el dataset, cambio de límites/estado free tier, verificación más rápida
o más suave, vista previa ni veto de cambios (incluido un recorte de su
propio free tier publicado durante el patrocinio), enlace dofollow,
datos de usuarios, ni exclusividad sobre su categoría en las listas
orgánicas (sus competidores siguen listados y ordenados igual).

Duración y reglas comerciales mínimas:

- 30 días naturales desde la publicación del bloque, no desde el pago.
  La publicación ocurre tras confirmar el pago on-chain y aprobar el texto.
- Renovación: el patrocinador actual tiene preferencia de renovación hasta
  7 días antes de vencer; después, el slot vuelve a estar disponible.
  Sin renovación automática ni cobro recurrente (no hay infraestructura
  para ello y el pago es manual en USDT).
- Reserva sin pago: máximo 48 h, una sola vez por comprador. Sin pago, se
  libera. Nada de bloquear el único slot con promesas.
- Prepago opcional (decisión de Alain, ver abajo): 79 USDT / 90 días
  (descuento frente a 3×29=87) o 99 USDT / 90 días "founding quarter"
  sin descuento pero con el archivo permanente destacado. El prepago
  reduce fricción de cobro manual, que es el coste real de este producto.
- Si FreeQuota retira el bloque antes de tiempo por causa propia:
  reembolso prorrateado o extensión equivalente, a elección del
  patrocinador. Si se retira porque el texto del patrocinador resultó
  falso y no lo corrige en 48 h: sin reembolso. Escrito antes de cobrar.

## Placement: qué superficies sí, cuáles no, y por qué

| Superficie | Cantidad | v1 | Razón |
|---|---|---|---|
| Home EN (`/`) | 1 | ✅ slot | Página principal, intención de búsqueda alta |
| Home ES (`/es/`) | 1 | ✅ mismo slot | Mismo producto, etiqueta "Patrocinado" |
| `/best/*` | 6 | ✅ mismo slot | Páginas de decisión ("best free X"); el contexto de categoría es el valor |
| README GitHub | 1 línea | ✅ incluida | Audiencia dev, coste cero, texto plano |
| `/sponsor/` | 1 | ✅ archivo | Transparencia, no es inventario de venta |
| `/services/*` | 628 | ❌ | Patrocinador en la página de un competidor = emboscada y apariencia de aval; en la suya propia = redundante. Además 628 páginas de cola larga apenas tienen tráfico individual |
| `/alternatives/*` | 20 | ❌ | Página de comparación contra un producto concreto; un patrocinador ahí contamina la comparación |
| `/compare/*` | 15 | ❌ | Ídem: el slot parecería parte del veredicto |
| `/changes/` | 1 | ❌ v1 | Página de recortes/cambios; mezclar patrocinio con malas noticias de terceros (o propias) crea conflicto directo |
| Feed RSS / `feed.xml` | 1 | ❌ | Sin control de render ni de etiqueta fiable en lectores; ensucia el canal de cambios |
| `/badge/` | 1 | ❌ | Página utilitaria para embebedores; audiencia mínima |
| Dataset `services.json` / CSV | — | ❌ nunca | El dataset MIT es el activo de confianza; ningún campo de patrocinio dentro de los datos que otros consumen |
| Popups, interstitials, banners flotantes, autoplay | — | ❌ nunca | Rompen la promesa de sitio limpio y la analítica sin cookies |

Regla de densidad: **máximo 1 bloque patrocinado por página**, sin
rotación entre varios anunciantes en v1. La rotación diluye el valor de
cada uno, exige infraestructura de reparto y conteo, y con el tráfico
actual nadie puede verificar que recibió su parte. La escasez de 1 es el
producto.

Estado vacío (sin patrocinador): bloque propio discreto en el mismo sitio,
con el mismo formato visual pero etiquetado como propio, p. ej.
"This founding sponsor slot is available — 29 USDT/30 days. Sponsored
placement never affects ranking. → /sponsor/". Nunca un patrocinador
ficticio ni logos de ejemplo que parezcan reales. El bloque vacío es el
principal canal de venta entrante y debe verse igual de bien que el lleno.

## Disclosure: etiqueta y formato

Formato fijo, texto primero, sin JS de terceros, sin píxeles de tracking,
sin cookies (coherente con la analítica agregada sin cookies que ya
declara el sitio):

```
┌──────────────────────────────────────────────────────────────┐
│ SPONSORED · Paid placement — ranking unchanged               │
│ [Nombre] — [tagline factual de una línea, máx. 90 caracteres]│
│ [enlace único al sitio del patrocinador]   Why this ad? →    │
└──────────────────────────────────────────────────────────────┘
```

Reglas de disclosure no negociables:

- La palabra **"Sponsored"** (EN) / **"Patrocinado"** (ES) va **antes** del
  nombre del patrocinador, visible sin hover, sin clic y sin scroll
  horizontal en móvil, con contraste y tamaño legibles (no letra gris
  diminuta). Nada de eufemismos: prohibidos "Partner", "Featured",
  "Recommended", "Editor's pick", "Top pick" para el slot pagado.
- Junto a la etiqueta, la frase corta "Paid placement — ranking
  unchanged" / "Espacio pagado — el orden no cambia", enlazada a
  `/sponsor/` o `/methodology/`. El lector debe entender en 2 segundos
  que pagaron por estar ahí y que eso no mueve la lista de debajo.
- El bloque es visualmente distinto de las tarjetas de servicio (borde o
  fondo propio) y **no** usa el formato de tarjeta de la rejilla: si
  parece un resultado más, la etiqueta no basta.
- Enlace saliente único con `rel="sponsored nofollow noopener"`. Se dice
  en `/sponsor/` antes de cobrar: no se vende link juice ni SEO. Esto
  filtra compradores que solo buscan enlaces, que son exactamente los que
  luego presionan por ranking.
- Especificaciones creativas cerradas: nombre ≤40 caracteres, tagline
  ≤90, un enlace, logo opcional estático (sin animación, sin GIF, sin
  vídeo), sin claims comparativos ("best", "#1", "fastest") y sin
  superlativos no verificables.
- Claims verificados como el resto del directorio: si la tagline dice
  "free", debe ser cierto según la página oficial del patrocinador, con
  las mismas reglas del dataset (trial ≠ free tier; si exige tarjeta o
  caduca, la tagline no puede decir "free forever"). Si el patrocinador
  está en el dataset, su tagline no puede contradecir su ficha. Fecha de
  verificación del claim registrada en el archivo de patrocinadores.
- Accesibilidad: el bloque es una región separada (`aside` con etiqueta
  accesible "Sponsored"), fuera de la lista ordenada en el DOM y en el
  orden de lectura; nunca un elemento más de la lista de resultados.

## Integridad del ranking: el cortafuegos

La promesa "paid placement never affects ranking" solo vale si es
comprobable. Reglas operativas:

1. **Separación física**: el slot vive fuera de la rejilla/lista ordenada
   en home y `/best/`. Nunca intercalado entre resultados, nunca como
   primera tarjeta, nunca afectado por búsqueda o filtros (si el usuario
   filtra, el slot no se disfraza de resultado; o permanece etiquetado o
   se oculta, pero no entra en el conjunto filtrado).
2. **Separación de datos**: el patrocinio no escribe nada en
   `data/services.json` ni en ningún campo que alimente orden, calidad
   (`quality_tier`), alternativas, comparación o "Mi Stack". Si algún día
   se implementa, vive en una configuración aparte del dataset.
3. **Misma verificación**: el servicio del patrocinador se verifica con la
   misma cadencia, las mismas fuentes oficiales y el mismo bot que los
   demás. Si su free tier se recorta durante el patrocinio, se publica el
   recorte igual y en el mismo plazo. Sin vista previa, sin retraso, sin
   veto: cláusula explícita antes del pago.
4. **Sin compra de inclusión ni de estado**: patrocinar no mete un servicio
   en el dataset, no lo marca como free tier si no lo es, no le quita el
   🚫 de "no free tier" y no mejora su `quality_tier`.
5. **Archivo público**: `/sponsor/` lista patrocinadores actuales y
   pasados con slot y fechas. Cualquiera puede cruzar fechas con el
   historial de cambios del dataset y comprobar que nada se movió.
6. **Conflictos de categoría**: un patrocinador puede aparecer en la
   página `/best/` de su propia categoría aunque orgánica­mente vaya
   décimo; para eso está la etiqueta. Lo que no puede es aparecer en la
   ficha, alternativas o comparativa de un competidor concreto (ya
   excluido en placement). Un solo patrocinador a la vez elimina el
   conflicto entre dos pagadores.
7. **Elegibilidad** (opciones para Alain, no filtro impuesto): (a) solo
   servicios ya listados en el dataset — máxima coherencia, el claim ya
   está verificado, pero reduce el mercado a los 628 listados; (b) también
   herramientas dev/IA relevantes no listadas, con el mismo estándar de
   verificación de claim — mercado mayor, más trabajo de revisión por
   venta. En ambos casos: nada de productos cuyo claim no se pueda
   verificar en página oficial. Recomendación: empezar con (a) por
   simplicidad y abrir a (b) solo si llega demanda real de fuera.

## Inventario y matemática hasta 100 USDT

### Por qué no es un CPM

Si las 52 pageviews registradas hubieran visto todas el slot (techo
irreal: incluye páginas sin slot), 29 USDT equivaldrían a un CPM de
557,69 USDT. Como compra de medios es indefendible, y decirlo así de
claro en `/sponsor/` ("founding sponsorship, not an ad buy; traffic is
small and growing, no impression guarantees") protege la confianza y
atrae al comprador correcto: el que quiere apoyar/estar presente en el
directorio de referencia de free tiers, no el que compra clics.

CPM implícito de 29 USDT según tráfico mensual de páginas con slot:

| Pageviews/mes con slot | 500 | 1.000 | 2.000 | 5.000 | 10.000 |
|---|---|---|---|---|---|
| CPM implícito (USDT) | 58,0 | 29,0 | 14,5 | 5,8 | 2,9 |

Lectura: a partir de ~2.000 pageviews/mes el precio actual ya es barato
como medio; ese es el umbral natural para revisar precio (ver abajo).

### Caminos a 100 USDT

Ventas necesarias según precio por periodo (sin comisiones de plataforma:
el pago es USDT directo BEP-20; el gas lo paga el emisor. Bruto ≈ neto,
salvo el coste de conversión posterior, que no consta):

| Precio/periodo | 19 | 29 (actual) | 39 | 49 | 79 (90 días) | 99 (90 días) |
|---|---|---|---|---|---|---|
| Pagos para ≥100 | 6 | **4** | 3 | 3 | 2 | 2 (99+1 pago más; 1 pago = 99) |
| Total al cruzar | 114 | **116** | 117 | 147 | 158 | 198 |

Escenarios de inventario (techo mensual si se vende todo; demanda real
hoy: desconocida, 0 ventas hasta ahora):

| Modelo | Inventario | Techo/mes | Para ≥100 en 1 mes | Coste operativo |
|---|---|---|---|---|
| **A. Exclusivo sitewide (recomendado v1)** | 1 slot | 29 | Imposible: 4 meses de renovación = 116 | 1 comprador, 1 texto, 1 informe |
| B. 6 slots de categoría `/best/` a 19 | 6 slots | 114 | Vender los 6 (5 = 95, no llega) | 6 compradores, 6 textos, 6 informes, 6 renovaciones |
| C. Home 29 + 6 categorías a 19 | 7 slots | 143 | Home + 4 categorías = 105 (5 compradores) | El mayor; y el comprador de home pierde las `/best/` |
| D. Exclusivo a 49 | 1 slot | 49 | 3 meses = 147 (2 meses = 98) | 1 comprador; precio sin validar con 52 pageviews |

Con ocupación parcial, el modelo B a 19 USDT rinde 57 USDT/mes con 3 de
6 slots vendidos: cruza 100 en el segundo mes **si** los 3 renuevan.
El modelo A cruza en el cuarto pago **si** el único patrocinador renueva
o se revende el slot cada mes. Ningún modelo cruza 100 en el primer mes
con un solo comprador salvo prepago de 99+ (que deja 99, no 100).

El coste que la tabla no muestra es el tiempo manual por venta: hilo en
GitHub, verificar transacción, revisar claim, publicar, informar,
renovar. Con pago manual en USDT y sin automatización, 6 ventas de 19
cuestan unas 6 veces ese tiempo por 114 USDT; 1 venta exclusiva que
renueva cuesta ese tiempo una vez por 116 USDT en 4 meses. A tráfico
actual, el inventario teórico no es el cuello de botella: lo es encontrar
compradores. Un comprador fundador es un objetivo; seis compradores de
categoría simultáneos, hoy, es fantasía. Por eso A primero y B/C solo
cuando exista una de estas dos señales: lista de espera del slot
exclusivo, o ≥2.000 pageviews/mes sostenidas en páginas con slot.

### Precio: mantener 29, con fecha de revisión

- Mantener 29 USDT/30 días como precio fundador. Ya está publicado;
  cambiarlo antes de la primera venta no aporta nada y abaratarlo
  (p. ej. 19) alarga el camino a 100 de 4 a 6 pagos.
- Definir el fin del precio fundador por hito, no por fecha: "founding
  price until the first 3 sponsors or 2.000 monthly pageviews on sponsor
  pages, whichever comes first; then repriced". Sin prometer precio
  congelado de por vida a nadie.
- Si el primer patrocinador prepaga 90 días, 79 USDT (descuento) deja el
  total en 79 y el siguiente pago cruza 100 (79+29=108); 99 USDT sin
  descuento deja 99. Elegir uno u otro es decisión de Alain; el descuento
  compra compromiso y reduce fricción de cobro, que hoy vale más que los
  8–20 USDT de diferencia.
- No vender nunca por clic ni por conversión (CPC/CPA) en v1: exige
  tracking fino, genera disputas de conteo y presiona para optimizar el
  slot contra la confianza del lector.

## Medición e informe al patrocinador

- Ya existe analítica agregada sin cookies ni PII (contadores por día,
  tipo y ruta en el Worker; `data/ANALYTICS.md`). El informe mensual puede
  salir de ahí: pageviews de `/`, `/es/` y las 6 `/best/`, y clics
  salientes del slot si se añade un tipo de evento agregado `sponsor_click`
  (conteo, sin IP ni user-agent, misma política actual).
- Informar los números tal cual, aunque sean pequeños. Un patrocinador
  fundador informado con honestidad renueva; uno que descubre inflación,
  no, y además lo cuenta.
- Nada de dashboard en tiempo real ni acceso a analítica cruda para el
  patrocinador en v1: un resumen al final del periodo basta y no crea
  superficie de soporte.

## Riesgos y qué no vender

- **Riesgo principal: que parezca ranking comprado.** Se mitiga con
  etiqueta previa, bloque fuera de la lista, formato distinto y archivo
  público. Si un día el slot entra en la rejilla "solo esta vez", el
  activo que se vende (confianza en la verificación) deja de existir.
- **Comprador equivocado**: quien busca dofollow, posición o que se oculte
  un recorte. La página `/sponsor/` debe decir los "no" tan claros como
  los "sí" para que ese comprador se autoexcluya antes de pagar.
- **Slot vacío permanente**: si nadie compra, el bloque propio de "slot
  disponible" no debe crecer ni volverse agresivo; un house ad discreto
  que nadie toma es información (precio o tráfico), no un fallo de diseño.
- **Soporte**: cada patrocinador es una relación manual (pago, texto,
  informe, renovación). Limitar a 1 en v1 también limita ese coste.
- **No vender**: posición, inclusión, estado free tier, silencio sobre
  recortes, datos de usuarios, retargeting, exclusividad de categoría en
  lo orgánico, ni presencia en fichas/comparativas de competidores.

## Impacto / esfuerzo

- Impacto si se vende: 29 USDT/mes recurrentes potenciales y, más
  importante, la primera prueba de que alguien paga por FreeQuota; el
  archivo de fundador convierte esa prueba en activo para la siguiente
  venta. Camino a 100: 4 pagos mensuales o prepago 90 días + 1 renovación.
- Esfuerzo de diseño: hecho en este documento. Esfuerzo de implementación
  futuro (fuera de esta tarea): reescribir `/sponsor/` con el producto
  definido, bloque estático en home/ES/6 `/best/`, línea en README,
  archivo de patrocinadores y, opcionalmente, evento agregado de clic.
  Es trabajo pequeño y estático; no requiere cuentas nuevas ni gasto.
- Esfuerzo comercial: el grande. Sin tráfico ni contactos (esta tarea no
  contacta a nadie), el slot se vende por descubrimiento entrante
  (house ad + enlace Sponsor) hasta que Alain decida otra cosa.

## Qué necesita el sí de Alain

1. Modelo A (1 slot exclusivo) frente a B/C (categorías) — recomendación:
   A ahora, B/C solo con lista de espera o ≥2.000 pageviews/mes.
2. Precio: mantener 29 USDT/30 días y si se ofrece prepago 90 días
   (79 con descuento o 99 sin él).
3. Incluir o no la línea en el README de GitHub dentro del paquete.
4. Elegibilidad: solo servicios del dataset (recomendado al inicio) o
   también herramientas relevantes no listadas con claim verificado.
5. Umbral de fin del precio fundador (propuesto: 3 patrocinadores o
   2.000 pageviews/mes en páginas con slot).
6. Cualquier implementación, publicación del nuevo texto de `/sponsor/` o
   contacto comercial: fuera de esta tarea, solo con su orden.

## Orden sugerido si Alain aprueba (sin ejecutar aquí)

1. Reescribir `/sponsor/` definiendo el producto completo (qué recibe,
   qué no, disclosure, cortafuegos, precio fundador con hito).
2. Publicar el bloque en estado vacío (house ad) en home, ES y 6 `/best/`
   con el formato y la etiqueta finales, para que el inventario se vea
   antes de venderse.
3. Añadir el archivo público de patrocinadores (vacío al principio) y la
   línea de README solo cuando exista el primer patrocinador.
4. Al primer pago confirmado: verificar claim, publicar bloque, registrar
   fechas en el archivo, y entregar informe al cerrar los 30 días.
