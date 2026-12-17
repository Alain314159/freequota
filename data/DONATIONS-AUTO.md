# Donaciones automáticas verificadas + muro de agradecimiento — diseño

Free Tier Radar · USDT BEP-20 (BNB Smart Chain) · Cloudflare Pages/Workers/D1/KV/Cron
Investigado 2026-12-17. Solo diseño, sin desplegar.

## Resumen / recomendación

**Sí se puede, a coste $0, sin procesador y sin KYC**, porque la donación ya va
directa a la wallet de Alain: la cadena es la fuente de verdad. Un Worker con
Cron Trigger lee los eventos `Transfer` del contrato USDT hacia la dirección
publicada vía RPC público, los guarda en D1, y la web muestra el muro desde
`/api/donors`. El nombre público se vincula con un **sufijo único de importe**
(p. ej. donar `5.000123` USDT) generado al rellenar el formulario *antes* de
donar; alternativa de respaldo: enviar el hash de la transacción después y el
servidor lo verifica on-chain (un hash solo se puede reclamar una vez).

Las tarjetas de regalo **no** se pueden verificar automáticamente (no hay API
pública de validación; ver §4): quedan manuales o se sustituyen por un
procesador cripto con webhook (Plisio/NOWPayments) si algún día se quiere
checkout alojado, a cambio de comisión y custodia.

---

## 1. Verificación on-chain de USDT BEP-20

Contrato USDT en BSC: `0x55d398326f99059fF775485246999027B3197955` (18 decimales).
Cada transferencia emite `Transfer(address indexed from, address indexed to, uint256 value)`,
topic0 = `0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef`.
Filtrando `eth_getLogs` por contrato + topic0 + topic2 = dirección de Alain se
obtienen **todas** las donaciones, sin indexador ni clave.

| Opción | Coste / free tier (dic 2026) | Límites | Valoración |
|---|---|---|---|
| **RPC público BSC** (`bsc-dataseed.binance.org` y espejos dataseed1-4, `bsc-rpc.publicnode.com`, Ankr público) | $0, sin clave | Sin SLA; `eth_getLogs` suele limitar rango de bloques/respuesta (p. ej. ≤5.000 bloques o tope de resultados según nodo); rate-limit blando por IP | ✅ Suficiente: sondear cada 5 min = 288 llamadas/día. Usar 2-3 endpoints con fallback |
| **BscScan API** | ⚠️ Ya no hay free tier para BSC: la API propia se retiró y pasó a Etherscan API V2, donde BNB Smart Chain es **solo de pago** (desde $49/mes Lite). El free de Etherscan (3 llamadas/s, 100.000/día) excluye BSC, Base, OP y Avalanche | — | ❌ Descartado como ruta gratuita (cambio nov-2025/dic-2026) |
| **Alchemy** (BNB Chain) | Free: 30M compute units/mes, 15 req/s, 5 apps, 5 webhooks | Requiere cuenta/clave | ✅ Mejor respaldo: webhooks de actividad de dirección incluidos en free; eth_getLogs ~cuesta decenas de CU → el sondeo cabe de sobra |
| **Moralis Streams** | Sin free tier desde sep-2026; Starter $149/mes | — | ❌ Caro para esto |
| **QuickNode / Chainstack / Ankr premium** | Trials o desde ~$49/mes; Ankr tiene plan freemium | — | Innecesarios |
| **NodeReal / OKLink / Blockscout** | Exploradores alternativos; APIs con free tiers variables | — | Posible respaldo de lectura, no necesario |

Fuentes: BscScan/Etherscan V2 y BSC de pago
(https://nownodes.io/blog/best-bsc-explorer-in-2026-bscscan-vs-oklink-vs-blockscout/,
https://flexe.io/blog/blockchain-explorers/); Alchemy/Moralis/QuickNode
(https://saaspicks.org/blog/best-blockchain-apis-for-developers/,
https://serpastra.com/blog/best-blockchain-software).

**Confirmaciones:** BSC produce bloque cada ~0,45 s y la finalidad práctica es
rápida; esperar **15-30 confirmaciones (~15 s)** antes de publicar en el muro
elimina reorgs realistas. Con sondeo cada 5 min, en la práctica todo llega ya
confirmado de sobra.

**Trampas a filtrar:** tokens falsos que imitan USDT (solo aceptar el contrato
oficial), transferencias de polvo/spam con nombres en el token (no se muestra
nada que venga del remitente on-chain), y donaciones a otra red (la web ya
advierte: solo BEP-20).

## 2. Vincular nombre público ↔ donación

BEP-20 no tiene memo. Opciones:

1. **Sufijo único de importe (recomendado, antes de donar).** El donante escribe
   su nombre (opcional) y el importe que quiere dar; el Worker genera un código
   de 6 dígitos y le dice: «envía exactamente **5.000123 USDT**». Al detectar un
   `Transfer` cuyo importe termina en ese sufijo dentro de la ventana de validez
   (p. ej. 24 h), se vincula nombre↔tx automáticamente. Ventajas: sin wallet
   conectada, sin firma, funciona desde cualquier exchange/wallet, imposible de
   suplantar sin pagar ese importe exacto (y si alguien lo paga, ha donado).
   Riesgos: el donante redondea o el exchange cobra comisión sobre el importe
   enviado → no casa; por eso existe la vía 2. Colisión de sufijos: con 6
   dígitos y caducidad, despreciable; el Worker no reusa sufijos activos.
2. **Reclamar con hash de transacción (después de donar).** Formulario nombre +
   tx hash; el Worker verifica on-chain que ese hash es un `Transfer` USDT a la
   dirección, con confirmaciones, y que **nadie lo ha reclamado antes** (clave
   única en D1). Suplantación: alguien podría reclamar el hash de otro si lo ve
   en el explorador antes que el donante. Mitigación: solo se acepta reclamo
   dentro de, p. ej., 1 h desde el bloque, y la vía 1 tiene prioridad (si el
   importe casa con un sufijo activo, ese nombre manda). Riesgo residual bajo y
   solo afecta al nombre mostrado, no al dinero.
3. **Firma de mensaje (sign-message).** Prueba perfecta de propiedad de la
   wallet remitente, pero exige conectar wallet (MetaMask/Trust Wallet
   in-app) — fricción alta para donantes casuales y no sirve si donan desde un
   exchange. Descartado como vía principal; posible extra futuro.
4. **Procesador con checkout** (§4): el nombre viaja en el pedido y el webhook
   lo confirma. Cero fricción de vinculación, a cambio de comisión/custodia.

**Moderación y privacidad:**
- Nombre **opcional**; sin nombre → «Anonymous» o solo importe. Nunca se
  publica la dirección completa del donante (como mucho `0x12…ab34` si se quiere).
- Filtro de palabrotas/spam/URLs en el nombre (lista local + regex: sin enlaces,
  máx. 40 caracteres, sin caracteres de control), Turnstile en el formulario,
  y estado `pending_review` si el filtro duda → aprobación manual de Alain con
  un enlace firmado; lo normal se publica solo.
- Importe mínimo para aparecer en el muro (p. ej. ≥1 USDT) contra polvo con
  nombres publicitarios; por debajo se registra pero no se muestra.
- El donante puede pedir retirar su nombre; basta borrar la fila de D1.

## 3. Arquitectura Cloudflare (todo en free tier)

```
Donante ──1. formulario nombre+importe──▶ Worker /api/pledge ──▶ D1 pledges (sufijo, caduca 24h)
   │                                          │ Turnstile + filtro de nombre
   └──2. envía X.000123 USDT (BEP-20)──▶ wallet de Alain
                                              ▲
Cron (*/5 min) ──▶ Worker scheduled ──eth_getLogs──▶ RPC público BSC (fallback Alchemy)
                      │  filtra Transfer→dirección, ≥30 conf., casa sufijo
                      ▼
                   D1 donations (tx_hash único) ──▶ KV cache "donors.json"
Web (Pages) ──GET /api/donors──▶ Worker ──▶ KV (o D1) ──▶ muro de agradecimiento
Reclamo tardío: POST /api/claim {nombre, tx_hash} ──▶ verificación on-chain ──▶ D1
```

**Piezas y límites gratuitos (dic 2026):**

| Pieza | Uso | Free tier | Nuestro consumo |
|---|---|---|---|
| Workers | API + cron | 100.000 req/día, 10 ms CPU/invocación (la espera de red no cuenta), 50 subrequests | Sondeo 288/día + lecturas del muro; CPU sobra (parsear pocos logs) |
| Cron Triggers | Sondeo cada 5 min | 5 por cuenta | 1 |
| D1 | `pledges`, `donations`, `state` (último bloque) | 5M filas leídas/día, 100.000 escritas/día, 5 GB | Ínfimo |
| KV | Caché del muro JSON | 100.000 lecturas/día, 1.000 escrituras/día | Escritura solo cuando entra donación |
| Turnstile | Anti-bot en formularios | Gratis | — |
| Pages | Web actual | Ya en uso | Lee `/api/donors` (mismo dominio vía ruta del Worker o Pages Functions) |

Fuentes de límites: https://devops-daily.com/posts/cloudflare-workers-free-plan-limits-measured,
https://stacksfree.com/blog/free-tier-serverless-cloudflare-workers-vs-deno-deploy-vs-vercel-functions/
(verificados contra docs oficiales de Cloudflare, nov-dic 2026).

**Detalles de implementación:**
- Guardar `last_block` en D1; cada sondeo pide `eth_getLogs` de
  `last_block+1` a `latest-30` (confirmaciones), en trozos si el rango supera
  el límite del nodo. Idempotente: `tx_hash+log_index` único, re-sondear no duplica.
- Fallback de RPC: lista ordenada de 3 endpoints públicos; si todos fallan, el
  siguiente cron reintenta (nada se pierde, la cadena guarda todo).
- `/api/donors` devuelve nombre, importe, fecha y enlace a BscScan de la tx
  (prueba pública), ordenado por fecha o importe; total acumulado y meta
  («X de 100 USDT») para la barra de progreso.
- Anti-abuso: Turnstile, límite por IP (regla de rate-limiting de Cloudflare
  gratis o contador en KV), sufijos que caducan, nombres filtrados.

## 4. Tarjetas de regalo y procesadores

**Tarjetas de regalo (Google Play/Amazon): no automatizables.**
No existe API pública para validar saldo o canjear un código: el canje es
manual en la cuenta del receptor (play.google.com/redeem), el código es
equivalente a efectivo (quien lo tiene, lo canjea; irreversible), está
bloqueado por país y moneda de compra, y los términos de Google prohíben
revenderlo/transferirlo por valor. Pedir códigos por un formulario web crea
riesgo de robo (base de datos de códigos = botín) y de códigos ya usados o de
otra región. Veredicto: si se aceptan, **manual y por canal privado**, nombre
en el muro añadido a mano tras canjear. No construir automatización.
Fuentes: https://support.google.com/googleplay/answer/3422659?hl=en-gb,
https://www.rewordin.com/blog/how-to-buy-google-play-gift-cards-in-bulk.

**Procesadores cripto con webhook (alternativa con checkout):**

| Procesador | Comisión | KYC | Custodia / payout | Notas |
|---|---|---|---|---|
| **Plisio** | 0,5% API (1% en USDT BEP-20 según una comparativa; 1,5% white-label) | No para solo-cripto; excluye países sancionados | Custodial, saldo en Plisio, retiro a wallet | Webhook firmado HMAC; campo de nombre en el pedido |
| **NOWPayments** | 1% (1,5% multimoneda/tasa fija) | Solo si una tx se marca (solo-cripto); excluye residentes UE/UK/US/UAE/Rusia según comparativa oct-2026 | No custodial: paga directo a tu wallet USDT | IPN webhook; mínimos por moneda/red |
| **CoinPayments** | 0,5% monedas / 1% tokens (V2) | KYB obligatorio | Custodial pooled | ❌ KYC lo descarta |
| **BTCPay Server** | 0% + hosting | Ninguno (autoalojado) | No custodial | Exige servidor propio 24/7; no encaja en Cloudflare |

Fuentes: https://www.aurpay.net/aurspace/nowpayments-alternatives-compared-2026/,
https://cryptomerchant.online/articles/crypto-payment-gateway-comparison,
https://qvard.com/en/vs/plisio/ (comprobadas oct-dic 2026; confirmar términos
vigentes antes de abrir cuenta, en especial exclusiones por país).

Valoración: el procesador solo aporta checkout bonito y vinculación automática
del nombre; cuesta comisión, añade un tercero con los fondos (Plisio) o
exclusiones (NOWPayments) y otra cuenta que mantener. Con la vía RPC+sufijo se
consigue lo mismo gratis y el dinero nunca sale de la wallet de Alain.
**Recomendación: no usar procesador ahora**; reconsiderar si las donaciones
crecen y la fricción del sufijo se nota.

## 5. Diseño recomendado (el más simple y robusto)

**Flujo del donante:** en la sección de apoyo, campo opcional «tu nombre
público» + importe → botón «Donar» → la web muestra la dirección, el importe
exacto con sufijo y un QR (EIP-681 con importe) → el donante envía → en ≤5 min
su nombre aparece en el muro con importe y enlace a la tx. Sin nombre previo:
puede reclamar después con el hash durante 1 h, o quedar anónimo.

**Modelo de datos (D1):**
```sql
pledges(id, suffix TEXT UNIQUE, name TEXT, amount_base REAL,
        created_at, expires_at, status)          -- pending|matched|expired
donations(tx_hash TEXT, log_index INT, from_addr TEXT, amount_raw TEXT,
          amount_usdt REAL, block_number INT, block_time,
          name TEXT, source TEXT,                -- suffix|claim|anonymous|manual
          status TEXT,                           -- published|pending_review|hidden
          PRIMARY KEY(tx_hash, log_index))
state(key TEXT PRIMARY KEY, value TEXT)          -- last_block
```

**Parámetros:** sondeo cada 5 min; 30 confirmaciones; sufijo de 6 dígitos,
validez 24 h; mínimo 1 USDT para el muro; nombre ≤40 caracteres sin enlaces;
Turnstile en pledge/claim; RPC públicos con fallback (Alchemy free como
respaldo con clave si los públicos fallan).

**Coste estimado: $0/mes** dentro de los free tiers de Cloudflare y RPC
público. Único coste posible futuro: Workers Paid ($5/mes) si el tráfico del
muro superara 100.000 req/día, muy lejos hoy.

**Pasos de implementación (cuando Alain dé el sí):**
1. Worker `free-tier-radar-donations` con rutas `/api/pledge`, `/api/claim`,
   `/api/donors` + `scheduled()`; D1 + KV + Turnstile; secretos: ninguno
   crítico (dirección pública; clave Alchemy opcional).
2. Sección de apoyo en la web: formulario, importe exacto + QR, muro y barra
   de progreso hacia la meta.
3. Prueba real con una donación pequeña propia (p. ej. 1.000001 USDT) y
   verificación en BscScan antes de anunciar.
4. Moderación: enlace de aprobación/borrado firmado para nombres dudosos.
