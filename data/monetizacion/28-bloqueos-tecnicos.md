# 28 — Bloqueos técnicos de monetización (FreeQuota)

Revisor 28/50 · 2026-12-22 · Solo lectura del repo + GET públicos en vivo.
Sin código, sin gasto, sin cuentas, sin POST (no se creó ningún pledge).

## Veredicto en una línea

**Cobrar una donación suelta ya es posible** (dirección publicada + Worker vivo),
pero **monetizar de forma vendible y repetible está bloqueado por medición ciega,
E2E sin probar y observabilidad falsa**: no se puede demostrar tráfico a un
sponsor/red de ads, no se sabe si el circuito pledge→pago→muro funciona con
dinero real, y el propio `/api/health` decía `ok:true` con el poll parado
desde hacía ~14 minutos.

## Evidencia en vivo (2026-12-22, ~22:40–22:44 UTC, solo GET)

| Comprobación | Resultado |
|---|---|
| `freequota.pages.dev/` | 200, CSP de producción = CSP del repo, beacon presente, botón pledge presente |
| `freequota.pages.dev/sponsor/` | 200, **sin beacon, sin `app.js`** |
| `freequota.pages.dev/services/groq/` | 200, **sin beacon, sin `app.js`** |
| Worker `/api/health` | `{"ok":true,"state":{"cursor":"140912989","last_poll":"1797978602382"}}` = último poll 22:30:02 UTC; a las 22:44 seguía igual (**~14 min, cron cada 5 min**) |
| Worker `/api/stats` | `pageview: 52`, `top_paths: [{"/": 52}]`, sin búsquedas; días 18–22 dic |
| Worker `/api/donors` | `donors: []`, `total_usdt: "0.000000"`, `donations: 0` |

Lo que **ya no** es bloqueo (corregir `data/LISTO-PARA-LANZAR.md`, del 18 dic,
que quedó obsoleto): la CSP en producción ya permite beacon + Worker, y el
formulario pledge/claim/muro ya está cableado en `site/index.html` +
`site/app.js:1067-1172`. El bloqueo no es «no existe», es «no está probado
ni medido».

---

## B1. Analytics ciega en el 99,85 % de las páginas — CRÍTICO para sponsor/ads

- En el repo hay **687 HTML** en `site/`; solo **1** contiene el beacon de
  Cloudflare (`site/index.html:110-111`) y solo **1** carga `app.js`
  (la home, que es quien manda `pageview` en `site/app.js:1248`).
- La plantilla que genera todo lo demás, `page()` en
  `scripts/gen_pages.py:85-140`, no inyecta ni beacon ni evento propio:
  servicios (628), hubs `/best/`, `/alternatives/`, `/compare/`, `/es/`,
  `/about/`, `/sponsor/`, `/changes/` no cuentan nada.
- Consecuencia directa: las **52 pageviews** de `/api/stats` son solo home
  (`top_paths` = únicamente `/`). El tráfico SEO real —que es el que un
  sponsor pagaría y el que una red de ads evalúa— es invisible. Hoy no se
  puede responder «¿cuántas visitas tiene `/services/groq/`?» ni
  «¿cuántos vieron `/sponsor/`?», y cualquier cifra que se enseñe a un
  sponsor subestima o, peor, no es demostrable por página.
- Doble sistema (beacon CF + contadores D1, `data/ANALYTICS.md`) pero ambos
  solo en home: no se complementan, se duplican en la única página medida.
- Arreglo (sin gasto): inyectar beacon + evento `pageview` en la plantilla
  `page()` de `gen_pages.py` (un solo punto genera casi todo) y regenerar.
  Impacto: alto. Esfuerzo: S. ¿Sí de Alain? No para el arreglo; sí si se
  quiere cambiar la política de privacidad publicada (hoy: «aggregate only»,
  se mantiene).

## B2. Sin eventos de funnel: no se puede medir conversión a dinero — ALTO

- `validateEvent` (`worker/src/lib.js`) solo acepta
  `pageview | search | search_zero`. No existen `sponsor_view`,
  `pledge_click`, `copy_address`, `copy_amount`, `claim_submit` ni clic
  saliente.
- Ni siquiera `search` se emite: `site/app.js` solo manda `pageview` (1248)
  y `search_zero` (92). `top_searches` en `/api/stats` estará siempre vacío.
- Sin funnel no hay forma de saber dónde se pierde el dinero (¿nadie ve
  Support? ¿ven y no copian? ¿copian y no pagan?) ni de hacer A/B de
  precio/presets. Toda optimización de monetización sería a ciegas.
- Arreglo: ampliar la lista blanca de tipos + emitir desde `bindSupport()`.
  Impacto: alto. Esfuerzo: S–M. ¿Sí de Alain? No.

## B3. Donación E2E sin probar con dinero real — CRÍTICO antes de pedir dinero

- 0 donaciones registradas y consta pendiente la «prueba real ~2–3 USDT»
  (`data/LISTO-PARA-LANZAR.md:21`; decisión en
  `data/DONACIONES-DECISION.md`: testnet/fork primero, dust mainnet solo
  con sí de Alain, anunciar solo tras E2E verde).
- Tests existentes: 8 unitarios en `worker/test/` (verificados hoy:
  8/8 en verde ejecutándolos a mano), pero cubren solo `lib.js` (sufijo,
  nombres, parseo de log, analytics con D1 falso). **Cero tests de
  `poll()`, `pledge()` y `claim()`**, que son justo el camino del dinero.
  Y ni esos 8 corren en CI: `.github/workflows/weekly-check.yml` no
  menciona `worker/test` ni `node --test`.
- Riesgos concretos que solo el E2E caza: que PublicNode acepte el
  `eth_getLogs` real con ese rango/filtro, que el importe exacto con
  sufijo sobreviva a una wallet/exchange real, que el muro pinte el
  nombre, y los tiempos reales pledge→confirmación→muro (poll 5 min +
  30 confirmaciones, `worker/src/index.js:20-21`).
- Arreglo: (1) tests de poll/pledge/claim con RPC y D1 falsos + meterlos
  en CI — sin gasto, sin sí; (2) E2E dust 2–3 USDT — **necesita sí de
  Alain y dinero real**, es su decisión ya registrada como pendiente.
  Impacto: crítico. Esfuerzo: M.

## B4. Poll frágil y health que miente — ALTO (dinero que no se registra)

- Un solo RPC para `eth_getLogs`: PublicNode (`worker/src/index.js:4,28`).
  La decisión de diseño (`data/DONACIONES-DECISION.md`) pedía primario con
  clave + respaldo + alerta; lo desplegado es el terciario keyless, sin
  fallback. Dataseed solo da la cabeza (su `getLogs` está deshabilitado,
  según esa misma decisión).
- Si el cursor se atrasa más de 9.000 bloques, el código **salta**
  (`index.js:24`): las donaciones de ese tramo no entran en D1 ni en el
  muro (el dinero llega a la wallet, pero el donante no aparece y el total
  público queda mal). Solo lo rescata un claim manual por tx-hash.
- Fallo silencioso: `scheduled` captura el error y solo hace
  `console.error` (`index.js:155`); no hay dead-man switch ni alerta
  (Healthchecks sigue pendiente en `LISTO-PARA-LANZAR.md:21`).
- `/api/health` devuelve `ok:true` siempre que D1 responda, sin mirar la
  antigüedad de `last_poll`. Evidencia de hoy: `ok:true` con ~14 min sin
  poll (cron `*/5`, `worker/wrangler.toml`). Un monitor externo que mire
  el 200/ok no alertaría nunca.
- Arreglo sin gasto: health devuelve `ok:false`/503 si
  `now-last_poll > 15 min`; segundo RPC de respaldo para `getLogs`;
  alerta externa gratuita sobre health. Impacto: alto. Esfuerzo: S–M.
  ¿Sí de Alain? Solo si la alerta exige cuenta nueva.

## B5. Pledge/claim abusables; sponsor indistinguible — ALTO

- Turnstile es condicional (`if (env.TURNSTILE_SECRET)`, `index.js:53-57`)
  pero el frontend **no envía ningún token** (`site/app.js:1113-1116`):
  o el secreto no está puesto (sin captcha; solo 5 pledges/h por IP y
  **200/día global**, `index.js:64` — un atacante agota el cupo diario y
  nadie más puede pedir importe exacto) o está puesto y **todo pledge
  falla con 403**. Hay que verificar cuál de las dos es verdad en prod.
- `claim` no tiene rate-limit ni prueba de propiedad ni ventana temporal:
  cualquiera que vea una tx pública hacia la dirección puede reclamarla
  con su nombre antes que el donante real, y el primero gana
  (`index.js:80-98`; la decisión pedía ventana de 1 h). Con donaciones
  reales esto es suplantación en el muro, visible y reputacional.
- Cuarentena de códigos incompleta: el choque se busca solo entre pledges
  `status='active'` (`index.js:68-69`); un pledge ya `matched` libera su
  importe exacto al instante, contra los 30 días de cuarentena diseñados.
  Dos pledges vivos con el mismo importe harían el match ambiguo
  (gana el más antiguo, `index.js:33-34`).
- Sponsor (29 USDT/30 días, `scripts/gen_pages.py:934-958`) se paga a la
  **misma dirección, importe redondo sin sufijo ni ID de orden**, y se
  pide abriendo un issue en GitHub: indistinguible de una donación de 29,
  sin expiración ni colocación automáticas, todo manual. No escala ni a
  3 sponsors sin errores.
- Arreglo: decidir Turnstile (cablearlo entero o quitarlo), rate-limit +
  ventana en claim, cuarentena sobre cualquier estado, y para sponsor un
  pledge con sufijo como el de donación (reutiliza lo que hay).
  Impacto: alto. Esfuerzo: M. ¿Sí de Alain? Turnstile puede exigir
  cuenta/claves suyas; el resto no.

## B6. CSP actual incompatible con ads y con checkout de terceros — ALTO si hay ads

CSP vigente (producción = `site/_headers`, duplicada en
`scripts/gen_pages.py:997`):

```
default-src 'self'; script-src 'self' 'unsafe-inline' https://static.cloudflareinsights.com;
style-src 'self' 'unsafe-inline'; img-src 'self' data: https://www.google.com
https://*.gstatic.com https://free-tier-radar-donations.tienda-ul5r2q.workers.dev;
connect-src 'self' https://free-tier-radar-donations.tienda-ul5r2q.workers.dev
https://cloudflareinsights.com; font-src 'self' data:; object-src 'none';
base-uri 'self'; form-action 'self'; frame-ancestors 'none'
+ Permissions-Policy: payment=() · X-Frame-Options: DENY
```

- Cualquier red de ads (script + iframe + píxeles + redirects a dominios
  rotantes) queda bloqueada: no hay `frame-src` (cae a `default-src 'self'`),
  `script-src`/`connect-src`/`img-src` son lista blanca cerrada y no hay
  `'unsafe-eval'`. Pegar el snippet de una red sin tocar la CSP = anuncio
  que no carga y, según la red, cuenta rechazada por «código no detectado».
- Checkout/widget de pago de terceros también: `form-action 'self'` bloquea
  POST a un procesador, `payment=()` desactiva la Payment Request API, y un
  iframe de pago cae por `frame-src`. Hoy solo funciona el flujo cripto
  propio (copiar dirección), que es justo el de más fricción.
- Trampa de mantenimiento: la CSP vive en dos sitios y `gen_pages.py`
  **sobrescribe** `site/_headers` en cada corrida diaria de CI
  (`gen_pages.py:1005`; el propio comentario 993-995 avisa). Editar solo
  `_headers` se pierde al día siguiente y rompe ads/donaciones en silencio.
- No abrir la CSP «por si acaso» (`*`, `unsafe-eval` global): se relaja
  por proveedor concreto, con sus dominios exactos, el día que se elija
  red/procesador. Impacto: alto el día que haya ads. Esfuerzo: S por
  proveedor. ¿Sí de Alain? **Sí**: elegir red y aceptar relajar la CSP es
  decisión suya (seguridad + qué anuncios entran).

## B7. Worker + D1: punto único, stats públicas, despliegue manual — MEDIO-ALTO

- Un solo Worker (`free-tier-radar-donations.tienda-ul5r2q.workers.dev`)
  lleva donaciones, analytics y badges; una sola D1
  (`worker/wrangler.toml`). Si cae la cuenta/Worker/D1, caen a la vez
  pledge, claim, muro, stats y badges. La dirección de donación en el
  HTML sobrevive (bien), pero todo lo «automático» no.
- CORS `*` en todo y `/api/stats`, `/api/health`, `/api/donors` públicos
  sin auth ni caché (`index.js:5,146-177`): cualquiera ve en tiempo real
  52 pageviews y 0 donaciones — información que debilita negociar un
  sponsor («ya sé tu tráfico») y permite raspar/abusa endpoints que
  pegan a D1 en cada llamada. Cada pageview además cuesta 1 request de
  Worker + 1 escritura D1; el rate-limit de eventos es por isolate en
  memoria (`index.js:103-121`), no global, así que un bot puede inflar
  contadores y consumir cuota gratuita de la cuenta.
- Sin automatización de despliegue: no hay workflow que despliegue Pages
  ni Worker ni aplique migraciones D1 (`worker/migrations/0001/0002`);
  la tabla de analytics se crea perezosamente en código
  (`index.js:107-114`) pero pledges/donations/state exigen migración
  manual. Repo y producción pueden divergir sin que nada avise — ya pasó
  con la CSP (arreglada en repo el 18 dic, pendiente de redeploy según
  `LISTO-PARA-LANZAR.md`). Sin backup/export de D1 en el repo: los
  importes se reconstruyen on-chain, pero nombres, pledges y analytics no.
- Badge desactualizado por diseño: los datos van empaquetados en
  `worker/src/services-badge.js` y exigen re-exportar + redesplegar
  Worker (`data/ANALYTICS.md` §3); si no, el badge —pieza de distribución
  y futura monetización— enseña fechas viejas.
- Arreglo: caché corta en stats/donors, decidir si stats sigue pública,
  export periódico de D1, y checklist/script de despliegue Pages+Worker+
  migraciones en un solo paso. Impacto: medio-alto. Esfuerzo: M.
  ¿Sí de Alain? Cerrar stats públicas es decisión suya (transparencia
  como argumento de venta vs. debilidad negociadora).

## B8. `pages.dev` + `workers.dev`: confianza, verificación y coste de migración — MEDIO

- Sin dominio propio (regla vigente: sin gasto; TODO en
  `scripts/gen_pages.py:20`). Efectos técnicos, no de gusto: varias redes
  de ads/afiliados y verificaciones de propiedad (`ads.txt` — hoy no
  existe en `site/` —, Search Console, programas de sponsor) piden o
  premian dominio propio; un sponsor serio paga peor a un
  `*.pages.dev` con el cobro en un `*.workers.dev` de subdominio ajeno
  (`tienda-ul5r2q`, que ni siquiera dice FreeQuota: parece phishing al
  lado de una dirección cripto).
- La URL está cosida en muchos sitios: `BASE` en `gen_pages.py:21`,
  `scripts/build_readme.py:15`, `scripts/export_dataset.py:23`,
  `site/app.js:55`, `.github/FUNDING.yml`, canonical/OG en 685 HTML,
  sitemap, y el sitio de analytics de CF está creado para el host
  `freequota.pages.dev` (`data/ANALYTICS.md`). Migrar tarde = tocar todo
  eso + redirects + re-verificar analytics/ads; migrar es barato en
  código (constantes) pero caro en SEO/enlaces si se hace tras el
  lanzamiento. Cada enlace de sponsor/dataset que se reparta hoy en
  `pages.dev` es deuda de migración.
- Arreglo ahora (sin gasto): dejar la migración preparada (una sola
  constante, checklist) y no imprimir `pages.dev` en materiales de
  sponsor que luego haya que retirar. Comprar dominio: **sí de Alain +
  gasto**, fuera de las reglas actuales. Impacto: medio hoy, alto si se
  lanza fuerte sin dominio. Esfuerzo: S preparar / M migrar.

---

## Orden recomendado (sin gastar nada salvo donde se indica)

1. **Medir todo**: beacon + `pageview` en plantilla `gen_pages.py` (B1) y
   eventos de funnel (B2). Sin esto, sponsor/ads se venden a ciegas.
2. **Health honesto + alerta + RPC respaldo** (B4) y verificar el estado
   real de Turnstile en producción (B5).
3. **Tests de poll/pledge/claim en CI** (B3, parte sin gasto).
4. **E2E dust 2–3 USDT** (B3) — necesita sí de Alain y dinero real;
   hasta entonces no anunciar el muro automático como probado.
5. Claim con ventana/rate-limit y sponsor con sufijo (B5); caché y
   decisión sobre stats públicas (B7).
6. Solo cuando se elija red de ads/procesador: relajar CSP por dominios
   exactos en `gen_pages.py` **y** `_headers`, crear `ads.txt` (B6/B8).
   Necesita sí de Alain.
7. Dominio propio: decisión y gasto de Alain; mientras tanto, migración
   preparada (B8).

## Qué necesita sí de Alain (resumen)

- E2E con dinero real (~2–3 USDT) y, si aplica, cuenta para alertas.
- Elegir red de ads/procesador y aceptar la relajación de CSP que exija.
- Turnstile: claves/cuenta si se activa de verdad.
- Si `/api/stats` sigue pública o se cierra.
- Dominio propio (gasto) y cuándo migrar.

Todo lo demás (B1, B2, B4, tests, claim, caché, preparación de migración)
es trabajo técnico sin gasto ni cuentas nuevas.
