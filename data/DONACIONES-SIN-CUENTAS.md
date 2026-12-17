# Donaciones sin cuentas — detección keyless (probado en vivo 2026-12-17)

Alain rechazó crear cuentas. Objetivo: detectar `Transfer` USDT BEP-20
(contrato `0x55d398326f99059fF775485246999027B3197955`) a la dirección
publicada desde un Worker cron, sin claves ni registro.

## Evidencia (curl JSON-RPC `eth_getLogs`, filtro contrato+topic+destinatario)

| Endpoint keyless | ¿getLogs? | Límite / notas |
|---|---|---|
| **bsc-rpc.publicnode.com** (PublicNode/Allnodes) | ✅ Sí | Rango máx **10.000 bloques**/consulta (error -32602 si más). Historia podada: a 1M bloques (~5 días) `pruned history unavailable`; 10k OK. Rate: ráfaga de 20 rápidas → 10 OK, resto 429/cierre. A ritmo cron (1 consulta/5 min) sobra. |
| bsc.drpc.org | ⚠️ Inestable | 429/400/408 en pruebas; no fiable como primario. |
| 1rpc.io/bnb | ❌ | `usage limit for your current plan` sin clave. |
| rpc.ankr.com/bsc | ❌ | Exige API key (`Unauthorized`). |
| bsc-dataseed*.binance/defibit/bnbchain | ❌ | `limit exceeded` en getLogs (solo cabeza/recibos). |
| blastapi public, tenderly gateway, onfinality, zan, pocket/grove, bloxroute, chainstack demo, getblock, mevblocker, nodereal /v1/ | ❌ | Timeout/cierre sin clave en pruebas. |
| api.bscscan.com sin clave | ❌ | Sin respuesta útil; API BSC de pago (Etherscan V2). |
| bsc.blockscout.com API v2 | ❌ | Sin respuesta en prueba. |

## Arquitectura keyless recomendada

1. **Primario: PublicNode** `https://bsc-rpc.publicnode.com`, cron cada
   5 min (~667 bloques a 0,45 s/bloque; rango 10k = ~75 min de margen por
   consulta, permite recuperar caídas de hasta ~1 h troceando).
2. **Cabeza/finalized**: dataseed oficial (gratis, fiable) para cursor;
   getLogs solo en PublicNode.
3. **Respaldo**: reintento con backoff en PublicNode (429 es transitorio);
   segundo intento drpc; si ambos fallan, no avanzar cursor y alertar
   (Healthchecks) antes de perder la ventana de historia (~<5 días podada,
   en la práctica horas/días: alertar a los 30–60 min de lag).
4. **Reclamo por tx-hash** como red de seguridad: `eth_getTransactionReceipt`
   en dataseed/PublicNode verifica cualquier donación aunque el sondeo la
   pierda. Esto hace el sistema robusto sin cuentas.
5. Resto igual que DONACIONES-DECISION.md: sufijo v2, D1, Turnstile,
   importes enteros, idempotencia tx+log_index, muro.

## Riesgos honestos

- PublicNode es un único proveedor keyless: puede recortar límites sin
  aviso. Mitigación: reclamo por hash + alerta de lag + diseño listo para
  añadir clave (NodeReal/Ankr) el día que haya tráfico/donaciones.
- Historia podada: caída >~1 día puede perder eventos en sondeo; el
  reclamo por hash cubre al donante que quiera nombre.
- GitHub Actions como sondeador alternativo: posible (cron 5 min no
  garantizado, retrasos), peor que Worker; solo como respaldo manual.
- WebSocket público (wss PublicNode): no probado; innecesario con cron.
- Scraping BscScan web: contra ToS y frágil (Cloudflare); descartado.

**Veredicto: funciona sin cuentas.** PublicNode + dataseed + reclamo por
hash es suficiente para lanzar; cuentas solo si el volumen lo exige.
