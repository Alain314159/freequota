# 03 — Donación USDT BEP-20: barreras de conversión y alternativas sin KYC/cuentas

Revisor 03/50 · 2026-12-22 · Solo informe: sin código, sin gasto, sin publicar/contactar.

## Veredicto en una línea

El rail elegido es el correcto (BEP-20 es hoy la salida USDT más barata de
exchange y el sistema ya funciona sin cuentas ni custodia), pero la
conversión está estrangulada antes del rail: 52 pageviews, presets por
debajo del mínimo de retiro de Binance, cero QR/deep-link, sufijo exacto
como paso obligatorio para tener nombre y un aviso de «se pierde» que
asusta y no es exacto. Multi-red ayuda, pero es la palanca nº 3, no la nº 1.

## Estado verificado hoy (en vivo + repo)

- Sitio: bloque `#support` solo en la home EN (`site/index.html:66-102`):
  presets $3/$5/$10/$25 (defecto $5), nombre opcional, importe custom entero
  ≥1, botón «Get my exact amount», dirección con copiar dirección/importe,
  aviso BEP-20, reclamo por tx-hash plegado, muro oculto si no hay donantes
  con nombre. La home ES no tiene bloque de apoyo (0 menciones
  support/donat/USDT en `site/es/index.html`).
- `/about/`, `/sponsor/` (29 USDT/30 días, «abre un issue y luego paga») y
  README: dirección estática en texto, sin copiar, sin QR, sin pledge.
  Verificado en vivo en https://freequota.pages.dev/sponsor/ — coincide con
  el repo, misma dirección `0xBFb1…4372`.
- Worker en vivo (`free-tier-radar-donations…workers.dev`, URL en
  `site/app.js:9`): raíz OK con endpoints pledge/claim/donors/health/event/
  stats/badge; `/api/donors` = `{"donors":[],"total_usdt":"0.000000",
  "donations":0}`; `/api/stats` = 52 pageviews totales, 2 hoy, todo a `/`.
- ⚠️ `/api/health` devolvió `last_poll` de 2026-12-22 17:30 America/Havana,
  ~1 h antes de esta revisión, con cron `*/5` en `worker/wrangler.toml`.
  Puede ser caché de la lectura, pero si es literal el sondeo lleva ~1 h
  parado. Importa: `poll()` salta el cursor si el hueco supera 9.000
  bloques (~1 h en BSC) para no chocar con la historia podada de PublicNode,
  así que una caída de esa duración ya puede dejar donaciones anónimas
  fuera del muro/total (el reclamo por hash solo rescata a quien reclama).
- Worker (repo): sondeo cada 5 min, `eth_getLogs` en PublicNode keyless +
  cabeza/recibos en dataseed, 30 confirmaciones, pledge con sufijo de 4
  dígitos en decimales 3–6 (`5.001234`), match tolerante a comisión de
  exchange en céntimos exactos hasta 0,10, gracia 72 h tras caducar a las
  24 h, cuarentena 30 días, topes 5 pledges/h por IP hasheada y 200/día.
  Sin claves en servidor, sin custodia: el diseño de
  `data/DONACIONES-DECISION.md` y `data/DONACIONES-SIN-CUENTAS.md` está
  implementado tal cual. No hay QR ni deep-link en site/worker/gen_pages
  (grep sin resultados) y `.github/FUNDING.yml` solo enlaza a `/#support`.
- Turnstile: el worker lo exige solo si existe `TURNSTILE_SECRET`, pero el
  front no envía token ni hay widget. O el secreto no está puesto (sin esa
  protección, solo rate-limit) o el pledge está roto en producción. Hay que
  confirmar cuál de las dos sin exponer el valor.

## Barreras, en orden de impacto probable

1. **Tráfico, no rail.** 52 pageviews y 0 donaciones: incluso al 2 % de
   conversión serían ~1 donante. Ninguna mejora de pago compensa la falta
   de visitas; esto acota todo lo demás y desaconseja ingeniería multi-red
   grande antes de tener señal de demanda.
2. **Presets contra mínimos de exchange.** Binance (19-dic-2026): retiro
   USDT BEP-20 comisión 0,01 y **mínimo 5 USDT**; Polygon 0,03/mín 3;
   Arbitrum 0,20/mín 3; ERC-20 0,40/mín 5; TRC-20 2,00/mín 5. Es decir, el
   preset de $3 y el «custom min 1» son imposibles desde Binance, y $5 va
   justo al mínimo. Bybit es peor en BEP-20 (0,15, mín 10). El donante de
   exchange —probablemente el mayoritario— choca con un error de su
   exchange que atribuirá a FreeQuota. Fuentes abajo.
3. **Una sola red = «no tengo eso».** Quien guarda USDT en Tron/Ethereum/
   Solana o USDC en Base tiene que hacer swap/puente/retiro extra para
   donar 5 USDT: no lo hace. BEP-20 además exige tener BNB para gas si paga
   desde wallet propia (el coste de red es ~0,001–0,0015 $, el problema es
   *tener* BNB, no el importe).
4. **Fricción del sufijo y del copiar-pegar.** Nombre en el muro = pedir
   pledge + teclear `5.001234` exacto en 24 h en otra app; algunos
   exchanges limitan decimales al retirar (sin verificar por exchange) y
   redondear rompe el match (queda el reclamo por hash, que es más
   fricción). Dirección de 42 caracteres sin QR ni deep-link: en escritorio
   obliga a teclear/copiar a mano hacia el móvil; en móvil, a cambiar de
   app y pegar sin verificación visual (sin huella inicio/fin destacada).
5. **Confianza.** Muro vacío oculto + sin total/meta visible (decisión
   consciente, pero deja cero prueba social), misma dirección para
   donación y sponsor, sin política de reembolso, y el pledge llama a un
   `*.workers.dev` con nombre ajeno («tienda-…») visible en red/CSP. El
   aviso «other networks/assets will be lost» asusta y es inexacto para
   redes EVM: USDT enviado a la misma dirección en otra red EVM es
   recuperable si se controla la clave (decisión ya anotada en
   DONACIONES-DECISION.md §7 y no aplicada en el copy).
6. **Sin feedback.** Sondeo 5 min + 30 confirmaciones y ningún recibo:
   el donante no sabe si llegó hasta ver (o no) el muro. Sin analítica del
   embudo (ver bloque → copiar → pledge → donación) no se puede saber qué
   barrera mata: `/api/event` solo cuenta pageview/search.

## Alternativas sin KYC ni cuentas nuevas

| Opción | Qué desbloquea | Coste donante | Esfuerzo/riesgo | Veredicto |
|---|---|---|---|---|
| **Quedarse BEP-20 y arreglar UX** (abajo) | La mayoría del embudo actual | 0,01 exchange / ~0,001 red | Horas | **Hacer primero** |
| **+ Polygon USDT** (misma dirección EVM si Alain controla la clave) | Donantes Polygon; mín 3 en Binance hace viable el preset $3 | 0,03 exchange / ~0,0015 red | Reusar sondeo EVM: otro contrato (6 decimales, no 18), otro RPC keyless por verificar, gas POL para barrer, saldos pequeños fragmentados | **Segunda red si se añade una** |
| **+ Tron TRC-20** (dirección distinta, formato T…) | La mayor bolsa de USDT «de calle» | 2,00 y mín 5 en Binance; desde wallet quema ~1,89 $ (3,73 $ a dirección sin USDT previo) sin energía alquilada | Detección no-EVM nueva (TronGrid keyless por verificar), publicar una dirección Tron dedicada —nunca una personal sin sí expreso—, donación de $5 pierde 40 % en comisión | Solo con mínimo sugerido ≥10 y demanda medida |
| **+ Arbitrum/Optimism USDT, USDC en Base/Polygon** | Público dev con L2/USDC | 0,04–0,20 exchange; red <0,002 $ | Cada red = contrato+RPC+gas de barrido+fragmentación | No ahora; Polygon cubre el caso EVM barato |
| **Aceptar ERC-20 sin promocionar** (misma dirección, reclamo manual por hash) | Quien solo tiene Ethereum | 0,40/mín 5 Binance; gas variable | Cero sondeo; barrido con gas ETH puede costar más que donaciones pequeñas | Texto honesto «si ya enviaste por otra red EVM, no se pierde: reclama» en vez de «se pierde» |
| **Solana USDT / TON** | Nicho | 0,70/0,30 Binance; Solana suma ~0,045 $ de cuenta token nueva | Dirección y detección nuevas, TON exige memo | No |
| **BTC / Lightning** | Demanda OSS real | Variable | LN sin cuentas = nodo/canal propio o custodial (KYC); volatilidad y conversión a USDT | No ahora (ya estaba como «futuro por demanda») |
| **Procesadores** (NOWPayments y similares) | Tarjeta/Apple Pay | % + red | Cuenta, riesgo KYC/cierre y custodia: rompe la regla sin cuentas | No, ya decidido |
| **Gift cards** | Quien no tiene cripto | — | Manual, no automatizable, ToS | Solo mención manual si Alain quiere |

Nota multi-red: añadir redes sin medir demanda multiplica superficie
(RPC que se caen, contratos con decimales distintos —BSC USDT 18,
Polygon/Tron 6—, saldos varados sin gas para barrer) para un embudo de
52 visitas. La señal barata: enlace «¿Quieres donar por otra red? Pídela»
a un issue y contar clics/pledges; si nadie pide, no se construye.

## QR y deep-link (sin cuentas, sin API externa)

- Hoy no hay ninguno. Generar el QR en cliente con librería vendorizada
  (nunca API de QR de terceros: puede sustituir la dirección) o SVG
  estático en build para la dirección sola.
- Dos QR con etiquetas claras, como ya decidió DONACIONES-DECISION.md §5:
  (a) **solo dirección** para quien paga desde exchange (los exchanges no
  leen EIP-681); (b) **EIP-681 con importe exacto** para wallet móvil:
  `ethereum:<contrato USDT BSC>@56/transfer?address=<destino>&uint256=<importe×10^18>`
  (ojo: 18 decimales en BSC). El mismo URI como enlace tocable en móvil
  (deep-link) resuelve el caso mismo-dispositivo, donde el QR no sirve.
- Límites reales: MetaMask móvil sí parsea EIP-681 ERC-20 con chainId;
  Trust Wallet (issue abierto en wallet-core, feb-2026) solo rellena la
  dirección e ignora token e importe. Por eso el QR es ayuda, no vía
  principal: mantener copiar importe+dirección y avisar «comprueba que la
  wallet muestra USDT en BNB Smart Chain y el importe exacto antes de
  firmar». Fuentes abajo.

## Importes

- Presets alineados con mínimos: **5 / 10 / 25 / 50** (fuera el $3
  imposible desde Binance; si se añade Polygon con mín 3, el $3 vuelve
  solo para esa red). Custom con mínimo honesto 5 y texto «desde exchange
  el mínimo suele ser 5 USDT».
- Ancla con coste concreto en vez de meta difusa, sin inventar cifras:
  p. ej. «5 USDT ≈ una semana de verificaciones» solo si Alain valida el
  número real; si no, no poner equivalencia.
- Sponsor 29 USDT: coherente con mínimos, pero «issue primero, paga
  después» es fricción; el pledge con sufijo podría identificar el pago
  de sponsor igual que una donación con nombre.

## Orden recomendado (impacto/esfuerzo)

1. **Verificar hoy**: `last_poll` real (¿sondeo caído ~1 h?) y si
   `TURNSTILE_SECRET` está puesto sin front que lo envíe. Esfuerzo mínimo;
   si el sondeo está caído, es el fallo nº 1.
2. **Copy e importes** (horas, sin tocar worker): presets 5/10/25/50,
   mínimo honesto, sinónimos de red («BNB Smart Chain / BSC / BEP-20» tal
   como aparece en exchanges), huella `0xBFb1…4372` para comprobar,
   aviso veraz sobre otras redes EVM + reclamo, bloque también en ES y
   botón copiar en /about/, /sponsor/ y README.
3. **QR + deep-link EIP-681** vendorizados, con las dos variantes y la
   advertencia de comprobación. Impacto medio en escritorio→móvil.
4. **Medir el embudo** con eventos agregados ya existentes (copiar,
   pledge ok/error, clic «otra red») antes de construir multi-red.
5. **Polygon como segunda red** solo si el paso 4 da señal; Tron después
   y solo ≥10, con dirección dedicada aprobada por Alain.

## Qué necesita sí de Alain

- Confirmar que controla la clave de `0xBFb1…4372` y si esa wallet es
  dedicada a FreeQuota (condición para reutilizar la dirección en
  Polygon/ERC-20 y para el copy «recuperable»).
- Aprobar presets 5/10/25/50 y cualquier equivalencia de coste que se
  publique; aprobar publicar una dirección Tron dedicada si se llega ahí.
- Nada de esto gasta, publica ni contacta a nadie por sí solo: son cambios
  de copy/código en el repo que esperan su sí, como manda la pizarra.

## Fuentes

- Binance USDT retiro/mínimos 19-dic-2026 (BEP-20 0,01/mín 5, Polygon
  0,03/mín 3, Arbitrum 0,20, ERC-20 0,40, TRC-20 2,00/mín 5; Bybit
  BEP-20 0,15/mín 10): https://medium.com/@zimson7777/usdt-withdrawal-fees-bep-20-at-1-cent-trc-20-at-2-and-the-network-fee-hiding-behind-both-7748eb8ce0cc
- Coste de red por transferencia 2-dic-2026 (BSC ~0,0015 $, Polygon
  ~0,0015 $, Tron 1,88 $ / 3,81 $ sin USDT previo):
  http://energypriceboard.com/blog/cheapest-way-to-send-usdt-network-fees.html
- EIP-681: MetaMask sí, Trust Wallet ignora token/importe:
  https://www.erc681.org/adoption y
  https://github.Com/trustwallet/wallet-core/issues/4651
- Repo: `site/index.html`, `site/app.js`, `site/sponsor/index.html`,
  `worker/src/index.js`, `worker/src/lib.js`, `worker/wrangler.toml`,
  `data/DONACIONES-DECISION.md`, `data/DONACIONES-SIN-CUENTAS.md`;
  en vivo 2026-12-22: /sponsor/, raíz del worker, `/api/donors`,
  `/api/health`, `/api/stats`.
