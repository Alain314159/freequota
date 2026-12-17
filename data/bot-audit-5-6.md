# Auditoría bot FreeQuota — Frentes 5 y 6

Fecha: 2026-12-17. Alcance: `scripts/check.py`, `scripts/build_readme.py`,
`scripts/gen_pages.py`, `.github/workflows/weekly-check.yml` (y
`scripts/validate.py` como contexto). Solo lectura: no se modificó código ni
datos (solo el reclamo en `data/PIZARRA-BOT.md` y este informe).

Estado medido al empezar: **627 servicios, 557 snapshots (70 sin baseline),
42 entradas en `changes.json`** (13 `type:"flagged"` + 4 legacy del bot +
25 curadas). Durante la auditoría otro frente modificó en local
`data/changes.json`, `data/snapshots.json` y `site/` (42→44 entradas): ver
hallazgo 6.4, no es un escenario teórico.

Severidad: **P1** = pérdida silenciosa de datos/detecciones o bot muerto sin
aviso; **P2** = degradación invisible o corrupción recuperable a mano;
**P3** = riesgo menor/local.

---

## Frente 5 — Failure visibility

### La matemática del umbral (corrección a la premisa)

El denominador **no es 557**: `check.py:288` divide por `len(selected)` y el
workflow corre sin `--only/--limit`, o sea los **627** servicios, tengan o no
baseline.

| Denominador | 15 % | Fallos en verde (silencio) | Primer fallo que alarma |
|---|---|---|---|
| 627 (real, workflow) | 94,05 | **94** (14,99 %) | **95** (15,15 %) |
| 557 (solo baselined, hipotético) | 83,55 | 83 (14,90 %) | 84 (15,08 %) |

Consecuencia: los **70 sin baseline pueden fallar todos, todos los días, más
otros 24 con baseline**, y el workflow sigue verde con la cobertura congelada
en 557/627 para siempre. No hay alarma por servicio ni por antigüedad:
`checked_at` de un snapshot puede quedar meses atrás y el README sigue
contándolo como cubierto (`build_readme.py:35-36` solo mira que exista hash,
no su fecha).

### 5.1 [P1] Cuando la alarma salta, el trabajo del día se tira

`check.py:277-278` guarda snapshots/changes y *después* devuelve 1 si se supera
el umbral (`check.py:288-294`); el docstring promete «partial progress is not
lost». En el workflow es falso: ningún paso lleva `if: always()` /
`!cancelled()`, así que si `check.py` sale ≠0, GitHub salta
build_readme/gen_pages/**commit** y el runner efímero se descarta con los
snapshots y flags del día. Lo mismo si falla `validate.py` (antes),
`build_readme.py`/`gen_pages.py` (después de check) o el `git push`: todo lo
detectado ese día desaparece del repo. Al día siguiente se re-detecta contra
el snapshot viejo — si la página cambió dos veces, el estado intermedio se
perdió; y si el fallo persiste (p. ej. >15 % de forma permanente), **nunca se
commitea nada**: ni flags, ni baselines nuevos, ni `checked_at`. El bot puede
estar detectando cambios a diario y publicando cero.

Fix: paso de commit con `if: ${{ !cancelled() }}` (commitea lo parcial) y un
paso final de alarma que falle/cree issue; o separar «persistir» de «alarmar»
en dos jobs. Corregir el docstring.

### 5.2 [P1] Nadie está configurado para enterarse: cero notificación en el repo

El workflow no tiene paso de notificación, ni `::error`/`::warning`
annotations, ni `$GITHUB_STEP_SUMMARY`, ni artifact, ni creación de issue
(grep sin resultados en `.github/` y `scripts/`). Todo depende de la
configuración personal de GitHub del dueño, invisible en el código:

- Según la doc de GitHub, las notificaciones de un workflow *scheduled* van
  **solo** a quien creó el workflow (o a quien editó el cron por última vez, o
  a quien lo re-habilitó), y solo si esa persona tiene activadas las
  notificaciones de Actions (email/web) en su cuenta.
  <https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs>
- Si están desactivadas, **nadie recibe nada**: ni en fallo, ni con 94 fallos
  en verde, ni con flags nuevos. Los fallos bajo el umbral solo existen como
  líneas `! id: error` en el log del run (`check.py:238`), que nadie mira si
  el run es verde. El commit del bot lleva mensaje fijo
  `chore: daily free-tier re-check` sin conteos de ok/failed/changed/flagged,
  así que ni el historial de commits cuenta qué pasó.

Fix: al fallar (y al superar un umbral menor, ver 5.3) crear/actualizar un
issue con `gh issue create` (permiso `issues: write`) deduplicado por título;
escribir resumen en `$GITHUB_STEP_SUMMARY`; meter conteos en el mensaje de
commit. Verificar a mano que las notificaciones de Actions están activadas en
la cuenta — no se puede comprobar desde el repo.

### 5.3 [P2] Degradación parcial bajo el umbral: invisible e ilimitada en el tiempo

- Hasta **94 servicios muertos al día, indefinidamente, en verde** (ver tabla).
  No hay memoria entre runs: no se persiste la lista de fallos, no hay conteo
  de fallos consecutivos por servicio, no hay comparación con ayer, no hay
  alarma por `checked_at` viejo. Un 10 % de la base (62 servicios) puede
  pudrirse sin que nada cambie de color.
- La cobertura 557/627 del README es un contador de hashes existentes, no de
  frescura: puede decir 557/627 con 94 snapshots de hace un año.

Fix: persistir un reporte de run (`data/last-run.json`: fecha, ok/failed/
changed/flagged, ids fallidos) y alarmar por (a) tasa >15 %, (b) cualquier
servicio con `checked_at` >7 días o sin baseline >7 días, (c) salto de fallos
vs. ayer. Publicar «snapshots frescos (<48 h): N/627» en el README en vez de
solo existencia de hash.

### 5.4 [P1] Flags sin revisión se pierden en silencio (y se publican sin revisar)

- Al detectar cambio, el snapshot se actualiza en el mismo run
  (`check.py:269-275`): la detección es de un solo disparo. Si nadie revisa la
  entrada `flagged`, al día siguiente la página ya coincide con el snapshot
  nuevo y **nunca se vuelve a flaggear**. No hay campo `status`
  (pending/reviewed), ni issue, ni asignación, ni recordatorio.
- `trim_changes` capa el bot a 200 entradas (`check.py:49,180-190`): una
  oleada de >200 cambios (o un backlog sin revisar) **borra los flags más
  viejos sin revisar** en el mismo run; solo quedan en el historial git.
- A la vez, `gen_pages.py:367-392,410-427` publica *todas* las entradas de
  `changes.json` en `/changes/` y en el RSS sin filtrar `type:"flagged"`,
  aunque la metodología generada afirma que un flag «is only published after
  the new limit has been read» (`gen_pages.py:474`). Hoy los flags sin revisar
  salen en público y por RSS como si fueran cambios confirmados, y a la vez
  nadie tiene una cola de revisión.

Fix: cola explícita — campo `status:"pending"` en flags, issue semanal (o al
superar N pendientes) con la lista, no podar flags `pending` en el trim, y
excluir `type:"flagged"` pendientes de `/changes/`+RSS (o etiquetarlos
«sin verificar» de forma visible).

### 5.5 [P2] Muertes silenciosas: ausencia de run = ausencia de alarma

No hay heartbeat ni dead-man switch: si el workflow no corre, no se genera
ningún evento de fallo que notificar.

- **60 días sin actividad**: en repos públicos GitHub desactiva los scheduled
  workflows tras 60 días sin actividad del repo. Mientras el bot commitee a
  diario (lo hace: `checked_at` cambia cada día que algo fetchea bien) hay
  actividad; pero si entra en fallo permanente (5.1: no commitea) y el humano
  no toca el repo, a los 60 días GitHub lo apaga del todo y ni siquiera quedan
  runs rojos.
  <https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows>
- **Forks**: en un fork público los scheduled workflows nacen desactivados;
  un fork mostraría el README prometiendo chequeo diario con datos congelados
  y ningún aviso.
- Desactivación manual, Actions apagado en settings, cron solo corre en la
  rama por defecto (si cambia la default o se renombra `main`, el schedule
  deja de disparar), delays/drops de schedule de GitHub bajo carga: todos
  silenciosos por diseño.
- El badge del README refleja el último run, no la frescura: puede seguir
  verde semanas después de la última ejecución.

Fix: monitor externo de heartbeat (p. ej. healthchecks.io free / cron de otro
repo que compruebe la fecha del último commit del bot o de
`data/last-run.json` y avise si >48 h). Es la única pieza que detecta «no
corrió».

### 5.6 [P3] Exit codes y override del umbral

- Códigos: `0` ok, `1` umbral superado, `2` ids desconocidos en `--only`
  (`check.py:219-220`), y cualquier excepción no capturada (JSON corrupto,
  KeyError en un servicio sin `url`/`name`) sale con traceback y código 1,
  indistinguible del umbral en el workflow. `build_readme.py`/`gen_pages.py`
  igual: excepción = 1 (gen_pages además `SystemExit` si la dirección de
  donación no coincide con `site/index.html`).
- `FREE_TIER_FAIL_THRESHOLD` no se fija en el workflow (vale el 0,15 por
  defecto), pero el parser no valida rango (`check.py:82-91`): negativo →
  falla siempre incluso con 0 fallos; `150` → 1,5 → nunca alarma; `nan` →
  comparación siempre falsa → nunca alarma. Un valor inválido solo deja un
  warning en el log y sigue con 0,15.
- En runs parciales (`--only`/`--limit`) el denominador es el subconjunto:
  1 servicio que falla de 1 = 100 % = exit 1. Correcto, pero a tener en
  cuenta en chunked runs.

Fix: validar/clamp del env (0–1 tras normalizar, rechazar nan/inf), y códigos
de salida distinguibles o mensaje `::error::` por causa.

---

## Frente 6 — Data corruption risks

### 6.1 [P1] Escrituras no atómicas y en el orden que pierde flags

`check.py:277-278` escribe con `write_text` directo (trunca en sitio, sin
temp+rename, sin fsync) y en este orden: **primero snapshots, después
changes**.

- Crash/kill/timeout/disco lleno entre ambas escrituras: snapshots ya tienen
  el hash nuevo, `changes.json` no tiene el flag → al siguiente run la página
  «coincide» y **el cambio nunca se flaggea**. Pérdida permanente y silenciosa.
- Crash *durante* una escritura: archivo truncado/JSON inválido. El siguiente
  run muere en `json.loads` (`check.py:208-210`) antes de fetchear nada, y
  así cada día hasta que un humano restaure desde git. Igual con
  `services.json` corrupto: `validate.py` lo caza antes, pero
  snapshots/changes **no tienen validador** (validate solo mira services).
- En CI el commit-solo-si-todo-va-bien protege el repo de publicar el archivo
  truncado (el run falla y no commitea), pero a cambio convierte la
  corrupción en «bot parado hasta intervención manual». En local, un
  `git add data` tras un crash sí puede commitear el truncado.

Fix: escritura atómica por archivo (temp en el mismo directorio + `os.replace`
+ fsync), y **changes antes que snapshots**: si crashea entre medias, el
siguiente run re-detecta y el dedup por `new_hash` (`check.py:260-265`) evita
duplicar el flag. Añadir validación de esquema de snapshots/changes al cargar
y tras escribir (re-parsear lo escrito).

### 6.2 [P2] Sin validación de forma de snapshots/changes: un JSON válido pero raro rompe todo

`json.loads` sin chequeo de tipos: si `snapshots.json` es una lista,
`snapshots.get` explota; si una entrada de `changes.json` es un string,
`is_bot_flagged` hace `entry.get` y explota (`check.py:173-177`); si
`snapshots[id]` es un string, `old.get("hash")` explota. Todo ello = traceback
diario hasta arreglo manual, sin mensaje que diga qué entrada está mal.
`gen_pages.py:25-26` carga services/changes a nivel de módulo: un
`changes.json` truncado lo mata antes de generar nada, pero *después* de que
`build_readme.py` ya reescribió README y copió el changes truncado a
`site/data/` (no lo parsea, lo copia tal cual, `build_readme.py:124-127`).

Fix: validador de snapshots/changes en `validate.py` (tipos, campos, fechas) y
correrlo también *después* de check, antes de build/gen.

### 6.3 [P2] Protección de curados: funciona hoy, frágil por heurística

Lo bueno: `trim_changes` nunca poda entradas no-bot y el cap es solo del bot;
`check.py` nunca escribe `services.json`; los campos desconocidos de una
entrada curada sobreviven al reescribir.

Lo frágil:

- «Curada» se define por negación con heurística de texto
  (`check.py:173-177`): una entrada curada cuyo summary contenga
  «flagged for re-verification» se clasifica bot y **puede ser podada** tras
  200 flags más nuevos; un flag del bot editado a mano (sin `type` y con
  summary reescrito) se vuelve «curado» inmortal y nunca se poda.
- El trim conserva los **primeros** 200 bot en orden de lista, asumiendo
  newest-first. Si un humano ordena `changes.json` cronológico ascendente (el
  sitio ordena por fecha al mostrar, así que es plausible), el trim borra los
  flags **más nuevos** y conserva los viejos.
- Reescribir todo el archivo con `json.dumps(..., indent=2)` en cada run:
  reformatea cualquier edición manual (orden de claves se conserva, pero
  formato no), escapa no-ASCII como `\uXXXX` (ensure_ascii por defecto;
  semánticamente igual, diff ruidoso), y si el archivo editado a mano tenía
  claves duplicadas, `json.loads` se queda con la última y la otra se pierde
  en silencio al reescribir.
- Snapshots de servicios borrados/renombrados nunca se podan (hoy 0 huérfanos):
  si un id se reutiliza, hereda hash/excerpt del servicio anterior → flag
  falso o «ok» falso. Tampoco se compara el `source_url` guardado con el
  actual: editar el `source_url` de un servicio compara la página nueva
  contra el hash de la vieja y genera un flag espurio (hoy 0 mismatches).

Fix: campo explícito `curated: true` / `type:"curated"` (y migrar las 25+4
actuales), trim por fecha y no por posición, no podar pendientes (5.4), podar
snapshots huérfanos y re-baseline sin flag cuando cambia `source_url`.

### 6.4 [P2] Concurrencia: el workflow se protege de sí mismo, de nadie más

- Bien: `concurrency: free-tier-check` con `cancel-in-progress: false` evita
  dos runs de Actions a la vez.
- Push humano durante el run: el bot commitea sobre el checkout viejo y hace
  `git pull --rebase`. Si el humano tocó snapshots/changes/README/site →
  conflicto de rebase → paso falla → trabajo del día perdido (5.1). Si tocó
  solo `data/services.json`, el rebase pasa limpio pero README y
  `site/data/services.json` generados desde la versión vieja quedan commiteados
  **encima** del services nuevo: repo inconsistente sin conflicto textual que
  lo delate.
- Runs locales concurrentes (incl. `--only` por chunks): sin lockfile, ambos
  leen el mismo estado y el último `write_text` gana el archivo entero; flags
  y snapshots del otro se pierden. No es hipotético: durante esta auditoría el
  working tree cambió bajo nuestros pies por otro frente.
- `git add data README.md site` es ancho: commitea cualquier cosa que haya
  aparecido en `data/` o `site/` durante el run, no solo lo que el bot genera.

Fix: lockfile local (o negarse a correr si hay cambios sin commitear en los
archivos del bot), tras el rebase regenerar README/páginas antes de push (o
reintentar el run completo desde checkout fresco si hay conflicto), y
`git add` con la lista explícita de archivos generados.

### 6.5 [P2] build_readme/gen_pages pisan ediciones manuales y dejan huérfanos

- `README.md` se regenera entero (`build_readme.py:121`) y el aviso «never
  edit by hand» vive solo en el docstring del script: el README generado no
  lleva banner de «generated, do not edit». Una edición manual (p. ej. en la
  web de GitHub) desaparece en el siguiente run del bot, commiteada sin PR.
- Igual con todo lo que genera `gen_pages.py` bajo `site/` (páginas de
  servicio/hub/changes/about/methodology/sponsor, `404.html`, `_headers`,
  `feed.xml`, `sitemap.xml`): `write_if_changed` solo ahorra escrituras
  idénticas, no protege ediciones. Lo que sí respeta: `site/index.html`,
  `app.js`, `styles.css` nunca se tocan.
- Nunca se borra nada: la página de un servicio borrado/renombrado (o un hub
  retirado) queda en `site/services/<id>/` para siempre, desplegable e
  indexable con límites viejos aunque ya no salga en el sitemap. Hoy hay 627
  directorios = 627 servicios, sin huérfanos todavía.
- `build_readme.py` copia services/changes a `site/data/` con `shutil.copy`
  (trunca destino; crash a mitad = copia truncada en local) y si la fuente no
  existe deja la copia vieja sin avisar. Crash a mitad de `gen_pages.py` deja
  una generación mezclada (unas páginas nuevas, sitemap/feed viejos); en CI no
  se commitea, en local sí puede.
- La dirección de donación está hardcodeada en 3 sitios; gen_pages verifica
  contra `index.html`, build_readme no verifica contra nada.

Fix: banner `<!-- GENERATED by scripts/... do not edit -->` en README y
páginas, poda de directorios de servicios que ya no existen, copia atómica, y
fallar si falta una fuente en vez de dejar la copia vieja.

### 6.6 [P3] Encoding: correcto en CI por accidente de locale

- Ningún `read_text`/`write_text`/`shutil.copy` declara `encoding=`
  (check.py:206-210,277-278; build_readme.py:28,35,121; gen_pages.py:25-29,49-50).
  En el runner Ubuntu (UTF-8) va bien; en un entorno con locale ASCII/cp1252,
  leer `services.json` (39 servicios con no-ASCII) o escribir el README
  (emojis) explota o produce mojibake. Un BOM de editor Windows en un JSON
  rompe `json.loads` (no se usa `utf-8-sig`).
- `fetch_html` decodifica con `errors="ignore"` (`check.py:124-126`): bytes
  inválidos se descartan en silencio y el hash se calcula sobre texto mutilado;
  estable entre runs, pero el excerpt guardado puede no ser lo que dice la
  página.
- Python `json` acepta `NaN`/`Infinity` al leer (JSON inválido para el
  navegador): un `services.json` editado a mano con `NaN` pasaría validate
  según el campo, se copiaría tal cual a `site/data/` y rompería el
  `JSON.parse` del sitio. Y `json.dumps` sin `allow_nan=False` puede emitirlo.

Fix: `encoding="utf-8"` en todo (lectura con `utf-8-sig`), `ensure_ascii=False`
si se quiere preservar texto curado legible, `allow_nan=False` al volcar.

---

## Lo que está bien (no tocar)

- Un fetch fallido/captcha nunca re-baselinea: el snapshot viejo se conserva
  (`check.py:238-240`).
- Dedup de flags por `service_id`+`new_hash`; inserción determinista en orden
  de dataset pese al pool de hilos.
- `concurrency` sin cancelación; intento de `pull --rebase` antes de push.
- `validate.py` corre antes de check; check nunca escribe `services.json` ni
  edita límites por su cuenta.
- Trim que protege curados (la intención) y cap de flags acotado.
- `gen_pages.py` no toca `index.html`/`app.js`/`styles.css` y verifica la
  dirección de donación contra el index.

## Orden de arreglo recomendado

1. **Persistir aunque falle + issue de alarma** (5.1+5.2): commit con
   `!cancelled()`, issue deduplicado al fallar, resumen en step summary y en
   el mensaje de commit.
2. **Escritura atómica y orden changes→snapshots** (6.1) + validación de
   snapshots/changes (6.2).
3. **Cola de flags pendientes** con `status`, sin poda de pendientes y fuera
   de `/changes/`+RSS hasta revisar (5.4+6.3).
4. **Alarmas de degradación y heartbeat externo** (5.3+5.5): `last-run.json`,
   frescura de `checked_at`, dead-man switch >48 h.
5. Higiene: banner generated + poda de huérfanos (6.5), `git add` explícito y
   regenerar tras rebase (6.4), encoding explícito (6.6), clamp del umbral
   (5.6).
