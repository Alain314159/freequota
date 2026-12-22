# 01 — Auditoría de fricción UX de donación (home / support)

Fecha: 2026-12-22 · Alcance: solo lectura de `site/index.html`, `site/app.js`,
`site/styles.css`, `site/about/`, `site/sponsor/`, `site/es/`, una ficha de
servicio de muestra y la home en vivo (https://freequota.pages.dev/, texto
extraído; sin navegador en vivo, sin capturas). Skills usadas:
`landing-page-conversion-audit`, `checkout-ux`, `ux-audit`.
Sin editar código, sin gastar, sin publicar/contactar.

## Veredicto

Con **52 pageviews y 0 donaciones no hay señal estadística** para culpar al
formulario: por debajo de ~1.000 sesiones / ~30 conversiones no se separa
problema de ruido. El cuello principal hoy es tráfico/intención, no UX.
Dicho eso, el flujo tiene fricción real y barata de quitar, concentrada en
tres sitios: **(1) encontrar el ask, (2) entender que hay dos caminos
(anónimo vs. con nombre) y cuál es obligatorio, (3) ejecutar el pago en
móvil copiando dirección e importe por separado a otra app, en una sola
red (USDT BEP-20)**. No rediseñar ni hacer A/B con este tráfico: aplicar
los arreglos seguros de abajo y medir el funnel, que hoy es invisible.

## Evidencia (qué se observó)

### Descubrimiento: el ask está lejos del momento de valor
- En la home, `#support` va **después de la rejilla de servicios**
  (`site/index.html`, sección `support` tras `grid`/`tablewrap`); la rejilla
  renderiza 60 tarjetas por página (`PAGE_SIZE = 60`, `site/app.js:7`).
  Quien no usa el enlace de navegación tiene que pasar 60 tarjetas.
- El único atajo es el pill `♥ Support` en `.site-nav`, que en el DOM va
  **después** de título, subtítulo, meta y todos los controles (buscador,
  2 toggles, 2 selects, 2 botones). Por orden del DOM es probable que en
  móvil (390×844) quede bajo el primer viewport; no medido con captura.
- Fuera de la home casi no hay ask de donación: de 687 HTML en `site/`,
  solo 3 contienen `#support` (la home, `data/index.html` y un falso
  positivo externo en una ficha). 682 enlazan a `/sponsor/` en el pie, pero
  eso es patrocinio de 29 USDT para negocios, no donación. Las fichas de
  servicio, `/best/`, `/changes/` — donde el usuario recibe el valor — no
  piden donación; solo el pie genérico.
- `site/es/index.html` no tiene bloque de apoyo: solo «Patrocinar» en el pie.
- `about/` y `sponsor/` muestran la dirección en crudo, **sin botón de
  copiar, sin presets, sin importe**: copiar a mano 42 caracteres.

### El formulario: dos caminos presentados como un solo trámite
Orden actual en `site/index.html` (`#support`): lede → párrafo de meta
(«No live total or progress bar is shown here…») → presets $3/$5/$10/$25 →
nombre público → importe personalizado → botón primario «Get my exact
amount» → «Send 5 USDT to:» → nota que explica anónimo vs. nombre →
dirección → [Copy address] [Copy amount] [⭐ Star on GitHub] → aviso de red
→ claim por tx-hash (plegado, bien) → muro (oculto si vacío, bien).

- **El botón primario no dona**: llama a `POST /api/pledge`
  (`site/app.js`, `bindSupport`) para obtener un importe exacto con
  decimales identificativos. Quien quiere simplemente enviar 5 USDT debe
  deducir que puede saltárselo; la frase que lo aclara («Anonymous? Just
  send any amount») está en letra pequeña **debajo** de «Send … to:».
- **Nombre antes que importe personalizado**: el campo de nombre separa los
  presets del importe libre, rompiendo el grupo «cuánto» y sugiriendo que
  el nombre es un paso obligatorio (solo dice «optional» en la etiqueta).
- **Estado inconsistente**: teclear un importe personalizado no desmarca el
  preset (`aria-pressed` sigue en $5 mientras se muestra otro importe;
  `customIn` solo limpia `exactAmount`). Y tras un pledge, cambiar el
  importe personalizado limpia el importe exacto pero **no el mensaje**
  «Send exactly X USDT within 24 hours» de `#copy-status`: la pantalla
  puede decir dos importes distintos a la vez.
- Presets etiquetados con `$` pero la moneda es USDT; mínimo incoherente:
  preset menor $3, personalizado desde 1.
- **Sin persistencia**: `exactAmount` y el nombre viven en memoria; recargar
  (o que el móvil mate la pestaña al cambiar a la wallet) pierde el importe
  exacto y su plazo de 24 h, sin forma de recuperarlo salvo claim por hash.
- **Sin confirmación ni siguientes pasos**: tras copiar no hay «1-2-3» ni
  estado «esperando tu transacción»; el donante envía a ciegas y debe
  confiar en que aparecerá en el muro. El claim exige cazar el tx-hash.

### Ejecutar el pago: la fricción dura es la red única y el copia-pega
- Solo **USDT en BNB Smart Chain (BEP-20)**. Es la decisión vigente
  (`data/DONACIONES-DECISION.md`: rail único al lanzar) y no se cuestiona
  aquí, pero en UX significa: quien tenga USDT en Tron/Ethereum/exchange
  debe convertir/retirar antes de donar, con mínimos y comisiones de
  retirada que pueden comerse un preset de $3 — nada de esto se avisa.
- Tampoco se avisa de que desde wallet propia hace falta **BNB para gas**:
  sorpresa típica al confirmar, con el importe exacto ya comprometido.
- El aviso «other networks/assets will be lost» va **después** de la
  dirección y de los botones de copiar, cuando ya se copió. Además es más
  tajante que la propia decisión interna, que pide un aviso veraz (en otra
  red EVM la misma dirección es recuperable si se controlan las claves;
  `data/DONACIONES-DECISION.md` §7). Miedo + «irreversible» repetido en el
  lede sin contrapeso de confianza.
- **Sin QR ni deep link**: en móvil el flujo mínimo anónimo es ~8 pasos
  (encontrar support → importe → copiar dirección → abrir wallet → elegir
  USDT/BEP-20 → pegar → teclear importe → confirmar/gas), y «Copy amount»
  **sobrescribe** la dirección en el portapapeles: hay que volver a la web
  entre pegar dirección y pegar importe. La decisión interna ya contemplaba
  QR solo-dirección + deep link como ayuda (§5); no está implementado.
- Dirección en crudo sin trocear ni huella corta verificable
  (p. ej. `0xBFb1…4372` junto a un QR) para comprobar de un vistazo que el
  pegado no fue alterado.

### Confianza y motivación en el momento de pagar
- El párrafo `support-goal` gasta el sitio más valioso en defenderse
  («won't claim a goal is partly funded») en vez de decir qué paga una
  donación (dominio, bot, horas de verificación) con cifras concretas.
  Sin meta, sin coste, sin quién lo mantiene junto al botón.
- Cero prueba social visible: el muro se oculta vacío (correcto según
  decisión interna), pero tampoco hay «sé la primera persona», ni estrellas
  de GitHub, ni «628 servicios verificados» junto al ask.
- «⭐ Star on GitHub» compite en la misma fila que copiar dirección/importe:
  una salida gratis justo en el momento de pago. Útil como alternativa,
  pero no al mismo nivel visual que la acción de donar.

### Medición: el funnel no existe
- `site/app.js` solo emite `pageview` y `search_zero` (`sendEvent`).
  No hay eventos de ver `#support`, clic en Support, preset, pledge,
  copiar dirección/importe ni claim. Con 0 donaciones no se sabe si nadie
  llegó, nadie copió o nadie completó en la wallet. Sin esto, cualquier
  cambio de UX es a ciegas.

### Lo que ya está bien (no tocar)
- Dirección e importe visibles sin formulario ni cuenta; donación anónima
  posible sin pledge; funciona sin JS para lo esencial (dirección estática
  en HTML); `bindSupport` no espera a descargar el dataset (680 KB).
- Targets táctiles 44–48 px, `aria-pressed` en presets, `aria-live` en el
  estado de copia, `inputmode="numeric"`, claim plegado en `<details>`,
  fallback de copia manual, aviso de red destacado con fondo de alerta.
- Preset por defecto $5 preseleccionado: el camino anónimo no exige elegir.

## Arreglos seguros e implementables (sin decisión nueva de Alain)

Ordenados por impacto esperado / esfuerzo (S < 1 h, M = medio día).
Ninguno gasta, crea cuentas, cambia de red ni de política; todos son
reversibles. Publicarlos sí requiere su sí, como todo despliegue.

| # | Arreglo | Impacto | Esfuerzo |
|---|---|---|---|
| 1 | **Separar los dos caminos en el copy**: titular el bloque como dos opciones —«Donar ahora (anónimo): envía X a esta dirección» y «¿Quieres salir en el muro? Pide tu importe exacto»— y bajar «Get my exact amount» a secundario o moverlo junto al campo de nombre. La nota de anonimato, arriba, no bajo «Send to:». | Alto | S |
| 2 | **Medir el funnel** con eventos agregados ya existentes (`sendEvent`, sin cookies/PII): `support_view` (IntersectionObserver), `support_click`, `preset`, `pledge_ok/fail`, `copy_address`, `copy_amount`, `claim_ok/fail`. | Alto (habilita todo lo demás) | S–M |
| 3 | **Aviso de red antes de copiar** y veraz: mover `support-warning` encima de la dirección; texto tipo «Solo USDT en BNB Smart Chain (BEP-20). En otra red EVM podría recuperarse, en Tron u otra no: comprueba la red antes de enviar» + «desde tu wallet necesitarás un poco de BNB para la comisión». | Alto | S |
| 4 | **Corregir estados inconsistentes**: al teclear importe libre, desmarcar presets; al cambiar importe tras pledge, limpiar también el mensaje de estado; etiquetar presets «3 USDT» en vez de «$3» (o «$3 en USDT»). | Medio | S |
| 5 | **Orden del formulario**: presets + importe libre juntos; nombre después, dentro del sub-bloque «muro de donantes (opcional)». | Medio | S |
| 6 | **Persistir el pledge** en `localStorage` (importe exacto, nombre, caducidad) y restaurarlo al volver, con cuenta atrás o «válido hasta…». Evita perderlo al cambiar a la wallet. | Medio | S–M |
| 7 | **Botón de copiar en `about/` y `sponsor/`** reutilizando el patrón de la home; en sponsor, separar visualmente donación de patrocinio. | Medio | S |
| 8 | **Siguientes pasos tras copiar**: al copiar dirección, mostrar «1. Abre tu wallet · 2. USDT en BNB Smart Chain · 3. Pega dirección e importe exacto» en el `aria-live` existente. Y bajar «Star on GitHub» a enlace de texto bajo los botones. | Medio | S |
| 9 | **Huella corta junto a la dirección** (`0xBFb1…4372`) para verificar el pegado de un vistazo. | Bajo | S |

## Necesita sí de Alain (decisión, no solo implementación)

1. **Prominencia del ask**: subir `#support` o un mini-bloque de donación a
   fichas de servicio / `/best/` / `/changes/` y/o enlace «♥ Support» en el
   pie de las 687 páginas; bloque de apoyo en `site/es/`. Es la palanca de
   descubrimiento mayor, pero cambia el tono del sitio: su llamada.
2. **QR y/o deep link de wallet** (QR solo-dirección vendorizado, sin API
   externa, como ya decidió `DONACIONES-DECISION.md` §5; deep link tipo
   EIP-681/MetaMask sabiendo que Trust Wallet ignora importe/token).
   Implementable sin gasto, pero hay que probar en teléfono real qué
   wallets lo honran antes de prometerlo.
3. **Meta/costes concretos** en el copy («X USDT = un mes de…»): hacen
   falta sus cifras reales y decidir si se publica una meta; hoy el texto
   dice explícitamente que no hay meta, cambiarlo es decisión suya.
4. **«Sé la primera persona» / prueba social** con el muro vacío, y si se
   muestra el conteo de estrellas de GitHub junto al ask.
5. **Importes preset** (¿$3 es viable tras comisiones de retirada de
   exchange? ¿subir el suelo a 5?) y si el mínimo libre sigue en 1.
6. **Añadir redes/monedas** (Tron, Ethereum, BTC/Lightning…): fuera de este
   informe; la decisión vigente es rail único hasta demanda medida. Solo
   anotado como la fricción de fondo que la UX no puede quitar.
7. **Cualquier publicación** de los arreglos de arriba y la prueba real de
   donación pequeña que sigue pendiente según memoria del proyecto.

## No comprobado

- Render real en móvil/escritorio (sin navegador en vivo en esta revisión):
  posiciones «bajo el fold» inferidas del orden del DOM y del CSS, no de
  capturas. Device split y fuente de tráfico: no disponibles; si el tráfico
  viene de GitHub, el README ya trae dirección sin copiar (línea 22-23) y
  `FUNDING.yml` apunta a `/#support`, coherente con el flujo auditado.
- Que el Worker de pledge/claim responda hoy: no se llamó a la API (sin
  crear pledges de prueba sin sí). El código de cliente degrada bien si
  falla: deja donar a la dirección y reclamar por hash.
