# 15 — RSS / cambios: retención y monetización

Revisor 15/50 · 2026-12-22 · Solo informe: sin código, sin gasto, sin Gemini,
sin publicar ni contactar a nadie.
Estado de partida (`data/monetizacion/PIZARRA.md`): 628 servicios / 462 gratis,
52 pageviews, 0 donaciones, bot 627/628.
Alcance: el feed RSS y la página de cambios como **motor de retorno** (no el
newsletter por email, que es el informe 31, ni Mi Stack, que es el 32; aquí se
tocan solo donde el feed los alimenta).

## Veredicto en una línea

FreeQuota ya tiene lo que casi ningún directorio tiene — **un radar de cambios
confirmados con fuente oficial (62 cambios) y RSS publicado** — pero hoy el
feed es un volcado interno sin clasificar: mezcla cierres con correcciones de
redacción, pierde items por GUID duplicado, publica un item con fecha futura y
más de la mitad de los cambios no llegan al aviso de Mi Stack por falta de
`service_id`. El dinero no está en vender el RSS (con 52 pageviews vale 0 como
inventario); está en que **cada recorte confirmado es una visita de retorno con
intención de buscar alternativa**, y esa visita es la que se monetiza con
sponsor/donación/ads en la landing. Primero arreglar las fugas del bucle,
después un feed «solo cortes» como producto de suscripción, y medir antes de
prometer audiencia a nadie.

## 1. Evidencia: qué existe hoy

| Pieza | Estado | Fuente |
|---|---|---|
| RSS | `site/feed.xml`: 62 items, 29 KB, autodiscovery `<link rel=alternate>` en home, `/es/`, `/changes/` y páginas generadas (1.367 HTML lo referencian) | `site/feed.xml`, `site/index.html:8`, `scripts/gen_pages.py:136` |
| Página de cambios | `/changes/`: los 62 en orden descendente, enlace a ficha y a fuente, «Subscribe via RSS» arriba; en el sitemap con `lastmod` | `site/changes/index.html`, `gen_pages.py:767-816` |
| Home | Sección «Recent changes» (10) + nav «Recent cuts» + aviso de cambios desde la última visita cruzado con Mi Stack | `site/index.html:48-52`, `site/app.js:1208-1227,729-741` |
| Datos | `data/changes.json`: 62 entradas; 43 en 2026-12 (ráfaga de verificación 17–19 dic), el resto histórico jul–nov | conteo propio 2026-12-22 |
| Generador | Ordena, mapea nombre→ficha (56/62 resuelven; 6 sin ficha: Youper, Stability AI, Remove.bg, Lemon Squeezy, CockroachDB, Strapi Cloud) y excluye flags sin confirmar | `gen_pages.py:28-30,767-858` |

Lo bueno, y es mucho: solo entran cambios **confirmados contra la página
oficial**, cada item enlaza la ficha y cita la fuente. Esa es exactamente la
confianza que un sponsor paga y que un lector dev no perdona si se rompe. Todo
lo propuesto abajo protege eso: nada de flags del bot sin confirmar en el feed,
nada de rellenar semanas vacías con ruido.

## 2. Fugas del bucle (defectos medidos, en orden de daño)

1. **Mi Stack no ve el 53 % de los cambios.** Solo 29/62 entradas traen
   `service_id`; el aviso «changed since your last visit» filtra por ese campo
   (`app.js:731`), así que 33 cambios —incluidos los dos más recientes
   (Chroma Cloud 22 dic, Inception 28 dic) y 8 de los 17 del 19 dic— nunca
   disparan la insignia de retorno. El generador sí resuelve 56/62 por nombre
   con alias (`gen_pages.py:770-783`); el front no usa ese mapeo. Es la fuga
   más cara: rompe la promesa central de retención («te avisamos si tu stack
   cambia») en silencio.
2. **La home enseña cambios que no son los últimos.** «Recent changes» hace
   `ch.slice(0,10)` sobre el JSON tal cual (`app.js:1222`), y el JSON no está
   ordenado: empieza en 2026-12-19. Los dos cambios más nuevos (22 y 28 dic)
   no aparecen en la home. El generador ordena para `/changes/` y el RSS; la
   home, no.
3. **GUID duplicado = item perdido en lectores.** El GUID es solo
   `fecha-servicio` (`gen_pages.py:837`). Hay 2 colisiones reales:
   `2026-12-19-hostinger-ai-builder` y `2026-12-17-cerebras-inference` (dos
   cambios distintos el mismo día). Los lectores deduplican por GUID: uno de
   cada par no se muestra nunca, y cualquier puente RSS→email (informe 31)
   heredaría la pérdida.
4. **Item con fecha futura.** El primer item del feed es 2026-12-28 (cierre
   anunciado de Inception Mercury) y `lastBuildDate` también es 2026-12-28,
   siendo hoy 22. Muchos lectores retienen u ocultan items futuros: el aviso
   más urgente (un cierre con deadline) es el que peor se entrega. El sitemap
   ya resuelve esto capando a hoy (`gen_pages.py:1008`); el feed no. La fecha
   de **publicación** y la fecha **efectiva** del cambio son dos datos
   distintos y hoy comparten campo.
5. **Lenguaje interno publicado.** 15–18 de 62 resúmenes hablan como notas de
   trabajo, no como aviso al lector: «Update paid_from only; consider updating
   notes price history when applying» (Kittl), «Entry named cheapest plan…»,
   «not in fetched FAQ», «excerpt». En un lector RSS eso se lee como descuido
   y devalúa justo el activo (verificación seria) que se vende. Además 20/62
   títulos superan 120 caracteres (8 superan 180): el resumen entero va en el
   `<title>` (`gen_pages.py:840`), ilegible en listas de lector.
6. **Sin severidad ni categoría en el item.** No hay campo de tipo
   (corte/cierre/subida/corrección) ni `<category>`. Resultado: quien se
   suscribe recibe correcciones de `paid_from` con el mismo peso que «Groq:
   1.000 → 100 req/día» o un cierre. Con ráfagas de 17 items en un día
   (19 dic), el suscriptor aprende a ignorar el feed o se da de baja. Y sin
   categoría no se pueden ofrecer feeds por hub aunque `services.json` sí la
   tiene por servicio.
7. **Descubrimiento pasivo.** El autodiscovery existe (bien), pero el único
   CTA visible es un enlace de texto «RSS» en `/changes/` y el footer. No hay
   invitación en los momentos de intención: al guardar en Mi Stack, en la
   ficha de un servicio que acaba de recortar, ni botón de copiar la URL del
   feed (en móvil, suscribirse sin copiar URL es fricción pura). El README de
   GitHub tampoco enlaza el feed ni `/changes/` (grep: 0), pese a ser hoy la
   superficie con más audiencia potencial.
8. **Sin anclas por cambio.** `/changes/` no tiene `id` por entrada: no se
   puede enlazar ni compartir «el recorte de Groq» concreto, ni Google puede
   posicionar un cambio individual. Cada corte es contenido compartible
   desperdiciado (los cierres y recortes son lo que la gente pega en chats).
9. **Cero medición del canal.** No hay parámetros en los enlaces del feed
   (llegan como tráfico directo indistinguible) ni conteo de fetches del
   `feed.xml`. Hoy es imposible decirle a un sponsor cuántos suscriptores hay
   o cuántas visitas trae el feed: sin ese número, el canal no se puede
   vender ni como extra.

## 3. El producto: tres feeds, un solo dataset

Todo se genera desde `changes.json` clasificado; coste marginal cero, sin
backend ni cuentas. La clasificación es el trabajo real (ver §5).

| Feed | Contenido | Para quién | Cadencia real |
|---|---|---|---|
| **`/feed.xml` (todo)** | Los 62 y futuros, como hoy pero arreglado | Quien quiere el detalle completo | Continua, ráfagas |
| **`/feed-cuts.xml` (solo cortes)** | Severidad alta: recorte de límite, fin de free tier, cierre/deadline, tarjeta pasa a obligatoria, crédito que expira antes | **El producto de suscripción**: «te avisamos solo cuando algo que usas empeora» | Rara = valiosa; cada item se lee |
| **Por categoría** (solo hubs con volumen: hoy llm-api concentra 14/62 cambios resueltos; el resto ≤6) | Cambios de una categoría | Devs de un nicho | Solo si hay demanda medida; no generar 30 feeds vacíos |

Reglas que protegen la confianza:

- **Titular de lector, no nota interna**: campo `headline` corto
  («Groq cuts free chat models to 100 requests/day») separado del `summary`
  con detalle y del apunte interno, que deja de publicarse.
- **`published_at` ≠ `effective_at`**: el cierre de Inception se publica hoy
  con deadline 28 dic en el texto; `pubDate` nunca futuro.
- **GUID estable y único por cambio** (id propio en el dato, no derivado de
  fecha+nombre): si un titular se corrige, el item no reaparece como nuevo.
- **Correcciones agrupadas o fuera del feed de cortes**: las correcciones de
  dato propio (nuestro error, no un cambio del servicio) son transparencia en
  `/changes/`, pero no merecen interrumpir a un suscriptor. Distinguir
  «el servicio cambió» de «nosotros corregimos» es también honestidad de
  marca: hoy se mezclan y parece que hay más cambios de los que hay.
- **Tope de items** (p. ej. últimos 100) para que el feed no crezca sin
  límite; el histórico completo vive en `/changes/` y en el dataset.

Extensiones baratas, en orden: **JSON Feed** gemelo (`feed.json`) para devs y
bots que ya consumen `changes.json` — es el mismo generador y refuerza el
posicionamiento «dataset vivo» del informe 18 (API/MCP); **feed por servicio**
solo bajo demanda medida (generar 628 feeds estáticos es trivial, pero
descubrirlos y mantenerlos no; primero el de cortes).

## 4. `/changes/` como landing que monetiza el retorno

El feed trae la visita; la página la convierte. Hoy es una lista plana sin
ningún bloque de monetización salvo el footer (Sponsor/RSS/GitHub). Propuesta,
sin tocar el orden ni el contenido editorial:

1. **Bloque de suscripción arriba**: los dos feeds (cortes / todo) con botón
   «copiar URL» y una línea de promesa contable («62 cambios confirmados desde
   jul 2026 · solo verificados contra la página oficial»). Nada de popup.
2. **Filtros por tipo y categoría + ancla compartible por cambio**
   (`/changes/#groq-2026-12-14`): convierte cada corte en enlace pegable y en
   resultado indexable; el título de la página ya apunta a «Free tier changes
   2026», consulta con intención real.
3. **«Qué hacer» en los cortes**: bajo un cierre/recorte, enlace a la ficha y
   a alternativas del mismo hub («free alternatives still standing»). Es el
   momento de máxima intención de cambio de herramienta: ahí, y solo ahí, un
   enlace de afiliado etiquetado (si el programa paga en cripto/tarjeta sin
   KYC, verificado antes) o el sponsor del hub tienen sentido sin contaminar
   el dato. Nunca dentro de la lista como si fuera un cambio más.
4. **Bloque de apoyo tras la primera pantalla** (no interrumpiendo): el lector
   de `/changes/` es quien más valor percibe del radar; la petición de
   donación contextual («este aviso es por lo que existe FreeQuota») convierte
   mejor aquí que en la home. Mismo criterio que el informe 32 para Mi Stack.
5. **Sección «deadlines próximos»** separada de la cronología: cierres
   anunciados con fecha efectiva futura (Inception 28 dic, Mem 2027-01-15).
   Es contenido único, actualizable y muy compartible; hoy esos items se
   pierden entre correcciones.
6. **Historial en la ficha de cada servicio**: «Changes tracked: …» con sus
   entradas enlazadas a la ancla. Retiene en la página SEO de entrada y prueba
   en sitio que el dato se vigila (argumento sponsor y donación).

## 5. El trabajo real: clasificar 62 entradas y no volver a ensuciar

Esquema mínimo a añadir a `changes.json` al confirmar cada cambio (y
retroclasificar los 62 una vez):

- `id` estable · `service_id` **obligatorio o null explícito** (los 6 sin
  ficha llevan slug propio) · `kind`: `cut|shutdown|card|increase|new|correction`
  · `published_at` / `effective_at` · `headline` de lector · `summary`.

Sin ese campo, cualquier automatización (feed de cortes, digest del 31, aviso
de stack del 32) vuelve al volcado sin filtrar. Con él, los tres informes se
alimentan del mismo dato. La retroclasificación de 62 entradas es trabajo de
una sentada de agente con revisión de Alain en los dudosos; el coste recurrente
es clasificar al confirmar, segundos por cambio, dentro del flujo que ya
existe. La validación (`scripts/validate.py`) debería rechazar entradas sin
`kind`/`service_id`/headline con lenguaje interno («entry», «paid_from»,
«excerpt») para que la fuga no se repita.

## 6. Monetización: qué vale esto y cuándo

Honestidad primero: **hoy el RSS vale 0 como inventario vendible** (52
pageviews, suscriptores desconocidos y probablemente ~0). Su valor es de
retención compuesta, y se monetiza indirectamente:

```
visitas de retorno/mes = suscriptores × items relevantes/mes × CTR a la ficha
```

Ejemplo ilustrativo (hipótesis, no previsión): 200 suscriptores al feed de
cortes × 4 cortes/mes × 25 % de clic = 200 visitas/mes de alta intención —
cuatro veces el tráfico actual total, sin gastar en adquisición. Esas visitas
son inventario para el sponsor existente (29 USDT/30 días), superficie de
donación en el momento de valor y, cuando haya ads, pageviews recurrentes.

Vías concretas, por orden de encaje con las reglas de Alain:

1. **Extra founding del sponsor actual**: «mención etiquetada en `/changes/` +
   enlace en el archivo de cambios» dentro de los 29 USDT, sin inventar
   audiencia: se vende presencia donde aterriza quien busca alternativas.
   Precio separado solo con suscriptores y clics medidos (mismo umbral que el
   digest del informe 31: ~500–1.000).
2. **Donación contextual en `/changes/` y en el aviso de stack** (§4.4): USDT
   BEP-20, sin plataforma ni KYC, ya existe la infraestructura.
3. **Afiliados solo en «qué hacer» tras un corte**, etiquetados, y solo
   programas que paguen en cripto/tarjeta regalo sin KYC documento/selfie,
   verificando la mecánica antes de enlazar. Un afiliado mal elegido aquí
   quema la confianza que es el producto.
4. **No**: anuncios dentro de los items RSS (los lectores los bloquean o los
   muestran mal, y un item patrocinado disfrazado de cambio sería el fin de
   la credibilidad), feed de pago / alertas premium (sin base gratuita no
   convierte; cobrar en USDT manual no escala — revisitar si el feed de
   cortes demuestra demanda), vender «suscriptores» sin medirlos.

Medición mínima antes de cobrar nada por este canal: fetches de `feed.xml` y
`feed-cuts.xml` (Cloudflare lo da sin código nuevo; ojo: un agregador = muchos
lectores tras un fetch, es suelo no techo), clics desde el feed vía parámetro
propio en los enlaces de item (`?ref=rss` / `?ref=rss-cuts`, sin PII), y
visitas a `/changes/` con su conversión a suscripción (copias de URL si se
instrumenta como en el informe 32). Con esos tres números el canal pasa de fe
a argumento de venta.

## 7. Secuencia propuesta (impacto/esfuerzo, sin gastar)

| # | Paso | Impacto | Esfuerzo | Necesita sí de Alain |
|---|---|---|---|---|
| 1 | Arreglar fugas P0: `service_id` en las 33 entradas (o mapeo en front), ordenar la home, GUID único, `pubDate` nunca futuro | Alto: el bucle de retorno funciona entero | Bajo (datos + generador) | Sí: código/datos |
| 2 | Clasificar los 62 (`kind`, headline de lector) + validación que rechace lenguaje interno | Alto: desbloquea todo lo demás | Medio, una vez | Sí: criterio editorial en dudosos |
| 3 | `/feed-cuts.xml` + bloque de suscripción con copiar-URL en `/changes/`, home y tras guardar en Mi Stack | Alto: producto suscribible real | Bajo (generador) | Sí: código y texto de promesa |
| 4 | Anclas por cambio + filtros tipo/categoría + «deadlines próximos» en `/changes/` | Medio-alto: compartible e indexable | Bajo-medio | Sí: código |
| 5 | Enlaces `?ref=rss*` + revisar fetches de feed en Cloudflare mensualmente | Medio: habilita vender el canal | Bajo | Sí: código mínimo |
| 6 | Historial de cambios en fichas + «qué hacer»/alternativas tras cortes | Medio: retención en puerta SEO | Medio | Sí: código; afiliados aparte |
| 7 | Enlazar feed y `/changes/` desde el README de GitHub | Medio: audiencia que ya existe | Bajo (texto) | Sí: publicar texto |
| 8 | Extra founding en sponsor 29 USDT (presencia en `/changes/`) | Medio: entregable vendible sin humo | Bajo (texto) | Sí: texto/precio |
| 9 | JSON Feed gemelo; feeds por categoría solo con demanda medida | Bajo-medio | Bajo | Sí: código |

Qué **no** hacer: publicar flags sin confirmar para «dar vida» al feed,
prometer cadencia diaria de cambios (la cadencia real es a ráfagas: 43 en
diciembre por verificación inicial, no por ritmo del mercado), items
patrocinados dentro del feed, ni crear cuentas en agregadores/directorios de
RSS con identidad inventada. Si se lista el feed en algún directorio, con la
identidad pública ya decidida (zorvanx) y su sí previo.

## 8. Riesgos y límites

- **La ráfaga inicial no es el ritmo**: 39 cambios confirmados en la semana
  del digest interno (`data/alert-digest.md`) reflejan puesta al día del
  dataset, no 39 cortes semanales del mercado. Vender el feed de cortes como
  «alertas frecuentes» sería humo; su promesa correcta es «raro y relevante».
  Si un mes no hay cortes, el feed calla: eso es la feature.
- **Dependencia del triage**: el feed solo es tan bueno como la confirmación
  humana de flags (117 pendientes según la pizarra). Un corte real atascado en
  la cola es un aviso que llega tarde; la severidad debería priorizar también
  la cola de revisión, no solo la publicación.
- **Medición RSS imperfecta**: fetches ≠ suscriptores (agregadores, caché de
  lectores). Se reporta como suelo con esa salvedad, nunca como audiencia
  exacta ante un sponsor.
- Este informe no verificó lectores RSS concretos ni directorios: no hace
  falta para los pasos 1–5, que son internos. Cualquier alta externa queda
  para cuando Alain lo pida.
