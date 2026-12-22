# 46 — Seguridad y abuso de endpoints de monetización (pledge / claim / badge / stats)

Revisor 46/50 · 2026-12-22 · Solo informe, sin código, sin gasto, sin Gemini.
Método: revisión estática del repo (`worker/`, `site/app.js`, `site/index.html`,
`site/badge/`, `site/sponsor/`, `site/_headers`, migraciones y tests). No se
tocaron endpoints vivos mutantes ni se crearon pledges/claims de prueba.
Estado de partida (PIZARRA.md): 628 servicios / 462 gratis, 52 pageviews,
0 donaciones.

## Veredicto en una línea

**Nadie puede robar fondos por estos endpoints** (el Worker no guarda claves y
la dirección está fija en código), pero **sí se puede falsificar la prueba
social que se quiere vender**: reclamar con tu nombre la donación de otro,
inflar stats, lucir un badge verde sin tener free tier y apagar el flujo de
donación con 200 pledges. Para monetizar, la integridad de esa prueba *es* el
producto; hoy es más débil que la custodia, que está bien.

## Inventario real

| Endpoint | Método en código | Auth | Rate limit | Escribe |
|---|---|---|---|---|
| `/api/pledge` | POST | Ninguna (Turnstile condicional, ver F2) | 5/h por IP + 200/día global | D1 `pledges` |
| `/api/claim` | POST | Ninguna, sin prueba de propiedad | **Ninguno** | D1 `donations.name` |
| `/api/donors` | **Cualquiera** (no se comprueba método) | Ninguna | Ninguno, sin caché | — |
| `/api/event` | POST | Ninguna | 60/min por IP, en memoria por isolate | D1 `analytics_counters` |
| `/api/stats` | GET | Ninguna | Ninguno, sin caché | — |
| `/badge/<id>.svg` | GET | Ninguna | Ninguno (barato, caché 1 h) | — |
| `/api/health` | **Cualquiera** | Ninguna | Ninguno | — (expone cursor/last_poll) |
| Cron `poll` cada 5 min | — | — | — | D1 `donations`, `state` |

Todo con `Access-Control-Allow-Origin: *` (`worker/src/index.js:6`), también
pledge/claim/event, que solo necesita el propio sitio. Sin cookies no hay CSRF
clásico, pero cualquier web puede usar los navegadores de sus visitas como
fuente distribuida de abuso contra estos POST (y el rate limit castigaría a
esas visitas, no al atacante).

## Lo que ya está bien (no tocar)

- **Sin custodia**: no hay clave privada ni firma en el Worker; `ADDR`, contrato
  USDT y topic `Transfer` fijos en `worker/src/lib.js:1-3`. Un compromiso del
  Worker no mueve fondos; como mucho miente en el muro (ver F6).
- **SQL parametrizado** en todas las consultas; sin inyección SQL a la vista.
- **XSS cerrado en las superficies actuales**: `filterName` limita charset y
  longitud (`lib.js:6-13`), el muro escapa nombre/importe y valida la URL de
  la tx (`site/app.js:1161-1165`), el SVG escapa XML (`lib.js:62-69`).
- **Idempotencia base**: `UNIQUE(chain,tx_hash,log_index)` en `donations`
  (migración 0001); el poll espera ~30 confirmaciones (`index.js:21`).
- **El nombre por pledge cuesta dinero**: no se publica hasta que llega el
  importe exacto; spam en el muro vía pledge exige donar de verdad.
- CSP y cabeceras del sitio razonables (`site/_headers`), con `connect-src`
  limitado al Worker.

## Hallazgos, por daño a la monetización

### F1. `/api/claim` no prueba propiedad: cualquiera puede firmar la donación de otro — ALTO

`claim()` (`index.js:80-98`) solo exige nombre + hash de una tx con un
`Transfer` USDT a la dirección. El hash es público (explorador, y el propio
`/api/donors` enlaza cada tx). Consecuencias:

- **Front-running**: el cron sondea cada 5 min; quien vigile la cadena puede
  reclamar una donación anónima con su nombre antes que el donante real, o
  años después: no hay ventana temporal ni mínimo de confirmaciones en claim
  (basta `receipt.status === "0x1"`, incluso recién minada/reorgable).
- **Suplantación con coste cero**: reclamar la tx de un sponsor de 29 USDT o
  de un donante grande pone tu nombre (o el de una empresa: el filtro de
  reservados es coincidencia exacta, ver F7) junto a ese importe en el muro.
  Es prueba social falsa gratis, justo lo que un sponsor pagaría por ver.
- Sin rate limit ni Turnstile en claim: cada intento cuesta 1-2 llamadas RPC
  públicas (hash inválido = 2, `index.js:84-85`), sin caché ni tope de tamaño
  de body. Spam sostenido puede agotar/ratelimitar los RPC públicos
  compartidos con el poll, degradando claim **y** detección automática.
- Carreras: `UPDATE ... SET name=?` sin `WHERE name IS NULL` y
  `INSERT OR IGNORE` con `claimed++` incondicional (`index.js:93-95`): dos
  claims simultáneos pueden recibir ambos `ok:true` con un solo nombre
  ganador; el perdedor cree que está en el muro.

El diseño original (`data/DONATIONS-AUTO.md` §2) ya preveía ventana de
reclamo y prioridad del sufijo; la implementación no la tiene.

### F2. Turnstile incoherente: o no hay captcha, o el pledge legítimo está roto — ALTO

El servidor exige Turnstile **solo si** existe `env.TURNSTILE_SECRET`
(`index.js:52-56`, fail-open por configuración), pero el cliente nunca envía
token: `site/app.js:1113-1116` manda `{name, amount}` y no hay widget en
`site/index.html`. Desde el repo no se puede saber si el secreto está puesto
en el dashboard, pero **ambas ramas son malas**: sin secreto, pledge es un
POST abierto; con secreto, todo pledge legítimo recibe 403. Lo mismo aplica
a `IP_SALT`: si no está puesto, el hash de IP usa la sal pública `"ftr"`
(`index.js:60,117`), reversible por diccionario IPv4 si la D1 se filtra, y
`ip_hash` se guarda en `pledges` sin purga ni retención definida.

### F3. El tope global de pledge es un interruptor de apagado — ALTO

5/h por IP **y 200/día global** (`index.js:62-64`, ventana móvil de 24 h).
Con 40 IP (o rotación IPv6, que también burla el límite por IP) un atacante
consume el cupo diario y **ningún donante legítimo puede pedir importe
exacto durante horas**; repetirlo a diario mantiene la donación con nombre
apagada a coste cero. Además:

- **Agotamiento de códigos**: por importe base hay 9.000 códigos
  (1000-9999) y la cuarentena de reuso es ~31 días (la condición
  `expires_at > now-30d` con `expires_at = creado+24h`, `index.js:68-69`).
  Pledges sin pagar de un importe popular (p. ej. 5) bloquean ese importe
  durante un mes; con el cupo de 200/día sostenido, el pool de un importe se
  agota en ~45 días y sigue bloqueado tras parar el ataque (503 al no
  asignar en 20 intentos).
- **Carrera de asignación**: comprobar choque e insertar no es atómico y no
  hay `UNIQUE` sobre importe activo; dos pledges simultáneos pueden recibir
  el mismo importe exacto y el poll atribuye el pago al primero
  (`ORDER BY created_at`, `index.js:32-34`): el segundo donante paga y sale
  otro nombre, o ninguno.
- **Ventana de matching distinta de la prometida**: la UI dice 24 h, pero el
  poll casa pledges con `expires_at > now-72h`, es decir hasta ~4 días desde
  la creación. Si el donante reclamó a mano (o un atacante reclamó por él)
  antes del poll, el `INSERT OR IGNORE` no inserta y el pledge **queda
  activo** (`index.js:36-39` solo marca matched si insertó): un segundo pago
  del mismo importe —visible en cadena— vuelve a publicar el mismo nombre.
- La tolerancia de comisión de `matchesPledge` (hasta 0,10 USDT en múltiplos
  de 0,01, `lib.js:24-27`) es en sí segura: dos pledges válidos no pueden
  diferir en múltiplo de 0,01 dentro de ese rango sin ser el mismo importe.
  No tocar.

### F4. Badge verde falso en el repo y badge estático sin verificación — ALTO

- El mapa del Worker (`worker/src/services-badge.js`, generado 2026-12-18:
  627 servicios) va por detrás de `data/services.json` (628): falta `muse`
  (badge 404 "unknown service"), 96 fechas `verified_at` difieren y hay
  **4 servicios con badge verde cuyo dato actual dice que no tienen free
  tier**: `assemblyai`, `twilio`, `e2b`, `describely` (comprobado
  cruzando ambos archivos). Si el Worker desplegado es este código, el badge
  vivo afirma "verified" de servicios ya sin free tier, contra la promesa de
  `/badge/` ("turns red if the free tier disappears"). No hay workflow que
  regenere y redespliegue el Worker al cambiar datos (`.github/workflows/`
  solo tiene el chequeo semanal): la frescura del badge depende de un paso
  manual no documentado, más 1 h de caché (`index.js:151`) y la caché de
  GitHub/camo de quien lo embeba.
- El badge **estático** (`site/badge/free-tier-verified.svg`) lo puede
  embeber cualquiera, tenga o no free tier, esté o no listado: es una
  insignia de aval sin verificación posible. Como canal de outreach funciona,
  pero si un servicio sin free tier lo luce, el daño es reputacional y no hay
  revocación posible (es un archivo copiable).
- Detalle menor: `/badge/constructor.svg` devuelve 200 rojo en vez de 404
  (lookup en objeto plano, `index.js:149-152` + `lib.js:71-76`); el 404 de
  servicio nuevo también se cachea 1 h.

### F5. Stats públicos envenenables y con fuga por bajo volumen — MEDIO-ALTO

- `/api/event` acepta pageviews/búsquedas de cualquiera, CORS `*`, 60/min por
  IP en memoria **por isolate** (se multiplica entre isolates/colo y se
  reinicia), sin tope global ni de cardinalidad: rutas normalizadas a 3
  segmentos pero con claves infinitas (`lib.js:37-44`) y queries de hasta
  60 caracteres (`lib.js:45-51`) crean filas D1 sin límite. Inflar
  pageviews o plantar términos en `top_zero_searches`/`top_searches` es
  trivial; si esas cifras alimentan un media kit o una venta sponsor,
  vender sobre stats infladas —aunque las infle un tercero— es un riesgo de
  fraude comercial. Hoy el cliente ni siquiera emite `search` (solo
  pageview y search_zero), así que `top_searches` es superficie muerta pero
  envenenable.
- `/api/stats` es público, sin caché ni rate limit, y hace 6 consultas con
  `GROUP BY` sobre toda la tabla (`index.js:128-147`): coste creciente con
  el envenenamiento anterior y palanca de DoS barata contra la D1 compartida
  con donaciones.
- **Fuga por bajo volumen**: con ~52 pageviews, el top-20 público expone
  consultas con conteo 1. El filtro anti-PII solo bloquea `@` y 7+ dígitos;
  un nombre propio o una búsqueda sensible de un visitante real puede salir
  en `top_zero_searches` para cualquiera. Y las cifras exactas diarias
  regalan a un sponsor (o competidor) el dato de negociación más débil:
  tráfico casi cero, al día.

### F6. Integridad del muro: sponsor, polvo, autodonación y confianza en RPC — MEDIO

- **Sponsor y donación comparten dirección e importe sin etiqueta**: los
  29 USDT de `/sponsor/` entran por el poll como una donación más; el total
  de `/api/donors` suma **todo** (sponsor, polvo, anónimos, errores) y el
  conteo cuenta cada `Transfer` (`index.js:162-169`). Partir 1 USDT en
  1.000 transferencias de polvo infla "N donation(s)" y cada log dispara una
  consulta de pledges activos en el poll (N+1, `index.js:31-34`): coste de
  gas bajo en BSC a cambio de ensuciar la métrica y cargar el cron.
- **Autodonación circular**: el dueño puede enviarse USDT a sí mismo y
  aparecer en el muro con el total inflado a coste de gas. Inherente a todo
  muro on-chain sin identidad, pero obliga a no presentar el total como
  prueba independiente ante un sponsor.
- **Confianza ciega en RPC públicos**: cabecera de un proveedor, logs de
  otro, sin contraste (`index.js:20-30`). Un RPC comprometido o que mienta
  puede inyectar logs `Transfer` falsos: `parseTransferLog` valida contrato,
  topic y destino, pero no que la tx exista; el muro mostraría nombre,
  importe y enlace a una tx inexistente. También puede omitir logs (donación
  real que nunca aparece) y, si el cron cae >~67 min, el cursor salta el
  hueco (`index.js:24`: clamp a 9.000 bloques) y el total queda corto para
  siempre salvo claim manual.
- **Robustez**: `parseTransferLog` puede lanzar con `data` malformado
  (`BigInt(log.data)`, `lib.js:28-34`); un log envenenado en el rango
  tumba el poll entero sin avanzar cursor, en bucle cada 5 min. Sin timeout
  en `rpc()` (`index.js:8-14`): un RPC colgado cuelga claim y cron.
- **Consentimiento del muro**: se publica nombre + importe exacto + fecha +
  enlace a tx (que revela la dirección remitente en el explorador). La UI
  solo promete que "el nombre aparece" (`site/app.js:1123`); importe y tx
  no se anuncian antes de donar. Sin vía de retirada salvo borrar en D1 a
  mano.

### F7. Filtro de nombres insuficiente contra suplantación — MEDIO

`filterName` (`lib.js:4-13`) bloquea enlaces y una lista corta de insultos,
pero: reservados solo por coincidencia exacta ("Binance Official",
"FreeQuota Team", "Admin Support" pasan); sin plegado de confusables
Unicode (una "а" cirílica en "Admin" pasa NFKC); "evil dot com" en palabras
pasa; marcas de terceros ("OpenAI", "Google") pasan. Con F1, poner
"OpenAI" junto a una donación ajena de 25 USDT cuesta cero. El XSS está
cerrado; el problema es de suplantación, no de inyección. Latente: las
queries guardadas de stats no tienen filtro de insultos/enlaces; si algún
día se renderizan en un panel con `innerHTML` sin escapar, serían XSS
almacenado.

### F8. Superficie menor — BAJO

- `/api/health` público expone cursor y último poll: dice a un atacante
  cuándo el poll va atrasado para front-runnear claims (F1). La ruta por
  defecto lista todos los endpoints.
- Errores 500 devuelven `e.message` crudo (`index.js:179`): filtra
  detalle interno de D1/RPC. Respuestas JSON/SVG del Worker sin
  `nosniff`/CSP propios (el sitio sí los tiene).
- Sin límite de tamaño de body en pledge/claim/event: JSON gigante se
  parsea antes de validar nombre/importe.
- `Number(body.amount)` acepta `"5e2"`, `true` (=1) o `[5]`; inofensivo hoy,
  pero la validación debería exigir entero JSON.
- Tests: solo `lib.js` y analytics/badge (10 tests). **Cero tests** de
  pledge, claim, poll, donors, rate limits, carreras o Turnstile: justo el
  código que mueve la prueba social.

## Arreglo en orden (impacto / esfuerzo, sin gastar)

| # | Arreglo | Impacto | Esfuerzo |
|---|---|---|---|
| 1 | Claim a **cola de revisión** (pending, no público hasta aprobación) o ventana corta tras el bloque + ≥30 confirmaciones + rate limit por IP y por tx + update atómico `WHERE name IS NULL`. La vía pledge-sufijo sigue automática. | Alto (cierra F1) | Bajo-medio |
| 2 | Turnstile de verdad: widget en cliente + secreto obligatorio (fail-closed) en pledge **y** claim, validando hostname/action; o retirarlo del código para no fingir protección. `IP_SALT` secreto obligatorio y purga de `ip_hash`/pledges caducados a 30 días. | Alto (F2) | Bajo |
| 3 | Rediseñar topes pledge: fuera el cupo global como kill-switch (o mucho más alto con Turnstile delante), tope por importe base, `UNIQUE` parcial de importe activo, marcar matched también cuando la donación ya existía, y que la ventana de matching sea la prometida (24 h + gracia declarada). | Alto (F3) | Medio |
| 4 | Badge: regenerar mapa + redesplegar en el mismo paso que actualiza datos, con chequeo en CI que falle si `services.json` y `services-badge.js` difieren en free/fecha; corregir ya los 4 verdes falsos. | Alto (F4) | Bajo |
| 5 | Stats: umbral k≥5 en tops públicos (o token), caché en `/api/stats` y `/api/donors`, tope global y de claves nuevas/día en `/api/event`, allowlist de rutas conocidas. Nunca vender con stats sin cruzar con Cloudflare Analytics. | Medio-alto (F5) | Bajo |
| 6 | Definir el total del muro: excluir polvo (<1 USDT) del conteo y etiquetar sponsor aparte (pledge tipo sponsor con código propio sobre 29 USDT o registro manual tras el issue). Avisar en UI que nombre+importe+tx serán públicos y cómo pedir retirada. | Medio (F6) | Bajo |
| 7 | Nombres: reservados por contención, confusables, lista de marcas a revisión manual (con el punto 1, basta marcar sospechosos). | Medio (F7) | Bajo |
| 8 | Higiene: health mínimo sin estado, errores genéricos, `nosniff` en Worker, límite de body (p. ej. 2 KB), timeout y parseo defensivo en RPC/poll, poll que carga pledges una vez por tanda, Origin allowlist para POST del navegador (badge sigue `*`). | Medio-bajo (F6/F8) | Bajo |
| 9 | Tests de pledge/claim/poll/donors con D1 falsa: carrera de código, claim duplicado, claim de tx ajena antigua, cupo global, log malformado, badge desactualizado. | Medio | Medio |

## Necesita sí de Alain

- **Fricción de claim**: revisión manual (segura, lenta, depende de él) vs
  ventana temporal automática (cómoda, front-runnable en minutos) vs firma
  de mensaje opcional como prueba fuerte. Es decisión de producto.
- **Stats públicos o no**: umbral k, token privado o seguir abiertos
  sabiendo que enseñan el tráfico real a sponsors y competidores.
- **Badge estático**: mantenerlo como outreach aceptando aval sin
  verificación, o retirarlo y dejar solo el vivo por servicio.
- **Atribución sponsor**: si el pago de 29 USDT debe contar en el muro/total
  de donaciones o ir separado, y si se le da código pledge propio.
- **Política de nombres**: qué marcas/reservados van a revisión y si el muro
  muestra importe exacto o rangos.
- **Retención**: cuánto guardar `ip_hash` y pledges no pagados, y vía de
  retirada de nombre del muro.

## Lo que no hacer

No añadir cuentas/KYC para donar (rompe la propuesta sin cuentas), no pasar
a un procesador con custodia solo por este informe, no "arreglar" el cupo
global subiéndolo sin Turnstile (traslada el abuso a la D1), no presentar
total del muro ni stats propios como prueba ante un sponsor sin el cruce y
los umbrales de arriba, y no prometer badge "en vivo" mientras la
regeneración siga siendo manual.
