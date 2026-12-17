# Auditoría bot FreeQuota — frentes 7 (rendimiento/coste) y 8 (seguridad)

Fecha: 2026-12-17. Alcance: `.github/workflows/weekly-check.yml`, `scripts/check.py`,
`scripts/validate.py`, `scripts/build_readme.py`, `scripts/gen_pages.py`, `site/app.js`,
`site/_headers`, dataset actual (627 servicios, 626 `source_url` únicos, todos https,
557 snapshots). Método: lectura de código, mediciones locales en copia desechable
(validate/build/gen), pruebas locales de `is_https_url`, `normalize_text` y redirects
de urllib contra un servidor local. No se ejecutó el fetch real contra las 627 páginas
ni se inspeccionó el historial de runs de Actions: los tiempos de fetch son estimaciones
con supuestos explícitos. Sin cambios de código.

Contexto de severidad: no hay disparador sin autenticar. El bot solo corre por
`schedule`/`workflow_dispatch` sobre código ya mergeado; un atacante necesita un PR
mergeado por el mantenedor, una página oficial comprometida, o un redirect desde ella.
Las severidades están calibradas con esa puerta.

## Veredicto en una tabla

| # | Hallazgo | Severidad |
|---|---|---|
| 7.1 | Sin deadline global y guardado solo al final: el peor caso supera el timeout de 30 min y se pierde todo el día | Alta |
| 8.4 | DoS cuadrático por regex en `normalize_text`/`legacy_hash_text`: una página de 62 KB tarda 4,7 s; una de ~500 KB atasca un worker minutos | Alta |
| 8.1 | SSRF: `validate.py` exige https pero acepta IPs privadas/loopback/metadata, puertos arbitrarios, userinfo y DNS→privado; el excerpt se commitea en público (exfiltración no ciega) | Media |
| 8.2 | Redirects sin validar: downgrade https→http y salto a hosts privados; nunca se comprueba la URL final | Media |
| 8.3 | `check.py` no valida esquema: sin `validate.py` delante, `file://` se abre en local (defensa en profundidad ausente) | Media |
| 8.5 | El excerpt reconstruye HTML literal (`<img onerror=…>`); hoy no se renderiza en ningún sitio, pero es una trampa de XSS almacenado para el próximo render o consumidores del dataset | Media-baja |
| 8.6 | `changes.json:source_url` sin validar esquema → `href="javascript:…"` clicable en `/changes/` y RSS | Media-baja |
| 7.2 | Retry de todo error (incl. 404/403), sin gzip ni peticiones condicionales: GET completo diario de 627 páginas | Baja |
| 7.3 | `checked_at` cambia a diario en 557 snapshots → commit diario aunque nada haya cambiado | Baja |
| 8.7 | Inyección Markdown en README: `cell()` solo escapa `\|` y saltos; nombre/URL pueden inyectar enlaces/imágenes | Baja |
| 8.9 | Token `contents:write` presente (persistido por checkout) durante el fetch/parseo de 627 páginas no confiables; actions sin pin por SHA | Baja |
| 8.8/8.10 | Inyección de script en workflow y exposición de secretos: limpios (verificado) | — |
| 7.4/7.5 | Build/gen/validate ≈0,8 s medidos; coste Actions = 0 en repo público con runner estándar | — |

---

# Frente 7 — Rendimiento / coste

## 7.0 Estimación de runtime

Parámetros (`scripts/check.py:43-50`): `MAX_WORKERS=12`, `TIMEOUT_SECONDS=20`,
`RETRIES=1` (+1 s de sleep), `MAX_READ_BYTES=4 MB`. 627 URLs.

| Escenario | Fetch estimado |
|---|---|
| Media 0,5 s/URL, sin retries | ~26 s |
| Media 1 s/URL | ~52 s |
| Media 2 s/URL | ~1,7 min |
| Media 3 s/URL | ~2,6 min |
| Media 5 s/URL | ~4,4 min |
| 15 % agota timeout en ambos intentos (41 s c/u), resto 1 s | ~6,1 min |
| 30 % agota timeout, resto 1 s | ~11,3 min |
| 100 % agota timeout (caída sistémica DNS/red) | **~35,7 min** |

(Empaquetado perfecto entre 12 workers; la cola real añade el tiempo de la URL más
lenta que quede al final.) Sumando checkout + setup-python + commit (~0,5–1 min) y
validate/build/gen medidos en 0,09 + 0,10 + 0,61 s, un run típico debería cerrar en
**~1,5–4 min**. Hay holgura de sobra en el caso normal.

## 7.1 [Alta] El timeout de 30 min no cubre el peor caso, y al matar el job se pierde todo

Evidencia:

- Peor caso «educado»: 627 URLs × (20 s + 1 s + 20 s) / 12 workers ≈ 35,7 min
  > `timeout-minutes: 30` (`weekly-check.yml:20`).
- Peor caso real es peor: el `timeout=20` de `urlopen` (`check.py:116`) es timeout
  de socket por operación, no deadline total. Un servidor slow-drip que mande
  1 byte cada 19 s mantiene el worker ocupado hasta el cap de 4 MB; cada redirect
  (hasta ~10) abre conexión nueva con su propio timeout; la resolución DNS tampoco
  está acotada por ese valor. No existe deadline global en `check.py`.
- El guardado es solo al final: `snapshots.json`/`changes.json` se escriben en
  `check.py:276-278`, tras completar todo el `pool.map`. Si Actions mata el job a
  los 30 min, no se guarda ni se commitea nada: se pierde el día entero y al día
  siguiente se repite el mismo trabajo. Justo en el escenario de caída sistémica
  (cuando el umbral de fallo del 15 % pretendía salvar progreso parcial) el timeout
  llega antes que el guardado.
- Memoria: `results` (`check.py:226-229`) retiene el **texto completo normalizado**
  de las 627 páginas, no solo el excerpt de 500 chars. Teórico peor caso ~627 ×
  varios MB ≈ GBs retenidos, más 12 × 4 MB crudos concurrentes y las copias que
  hacen las dos pasadas regex. En el runner público (16 GB) no debería morir, pero
  es retención innecesaria: basta guardar excerpt + hash.
- `concurrency: cancel-in-progress: false` encola en vez de cancelar: un run
  colgado 30 min retrasa el manual, y GitHub solo conserva un run pendiente por
  grupo. Correcto para no pisar snapshots, pero agrava el coste de un cuelgue.

Fix (en orden de valor):

1. Deadline global en `check.py` (p. ej. 20 min) con `as_completed(timeout=…)`;
   al vencer, guardar snapshots/changes parciales y salir con código ≠ 0. Así el
   timeout de Actions deja de ser el mecanismo de corte y ningún día se pierde
   entero.
2. Guardar solo `(excerpt, hash)` por servicio en `results`, no el texto entero.
3. Bajar `TIMEOUT_SECONDS` a 10 s (una página de precios que no responde en 10 s
   mañana probablemente sí; el retry ya cubre el fallo transitorio). Con 10 s el
   peor caso educado baja a ~18 min.
4. Subir workers a 16–24 solo si se añade límite por host (hoy el host más repetido
   tiene 5 URLs, así que 12 concurrentes ya es educado; el cuello no es el ancho).

## 7.2 [Baja] Retry indiscriminado, sin gzip ni condicionales

- `fetch_html` (`check.py:110-124`) reintenta **todo** error, incluidos 404/403
  permanentes: cada página muerta o con bot-wall cuesta 2 peticiones diarias para
  siempre. Fix: reintentar solo errores de red/timeout y 5xx/429 (con backoff +
  jitter; hoy sleep fijo de 1 s, sin respetar `Retry-After`).
- `urllib` no manda `Accept-Encoding: gzip` por defecto: se descarga HTML sin
  comprimir de 627 páginas a diario. Típico (supuesto 100–300 KB/página):
  ~60–190 MB/día; techo por el cap: 627 × 4 MB ≈ 2,5 GB/día. En Actions el ancho
  de banda no se factura, pero es carga gratuita sobre 627 sitios ajenos y más
  tiempo de fetch. Fix: pedir gzip y descomprimir, o al menos `Accept-Encoding`.
- Sin `ETag`/`If-Modified-Since`/`If-None-Match`: no se puede ahorrar el cuerpo
  aunque la página no cambie (el hash necesita el texto, pero un 304 lo evita).
  Requiere guardar validadores en snapshots; mejora opcional, no urgente.
- 1 URL duplicada (626 únicas de 627) se fetchea dos veces: trivial, dedupe por
  URL si se toca el código.

## 7.3 [Baja] Commit diario garantizado por `checked_at`

`check.py:269-274` reescribe cada snapshot con `checked_at = hoy` aunque el hash no
cambie. Resultado: `data/snapshots.json` (399 KB, 557 entradas) difiere cada día y
el bot commitea a diario aunque ninguna página haya cambiado (~557 líneas de diff
diarias en el historial, para siempre). No es coste de Actions, es ruido de
historial y crecimiento del repo (hoy `.git` ≈ 22 MB). Fix: actualizar `checked_at`
solo cuando cambie hash/excerpt, o mover la fecha de última comprobación a un
resumen único (p. ej. un campo global), o no commitear si solo cambió `checked_at`.

## 7.4 Build/gen: coste despreciable hoy, O(n²) mañana

Medido en copia local (2 pasadas, esta VM): `validate.py` 0,09–0,12 s,
`build_readme.py` 0,09–0,11 s, `gen_pages.py` 0,60–0,63 s (627 páginas de servicio,
647 archivos en `site/`, 4,9 MB; `write_if_changed` relee cada archivo, bien).
El checkout + setup-python probablemente cuestan más que los tres scripts juntos.

Único término cuadrático: `alternatives()` en `gen_pages.py` compara cada servicio
con todos (627 × 626 ≈ 392 k pares). Extrapolación burda si todo el tiempo fuera
ese bucle: ~3,4 s a 1.500 servicios, ~14 s a 3.000, ~55 s a 6.000. No es problema
hasta varios miles; cuando lo sea, indexar por `use_cases`/`category` lo vuelve
casi lineal. `build_readme.py` es O(categorías × servicios), irrelevante.

## 7.5 Coste de GitHub Actions: cero, con margen incluso si fuera privado

- Repo público + runner estándar (`ubuntu-latest`): según la documentación de
  billing de GitHub, el uso de runners estándar en repos públicos es gratuito y no
  consume la cuota incluida (https://docs.github.com/en/billing/concepts/product-billing/github-actions).
  No se usan larger runners (esos sí se cobran en público), ni artifacts ni caché:
  coste esperado **0 USD/mes** con independencia de que el run dure 2 o 30 min.
- Incluso si el repo pasara a privado: plan Free incluye $12/mes de cómputo
  (≈2.000 min Linux estándar a $0,006/min según la misma doc). Un run diario de
  5 min ≈ 152 min/mes; de 10 min ≈ 304; incluso pegado al cap de 30 min a diario
  ≈ 913 min/mes, dentro de la cuota. El coste no es una restricción de diseño;
  la restricción real es el timeout y la pérdida de progreso (7.1).

---

# Frente 8 — Seguridad

## 8.1 [Media] SSRF vía `source_url`: https sí, destino no

`validate.py:55-59` solo exige `scheme == "https"` y `netloc` no vacío. Probado
localmente, `is_https_url` devuelve `True` para todo esto:

```
https://127.0.0.1/admin
https://169.254.169.254/latest/meta-data/
https://10.0.0.5:8443/
https://[::1]/
https://2130706433/          (127.0.0.1 en decimal)
https://0x7f000001/          (127.0.0.1 en hex)
https://user:pass@example.com/
https://example.com:22/
https://localhost/
https://foo.local/
https://example.com/a b
```

Y aunque el literal fuera público, un hostname controlado por el atacante puede
resolver a IP privada (A/AAAA → 10/172.16/192.168/169.254/::1) o hacer DNS
rebinding entre la validación y el fetch: no hay resolución ni comprobación de IP
en ningún punto (`check.py:115-116` pasa la URL tal cual a `urlopen`).

Por qué importa pese a la puerta del PR mergeado:

- **No es ciego**: si el destino interno responde con ≥200 chars de texto sin
  marcadores captcha, los primeros 500 chars quedan en `snapshots.json`
  (`check.py:269-274`) y, si cambia, en `changes.json` — ambos commiteados a un
  repo público. Los errores de fetch se imprimen en logs públicos de Actions
  (`check.py:238`), lo que da oráculo de puertos/hosts internos del runner.
- Puerto arbitrario + userinfo: `https://user:pass@host-interno:puerto/` permite
  sondear servicios internos del runner y mandar credenciales Basic a quien sea.
  El runner de GitHub es efímero y sin red interna valiosa más allá del metadata
  endpoint (que en Azure/GCP exige cabecera especial que urllib no manda), así que
  el impacto práctico hoy es bajo; el riesgo crece si el bot corre algún día en
  self-hosted, en local con `--baseline` (documentado en CONTRIBUTING), o si el
  dataset se importa sin revisión.
- La validación actual da falsa sensación de cierre: «https-only» suena a SSRF
  resuelto y no lo está.

Fix:

1. En `validate.py`: rechazar userinfo, puerto distinto de 443/ausente, hostname
   `localhost`/`*.local`/`*.internal`, y literales IP no globales usando
   `ipaddress.ip_address(host).is_global` (cubre loopback/privada/link-local/
   reservada y las formas decimal/hex si se normalizan antes; ojo: `ipaddress`
   no parsea `2130706433`, hay que rechazar hostnames que sean solo dígitos/hex).
2. En `check.py` (defensa en profundidad, ver 8.3): resolver el hostname y
   rechazar si **alguna** A/AAAA no es global, antes de conectar. Esto deja una
   ventana TOCTOU de rebinding; cerrarla del todo exige conectar a la IP validada
   con SNI/Host manuales. Para este bot, validar resolución + redirects (8.2) es
   proporción razonable; documentar el residual.
3. Rechazar espacios y caracteres de control en la URL (ver también 8.7).

## 8.2 [Media] Redirects seguidos sin validar destino ni esquema

`urllib.request.urlopen` sigue redirects por defecto (hasta ~10, con detección de
bucles — verificado localmente que un bucle termina en error) y el código nunca
inspecciona `r.geturl()`: el snapshot guarda la URL original (`check.py:272`), no
la final. Probado con servidor local: un 302 a `http://127.0.0.1:…/plain` se sigue
y devuelve 200. Es decir:

- Una página oficial comprometida o con open-redirect puede mandar el bot a
  `http://` (downgrade, MITM en el camino) o a un host privado/metadata, saltándose
  cualquier validación que se añada solo sobre la URL inicial (8.1).
- Lo que sí está cerrado: redirect a `file://` lo rechaza el propio urllib
  («Redirection to url 'file://…' is not allowed», verificado).
- Bonus de integridad: si la página oficial redirige a otra (dominio nuevo, página
  de login), el bot hashea el destino sin que nadie lo note; el flag de cambio
  salta, pero la causa queda oculta.

Fix: opener con `HTTPRedirectHandler` propio que revalide cada salto con las
mismas reglas de 8.1 y exija https en todos los saltos; registrar la URL final en
el snapshot y avisar si el host final difiere del inicial.

## 8.3 [Media] `check.py` y `gen_pages.py` confían ciegamente en que validate corrió antes

- `fetch_html` no valida esquema: probado que `urllib.request.urlopen("file:///etc/hostname")`
  abre el archivo local sin error. En CI lo mitiga el orden del workflow
  (`validate.py` antes que `check.py`, y un fallo detiene el job). Pero
  CONTRIBUTING documenta correr `check.py` suelto en local (`--limit`, `--only`,
  `--baseline`), y cualquier reordenación futura del workflow abre lectura de
  archivos locales con excerpt commiteado. `check_one` además cae a `service["url"]`
  si falta `source_url` (`check.py:144`), otra URL sin validar en ese punto.
- Mismo patrón en `gen_pages.py`: escribe en `SITE / "services" / s["id"] / "index.html"`
  confiando en que `id` es slug; un `id` con `../` (si validate no corrió) escribe
  fuera de `site/`. `build_readme.py` igual de confiado.
- Fix barato: que `check.py` rechace cualquier URL que no pase el mismo
  `is_https_url` (+ reglas 8.1) antes de fetchear, y que `gen_pages.py` valide
  `id`/`category` como slug antes de usarlos como ruta. La validación en el punto
  de uso, no solo en el paso anterior del pipeline.

## 8.4 [Alta] DoS cuadrático por regex sobre contenido no confiable

`normalize_text` y `legacy_hash_text` (`check.py:92-107`) quitan script/style con
`re.sub(r"<script.*?</script>|<style.*?</style>", …, flags=re.S)`. Con etiquetas
`<script>` **sin cerrar**, cada intento escanea hasta el final: comportamiento
cuadrático. Medido localmente con `normalize_text`:

| Entrada | Tiempo |
|---|---|
| `<script>` × 1.000 (7 KB) | 0,05 s |
| `<script>` × 2.000 (15 KB) | 0,29 s |
| `<script>` × 4.000 (31 KB) | 1,08 s |
| `<script>` × 8.000 (62 KB) | 4,67 s |
| `<script>` × 50.000 (390 KB) | no terminó; proceso matado tras >10 s |

Extrapolando la cuadrática: ~500 KB de `<script>` sin cerrar ≈ 5 min por pasada,
y hay **dos** pasadas por página (normalize + legacy). El cap de lectura es 4 MB
(`check.py:50`), que en el peor caso son horas de CPU en un worker. Una sola
página oficial comprometida (o un `source_url` de PR a un servidor del atacante)
atasca 1 de 12 workers; doce páginas así paran el bot entero hasta que Actions lo
mata a los 30 min — y por 7.1 se pierde el día completo. No hace falta mergear
nada malicioso: basta que un sitio de los 627 sirva HTML patológico o sea
comprometido.

Fix: sustituir el strip por regex con `html.parser.HTMLParser` de la stdlib
(recoger texto, saltar contenido de script/style): lineal y sin dependencias.
Alternativas menores: cap de entrada para parseo (p. ej. 512 KB) y/o contar
aperturas sin cierre antes del regex. Añadir test con la entrada patológica de
arriba. De paso, una sola pasada produce texto y hash (hoy se parsea dos veces).

## 8.5 [Media-baja] Excerpt/diff: HTML literal almacenado, hoy no renderizado

Flujo verificado: página → `normalize_text` quita etiquetas y **después** hace
`html_lib.unescape` (`check.py:95-98`) → excerpt de 500 chars a `snapshots.json` y
`old_excerpt`/`new_excerpt`/`diff_snippet` a `changes.json` (`check.py:248-259`) →
`build_readme.py:124-127` copia `changes.json` a `site/data/changes.json` (público).

Probado: una página con `&lt;img src=x onerror=alert(1)&gt;` produce excerpt con
el literal `<img src=x onerror=alert(1)>`. Es decir, el excerpt es texto no
confiable que **contiene** markup listo para ejecutar si alguien lo inserta con
`innerHTML` o lo renderiza como Markdown/HTML sin escapar.

Hoy no hay XSS explotable por esta vía, verificado por grep: ni `gen_pages.py` ni
`site/app.js` ni `build_readme.py` renderizan excerpt/diff en ningún sitio. La
página `/changes/` y la lista de la home muestran solo fecha/servicio/summary,
con `esc()` en ambos (`gen_pages.py:376-386`, `app.js:731`), el summary del bot es
una cadena fija (`check.py:253`), y el RSS escapa con `xml_escape`
(`gen_pages.py:421-425`). En `app.js` además los enlaces pasan por `safeUrl()`
(solo http/https, `app.js:19-26`) y todo campo interpolado va con `esc()`.

El riesgo es latente, no actual: (a) el primer render futuro de excerpt/diff sin
escapar = XSS almacenado servido desde el propio dominio; (b) consumidores
externos del dataset MIT que lo embeban; (c) la CSP de `site/_headers` lleva
`script-src 'self' 'unsafe-inline'` (hay un `<script>` inline en `index.html`),
así que la CSP no frenaría un `onerror` inyectado. Fix: dejar escrito en el
código/datos que excerpt/diff son texto no confiable y deben escaparse al
renderizar (idealmente un test que grepee `excerpt` en templates), o neutralizar
`<`/`>` en el excerpt al guardarlo si no se necesita fidelidad. Y sacar el script
inline de `index.html` a un archivo para poder quitar `'unsafe-inline'`.

## 8.6 [Media-baja] `changes.json` no se valida: `javascript:` clicable en /changes/ y RSS

`validate.py` solo valida `services.json`. `gen_pages.py:382-383` pone
`c["source_url"]` de `changes.json` en un `href` con `esc(quote=True)`: eso impide
romper el atributo, pero no filtra el esquema. Una entrada curada (o de PR) con
`"source_url": "javascript:alert(1)"` o `data:text/html,…` genera un enlace
clicable que ejecuta en el origen del sitio (la CSP con `'unsafe-inline'` no lo
bloquea); en RSS va como `<link>` (`gen_pages.py:411-423`), donde algunos lectores
también lo harían clicable. Las entradas que escribe el bot son seguras (copian el
`source_url` ya validado https de services), así que el vector es edición humana/PR
de `changes.json` — pero es exactamente el archivo que un contribuidor tocaría para
añadir un cambio curado, y nadie lo valida.

Fix: aplicar en `gen_pages.py` la misma regla que `app.js:safeUrl` (solo https,
idealmente) a todo `href` que venga de datos, y/o extender `validate.py` a
`changes.json` (esquema https, fecha, campos conocidos).

## 8.7 [Baja] Inyección Markdown en README vía campos del dataset

`build_readme.py:22-24` (`cell`) solo escapa `|` y saltos de línea; nombre,
`free_tier` y `expires` se interpolan tal cual y `url`/`source_url` van crudos
como destino de enlace (`build_readme.py:88-93`). Como `validate.py` acepta
espacios y paréntesis en la URL (probado: `https://example.com/x)(https://evil.example`
y `https://example.com/a b` dan `True`), un PR puede inyectar enlaces o imágenes
arbitrarias en el README (spoofing, tracking pixel, enlace de phishing con texto
de confianza). GitHub sanitiza el HTML resultante (sin script/onerror/`javascript:`),
así que no es XSS; es integridad de contenido. Fix: escapar también `[ ] < > \``
en `cell()` y rechazar en `validate.py` URLs con espacios, paréntesis, comillas o
controles.

## 8.8 Inyección de script en el workflow: limpia

Verificado en `weekly-check.yml` completo (47 líneas, único workflow):

- Triggers: solo `schedule` y `workflow_dispatch` **sin inputs**. No hay
  `pull_request`/`pull_request_target`/`issue_comment`: no existe el patrón
  «pwn request» ni código de PR ejecutándose con token.
- Ningún `${{ … }}` interpolado dentro de `run:`; el único valor dinámico,
  `"${GITHUB_REF_NAME}"` (`:46-47`), se expande como variable de entorno entre
  comillas: el valor no se re-evalúa como shell, un nombre de rama con `$(…)`
  no ejecuta nada. Patrón correcto.
- Mensaje de commit y `user.name` fijos; el contenido de las páginas nunca llega
  a shell (solo a JSON). `workflow_dispatch` sobre una rama arbitraria ejecuta el
  código de esa rama con `contents:write`, pero eso exige acceso de escritura al
  repo: aceptable, es el mismo privilegio que mergear.

## 8.9 [Baja] Token y cadena de suministro

Bien: `permissions: contents: write` y nada más (`weekly-check.yml:8-9`) — sin
`pull-requests`, `issues`, `actions` ni `id-token`. Cero dependencias instaladas:
ni pip ni npm en el workflow, todo stdlib de Python. Es la superficie de supply
chain mínima posible.

Mejorable:

- El job que fetchea y parsea 627 páginas no confiables es el mismo que tiene el
  token de escritura, y `actions/checkout@v4` por defecto persiste las
  credenciales en `.git/config` durante todo el job. Hoy el contenido no
  confiable es solo datos (sin eval), pero si mañana un parser ejecuta algo
  (8.4 es DoS, no RCE), el token está a mano. Fix: `persist-credentials: false`
  en el checkout y token solo en el paso de commit, o dos jobs (check sin
  permisos → commit con write).
- `actions/checkout@v4` y `actions/setup-python@v5` van por tag mayor flotante,
  no por SHA: un tag movido/comprometido (patrón tj-actions) ejecutaría código
  ajeno con el token write. Son actions de primera parte, riesgo bajo; pin por
  SHA + Dependabot de actions lo cierra casi gratis. Igual, `ubuntu-latest` y
  Python `3.12` flotan de parche: normal y aceptable, pero que conste.

## 8.10 Secretos y logs: limpio, con dos notas

- Ningún `secrets.*` referenciado; la única variable de entorno leída es
  `FREE_TIER_FAIL_THRESHOLD` (`check.py:81`), no secreta. La dirección de
  donación en código es pública por diseño.
- Logs: se imprimen id de servicio (slug validado), errores de fetch (incluyen
  URL y motivo, parcialmente influidos por el servidor) y contadores. Inyección
  de comandos de workflow (`::add-mask::` etc.) vía esos errores: el id no puede
  llevar `:` ni saltos (slug), `validate.py` imprime valores con `!r` (escapa
  saltos), y el reason HTTP no puede contener salto de línea crudo. Riesgo
  residual bajo; si se quiere cerrar, sanear saltos/`::` al imprimir errores.
- Nota: un `source_url` con token en query string (`?api_key=…`) quedaría
  commiteado en snapshots/README/site y en logs. Hoy hay 14 URLs con query
  (ninguna con userinfo ni puerto raro). Rechazar userinfo (8.1) y avisar en
  validate si la query huele a credencial (`key|token|secret|password`).
- TLS: `urlopen` verifica certificados por defecto; no hay contexto inseguro en
  el código. User-Agent identifica al bot con URL del repo (`check.py:41`):
  correcto y educado.

---

## Orden de arreglo sugerido

1. **8.4** Parser lineal (`html.parser`) + test patológico. Es el único hallazgo
   disparable sin mergear nada: basta una página de las 627 comprometida o rara.
2. **7.1** Deadline global con guardado parcial + retener solo excerpt/hash.
   Junto con 8.4, elimina la clase «día perdido entero».
3. **8.1+8.2+8.3** Validación de destino completa (IP global, sin userinfo/puerto,
   resolución, redirects https revalidados) aplicada en `validate.py` **y** en
   `check.py` en el punto de fetch.
4. **8.6+8.7** `safeUrl` https en `gen_pages.py`, validar `changes.json`, escapar
   Markdown y endurecer formato de URL en validate.
5. **8.5** Marcar excerpt/diff como no confiables (comentario + test de grep) y
   quitar `'unsafe-inline'` de la CSP moviendo el script inline a archivo.
6. **7.2/7.3/8.9** Retry solo transitorios + gzip, dejar de commitear por
   `checked_at`, `persist-credentials: false` y pin de actions por SHA.
