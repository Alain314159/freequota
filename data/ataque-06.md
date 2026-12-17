# Ataque 06 — Tipografía (9), espaciado/ritmo (11), copy/microcopy (25), i18n/idioma (24)

Sitio: https://free-tier-radar-9n5.pages.dev/ · Repo: `~/workspace/free-tier-directory`
Método: lectura de `site/styles.css` (44 líneas), `site/index.html` (73) y `site/app.js` (153) completos;
conteo programático de valores CSS y clases; muestra del dataset vivo (`site/data/services.json`, 627 servicios);
contraste con las escalas de la skill `refactoring-ui`. Sin cambios de código (solo reclamada la pizarra).
Severidad: **Alta** = rompe jerarquía/comprensión/confianza · **Media** = fricción o inconsistencia visible ·
**Baja** = pulido.

Escalas de referencia (Refactoring UI):
- Tipo: `12 14 16 18 20 24 30 36 48 60 72` (px o rem, nunca em para el tamaño).
- Espaciado: `4 8 12 16 24 32 48 64 96 128…` (ningún par adyacente a menos de ~25%).
- Pesos: dos (400/500 cuerpo, 600/700 énfasis). Interlineado inverso al tamaño; medida 45–75 caracteres.
- Más espacio alrededor de un grupo que dentro de él.

---

## 9 · Tipografía

### 9.1 [ALTA] Las clases que usa la tarjeta no existen en el CSS: jerarquía invertida
- Evidencia: `app.js` renderiza `<p class="tagline">` y `<p class="verified">`, pero `styles.css` define
  `.tag` (14px, gris) y `.meta` (12px, gris, `margin-top:auto`) — nombres de una versión anterior.
  `tagline` y `verified` no tienen **ninguna** regla: heredan el cuerpo por defecto (16px, `--g900`, peso 400).
- Resultado: en cada tarjeta el tagline (secundario) se lee a 16px en negro, **más grande y oscuro que el
  límite gratuito** (`.limit`, 15px), que es el dato principal del producto. Y la línea "Verified … · official
  source" (terciaria) también va a 16px negro, compitiendo con el título de 20px. La pirámide
  primario/secundario/terciario está al revés en el componente que se repite 627 veces.
- Arreglo: renombrar en CSS `.tag→.tagline` y aplicar `.meta` a la línea verified (o al revés en JS).
  Es el arreglo tipográfico de mayor impacto y es de una línea.

### 9.2 [ALTA] La línea de estadísticas del hero usa `.meta` y se desalinea
- Evidencia: `<p class="meta" id="meta">` en `index.html`, pero `.meta` es `display:flex;
  justify-content:space-between` pensado para la tarjeta. Un único nodo de texto en un flex con
  space-between se pega a la izquierda, rompiendo el centrado del hero (`header{text-align:center}` no
  centra un flex item). Además va a 12px gris: "627 services · … · last verified …" es la principal señal
  de confianza y se presenta como nota al pie.
- Arreglo: clase propia `.stats-line` (14px, `--g700`, centrado, sin flex) o resucitar el diseño `.stats`
  que ya existe muerto en el CSS (ver 9.7).

### 9.3 [MEDIA] Dos tamaños fuera de escala crean una rampa embarrada 12-13-14-15-16
- Evidencia (conteo de `font-size`): 14px×7, 18px×3, 12px×3, 20px×2, **13px×2** (`.notes`, `footer`),
  48, **15** (`.limit`), 30, 36. Siete de nueve valores están en la escala — bien — pero 13 y 15 se cuelan
  entre 12/14 y 14/16. La regla de la skill: adyacentes a menos de ~25% hacen la elección invisible; aquí
  hay cinco tamaños entre 12 y 16px conviviendo en la misma tarjeta (badge 12, notes 13, tag 14,
  limit 15, tagline heredado 16). Nadie percibe 13 vs 14; solo se percibe ruido.
- Arreglo: eliminar 13 y 15. `.notes` y `footer` → 14 (o 12 si son terciarios de verdad); `.limit` → 16
  con peso 600 para que el dato principal se imponga por peso, no por un tamaño huérfano.

### 9.4 [MEDIA] Interlineado único para todo: titulares flojos, badges hinchados
- Evidencia: solo dos `line-height` en todo el CSS: `body{1.5}` y `h1{1.05}`. El h2 de 30px hereda 1.5
  (=45px de línea, titular de dos líneas con aire de párrafo); el h3 de tarjeta (20px) también; los badges
  de 12px van a 18px de línea + padding, pills más altas de lo que su texto pide. La skill pide interlineado
  inverso al tamaño: ~1.1–1.25 en titulares, 1.5 en cuerpo, ~1.3 en UI pequeña.
- Arreglo: `h2{line-height:1.2}`, `.card h3{1.25}`, `.badge,.controls{1.3}`, mantener 1.5 en cuerpo/notas.

### 9.5 [MEDIA] Medida de línea descontrolada fuera del hero
- Evidencia: `.sub` está bien acotado (max-width 640px a 18px ≈ 71 caracteres, dentro de 45–75). Pero los
  párrafos de `#support` y del `footer` ocupan los 1152px del `.wrap`: ~120+ caracteres por línea a 16px,
  el doble de lo legible. Es justo el texto que pide dinero y el que pone el descargo legal.
- Arreglo: `max-width:35em` en `#support p, footer p` (em aquí sí es correcto: la medida escala con el texto).

### 9.6 [BAJA] Sin números tabulares ni pila tipográfica deliberada
- Evidencia: `font-family:system-ui,…` sin `font-variant-numeric`. El sitio es una tabla de cifras
  (límites, precios, fechas, conteos) y los dígitos proporcionales de cada SO hacen bailar columnas y
  conteos al filtrar ("Services (627)" → "(98)"). Tampoco hay `font-weight` declarado en h1/h2/h3: se
  depende del bold del navegador (700) mientras los botones/badges usan 600 — dos pesos de énfasis sin decidir.
- Arreglo: `font-variant-numeric:tabular-nums` en `body` o al menos en tabla/meta; declarar pesos
  (h1/h2 700, h3 600) como tokens. El `code` de la dirección USDT hereda tamaño sin regla: fijar 14px mono.

### 9.7 [BAJA] CSS muerto que confunde el sistema
- Evidencia: `.stats`, `.searchbar`, `.filters`, `.tag`, `.support`, `.change`, `button.copy`, `.accent`,
  `#count` están definidos y no se usan en HTML ni JS (verificado por cruce de clases). Es un tercio del
  archivo describiendo una interfaz que ya no existe — y es la causa raíz de 9.1/9.2: el rediseño cambió
  el HTML/JS y dejó el CSS viejo.
- Arreglo: borrar lo muerto o resucitarlo a propósito; que cada clase definida tenga un uso y viceversa.

### Lo que está bien (no tocar)
h1 48→36px en móvil (ambos en escala, el grande encoge más rápido que el cuerpo); buscador a 18px
(evita el zoom automático de iOS); `letter-spacing:-.02em` en h1 y `.04em` en `th` uppercase de 12px;
solo dos pesos en uso real; ningún `em` en tamaños de fuente.

---

## 11 · Espaciado / ritmo

### 11.1 [ALTA] El ritmo interno de la tarjeta no es el que dice el CSS: márgenes UA + gap
- Evidencia: `.card{display:flex;flex-direction:column;gap:8px}` sugiere ritmo de 8px, pero los `<p>`
  sin regla de margen (`tagline`, `verified`) conservan el margen por defecto del navegador (1em = 16px),
  y en flex los márgenes **no colapsan**: se suman al gap. Ritmo real: título→tagline 24px,
  tagline→límite 24px, límite→notas 8px, badges→notas 8px, notas→verified 24px, y bajo "verified"
  16px de margen + 20px de padding = 36px contra 20px arriba. La tarjeta respira al azar según qué
  elementos traiga cada servicio (notes/benchmark/regions son opcionales).
- Arreglo: reset `p{margin:0}` dentro de `.card` (o global) y gobernar todo con el gap; subir el gap a
  12 y dar a `.badges` un `margin-top:4px` extra para agrupar (más aire alrededor del grupo que dentro).

### 11.2 [ALTA] "Verified" no se pega al fondo: tarjetas desalineadas en la fila
- Evidencia: el `margin-top:auto` que alineaba el pie de la tarjeta vivía en `.meta`, clase que el JS ya
  no emite (ver 9.1). En una fila de tarjetas de alturas distintas, la línea verified flota justo tras el
  contenido en vez de alinearse entre vecinas. Con límites de mediana 123 caracteres y máximo 307, las
  alturas varían mucho: el desorden se nota en cada fila.
- Arreglo: el mismo renombrado de 9.1 lo resuelve (`.verified{margin-top:auto;padding-top:8px}`).

### 11.3 [MEDIA] Valores fuera de la escala de espaciado
- Evidencia (conteo): en escala dominan 16×15, 8×13, 12×11, 24×7, 32×5, 48×2. Fuera de escala:
  **6px** (padding de `.searchbar` muerta, gap de `.badges`), **10px×6** (celdas `10px 12px`, controles
  `10px 14px`, `.btn 10px 18px`), **14px**, **18px**, **20px×4** (padding de tarjeta, padding horizontal
  del buscador), **2px** (badge vertical). Hay 14 combinaciones distintas de padding para un sitio de
  una página. 10/14/18/20 son exactamente los valores "a ojo" que la escala existe para evitar: nadie
  distingue 10 de 12, pero el conjunto pierde el ritmo.
- Justificados y a conservar: `min-height:44px` (objetivo táctil), `999px` (pill), `320px` (minmax de
  columna), `1152px` (wrap), `top:12px` sticky (en escala).
- Arreglo: mapear 6→4/8, 10→8 o 12, 14→12 o 16, 18→16, 20→24 (tarjeta) / 16 (buscador). Padding de
  tarjeta 24 además separa mejor dentro/fuera frente al gap de grid de 16 (hoy 20 vs 16 = 25% justo,
  el mínimo para que se perciba la diferencia; 24 vs 16 se lee de inmediato).

### 11.4 [MEDIA] Espaciado entre secciones duplicado y triple
- Evidencia: `section{padding:32px 0}` en secciones adyacentes suma 64px entre bloques; la grid añade
  `padding-bottom:32px` y la tabla `margin-bottom:32px`, así que entre la última tarjeta y "Support the
  radar" hay 32+32+32 = 96px de vacío sin intención. El header (48/24) + `.controls{margin:16px 0}` +
  sección (32) apila otros tres valores antes de "Services". No hay un ritmo vertical de página, hay
  sumas accidentales.
- Arreglo: una sola fuente de ritmo: `section{padding:48px 0 0}` y quitar los márgenes inferiores de
  grid/tabla; o `main{display:flex;flex-direction:column;gap:64px}` y secciones sin padding.

### 11.5 [MEDIA] Componentes que perdieron su contenedor
- Evidencia: `<section id="support">` pero el panel es `.support` (fondo `--p100`, padding 24, centrado):
  la sección de donación se renderiza como texto suelto a ancho completo, sin panel. Igual el botón
  "Copy" usa `.chip` en vez de `button.copy`. Y `#changes-list` es un `<ul>` sin estilos: viñetas y
  sangría por defecto del navegador (~40px) y sin separación entre ítems, mientras `.change` (tarjeta con
  borde izquierdo) existe muerta. Tres bloques visibles con el espaciado por defecto del UA, ajeno al sistema.
- Arreglo: aplicar las clases pensadas o borrarlas; `ul{list-style:none;padding:0}` + gap 8 en cambios.

### 11.6 [BAJA] Radios y sombras: casi un sistema
- Radios: 16 (tarjeta/buscador/tabla), 8 (código/cambio), 999 (pills) — tres valores coherentes, bien.
  Sombras: dos elevaciones (1px/3px reposo, 10px/24px hover/buscador) dentro de la escala de la skill.
  Único pero: la sombra del buscador y la del hover son idénticas, así que "flotando por sticky" y
  "levantado por hover" se leen igual; y el hover mueve la tarjeta -2px sin que el foco de teclado reciba
  el mismo trato (eso es frente 21, solo se anota la incoherencia visual).

---

## 25 · Copy / microcopy

Inventario revisado: título/meta/OG, h1, subtítulo, línea meta, placeholder, 2 toggles, 2 selects,
botón de vista, "Recent changes", "Services (n)", estado vacío, cabeceras de tabla, badges, líneas de
tarjeta, sección de apoyo, footer, y los textos que genera `app.js` (Copied, View as cards, Verified…).

### 25.1 [ALTA] La promesa central se contradice a sí misma
- Evidencia: el subtítulo afirma "Every entry is verified against the official pricing page and
  **re-checked automatically every day**". La línea meta lo rebaja a "re-checked daily **by a bot**", el
  feed de cambios dice "Official pricing page changed — limits **flagged for re-verification**" (es decir:
  el bot detecta cambios, no re-verifica límites), y el footer cierra con "always confirm before depending
  on a free tier in production". Cuatro niveles de promesa en una pantalla. Además los 627 `verified_at`
  son la misma fecha: "verificado" hoy significa "cargado hoy", no una auditoría escalonada.
- Arreglo (decir lo que el bot hace, que ya es valioso): "Limits checked against the official pricing
  page. A bot watches those pages daily and flags any change here." Y en tarjeta: "Checked 2026-12-17 ·
  official source". La honestidad es el producto; la sobrepromesa lo erosiona.

### 25.2 [ALTA] Enums crudos como copy visible en cada tarjeta
- Evidencia: el primer badge de las 627 tarjetas es el slug interno de categoría: `llm-api` (52),
  `ai-coding` (37), `ai-productivity`, `error-tracking`, `other-dev`… (54 categorías, todas en formato
  slug). Se suman `frontier/strong/good/basic` sin escala explicada (112 tarjetas), `Generalist/Specialist`
  en todas (jerga sin definir: ¿generalista de qué?), y el badge de expiración con texto libre de hasta
  **127 caracteres** ("Daily credits renew at 00:00 UTC and expire at the end of the day if unused;…",
  70 servicios con >25 caracteres) dentro de una pill. El badge `Paid: …` igual: frases enteras
  ("pay-as-you-go per token, e.g. gpt-6-luna $0.10 input / $0.50 output per 1M tokens") en formato pill.
- Arreglo: mapa de etiquetas humanas (`llm-api→LLM API`, `ai-coding→AI coding`…), quitar
  Generalist/Specialist o convertirlo en dato de la línea de notas, y acotar badges a ≤3 palabras:
  expiración y precio largo van como línea de texto, no como pill. `frontier` necesita tooltip o
  leyenda ("frontier = top-tier models") o fuera.

### 25.3 [MEDIA] El placeholder es la única instrucción y promete de más
- Evidencia: "Search anything: crear fotos, make music, code for free, DeepSeek…" mezcla ES/EN sin
  explicar que se puede buscar en español (es una función real y diferenciadora, escondida en un
  placeholder que desaparece al teclear), y "anything" sobrepromete sobre un catálogo cerrado con
  coincidencia AND por tokens. No hay ejemplos clicables ni texto de ayuda persistente.
- Arreglo: placeholder corto ("Search 627 services — try 'crear fotos' or 'DeepSeek'") + fila de chips
  de ejemplo clicables bajo el buscador que sobreviven al tecleo.

### 25.4 [MEDIA] La misma idea, cuatro nombres
- Evidencia: tarjeta (badge) "No card" / toggle "No card required" / tabla "Card? Yes/No/?" / subtítulo
  "whether a card is required". Toggle "Never expires" / badge de expiración "never" en minúscula cruda /
  "trial 7 days". Select "App / web only" / badge "App / web" (el "only" se cae). Select "Free tier: all /
  Has free tier / No free tier" (gramática de formulario interno). Tabla "Topic" para lo que en tarjeta es
  categoría. Botón "Compare as table" ↔ "View as cards" (comparar ≠ ver; el par no es simétrico).
- Arreglo: glosario único de 6 términos y aplicarlo en los 4 sitios: *No card needed · Card needed ·
  Never expires · Trial · API · App only · API + app*. Selects con etiqueta visible o primera opción
  "Card: any" estilo consistente.

### 25.5 [MEDIA] Estados sin salida ni explicación
- Evidencia: vacío = "No services match. Try clearing filters." sin botón para limpiar, sin decir si
  fue la búsqueda o los filtros, sin sugerencias. Carga = "Loading dataset…" y si el fetch falla no hay
  copy de error: `init()` no captura el fallo de `services.json`, la página se queda "cargando" para
  siempre. "Copy" → "Copied" y nunca vuelve ni confirma qué se copió; si el portapapeles falla, silencio.
  "Services (98)" no dice "98 of 627" al filtrar.
- Arreglo: vacío con botón "Clear search & filters" y eco de la consulta; error de carga con reintento;
  "Copied ✓" que revierte a los 2s; conteo "98 of 627 services".

### 25.6 [MEDIA] Sección de apoyo: buen gancho, fricción después
- Evidencia: "If it saved you from a surprise bill or a dead free tier…" es el mejor copy del sitio.
  Pero sigue "open source and free" (redundante), la advertencia de red se repite dos veces ("BNB Smart
  Chain (BEP-20) only" en negrita + "⚠️ Send only BNB Smart Chain assets… other networks will be lost"),
  no hay cantidad sugerida ni para qué va el dinero, y "⭐ Star on GitHub" compite al mismo nivel visual
  que donar sin jerarquía de acción (primaria/secundaria).
- Arreglo: una sola advertencia junto a la dirección; cantidad ancla ("even 5 USDT covers…"); donar =
  primaria, estrella = enlace terciario. (La mecánica de donación es el frente 14; esto es solo el texto.)

### 25.7 [BAJA] Micro-inconsistencias de superficie
- "official source" en minúscula tras "Verified 2026-12-17 ·" frente a "Models:", "Paid unlocks:",
  "Best for:" capitalizados. Emojis como prefijo solo en algunas líneas (🆓💳📊🌍) y no en límite/tagline;
  🆓 además es texto inglés dentro de un emoji. En tabla, ✅/❌ redundan con el texto del límite y el ❌
  tiñe de error lo que es un dato neutro ("sin tier gratuito" no es un fallo del servicio). "Recent
  changes" incluye fechas futuras (2026-12-18, cierres de 2027) sin marcarlas como programadas.
  Footer: "Dataset: services.json (MIT)" es jerga para quien no viene de GitHub.
- Arreglo: pasada de estilo única — capitalización, un solo sistema de iconos o ninguno, ✅ solo,
  "Upcoming" para cambios futuros, footer en lenguaje llano con el enlace técnico después.

---

## 24 · i18n / idioma

### 24.1 [ALTA] Medio localizado: se busca en español, se lee en inglés
- Evidencia: el sitio declara `lang="en"` en las 635 páginas generadas, sin `hreflang` ni versión ES.
  Pero el placeholder invita a buscar "crear fotos" y `app.js` trae un diccionario de sinónimos ES→EN
  serio (~70 entradas: foto, musica, codigo, sin tarjeta, gratis…) con normalización de acentos. Es decir:
  el usuario hispanohablante es bienvenido a buscar y abandonado al leer — resultados, badges, filtros y
  donación, todo en inglés. Es la peor combinación: promete idioma y no lo entrega, justo para la audiencia
  natural del autor.
- Arreglo (elegir una): (a) UI en español completa — traducir el chrome (~40 cadenas), badges y mapa de
  categorías, dejando taglines/límites en inglés marcados como dato de origen; o (b) si el público es EN,
  quitar los ejemplos ES del placeholder y dejar los sinónimos como red de seguridad silenciosa. La (a)
  con selector EN/ES y `hreflang` es lo que convierte el diccionario ya construido en ventaja.

### 24.2 [ALTA] El dataset no está estructurado para traducirse
- Evidencia: `expires` es texto libre (decenas de variantes: "never", "trial 7 days", "One-time
  allowance; does not replenish monthly", frases de 127 caracteres); el filtro "Never expires" depende de
  una regex sobre ese texto (`/never|no expir|permanent/i`). `category`, `quality_tier`, `specialty` son
  slugs sin mapa de etiquetas. Traducir hoy exigiría traducir datos, no interfaz.
- Arreglo: estructurar `expires:{type:"never"|"trial"|"credits", days:n}` y generar el texto por idioma
  desde plantillas; mapa de etiquetas por enum (el mismo de 25.2 sirve para EN y ES).

### 24.3 [MEDIA] Fechas, números y moneda sin localizar
- Evidencia: fechas ISO crudas en tarjeta, meta y cambios ("2026-12-17"); conteos sin
  `Intl.NumberFormat`; precios dentro del texto libre en formato US ("$0.10 input / $0.50 output").
  Para un lector ES, "2026-12-17" se lee pero no es su formato, y el punto decimal en precios es
  directamente ambiguo.
- Arreglo: `Intl.DateTimeFormat`/`NumberFormat` con el idioma de la UI; en datos, precios como número +
  moneda cuando sea viable.

### 24.4 [BAJA] Detalles que delatan la falta de capa i18n
- Sin `dir` ni previsión RTL (los flex con gap lo soportarían casi gratis si se decide). Los controles
  en pill con texto fijo ("No card required") crecerán ~20-30% en español: el flex-wrap lo absorbe, pero
  la tabla de 8 columnas con cabeceras largas no. El placeholder bilingüe sin `<span lang="es">` hace que
  un lector de pantalla pronuncie "crear fotos" con fonética inglesa. El emoji 🆓 contiene la palabra
  inglesa FREE. Título, meta y OG solo en inglés: compartir el enlace en un grupo hispano muestra tarjeta EN.
- Arreglo: al hacer 24.1, incluir meta/OG por idioma y revisar anchos con textos ES reales, no con lorem.

### Lo que está bien
La normalización de acentos (`normalize("NFD")` + quitar diacríticos) hace que "música", "código" y
"diseño" funcionen; las frases "sin tarjeta" y "gratis" tienen manejo especial correcto; `lang="en"` está
declarado (correcto para lo que hoy se sirve) en todas las páginas.

---

## Prioridad de arreglo (orden sugerido, todo es CSS/copy, sin tocar datos salvo 24.2)

1. **Renombrar `.tag→.tagline` y dar estilo a `.verified`** (9.1 + 11.1 + 11.2): una edición arregla
   jerarquía, ritmo y alineación de las 627 tarjetas.
2. **Mapa de etiquetas humanas** para categoría/calidad/expiración y badges ≤3 palabras (25.2, prepara 24.2).
3. **Reescribir la promesa de verificación** a lo que el bot realmente hace (25.1).
4. **Escala cerrada**: fuera 13/15px y 6/10/14/18/20px; tokens `--fs-*`/`--sp-*` en `:root` (9.3, 11.3).
5. **Reset de márgenes + ritmo de secciones único** y resucitar/borrar el CSS muerto (11.4, 11.5, 9.7).
6. **Decidir idioma** (24.1): ES completo con selector o EN sin guiños; el diccionario de sinónimos ya
   pagó la mitad del coste de la opción ES.
7. Estados con salida (25.5) y pasada de glosario único (25.4).
