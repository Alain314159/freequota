# Auditoría bot FreeQuota — Frentes 3 (snapshot baseline) + 4 (workflow YAML)

Fecha: 2026-12-17. Solo lectura (fetch de prueba sin escribir snapshots). Sin cambios de código.
Alcance: `data/services.json` (627), `data/snapshots.json` (557), `data/changes.json` (42),
`scripts/check.py`, `scripts/validate.py`, `.github/workflows/weekly-check.yml`.

## Resumen ejecutivo

- La baseline está **limpia hoy**: 557/627, 0 snapshots huérfanos, 0 drift de `source_url`
  snapshot↔servicio, todos `checked_at=2026-12-17` y `verified_at=2026-12-17`.
- Los 70 faltantes **no son un fallo transitorio**: re-probados hoy con el mismo UA/timeout
  de `check.py`, **0/70** producirían baseline. Es un punto ciego permanente y sesgado
  (49/70 son apps de consumo), no algo que el egress de GitHub Actions vaya a arreglar.
- El fallo más grave del workflow: **si `check.py` supera el umbral del 15% de fallos
  (o falla validate/build/gen, o hay timeout, o conflicto en el rebase), el paso de commit
  nunca corre y todo el trabajo del día se pierde** — pese a que `check.py` guarda
  snapshots/changes antes de salir con error, nadie los commitea ni los sube como artefacto.
- Margen estrecho: 70/627 = 11,2% de fallos permanentes contra umbral 15%; con 25 fallos
  más (95/627) el bot pasa de "verde con punto ciego" a "rojo y sin commitear nada".

---

## Frente 3 — Snapshot baseline integrity

### S1. ALTA — Punto ciego permanente de 70 servicios; GitHub Actions no lo arregla

Evidencia (fetch read-only 2026-12-17, UA `FreeQuota/1.0`, timeout 20s, 1 intento,
misma lógica `normalize_text`/`rejection_reason` de `check.py`): **0/70 baselinarían**.

| Causa | n | ids |
|---|---|---|
| 403 bot-wall (Cloudflare "Just a moment…", Vercel/Canva/CoinGecko challenge, "Attention Required") | 28 | brevo, deepl-api-developer, midjourney, poe-app, character-ai-app, gamma-app, canva-ai-app, quillbot-app, textcortex, looka, nightcafe, craiyon, julius-ai, genspark, quizlet, teal, jobscan, fitbod, tensor-art, turboscribe, scaleway-generative-apis, read-ai, vistacreate, scispace, gauth, course-hero, coingecko-api, mailgun |
| 200 pero shell JS/SPA (<200 chars de texto visible; p. ej. openai-api 15, duolingo 8, qwen-chat-app 4, mixo 0) | 22 | openai-api, udio, tensordock, kimi-app, qwen-chat-app, meta-ai-app, you-com-app, google-stitch, tldv, drift-salesloft, duolingo, seaart-ai, stable-audio, boomy, loudly, iflytek-spark-api, mixo, coze, nomic-atlas, finnhub, hubspot-crm, solvely |
| Conexión cortada sin respuesta (`RemoteDisconnected`, WAF/TLS fingerprint) | 15 | replit, leonardo-ai, tabnine, playht, webflow, describely, brainly, lexis-plus-ai, ltx-studio, featherless-ai, ubersuggest, supernormal, dora-ai, flowise, facetune |
| 429 (checkpoint/rate-limit) | 2 | contentful, realtor-com |
| 404 — `source_url` muerta | 2 | perplexity-app, beatoven |
| Timeout 20s | 1 | zety |

Sesgo: 49/70 `access_type=app`, 56/70 con free tier. Lo no vigilado es justo lo más
volátil (precios de apps de consumo: OpenAI, Poe, Canva, Duolingo, Leonardo…), mientras
lo vigilado es docs/API estables. El README declara la cobertura 557/627 (honesto),
pero "a bot re-checks source pages daily" no aplica a estos 70.

¿Lo arregla el egress de Actions? **No, salvo azar en casos sueltos:**
- 22 shells JS: deterministas, `urllib` no ejecuta JS desde ninguna IP.
- 2×404: URL muerta, igual en cualquier egress. Hay que corregir `source_url` ya
  (perplexity-app y beatoven figuran `verified_at=2026-12-17` con URL que hoy da 404:
  o se movió o se verificó por otra página).
- 43×403/corte: disparan por UA no-navegador + fingerprint TLS de `urllib` + reputación
  de IP datacenter. Los runners de Actions son rangos Azure conocidos, típicamente
  **peor** tratados por Cloudflare/Vercel que una IP cualquiera. Mismo UA y mismo cliente
  ⇒ mismo resultado esperado, quizá algún 429/403 suelto cambie de signo.

Fix: (a) buscar `source_url` alternativas estáticas para los 70 (docs/help sin Cloudflare,
`llms.txt`, páginas de precios en subdominio docs); (b) marcar en datos/README los
"no vigilables por bot" con cadencia de re-verificación manual y alerta por edad de
`verified_at`; (c) si se quiere cubrir los 22 shells, hace falta navegador headless
(solo para ese subconjunto), no otro egress.

### S2. ALTA — Los 70 fallos permanentes consumen el presupuesto del umbral (cliff)

`FAIL_THRESHOLD=0.15` sobre 627 ⇒ rojo a partir de 95 fallos. Hoy 70 (11,2%):
**25 fallos transitorios más** (una caída de Cloudflare, un DNS malo) y el run sale
con error — y por W1 no commitea nada. A la inversa, el umbral no distingue "70 conocidos
permanentes" de "70 nuevos": una regresión real de +20 quedaría verde y silenciosa.

Fix: excluir una allowlist de no-vigilables conocidos del denominador, y alertar por
**delta de cobertura** (hoy 557; si mañana 540, aviso) en vez de solo % absoluto.

### S3. MEDIA-ALTA — Drift services↔snapshots no se detecta (hoy limpio, mañana no)

Hoy: 0 huérfanos, 0 drift de URL, sin ids duplicados. Pero el código no lo garantiza:
- `check.py` guarda `source_url` en el snapshot pero **nunca lo compara** con el actual.
  Si un humano edita `source_url`, el siguiente run compara la página nueva contra el
  hash viejo ⇒ falso "page changed" en `changes.json`, y sobrescribe.
- Renombrar/borrar un `id`: el snapshot viejo queda huérfano para siempre (nunca se poda
  `snapshots`); si el id se reutiliza meses después, resucita un hash stale ⇒ falso flag
  o, peor, "ok" contra una baseline que no corresponde a la entrada actual.
- `validate.py` solo valida `services.json`: nadie valida esquema/coherencia de
  `snapshots.json` ni `changes.json` en CI. Un snapshot corrupto a mano pasa en verde.
- 4 de los 70 redirigen (tensordock, tldv, loudly, mixo) y el snapshot no guarda URL
  final: un cambio de destino de redirect con contenido parecido es invisible.

Fix: en `check.py`, si `old.source_url != url` ⇒ re-baseline silenciosa con nota (no flag);
podar huérfanos; extender `validate.py` a snapshots/changes (ids ⊆ servicios, hash hex,
`source_url` coincide); guardar `final_url`.

### S4. MEDIA — La baseline avanza antes de la re-verificación humana

Al detectar cambio, `check.py` flaggea **y sobrescribe el snapshot** en el mismo run.
Si nadie re-verifica, el cambio siguiente se compara contra el estado intermedio y el
original solo sobrevive como excerpt de 500 chars. Igual: un servicio nuevo se baselinea
en silencio en su primer fetch aunque sus límites ya estén stale contra `verified_at`,
y el bot nunca toca `verified_at` ni alerta por su edad (los 70 sin snapshot envejecerán
sin señal alguna; su `checked_at` ni existe).

Fix: guardar `pending_hash` separado hasta re-verificación, o al menos un informe de
edad (`verified_at`/`checked_at` > N días) en el run. Lo bueno: un fetch fallido **no**
toca el snapshot ni su `checked_at` — la edad es detectable si alguien la mira.

### S5. BAJA — Excerpts legacy y ruido de navegación

2 snapshots sin `excerpt` (nvidia-nim, openrouteservice): su primer cambio real saldrá
con "(no previous excerpt stored…)". Se autorrepara en el próximo run OK (sobrescribe
con excerpt). 123/557 excerpts contienen "skip to…" y la muestra típica es nav/menú
(groq, mistral, openrouter): el excerpt de 500 chars rara vez contiene el precio, así
que el diff del flag aporta poco para re-verificar. Hashes duplicados: solo 2 pares
(gitlab-ci/gitlab-duo misma URL; claude-app/claude-code difieren solo en `?currency=USD`)
— legítimo, no es corrupción.

### S6. BAJA — Churn diario por `checked_at`

Cada run OK reescribe `checked_at` de ~557 entradas ⇒ commit diario garantizado aunque
ninguna página cambie (diff de cientos de líneas en un JSON de 408 KB/3.342 líneas).
Oculta los cambios reales en el historial y maximiza la superficie de conflicto de
rebase con cualquier commit humano que toque `data/` (ver W2). A favor: mantiene el repo
"activo" y evita la desactivación de schedules por inactividad (W6).

Fix: actualizar `checked_at` solo si cambió hash/URL, y llevar la "última comprobación OK"
a un fichero-resumen pequeño (o aceptar el churn a cambio de la señal de vida).

---

## Frente 4 — Workflow YAML (`.github/workflows/weekly-check.yml`)

Estado general: mejor de lo habitual (concurrency con cola, timeout, permisos mínimos
declarados, sin secretos, stdlib sin dependencias). Los fallos son de **pérdida de
trabajo ante error** y de **carreras con commits humanos**, no de configuración básica.
Nota: el fichero se llama `weekly-check.yml` pero corre diario (cron `17 6 * * *`);
el badge del README apunta a ese nombre, renombrar rompería el badge.

### W1. ALTA — Cualquier fallo antes del commit pierde todo el día

El paso "Commit changes" es el último y sin `if: always()`. Si `check.py` sale 1 por
umbral (guardó snapshots/changes en el runner, como promete su docstring: "partial
progress is not lost"), GitHub **salta** build/gen/commit: el progreso se pierde con el
runner. Lo mismo si falla `validate.py` (un `services.json` inválido commiteado por un
humano deja al bot muerto y sin actualizar snapshots hasta que se arregle), si falla
build/gen, si hay timeout (W3) o conflicto de rebase (W2). No hay `upload-artifact`
de rescate ni resumen del run.

Fix: commit con `if: always()` acotado a que check haya escrito ficheros (y re-lanzar
el fallo después para que el run siga rojo), o subir `data/snapshots.json`+`changes.json`
como artefacto `if: failure()` con retención 7–14 días. Separar "guardar baseline" de
"regenerar site": un fallo de gen_pages no debería bloquear el commit de snapshots.

### W2. ALTA — Carrera con commits humanos: rebase sin reintento, base stale

Secuencia: checkout al inicio → fetch de minutos → commit → `pull --rebase` → push.
- Si un humano pushea **entre el pull y el push** (ventana de segundos): push rechazado
  non-fast-forward, job rojo, trabajo del bot perdido. Sin bucle de reintento.
- Si el humano tocó `snapshots.json`/`changes.json`/`README.md`/`site/` durante la
  ventana de fetch (probable: el bot reescribe los 4 a diario, S6): conflicto de rebase
  ⇒ job rojo, trabajo perdido, sin artefacto para recuperar (W1).
- Si el humano solo tocó `services.json`: el rebase es limpio pero el bot commitea
  snapshots/README/site generados desde el dataset **viejo** encima del nuevo: un
  servicio recién añadido queda sin snapshot (inofensivo), pero un `source_url` editado
  queda con snapshot de la URL antigua (drift S3 commiteado por el bot) y un servicio
  borrado resucita como snapshot huérfano.
- Checkout shallow por defecto (`fetch-depth: 1`): `pull --rebase` sobre shallow suele
  funcionar pero es frágil si main avanzó mucho; `fetch-depth: 0` cuesta segundos aquí.

Fix: bucle push con reintento (pull --rebase + push, 3 intentos), `fetch-depth: 0`,
y ante conflicto subir artefacto + fallar ruidoso. Ideal: si main avanzó durante el run,
re-ejecutar check sobre la base nueva en vez de rebasear datos generados.

### W3. MEDIA-ALTA — Timeout 30 min < peor caso de fetch (35,7 min)

627 servicios / 12 workers × (2 intentos × 20s + 1s) ≈ 35,7 min solo de fetch en el
peor caso (muchos hosts colgando hasta timeout, no fallando rápido), más checkout,
validate, build y gen. Un día de red lenta ⇒ timeout-kill a mitad, sin commit (W1) y
sin snapshots parciales (check escribe solo al final). El caso típico es rápido
(la prueba de 70 tardó ~56s), pero el peor caso está mal dimensionado por diseño.

Fix: `timeout-minutes: 45–60`, o bajar timeout por fetch a 10–12s / subir workers;
escribir snapshots incrementalmente o por chunks (`--limit` ya existe).

### W4. MEDIA — Concurrency: cola de 1, SHA stale, grupo sin ref

`concurrency: group: free-tier-check, cancel-in-progress: false` evita solapes (bien),
pero: GitHub conserva **solo un run pendiente** por grupo — un tercer disparo cancela
al que esperaba (un dispatch manual puede desplazar al diario encolado o viceversa).
Un `workflow_dispatch` encolado corre con el SHA del momento del disparo: si espera
tras el run diario, checkout de una base vieja ⇒ rebase sobre snapshots recién
commiteados, conflicto casi seguro en `checked_at` (W2). El grupo no incluye la ref:
un dispatch sobre una rama bloquea/encola con el diario de main, y al terminar
**pushea commits del bot a esa rama** (`HEAD:${GITHUB_REF_NAME}`), no a main.

Fix: grupo por ref o restringir dispatch a main; considerar `cancel-in-progress: true`
solo para dispatches manuales. Documentar que dispatch = commit del bot en esa rama.

### W5. MEDIA — Permisos y pinning: mínimo correcto, alcance amplio

Bien: `permissions: contents: write` y nada más; sin `pull_request`, el código de un
fork nunca corre con token de escritura; sin secretos propios (solo `GITHUB_TOKEN`,
caduca al fin del job); el token no puede tocar `.github/workflows` (falta permiso
`workflows`) ⇒ el bot no puede automodificarse. Mal: el permiso es de job entero y
`actions/checkout@v4` persiste credenciales por defecto ⇒ validate/check/build/gen
ejecutan código del repo con token de escritura en el git config. Hoy ese código es
propio y revisado; el riesgo es si un script futuro trae una dependencia o un PR
malicioso se mergea sin mirar. Acciones por tag mayor mutable (`checkout@v4`,
`setup-python@v5`), `ubuntu-latest` y Python `3.12` flotantes: un cambio upstream
entra sin revisión. Sin caché: correcto, no hay dependencias que cachear (stdlib).

Fix: pin por SHA de ambas acciones; `persist-credentials: false` e inyectar el token
solo en el paso de commit/push; fijar `ubuntu-24.04`.

### W6. MEDIA — Cron: hora bien elegida, garantías débiles de plataforma

`17 6 * * *` UTC evita el pico de :00 (bien). Pero los schedules de GitHub se retrasan
(minutos a >1h bajo carga) y a veces se descartan; solo corren desde la rama por
defecto; y en repos públicos se desactivan tras 60 días sin actividad — mitigado hoy
por el commit diario de S6, pero si el bot deja de commitear (p. ej. todo falla y W1
impide el commit), el schedule puede morir en silencio justo cuando más falta hace.
`FREE_TIER_FAIL_THRESHOLD` no está cableado en el YAML ni como input de dispatch:
el override que promete `check.py` es inalcanzable en CI sin editar el workflow.

Fix: asumir "diario aproximado" en la promesa pública; input de dispatch para el
umbral; vigilar ausencia de commits del bot >48h (frente 5).

### W7. BAJA — Sin artefactos ni resumen; logs con retención por defecto

No se sube ningún artefacto y no hay `$GITHUB_STEP_SUMMARY`: la única evidencia de un
run fallido es el log (retención por defecto 90 días), que lista ids fallidos pero no
el diff de snapshots/changes que se perdió. Para depurar un conflicto de rebase o un
día de umbral, no queda nada que descargar.

Fix: artefacto `if: failure()` (W1) + resumen con ok/failed/changed/coverage.

### W8. BAJA — `git add data README.md site` demasiado ancho; identidad del bot

`git add data` stagea todo lo que haya en `data/` en el runner, incluidos ficheros
nuevos no previstos que genere cualquier script futuro y borrados bajo `data/`/`site/`.
Hoy es inofensivo (runner limpio), pero un `gen_pages` que borre de más se commitea
sin revisión. Identidad `freequota-bot <actions@github.com>`: funcional, pero no es la
identidad noreply estándar de bots de Actions, lo que puede ensuciar atribución/avatares.

Fix: `git add` con lista explícita de rutas generadas; email
`41898282+github-actions[bot]@users.noreply.github.com` si se quiere atribución estándar.

---

## Prioridad de arreglo sugerida

1. **W1+W2**: commit/artefacto ante fallo + reintento de push. Sin esto, el primer día
   malo (umbral, timeout o un commit humano en mala hora) borra el trabajo del bot.
2. **S1+S2**: corregir las 2 URL 404, allowlist de no-vigilables fuera del umbral,
   alerta por delta de cobertura; decidir cadencia manual para los 70.
3. **S3**: comparación de `source_url`, poda de huérfanos, validar snapshots en CI.
4. **W3**: timeout acorde al peor caso. **W5**: pin por SHA. Resto, cuando toque.
