# Donaciones automáticas — decisión final (20 agentes, 2026-12-17)

Consolidación de la investigación en 20 frentes (pizarra: PIZARRA-DONACIONES.md)
sobre el diseño DONATIONS-AUTO.md. Sin despliegue, sin cuentas, sin gasto.

## Veredicto en una línea

**La arquitectura sobrevive; la tabla de proveedores no.** Polling on-chain +
sufijo de importe + muro sigue siendo lo mejor, más seguro y $0 — pero tal
como estaba escrito, el sistema **no habría visto ni una donación**: los RPC
públicos oficiales de BSC tienen `eth_getLogs` deshabilitado. Corregidos los
proveedores y el sufijo, es sólido.

## Arquitectura final recomendada

1. **Rail único al lanzar: USDT BEP-20** a la dirección publicada (watch-only;
   ninguna clave en servidor). Esquema D1 chain-agnostic (`chain` column) para
   añadir TRON/Ethereum solo si hay demanda medida.
2. **Detección: polling cada 1–5 min** en un Worker (fetch+scheduled, un solo
   despliegue) con `eth_getLogs` filtrado contrato oficial+Transfer+destinatario.
   - Primario: **NodeReal MegaNode free** (10M CU/mes; sondeo usa ~5%; rango
     50k bloques; sin tarjeta, solo registro email).
   - Respaldo: **Ankr Freemium** (rango 1.000 bloques, cabe el sondeo) →
     terciario keyless PublicNode/Blockmachine (solo últimos ~10.000 bloques
     ≈75 min).
   - Dataseed oficial: solo cabeza/`finalized` y verificación de recibos,
     **jamás getLogs**. Alchemy free no puede escanear continuo (10
     bloques/consulta); webhook solo como acelerador opcional futuro.
   - Cursor: `toBlock=finalized` mismo endpoint, avance solo contiguo tras
     batch D1, solape ~100 bloques, idempotencia tx_hash+log_index+blockHash,
     importes enteros (nunca REAL/float), canario de logs, backfill troceado
     con tope por corrida (50 subrequests, CPU 10ms: fetch crudo, sin ethers).
3. **Nombre ↔ donación: sufijo v2** — código de 4 dígitos en decimales 3–6
   (5 → `5.001234`), matching entero en dos niveles: exacto, o tolerante a
   comisión de exchange (código sub-céntimo sobrevive a fees de céntimos
   exactos: 5.001234−0.01=4.991234 casa). Activo 24h + gracia 72h +
   cuarentena 30 días antes de reusar código. Presets desde 3 USDT.
   Respaldo: reclamo por tx-hash (una vez, ventana 1h, sufijo manda).
   Firma de mensaje: no (excluye donantes de exchange, fricción, phishing).
4. **Anti-abuso**: nombre filtrado ANTES de pagar (lista blanca de caracteres,
   normalización NFKC/leet/homoglyphs, reservados oficiales, sin enlaces),
   duplicados permitidos (no único = no squatting), Turnstile managed +
   topes duros (200 pledges/día global, circuit breaker), dirección siempre
   visible sin formulario. Nunca publicar dirección del remitente.
5. **UX muro**: vacío no se renderiza («sé la primera persona»), termómetro
   solo desde ~20% o 3 donantes, hitos 25/50/75/100, orden cronológico,
   máx 3 bandas mismo tamaño sin privilegios, anonimato por defecto con
   opción anónimo sin enlace tx / con nombre+enlace con aviso y vista previa.
   QR EIP-681 solo ayuda (Trust Wallet ignora importe/token; exchanges no lo
   leen): vía principal copiar importe+dirección, deep link MetaMask, QR
   solo-dirección para exchange, librería QR vendorizada (Nayuki), nunca API
   externa.
6. **Observabilidad**: Healthchecks.io free (email+Telegram) ping solo tras
   éxito contiguo en D1, gracia 10–15 min; Issues/logs Cloudflare segunda
   capa; alerta lag >30 min (antes de perder ventana keyless); reconciliación
   semanal con segundo proveedor; `/api/health` público.
7. **Seguridad**: test CI de invariante de dirección, huella 0xBFb1…4372,
   aviso de red veraz (EVM equivocado es recuperable, no «se pierde»),
   política de reembolsos publicada, wallet dedicada, semilla solo papel,
   barrido al llegar a meta, sin scripts de terceros en /support.
8. **Legal/registro**: sin procesador = menos exposición (Plisio caído
   nov-2026 y excluye Cuba; CoinGate/CoinPayments KYC/KYB; NOWPayments hoy no
   lista Cuba pero reserva KYC y cierre sin motivo → solo segunda vía
   opcional con forwarding, nunca saldo). Texto: voluntario, no deducible,
   irreversible, responsabilidad del donante. CSV contable mensual fuera de D1.
9. **Gift cards: manuales**, privadas, una sola región útil, o que el donante
   las liquide y done USDT. No automatizables (sin API de códigos ajenos,
   ToS prohíben reventa, código = efectivo al portador).
10. **Sin cripto**: ninguna plataforma paga sin banco/KYC (Ko-fi, BMC,
    Liberapay, Sponsors…). Único secundario posible: fiscal host Open Source
    Europe (8%, solo gastos del proyecto, preguntar antes por escrito).
11. **Futuro por demanda**: BTC+Lightning (demanda OSS real) y USDC en Base
    reutilizando código EVM; patrocinio de proveedores reutiliza infra
    (orden con sufijo, logo nunca auto-publicado, dominio+analytics primero,
    tiers founding 25/49/99).
12. **Distribución** (idea libre): FUNDING.yml custom, /support canónica,
    badge Shields dinámico, reclamo vía GitHub Issue opcional, tarjeta
    compartible. Sufijo determinista hash(nombre) evaluado: simplifica pero
    pierde control anti-spam previo y caducidad; se prefiere pledge v2.

## Qué cambió vs DONATIONS-AUTO.md y por qué

- RPC primario dataseed → NodeReal free + Ankr respaldo (dataseed getLogs OFF,
  probado; Alchemy free matemáticamente incapaz de escaneo continuo).
- Sufijo 6 dígitos exacto → 4 dígitos sub-céntimo tolerante a comisiones
  (exchange descuenta 0.01 y rompía el match) + gracia/cuarentena.
- REAL → enteros; `finalized` en vez de latest-30; canario; backfill troceado.
- Plisio tachado (caído, custodial, excluye Cuba); NOWPayments degradado a
  segunda vía opcional.
- Muro/termómetro/anonimato rediseñados por evidencia; QR degradado a ayuda.
- Añadidos: dead-man externo, topes anti-flood (cuota Cloudflare es por
  cuenta), test de dirección en CI, registro contable, /support canónica.

## Riesgos residuales

Caída >75 min sin primario con clave (mitigado: NodeReal archivo + alerta
30 min); free tier recortado (patrón 2026: dos proveedores independientes);
donante redondea/red equivocada (reclamo hash + avisos); nombre ofensivo en
idioma no cubierto pagando 1 USDT (ocultación 1 clic); cuentas
GitHub/Cloudflare (dinero fuera, datos exportables); conversión de salida
(P2P, riesgo contraparte). Ninguno toca fondos en tránsito: no hay custodia.

## Plan de implementación (cuando Alain dé el sí)

1. Cuenta NodeReal + Ankr free (email, sin tarjeta); sonda RPC en vivo.
2. Worker único: cron polling + /api/pledge + /api/claim + /api/donors +
   /api/health; D1 (pledges, donations, state); Turnstile; topes.
3. /support: copiar importe/dirección, presets, QR vendorizado, muro con
   reglas UX de arriba, FUNDING.yml, badge.
4. Tests: unitarios fixtures, Miniflare+Anvil mock 18dec (reorg, multi-log,
   idempotencia/replay, RPC hostil), fork BSC, testnet Chapel staging.
5. Healthchecks email+Telegram; prueba de alerta; mainnet dust ~2–3 USDT
   con sí de Alain; anunciar solo tras E2E verde.
