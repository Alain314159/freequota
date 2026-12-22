# 25 — Funnel de conversión y auditoría de CTAs

Reviewer 25/50 · 2026-12-22 · Solo lectura: sin código, sin gasto, sin publicar/contactar.
Alcance: home → búsqueda → servicio → donar/patrocinar. Estado de partida
(pizarra): 628 servicios / 462 con free tier, 52 pageviews, 0 donaciones.

## Veredicto en una frase

El funnel de valor funciona (buscar → tarjeta → ficha → oficial), pero el de
dinero está desconectado de él: **la donación vive solo al final de la home,
tras 60 tarjetas, y las 628 fichas de servicio —la landing natural de
búsqueda— no tienen ningún CTA de donación**, solo un enlace «Sponsor» de
footer entre otros seis. Y como la analítica solo mide la home, hoy ni
siquiera se puede ver dónde se pierde la gente.

Con 52 pageviews y 0 donaciones no hay base para hablar de tasas de
conversión: todo lo de abajo es fuga estructural observable en el código y
en las páginas generadas, no estadística.

## Mapa del funnel hoy (evidencia)

| Etapa | Qué hay | CTA de dinero | Fuga |
|---|---|---|---|
| Home (`site/index.html`) | H1 + sub + buscador + 6 controles; nav de categorías **debajo** de los controles (línea 48) con pastilla «♥ Support» → `#support` | Pastilla Support; bloque completo tras los resultados | La pastilla compite tras el buscador y los filtros; en móvil queda fuera del primer pantallazo. No hay enlace a `/sponsor/` en toda la home (0 menciones) |
| Búsqueda (`site/app.js`) | Debounce 150 ms, ranking ES/EN, rescate AND→OR, cap de 60 tarjetas + «Show more» | Ninguno durante ni después de buscar | El momento de valor («encontré lo que buscaba») no tiene ningún ask. Ni al estrechar resultados, ni en el estado vacío/rescate, ni al usar estrella (Mi Stack), comparar o copiar enlace compartido |
| Tarjeta | Título → ficha interna; estrella; checkbox Compare; «official source» y «report an error» externos | Ninguno | La tarjeta no enlaza directo al servicio (bien para el funnel interno), pero tampoco captura gratitud. En vista tabla el nombre sí sale directo al sitio externo, saltándose ficha y donación |
| Ficha de servicio (628 págs.) | Tabla de límites, «Visit X» + fuente oficial, 5 alternativas | Solo «Sponsor» en el footer genérico | **La fuga mayor.** Quien aterriza desde Google en una ficha, lee el límite verificado (valor entregado) y sale por «Visit» sin ver jamás que puede donar. 0 de 628 fichas enlazan a `/#support`; la dirección USDT aparece solo en 3 de 687 páginas HTML (home, `/about/`, `/sponsor/`) |
| Hubs `/best/`, `/alternatives/`, `/compare/`, `/changes/`, `/es/` (59 págs.) | Listados y comparativas generadas | Solo «Sponsor»/«Patrocinar» en footer | Mismo problema: páginas de alta intención (comparar, buscar alternativa a un pago) sin ask de donación ni caja de sponsor contextual |
| Donar (`#support` en home) | Presets $3/5/10/25, nombre opcional, importe custom, «Get my exact amount» (pledge), dirección + Copy address/amount, claim por TXID, muro de donantes | Es el checkout completo | Ver fricciones abajo; además «⭐ Star on GitHub» compite en la misma fila y con el mismo peso visual que copiar la dirección |
| Patrocinar (`/sponsor/`) | 29 USDT/30 días, reglas anti-pay-to-rank claras, dirección en texto plano | Dirección sin botón de copiar; alta = abrir issue público en GitHub y luego enviar | No dice dónde aparece el placement, tamaño, ni cuándo se activa; sin copy, sin importe exacto/referencia, sin alternativa de contacto para quien no quiere un issue público |

Inventario medido sobre `site/` (687 HTML): enlace a `/sponsor/` en 682
páginas pero siempre como footer; `/#support` solo en home y `/data/`;
botón «Copy address» en 1 página; beacon de Cloudflare Web Analytics y
`app.js` solo en la home (1/687).

## Fricciones del checkout de donación

1. **Dos caminos mezclados sin jerarquía.** Anónimo (enviar cualquier
   importe a la dirección) y con nombre (pledge → importe exacto con
   decimales identificativos en 24 h) conviven en el mismo bloque: presets,
   campo de nombre, campo custom, botón primario «Get my exact amount»,
   y recién después la dirección. El botón primario sugiere que el pledge
   es obligatorio; la nota que aclara que no lo es va en letra pequeña
   debajo. Para un donante anónimo impulsivo sobran 4 elementos antes de
   la dirección.
2. **El aviso de red va después de la acción.** «Only USDT on BNB Smart
   Chain (BEP-20); other networks/assets will be lost» está tras los
   botones de copiar. Quien copia y se va a su wallet puede no haberlo
   leído; el copy de «Address copied» sí lo repite (bien), pero el de
   importe no.
3. **Sin QR ni enlace a wallet.** Todo es copiar-pegar dirección e importe
   por separado: dos copias, cambio de app, pegado manual. En móvil —el
   dispositivo probable de quien llega de una búsqueda— es el paso con
   más abandono y más riesgo de error de red.
4. **Prueba social ausente y texto que se contradice.** Con 0 donantes el
   muro se oculta (correcto), pero el párrafo «No live total or progress
   bar is shown here…» ocupa el espacio prime del bloque explicando lo
   que no hay, mientras el código sí muestra total cuando haya donantes.
   Es honestidad bien intencionada que lee como disculpa y enfría el ask.
5. **Presets en `$` para un pago en USDT** y mínimo custom de 1 USDT sin
   explicar comisiones de red: quien tenga USDT en otra red descubre el
   bloqueo al final, no al principio.

## Fricciones del checkout de sponsor

1. **Inventario indefinido:** «sponsored placement is always clearly
   labelled» sin decir dónde (¿home? ¿hub? ¿ficha?), formato ni duración
   de activación. Un negocio no paga 29 USDT por un placement que no
   puede imaginar; la claridad anti-pay-to-rank (excelente y a conservar)
   ocupa más espacio que la oferta.
2. **Alta por issue público de GitHub** como único canal: exige cuenta,
   expone la intención comercial y no genera referencia de pago que
   concilie el envío de 29 USDT con el issue.
3. **Audiencias cruzadas:** la home (usuario final) no menciona sponsor;
   las fichas (donde un negocio listado se ve a sí mismo) solo lo
   mencionan en el footer, sin el gancho contextual «¿es tu servicio?».
   Cada audiencia ve la oferta de la otra, o ninguna.

## Medición: el funnel hoy es invisible

- `sendEvent` solo emite `pageview` (home, al cargar) y `search_zero`.
  El Worker acepta también `search`, pero nadie lo emite: **las búsquedas
  con éxito —la etapa central del funnel— no se cuentan**.
- Las 686 páginas generadas no cargan `app.js` ni el beacon de
  Cloudflare: landings SEO, fichas y `/sponsor/` no aparecen en ninguna
  de las dos capas de analítica descritas en `data/ANALYTICS.md`.
- Cero eventos de intención: clic en Support, preset elegido, pledge
  ok/error, copiar dirección, clic en «Visit», vista de `/sponsor/`.
  Con 0 donaciones no se puede distinguir «nadie vio el bloque» de
  «lo vieron y la wallet frenó».

Sin esto, cualquier cambio de CTA es a ciegas. Es la primera pieza a
arreglar aunque no convierta por sí sola.

## Propuestas ordenadas por impacto/esfuerzo

Todo es propuesta; nada aplicado. Esfuerzo: S = una sesión de edición de
plantilla/texto, M = plantilla + JS/Worker, sin gasto en ningún caso.

| # | Cambio | Dónde | Impacto | Esfuerzo |
|---|---|---|---|---|
| 1 | Caja compacta de apoyo tras la tabla de límites y antes de Alternativas: 1 línea de valor («verificado contra la página oficial el …; si te ahorró una sorpresa, apoya el radar») + enlace a `/#support` + línea para el negocio («¿Es tu servicio? Patrocinio fundacional, sin efecto en el ranking» → `/sponsor/`) | Plantilla de ficha en `scripts/gen_pages.py` → 628 págs. | Alto: pone el ask en la landing SEO y en el momento de valor, y el gancho sponsor frente al negocio listado | S |
| 2 | Misma caja (versión corta) al final de hubs `/best/`, `/alternatives/`, `/compare/` y `/changes/` | `gen_pages.py` | Alto: cubre las otras landings de alta intención | S |
| 3 | Eventos agregados sin PII: `search` (con bucket de nº de resultados), `support_click` con origen (nav/ficha/hub/tras-resultados), `preset`, `pledge_ok/error`, `copy_address`, `outbound_visit`, pageview en páginas generadas (beacon o snippet propio) | `app.js`, plantilla `page()`, lista blanca del Worker | Alto como habilitador: sin esto no hay funnel que optimizar | M |
| 4 | Tira de apoyo en la home tras interacción, no tras 60 tarjetas: visible bajo el título de resultados cuando hay búsqueda/filtro activo o al guardar en Mi Stack/comparar; una línea + enlace a `#support`. Nada de popup ni interstitial | `index.html`/`app.js` | Medio-alto: captura el momento «encontré» sin castigar al que solo explora | M |
| 5 | Reordenar `#support` en dos caminos rotulados: «Anónimo: copia la dirección y envía lo que quieras» (primario) y «Con tu nombre en el muro: importe exacto» (secundario); aviso BEP-20 **antes** de los botones de copiar; «Star on GitHub» degradado a enlace de texto bajo el bloque | `index.html` | Medio: menos pasos percibidos hasta la dirección | S |
| 6 | Subir la nav (con la pastilla Support) por encima de los controles o hacerla pegajosa junto al buscador; añadir «Sponsor» discreto en esa nav para la audiencia negocio que aterrice en home | `index.html`/`styles.css` | Medio-bajo | S |
| 7 | `/sponsor/` vendible sin prometer alcance: definir placement concreto (p. ej. caja etiquetada en home + hub de su categoría, 30 días, activación en X días), botón copiar dirección e importe (29), referencia a incluir en el issue, y métricas honestas (52 pageviews, founding) | `gen_pages.py` (sponsor_body) | Medio: convierte la página de manifiesto en oferta cerrable | S |
| 8 | QR de la dirección (generado en build, sin servicios externos) junto a la dirección en home y `/sponsor/` | Build/`index.html` | Medio en móvil; verificar que codifica solo la dirección, sin importe/red ambiguos | M |
| 9 | Ask en el estado vacío/rescate y en «Recent cuts» de la home: quien ve un recorte que le afecta es el usuario con más motivo para sostener el radar | `app.js` (emptyHtml/changes) | Bajo-medio, casi gratis si se toca lo anterior | S |

Secuencia sugerida con el tráfico actual: 3 (medir) + 1 + 2 (asks donde
aterriza la gente) en el mismo despliegue; después 5 + 7 (checkouts);
4, 6, 8, 9 cuando haya datos de clics que los justifiquen. Con 52
pageviews no cabe A/B testing: cambios secuenciales y lectura de eventos
de intención, no de donaciones.

## Lo que no recomiendo

- Popup/modal de donación, interstitial antes de «Visit», o ask en cada
  tarjeta: quema la confianza que es el activo del directorio y espanta
  justo al usuario que compara.
- Barra de progreso/meta inventada o muro con donantes de ejemplo: el
  texto actual es honesto; el arreglo es acortarlo, no falsearlo.
- Sponsor que altere orden, límites o inclusión: la regla actual de
  `/sponsor/` es correcta y es argumento de venta, no obstáculo.
- Más redes/direcciones de cobro sin decisión expresa: multiplica el
  riesgo de envío a red equivocada; si se añade alguna, que sea con el
  mismo patrón de aviso previo y copia guiada.

## Necesita sí de Alain

- **Todo cambio público de copy/ubicación de CTAs** (propuestas 1, 2, 4–7, 9): nada se ha tocado.
- **Definir el inventario sponsor** (dónde aparece el placement, formato, plazo de activación) y si se ofrece un canal de contacto además del issue público de GitHub: es decisión comercial suya; sin eso la propuesta 7 queda a medias.
- **Ampliar la analítica** a páginas generadas y eventos de intención (propuesta 3): sigue siendo agregada y sin cookies/PII, pero cambia lo que se mide y el texto de privacidad de la home («Visit counts are aggregate only») debe seguir siendo exacto.
- **QR / enlaces a wallet** (propuesta 8) y cualquier red de cobro adicional: toca el flujo de dinero y el riesgo de pérdida por red equivocada.
- Cambiar presets, mínimo o el precio sponsor de 29 USDT: no propuesto aquí; si se toca, es su decisión.
