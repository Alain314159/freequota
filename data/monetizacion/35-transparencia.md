# 35 — Prueba social sin cifras falsas: página de stats e informe de transparencia

Revisor 35/50 · 2026-12-22 · Solo informe: sin código, sin gastar, sin publicar nada.
Estado de partida (`data/monetizacion/PIZARRA.md`): 628 servicios / 462 con
free tier, 52 pageviews, **0 donaciones**, bot 627/628, 117 flags pendientes.

## Veredicto corto

FreeQuota no tiene prueba social de audiencia (52 pageviews, 0 donaciones) y
no debe fingirla. Lo que sí tiene, y casi ningún directorio competidor puede
copiar sin hacer el trabajo, es **prueba de proceso verificable**: 628 entradas
con fuente oficial enlazada, un bot que re-chequea 627/628 páginas a diario,
fechas de verificación humanas por entrada, un registro público de cambios y
un dataset MIT auditable. La página de stats debe vender eso — «no te pedimos
que confíes, aquí está el estado del sistema, con sus fallos incluidos» — y
el informe de transparencia mensual debe convertir el mantenimiento invisible
en un activo que un donante o sponsor puede enlazar. La regla que lo hace
creíble es publicar también lo incómodo: los 117 flags pendientes, los 15
fallos de fetch, la entrada sin check automático y el 0 de donaciones. Un
directorio que publica su cola de revisión no necesita inventar usuarios.

## Evidencia: qué cifras reales existen hoy y de dónde salen

Todo lo siguiente ya está en el repo; ninguna cifra de esta propuesta requiere
medir nada nuevo, solo exponer lo que ya se genera.

| Cifra real (2026-12-22) | Fuente en el repo | Estado |
|---|---|---|
| 628 servicios; 462 con free tier, 166 sin él (documentados como tal) | `data/services.json` | Ya en README/about |
| 628/628 entradas con `source_url` oficial | `data/services.json` | No se anuncia como cifra |
| 59 categorías | `data/services.json` | No se anuncia |
| Verificación humana: 482 el 12-17, 73 el 12-18, 73 el 12-19 | campo `verified_at` | Solo se muestra la fecha máxima («last verified 2026-12-19»), que exagera |
| Frescura: 628 fresh ≤30d, 0 aging/stale/critical | `data/staleness-report.md` (generado) | Interno, no enlazado |
| Confianza calculada: 507 high / 121 medium / 0 low | `site/confidence.html` + `data/confidence.json` | Página huérfana, sin enlaces ni stylesheet |
| Bot: cobertura 627/628 (610 primary + 17 secondary), 1 sin check (`turboscribe`) | `data/bot-status.json` | En README con buena granularidad |
| Último run (12-22): 613 páginas traídas (596+17), 15 fallos, 120 flagged, 493 ok | `data/bot-status.json` | Solo en README/JSON crudo |
| Cola de revisión: 117 flags pendientes (81 del 12-22, 31 del 12-21, 5 anteriores; 113 primary, 4 secondary) | `data/pending-flags.json` | **No se publica**; es el dato incómodo clave |
| Triaje histórico: 117 decisiones registradas (109 ruido descartado, 8 cambios reales confirmados) | `data/triage-log.json` | Interno |
| Registro de cambios: 62 entradas con fecha, resumen y fuente | `data/changes.json` → `/changes/` + RSS | Publicado, bien |
| Correcciones de datos aplicadas (p. ej. 17 el 12-19) | `data/changes.json` por fecha | No se resume como «correcciones este mes» |
| Donaciones: 0; sponsor: 0 (precio anunciado 29 USDT/30 días en `/sponsor/`) | PIZARRA / `site/sponsor/` | El muro de donantes se oculta vacío (bien), pero no hay declaración de ingresos |
| Tráfico: 52 pageviews (sin periodo ni definición en la pizarra) | PIZARRA; capas en `data/ANALYTICS.md` (Cloudflare Web Analytics + contadores agregados propios sin cookies/IP/PII, `/api/stats`) | **No publicable tal cual**: sin periodo, denominador ni definición |

Huecos de credibilidad detectados (coinciden con el revisor 02, aquí se
resuelven con la página de stats en vez de parches sueltos):

1. `/methodology/` promete «the coverage split in the methodology» desde
   `/about/`, pero no contiene ni un número; remite a un JSON crudo.
2. `confidence.html` existe y es buena, pero nadie enlaza a ella y parece
   abandonada (sin CSS ni navegación): resta más de lo que suma.
3. «Last verified <fecha máxima>» es técnicamente cierto y prácticamente
   engañoso: el 77 % de las entradas son del 12-17. Cuando envejezcan, el
   mecanismo seguirá presumiendo la fecha más nueva.
4. No hay ninguna página que responda de un vistazo «¿esto se mantiene o está
   abandonado?», que es la pregunta real de un donante/sponsor en un proyecto
   de 5 días de vida (primer commit 2026-12-17).

## Propuesta 1 — Página `/stats/` (estado del sistema, generada)

Una sola página estática generada en build desde los JSON que ya existen
(`services.json`, `bot-status.json`, `pending-flags.json`,
`staleness-report.md`, `changes.json`, `confidence.json`). Cero medición
nueva, cero cuentas, cero gasto. Enlazada desde home (junto al bloque
Support), `/methodology/`, `/about/`, `/sponsor/` y el pie. Sustituye a
`confidence.html` como destino (redirigir o integrar su tabla).

### Bloques, en orden, con copy literal sugerido (inglés, como el sitio)

1. **Cabecera honesta.**
   > FreeQuota by the numbers — generated 2026-12-22 from the public dataset.
   > Every figure on this page is computed from files you can inspect on
   > GitHub. If a number looks bad, that's because it's real.

2. **Dataset.** 628 services tracked · 462 with a real free tier · 166 listed
   honestly as having none · 59 categories · 628/628 entries link an official
   source. (El 166 «sin free tier» es prueba de honestidad, no relleno:
   decirlo explícitamente.)

3. **Frescura de la verificación humana** (sustituye «last verified» en todo
   el sitio): distribución por antigüedad, no fecha máxima.
   > Human-verified against the official page: 628/628 within the last
   > 30 days (verified 2026-12-17…19). Entries older than 30 days are
   > counted here, not hidden.
   Cuando aparezcan aging/stale, la tabla de tiers de `staleness-report.md`
   se muestra tal cual, con la lista de las más antiguas enlazada.

4. **El bot, con sus fallos.** Último run con fecha: cobertura 627/628
   (610 primary + 17 secondary, explicando que secondary es señal más débil),
   páginas traídas, fallos de fetch con conteo, y la entrada sin check
   nombrada. Nunca «checked daily» sin la fecha del último run al lado: si
   el bot se para, la página lo delata sola, y eso es exactamente la señal.

5. **Cola de revisión (el bloque que nadie publica).**
   > 117 flagged pages are waiting for human re-verification (oldest:
   > 2026-12-19). A flag means the official page changed — not that the
   > limit did. Unreviewed flags never change a published limit.
   Con antigüedad de la cola (81 de hoy, 31 de ayer, 5 anteriores) y el
   histórico de triaje: «of the last 117 flags reviewed, 109 were page noise
   and 8 were real changes» — eso convierte la cola en prueba de que el
   sistema filtra, no en deuda vergonzosa. Si la cola crece sin control, se
   ve; esa exposición es el compromiso.

6. **Cambios y correcciones.** «62 tracked free-tier changes, latest
   2026-12-22» + enlace a `/changes/` y RSS; y correcciones propias del mes
   separadas de los cambios de los proveedores (son cosas distintas: una es
   el mundo moviéndose, la otra es nosotros equivocándonos y arreglándolo;
   mezclarlas infla la actividad). Ojo: `changes.json` mezcla fechas de
   detección con fechas efectivas futuras (cierres anunciados, p. ej.
   2026-12-28); la stats debe contar por fecha de registro y etiquetar los
   cierres futuros como «announced», no como ya ocurridos.

7. **Confianza de los datos.** 507 high / 121 medium / 0 low, con una frase
   de qué mide (completitud de campos + fuente oficial + recencia) y qué no
   garantiza, y enlace a las entradas de menor confianza. Integrar aquí la
   tabla de `confidence.html` con el stylesheet del sitio.

8. **Dinero, declarado.** Ver propuesta 2. En la página, una línea:
   > Donations received so far: 0 USDT. Sponsors: none yet. When that
   > changes, amounts and dates will be listed in the transparency report.
   Declarar el cero antes de que haya nada que declarar es lo que hace
   creíble la declaración cuando haya algo.

9. **Lo que no medimos / no afirmamos.** Bloque corto y explícito:
   > We don't publish user counts, testimonials or "developers trust us"
   > claims — we don't have the audience to back them yet. What we can show
   > is the maintenance record above.
   Este bloque es la prueba social: en un nicho lleno de directorios con
   cifras inventadas, negarse por escrito a inventarlas diferencia.

### Qué NO entra en `/stats/` (y por qué)

- **Pageviews/visitantes**: 52 sin periodo ni definición no es una cifra, es
  un rumor. Solo se publica tráfico cuando cumpla la regla de abajo
  (periodo + fuente + definición: pageviews ≠ personas; los contadores
  propios son agregados sin cookies y subcuentan por diseño; Cloudflare
  cuenta otra cosa). Publicar «52 pageviews since launch (2026-12-17),
  Cloudflare Web Analytics» sería honesto pero contraproducente hoy; mejor
  omitirlo que maquillarlo. Revisar cuando el número ayude a un sponsor,
  no antes.
- **Estrellas/forks de GitHub hardcodeados**: si se muestran, leídos en
  build desde la API pública y con fecha de lectura; nunca escritos a mano
  en el HTML (quedan fosilizados y se convierten en mentira por inercia).
  Hoy, sin verificar el valor en vivo, no se afirma ninguno.
- **«X developers», testimonios, logos de usuarios, contadores animados,
  porcentajes sin denominador** («99,8 % de cobertura» solo junto a
  «627/628», nunca solo).
- **Ahorro estimado** («we saved users $Y»): incalculable sin inventar; si
  algún día se estima, con método y rango publicados, no como titular.

## Propuesta 2 — Informe de transparencia (mensual, en el repo y enlazado)

Un archivo por mes, `data/transparencia/AAAA-MM.md`, generado en su mayor
parte desde los mismos JSON + una sección manual breve de dinero. Primer
informe: cierre de diciembre 2026 (aunque el proyecto nació el 12-17; se
declara el periodo parcial). Se enlaza desde `/stats/`, `/about/` y
`/sponsor/`; el RSS de cambios puede anunciarlo. Cadencia mensual fija:
publicar también los meses malos es el mecanismo; saltarse un mes rompe la
señal más que un mes con cero ingresos.

Contenido fijo (plantilla, mismos apartados siempre para que sea comparable):

1. **Periodo y fecha de generación**, con enlace a los archivos fuente.
2. **Dataset**: altas, bajas, total, con/sin free tier, categorías.
3. **Mantenimiento**: runs del bot en el mes, cobertura al cierre, fallos de
   fetch, flags generados / descartados como ruido / confirmados reales /
   pendientes al cierre con antigüedad máxima. (Hoy el triaje histórico es
   109 ruido / 8 reales; el informe lo corta por mes desde `triage-log.json`.)
4. **Verificación humana**: entradas re-verificadas en el mes, distribución
   de antigüedad al cierre, entradas que pasaron a aging/stale y qué se
   hizo. Compromiso de frescura declarado una vez y medido contra él
   (p. ej. «objetivo: 0 entradas >90 días sin re-verificar»; si se incumple,
   el informe lo dice y explica por qué).
5. **Correcciones**: errores propios encontrados y corregidos, con enlace al
   cambio; separados de los cambios de proveedores.
6. **Dinero, completo**: donaciones recibidas (fecha, importe, red, tx hash
   enlazado — la dirección BEP-20 ya es pública y el claim por tx existe),
   sponsors (quién, importe, periodo, dónde apareció etiquetado), y gastos
   si los hubiera (hoy: 0; hosting en planes gratuitos, sin dominio pago).
   Si es cero, se escribe cero. Nada de «ingresos» agregados sin desglose
   ni de contar promesas/pledges como recibido.
7. **Conflictos e independencia**: reafirmar con hechos del mes que ningún
   pago alteró ranking, límites ni inclusión (la política ya está en
   `/sponsor/`; el informe la audita: «sponsors este mes: ninguno; cambios
   de ranking por pago: ninguno, por diseño»).
8. **Incidentes**: bot caído, página rota, dato erróneo publicado y cuánto
   tardó en corregirse. Un mes sin incidentes se dice en una línea.
9. **Siguiente mes**: 2–3 compromisos comprobables (no roadmap de humo);
   el informe siguiente abre diciendo si se cumplieron.

Esto es lo que un sponsor de 29 USDT compra además del slot: un registro
público de que el sitio se mantiene y de que su dinero se declara. Y es el
documento que se enlaza en cualquier outreach futuro en lugar de cifras de
audiencia que no existen.

## Reglas anti-cifra-falsa (para que la página no se pudra)

1. **Toda cifra lleva fecha de generación y fuente** (archivo del repo o
   API pública). Sin fuente enlazable, no se publica.
2. **Numerador y denominador siempre juntos** (627/628, 117 pendientes de
   628, 507/628 high). Porcentajes solo como acompañamiento.
3. **Generado, nunca a mano.** Si un número se escribe en una plantilla,
   tarde o temprano miente. La única sección manual permitida es dinero/
   incidentes del informe mensual, y aun así contrastable on-chain.
4. **Definiciones pegadas a la cifra**: «checked» (hash de página) ≠
   «verified» (humano leyó el límite) ≠ «flagged» (la página cambió).
   Mezclarlos es la forma más común de inflar sin mentir literalmente.
5. **Lo malo se publica con la misma prominencia que lo bueno**: cola,
   fallos, stale, cero ingresos. Si un bloque desaparece cuando empeora,
   la página entera deja de ser creíble.
6. **Tráfico solo con periodo, herramienta y definición**, y nunca
   convertido a «usuarios» ni «desarrolladores». Los contadores propios
   (agregados, sin cookies/IP/PII según `data/ANALYTICS.md`) se describen
   como lo que son si algún día se publican.
7. **Nada de prueba social prestada**: ni logos, ni testimonios sin nombre
   y enlace verificable, ni «featured in» sin enlace, ni donantes semilla,
   ni estrellas compradas o pedidas a cambio de algo. El muro de donantes
   sigue oculto hasta que exista un donante real (ya está bien resuelto).
8. **Correcciones visibles**: si una cifra publicada resulta errónea, se
   corrige en la página y se anota en el informe del mes; no se reescribe
   el pasado en silencio. El historial de git ya da esto gratis si los
   informes viven en el repo.

## Impacto / esfuerzo

| Pieza | Impacto | Esfuerzo | Nota |
|---|---|---|---|
| `/stats/` generada desde JSON existentes | Alto: responde «¿esto vive?» a donante/sponsor en 10 s; da destino a metodología/confianza | Medio (una plantilla en el generador + enlaces) | Sin medición nueva |
| Sustituir «last verified <máx>» por rango/distribución en home y README | Alto: protege la palabra «verified», el activo central | Bajo | Coordinar con revisor 02 |
| Bloque de cola de revisión pública | Medio-alto: diferenciador que ningún competidor copia sin mantener de verdad | Bajo (dato ya existe) | Riesgo asumido: si la cola se descontrola, se ve — es el punto |
| Informe mensual de transparencia (plantilla + 1ª edición dic-2026) | Medio ahora, alto acumulado: activo enlazable para outreach y sponsors | Bajo-medio (mayoría generado; dinero manual) | Exige disciplina mensual; sin ella, no empezarlo |
| Declaración de dinero en cero en `/stats/` y `/sponsor/` | Medio: credibilidad anticipada | Bajo (una línea) | Solo si Alain acepta publicar ingresos futuros con desglose |
| Publicar tráfico | Negativo hoy (52 sin definir); positivo cuando haya serie con definición | — | No hacerlo ahora |

Expectativa honesta: esto no trae donaciones por sí solo con 52 pageviews.
Lo que hace es que, cuando llegue tráfico por SEO/dataset/badge, la
conversión a estrella/donación/sponsor no se pierda por desconfianza, y que
ningún visitante técnico detecte una cifra inflada que contamine el resto.
Es infraestructura de confianza, no canal de adquisición.

## Qué necesita el sí de Alain

1. Publicar la cola de revisión (117 pendientes) y los fallos del bot en una
   página pública enlazada desde la home — es exponer deuda de mantenimiento
   a propósito.
2. Declarar ingresos (hoy 0) y comprometerse a desglosar donaciones/sponsors
   futuros con importe, fecha y tx en el informe mensual.
3. La cadencia mensual del informe y el compromiso de frescura concreto
   (p. ej. 0 entradas >90 días) contra el que se medirá.
4. Nada de esto gasta dinero, crea cuentas ni contacta a nadie; la
   implementación (plantilla `/stats/`, enlaces, redirección de
   `confidence.html`) queda fuera de este informe, como se pidió.
