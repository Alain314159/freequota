# Análisis: ¿IA pequeña en GitHub Actions para el triage de flags de FreeQuota?

Fecha: 2026-12-19. Solo análisis, sin cambios de código.
Contexto: 628 servicios, bot diario en GitHub Actions (`.github/workflows/weekly-check.yml`,
timeout actual del job: 45 min; `data/bot-status.json` del 2026-12-19: 628 comprobados,
613 descargados, 195 flags creados, duración del check 103,8 s ≈ 2 min).
Incidente: 191 flags pendientes = 179 ruido (reformateo JSON-LD / desplazamiento de
extractos), 9 reales de precio/límite, 3 inciertos. Tras el triage quedaron 3 pendientes.

Restricción de tiempo de Alain: **toda la corrida diaria ≤30 min ideal, 1 h tope duro.**
Como el bot actual tarda ~2 min, el presupuesto para un paso de IA es amplio en un día
normal, pero hay que dimensionarlo para el peor caso (191) sin pasarse.

## Veredicto corto

1. **Primero reglas, siempre.** La mayor parte del ruido del incidente ya tiene arreglo
   determinista y demostrable (JSON-LD canónico ya implementado; faltan contadores en
   texto plano, reordenación de menús y rango de copyright). Eso deja una cola residual
   pequeña sin gastar ni un secreto ni un minuto de inferencia.
2. **Si se añade IA, que sea por API gratuita y solo como segunda opinión que ordena/
   etiqueta, nunca que descarta ni edita datos.** La mejor relación precisión/coste/
   secretos hoy es **Cloudflare Workers AI** (cuenta ya existente para Pages, 10.000
   neuronas/día gratis, modelos de 8–30B mucho mejores que un 0,6–1B local) o
   **Gemini Flash-Lite** si Alain crea una clave nueva y la guarda como secreto del repo.
3. **GitHub Models ya no existe**: retirado el 30-07-2026 (ver §3.4). La vía «sin secreto,
   con el GITHUB_TOKEN» está muerta; cualquier tutorial anterior a esa fecha miente hoy.
4. **Modelo local en el runner es viable en tiempo solo con modelos ≤1,7B, salida ultracorta
   y tope de flags por corrida**, pero es la opción con peor precisión esperada y más
   piezas móviles (descarga/caché de 0,5–1,2 GB, binario llama.cpp, benchmark propio).
   Solo compensa si la condición es «cero secretos y cero APIs externas».

---

## 0. Presupuesto de tiempo (restricción 30 min / 1 h)

| Pieza | Hoy | Presupuesto propuesto |
|---|---|---|
| Check de 628 páginas | ~104 s medidos | sin cambio |
| Triage por reglas | segundos (stdlib, sin red) | sin cambio |
| Paso de IA (si existe) | — | **tope duro 15–20 min** (`timeout-minutes` del step), objetivo ≤5 min en día normal |
| Resto del workflow (build, commit, issues) | ~1–3 min | sin cambio |
| Job completo | timeout 45 min | **`timeout-minutes: 60`** (tope duro de Alain), objetivo real ≤30 min |

Reglas de diseño para no romper el presupuesto:

- **La IA nunca bloquea la corrida.** Step con `continue-on-error` + timeout propio;
  si falla o se pasa de tiempo, los flags quedan pendientes tal cual (como hoy) y el
  commit/heartbeat sigue. Un fallo de IA jamás debe tumbar el bot ni perder snapshots.
- **Tope de flags por corrida + cola que se arrastra.** P. ej. clasificar como máximo
  60 flags por corrida con modelo local, o todos con API por lotes (ver abajo); el resto
  queda en `pending-flags.json` para la corrida siguiente, ordenado por
  `diff_relevance` (ya existe en `scripts/system_improvements.py`). En el peor caso
  histórico (191) eso son 4 corridas locales o 1 corrida por API; en un día normal
  (5–30 flags, estimación de trabajo) no se toca el tope.
- **La IA solo ve los diffs que las reglas no resolvieron**, no las 628 páginas ni los
  flags ya descartados como ruido probado. Día normal: 5–30 diffs; peor caso: 191.
- **Salida ultracorta.** Etiqueta de un enum (`ruido|real|incierto`) + motivo ≤15
  palabras, `max_tokens` ≈ 40. Cada token de salida cuesta tiempo local y neuronas/cuota
  en API; una «explicación» larga no aporta nada al triage.

Tiempo estimado del paso de IA por opción (detalle en cada sección):

| Opción | Día normal (5–30 diffs) | Peor caso (191 diffs) |
|---|---|---|
| Reglas | segundos | segundos |
| API por lotes de 10, 5 en paralelo | 1–3 llamadas ≈ <1 min | 20 llamadas ≈ 1–3 min (limitado por RPM, ver §3) |
| API 1 diff/llamada, 5 en paralelo | 5–30 llamadas ≈ 0,5–2 min | 191 llamadas: choca con RPM/cuota diaria en Gemini/OpenRouter; en Cloudflare ≈ 2–5 min si el límite por minuto lo permite (no verificado) |
| Local Qwen3-0,6B / Llama-3.2-1B | ~0,5–3 min | ~10–22 min sin tope → **con tope de 60: ~3–7 min** y arrastre de cola |
| Local Qwen3-1,7B | ~1–5 min | probablemente >20 min sin tope → tope de 40–60 obligatorio |
| Local Phi-4-mini 3,8B | ~2–8 min | fuera de presupuesto sin tope pequeño; no recomendado para esto |

Las cifras locales son estimaciones a verificar con un benchmark en el runner (§2.3);
las de API dependen de latencia y límites por minuto no garantizados.

---

## 1. Línea base solo-reglas (lo que ya hay + los 3 huecos)

### 1.1 Estado actual en el repo

- `scripts/check.py`: extractor v2, quita nav/header/footer/script/style, conserva
  JSON-LD pero **ya elimina las claves volátiles** (`reviewCount`, `ratingValue`,
  `dateModified`, `image`, `logo`, etc., `VOLATILE_JSON_KEYS`) y compara de forma
  canónica (`canonical_for_compare`, `strip_volatile_text`): el orden de claves y el
  espaciado del JSON-LD ya no deberían generar flags. `diff_snippet` gasta su
  presupuesto de 2.000 caracteres en ventanas de tokens alrededor del cambio.
- `scripts/triage.py`: descarta **solo ruido probado** — diff idéntico tras quitar
  claves volátiles, tokens cambiados que son solo contadores/fechas/URLs, duplicados
  sustituidos o expirados (>30 días) — con **veto**: si en los tokens cambiados aparece
  lenguaje de precio/límite (`$`, `free`, `plan`, `limit`, `quota`, `credits`,
  `tokens`, `requests`, `/mo`…) nunca se descarta. Todo descarte se registra en
  `data/triage-log.json`. Nunca edita `services.json`, snapshots ni límites.
- Presupuesto de flags ya en el workflow: >20 flags en una corrida abre/actualiza el
  issue `bot-flag-budget`. Es la red que convierte otro incidente de 191 en una alerta,
  no en silencio.

### 1.2 Los 3 huecos conocidos y su arreglo determinista

| Hueco | Arreglo por reglas | Riesgo si se hace mal |
|---|---|---|
| Contadores en texto plano («1.234 reviews/users/downloads», «4,8 (2.310)») | Patrones contador+contexto (reviews/ratings/stars/votes/users/downloads) en normalización y en `_is_noise_token`, manteniendo el veto de precio/límite | Ocultar un cambio real si el patrón captura «1.000 requests» → el veto actual ya lo impide: `requests/credits/tokens` vetan el descarte |
| Reordenación de menús/listas | Comparación como multiconjunto de líneas **solo para líneas sin tokens de precio**; si el conjunto de líneas es el mismo y solo cambió el orden, no es cambio | Ordenar globalmente ocultaría una reordenación real de planes → por eso solo líneas sin precio/límite |
| Rango de copyright («© 2020–2025» → «© 2020–2026») | Quitar/normalizar la línea de copyright (ya hay un patrón parcial `©.*\|copyright.*` en `check.py`; extenderlo al rango de años en cualquier posición) | Mínimo: ninguna línea de copyright contiene límites; mantener veto si la línea trae `$`/plan |

Esfuerzo: cada regla es un patrón + tests en `test_check.py`/`test_triage.py`, del orden
de **horas, no días**, y queda cubierta por los tests que el workflow ya corre antes
del check. Riesgo principal: sobre-normalizar y esconder un cambio real; se controla
con las tres defensas que ya existen (veto de precio, diff truncado = no se descarta,
descarte solo con evidencia en el propio diff y registrado en el log).

### 1.3 Cola residual esperada

- En el incidente, reales+inciertos fueron 12/191 ≈ 6 %. Si un día normal crea 5–30
  flags con una mezcla parecida y las reglas descartan el ruido probado, la cola que
  llega a revisión humana queda en **~1–6 flags/día** (reales + inciertos + ruido no
  demostrable, p. ej. diffs truncados a 2.000 caracteres).
- Peor caso residual: un cambio de formato nuevo en muchas páginas (otro extractor,
  rediseños en masa) puede volver a crear decenas de flags un día; el issue
  `bot-flag-budget` (>20) lo hace visible y el triage por reglas absorbe la parte
  demostrable. Ninguna IA arregla eso mejor que una regla nueva una vez vista la clase.
- Coste: 0. Secretos: 0. Tiempo: segundos. Precisión del descarte: alta por
  construcción (solo descarta lo probado), a cambio de dejar pasar a humano lo dudoso.

**Conclusión de la línea base:** con los 3 huecos cerrados, el problema que una IA
vendría a resolver se reduce a etiquetar/ordenar ~1–6 diffs dudosos al día. Esa es la
vara con la que hay que medir cualquier opción de IA: si cuesta más montar/mantener
que revisar 1–6 diffs, no compensa salvo como red para días de avalancha.

---

## 2. Modelo diminuto local en el runner de GitHub Actions

### 2.1 Runner y caché (verificado en docs oficiales)

- Repo público: `ubuntu-latest` = **4 vCPU, 16 GB RAM, 14 GB SSD**, y los runners
  estándar son gratis e ilimitados en repos públicos. En repo privado serían
  2 vCPU / 8 GB (FreeQuota es público, así que aplica 4/16).
  Fuente: https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job
- Caché de Actions: **10 GB por repo** por defecto; entradas sin acceso en >7 días se
  borran; al superar el límite se expulsan las más antiguas. Con uso diario, la entrada
  del modelo se mantiene viva sola.
  Fuente: https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching

### 2.2 Modelos candidatos (GGUF Q4_K_M, llama.cpp)

| Modelo | Archivo Q4_K_M | Licencia | Nota |
|---|---|---|---|
| Qwen3-0,6B | ~0,48 GB | Apache-2.0 | El más ligero; también el más débil |
| Llama-3.2-1B-Instruct | ~0,75–0,81 GB | Llama 3.2 Community (no es Apache/MIT; uso permitido con condiciones) | Peor licencia de los tres para un repo público |
| Qwen3-1,7B | ~1,11–1,19 GB | Apache-2.0 | Mejor precisión esperada de los «diminutos» |
| Phi-4-mini 3,8B | ~2,3–2,5 GB | MIT | Ya no es diminuto: descarga y tiempo ×3–5 frente a 0,6B |

Fuentes de tamaños/licencias (fichas de Hugging Face, consultadas 2026-12-19):
https://huggingface.co/bartowski/Qwen_Qwen3-0.6B-GGUF ·
https://huggingface.co/dispatchAI/Llama-3.2-1B-Instruct-Q4-mobile ·
https://modeltin.dev/models/qwen3-1-7b/ ·
https://huggingface.co/AtomicChat/Phi-4-mini-instruct-GGUF

Descarga vs caché: sin caché, cada corrida baja 0,5–1,2 GB de Hugging Face (tiempo y
dependencia de un tercero en el camino crítico; **no verificado** cuánto tarda en el
runner). Con `actions/cache` (clave = hash del modelo), la primera corrida baja y las
siguientes restauran desde la caché de GitHub; la restauración también transfiere el
archivo, pero dentro de la infraestructura de GitHub. Hay que fijar el modelo por
revisión/hash y verificar checksum: un GGUF es código+datos que se ejecuta en el
workflow con permiso de escritura en el repo; bajar «el último» de un repo de terceros
sin fijar es un riesgo de cadena de suministro real. Mejor: modelo oficial del autor
(Qwen publica GGUF propios) o espejo fijado por SHA-256.

Además del modelo hay que traer llama.cpp: binario precompilado de una release fijada
o compilarlo en el workflow (minutos extra por corrida si no se cachea también).
ONNX Runtime es alternativa, pero los modelos instruct pequeños en ONNX con
cuantización comparable son menos directos que GGUF+llama.cpp para esto.

### 2.3 Velocidad y encaje en el presupuesto de tiempo

No hay benchmark público de estos modelos en el runner exacto de GitHub; lo siguiente
es estimación a partir de mediciones en CPU comparables, **a verificar con una corrida
de prueba antes de decidir**:

- Referencias: Llama-3.2-1B Q4 en CPU da ~19–28 tok/s en un teléfono moderno
  (Pixel 10 / Snapdragon 865), ~25 tok/s en un Xeon antiguo de 12 núcleos y 80–120 tok/s
  en CPU modernas de muchos núcleos. Un runner de 4 vCPU compartidos estará en la zona
  baja: estimar **15–35 tok/s de generación para 1B**, **25–50 para 0,6B**,
  **10–20 para 1,7B**, y menos para Phi-4-mini 3,8B.
  Fuentes: https://www.blorple.app/benchmarks ·
  https://huggingface.co/dispatchAI/Llama-3.2-1B-Instruct-Q4-mobile ·
  https://dx.doi.org/10.55056/CEUR-WS.ORG/VOL-4164/PAPER11.PDF
- El coste por diff no es solo generar: hay que procesar el prompt. Un diff típico
  (snippet ≤2.000 caracteres ≈ 500–700 tokens + instrucciones ≈ 300) ≈ **800–1.000
  tokens de entrada** y ≤40 de salida. El procesado de prompt en llama.cpp es paralelo
  y varias veces más rápido que la generación; aun así, con 4 vCPU es la parte
  dominante: estimar **~3–7 s por diff** en 0,6–1B y **~6–12 s en 1,7B**.
- Cuentas: día normal 30 diffs ≈ 1,5–3,5 min (0,6–1B) — cómodo. Peor caso 191 diffs
  ≈ 10–22 min (0,6–1B) — cabe en el tope de 15–20 min solo en el extremo optimista,
  y no cabe con 1,7B/Phi. Por eso el diseño necesita **tope de 40–60 flags/corrida +
  arrastre de cola** (§0) y salida enum ultracorta; con eso el peor caso local queda
  en ~3–7 min y el resto espera a mañana, ordenado por relevancia.
- Paralelizar 2 procesos en 4 vCPU ayuda menos de ×2 (compiten por los mismos núcleos
  y ancho de banda de memoria); no contar con ello en el presupuesto.
- Qué velocidad haría falta para 191 en 15 min sin tope: ≤4,7 s/diff sostenidos,
  incluidos prompt y arranque. Es plausible solo con 0,6B, prompt recortado (solo el
  diff, sin extractos completos) y salida de ~8 tokens. **No verificado.**

### 2.4 Precisión y JSON estructurado: el punto débil

- **No existe medición pública de precisión de un 0,5–1,7B en «ruido vs cambio real
  de precio/límite» con diffs como los de FreeQuota.** Cualquier cifra sería inventada.
  Riesgos conocidos de modelos de este tamaño en esta tarea concreta: comparar números
  («100 → 50 credits» puede leerse como contador), negaciones («no longer free»),
  diffs truncados donde el cambio real quedó fuera del snippet, y páginas en idiomas/
  formatos variados. Un falso «ruido» que descarte un cambio real es el error caro:
  FreeQuota publicaría un límite falso sin que nadie lo mire.
- JSON fiable sí se puede garantizar en forma: llama.cpp soporta gramáticas GBNF /
  JSON Schema que restringen el muestreo token a token, de modo que la salida
  **siempre parsea y respeta el enum**; lo que no garantiza es que la etiqueta sea
  correcta («la gramática controla la forma, no la verdad»).
  Fuente: https://docs.liquid.ai/deployment/on-device/llama-cpp/structured-output
- Mitigación obligada si se usa: la IA local **solo etiqueta y ordena** la cola; el
  descarte automático sigue siendo exclusivo de las reglas con veto. Como mucho,
  «ruido según IA + sin tokens de precio según reglas» podría bajar la prioridad,
  nunca borrar el flag.

### 2.5 Coste y secretos

Coste 0 (runner público gratis), secretos 0. A cambio: 0,5–1,2 GB de caché, dependencia
de Hugging Face en la primera descarga y en cada expiración de caché, binario de
llama.cpp que mantener fijado, y un benchmark propio que hacer y repetir si cambia el
runner. Es la opción con más piezas móviles para la peor precisión.

---

## 3. API gratuita desde Actions

Diseño común a las tres APIs vivas: lotes de ~10 diffs por llamada (191 → 20 llamadas;
día normal 5–30 → 1–3 llamadas), 5 llamadas en paralelo como máximo, salida JSON con
una etiqueta por diff, reintento único con espera ante 429, y si algo falla, los flags
quedan pendientes sin etiquetar (nunca se pierde nada). El loteo reduce cuota pero
mezcla diffs en un mismo contexto: hay que pedir la respuesta indexada por `service_id`
y validar que vienen todas las etiquetas; si falta alguna, ese diff queda sin etiquetar.

### 3.1 Gemini (Google AI Studio), nivel gratuito

- **Límites: Google ya no publica las cifras por modelo en la documentación.** La página
  oficial dice que los límites (RPM/TPM/RPD) son por proyecto, se consultan en AI Studio
  con sesión iniciada, el RPD se reinicia a medianoche hora del Pacífico y «los límites
  especificados no están garantizados».
  Fuente oficial: https://ai.google.dev/gemini-api/docs/rate-limits
- Cifras observadas por terceros en diciembre de 2026 (**no verificadas oficialmente**,
  pueden variar por cuenta/proyecto): Flash-Lite ≈ 15 RPM / 500 RPD; Flash «grande»
  ≈ 5 RPM / 20 RPD. Con 20 RPD, un Flash grande no sirve ni para el día normal sin
  loteo; con Flash-Lite a 500 RPD y lotes de 10, el peor caso (20 llamadas) cabe de
  sobra y el día normal gasta 1–3 llamadas.
  Fuentes no oficiales: https://tadadakcode.com/posts/gemini-api-free-tier-limits/ ·
  https://discuss.ai.google.dev/t/gemini-3-1-flash-lite-free-tier-stable-api-and-quota-enforcement-clarification/211324
- **Secreto necesario:** una clave de API de AI Studio guardada como secreto del repo.
  Hoy el repo no tiene secretos; la clave de Gemini que existe en el conector de Muse
  **no se puede extraer** ni reutilizar aquí. Haría falta crear una clave nueva (proyecto
  sin facturación = nivel gratuito) y pegarla en GitHub → Settings → Secrets. Es un paso
  manual único de Alain (o con su sesión), no automatizable desde el workflow.
- **Uso de datos:** en el nivel gratuito («Unpaid Services»), Google puede usar el
  contenido enviado y las respuestas para mejorar sus productos y revisores humanos
  pueden leerlo (desvinculado de la cuenta). Aquí se enviarían diffs de páginas públicas
  de precios: sin datos personales ni secretos, el riesgo práctico es bajo, pero hay que
  saberlo. Fuente: https://aistudio.google.com/docs/terms-archive/terms_04_03_25
  (términos archivados; la versión vigente enlazada desde AI Studio manda).
- Precisión esperada: un Flash-Lite actual es muy superior a un 0,6–1,7B local en
  comprensión de diffs y JSON estructurado (la API soporta salida JSON por esquema).
  Sigue sin ser una garantía: misma regla, etiqueta y ordena, no descarta.
- Fallos típicos: 429 por RPM (se resuelve espaciando lotes; 20 llamadas a 15 RPM
  tardan ≥80 s solo por el límite), cambio unilateral de límites/modelos, clave
  revocada o proyecto que pasa a facturación (entonces deja de ser gratis: vigilar que
  el proyecto siga sin billing).

### 3.2 OpenRouter, modelos `:free`

- Límites oficiales verificados en su documentación (2026-12-19): modelos con ID
  terminado en `:free` → **20 RPM y 50 RPD** si la cuenta ha comprado <10 créditos en
  total; **1.000 RPD** si ha comprado ≥10 (umbral efectivo 9). Más cuentas/claves no
  suben el límite. Fuente oficial: https://openrouter.ai/docs/api-reference/limits
- Con 50 RPD y 1 diff/llamada: día normal (5–30) cabe, peor caso (191) no. Con lotes
  de 10: peor caso = 20 llamadas, cabe; día normal = 1–3. Pero los intentos fallidos
  también cuentan según su FAQ (citado por terceros; **no verificado** en la página de
  límites), así que reintentos agresivos queman la cuota del día.
- **Secreto necesario:** clave de API de OpenRouter como secreto del repo (cuenta nueva
  o existente; la que pueda existir en el conector de Muse tampoco se extrae).
  Comprar 10 USD para subir a 1.000 RPD rompe el «coste 0» y no hace falta si se lotea.
- Catálogo `:free` rotativo (13–25 modelos según la fuente y el día; **no verificado**
  el listado exacto hoy): el modelo concreto puede desaparecer o cambiar de proveedor
  sin aviso, y la calidad varía mucho entre modelos gratuitos. Hay que fijar un modelo
  y tratar su desaparición como fallo blando (flags sin etiquetar), no como error del bot.
- Datos: el prompt va a OpenRouter y al proveedor del modelo; son diffs de páginas
  públicas, riesgo bajo, pero es un intermediario más que en Gemini/Cloudflare.

### 3.3 Cloudflare Workers AI

- Asignación gratuita oficial: **10.000 neuronas/día** en Workers Free y Paid, reinicio
  00:00 UTC; en Free, al superarlas las peticiones fallan (no hay cargo sorpresa sin
  plan Paid). Fuente oficial (actualizada 2026-12-14):
  https://developers.cloudflare.com/workers-ai/platform/pricing/
- Qué compran 10.000 neuronas en esta tarea (precios oficiales por millón de tokens,
  misma fuente; prompt estimado 1.000 tokens entrada / 60 salida por diff):
  - `@cf/meta/llama-3.1-8b-instruct-fp8-fast`: 4.119 neuronas/M entrada y 34.868/M
    salida → ~6,2 neuronas/diff → **~1.600 diffs/día**; peor caso 191 ≈ 1.180 neuronas
    (12 % de la asignación).
  - `@cf/qwen/qwen3-30b-a3b-fp8`: 4.625 / 30.475 → ~6,5 neuronas/diff, similar, con un
    modelo mucho mayor (30B MoE, 3B activos).
  - `@cf/openai/gpt-oss-20b`: 18.182 / 27.273 → ~19,8 neuronas/diff → ~500/día;
    peor caso ≈ 3.800 neuronas (38 %). También cabe.
  - Ojo: `@cf/meta/llama-3.2-1b-instruct` y `-3b` aparecen en la tabla de precios pero
    un changelog oficial anunció su retirada el 20-11-2026; no basar el diseño en ellos.
    Fuente: https://developers.cloudflare.com/changelog/post/2026-11-05-planned-model-deprecations
- **Secreto necesario:** token de API de Cloudflare con permiso Workers AI + Account ID,
  como secretos del repo. Alain ya tiene cuenta de Cloudflare (Pages de FreeQuota y
  Amelia), así que no hay cuenta nueva; el token se crea en el panel
  (Workers AI → Use REST API → Create a Workers AI API Token) y se pega en GitHub.
  Fuente oficial: https://developers.cloudflare.com/workers-ai/get-started/rest-api/?cf_page=workers-ai-streaming%2F
  El token debe ser mínimo (solo Workers AI), porque vivirá en los secretos de un repo
  público: si se filtrara, el daño queda acotado a gastar neuronas.
- Precisión esperada: modelos de 8–30B servidos en GPU, muy por encima del 0,6–1,7B
  local y sin descarga ni caché. JSON: pedir salida estructurada y validar; si el
  modelo devuelve texto libre, se descarta la etiqueta, no el flag.
- Tiempo: con lotes de 10 y 5 en paralelo, peor caso 20 llamadas ≈ 1–3 min estimado
  (latencia por llamada **no verificada**; el límite de peticiones/minuto de Workers AI
  para texto no se ha confirmado en la página oficial de precios).
- Fallos típicos: agotar las 10.000 neuronas si otro uso de la misma cuenta las consume
  (la asignación es por cuenta, compartida con cualquier otro Workers AI de Alain),
  retirada de modelos (ya pasó en noviembre), token caducado/revocado.

### 3.4 GitHub Models: retirado (verificado)

La documentación oficial dice hoy: «GitHub Models has been retired. As of July 30, 2026,
GitHub Models has been fully retired. The playground, model catalog, inference API, and
bring your own key (BYOK) are no longer available to any customer.»
Fuente oficial: https://docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models

Por tanto: **no** hay vía «`models: read` + GITHUB_TOKEN integrado» en diciembre de 2026,
aunque abundan tutoriales y artículos de 2025 que la describen (límites históricos
15 RPM/150 RPD en modelos low-tier, etc.). Esos números ya no aplican a nada.
GitHub sugiere Azure AI Foundry o Copilot, ninguno de los dos es una API gratuita
equivalente para un workflow sin secreto nuevo. Esta opción queda descartada, no
«en preview».

---

## 4. Recomendación híbrida ordenada para Alain

### 4.1 Orden

1. **Reglas primero (hacer sí o sí, con o sin IA).** Cerrar los 3 huecos de §1.2.
   Coste 0, secretos 0, segundos, descarte solo de ruido probado. Esto solo ya deja la
   cola en ~1–6/día y convierte otro día de 191 en «mucho ruido descartado + alerta».
2. **IA por API solo como etiquetador/ordenador de la cola residual, empezando por
   Cloudflare Workers AI** si Alain acepta crear el token: cuenta ya existente, cuota
   diaria de sobra incluso en el peor caso (12–38 % según modelo), modelos 8–30B,
   1–3 min en el peor caso con lotes. **Gemini Flash-Lite** es la alternativa si prefiere
   Google: probablemente mejor precisión, pero límites no publicados/no garantizados,
   clave nueva que crear, y datos del nivel gratuito usables por Google (aquí son
   páginas públicas). **OpenRouter `:free`** queda tercero: 50 RPD obligan a lotear,
   catálogo rotativo y un intermediario más.
3. **Modelo local solo si la condición es cero secretos y cero APIs.** Qwen3-1,7B
   (Apache-2.0) si el benchmark en el runner confirma ≤~12 s/diff, o Qwen3-0,6B si no;
   con caché, checksum fijado, gramática GBNF de enum, tope de 40–60 flags/corrida y
   arrastre de cola. Aceptar que etiqueta peor que cualquier API y que hay que mantener
   binario+modelo.
4. **GitHub Models: descartado** (retirado el 30-07-2026).

Si Alain no quiere ningún secreto en el repo, la respuesta honesta es: reglas + revisión
humana de 1–6 diffs/día, y la IA local solo si el volumen residual crece de verdad.
Meter una IA para etiquetar 3 diffs al día es más mantenimiento que beneficio; su valor
real es el día de avalancha (191), donde ordenar la cola por «probable real primero»
ahorra la revisión manual de 179 ruidos.

### 4.2 Tabla comparativa

| Opción | Coste | Secreto nuevo | Día normal | Peor caso 191 | Precisión esperada | Riesgo principal |
|---|---|---|---|---|---|---|
| Reglas (base + 3 huecos) | 0 | No | segundos; cola 1–6 | segundos; alerta >20 | Alta en descarte (solo probado) | Sobre-normalizar; controlado con veto+tests |
| Cloudflare Workers AI | 0 (10.000 neuronas/día) | Sí: token Workers AI + Account ID | 1–3 llamadas, <1 min | 20 llamadas en lotes, ~1–3 min, 12–38 % de cuota | Alta (8–30B) | Cuota compartida por cuenta; retirada de modelos |
| Gemini Flash-Lite gratis | 0 | Sí: clave AI Studio nueva | 1–3 llamadas | 20 llamadas; RPM manda (≥80 s si 15 RPM) | Alta, probablemente la mejor | Límites no publicados ni garantizados; datos usados por Google |
| OpenRouter `:free` | 0 (sin comprar créditos) | Sí: clave OpenRouter | 1–3 llamadas en lotes | 20 llamadas en lotes; sin lotes no cabe en 50 RPD | Variable según modelo gratuito del momento | Catálogo rotativo; fallos cuentan en cuota (no verificado) |
| Local Qwen3-0,6/1,7B | 0 | No | 0,5–5 min | 10–22 min sin tope; 3–7 min con tope 60 + cola | Baja-media, sin medición en esta tarea | Falso «ruido»; descarga/caché 0,5–1,2 GB; cadena de suministro |
| GitHub Models | — | — | — | — | — | **Retirado el 30-07-2026** |

### 4.3 Lo que la IA nunca debe hacer (cualquier opción)

- **Nunca editar datos**: ni `services.json`, ni límites, ni snapshots, ni
  `changes.json`. Igual que el triage actual: un cambio real solo lo aplica quien lee
  la página oficial.
- **Nunca descartar un flag** por su cuenta, y menos si el diff contiene tokens de
  precio/límite (el veto de `triage.py` manda sobre cualquier etiqueta de IA).
  La IA etiqueta (`probable-ruido / probable-real / incierto`) y ordena; el descarte
  automático sigue siendo solo de reglas con evidencia.
- **Nunca bloquear la corrida**: timeout propio de 15–20 min, `continue-on-error`,
  tope de flags por corrida con arrastre de cola, job con `timeout-minutes: 60`.
  Si la IA falla, el bot de hoy sigue funcionando exactamente igual.
- **Nunca enviar más que el diff**: ni extractos completos de 4.000 caracteres si el
  snippet de 2.000 basta, ni ningún dato personal o secreto en el prompt. Las páginas
  son públicas; que siga siendo así.
- **Nunca fiarse de su JSON sin validar**: enum cerrado, `service_id` que coincida,
  etiqueta presente para cada diff del lote; lo que no valide, queda sin etiquetar.

### 4.4 Siguiente paso exacto por opción

- **Reglas:** implementar los 3 patrones de §1.2 con tests (contadores en texto plano
  con veto, multiconjunto de líneas sin precio, copyright con rango) y medir 7 días:
  flags creados/día, descartados por triage, cola residual. Si la residual queda
  ≤~6/día, la IA es opcional.
- **Cloudflare:** Alain (o Muse con su sesión) crea el token mínimo de Workers AI en
  el panel y lo guarda como secreto del repo junto al Account ID; después, prueba en
  seco etiquetando los flags históricos del incidente (179/9/3 conocidos) para medir
  aciertos antes de conectarlo al workflow. Criterio de aceptación sugerido: 0 de los
  9 reales etiquetados como ruido.
- **Gemini:** crear clave en AI Studio en un proyecto sin facturación, guardarla como
  secreto, comprobar en AI Studio los límites reales de esa cuenta (la doc no los
  publica) y repetir la misma prueba con los 191 históricos.
- **OpenRouter:** crear clave, fijar un modelo `:free` concreto, misma prueba histórica;
  asumir que el modelo puede desaparecer y que eso solo deja flags sin etiquetar.
- **Local:** antes de escribir el step, una corrida manual de benchmark en el runner
  (Qwen3-0,6B y 1,7B Q4_K_M, 30 diffs reales, medir s/diff con prompt y salida enum) y
  la misma prueba de aciertos sobre los 191. Si 1,7B pasa de ~12 s/diff o etiqueta
  algún real como ruido, no entra.
- **GitHub Models:** ninguno; retirado.

### 4.5 No verificado (explícito)

- Límites exactos de Gemini gratuito por modelo (Google no los publica; cifras de
  terceros de diciembre de 2026).
- Latencia real por llamada de Cloudflare/Gemini/OpenRouter desde el runner y límite
  de peticiones/minuto de Workers AI para texto.
- Velocidad real (tok/s y s/diff) de Qwen3/Llama/Phi en el runner público de 4 vCPU y
  tiempo de descarga/restauración de caché de 0,5–1,2 GB.
- Precisión de cualquier modelo, local o API, en esta tarea concreta: no hay medición
  pública; la prueba con los 191 flags históricos es la forma de obtenerla.
- Si los intentos fallidos cuentan en la cuota `:free` de OpenRouter (FAQ citada por
  terceros) y el catálogo `:free` exacto de hoy.

## Backtest ejecutado 2026-12-19 (decisión final)

Workers AI `@cf/meta/llama-3.1-8b-instruct-fp8-fast`, 166 flags históricos con diff
(152 ruido / 11 reales / 3 inciertos), lotes de 10, ~37 s total.
- Prompt conservador: 0 reales como ruido, pero 131/152 ruidos como "real" (inútil).
- Prompt con ejemplos de reformateo: 124/152 ruidos bien, pero **7/11 reales como
  ruido** → puerta dura FALLADA. Causa: el snippet del flag es ventana de extracto
  desplazada; el cambio real a menudo ni aparece en el diff.
Decisión: NO conectar IA. Reglas primero cerradas (contadores, menús, copyright,
veto precio/límite, 104 tests). La IA solo se reconsidera si el bot guarda diff
token-a-token del cambio real.
