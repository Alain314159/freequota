# Ataque 01 — Hero (1), jerarquía visual (12), branding/logo (26), favicon/iconos (27)

Agente: ataque-01 (7c58609f) · Solo informe, sin cambios de código.
Fuentes: sitio en vivo https://free-tier-radar-9n5.pages.dev/ (fetch de texto: H1, subtítulo y
«Loading dataset…» visibles sin JS), `site/index.html` (73 líneas), `site/styles.css` (44),
`site/app.js` (153) y muestreo de subpáginas generadas (`site/best/`, `site/services/`,
`site/changes/`). Skills aplicadas: refactoring-ui y anthropic-frontend-design.
Verificación en vivo (curl): el HTML y CSS servidos son idénticos a los del repo
(SAME_HTML / SAME_CSS), así que todo lo citado es lo que ve el visitante.
Limitación honesta: sin navegador en vivo en este agente; las alturas de hero son estimaciones
desde el CSS, no capturas medidas. Los contrastes sí están calculados desde los tokens HSL.

Severidad: P1 = rompe la primera impresión o la comprensión; P2 = degrada claridad/confianza;
P3 = pulido.

---

## 1. Hero / primera impresión 5s

### P1-1. El H1 es el nombre, no la promesa
- Evidencia: `index.html:23` `<h1>📡 Free Tier Radar</h1>` a 48px (`styles.css:6`), y la propuesta
  de valor relegada a un subtítulo de ~32 palabras (`index.html:24`) que mete tres promesas en dos
  frases (límites reales + tarjeta + expiración + verificación diaria).
- En 5 segundos el ojo lee un nombre genérico y un párrafo; el diferenciador («verified…
  re-checked automatically every day») está al final de la segunda frase, en gris `--g700`.
- Fix: H1 = resultado («Every AI free tier, checked daily — real limits, no surprise card») y
  el nombre baja a lockup de marca pequeño arriba. Subtítulo de una línea. Es el cambio de mayor
  impacto del frente.

### P1-2. La prueba numérica llega tarde, pequeña y gris — o no llega
- Evidencia: `index.html:25` «Loading dataset…»; el conteo real (627 servicios, 463 con free tier
  según `site/data/services.json`) solo aparece tras el `fetch` de `app.js:125-130`, en `.meta`:
  12px, `--g500` (`styles.css:26`), contraste calculado 3.83:1 sobre `--bg` (falla 4.5:1 para
  texto normal). Sin JS o con red lenta, el hero dice literalmente «Loading dataset…» (confirmado
  en el fetch en vivo).
- Agravante: existe `.stats` con números grandes (`styles.css:9-10`) sin usar en el HTML — el
  diseño de stats se escribió y nunca se conectó.
- Fix: stats estáticas en el HTML generado (627 / 463 sin tarjeta… / verificado hoy) con `.stats`;
  el JS solo las refresca. Nunca mostrar «Loading» como primera impresión.

### P1-3. Cinco controles compiten antes de ver un solo resultado
- Evidencia: `index.html:26-42` — buscador + 2 toggles + 2 selects + botón de tabla, todos como
  píldoras del mismo tamaño/peso (`styles.css:41`, min-height 44px). El buscador es lo único
  primario (borde púrpura, `styles.css:43`) pero los filtros se presentan con igual jerarquía
  antes de que el usuario sepa qué hay dentro.
- Fix: buscador solo en el hero + 3-4 chips de ejemplo clicables («crear fotos», «LLM API»,
  «no card»); filtros secundarios debajo, más pequeños o tras «Filters». «Compare as table» es un
  cambio de modo, no un filtro: separarlo visualmente junto al título de resultados.

### P2-4. El buscador «sticky» no puede pegarse
- Evidencia: `#q{position:sticky;top:12px}` (`styles.css:43`) pero su contenedor es `.controls`
  dentro de `<header>` (`index.html:22-43`); un sticky solo se mueve dentro de su bloque
  contenedor, así que al bajar a los resultados el buscador se va con el header. La intención
  (buscar mientras se hace scroll por 627 tarjetas) no se cumple.
- Fix: sacar el buscador del header a un contenedor que abarque `<main>`, o quitar el sticky y
  no fingirlo. Ojo: `.searchbar` sticky (`styles.css:11`) también está muerta.

### P2-5. Placeholder bilingüe que se corta y confunde al primer vistazo
- Evidencia: `index.html:27` «Search anything: crear fotos, make music, code for free, DeepSeek…»
  a 18px; en móvil (~360px) se trunca a mitad de ejemplo. Mezclar ES/EN sin contexto lee como
  error para el visitante EN, aunque la búsqueda bilingüe sea una ventaja real (`app.js:19-44`).
- Fix: placeholder corto («Search 627 free tiers…») y los ejemplos como chips visibles debajo,
  donde además son clicables y demuestran la búsqueda en español en vez de insinuarla.

### P2-6. «Recent changes» puede secuestrar la primera pantalla
- Evidencia: `index.html:46-49` la sección de cambios va antes que Services y se desoculta al
  cargar (`app.js:143-150`) con hasta 10 ítems; empuja los resultados hacia abajo justo cuando el
  usuario llega a buscar. Además provoca salto de layout (CLS) tras la carga.
- Fix: moverla después de la primera tanda de resultados o compactarla a una línea («3 tiers
  changed this week →») enlazando a `/changes/`.

### P2-7. Hero centrado genérico, sin ninguna señal visual del producto
- Evidencia: `header{text-align:center}` (`styles.css:5`), fondo plano `--bg`, sin logos de
  servicios, sin captura, sin motivo radar, sin categorías. Estimación desde CSS: ~430-480px de
  hero en escritorio y >650px en móvil (subtítulo de 5-6 líneas + controles en 3 filas) antes de
  la primera tarjeta. Nada que recordar ni que demuestre escala.
- Fix (anthropic-frontend-design: abrir con lo más característico del mundo del producto): una
  franja de logos/nombres conocidos (Gemini, Groq, OpenRouter…) o mini-tarjetas reales de ejemplo
  bajo el buscador; el motivo radar como gráfico, no como emoji.

---

## 12. Jerarquía visual

### P1-8. Dentro de la tarjeta, la jerarquía está invertida por clases huérfanas
- Evidencia: `app.js:110-122` emite `.tagline` y `.verified`, que **no existen** en
  `styles.css` (existe `.tag`, línea 21, sin usar). Resultado: tagline y «Verified … official
  source» heredan 16px del body, mientras `.limit` —el dato que importa— es 15px sin negrita
  (`styles.css:25`) y `.notes` 13px. Lo terciario (fecha de verificación) se lee más grande que
  el límite gratuito.
- Fix: definir `.tagline` (14px, `--g700`), `.verified` (12px, `--g500`, con contraste ≥4.5) y
  subir `.limit` a 16px/600. Refactoring UI: énfasis con peso y color, no solo tamaño.

### P2-9. Hasta 8 badges del mismo peso, y después del texto que resumen
- Evidencia: `app.js:6-17` genera categoría + acceso + generalist/specialist + quality + free
  tier + tarjeta + expiración + precio, todos `.badge` 12px/600 (`styles.css:23`), y en el DOM
  van tras las notas (`app.js:119`). La información de escaneo rápido (¿gratis? ¿tarjeta?
  ¿expira?) llega tarde y diluida entre metadatos (Specialist, API + app).
- Fix: máximo 4 badges visibles (free tier, tarjeta, expiración, calidad), justo bajo el título;
  categoría/acceso como texto secundario. Y ojo al contraste calculado: `.badge.good` 3.49:1 y
  `.badge.warn` 3.11:1 a 12px — no llegan a 4.5:1 (en oscuro: 3.26 / 3.75 / bad 2.92).

### P2-10. Todos los H2 pesan igual; el conteo de resultados no manda
- Evidencia: `h2{font-size:30px}` (`styles.css:31`) para «Recent changes», «Services (627)» y
  «Support the radar» por igual. La sección principal de la página no se distingue de la de
  donación. En subpáginas el H1 hereda los 48px del hero (`styles.css:6`), así que «10Web free
  tier» grita igual que la marca en la home.
- Fix: escala por rol — resultados 24-30px con conteo en color secundario, cambios/soporte
  18-20px; H1 de subpágina 30-36px. (Visual ≠ semántico: el h1 puede seguir siendo h1.)

### P2-11. La sección de soporte pierde su propio diseño por id ≠ clase
- Evidencia: `index.html:59` `<section id="support">` pero el CSS define `.support`
  (`styles.css:33`, fondo `--p100`, centrado) — nunca se aplica. Dentro, el botón Copy usa
  `.chip` (`index.html:63`), que solo está definida dentro de `.controls` (`styles.css:41-42`):
  fuera es un botón nativo diminuto junto a la dirección USDT en `<code>` que parte en varias
  líneas y domina la sección. El enlace `.btn` (`styles.css:44`) es un `<a>` inline con padding,
  sin `display:inline-block` ni quitar subrayado.
- Fix: `class="support"`, reutilizar `button.copy` (ya definido, `styles.css:35`, sin usar),
  `.btn{display:inline-block;text-decoration:none}`.

### P2-12. Subpáginas: header centrado y subtítulo desplazado
- Evidencia: las generadas (`site/services/10web/index.html`, `site/best/*/index.html`,
  `site/changes/index.html`) usan `<header style="padding:24px 0">` pero heredan
  `text-align:center` global, así que «← Free Tier Radar» queda centrado; y `.sub`
  (`styles.css:8`, `max-width:640px;margin:0 auto`) centra el bloque en una página alineada a la
  izquierda, dejando el subtítulo indentado respecto al H1 y la tabla.
- Fix: clase de header de subpágina alineada a la izquierda; `.sub` solo centrada dentro del
  hero de la home (`.hero .sub`).

### P3-13. CSS muerto que delata un rediseño a medias
- Evidencia: definidas y sin uso en home+app.js: `.stats`, `.searchbar`, `.filters`, `#count`,
  `.support`, `button.copy`, `.tag`, `h1 .accent` (`styles.css:7,9-16,21,33,35`). Y
  `.controls .toggle.active` (`styles.css:42`) nunca se activa: `app.js:132-133` no añade la
  clase al marcar el checkbox, así que el toggle activo solo se distingue por el checkbox nativo.
- Fix: o conectar el rediseño (stats + searchbar son justo lo que el hero necesita) o borrar;
  añadir el estado `.active` en JS o estilar `:has(:checked)`.

### P3-14. Enlaces en oscuro casi invisibles (toca jerarquía)
- Evidencia: `--p700` no se redefine en oscuro (`styles.css:2` solo cambia `--p100`); calculado
  `--p700` sobre `--card` oscuro = 1.79:1. Afecta a `.meta a` y al hover de títulos de tarjeta.
- Fix: token de enlace propio para oscuro (p. ej. `hsl(258,80%,78%)`).

---

## 26. Branding / logo

### P1-15. La marca es un emoji + texto del sistema; no hay logo
- Evidencia: `index.html:23` «📡» + `system-ui` (`styles.css:3`). Sin wordmark, sin símbolo
  propio, sin tipografía de marca. El emoji se renderiza distinto en cada SO (Apple/Google/
  Windows) y a tamaño de H1 se ve como clip-art, no como identidad. `h1 .accent` (`styles.css:7`)
  sugiere que se pensó colorear una palabra y se abandonó.
- Fix: símbolo SVG propio y simple — un barrido radar (arco + punto) es dibujable en 3 trazos y
  funciona a 16px y a 64px — + wordmark con peso 700 y tracking ajustado. Una sola pieza
  memorable; el resto, silencio (anthropic-frontend-design).

### P2-16. El color de marca no cuenta «radar» ni se usa como marca
- Evidencia: primario púrpura `--p500:hsl(258,72%,56%)` (`styles.css:1`) usado solo en borde del
  buscador, botones y badges activos; el H1 es gris casi negro y el emoji trae su propio color.
  Nada conecta púrpura ↔ radar ↔ verificación. En oscuro el púrpura ni se adapta (ver P3-14).
- Fix: decidir: o el púrpura es la marca (H1/acento/logo en púrpura, favicon púrpura) o se pasa
  a un verde radar sobrio. Lo que no funciona es marca gris + acento decorativo.

### P2-17. La marca desaparece fuera de la home
- Evidencia: subpáginas generadas muestran solo «← Free Tier Radar» en texto plano, sin emoji ni
  símbolo; el footer de la home (`index.html:68-70`) ni siquiera nombra la marca; el JSON-LD
  (`index.html:15-17`) no declara `logo`. Quien aterriza desde Google en `/services/groq/` (la
  mayoría del tráfico SEO esperable) no ve identidad alguna.
- Fix: lockup (símbolo + nombre) en el header de la plantilla generadora, marca en footer,
  `logo` en JSON-LD.

### P2-18. Sin imagen social: compartir la home da una tarjeta vacía
- Evidencia: `index.html:9-13` declara `og:title/description/type/url` y
  `twitter:card=summary_large_image`, pero no hay `og:image` ni `twitter:image` en ninguna
  página, ni archivo de imagen en `site/`. La tarjeta grande prometida saldrá sin imagen en
  X/WhatsApp/Telegram — justo los canales de difusión.
- Fix: `og.png` 1200×630 con símbolo + promesa + conteo, referenciada en home y plantilla.

### P3-19. Nombre y dominio no ayudan a recordar
- Evidencia: «Free Tier Radar» es descriptivo pero genérico (hay otros «free tier» trackers), y
  el dominio `free-tier-radar-9n5.pages.dev` con sufijo aleatorio lee a proyecto sin terminar en
  cada enlace compartido.
- Fix: a corto plazo, que el lockup y la og:image carguen la identidad; dominio propio cuando
  haya tracción (decisión de Alain, no de diseño).

---

## 27. Favicon / iconos

### P1-20. Solo 1 de 635 páginas tiene favicon
- Evidencia: el `<link rel="icon">` existe únicamente en `site/index.html:14`. Las 634
  subpáginas generadas (services/best/changes) no lo declaran y no hay `favicon.ico` en `site/`,
  así que el navegador pide el icono por defecto y la pestaña muestra el globo genérico — en las
  páginas que más se comparten y se dejan abiertas.
- Agravante verificado en vivo: `/favicon.ico`, `/favicon.svg`, `/apple-touch-icon.png`,
  `/manifest.webmanifest`, `/og.png` y `/og-image.png` devuelven **200 text/html (4124 bytes,
  la home)** — fallback SPA de Cloudflare Pages. No es un 404 limpio: cualquier herramienta que
  pida el icono o la og:image recibe HTML y lo descarta como inválido.
- Fix: añadir el link a la plantilla generadora (un cambio, 635 páginas) y dejar un
  `favicon.ico`/`favicon.svg` físico en la raíz como red de seguridad.

### P2-21. El favicon es un emoji en data-URI: ilegible a 16px y variable por SO
- Evidencia: `index.html:14` SVG con `<text>📡</text>`, sin `sizes` ni `type`. A 16×16 el plato
  parabólico con ondas se convierte en mancha; en Windows/Chrome sin fuente de emoji en color
  puede salir monocromo o vacío; sin fondo, sobre pestañas oscuras/claras el contraste varía.
- Fix: favicon SVG vectorial del símbolo radar (P1-15) sobre fondo redondeado del color de
  marca, + PNG 32/16 de respaldo. Que se reconozca como silueta, no como ilustración.

### P2-22. Faltan los iconos de plataforma: apple-touch, manifest, theme-color
- Evidencia: sin `apple-touch-icon`, sin `manifest.webmanifest`, sin `<meta name="theme-color">`
  en ninguna página (búsqueda en `site/`). Guardar en pantalla de inicio (iOS/Android) da captura
  de la página o icono genérico, y la barra del navegador móvil no toma el color de marca.
- Fix: `apple-touch-icon.png` 180×180, manifest mínimo con iconos 192/512 (uno maskable),
  `theme-color` para claro y oscuro vía `media`.

### P2-23. Iconografía interna = emojis sueltos, sin sistema
- Evidencia: tarjetas con 🆓 💳 📊 🌍 (`app.js:115-118`), tabla con ✅/❌ (`app.js:101`), soporte
  con ⚠️ y ⭐ (`index.html:64-65`), marca con 📡. Cada emoji trae estilo, color y tamaño óptico
  de su SO; compiten con los badges de color y rompen la paleta gris+púrpura. El buscador, en
  cambio, no tiene icono de lupa, y los enlaces externos no se marcan.
- Fix: o iconos SVG de un solo trazo (16-20px, `currentColor`, suavizados frente al texto —
  refactoring-ui) o ninguno y que hablen las etiquetas («Models:», «Paid:» ya se entienden sin
  emoji). Lo primero que necesita icono es el buscador.

### P3-24. Controles nativos sin vestir dentro de píldoras de marca
- Evidencia: checkbox y select nativos dentro de `.toggle`/`.controls select`
  (`index.html:28-40`, `styles.css:41`): la flecha del select y el checkbox del SO desentonan con
  el radio 999px, y el estado activo del toggle no se pinta (P3-13).
- Fix: `appearance:none` con chevron SVG propio y check propio, o aceptar el nativo pero pintar
  el fondo de la píldora al estar activo (`:has(:checked)`).

---

## Orden de ataque sugerido (impacto/esfuerzo)

1. Favicon + lockup en plantilla generadora y og:image (P1-20, P2-17, P2-18) — un cambio en el
   generador arregla 635 páginas y todos los compartidos.
2. Hero: H1-promesa + stats estáticas conectando `.stats` + chips de ejemplo (P1-1, P1-2, P1-3).
3. Tarjeta: definir `.tagline`/`.verified`, `.limit` con peso, badges ≤4 arriba (P1-8, P2-9).
4. Símbolo radar SVG propio → logo, favicon, apple-touch, manifest, og (P1-15, P2-21, P2-22).
5. Limpieza: CSS muerto, `.support`, sticky real, contraste de badges/meta/enlace oscuro
   (P3-13, P2-11, P2-4, P3-14).
