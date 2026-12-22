# 19 — Analytics: contadores, beacon CF, funnel, zero-search y privacidad

Revisor 19/50 · 2026-12-22 · Solo informe, sin código, sin gasto.
Evidencia: código del repo + lectura en vivo de `GET /api/stats` del Worker
(URL tomada de `site/app.js:9-10`) el 2026-12-22.

## Veredicto en una línea

La infraestructura es buena y privada por diseño, pero **mide solo la home**:
de 687 páginas HTML, 1 tiene beacon de Cloudflare y 1 emite el pageview
propio. Las 628 páginas de servicio, hubs `/best/`, `/compare/`,
`/alternatives/`, `/es/`, `/sponsor/`, `/about/`, `/methodology/`,
`/changes/`, `/badge/` y `/data/` son invisibles para ambos sistemas.
Justo las páginas que el SEO debería traer tráfico son las que no se cuentan,
y ningún paso del funnel de monetización (salida a un servicio, copiar
dirección, pledge, sponsor, descarga del dataset) tiene evento.

## 1. Estado actual (evidencia)

### 1.1 Dos sistemas en paralelo, ambos solo en la home

| Sistema | Dónde vive | Qué recoge | Cobertura real |
|---|---|---|---|
| Cloudflare Web Analytics | `site/index.html:110-111` (beacon `static.cloudflareinsights.com`) | Pageviews, visitas (referrer ≠ host propio), referrer, país, dispositivo, navegador, Core Web Vitals; sin cookies ni localStorage, sin query strings | **1/687 páginas** |
| Contadores propios D1 | `worker/src/index.js` (`/api/event`, `/api/stats`), `worker/src/lib.js:41-63`, migración `0002_analytics.sql`, cliente `site/app.js:69-94,1248` | Agregados `(día UTC, tipo, clave) → count`; tipos: `pageview`, `search`, `search_zero` | **1/687 páginas** (solo `app.js`, que solo carga la home) |

Verificación: `grep -rl cloudflareinsights site --include=*.html` = 1;
`grep -rl app.js` = 1; 0 páginas con `/api/event` inline. La plantilla
`page()` de `scripts/gen_pages.py:79-141`, que genera casi todo el sitio,
no incluye ni beacon ni script de contador. La CSP (`site/_headers`,
`gen_pages.py:993-997`) ya permite ambos orígenes en todo el sitio: el
permiso está, el script no. Es decir, extender la medición es añadir
1–2 líneas a la plantilla, no rediseñar nada.

### 1.2 Los números de hoy

`/api/stats` en vivo (2026-12-22): **52 pageviews totales, todos en `/`**;
por día: 18 dic = 1, 19 = 10, 20 = 35, 21 = 4, 22 = 2 (parcial).
`top_searches: []`, `top_zero_searches: []`. Coincide con la pizarra
(52 pageviews, 0 donaciones).

Tres lecturas honestas de ese 52:

1. Es un suelo, no el tráfico: cualquier visita que aterrice en
   `/services/<id>/` o un hub y no pase por la home no existe en los datos.
2. No hay exclusión de visitas propias ni de agentes: no existe flag
   `notrack` ni opt-out, así que una parte desconocida de esos 52 puede
   ser Alain/Muse probando. El pico de 35 el día 20 huele a eso o a un
   compartido puntual; sin referrer en el contador propio no se puede saber
   (el beacon CF sí guarda referrer, pero solo de la home y hay que mirar
   el panel de Cloudflare: nadie lo está cruzando con `/api/stats`).
3. No hay únicos, sesiones ni retorno: por diseño (sin cookies), pero
   tampoco hay sustituto agregado (p. ej. "visita" estilo CF por referrer
   externo). Hoy "52" no distingue 52 personas de 5 personas volviendo.

### 1.3 Lo que el contador propio hace bien (no tocar)

- Agregados por día, sin cookies, sin IP ni UA almacenados; la IP solo se
  usa hasheada en memoria para rate-limit (60/min por IP y isolate,
  `index.js:113-122`).
- Normalización con cardinalidad acotada: path a máx. 3 segmentos y sin
  query string (`lib.js:43-50`) — suficiente para `/services/<id>`;
  query de búsqueda a 60 caracteres, con rechazo de `@` y de secuencias
  de 7+ dígitos (`lib.js:51-57`).
- `search_zero` con debounce de 1,2 s y re-verificación de que sigue
  dando cero antes de enviar (`app.js:83-94`): no cuenta tecleos a medias.
- Tests reales del endpoint y la normalización (`worker/test/analytics.test.js`).
- Falla en silencio: si el Worker cae, la página no se entera (`app.js:69-80`).

## 2. El agujero grande: funnel sin eventos

Hoy se puede responder "¿cuánta gente llegó a la home?" y nada más.
Para monetizar hacen falta las tasas de conversión entre pasos, y
ninguno está medido. Mapa completo, en orden de valor:

| Paso del funnel | ¿Medido hoy? | Dónde ocurriría el evento |
|---|---|---|
| Aterrizaje por página (servicio/hub/compare/es) | ❌ solo home | plantilla `page()` |
| Fuente: referrer / campaña | ⚠️ solo CF, solo home, sin UTM (CF no guarda query strings) | beacon en todo + clase de referrer en contador propio |
| Búsqueda realizada (con resultados) | ❌ el tipo `search` existe en servidor y en `/api/stats`, pero **el cliente nunca lo emite** (`sendEvent` solo se llama con `pageview` y `search_zero`, `app.js:92,1248`): `top_searches` siempre será `[]` | `app.js` al asentarse la query |
| Búsqueda rescatada (OR, "closest matches") | ❌ invisible; es un casi-cero, ver §3 | `app.js:913` (`rescued`) |
| Búsqueda cero | ✅ pero sin denominador (ver §3) | ya existe |
| Clic a página de servicio desde tarjeta | ❌ | `cardHtml` (`app.js:624`) |
| Clic saliente al sitio oficial / source | ❌ es *la* conversión de un directorio | `app.js:637,646` y páginas de servicio |
| Filtros usados (no-card, never-expires, free, access) | ❌ | `app.js:986-988` y toggles |
| Compare: añadir / abrir / copiar enlace | ❌ | `app.js:997-1033` |
| Mi Stack: estrella / copiar enlace / guardar compartido | ❌ | `app.js:1004-1044` |
| Vista de la sección Support (`#support` en pantalla) | ❌ ni siquiera hay pageview de `/sponsor/` | IntersectionObserver o clic en "♥ Support" |
| Preset de donación elegido / importe custom | ❌ | `bindSupport` (`app.js:1075-1086`) |
| Copiar dirección / copiar importe | ❌ es el paso previo a pagar | `app.js:1088-1101` |
| Pledge creado (importe exacto pedido) | ⚠️ latente: la tabla `pledges` ya lo sabe, pero `/api/stats` no lo expone | servidor, sin evento cliente |
| Claim con tx hash | ⚠️ latente en `donations` | servidor |
| Donación recibida | ✅ tabla `donations` + `/api/donors` (0 hasta hoy) | ya existe |
| Vista `/sponsor/` y clic a abrir issue de patrocinio | ❌ | plantilla + enlace GitHub |
| Descarga dataset JSON/CSV (`/data/`) | ❌ | enlaces en `site/data/index.html:26-27`, footer home |
| Copia del snippet de badge / peticiones de badge | ❌ el Worker sirve `/badge/<id>.svg` sin contar (`index.js:badge()`, caché 3600 s; además GitHub lo sirve vía su proxy de imágenes, que enmascara origen) | servidor, contador por id |
| Clic "Star on GitHub" / reportar error | ❌ | `index.html:87`, `app.js:637` |

Sin estos eventos no se puede distinguir entre los tres diagnósticos que
importan: (a) no llega nadie, (b) llega gente pero no encuentra lo que
busca, (c) encuentra valor pero no dona/patrocina. Cada uno pide una
acción distinta (tráfico / datos+sinónimos / oferta de pago), y hoy los
tres se ven igual: 52 y 0.

### Propuesta mínima (cuando Alain dé el sí; no implementar sin él)

No hacen falta 30 eventos. Con el mismo esquema `(día, tipo, clave)` y
claves de un vocabulario cerrado (sin texto libre salvo búsqueda):

1. `pageview` en **todas** las páginas (plantilla `page()` + home ya lo tiene).
2. `search` al asentarse la query (debounce como el de cero), clave =
   query normalizada; y `search_rescued` igual para el rescate OR.
3. `outbound` clave = id del servicio (clic a oficial/source).
4. `service_click` clave = id (tarjeta → página de servicio). Opcional si
   el pageview por página ya lo cubre: sí lo cubre; se puede omitir.
5. `compare_open`, `stack_add`, `share_copy` (clave: `compare|stack`).
6. `support_view`, `copy_address`, `preset` (clave: importe del preset,
   nunca el custom exacto), `sponsor_view` sale del pageview.
7. `dataset_download` (clave: `json|csv`), `badge_copy`.
8. En servidor, exponer en stats agregados de `pledges` creados y
   `donations` por día: cero código cliente, cero privacidad nueva.

Reglas para que siga siendo privado: enum cerrado de tipos validado en
`validateEvent`, clave validada contra patrón de id o lista blanca,
cardinalidad acotada como hoy, nada de importes exactos ni nombres.

## 3. Zero-search: la métrica de oro, hoy sin denominador

`search_zero` es probablemente el dato más valioso del sitio: cada
búsqueda sin resultados repetida es o un servicio que falta (→ añadirlo
crea una página SEO nueva), o un sinónimo ES/EN que falta en el buscador
(→ arreglo de una línea), o demanda fuera de alcance (→ decisión de
posicionamiento). Es demanda expresada gratis, sin encuestas.

Problemas actuales:

1. **0 registrados y sin denominador.** Como `search` nunca se emite, no
   existe tasa de cero (cero/total). Un `top_zero_searches` con 3 no dice
   si es el 3 % o el 60 % de las búsquedas. Arreglo: emitir `search`
   (punto 2 de §2) y reportar la tasa, no solo el top.
2. **El rescate OR esconde casi-ceros.** Si ninguna tarjeta cumple todas
   las palabras pero hay coincidencias parciales, se muestran "closest
   matches" (`app.js:913`) y no se registra nada. Esos usuarios tampoco
   encontraron lo que buscaban; es la misma señal de oro, probablemente
   más frecuente que el cero duro. Falta `search_rescued`.
3. **Los filtros contaminan la atribución.** El cero se registra con la
   query aunque la causa sea un filtro activo (p. ej. "no card" oculta
   los de estado desconocido, `app.js:902-910`): se culpará a la query de
   un cero causado por el filtro. Registrar también una clave de contexto
   cerrada (p. ej. sufijo `|nocard`) o no contar cero con filtros activos.
   Solo se excluye `stackOnly` (`app.js:898`).
4. **Dedupe débil.** `searchZeroSentFor` recuerda solo la última query:
   A→B→A cuenta A dos veces en la misma sesión. Menor a este volumen,
   pero infla justo las queries que se van a perseguir.
5. **Fragmentación de variantes.** El servidor conserva acentos
   (`\p{L}` en `normalizeQuery`), así que "musica" y "música" son claves
   distintas; igual con singular/plural y ES/EN. El top-20 crudo
   subestimará cada demanda real. Hace falta una pasada de agrupación
   (quitar acentos al normalizar + revisión manual semanal) antes de
   decidir qué servicio/sinónimo añadir.
6. **Sin ritual de lectura.** `/api/stats` es JSON crudo; nadie lo mira
   en cadencia. La métrica solo vale si hay una revisión semanal que
   clasifique cada cero repetido en: falta servicio / falta sinónimo /
   typo / causado por filtro / fuera de alcance, y lo convierta en tarea.
   Eso es proceso, no código: 15 min/semana cuando haya volumen.

Umbral práctico: con el tráfico actual (52 pageviews en 5 días) el
zero-search aún no dará señal; empieza a ser oro cuando haya decenas de
búsquedas/semana. Pero el denominador y el `search_rescued` deben estar
puestos **antes** de que llegue el tráfico, o los primeros datos se pierden.

## 4. Privacidad: bien planteada, con cuatro flecos

Lo bueno: sin cookies en ninguno de los dos sistemas, sin fingerprinting,
agregados por día, PII rechazada en queries, localStorage solo para
Mi Stack/última visita en el propio navegador. No hace falta banner de
cookies por estos dos sistemas. La frase del footer ("Visit counts are
aggregate only: no cookies, no personal data", `index.html:105`) es
cierta para los contadores.

Flecos a corregir o decidir:

1. **`/api/stats` es público y sin umbral.** Cualquiera puede leer el
   top-20 de búsquedas y de zero-searches, incluidas claves con count=1.
   Una query rara con count=1 puede ser identificable en la práctica
   (alguien que busca su propia empresa/nombre). La guarda anti-PII solo
   rechaza `@` y 7+ dígitos; un nombre propio pasa. Opciones: suprimir
   claves con count < 3–5 en la salida pública (k-anonimato), o proteger
   stats con un token. Además hay un coste comercial: un patrocinador
   potencial puede ver "52 pageviews" antes de pagar 29 USDT — puede
   leerse como honestidad o hundir la negociación; es decisión de Alain,
   pero que sea decisión, no accidente.
2. **`/api/event` acepta POST de cualquiera** (CORS `*`, sin origen
   verificado; el rate-limit es por isolate y se reinicia con él).
   A 60/min por IP es trivial envenenar `top_zero_searches` o inflar
   pageviews, y cada evento es una escritura D1. A este volumen el coste
   es ~0, pero la integridad del dato de oro (§3) depende de que nadie
   lo ensucie. Mitigación barata cuando importe: validar `Origin` contra
   el dominio (no es seguridad, pero corta el spam casual), umbral de
   publicación del punto 1, y desconfiar de picos de una sola query.
3. **Hash de IP con sal por defecto.** `env.IP_SALT || "ftr"`
   (`index.js:60,117`): si el secreto no está puesto en el Worker, el
   `ip_hash` guardado en `pledges` es SHA-256(IP + "ftr"), reversible
   por fuerza bruta sobre el espacio IPv4. No consta en el repo si
   `IP_SALT` está configurado (no está en `wrangler.toml`, sería un
   secret). Verificar y, si falta, ponerlo; el hash de analytics es solo
   en memoria, ese no preocupa.
4. **Terceros no declarados en la frase de privacidad.** El beacon CF
   envía datos a Cloudflare (país, navegador, referrer: agregado y sin
   cookies, pero es un tercero) y cada tarjeta carga el favicon desde
   `www.google.com/s2/favicons` (`app.js:48-56`), lo que revela IP/UA
   del visitante a Google por cada servicio mostrado. Nada grave, pero
   la afirmación "no personal data" debería nombrar a Cloudflare o
   limitarse a los contadores; y si se quiere coherencia total, los
   favicons podrían servirse desde el propio dominio. También conviene
   respetar `DNT`/`Sec-GPC` en `sendEvent`: una línea, y refuerza el
   argumento de privacidad si algún día se vende como feature.
5. **Retención sin definir.** `analytics_counters` crece por día×clave
   para siempre. A este ritmo es despreciable en D1, pero las queries de
   búsqueda son texto libre de usuarios: definir poda (p. ej. borrar
   claves de búsqueda con >180 días, conservar agregados de pageview)
   cierra el tema privacidad con una frase en la página de metodología.

## 5. Beacon CF vs contador propio: quedarse con ambos, con roles claros

| | Beacon CF | Contador propio |
|---|---|---|
| Referrer, país, dispositivo, Web Vitals | ✅ | ❌ |
| Eventos de funnel / búsqueda / cero | ❌ sin eventos custom ni UTM | ✅ (cuando se emitan) |
| Datos en casa / exportables | Panel CF, retención limitada y muestreo tras 7 días según su documentación | D1 propio, para siempre |
| Bloqueo por adblockers | Conocido (listas de bloqueo lo cazan) | Dominio `workers.dev`, también bloqueable pero menos listado |
| Coste | 0 | 0 a este volumen (1 escritura D1 por evento) |

Recomendación: CF en todas las páginas para adquisición (de dónde viene
la gente) + contador propio en todas para funnel y zero-search. Asumir
que los dos pageview no coincidirán exactamente (bloqueos, definiciones)
y no perseguir la reconciliación: cada uno responde preguntas distintas.
La alternativa de quitar el beacon ahorra un tercero y simplifica la
historia de privacidad, a cambio de perder referrer/país/vitals; con el
contador propio extendido se podría añadir una clase gruesa de referrer
(hostname solo) y recuperar lo esencial sin Cloudflare. Opción válida,
decisión de Alain.

## 6. Qué medir cada semana (cuando haya eventos)

Cinco números, en este orden, todos derivables de lo propuesto:

1. Pageviews por sección (home / servicio / hub / compare / es / sponsor)
   y referrers principales → ¿llega alguien y de dónde?
2. Búsquedas, tasa de cero y tasa de rescatadas → ¿encuentran lo que buscan?
3. Top zero/rescued agrupadas → lista de servicios/sinónimos a añadir.
4. Clics salientes por servicio → qué servicios generan valor real
   (candidatos a sponsor/afiliación y prueba social para vender patrocinio).
5. Funnel de pago: `support_view → copy_address → pledge → donación`
   y `sponsor_view → issue` → dónde se cae el dinero.

Hoy solo existe una versión parcial del 1.

## 7. Impacto / esfuerzo y qué necesita el sí de Alain

| Acción | Impacto | Esfuerzo | ¿Necesita sí? |
|---|---|---|---|
| Beacon CF + pageview propio en plantilla `page()` (686 páginas dejan de ser ciegas) | **Alto**: sin esto todo lo demás se decide a ciegas | Bajo (1–2 líneas + regenerar) | Sí: cambia qué se recoge de los visitantes |
| Emitir `search` + `search_rescued` (denominador y casi-ceros) | **Alto**: activa la métrica de oro | Bajo | Sí: se guardan queries con resultados, no solo cero |
| Eventos de funnel §2 (outbound, copy_address, dataset, badge…) | Alto para monetizar | Medio | Sí |
| Umbral k≥3–5 en `/api/stats` público o token | Medio (privacidad + negociación sponsor) | Bajo | Sí: decide si las stats siguen públicas |
| Verificar/poner `IP_SALT` en el Worker | Medio (privacidad de pledges) | Mínimo | No debería: es corregir un defecto; avisar |
| Flag `notrack` para visitas propias/agentes | Medio: limpia la señal a bajo volumen | Bajo | No |
| Respetar DNT/GPC + frase de privacidad que nombre a CF | Bajo-medio | Bajo | Sí, si cambia el texto público |
| Ritual semanal de lectura zero-search + 5 KPI (§6) | Alto cuando haya tráfico | 15 min/semana | Sí: es tiempo recurrente de Alain/Muse |
| Poda de retención de queries | Bajo hoy | Bajo | No |

Nada de esto gasta dinero ni requiere dominio de pago: D1 y Web Analytics
son gratis a este volumen. El único coste real es decidir qué se recoge
antes de que llegue tráfico, porque los datos no recogidos no se recuperan.
