# 29 — Calidad de datos como activo de monetización

Fecha: 2026-12-22. Alcance: revisión de solo lectura del repo
(`data/services.json`, `data/pending-flags.json`, `data/bot-status.json`,
`data/reverify-queue.json`, `data/staleness-report.md`,
`data/AUDIT-DATA-ACCURACY.md`, `data/triage-log.json`, `data/changes.json`,
páginas `/sponsor/`, `/methodology/` y `/confidence.html`). Sin código, sin
gasto, sin contactar a nadie. Estado de partida (pizarra): 628 servicios,
462 con free tier, 52 pageviews, 0 donaciones, bot 627/628, 117 pending.

## Veredicto en una frase

La calidad de datos **es** el producto vendible de FreeQuota —con 52
pageviews no se vende alcance, se vende «directorio verificado»—, pero hoy
ese activo está **sobredeclarado y submedido**: la página de sponsor promete
verificación sin mencionar que el 18,6 % del catálogo está pendiente de
revisión, el score de confianza no penaliza esos pending, y la única tasa de
error medida (auditoría del 2026-12-18) es anterior a sus propias
correcciones, así que nadie puede decir hoy, con evidencia, cuál es la tasa
de error actual. Arreglar la medición y la cola vale más, para cobrar, que
añadir servicios.

## Evidencia: foto del 2026-12-22

| Señal | Dato | Lectura |
|---|---|---|
| Catálogo | 628 servicios, 462 con free tier (73,6 %), 166 sin él | Tamaño suficiente para nicho; el valor no es el conteo |
| Cobertura bot | 627/628 (99,8 %): 610 primaria + 17 secundaria, 1 sin check (`turboscribe`) | Activo real y diferenciador frente a directorios estáticos |
| Corrida de hoy | 613 páginas descargadas, 493 OK sin cambio (78,5 %), 120 flagged, 15 fallos de descarga | Solo ~4 de cada 5 fichas están «confirmadas sin cambio» hoy |
| Pending | **117 servicios (18,6 % del catálogo)**, 75 con free tier (16,2 % de los gratis) y 42 sin él; 113 de fuente primaria, 4 secundaria | Casi 1 de cada 5 fichas puede estar desactualizada sin que el visitante lo sepa |
| Edad de la cola | 81 flags de hoy, 31 de ayer, 5 del 19–20 dic | Cola joven, pero entra más rápido de lo que sale (ver abajo) |
| Concentración | `llm-api` 14 pending, `ai-coding` 9, `ai-agents`/`image`/`ai-video`/`ai-image-editing`/`ai-app` 6 cada una | El pending se concentra justo en las categorías más comparadas y más patrocinables |
| Frescura `verified_at` | 482 fichas (76,8 %) verificadas el 17 dic, 73 el 18, 73 el 19; 0 aging/stale/critical | «Fresh» hoy, pero es una foto de nacimiento, no un ritmo: todo el catálogo envejece en bloque |
| Confianza publicada | 507 high / 121 medium / 0 low; mínimo 80 | Ninguna ficha baja de 80 pese a 117 pending: el score no mide lo que un sponsor cree que mide |
| Campos núcleo ausentes | `card_required` nulo en 296 (47,1 %), `expires` en 164 (26,1 %), `paid_from` en 106 (16,9 %); `source_url` y `verified_at` completos al 100 % | La mitad del catálogo no responde «¿pide tarjeta?», que es una de las preguntas que traen al visitante |
| Enriquecimiento ausente | `regions` en 514 (81,8 %), `trains_on_data_free` en 568 (90,4 %), `ads_free_tier` en 575 (91,6 %) | No es error (es «no registrado»), pero limita comparativas y cualquier venta de dataset enriquecido |
| Snapshots caducados | 14 `stale_snapshot` (fallo de descarga hoy, incl. `google-gemini-api`, `nvidia-nim`, `kit`) | Fichas visibles cuyo control diario falló; no consta marca visible para el lector |

## La tasa de error: lo que se sabe y lo que no

La auditoría `AUDIT-DATA-ACCURACY.md` (2026-12-18, muestra estratificada de
80 sobre 627 fichas de entonces) midió:

- **≥1 campo confirmado erróneo: 11,3 % sin ponderar, 9,2 % ponderado por
  categoría** (~57 fichas extrapoladas), IC95 % aproximado 6,0–20,0 %.
- Erróneo o incompleto/engañoso: 22,4 % ponderado (~140).
- Lo anterior o campo ausente pese a estar publicado en la fuente oficial:
  33,2 % ponderado (~208).
- Los fallos se concentraban en clasificación (trial/créditos únicos marcados
  como free tier recurrente: Twilio, AssemblyAI, E2B, Describely), precios
  caducados o parciales en `paid_from`, y campos nulos que la fuente sí
  publicaba. Los límites núcleo solían estar bien; `regions` 12/12 y
  `benchmark` casi todo correcto en la muestra.

Tres cautelas que un sponsor serio haría y que hay que poder responder:

1. **Esa tasa ya no es la actual, en ninguna dirección demostrable.** Los
   errores de la muestra se corrigieron, pero no hubo re-auditoría posterior:
   afirmar «error < X %» hoy sería inventar el número. Lo honesto es «9,2 %
   ponderado medido el 18 dic, correcciones aplicadas, re-medición
   pendiente».
2. **El pending no es error, pero tampoco es inocuo.** Un flag significa
   «la página oficial cambió y nadie lo ha leído aún». Del triage histórico
   (`triage-log.json`, 117 casos del 18–22 dic): 109 se descartaron como
   ruido (93,2 %: 63 manual, 28 auto, 18 IA) y solo 8 fueron cambio real
   (6,8 %). Si esa proporción se mantuviera —hipótesis, no dato: la muestra
   triada no es aleatoria y el bot cambió en esos días—, de los 117 pending
   actuales ~8 serían cambios reales esperando y ~109 ruido esperando
   descarte. El coste no es solo el error potencial: es que la cola esconde
   los ~8 que importan entre 109 que no.
3. **El error que más daña no es el promedio, es el visible.** Un sponsor
   (o su competidor) no audita 628 fichas: mira la suya y la de dos rivales.
   Si su ficha dice «sin tarjeta» y pide tarjeta, o el rival aparece con un
   free tier que ya retiró, la promesa «verified» queda refutada en la
   primera comprobación, con independencia de que la tasa global sea 3 % o
   9 %. Por eso la exactitud de las fichas patrocinables y de las categorías
   calientes pesa más que la media del catálogo — y hoy `llm-api` acumula
   14 pending, la cifra más alta.

## Dónde la declaración pública se separa del dato

Esto es el riesgo de confianza principal, porque es comprobable por
cualquiera en minutos:

1. **`/sponsor/`** dice «verified directory of 628… checked against official
   pages and watched daily by a bot where those pages can be fetched» y
   vende 29 USDT/30 días sobre esa base. No menciona los 117 pending ni que
   15 descargas fallaron hoy. La frase es defendible en literal («watched»,
   no «re-verified daily»), pero un sponsor que descubra la cola por su
   cuenta lo leerá como ocultación; el mismo dato, declarado por nosotros,
   se lee como rigor. El README sí lo declara (120 flagged, 15 failed, «un
   flag no prueba que el límite cambió»): hay una asimetría entre lo que se
   cuenta a desarrolladores y lo que se cuenta a quien paga.
2. **El score de confianza** (`confidence.html`: «scored from field
   completeness, official sourcing and verification recency») es
   completitud 40 + fuente 30 + recencia 30. No incluye pending, ni fallos
   de descarga, ni historial de errores. Resultado: suelo de 80 y 0 fichas
   «low» con una quinta parte del catálogo en revisión. Como herramienta
   interna de priorización sirve; como señal pública de fiabilidad
   sobrepromete. Además decae solo por calendario: la recencia da 30 puntos
   hasta 7 días y 26 hasta 30, así que en enero casi todo el catálogo
   perderá puntos en bloque sin que ningún dato haya cambiado — el score
   caerá por cumpleaños, no por calidad, y habrá que explicarlo o parecerá
   deterioro.
3. **«Fresh» es un espejismo de cohorte.** `staleness-report.md` marca 628/628
   fresh (≤30 días) porque el catálogo nació el 17–19 dic. Sin un ritmo de
   re-verificación que renueve `verified_at` de forma escalonada, el
   16–18 de enero todo pasa a «aging» a la vez. La cola de re-verificación
   (`reverify-queue.json`) solo lista 50 fichas, todas medium (80–85) y todas
   por campos ausentes, no por antigüedad ni por pending: hoy prioriza
   completitud, no riesgo de error ni valor comercial.
4. **La cola crece más rápido que el triage.** Hoy entraron 120 flags, se
   auto-resolvieron 5 y quedan 117 pending tras triage; en 5 días el triage
   total registrado es 117 casos. Si el ritmo de entrada se mantiene en
   decenas/día y el de resolución en ~decenas/semana, el pending dejará de
   ser «de ayer» y pasará a ser estructural — y con él, la frase «watched
   daily» perderá sentido: vigilar sin revisar es solo acumular avisos.

## Qué compra realmente un sponsor (y qué lo espanta)

Con 52 pageviews, el sponsor founding de 29 USDT no compra tráfico: compra
asociación con un activo creíble y la opción de que crezca. En ese trato, la
calidad de datos actúa en tres sitios:

- **Antes de pagar:** su única due-diligence barata es mirar su ficha, dos
  rivales y la metodología. Exactitud ahí + pending declarado = confianza.
  Un error en su ficha o descubrir la cola oculta = no paga, y no habrá
  segunda oportunidad con ese prospecto.
- **Durante el mes pagado:** si su free tier cambia y la ficha patrocinada
  queda desactualizada (o la de un rival mejora y no se refleja), el sponsor
  siente que pagó por aparecer en un directorio descuidado. Un compromiso de
  revisión prioritaria de la ficha patrocinada —sin tocar ranking ni
  límites, solo velocidad de re-verificación— es vendible y no compromete la
  independencia; hoy no consta ofrecido.
- **Al renovar:** sin métricas de clics, la renovación se decide por
  sensación de seriedad. Un informe mensual simple (fichas re-verificadas,
  cambios detectados/publicados en `changes.json` —62 entradas hoy—, pending
  medio y tiempo de resolución) convierte la calidad en prueba renovable.
  Hoy `changes.json` ya es ese registro, pero nadie lo empaqueta como
  reporte.

Lo mismo aplica, con otro comprador, al dataset/badge: un dataset MIT con
tasa de error declarada y fecha de medición vale más para reutilizar que uno
«verificado» sin números, y un badge «free-tier verified» solo vale si quien
lo luce no puede ser desmentido por su propia página de precios.

## Recomendaciones ordenadas por impacto/esfuerzo

Ninguna requiere gasto ni código nuevo grande; varias son texto y proceso.
Las que tocan web pública, outreach o promesas comerciales necesitan el sí
de Alain antes de publicarse o prometerse.

1. **Declarar el pending donde se vende** (esfuerzo mínimo, impacto alto).
   Una línea en `/sponsor/` y metodología con el estado vivo: fichas,
   cobertura bot, pending en revisión y qué significa un flag, enlazando
   README/`bot-status.json`. Convierte el mayor riesgo de confianza en la
   mejor prueba de rigor. *Necesita sí de Alain (texto público).*
2. **Re-medir la tasa de error tras las correcciones** (esfuerzo medio).
   Repetir la auditoría con la misma metodología (muestra estratificada,
   taxonomía A/B/C/D) sobre el catálogo actual y publicar fecha, n y tasa.
   Sin esto no hay cifra defendible ante un sponsor; con esto, «error
   medido y bajando» es el argumento de venta. Repetirla con cadencia fija
   (p. ej. mensual o cada 100 fichas nuevas) crea la serie temporal que
   renueva sponsors.
3. **Vaciar la cola por valor comercial, no por orden de llegada**
   (esfuerzo medio, continuo). Priorizar: categorías calientes
   (`llm-api`, `ai-coding`), fichas con free tier + `paid_from` (las
   patrocinables) y flags con alta relevancia de diff. Meta operativa
   propuesta: pending < 5 % del catálogo y ningún flag > 7 días; hoy es
   18,6 % con máximo de 3 días — el problema es el flujo, no la edad, así
   que la meta debe ser de ritmo (resueltos/día ≥ entrantes/día), no solo
   de stock.
4. **Corregir o rebautizar el score de confianza** (esfuerzo bajo-medio).
   O entra el pending/fallo de descarga como factor (una ficha flagged no
   debería puntuar igual que una confirmada hoy), o la página dice
   explícitamente «completitud y recencia, no exactitud». Lo inaceptable es
   el estado actual: 0 low con 117 pending. *Toca web pública: sí de Alain.*
5. **Escalonar la re-verificación antes del precipicio de enero**
   (esfuerzo medio). Repartir la renovación de `verified_at` para que
   ninguna semana concentre > ~25 % del catálogo; la cola actual (50 por
   completitud) no cubre esto. Sin ello, en enero «aging» masivo y caída
   del score en bloque justo cuando se busquen sponsors.
6. **Completar `card_required` donde la fuente lo publica** (esfuerzo medio).
   296 nulos (47,1 %) en la pregunta más decisiva del visitante; la
   auditoría encontró casos D (ausente pero publicado) en la muestra.
   Distinguir «no consta» de «no mirado» ya está en la metodología: el
   trabajo es pasar de lo segundo a lo primero en las fichas con tráfico o
   valor comercial primero. Igual con `paid_from` (106 nulos): sin precio de
   entrada no hay argumento de upsell que vender al sponsor.
7. **Empaquetar la calidad como reporte** (esfuerzo bajo). Una página o
   sección «estado de los datos» generada de lo que ya existe
   (`bot-status.json`, `changes.json`, staleness, última auditoría): es el
   documento que se enseña a un prospecto y el que justifica renovar. No
   inventa métricas; ordena las que hay. *Web pública: sí de Alain.*
8. **No vender lo que aún no se puede prometer.** Hasta tener re-medición y
   cola bajo control: nada de «error < X %», «verificado a diario» por ficha
   o SLA de actualización en la oferta. Lo prometible hoy, con evidencia:
   fuente oficial enlazada en el 100 %, cobertura bot 99,8 %, flag sin
   publicar hasta revisión humana, ranking no vendible, cambios registrados.

## Qué necesita sí de Alain

- Publicar la línea de estado/pending en `/sponsor/` y metodología (rec. 1)
  y cualquier cambio del score o su explicación pública (rec. 4, 7).
- Ofrecer revisión prioritaria de la ficha patrocinada como parte del
  sponsor (velocidad, no contenido) antes de prometerla a nadie.
- Fijar la cadencia de re-auditoría y si su resultado se publica aunque la
  tasa salga peor que la del 18 dic (recomendación: publicar igual; una tasa
  mala declarada con plan vale más que una buena sospechada).

## Límites de esta revisión

No se re-verificó ninguna ficha contra su fuente oficial ni se estimó una
tasa de error actual: la única tasa citada es la de la auditoría del
2026-12-18 sobre 627 fichas, anterior a sus correcciones y al crecimiento a
628. La extrapolación «~8 cambios reales entre los 117 pending» es una
hipótesis desde el triage histórico, no una medición. No consta en el repo
analítica de qué fichas reciben visitas, así que «valor comercial» se
aproxima por categoría y por free tier + `paid_from`, no por tráfico real.
