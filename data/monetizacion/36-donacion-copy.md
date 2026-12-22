# 36 — Donación: importes, anclaje, termómetro de meta y copy

Revisor 36/50 · 2026-12-22 · Solo informe, sin código, sin gasto.
Estado de partida (`data/monetizacion/PIZARRA.md`): 628 servicios / 462 gratis, 52 pageviews, **0 donaciones**, bot 627/628, 117 pending.
Complementa a `02-donacion-confianza.md` (confianza/muro vacío); aquí solo importes, anclaje, meta y redacción. No se propone ninguna cifra de costes: no hay base documentada en el repo y inventarla sería exactamente el problema ético que este informe trata de evitar.

## Veredicto corto

El bloque actual es **éticamente limpio en lo grave** (sin urgencia falsa, sin «most popular» inventado, sin barra sembrada, custom permitido, anonimato posible) y **débil en lo fino**: el ancla funciona pero no se explica, el preset preseleccionado decide por el donante sin decirlo, el custom queda enterrado tras el campo de nombre, los botones dicen «$» cuando se paga en USDT con decimales identificativos encima, y la frase sobre la meta es defensiva y además falsa en cuanto haya un donante. **Termómetro hoy: no.** Con 0 donaciones, 52 pageviews y ningún coste documentado, cualquier meta sería un número inventado con una barra encima; el termómetro solo se vuelve honesto cuando exista una meta real, fechada y con destino definido (condiciones abajo). Mientras tanto, el copy debe vender *mantenimiento verificable*, no progreso hacia nada.

## Evidencia (repo, 2026-12-22)

- Presets `site/index.html:70-74`: **$3 / $5 / $10 / $25**, con **$5 preseleccionado** (`aria-pressed="true"` y `let amount = "5"` en `site/app.js:1073`). Grupo etiquetado «Donation amount in USDT», pero los botones muestran solo «$N».
- Custom `site/index.html:78-79`: entero, mín. 1, máx. 10.000 USDT, placeholder «e.g. 7» — pero va **después** del campo «Public name for the donors wall» (líneas 75-77), es decir, la opción de importe libre es menos visible que la de publicar tu nombre.
- Flujo de importe exacto (`app.js:1105-1127`): con nombre, el importe lleva decimales identificativos (sufijo) y caduca en **24 horas** («Send exactly X USDT within 24 hours…»). El total real enviado es preset + decimales, y las comisiones de red/exchange van aparte: nada de esto se dice antes de pulsar.
- Meta/termómetro: no hay meta ni barra. Hay una frase defensiva (`index.html:69`): «No live total or progress bar is shown here, so we won't claim a goal is partly funded — every contribution simply helps cover maintenance. Donations are voluntary and irreversible.» Pero `app.js:1167` sí muestra «Total received: X USDT in N donation(s)» en cuanto hay donantes: la frase se vuelve falsa con la primera donación (ya señalado en el informe 02).
- Muro: oculto con 0 donantes (`app.js:1160`); cuando exista, lista nombre + importe exacto + total. Orden y bandas: decisión previa en `data/DONACIONES-DECISION.md` §5 — termómetro solo desde ~20 % o 3 donantes, hitos 25/50/75/100, orden cronológico, máx. 3 bandas del mismo tamaño, anonimato por defecto. Esa decisión sigue siendo correcta; este informe la convierte en copy y en condiciones.
- Ancla vecina: patrocinio «29 USDT for 30 days» (`site/sponsor/index.html`). El preset alto de donación (25) queda a 4 USDT del patrocinio sin beneficio alguno: quien compare puede leer 25 como «casi patrocinio sin nada» o, al revés, el 29 hace que 25 parezca razonable. Hoy ninguna página explica la diferencia junto al preset.
- `/about/` y `/sponsor/`: dirección pelada sin presets ni importes sugeridos («in any amount» en sponsor). Sin ancla, el importe por defecto que imagina el visitante tiende a ser el mínimo que se le ocurra; son dos superficies donde el anclaje ni siquiera existe.
- Lede actual (`index.html:68`): «If it saved you from a surprise bill or a dead free tier, you can chip in toward keeping the dataset verified and the daily change checks running.» Reciprocidad basada en valor recibido, sin culpa ni pérdida: es la parte mejor escrita del bloque y no hay que tocar su idea, solo pulirla.

## Análisis de anclaje (qué hace la escalera 3/5/10/25)

1. **La escalera en sí es defendible.** Saltos ~×1,7 / ×2 / ×2,5: el 25 actúa de ancla alta y hace que el 10 parezca «moderado» (efecto compromiso: se elige el del medio-alto), el 3 pone suelo sin ser calderilla. No hay señuelo (ningún preset dominado ni «tachado»), no hay etiqueta «most popular» sin datos que la respalden — con 0 donaciones sería mentira — y el custom existe. Anclar con opciones reales y salida libre no es manipulación; es dar una referencia a quien no sabe cuánto es «normal». Sin referencia, la mayoría no dona «lo que quiere»: dona nada, por no saber.
2. **El problema es la preselección silenciosa.** El $5 marcado de fábrica es una recomendación implícita que no se presenta como tal. Dos salidas honestas: (a) mantenerlo y decirlo («$5 is the amount most people start with» — **solo cuando sea verdad medible**, hoy no), o (b) mantenerlo como simple valor inicial del campo de envío sin destacarlo como elección del usuario, o (c) quitar la preselección y exigir un toque. Con el flujo actual (el importe a enviar se muestra siempre), (c) añade fricción y un estado «sin importe» que hay que diseñar; (b) es el mínimo cambio honesto. Lo que no vale es que el botón parezca ya pulsado por ti.
3. **El suelo de 3 frente al mínimo de 1.** El preset más bajo (3) sugiere que 1–2 USDT es «poco», aunque el custom lo acepta desde 1 y la decisión previa fijó presets desde 3 por comisiones de exchange y sufijo. Si el motivo es técnico, se puede decir sin avergonzar: «Amounts under 3 USDT often get eaten by exchange fees» — solo si es cierto para los exchanges habituales; si no se ha comprobado, no se escribe. Nunca copy que haga sentir tacaño a quien da 1: con 52 pageviews, un donante de 1 vale más como prueba que 0 donantes de 5.
4. **«$» ≠ USDT.** Los botones dicen $3…$25 y el envío es «5 USDT» + decimales. USDT ≈ dólar, pero no es dólar: hay riesgo de depeg, y el importe exacto final (5.001234) no es el del botón. Etiquetar los presets «3 USDT» cuesta cero y elimina una sorpresa en el momento de firmar en la wallet, que es donde se abandona.
5. **El custom enterrado es anclaje por omisión.** Orden actual: presets → nombre público → custom → botón. Quien quiere dar 7 tiene que pasar por encima de «publica tu nombre». El orden honesto es presets + custom juntos (misma fila o inmediatamente debajo, mismo peso visual) y el nombre después, como paso opcional. Si el custom se ve menos, la escalera deja de ser referencia y pasa a ser embudo.
6. **La caducidad de 24 h suena a urgencia.** Es operativa (el sufijo caduca), pero redactada como cuenta atrás («within 24 hours») imita el patrón de presión que el resto del bloque evita. Debe decirse que caduca el *código*, no la oportunidad de donar, y que se puede pedir otro o donar anónimo cuando sea.
7. **Publicar importe exacto junto al nombre crea ranking.** Nombre + cifra exacta + total convierte el muro en tabla de estatus y castiga al donante pequeño que sí quiere nombre. La decisión previa (bandas, cronológico, mismo tamaño) lo mitiga; el copy debe ofrecer la elección *antes* de pagar: nombre con importe, nombre sin importe, o anónimo. Hoy esa elección no se explica en ninguna parte.

## Termómetro de meta: ética y condiciones

Un termómetro es honesto solo si las cuatro cosas que afirma son verdad: existe una meta, el numerador es real y actual, el denominador no se mueve, y se sabe qué pasa si se supera o no se llega. Hoy fallan la primera y la cuarta: no hay costes documentados (el hosting es gratuito, el bot corre en free tiers — es literalmente el producto) y no hay destino definido para un excedente. Poner «Meta: 100 USDT» porque suena bien sería fabricar una necesidad; sembrar la barra con un 20 % inicial (endowed progress) o con donaciones propias sin declarar sería directamente engaño, y en un sitio cuyo activo es «verified», un solo donante que lo detecte cuesta más que todas las donaciones juntas.

Condiciones para encenderlo (todas, no algunas):

1. **Meta con base escrita**: qué cubre, en qué periodo, con qué números de Alain (p. ej. dominio, una herramienta de pago, horas — lo que sea, pero suyo y comprobable). Sin eso, no hay denominador.
2. **Umbral de arranque** según la decisión previa: no mostrar barra hasta ~20 % o 3 donantes; antes, solo total y número de donantes cuando existan (o nada, como ahora). Una barra al 2 % no motiva: certifica que nadie dona.
3. **Numerador fechado y reconciliable**: «X USDT from N donations · updated <fecha>», con el total saliendo del mismo sistema que el muro. Nada de «live» si se actualiza a mano.
4. **Denominador fijo y destino del excedente declarado antes de pedir**: qué pasa al pasar del 100 % (se cierra, se traslada al periodo siguiente, se dona el exceso…) y qué pasa si no se llega (el proyecto sigue igual / se recorta qué). Si no llegar no tiene consecuencia, la meta es decorativa y debe decirse que es orientativa.
5. **Sin reinicio silencioso**: si la meta es mensual y las donaciones son puntuales, el termómetro que vuelve a cero cada mes fabrica urgencia recurrente. Mejor hito acumulativo sin fecha («first 100 USDT of maintenance») que meta mensual con cuenta atrás, salvo que haya coste mensual real que lo justifique.
6. **Sin presión social en el copy**: nada de «only X left», «be the one who closes it», nombres de quien no donó, ni cuenta atrás. El termómetro informa; no empuja.

Mientras no se cumplan: la frase defensiva actual se sustituye por una afirmación positiva y verdadera (abajo), y el total, cuando exista, se muestra sin barra y sin porcentaje.

## Copy propuesto (inglés, listo para pegar; sin cifras inventadas)

Lede (sustituye a `index.html:68-69`, mantiene la idea de reciprocidad y elimina la frase defensiva):

> FreeQuota is open source and free, with no paywall. If it saved you from a surprise bill or a dead free tier, you can chip in toward keeping the dataset verified and the daily change checks running. Donations are voluntary, one-off and irreversible, and they don't buy ranking, inclusion or faster verification.

Presets y custom (etiquetas y orden; el custom sube junto a los presets):

> [3 USDT] [5 USDT] [10 USDT] [25 USDT] [Other amount…]
> Any whole amount from 1 USDT works. The presets are just a reference — give less, give more, or don't give at all; the data stays free either way.

Nombre y muro (elección informada antes de pagar):

> Public name for the donors wall (optional). Leave it blank to stay anonymous — anonymous donations count exactly the same.

Importe exacto y caducidad (sustituye a `index.html:82` y al mensaje de `app.js:1123`):

> With a name, we give you an exact amount whose decimals identify your donation, so it can be added to the wall automatically. The identifying code expires after 24 hours — if it does, just request a new one, or send any amount anonymously at any time. Network and exchange fees are charged on top by your wallet or exchange.

> Send exactly X USDT (the decimals identify you) whenever you're ready in the next 24 hours. After that the code expires; requesting a new one takes seconds.

Total sin termómetro (cuando haya donantes; sustituye al «Total received» pelado de `app.js:1167`):

> X USDT received so far from N donation(s). Thank you — this goes to maintenance, and the dataset stays free for everyone.

Primer donante (solo con sí de Alain, ver abajo; convierte el cero en hecho, no en escasez fabricada):

> No donations yet. The first name on this wall will be the first, not one of many.

Plantilla de termómetro (solo cuando se cumplan las 6 condiciones; los corchetes los rellena Alain con números reales):

> Goal: [N] USDT to cover [qué, periodo]. Raised: [X] USDT from [N] donations (updated [fecha]). If we pass the goal, [destino del excedente]. If we don't reach it, [consecuencia real o «nothing changes — FreeQuota stays free»].

Lo que el copy evita a propósito: «coffee» (trivializa y en cripto suena a plantilla de Ko-fi), «support us or we shut down» (amenaza sin base), «join N supporters» con N=0, «most popular», importes tachados, equivalencias inventadas («5 USDT = re-verificar 100 servicios» sin coste por servicio medido), y cualquier mención a la situación personal del mantenedor.

## Arreglos seguros (sin gastar, sin publicar nada nuevo, sin inventar)

| # | Arreglo | Impacto | Esfuerzo |
|---|---|---|---|
| 1 | Presets etiquetados «3/5/10/25 USDT» en vez de «$», y frase «presets are just a reference…» junto a ellos. | Medio | Bajo (copy) |
| 2 | Custom junto a los presets, antes del campo de nombre, mismo peso visual; nombre pasa a paso opcional posterior. | Medio-alto | Bajo (orden HTML) |
| 3 | Sustituir la frase defensiva de la meta por el lede propuesto (verdadero también cuando haya total). | Medio | Bajo (copy) |
| 4 | Copy de caducidad sin presión + aviso de comisiones aparte, antes de pulsar «Get my exact amount». | Medio | Bajo (copy) |
| 5 | Preselección del 5: o se quita, o se presenta como valor inicial y no como elección ya hecha (sin «most popular» hasta que haya datos). | Medio | Bajo |
| 6 | Total con contexto («received so far from N donation(s)… dataset stays free») y sin porcentaje mientras no haya meta real. | Bajo-medio | Bajo (copy) |
| 7 | `/about/` y `/sponsor/`: enlazar a `/#support` en vez de dirección pelada, para que el ancla y el copy existan en una sola superficie (coincide con informe 02, punto 6). Aclarar en sponsor que 25 de donación ≠ 29 de patrocinio: la donación no da colocación. | Medio | Bajo |
| 8 | Elección de visibilidad (nombre+importe / nombre sin importe / anónimo) explicada antes de pagar, acorde a las bandas de la decisión previa. | Medio | Medio (copy + muro) |

Nota de medición: con 52 pageviews no hay A/B posible ni falta que hace. Cuando haya tráfico, lo que se mide es clic en preset vs custom y abandono tras ver el importe exacto, no «conversión» a secas; hasta entonces, cualquier afirmación de qué importe «funciona» sería inventada.

## Necesita sí de Alain

- **Meta con cifra y base** (qué cubre, periodo, destino del excedente): sin sus números reales no hay termómetro; este informe no propone la cifra.
- **Escalera de presets**: mantener 3/5/10/25 o cambiarla (p. ej. bajar el suelo a 1–2 como preset, o subir el ancla a 50). Es su precio de referencia; el análisis dice que la actual es defendible, no que sea la suya.
- **Preselección**: quitarla o dejar el 5 como valor inicial declarado.
- **Framing de primer donante** («No donations yet…»): honesto, pero es tono público; sin su sí, copy neutro.
- **Publicar importes en el muro** (exactos, por bandas o sin importe): afecta a la privacidad de donantes futuros y al estatus que se vende.
- **Equivalencias importe→trabajo** («X USDT cubre Y»): solo con coste o tiempo medidos por él.

## Lo que no hacer

Termómetro sin meta real o con denominador móvil, barra sembrada o donaciones propias sin declarar, «most popular»/«N supporters» sin datos, cuenta atrás o «only X left», culpa o amenaza de cierre, equivalencias inventadas, custom escondido para forzar la escalera, y bajar el aviso de red/irreversibilidad/comisiones para «suavizar» el importe: ese aviso, junto al importe exacto, es lo que hace creíble todo lo demás.
