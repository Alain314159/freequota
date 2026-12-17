# Ataque 04 — Tarjetas (5), tabla comparativa (6), logos (34), presentación de datos (40)

Sitio: https://free-tier-radar-9n5.pages.dev/ · Repo: `~/workspace/free-tier-directory`
Método: lectura de `site/app.js`, `site/styles.css`, `site/index.html`, `scripts/gen_pages.py`; medición completa de `site/data/services.json` (**627 servicios**); fetch del sitio en vivo (el crawler solo ve el shell JS: «Loading dataset…», así que las afirmaciones visuales salen del código + simulación sobre el dataset, no de captura). Skill aplicada: `refactoring-ui` (jerarquía por peso/color, escalas, etiquetas como último recurso, contraste 4.5:1, color nunca como única señal).
Sin cambios de código. Solo este informe y el reclamo en la pizarra.

## Veredicto en una frase

La tarjeta es un **volcado de texto del JSON con forma de tarjeta**, no una unidad de escaneo: la jerarquía está invertida por un bug de clases, la decisión (tarjeta/caducidad/precio) va enterrada bajo párrafos legales y de benchmark, la tabla comparativa compara prosa en vez de valores, no hay ni un solo logo en 627 servicios, y el 82 % del catálogo parece «sin datos» frente al 18 % enriquecido.

---

## 5 · Tarjetas

### 5.1 [CRÍTICA] Bug de clases: `.tagline` y `.verified` no existen en el CSS — la jerarquía está invertida
- Evidencia: `app.js:113` emite `<p class="tagline">` y `app.js:121` `<p class="verified">`; `styles.css` define `.tag` (línea 27) y `.meta` (línea 33), que la tarjeta nunca usa. Ninguna regla `.tagline`/`.verified` existe.
- Consecuencia: tagline y verified caen al estilo por defecto del navegador: **16px, color primario `--g900`, margen `1em` arriba/abajo** (que se suma al `gap:8px` de `.card` → ~24px de aire fantasma entre bloques). El tagline (texto secundario) se renderiza **más grande y más oscuro que el límite gratuito** (`.limit`, 15px regular, `styles.css:32`), que es el dato principal del producto. «Verified 2026-…» compite en peso con el nombre. Y `.meta{margin-top:auto}` nunca aplica: el pie no se ancla al fondo (ver 5.5).
- Fix: renombrar en CSS `.tag`→`.tagline` (14px, `--g700`, `margin:0`) y crear `.verified` (12px, `--g500`, `margin-top:auto`, `padding-top:12px`). Subir `.limit` a 16px/600 o dejar 15→16 de la escala tipográfica (15 y 13px de `.limit`/`.notes` no están en la escala 12/14/16/18/20 de la skill).

### 5.2 [ALTA] Sobrecarga: mediana 364 caracteres por tarjeta, p90 713, máx. 1.183
- Evidencia (medido): texto total de tarjeta mediana 364, p90 713, máximo 1.183 caracteres; 48 tarjetas >800. `free_tier` solo ya es un párrafo de mediana 123 / p90 186 / máx. 307 caracteres. `notes` (97 % de las tarjetas) mediana 116, máx. 494. Todo se muestra siempre, sin truncar ni «ver más» (el detalle ya existe en `/services/<id>/`).
- Con 627 tarjetas renderizadas de una vez, escanear = leer. Refactoring UI: enfatizar des-enfatizando; aquí todo grita al mismo volumen (13–16px, dos grises).
- Fix: tarjeta = nombre + tagline (1 línea, ellipsis) + límite (máx. 2 líneas, números en negrita) + fila de decisión (ver 5.4) + pie. `notes`, benchmark completo y regiones → página de servicio o `<details>`. Objetivo ≤220 caracteres visibles.

### 5.3 [ALTA] El dato que vende no se puede escanear: límites como prosa sin números destacados
- Evidencia: solo 60/627 `free_tier` empiezan por dígito o `$`; el resto es prosa («No free plan for new users: new sign-ups must subscribe to Pro ($29/month…)», 307 caracteres). No hay extracción de la cifra clave (cuota, unidad, periodo), ni `font-variant-numeric: tabular-nums` en ningún sitio.
- Fix: campo estructurado `quota_value/quota_unit/period` o, mínimo, resaltar con regex la primera cifra+unidad en `<strong>` y poner el resto en gris. La cifra es el titular de la tarjeta, no el tagline.

### 5.4 [ALTA] Badges: 4–8 por tarjeta (mediana 6), con frases enteras dentro de píldoras
- Evidencia: distribución 4×37, 5×144, 6×255, 7×175, 8×16. `paid_from` se mete como badge (`app.js:20`): mediana 43 caracteres, 276/434 >30 y 136 >60, máx. 159 → píldoras multilínea deformes. `expires` igual (`app.js:18`): 59/390 >30 caracteres, máx. 127 («Daily credits renew at 00:00 UTC and expire at the end of the day if unused; membership credits expire…»). Una píldora de 3 líneas deja de ser píldora.
- Ruido semántico: categoría cruda con guiones en 453/627 («llm-api», «ai-image-editing» sin humanizar); «Specialist» en 543/627 (87 %) no discrimina nada; `quality_tier` siempre verde (`app.js:10`) incluido «basic» — verde = bueno, «basic» no lo es; «No free tier» es `warn` ámbar y no `bad` (la clase `.badge.bad` existe y nunca se usa).
- Contraste: badge `good` 3.49:1 y `warn` 3.11:1 en claro (3.26/3.75 en oscuro) a 12px/600 → **no llega a 4.5:1** (la skill: el 3:1 es solo para texto ≥24px o 18.66px bold).
- Orden: los badges de decisión (No card / caducidad / Paid) van **después** de modelos+benchmark+regiones (`app.js:115-119`), es decir tras hasta ~870 caracteres de prosa enriquecida.
- Fix: máximo 3 badges cortos y binarios arriba (Free tier/No · No card · Never expires), con texto oscuro sobre tinte para pasar 4.5:1; categoría humanizada como texto gris junto al nombre, no badge; «Specialist/Generalist» fuera; `paid_from` y `expires` largos como línea de texto etiquetada, nunca píldora; calidad con escala de color real (frontier/strong/good/basic ≠ todo verde).

### 5.5 [MEDIA] Alturas desiguales y vacío al fondo
- Evidencia: `.grid` estira las tarjetas de la fila; `.card` es flex-column pero sin `margin-top:auto` efectivo (5.1), así que en una fila mixta (una enriquecida de 1.000 caracteres junto a una base de 200) el pie flota a media tarjeta y queda un bloque vacío debajo. El enriquecimiento (18 %) garantiza filas mixtas en casi toda la parrilla.
- Fix: pie anclado (5.1) + truncado (5.2) reduce la varianza; si se mantiene la prosa, `align-items:start` (masonry pobre) es menos feo que el vacío.

### 5.6 [MEDIA] Afordancia engañosa: la tarjeta «se levanta» pero no es clicable
- Evidencia: `.card:hover` eleva y desplaza toda la tarjeta (`styles.css:25`), pero el único enlace es el título → página interna; no hay CTA «Visit» ni enlace al servicio (la URL externa solo aparece disfrazada de «official source», que en realidad apunta a `source_url`). `transition` está declarado solo en `:hover`: al salir el ratón, el retorno es un salto seco. En táctil, el hover no existe y no hay señal de que el título sea enlace (sin subrayado ni color hasta hover).
- Fix: o tarjeta entera clicable (stretched-link) con dos acciones explícitas («Details» / «Visit ↗»), o sin elevación. `transition` en `.card`. Título con color de enlace o flecha visible siempre.

### 5.7 [MEDIA] Emojis como sistema de etiquetas
- Evidencia: `🆓 Models:` / `💳 Paid unlocks:` / `📊 <benchmark>` / `🌍 <regions>` (`app.js:115-118`). Benchmark y regiones **no tienen etiqueta de texto**, solo emoji: un lector de pantalla anuncia «gráfico de barras» / «globo terráqueo» y el usuario que no decodifique el emoji no sabe qué está leyendo. Renderizado inconsistente entre plataformas y a 13px ilegible en algunos sistemas.
- Fix: etiqueta de texto pequeña en mayúsculas grises («BENCHMARK», «REGIONS») o icono SVG + texto; emoji fuera de los datos (la skill: color/icono nunca como única señal).

### 5.8 [BAJA] Fuera de escala
- Padding de tarjeta 20px, gap de badges 6px, padding de badge 2px, `.limit` 15px, `.notes` 13px: ninguno está en las escalas de espaciado (4/8/12/16/24) ni tipográfica de la skill. No es grave solo, pero es por lo que «se ve casi bien» sin estarlo. Radio 16px uniforme en tarjeta/tabla/buscador/support: todo igual de redondo, nada jerarquiza.

---

## 6 · Tabla comparativa

### 6.1 [CRÍTICA] Compara prosa, no valores: imposible comparar de un vistazo
- Evidencia: 8 columnas (`index.html:54`) en un contenedor de 1.120px útiles, sin anchos de columna, sin `min-width`, sin scroll horizontal (`#tablewrap` no tiene `overflow-x`), sin cabecera pegajosa ni primera columna fija, sin ordenación por columna, sin zebra ni resaltado de fila. Contenido por fila: mediana 194, p90 367, máx. 570 caracteres; `free_tier` (mediana 123) y `benchmark` (mediana 182) son párrafos dentro de celdas → filas altísimas donde el ojo pierde la correspondencia horizontal entre «Service» y «Benchmark». En móvil, 8 columnas de prosa se estrujan en ~360px (nombres de modelo sin espacios pueden desbordar: no hay `overflow-wrap`).
- Fix: tabla de valores cortos (cuota, tarjeta sí/no, caduca, precio desde, acceso) con `overflow-x:auto`, `thead` sticky, primera columna sticky, ordenable, zebra suave + hover de fila, `tabular-nums`. La prosa (benchmark/regiones/notas) fuera de la tabla o en fila expandible.

### 6.2 [ALTA] Dos columnas muertas para el 82 % y «?» en la mitad
- Evidencia: «Free models» vacía («—») en 513/627 (82 %), «Benchmark» en 515/627 (82 %); ambas vacías en 485 (77 %). «Paid from» vacía en 193 (31 %). «Card?» = «?» en 320/627 (51 %), sin leyenda de qué significa «?» (¿desconocido? ¿no aplica?). La tabla es una pared de guiones con ocasionales párrafos.
- Fix: columnas dinámicas según contexto (si el filtro es llm-api, mostrar modelos/benchmark; si no, ocultarlas), o limitar la vista tabla a «comparar seleccionados» (marcar 2–5 tarjetas → tabla de esos, donde el vacío se nota menos). «?» → «Unknown» en gris con tooltip/leyenda.

### 6.3 [ALTA] La tabla es peor que la tarjeta para decidir: faltan caducidad y calidad
- Evidencia: columnas = Service/Topic/Free tier/Access/Card?/Paid from/Free models/Benchmark. No están `expires` (presente en 390), `quality_tier`, `regions`, `best_for` ni `verified_at`, que sí están en la tarjeta. Quien pulsa «Compare as table» pierde justo el dato de caducidad que el hero promete («when they expire»). Además el enlace de la tabla va a la URL externa (`app.js:99`) mientras el de la tarjeta va a `/services/<id>/` (`app.js:112`): mismo gesto, destinos distintos, sin avisar.
- Fix: añadir Expires + Quality, quitar Topic (o humanizarlo), unificar destino del nombre (interno) + columna/acción «Visit ↗» separada.

### 6.4 [MEDIA] Sin semántica de tabla comparativa
- Sin `<caption>`, sin `scope="col"`, sin `aria-sort`; «✅/❌» prefijando la prosa de `free_tier` (`app.js:101`) duplica el significado y ensucia la celda más ancha. «Card?» Yes/No/? sin color ni badge, mientras en la tarjeta sí hay color: dos lenguajes visuales para el mismo dato.
- Fix: caption + scope, estado como badge corto en su propia columna («Free»/«No free»), y reutilizar el mismo componente de estado en tarjeta y tabla.

---

## 34 · Imágenes / logos de servicios

### 34.1 [ALTA] Cero logos en 627 servicios: la parrilla es indistinguible
- Evidencia: ningún campo `logo/image/icon/favicon` en el dataset; cero `<img>` en `app.js`/`index.html`; las páginas `/services/<id>/` tampoco llevan logo (muestra Groq: solo texto). 627 tarjetas blancas con título en el mismo peso: no hay ancla visual para reconocer «el de Groq / el de Canva» al escanear, que es justo lo que un directorio necesita (los competidores tipo TAAFT/Futurepedia son rejillas de logos). El único elemento gráfico del sitio es el 📡 del título/favicon.
- Fix (orden de preferencia):
  1. **Monograma generado**: tile 40×40 con la inicial, color determinista por hash del nombre, radio 12px. Cero red, cero derechos, cero roturas, funciona offline y en oscuro. Es el 80 % del beneficio de escaneo.
  2. Favicon real cacheado en build (hay 611 hosts únicos): descargar en CI a `site/logos/<id>.png` 64px, `loading="lazy"`, `width/height` fijos, `alt=""` (decorativo, el nombre ya está), fallback a monograma si falla o es genérico. **No** hotlinkear el servicio de favicons de Google en runtime: dependencia, privacidad (cada visita filtra qué servicios mira) y favicons diminutos estirados.
- Si se hace (2): normalizar sobre fondo neutro (logos transparentes pensados para claro desaparecen en dark mode), no escalar más allá de ~40px (la skill: nunca escalar un icono lejos de su tamaño), y revisar marcas que prohíben uso — uso nominativo en directorio es práctica común, pero el monograma lo evita todo.

### 34.2 [MEDIA] Sin imagen social por servicio
- Las páginas de servicio no tienen `og:image` ni logo que compartir; al compartir una tarjeta/servicio no hay nada visual. (El detalle SEO/OG es del ataque-12; aquí solo consta que la ausencia de logos lo agrava.) El monograma de 34.1 generado como PNG/SVG por servicio resolvería también esto.

---

## 40 · Presentación de datos: benchmarks / modelos / regiones

### 40.1 [CRÍTICA] El benchmark es un párrafo de descargos, no un dato
- Evidencia: 112/627 con benchmark; longitud mediana 182, p90 242, máx. 303 caracteres, todo en `.notes` 13px gris, sin etiqueta de texto (solo 📊). Mezcla en la misma frase: índice (AA v5), velocidad (tok/s), Elo, % de acierto, fecha, fuente y **la advertencia de que no describe el tier gratuito**: 29 mencionan «paid», 18 «no free», 16 «not own model», 21 «vendor»-reported, 2 «not comparable». Ej.: «Paid flagship Gemini 4 Neon (xhigh): Artificial Analysis Intelligence Index v5 61.5…; free-tier models are weaker…». El número grande que el ojo captura es el del modelo **de pago** en un directorio de tiers gratuitos. Y `benchmark_source_url` existe para los 112 pero **nunca se renderiza**: la afirmación más delicada de la tarjeta es la única sin fuente enlazada.
- Fix: estructurar `score, metric, model, applies_to (free|paid|platform), source, date, comparable` y pintar: cifra grande + métrica + chip «free model»/«paid flagship» + fecha + enlace a la fuente. Si el score no es del tier gratuito, atenuarlo o moverlo a la página de detalle. Nunca mezclar métricas distintas (Elo vs % vs índice) en la misma columna sin normalizar — en la tabla hoy conviven como si fueran comparables.

### 40.2 [ALTA] Regiones: texto legal donde el usuario busca un sí/no
- Evidencia: 113/627 con regiones; mediana 211, p90 332, máx. 537 caracteres de prosa jurídica («No supported-country list published; services agreement prohibits use in a manner that breaches Export Control Laws, defined to include U.S. Export Administration Regulations, OFAC…»). 38/113 empiezan por «No supported…/No general…»: la primera línea que se lee es la ausencia de dato. La pregunta real del visitante —«¿puedo usarlo desde mi país?»— no se responde sin leer el párrafo entero buscando su país entre la lista de sancionados. `regions_source_url` (113) tampoco se renderiza.
- Fix: estado estructurado `available / restricted / unknown` + lista de países excluidos como chips + «unknown» honesto en gris; el texto legal completo a la página de servicio con su fuente. Ideal: selector «mi país» que tiñe las tarjetas (dato ya casi está: los países excluidos se nombran en el texto).

### 40.3 [ALTA] Modelos: listas en prosa, sin chips ni contexto, y a veces duplicadas
- Evidencia: `free_models` 114/627 (mediana 50, máx. 161 caracteres), `paid_models` 110 (mediana 68), separados por `;` en una línea gris. Sin chips por modelo, sin ventana de contexto en la tarjeta (`context_window` solo en 41 y solo se pinta en la página de servicio), sin precio por modelo. En 4 servicios `free_models` y `paid_models` son **idénticos** (muestra: Groq lista los mismos modelos como gratis y como «Paid unlocks») → el usuario concluye que pagar no desbloquea nada o que el dato está mal.
- Fix: chips por modelo (máx. 4 + «+N»), contexto como dato corto junto a la cuota, y si free=paid, una sola línea «same models, higher limits» o lo que aplique.

### 40.4 [ALTA] Acantilado de cobertura: el 82 % parece roto
- Evidencia: benchmark/modelos/regiones/calidad solo en ~112–114 (18 %); los otros ~515 no muestran nada en su lugar. En una parrilla mezclada, las tarjetas enriquecidas parecen «las buenas» y las demás incompletas, sin ninguna explicación («not yet enriched» no existe). `best_for` va pegado al benchmark con «·» (`app.js:117`): la recomendación («Best for: …», mediana 82 caracteres) hereda la ilegibilidad del párrafo anterior en vez de ser el titular que podría ser.
- Fix: o enriquecer por categorías completas (que el acantilado coincida con el filtro y no salpique la parrilla), o mostrar en las no enriquecidas un hueco honesto y discreto. `best_for` como línea propia destacada: es, de todo el enriquecimiento, lo más útil para decidir.

### 40.5 [MEDIA] Datos de decisión capturados y nunca mostrados
- Evidencia: `commercial_use_free` (103), `trains_on_data_free` (94), `ads_free_tier` (61), `watermark_free` (51) no se renderizan en tarjeta, tabla ni página de servicio (`gen_pages.py:12-15` tampoco los incluye). `decision_notes` (156) solo aparece como fallback de `notes` en la página de servicio. «¿Puedo usarlo comercialmente? ¿Entrenan con mis datos?» son preguntas de decisión de primer orden y el dato ya está pagado.
- Fix: fila de iconos/badges binarios con etiqueta (Commercial ✓/✗, Trains on data, Watermark, Ads) cuando exista el dato; ausencia = no pintar (no «?»).

### 40.6 [MEDIA] `paid_from` no es un precio
- Evidencia: 434/627 con dato; solo 240 empiezan por `$`; mediana 43, p90 89, máx. 159 caracteres («on-demand pay-as-you-go per token, e.g. Gemma 4 E2B $0.04 input / $0.08 output per 1M tokens (US regions); batch inference 50% below…»). Como badge (5.4) y como columna de tabla es incomparable entre filas: unos son $/mes, otros $/token, otros «prepaid credits».
- Fix: `paid_from_value + unit (month|1M tokens|one-time)` para la vista comparativa; la explicación larga, a la página de servicio.

### 40.7 [BAJA] Ruido repetido: «Verified 2026-12-17» ×627
- Las 627 tarjetas repiten la misma fecha (todo el dataset verificado el mismo día) con enlace «official source» idéntico en forma. Es información del dataset, no de la tarjeta: va en la cabecera («last verified…» ya existe en `#meta`). En la tarjeta solo debería aparecer si un servicio se desvía de la fecha común o lleva >N días sin verificar — entonces sí es señal.

---

## Orden de arreglo sugerido (impacto/esfuerzo)

1. **5.1** clases `.tagline`/`.verified` + pie anclado — 10 minutos, arregla la jerarquía de las 627 tarjetas.
2. **5.4** badges: máx. 3, cortos, arriba, contraste ≥4.5:1; fuera píldoras-frase y «Specialist».
3. **5.2/5.3** truncar tarjeta y destacar la cifra de cuota; prosa larga a detalle/`<details>`.
4. **34.1** monograma con inicial (cero red) en tarjeta y página de servicio.
5. **6.1–6.3** tabla de valores cortos, ordenable, sticky, columnas según contexto, +Expires/Quality, destino unificado.
6. **40.1/40.2** benchmark y regiones estructurados con chip free/paid y estado available/restricted/unknown + fuentes enlazadas (`benchmark_source_url`, `regions_source_url` ya existen).
7. **40.5** pintar commercial/trains/watermark/ads ya capturados.
8. **40.4** decidir la política del acantilado 18/82 (enriquecer por categoría o hueco honesto) y **40.3** chips de modelos.

Lo que está bien y no hay que romper: paleta HSL con roles y dark mode por variables, radios/sombras consistentes en intención, `esc()` en todo lo interpolado, y que el enriquecimiento exista — el problema no es el dato, es que se pinta como volcado de texto.
