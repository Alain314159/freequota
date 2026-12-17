# Ataque 02 — Buscador UX (2) · Filtros (31) · Ordenación (32) · Paginación/ver más (33)

Sitio: https://free-tier-radar-9n5.pages.dev/ · Repo: `~/workspace/free-tier-directory`
Método: frentes reclamados en `data/PIZARRA-DISENO.md`; lectura de `site/index.html`, `site/app.js`, `site/styles.css`; fetch de texto del sitio vivo (devuelve «Loading dataset…» + controles, sin servicios: todo depende de JS+fetch); simulación en Node extrayendo tal cual `SYN`/`norm`/`edit1`/`matchesQuery`/`filtered`/`score` de `app.js` contra `data/services.json`. Sin cambios de código.

## Veredicto en una frase

Hay un buscador con sinónimos ES/EN y tolerancia a typos — buena base — pero **no hay paginación (627 tarjetas de golpe), no hay ordenación elegible, y los dos filtros más útiles (categoría y caso de uso) existen en el código pero no tienen UI**; la relevancia es tan gruesa que el orden real lo decide la posición en el JSON, no la consulta.

## El dataset contra el que se probó (evidencia base)

| Dato | Valor |
|---|---|
| Servicios | **627** (463 con free tier, **164 sin free tier = 26 %**) |
| `card_required` | false 272 · true 35 · **desconocido (null) 320 (51 %)** |
| `expires` | «never» 249 · **ausente 237 (38 %)** · resto trials/allowances |
| `access_type` | api 204 · app 264 · both 159 → **con API real: 363; con app real: 423** |
| Categorías | **59** distintas (llm-api 52 … sms 1); 29 son slugs con guion (`ai-coding`) |
| `use_cases` | **25** valores; 116 servicios sin ninguno |
| `quality_tier` | frontier 13 · strong 52 · good 37 · basic 10 · **ausente 515** |
| Campos ricos no buscables ni filtrables | notes 610 · paid_from 434 · decision_notes 156 · regions 113 · benchmark 112 · best_for 112 · free_models 114 (este sí se busca) · context_window 41 · trains_on_data_free 60 · ads_free_tier 53 |

---

## 33 · Paginación / ver más — el fallo más grave

### 33.1 No existe: se renderizan los 627 siempre — **Severidad: ALTA**
- Evidencia: `render()` (`app.js:90-122`) hace `list.map(...)` completo a `innerHTML`, sin `slice`, sin botón «ver más», sin virtualización. En tabla igual: 627 filas × 8 celdas = **5.016 celdas**.
- Magnitud estimada replicando la plantilla de tarjeta: **≈381 KB de HTML y ≈8.800 elementos DOM** en la carga inicial; rejilla de 3 columnas ≈ **209 filas** en escritorio y **627 filas en móvil** (1 columna). La sección de donación y el footer quedan a cientos de pantallas: en la práctica inalcanzables haciendo scroll.
- Cada tecla en el buscador reconstruye ese DOM entero (`input` → `render()` sin debounce, `app.js:134`). La parte de filtrado sola midió ≈14 ms/consulta en Node de escritorio (20× `crear imagenes gratis` = 284 ms) reconstruyendo el haystack de cada servicio; el coste dominante en un teléfono modesto será el `innerHTML` de cientos de tarjetas por tecla: tirones al teclear y pérdida del foco visual/scroll.
- Arreglo: mostrar 48–60 y botón «Show more (quedan N)» + contador «Showing 60 of 627»; resetear el límite al cambiar búsqueda/filtros; en tabla, 100 filas + mismo botón. Alternativa aceptable: `IntersectionObserver` con tope y botón de volver arriba. Mantener los enlaces a `/services/` en el HTML servido no es excusa: ya son páginas propias indexables.

### 33.2 Sin memoria de posición ni de estado — **ALTA**
- Evidencia: el estado vive solo en memoria (`state`, `app.js:1`); no hay `URLSearchParams`, ni `history`, ni `sessionStorage` en todo `app.js`. Recargar, compartir el enlace o volver desde una ficha `/services/x/` pierde búsqueda, filtros y posición de scroll: se regresa a las 627 tarjetas desde arriba.
- Arreglo: sincronizar `?q=&cat=&access=&nocard=1&sort=` con `history.replaceState` (debounce 300 ms), leerlo al iniciar y restaurar scroll al volver. Esto además hace compartible una vista filtrada («APIs de imagen sin tarjeta»), hoy imposible.

### 33.3 El buscador «sticky» no pega — **MEDIA**
- Evidencia: `#q{position:sticky;top:12px}` en `styles.css`, pero su padre es `.controls` dentro del `header`: un sticky solo se mueve dentro de su contenedor, así que deja de pegar en cuanto el header sale de pantalla — justo cuando haría falta entre 627 tarjetas. Los filtros ni siquiera son sticky.
- Arreglo: barra de controles sticky como hija directa de `body`/un wrapper alto, o `position:sticky` en un contenedor que abarque header+main. Con paginación (33.1) esto pasa a ser secundario pero sigue haciendo falta.

---

## 31 · Filtros

### 31.1 Categoría y caso de uso: implementados, sin UI (código muerto) — **ALTA**
- Evidencia: `state.cat` y `state.use` se aplican en `filtered()` (`app.js:77,83`) pero **ningún elemento de `index.html` ni listener los modifica jamás**: quedan en `"all"` para siempre. Es decir, con 59 categorías y 25 casos de uso en los datos, el usuario no puede filtrar por ninguno. La insignia de categoría de cada tarjeta tampoco es clicable, y los `use_cases` ni siquiera se muestran en la tarjeta: el vocabulario que el buscador entiende es invisible.
- Tampoco hay filtro por: calidad (`quality_tier`), especialista/generalista, precio de pago (`paid_from`, 434 valores), región, contexto, «no entrena con mis datos», sin anuncios.
- Arreglo: chips de caso de uso (los 25, o top 12 + «más») y selector de categoría con conteos; insignia de categoría clicable que activa el filtro. Es probablemente la mejora de descubrimiento con mejor retorno: hoy la única vía a «solo música» es adivinar la palabra exacta del buscador.

### 31.2 «API» excluye a los que tienen API+app — **ALTA**
- Evidencia: `state.access !== "all" && (s.access_type||"api") !== state.access` (`app.js:82`) es igualdad exacta. Elegir «API» devuelve **204** y oculta los **159** `both`, que sí tienen API: el usuario ve el 56 % de las opciones con API (363 reales). Elegir «App / web only» devuelve 264 de 423 con app. La etiqueta es asimétrica: «App / web **only**» avisa, «API» no dice «only».
- Arreglo: semántica «tiene»: API = api+both, App = app+both; o dos toggles independientes «Has API» / «Has app». Si se quiere exclusividad, etiquetar «API only».

### 31.3 Los desconocidos desaparecen en silencio — **ALTA**
- Evidencia: «No card required» exige `card_required === false`: deja fuera a los **320 con dato desconocido (51 %)** además de los 35 con tarjeta. Resultado 272 sin ninguna explicación de que la mitad del catálogo quedó fuera por falta de dato, no por pedir tarjeta. Igual «Never expires»: exige regex sobre `expires`; los **237 sin campo** quedan fuera aunque muchos sean free tiers permanentes.
- Arreglo: conteo en la propia etiqueta («No card required · 272») y, mejor, opción tri-estado o nota «272 confirmed · 320 unknown hidden». La honestidad sobre el hueco de datos es justo el argumento de confianza del sitio.

### 31.4 La regex de «never expires» falla en ambos sentidos — **MEDIA**
- Evidencia (simulación): pasa 257. Falsos negativos: **Deepgram** («Free credit does not expire»), **AssemblyAI** («Credits do not expire»), **LTX Studio** («Free credits do not expire but do not reset…») y **Hedra** («credit-pack balances do not expire») quedan fuera porque la regex busca `no expir` y el texto dice `not expire`. También quedan fuera **36** servicios con allowance recurrente mensual/diaria (Tavily, Suno, SerpApi, Firecrawl…) que en la práctica no caducan mientras exista el plan. Falsos positivos: **Akkio** «never (after 7-day trial)», **Weaviate** «never (suspended after 7 days inactivity)», **Exa** «Monthly reset; onboarding bonus never expires» pasan como «never expires» a secas. La misma regex pinta la insignia verde/ámbar (`app.js:15-18`), así que el error también se ve en la tarjeta.
- Arreglo: normalizar en datos a un enum (`expires_kind: never|recurring|trial|one-time|unknown`) en vez de regex sobre prosa; mientras tanto, ampliar la regex a `not expire|does not expire|do not expire` y tratar «recurring» como categoría propia filtrable.

### 31.5 Sin conteos, sin limpiar, sin resumen de filtros activos — **MEDIA**
- Evidencia: ningún control muestra cuántos resultados daría; no hay botón «Clear all»; el título solo dice `Services (N)`, sin «de 627» ni qué filtros están activos. Combinaciones absurdas se permiten sin aviso: «No free tier» + «Never expires» = **2** (Paddle, PlayHT); buscar «free» con el filtro «No free tier» = **0 garantizado** (la búsqueda fuerza `has_free_tier`, el filtro lo prohíbe) y el estado vacío solo dice «Try clearing filters» sin decir cuál sobra.
- El estado activo apenas se ve: CSS define `.toggle.active`/`.chip.active` pero el JS nunca añade esa clase; solo el checkbox diminuto indica que «No card» está puesto.
- Arreglo: facetas con conteo (recalculadas con el resto de filtros), chips de filtros activos con ✕, «Clear all», y detección de contradicción búsqueda↔filtro con mensaje específico.

### 31.6 Por defecto se muestran los 164 sin free tier — **MEDIA**
- Evidencia: `freefilter` arranca en «all» en un sitio llamado *Free Tier Radar* cuyo titular promete free tiers verificados; el 26 % del catálogo no tiene ninguno. La ordenación por defecto los manda al final (posición 464+), así que el daño es sobre todo el conteo «Services (627)» frente a la meta «463 with a free tier» y que quien hace scroll largo se topa con un muro de «No free tier».
- Arreglo: defecto «Has free tier» con opción de ver todos, o separador visual «Sin free tier (164)» al llegar a ellos. (Decisión de producto; lo indefendible es que no haya señal al cruzar la frontera.)

---

## 32 · Ordenación

### 32.1 No hay ordenación elegible por el usuario — **ALTA**
- Evidencia: ningún `<select>` de orden en `index.html`; los `<th>` de la tabla comparativa no son clicables ni ordenan. Imposible ordenar A–Z, por precio de pago, por fecha de verificación o por calidad. Con 627 ítems y sin paginación, el orden es la única herramienta de navegación y está confiscada.
- Arreglo: selector «Relevance / Name A–Z / Quality / Paid from (low→high) / Recently verified» y cabeceras de tabla ordenables. `paid_from` es prosa («pay-as-you-go per token, e.g. … $0.10…»): ordenar por precio exige extraer un número en el pipeline de datos, no en el cliente.

### 32.2 El orden por defecto es el orden del JSON, disfrazado — **ALTA**
- Evidencia: sin búsqueda, `score()` devuelve solo 1/0 por `has_free_tier` (`app.js:89`): los 463 con free tier empatan y manda el orden del dataset (sort estable). Hay **299 inversiones alfabéticas** entre vecinos del mismo grupo; los 13 `frontier` quedan en posiciones 1, 7, 10, **119, 121, 131, 148, 168, 221**… porque la calidad ni se mira sin consulta. Nada en la UI explica por qué Google AI Studio va primero y Kindroid último: parece ranking, es orden de inserción por oleadas.
- Arreglo: orden por defecto declarado y defendible (p. ej. calidad → sin tarjeta → nombre) y etiqueta visible «Sorted by: …». Si el orden del dataset es curaduría editorial, decirlo («Editor's order») y mantenerlo estable entre regeneraciones del JSON.

### 32.3 La relevancia empata en masa: decide el dataset, no la consulta — **ALTA**
- Evidencia: `score()` solo premia nombre que contiene la consulta **entera** (+100/50/30), `use_cases` si la consulta contiene literalmente el caso en inglés (+10), free (+5) y frontier (+3). Distribución real: buscar **«imagen» o «crear fotos» → 95 resultados, 67 empatados a score 5**; «llm» → 64, con 31 empatados. Por eso «crear fotos» (ejemplo del propio placeholder) devuelve: **1 Kling AI (vídeo), 2 Bing Image Creator, 3 Cloudinary (CDN), 4 ImageKit (CDN), 5 Leonardo, 6 Recraft, 7 Mapbox (mapas), 8 OCR.Space** — los generadores de imagen quedan enterrados entre infraestructura porque los sinónimos ES (`foto→images`) filtran pero **no puntúan**: `q.includes(u)` busca «images» dentro de «crear fotos» y no lo encuentra. Lo mismo «code for free»: **Voyage AI (embeddings) va 2º**, por delante de Muse, por posición en el JSON. «image»: ImageKit 1º solo porque su nombre empieza por «image».
- Arreglo: puntuar por tokens ya expandidos con sinónimos (el mismo pipeline de `matchesQuery`), con pesos por campo: nombre > use_cases/categoría > tagline > modelos > resto; bonus por coincidencia exacta de palabra frente a substring; desempate explícito (calidad, sin tarjeta, nombre) en vez de orden de inserción.

### 32.4 La puntuación usa la frase cruda: guiones y espacios la rompen — **MEDIA**
- Evidencia (simulación, primeros resultados): «open ai» → 57 resultados y **OpenAI no aparece en el top 12** (Groq 1º); «deep-seek» → DeepSeek Chat 8º; «claude 3.5» → Claude Free 8º; «gpt-4» → Poe 1º y ChatGPT fuera del top 12; «flux.1» → **Deepgram 1º** (su modelo «Flux STT»), Black Forest Labs FLUX 10º; «dall-e» → 39 resultados sin DALL·E a la vista (el token «e» se descarta por longitud y «dall» casa por substring/edit-1 con media base de datos). El filtrado tokeniza bien; el scoring no tokeniza nada.
- Arreglo: mismo tokenizador para filtrar y puntuar; normalizar nombre sin espacios/guiones para la comparación («openai» ≡ «open ai» ≡ «open-ai»).

---

## 2 · Buscador UX

### 2.1 Teclear antes de que cargue el JSON pierde la búsqueda — **ALTA**
- Evidencia: los listeners se registran **después** de `await fetch("data/services.json")` (`app.js:126-141`). Si el usuario teclea durante la descarga (641 KB; en conexión lenta, segundos), no pasa nada; al terminar, `render()` usa `state.q=""` aunque el input muestra su texto: resultados sin filtrar con una búsqueda visible encima, hasta que teclee otra tecla. Y si el fetch falla, no hay `try/catch`: «Loading dataset…» para siempre y controles muertos, sin error ni reintento.
- Arreglo: registrar listeners de inmediato (guardando el valor y aplicándolo al llegar los datos), deshabilitar con `aria-busy` o mostrar esqueletos mientras carga, y estado de error con botón de reintento.

### 2.2 Una letra o una stopword reordena todo sin filtrar nada — **MEDIA**
- Evidencia: tokens de longitud ≤1 y stopwords se descartan; si no queda ninguno, `matchesQuery` devuelve `true` para todos. «a» → 627 (pero reordenados por nombres que empiezan por A: AssemblyAI, Algolia, Appwrite…), «c» → 627 (Cohere primero), «best»/«mejor»/«quiero»/«sin»/«tarjeta»/«con tarjeta» → **627**. El usuario ve la lista saltar y el conteo no bajar: parece que la búsqueda está rota. «tarjeta» a secas debería significar algo; solo la frase exacta «sin tarjeta» activa el filtro estructurado.
- Arreglo: si tras limpiar no quedan tokens, no reordenar (score neutro) y/o mostrar pista («Escribe al menos 2 letras»); tratar «tarjeta» como intención (mostrar primero sin tarjeta).

### 2.3 La negación y las intenciones estructuradas se entienden al revés o no se entienden — **ALTA**
- Evidencia: «no free» → **463 con free tier** (exactamente lo contrario: el regex de intención dispara y «no» es stopword); «not free» → 98; «con tarjeta» → 627; «sin anuncios» → 47 resultados de **email marketing** (`anuncios→marketing`, y «sin» se descarta); «sin registro» → 1; «sin cuenta» → 0; «never expires» → **1** (Exa) pese a haber 249 «never», porque `expires` no está en el haystack; «no card required» → 43 frente a 272 sin tarjeta reales («required» exige coincidencia textual); «frontier» → 11 por menciones en prosa, no los 13 de `quality_tier` (campo no buscado).
- Y el atajo sinónimo rompe la intención contraria: «barato»/«cheap» → **570 resultados incluyendo los 164 sin free tier**, porque `barato→free` casa por substring con el texto del campo `free_tier` («Free…» aparece hasta en las fichas sin free tier) y la puerta estructurada solo se activa con las palabras literales gratis/free.
- Arreglo: capa de intenciones sobre campos estructurados (free, tarjeta, caducidad, anuncios, registro, calidad) detectada antes de tokenizar, con negación explícita; que los sinónimos de «gratis» activen la misma puerta que «gratis».

### 2.4 AND de tokens + substring: frases naturales mueren, palabras cortas inundan — **ALTA** (solapa con frentes 3/4; aquí el ángulo UX)
- Evidencia: cada token debe casar (`tokens.every`) y el match es `hay.includes(a)` (substring sin fronteras de palabra) u edit-1. Frases plausibles que dan **0**: «generar imagenes gratis sin tarjeta», «quiero generar imagenes gratis sin tarjeta», «transcribir audio», «codigo abierto», «sin caducidad», «nunca expira», «huggingface», «gpt-4o», «chatgtp» y «anthorpic» (transposición = distancia 2, edit-1 no la cubre). La curva es cruel: «imagen» 95 → «imagen gratis» 69 → «imagen gratis sin tarjeta» 32 → añadir «generar» **0**. En el otro extremo, substring inunda: «ai» **500/627**, «red» 284 (requi**red**, c**red**it), «pro» 220 (**pro**vider), «cat» 98, «art» 98 (sm**art**), «rag» 66 (sto**rag**e), «logo» **132** (sinónimo OR a design+images), «agent» 110, «model» 158, «song» 46 frente a «music» 22 (el OR con el token original suma ruido).
- UX resultante: el placeholder promete «Search anything: crear fotos, make music, code for free, DeepSeek…» pero el sistema castiga justo escribir como una persona. Sin sugerencias («¿quisiste decir…?»), sin autocompletado, sin chips de búsquedas populares, el 0 es un callejón: el estado vacío no propone la consulta que sí funciona.
- Arreglo: fronteras de palabra con prefijo (stemming ligero) en vez de substring libre; si el AND da 0, reintentar relajando el token menos frecuente y decirlo («Sin resultados para X; mostrando Y»); did-you-mean con distancia 2 para nombres; chips de ejemplo clicables bajo el buscador (las 4 del placeholder, que hoy hay que teclear a mano).

### 2.5 Sin retroalimentación de por qué casa cada resultado — **MEDIA**
- Evidencia: no hay resaltado de términos ni «matched: images» en la tarjeta; los `use_cases` que provocan el match son invisibles (31.1). Cuando «crear fotos» devuelve Mapbox y OCR.Space, el usuario no tiene forma de saber si es un error o una recomendación. El conteo tampoco se anuncia (`#results-title` sin `aria-live`; detalle en frente 22) y el placeholder desaparece al teclear sin dejar etiqueta visible (solo `aria-label`).
- Arreglo: resaltar coincidencias en nombre/tagline, mostrar chips de use_cases en la tarjeta, `aria-live="polite"` en el conteo.

### 2.6 Rendimiento por tecla y haystack reconstruido — **MEDIA**
- Evidencia: `matchesQuery` reconstruye `hay` y `words` de cada servicio en cada llamada, y `edit1` recorre todas las palabras por token sinónimo; sin debounce ni pre-cómputo. ≈14 ms de filtrado por consulta en escritorio de simulación, más el re-render completo (33.1). En un Android modesto con 627 tarjetas, teclear rápido = frames perdidos y sensación de que el input «se atasca».
- Arreglo: precomputar haystack/palabras una vez al cargar; debounce de render ~80–120 ms (filtrado inmediato, pintado agrupado); con show-more, el pintado deja de ser el cuello de botella.

### 2.7 Lo que sí funciona (para no romperlo)
- Sinónimos ES→EN amplios y bien elegidos en lo básico: «musica»/«MÚSICA»/«¡música!» → 22 con Suno/Udio arriba; acentos normalizados («imágenes», «código», «diseño», «presentación» funcionan); typos de distancia 1 («deepsek», «midjurney», «musik», «gogle») recuperan resultados; intenciones «gratis/free» y «sin tarjeta/no card» como puertas estructuradas son la idea correcta (falla su cobertura, 2.3). El input es grande, con foco visible por borde y `type="search"`.

---

## Prioridad de arreglo (orden sugerido)

1. **Show-more 60 + «Showing X of Y»** (33.1) — desbloquea rendimiento, scroll y donación/footer.
2. **Chips de caso de uso + categoría con conteos** usando el `state.cat/use` ya escrito (31.1).
3. **Semántica «tiene API/app»** (31.2) y **conteos + clear-all + chips activos** (31.5).
4. **Relevancia por tokens con sinónimos y pesos por campo**, desempate explícito (32.3/32.4); **selector de orden** (32.1) con defecto declarado (32.2).
5. **Estado en URL + restaurar al volver** (33.2).
6. **Listeners antes del fetch + error con reintento** (2.1); debounce + haystack precomputado (2.6).
7. **Intenciones estructuradas con negación** y puerta gratis para sinónimos (2.3); relajación al dar 0 + did-you-mean (2.4).
8. **Enum de caducidad en datos** y tri-estado de tarjeta desconocida (31.3/31.4).
