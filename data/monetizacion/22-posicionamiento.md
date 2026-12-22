# 22 — Posicionamiento de FreeQuota frente a competidores

Fecha: 2026-12-22. Alcance: posicionamiento, diferenciadores y mensajes
vendibles. Sin código, sin gasto, sin publicar ni contactar a nadie.
Complementa el informe 39 (teardown de *monetización* de directorios); este
informe trata de *qué es* FreeQuota frente a cada tipo de competidor y qué
puede afirmar sin mentir.

Estado de partida (pizarra + repo): 628 servicios, 462 con free tier real,
166 sin free tier, 59 categorías, 52 pageviews, 0 donaciones, bot con
cobertura 627/628 y 117 cambios pendientes de revisión humana
(`data/bot-status.json`, 2026-12-22).

## Veredicto en una frase

FreeQuota **no** es «otro directorio de herramientas IA» ni «la lista más
grande de cosas gratis»: es **el radar de cuotas** — el censo verificado de
qué es gratis de verdad, con qué límites, si pide tarjeta, cuándo vence y
qué cambió — incluidos los servicios que **no** tienen free tier. Esa última
parte (la evidencia negativa) es el diferenciador más defendible hoy, porque
casi ningún competidor la tiene: los demás venden descubrimiento; FreeQuota
vende *no llevarse una sorpresa*.

Posicionamiento recomendado (interno, una frase):

> Para quien construye con IA y servicios dev sin presupuesto, FreeQuota es
> el registro verificado de cuotas gratuitas — límites reales, tarjeta,
> vencimiento y cambios, contra la página oficial — a diferencia de los
> directorios de herramientas (que listan todo lo que existe) y de las listas
> estáticas (que se pudren en silencio), porque vigila las fuentes a diario
> y documenta también lo que ya no es gratis.

## El mapa competitivo real (4 frentes, no uno)

### 1. Directorios gigantes de herramientas IA — TAAFT, Toolify, Futurepedia

There's An AI For That declara 50.000+ herramientas buscables por tarea,
Toolify 30.000+ en 459 categorías y Futurepedia unos 2.480–5.000 curados
(cifras autodeclaradas, diciembre 2026; las fuentes difieren entre sí porque
cada uno cuenta distinto). Su trabajo es *descubrimiento*: «existe una IA
para X». El precio, la tarjeta y el vencimiento son metadatos secundarios,
y el modelo de negocio (listing de pago: TAAFT 49 USD, Toolify 99 USD,
informe 39) empuja a listar más, no a verificar mejor.

**FreeQuota no compite ahí y no debe fingir que sí.** Con 628 fichas pierde
cualquier guerra de tamaño. Su ángulo es el contrario: *pocas fichas, cada
una con la cuota exacta y su fuente*. El usuario de TAAFT pregunta «¿qué
herramienta hay?»; el de FreeQuota pregunta «¿esto es gratis de verdad, cuánto
me deja hacer y hasta cuándo?». Son momentos distintos del mismo viaje, y el
segundo es donde se decide el registro (y donde duele la factura sorpresa).

### 2. Listas estáticas de free tiers dev — free-for.dev y awesome-lists

free-for.dev es la referencia histórica: lista SaaS/PaaS/IaaS con free tier
para perfiles de infraestructura/DevOps, mantenida por PRs de la comunidad,
con la regla de que el free tier debe durar al menos un año si es temporal.
Su autoridad (años, comunidad) es inalcanzable a corto plazo, pero su formato
es un README: sin filtros por tarjeta/vencimiento, sin fecha de verificación
por ficha, sin aviso de cambios, y con alcance infra, no IA de consumo.

Las awesome-lists de LLM (p. ej. `mnfst/awesome-free-llm-apis`,
`amardeeplakshkar/awesome-free-llm-apis` con 53 proveedores) ganan en
profundidad por modelo: RPM/RPD, contexto, compatibilidad OpenAI, SDKs.
FreeQuota tiene 52 fichas `llm-api` y solo 41 con `context_window` y 107 con
`free_models` en todo el dataset: en LLM puro, una lista especializada es
más profunda. No es el terreno donde ganar.

### 3. Directorios estrechos y verificados de LLM — llms.free y similares

llms.free es la señal más importante de este informe: 10 APIs LLM verificadas
el 2026-12-21, límites fechados leídos de la documentación oficial, «zero
cards», código OpenAI SDK listo y playground en vivo, con registro de
cambios y marca de «needs re-check» a los 90 días. Es decir: **«verificado +
sin tarjeta + límites oficiales» ya no es un diferenciador; es el mínimo de
la categoría que está naciendo.** Quien lo use como titular único llega tarde.
Lo que llms.free no hace: salir del LLM (10 proveedores) ni documentar
ausencias.

### 4. El clon ancho — FreeStack (la amenaza directa)

FreeStack (repo creado el 2026-11-15, 12 estrellas al leerlo) declara 8.475
recursos dev gratuitos, 8.279 «live-verified» contra fuentes oficiales,
8.439 sin tarjeta, cero trials, dataset JSON, changelog+RSS, alternatives,
compare, stacks, badge y feeds para agentes/MCP. Sobre el papel copia casi
toda la superficie de FreeQuota a 13× escala. Hay que tratar sus cifras como
autodeclaradas y no auditadas (8.439/8.475 «sin tarjeta» es una afirmación
extraordinaria que nadie ha verificado por fuera), pero la lección es clara:
**la superficie (filtros, badge, RSS, JSON, comparativas) ya no diferencia a
nadie; se copia en semanas.** Lo que queda es el criterio editorial y la
confianza acumulada.

Diferencias reales frente a FreeStack, hoy:

- **Evidencia negativa:** FreeStack excluye trials y solo lista lo gratis;
  FreeQuota lista también los 166 sin free tier (26 % del censo) con el trial
  o crédito descrito aparte. «Aquí no hay nada gratis, no pierdas el tiempo»
  es información que un catálogo de solo-gratis no puede dar.
- **Alcance IA de consumo:** FreeStack es devtools/APIs/MCP; FreeQuota cubre
  imagen, video, música, escritura, educación, diseño, marketing… (de 59
  categorías, las dev puras son minoría: 266 fichas son solo app/web, 203
  solo API, 159 ambas). El creador/estudiante que busca «video gratis sin
  marca de agua» no está en FreeStack ni en free-for.dev.
- **Licencia MIT frente a AGPL-3.0:** el dataset de FreeQuota se puede
  reutilizar comercialmente sin copyleft. Para quien quiera construir encima
  (bots, agentes, otros directorios), eso es una ventaja práctica real.
- **Vigilancia con revisión humana:** el bot hashea a diario las páginas
  oficiales (610 primarias + 17 secundarias) y los cambios se marcan para
  reverificación humana; las marcas sin revisar **no se publican** y el bot
  nunca edita límites solo. FreeStack declara link-checks programados y
  changelog por fecha de verificación; no declara un radar diario de cambios
  de cuota con puerta humana. Es el diferenciador técnico más serio — y el
  más frágil si la cola de 117 pendientes crece (ver «lo que rompe el
  posicionamiento»).

## Diferenciadores, ordenados por defendibilidad

| # | Diferenciador | Prueba hoy | Defendibilidad |
|---|---|---|---|
| 1 | **Censo con evidencia negativa**: 166 «sin free tier» documentados, trial ≠ free tier | 462/166 en `services.json`; metodología pública | Alta: exige renunciar a inflar el catálogo; los directorios de pago no pueden copiarlo sin romper su modelo |
| 2 | **Radar de cambios**: bot diario sobre páginas oficiales + reverificación humana antes de publicar + página de cambios/RSS | 627/628 cobertura; 613 páginas bajadas el 2026-12-22; 62 cambios en `changes.json` | Media-alta: copiable en técnica, no en disciplina; se erosiona si la cola pendiente se hace visible y vieja |
| 3 | **La cuota como dato, no como adjetivo**: límite concreto, tarjeta sí/no/no consta, vencimiento, `paid_from`, fuente oficial y `verified_at` por ficha | 628/628 con fuente y fecha; 522 con `paid_from` | Media: llms.free y FreeStack ya lo hacen en su nicho |
| 4 | **No se vende la inclusión ni el ranking**: sponsor etiquetado, no compra posición ni ficha | Página `/sponsor/` lo declara; oferta 29 USDT/30 días | Media-alta como confianza; es justo lo contrario del modelo TAAFT/Toolify |
| 5 | **Dataset abierto MIT reutilizable** (JSON/CSV/schema) + badge vivo que se pone rojo si el free tier desaparece | `site/data/`; badge por servicio | Media: FreeStack tiene JSON y badge, pero AGPL |
| 6 | **Campos de decisión que otros no juntan**: entrena con tus datos (60 fichas), anuncios en el free (53), regiones (114), benchmark con fuente (112), `decision_notes` (156), `best_for` (113) | Conteos del dataset 2026-12-22 | Media-baja hoy por cobertura parcial; sube si se completa en las categorías estrella |
| 7 | **Amplitud IA + dev en un solo censo** (59 categorías, app y API) | Distribución de categorías | Baja: FreeStack es más ancho en dev; TAAFT en IA |
| 8 | **Español** (página `/es/` y hubs) | Traducción parcial declarada; datos en inglés | Baja hoy, potencialmente alta: ningún competidor citado posiciona en español; pero prometer «en español» con fichas en inglés sería el primer engaño |

Lo que **no** es diferenciador y no debe ser titular: «verificado» a secas,
«sin tarjeta» (ver abajo), «el más grande», «actualizado a diario» sin el
matiz de la cola, «gratis» (todos lo son), y cualquier superlativo de tamaño
o tráfico con 52 pageviews.

## Lo que rompe el posicionamiento si se afirma de más

1. **Tarjeta: el dato está incompleto.** De las 462 fichas con free tier,
   solo 250 confirman «sin tarjeta», 11 exigen tarjeta y **201 (44 %) dicen
   «no consta»**. En el total, 296/628 sin dato. FreeQuota no puede
   posicionarse como «directorio sin tarjeta» (FreeStack declara 99,6 % sin
   tarjeta; llms.free, cero tarjetas en sus 10). Sí puede posicionarse como
   «te decimos si pide tarjeta **cuando la página oficial lo dice**, y si no
   lo dice, lo decimos también». La honestidad del «no consta» es parte del
   posicionamiento, no un defecto a esconder — pero cada «no consta» que se
   resuelva vale más que 50 fichas nuevas.
2. **Frescura concentrada:** todo el dataset se verificó entre el 2026-12-17
   y el 2026-12-19. Hoy es fresco; dentro de 60 días, sin reverificación
   visible, «verificado» caduca como argumento (llms.free ya marca re-check
   a los 90 días). El radar solo sostiene el posicionamiento si la cola de
   117 pendientes se procesa y la página de cambios sigue viva.
3. **Inconsistencias visibles:** la página del badge dice «627 services»
   frente a 628 en el resto. En un producto cuyo activo es la exactitud, un
   número mal en la propia web cuesta más que en cualquier competidor.
4. **Sin prueba social:** sin reseñas, sin comunidad, sin tráfico que enseñar.
   El posicionamiento debe apoyarse en método y dataset auditable (cualquiera
   puede comprobar una ficha contra su fuente), no en autoridad prestada.

## Para quién (segmentos y trabajo a resolver)

1. **Indie/estudiante construyendo con $0** (principal): «¿qué puedo usar hoy
   sin tarjeta y sin que me cobren en 14 días?» → filtros tarjeta/vencimiento,
   Mi Stack, alternativas a lo que ya no es gratis.
2. **Dev evaluando una API concreta**: «¿Groq/Cerebras/OpenRouter sigue
   teniendo free tier y con qué límite?» → ficha con fuente, fecha y cambios.
   Aquí compite con las awesome-lists; gana si la ficha está más fresca.
3. **Creador no-dev** (imagen/video/música/escritura): territorio sin dueño
   claro entre los competidores citados; los hubs `best/` ya apuntan ahí.
4. **Constructor de agentes/otros productos**: consume el dataset MIT o el
   badge; es el segmento que puede pagar (sponsor/dataset) sin tráfico.
5. **El propio servicio listado**: quiere el badge «free tier verified» como
   prueba frente a sus usuarios; es canal de backlinks y de correcciones.

## Mensaje: jerarquía propuesta (texto, no código)

Titular (EN, coherente con el actual pero con el radar delante):
«Free tiers, verified — and watched. Real limits, card or no card, expiry
dates, and what changed, checked against official pages.»

Titular (ES): «Niveles gratuitos verificados y vigilados: límites reales, si
pide tarjeta, cuándo vencen y qué cambió, contra la página oficial.»

Tres pruebas, siempre con número y fecha (nunca adjetivos):
«628 services tracked · 462 with a real free tier · 166 honestly listed as
having none» / «Official pages re-checked daily (627/628); changes are
re-verified by a human before publishing» / «Dataset MIT: reuse it, audit
it, correct it».

Frases prohibidas por falsas o indefendibles hoy: «the largest», «no credit
card required» como promesa general, «always up to date», «en español»
sin el matiz de traducción parcial, y cualquier cifra de audiencia.

El nombre ayuda: **FreeQuota** dice «cuota», no «herramientas». Todo el
mensaje debe explotar eso: cuota = número + vencimiento + vigilancia. El
emoji 📡 y el lenguaje «radar» ya presentes en la web son el activo de marca
correcto; «directorio» es la palabra del competidor.

## Traducción a monetización (por qué este posicionamiento cobra)

- **Donación:** se pide contra el dolor evitado («saved you from a surprise
  bill or a dead free tier», ya en la web). Ese copy solo funciona si el
  posicionamiento es radar/confianza, no catálogo: nadie dona a una lista,
  se dona a quien te avisó. Impacto alto, esfuerzo bajo (ya existe).
- **Sponsor:** con 52 pageviews no se vende audiencia (informe 39: CPM
  implícito absurdo); se vende asociación con el censo honesto y el badge.
  El comprador plausible es un servicio *con* free tier real que quiere
  distinguirse de los que fingen tenerlo — el posicionamiento «aquí el trial
  no se disfraza» es literalmente su argumento de venta. Mantener «no compra
  ranking ni inclusión» es condición del activo, no un adorno.
- **Dataset/badge:** MIT + badge vivo que se pone rojo = distribución por
  terceros sin gastar en tráfico; cada badge es un enlace y una promesa
  pública del listado de mantener su free tier.
- **Alertas de cambios (futuro):** el radar es el único activo por el que un
  usuario volvería cada semana; RSS ya existe, una lista de correo de
  «recortes de esta semana» es la extensión natural (decisión aparte).

## Prioridades que este posicionamiento impone

1. Resolver «tarjeta: no consta» en las fichas con free tier (201), empezando
   por las categorías con hub (`llm-api`, imagen, video): es la brecha que
   más separa el mensaje de la realidad. Impacto alto / esfuerzo medio.
2. Procesar la cola de 117 pendientes y que la página de cambios lo refleje:
   el radar es el diferenciador nº 2 y caduca en silencio. Impacto alto /
   esfuerzo medio (ya hay flujo; es constancia, no invención).
3. Corregir el «627» de la página del badge y auditar cifras en la web
   contra el dataset. Impacto medio / esfuerzo bajo.
4. Completar campos de decisión (`trains_on_data_free`, regiones, benchmark)
   solo en categorías estrella antes que añadir servicios nuevos: profundidad
   verificable > tamaño, que es la guerra perdida contra TAAFT/FreeStack.
   Impacto medio / esfuerzo medio.
5. Decidir el español: o se completa (fichas/hubs) y se convierte en cuña
   real frente a competidores solo-EN, o se mantiene como parcial declarado
   sin usarlo de titular. Impacto medio / esfuerzo alto si se completa.

## Qué necesita el sí de Alain

- Nada para este informe. Las prioridades 1–4 son trabajo de datos/web ya
  dentro del alcance general, pero cualquier cambio de titular, lanzamiento
  o contacto con sponsors sigue necesitando su sí explícito, como marca la
  pizarra. La decisión de fondo que solo él puede tomar: **¿FreeQuota se
  presenta como radar/censo honesto (este informe) o persigue tamaño como
  directorio?** Lo segundo exige competir con 8.475–50.000 fichas ajenas y
  rompe el activo de confianza; lo primero es defendible con lo que ya hay.

## Fuentes

Repo: `README.md`, `data/services.json` (conteos calculados el 2026-12-22),
`data/bot-status.json`, `data/changes.json`, `site/index.html`,
`site/methodology/`, `site/about/`, `site/sponsor/`, `site/badge/`,
`site/es/`, `data/monetizacion/PIZARRA.md`,
`data/monetizacion/39-competidores-monetizacion.md`.

Web (leído el 2026-12-22; cifras de competidores autodeclaradas):
- FreeStack: https://github.com/aniketkolse/FreeStack
- llms.free: https://llms.free/
- awesome-free-llm-apis: https://github.com/mnfst/awesome-free-llm-apis y
  https://github.com/amardeeplakshkar/awesome-free-llm-apis
- Tamaños TAAFT/Toolify/Futurepedia:
  https://askaiforit.com/blog/theresanaiforthat-vs-futurepedia-vs-toolify ,
  https://fast.io/resources/best-ai-tool-directories-2026/ ,
  https://nexversal.com/blog/best-ai-tools-directories-in-2026
- free-for.dev (alcance y regla del año): texto de su README vía búsqueda;
  estrellas y modelo en el informe 39.
