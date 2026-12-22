# 40 — Plan de A/B tests gratis (copy / CTA / importes), con honestidad de tráfico bajo

Fecha: 2026-12-22 · Alcance: solo este informe. Sin código, sin gasto, sin
publicar/contactar, sin Gemini. Estado de partida (`data/monetizacion/PIZARRA.md`):
**52 pageviews, 0 donaciones**. Bloque actual (`site/index.html`, `#support`):
titular «Support the radar», presets $3/$5/$10/$25 con $5 preseleccionado,
botón primario «Get my exact amount», dirección USDT BEP-20 con copiar
dirección/importe y «Star on GitHub» al mismo nivel visual secundario.

## Veredicto en una línea

**Hoy no se puede hacer A/B testing de donaciones, y fingir que sí es peor
que no hacerlo.** Con este tráfico, cualquier «ganador» sería ruido con
nombre. Lo correcto ahora: (1) instrumentar el funnel, (2) aplicar sin test
los arreglos obvios que ya identificó `01-donacion-ux.md`, (3) dejar
pre-registrado el backlog de abajo para activarlo por umbrales de tráfico,
empezando por métricas proxy de clic (frecuentes) y solo mucho después por
donación completada (rarísima).

## La matemática, sin maquillaje

Tamaño muestral por variante para detectar una mejora relativa con potencia
80% y α=0,05 bilateral (aproximación normal estándar para dos proporciones):

| Tasa base | +20% relativo | +50% relativo | +100% (duplicar) |
|---|---|---|---|
| 0,1% (donación pesimista) | 430.725 | 78.301 | 23.484 |
| 0,5% (donación plausible) | 85.765 | 15.581 | 4.668 |
| 1% (donación optimista) | 42.645 | 7.741 | 2.316 |
| 2% | 21.085 | 3.821 | 1.140 |
| 5% (proxy: clic en copiar dirección) | 8.149 | 1.469 | 434 |
| 10% (proxy: ver bloque / clic CTA) | 3.837 | 685 | 199 |

Lectura honesta:

- 0 donaciones en 52 pageviews no dice casi nada: si la conversión real
  fuera 1%, la probabilidad de ver cero es ~59%; si fuera 0,5%, ~77%.
  La cota superior 95% (regla del 3) es ~5,8%: solo descarta conversiones
  altísimas. No hay línea base medida; hay ausencia de datos.
- Incluso **duplicar** una conversión de donación del 0,5% exige ~9.336
  visitas totales. Detectar un +20% de copy (efecto ya generoso para un
  titular) exige ~171.530. A ritmos hipotéticos de 20 visitas/día eso son
  467 días y 23 años respectivamente; a 200/día, 47 días y 2,3 años.
  (El periodo que cubren las 52 pageviews no consta en la pizarra, así que
  no se afirma un ritmo actual: son escenarios.)
- Con 1.000 visitas totales y base 5% (proxy), el efecto mínimo detectable
  es ~+92% relativo. Es decir: al principio solo se pueden detectar
  efectos enormes, típicos de **visibilidad/ubicación**, no de matices de
  copy ni de importes.
- Cambiar a bayesiano, bandits o «significación secuencial» no crea datos:
  con 0 conversiones todas las variantes tienen el mismo posterior salvo el
  prior que uno meta. Un bandit con este tráfico además contamina la
  asignación y hace imposible auditar después. Descartado hasta tráfico
  alto, y aun entonces innecesario aquí.

## Qué hacer en vez de A/B, por fase

### Fase 0 — ahora (< ~1.000 visitas/mes): cero A/B

1. **Instrumentar antes de opinar.** Hoy el funnel es invisible
   (`01-donacion-ux.md`). Con lo ya existente y gratis —Cloudflare Web
   Analytics + contadores agregados del Worker (`data/ANALYTICS.md`), sin
   cookies ni PII— registrar eventos agregados por día: `support_view`
   (bloque visible en pantalla), `preset_click` (con importe),
   `copy_address`, `copy_amount`, `pledge`, `claim`, `star_click`.
   Sin esto, ni el A/B futuro ni el antes/después significan nada.
   Esto requiere sí de Alain para desplegar; este informe no lo hace.
2. **Aplicar los arreglos obvios sin testearlos.** No hace falta un
   experimento para saber que el ask tras 60 tarjetas se ve poco, que
   «Get my exact amount» no se entiende como donar, o que el párrafo
   defensivo sobre la meta gasta el sitio del beneficio. Son correcciones
   de fricción con coste de oportunidad ~0; testearlas consumiría años de
   tráfico para confirmar lo evidente. Se envían como nueva línea base y
   se anota la fecha (época) en un registro de cambios.
3. **Cualitativo gratis en vez de cuantitativo falso:** 3–5 sesiones de
   «piensa en voz alta» con desarrolladores conocidos (sin pagar, sin
   cuentas falsas) sobre una sola tarea: «dona 5 USDT de prueba / llega
   hasta copiar la dirección». Con n=5 se detectan bloqueos de comprensión,
   no tasas. Preguntas cerradas útiles: ¿qué crees que hace este botón?,
   ¿qué red/moneda es?, ¿qué pasa tras enviar? Si 2 de 5 dudan en lo mismo,
   se arregla sin test.
4. **Antes/después solo como humo, nunca como prueba:** comparar épocas
   sirve para detectar roturas (cero clics tras un cambio = bug), no para
   atribuir mejoras: el tráfico cambia por fuente, día y novedad. Si se
   cita, citarlo como «compatible con», jamás «demuestra».

### Fase 1 — proxy de clic (~3.000+ visitas totales acumuladas en el test)

Solo tests de efecto grande sobre métrica frecuente: `copy_address` o
`preset_click` por `support_view`. Con base ~5%, 3.000 visitas detectan
~+50%. Un test cada vez, pre-registrado (ver reglas abajo).

### Fase 2 — donación (~10.000+ visitas y ≥30 donaciones observadas)

Recién ahí tiene sentido testear copy/importes contra donación o ingreso
por visitante. Antes, los importes se eligen por criterio (ver test 5) y
se observa la distribución real de importes donados, aunque sea n pequeño:
es información descriptiva válida sin pretender significación.

## Backlog pre-registrado (orden = impacto esperado ÷ coste)

Cada test: una sola variable, hipótesis, métrica primaria y guardarraíl.
Ninguno se lanza sin cumplir su umbral; el orden evita gastar el primer
tráfico útil en matices.

1. **Ubicación/visibilidad del ask** (el único efecto plausiblemente
   enorme). A: bloque solo al final de la home. B: además, una línea
   compacta de apoyo tras el buscador / al pie de fichas de servicio
   enlazando a `#support`. Primaria: `support_view` y `copy_address` por
   visita. Guardarraíl: búsquedas y clics a servicios no caen. Umbral:
   fase 1. Nota: si el arreglo de fase 0 ya lo mueve, este test se retira;
   no se testea lo ya decidido.
2. **CTA primario comprensible.** A: «Get my exact amount». B: camino
   anónimo primero, p. ej. «Donate 5 USDT» que lleva a copiar
   dirección+importe, con el nombre/muro como opción secundaria explícita.
   Primaria: `copy_address` por `support_view`. Guardarraíl: `pledge` y
   reclamos por hash no empeoran (el muro no debe morir por simplificar).
   Umbral: fase 1. Es el test de copy con más probabilidad de efecto
   grande, porque el A actual ni siquiera dice «donar».
3. **Titular + lede: beneficio concreto vs genérico.** A: «Support the
   radar» + lede actual. B: titular centrado en el valor evitado («Did
   this save you from a surprise bill?») + una frase de qué paga el dinero
   (verificación diaria, dataset), sin el párrafo defensivo de la meta.
   Primaria: `copy_address` por `support_view`. Umbral: fase 1 tardía
   (efecto esperado menor que 1–2; con base 5% y +20% harían falta
   ~16.298 visitas: no prometer lectura antes).
   Condición: cualquier cifra de costes en el copy B debe ser real y
   aprobada por Alain; nada de metas ni totales inventados.
4. **Competencia estrella vs donación.** A: «Star on GitHub» junto a copiar.
   B: estrella degradada a enlace de texto bajo el bloque. Hipótesis: la
   estrella, gratis y fácil, canibaliza al donante dudoso; o al revés, es
   la única conversión realista y quitarla pierde todo. Primaria:
   `copy_address`; secundaria obligatoria: `star_click` (si B gana en
   copias pero hunde estrellas, decide Alain con ambos números, no un
   único «ganador»). Umbral: fase 1.
5. **Importes preset y defecto.** A: 3/5/10/25, defecto 5. B: 5/10/25/50,
   defecto 10 (ancla alta; además 3 USDT puede quedar bajo mínimos de
   retirada de exchange y no cubrir fricción/gas, ver `01`). Candidata C
   si hay tráfico de sobra: 2/5/10/25, defecto 5 (ancla baja, más
   donantes, menos importe). Primaria correcta: **ingreso por visitante**,
   no tasa de donación —un ancla alta puede bajar conversión y subir
   ingreso—; eso exige fase 2 y además atribuir donaciones anónimas, que
   hoy no se puede por variante (ver límites). Mientras tanto: elegir por
   criterio (recomendación: B, por la fricción de red única) y mirar la
   distribución de importes reales. No testear importes con métrica proxy
   de clic: que más gente clique 3 no significa más ingreso.
6. **Prueba social cuando exista.** Muro de donantes visible vs oculto,
   termómetro de meta vs sin él. Solo cuando haya donantes reales que
   mostrar (la decisión vigente: muro vacío no se renderiza, termómetro
   solo desde ~20% o 3 donantes, `data/DONACIONES-DECISION.md` §5).
   Prohibido sembrar prueba social falsa para «testear». Umbral: fase 2.

Fuera de alcance deliberado: tests de sponsor (29 USDT, audiencia B2B
distinta y aún menor), tests multivariante (multiplican la muestra que no
hay), tests de color/tamaño de botón (efecto esperado ≪ detectable), y
cualquier herramienta de pago o con cuentas nuevas: la asignación 50/50
determinista y pegajosa por visitante puede hacerse en cliente y el conteo
con los contadores agregados existentes añadiendo la variante como
dimensión del evento, sin cookies ni identificadores —spec para cuando
Alain dé el sí, no código en este informe.

## Reglas de lectura (para que el primer test no mienta)

- **Pre-registro en el repo antes de lanzar:** hipótesis, variante exacta,
  métrica primaria única, umbral de muestra, fecha de inicio. Lo que no
  estaba pre-registrado es exploración, y se etiqueta como tal.
- **Sin peeking:** no parar «cuando salga significativo». Se lee al llegar
  a la muestra pre-registrada y tras ≥2 ciclos semanales completos (el
  tráfico dev tiene patrón entre semana/fin de semana). Parada anticipada
  solo por daño claro (guardarraíl roto, bug).
- **Asignación y SRM:** 50/50 pegajosa por visitante; comprobar que el
  reparto observado no se desvía de forma incompatible (si sí, hay bug o
  bots, y el test se invalida, no se «interpreta»).
- **Excluir lo propio y bots** de forma declarada antes, no recortando
  outliers después de ver el resultado.
- **Un test cada vez** sobre el mismo bloque; tests simultáneos en la home
  se contaminan entre sí con este tráfico.
- **Reportar intervalo, no solo p:** «+38% [−5%, +101%]» es la verdad útil;
  «no significativo» a secas esconde que el test no podía ver nada.
- **Límite de atribución que hay que decir en voz alta:** la donación
  anónima on-chain no lleva variante. Solo el pledge con importe exacto y
  el reclamo por hash son atribuibles; si B empuja a donar anónimo, el
  test de donación lo subcontará. Por eso la primaria de fase 1 es proxy
  de clic y la de fase 2 debe definirse sobre donaciones atribuibles +
  total on-chain como guardarraíl, aceptando ese sesgo conocido.
- **Decisión por defecto si el intervalo incluye cero al llegar a la
  muestra:** quedarse con la variante más simple/barata de mantener, no
  «seguir hasta que salga». Alargar un test tras ver el resultado invalida
  la lectura.

## Impacto / esfuerzo y qué necesita sí de Alain

- Impacto de este plan hoy: evitar gastar el poco tráfico en tests
  ilegibles y dejar el orden correcto (visibilidad → CTA → copy →
  importes) listo para cuando haya señal. Esfuerzo: nulo hasta fase 1,
  salvo instrumentación.
- Necesita sí de Alain: (a) desplegar la instrumentación de eventos y los
  arreglos de fase 0, (b) cualquier cifra de costes/meta en copy nuevo,
  (c) cambiar presets/defecto por criterio antes de poder testearlos,
  (d) lanzar cada test al llegar a su umbral. Nada de esto se ha hecho:
  este informe es solo el plan.
- Señal para revisar este documento: cuando las visitas mensuales superen
  ~1.000 o aparezcan las primeras donaciones, recalcular la tabla con la
  tasa base ya medida en vez de los escenarios de arriba.
