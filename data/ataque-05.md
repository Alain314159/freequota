# Ataque 05 — 7 móvil layout · 8 dark mode · 10 color/contraste · 35 animaciones/motion

Sitio: https://free-tier-radar-9n5.pages.dev/ · Evidencia: `site/styles.css` (una sola hoja, ~35 reglas), `site/index.html`, `site/app.js`, `site/changes/index.html`, `site/best/free-llm-apis/index.html`, `site/services/groq/index.html`. Solo informe, sin tocar código. Contrastes calculados con la fórmula WCAG 2.x (luminancia relativa sRGB) desde los valores HSL de las variables; umbrales AA: texto normal ≥4.5:1, texto grande ≥3:1, componentes/bordes de control ≥3:1 (1.4.11). Alturas móviles estimadas sumando los px del CSS (no medidas en dispositivo).

Veredicto en una línea: la base es sana (tokens, `prefers-color-scheme`, controles de 44px, buscador 18px), pero el dark mode está a medias —los colores de acento y semánticos no se re-ajustaron y los enlaces sin clase quedan azul-sobre-negro— y en móvil la tabla comparativa y el sticky del buscador están rotos de facto.

---

## 7 · Móvil layout

### 7.1 [ALTA] La tabla comparativa (8 columnas) no tiene salida en móvil
- Evidencia: `#tablewrap` no tiene ningún estilo; `table{width:100%;border-collapse:collapse;overflow:hidden}` — el `overflow:hidden` está en la tabla, no en un contenedor con scroll. No hay `overflow-x:auto`, ni `min-width`, ni `word-break/overflow-wrap` en `th,td{padding:10px 12px}`. Columnas: Service/Topic/Free tier/Access/Card?/Paid from/Free models/Benchmark, con textos largos (límites, modelos, benchmark) generados en `app.js`.
- Efecto a 360px: o las columnas se aplastan a ~45px con palabras partidas por la mitad de línea en línea, o el min-content (nombres de modelo, cifras) empuja la tabla fuera del viewport y aparece scroll horizontal de página / contenido recortado. Es el modo «Compare as table», justo el que un usuario móvil usaría para comparar.
- Fix: envolver en contenedor `overflow-x:auto;-webkit-overflow-scrolling:touch` con `table{min-width:720px}`, o en ≤640px convertir cada fila en tarjeta apilada (o esconder Topic/Benchmark). Añadir sombra/fade en el borde para insinuar scroll.

### 7.2 [ALTA] El buscador sticky deja de pegar en cuanto pasa el header
- Evidencia: `#q{position:sticky;top:12px;z-index:10}` pero `#q` vive dentro de `.controls` (flex, dentro de `<header>`). Un sticky solo se mueve dentro de su bloque contenedor: al hacer scroll más allá del alto de `.controls`/header, el input se va con la página. En móvil `.controls` es alto (buscador + 2 toggles + 2 selects + botón, envueltos en 3–4 filas), así que pega unos pocos cientos de px y desaparece — justo cuando el usuario está entre 389 tarjetas y quiere refinar.
- Fix: sacar `#q` de `.controls` a un contenedor propio hijo de `body`/`.wrap` de altura completa, o hacer sticky toda una barra compacta (buscador + botón filtros) con fondo `--bg`/blur. La clase `.searchbar` (sticky, ya definida) está muerta: no se usa en el HTML.

### 7.3 [MEDIA] Nada de contenido en el primer viewport móvil
- Evidencia: un solo breakpoint en todo el CSS: `@media(max-width:640px){h1{font-size:36px}.grid{grid-template-columns:1fr}}`. El header no se compacta: `header{padding:48px 0 24px}`, `.sub` 18px (~5 líneas a 360px), `#meta`, y `.controls` completo antes de `main`.
- Estimación a 360×640: 48 + h1 ~38 + sub ~135 + meta ~36 + controles ~215 (59 buscador + 3 filas de 44 + gaps) ≈ 520–580px antes de «Services (389)»; la primera tarjeta queda bajo el pliegue. El usuario móvil aterriza en un formulario, no en resultados.
- Fix: en ≤640px `header{padding:24px 0 12px}`, sub a 16px/2–3 líneas o recortada, controles secundarios (selects/toggles) tras un botón «Filtros» o en fila con scroll horizontal; objetivo: primera tarjeta visible sin scroll.

### 7.4 [MEDIA] Targets táctiles: bien los controles, mal todo lo demás
- Bien: `.controls select,.chip,.toggle{min-height:44px;padding:10px 14px}` y `#q` (18px, padding 16px) cumplen 44px y evitan el auto-zoom de iOS (≥16px).
- Mal: (a) los `<select>` son 14px → iOS Safari hace zoom al enfocarlos; (b) el botón Copy lleva `class="chip"` pero está fuera de `.controls`, así que `.controls .chip` no le aplica y queda botón UA por defecto (~21px alto, sin estilo); (c) `a.btn` («⭐ Star on GitHub») es inline: `min-height:44px` no aplica a cajas inline y el padding vertical se solapa con las líneas vecinas — target real ≈ alto de línea; (d) enlaces de tarjeta (título 20px ≈24–30px, «official source» 16px), footer 13px y «← Free Tier Radar» quedan bajo 44px (algunos rozan el mínimo AA 2.5.8 de 24px); (e) el checkbox visual dentro del toggle es ~13–16px aunque la etiqueta entera sea tocable (correcto funcionalmente, se ve diminuto).
- Fix: `select{font-size:16px}` en móvil; `.btn{display:inline-flex;min-height:44px;align-items:center}`; dar a Copy la clase `.btn` o sacar `.chip` de `.controls`; `padding-block` en enlaces de tarjeta/footer o `min-height` con inline-flex; checkbox `width/height:20px;accent-color:var(--p500)`.

### 7.5 [MEDIA] Clases generadas sin CSS inflan cada tarjeta en móvil
- Evidencia: `app.js` genera `.tagline` y `.verified`, pero el CSS define `.tag` y `.meta` (`.tagline`/`.verified` no existen). Resultado: tagline y línea «Verified … official source» se renderizan a 16px `--g900` en vez de 14/12px atenuados. En una columna móvil eso añade ~2 líneas «fuertes» por tarjeta ×389 y aplana la jerarquía. Igual de muertas: `.searchbar`, `.filters`, `.stats`, `.support` (la sección es `id="support"` sin clase → sin fondo `--p100` ni padding), `button.copy`, `h1 .accent`.
- Fix: renombrar en JS o CSS (`.tagline`/`.verified` con los valores de `.tag`/`.meta`), aplicar `class="support"`, y borrar el CSS muerto para que nadie crea que esas piezas están estiladas.

### 7.6 [BAJA] Huecos de breakpoint y robustez
- Entre 641–687px la rejilla `minmax(320px,1fr)` da 1 columna gigante (2 columnas necesitan ≥656px+padding); tablet 768px: h1 48px y header 48px sin compactar; landscape móvil sin tratar. Sin `clamp()` fluido en ningún tamaño.
- Sin `overflow-wrap:anywhere` en `.card`: tokens largos sin espacios (nombres de modelo con `/`, URLs, cifras) pueden desbordar la tarjeta; solo `code` tiene `word-break:break-all`.
- Sin `env(safe-area-inset-*)`, `viewport-fit=cover` ni `theme-color`: en notch la barra del navegador no tiñe con `--bg`.
- Fix: breakpoint intermedio (≤900px: header compacto, h1 `clamp(32px,6vw,48px)`), `overflow-wrap:anywhere` en `.limit/.notes`, meta theme-color claro/oscuro.

Lo que está bien en móvil: viewport correcto, rejilla 1 columna ≤640px, `box-sizing:border-box`, controles que envuelven sin desbordar, buscador 18px, badges que envuelven, dirección USDT con `break-all`.

---

## 8 · Dark mode

### 8.1 [ALTA] Enlaces sin clase: azul por defecto sobre fondo casi negro (1.8–2.0:1)
- Evidencia: no hay regla `a{color:…}` global. Solo están estilados `.card h3 a`, `.meta a` y `.btn`. Quedan con color UA (`#0000ee`, visitado `#551a8b`): «official source» de cada tarjeta (`.verified`, sin CSS), enlaces de `/changes/`, `/best/…`, `/services/…` (incl. «official page»/«Visit …»), «← Free Tier Radar» y los del footer. En oscuro eso es 1.99:1 sobre `--bg` y 1.82:1 sobre `--card`; visitado 1.70:1. Prácticamente ilegibles, y es el enlace de verificación —la promesa del sitio— en las 389 tarjetas.
- Fix: `a{color:var(--p700)}` global con token oscuro aclarado (ver 10.2) y `a:visited` propio; o clase `.verified a`.

### 8.2 [ALTA] Los tokens de acento/semánticos no se re-ajustaron para oscuro
- Evidencia: el bloque dark redefine grises, `--bg`, `--card`, `--p100` y los fondos `*bg`, pero NO `--p500`, `--p700`, `--good`, `--warn`, `--bad`. Esos valores se eligieron para fondo claro y en oscuro caen: `--p700` sobre card 1.79:1 (hover de título y `.meta a`), `--p500` sobre bg 3.06:1 (borde del buscador, acento), badges good 3.26 / warn 3.75 / bad 2.92 (texto 12px, necesita 4.5). Detalle y tabla completa en §10.
- Fix: redefinir en dark `--p500:hsl(258,85%,72%)` (5.91:1 sobre bg), `--p700:hsl(258,90%,78%)` (6.98:1 sobre card), `--good:hsl(152,60%,62%)` (7.17), `--warn:hsl(36,95%,62%)` (7.20), `--bad:hsl(4,85%,72%)` (5.93). Ojo: si `--p500` aclara, el texto blanco de chips activos/botones sobre él cae — separar token `--p-solid` (fondo con texto blanco, se queda en 56% o baja a 50%: blanco 7.73:1) de `--p-text` (texto/borde sobre fondo).

### 8.3 [MEDIA] Sin `color-scheme`, sin toggle, sin theme-color
- Evidencia: solo `@media(prefers-color-scheme:dark)`. No hay `color-scheme: light dark` en `:root`, ni `<meta name="theme-color">`, ni interruptor manual/persistencia. Consecuencias: scrollbars, desplegables de `<select>`, checkbox y autofill se renderizan en claro dentro de la UI oscura; la chrome del navegador móvil no acompaña; quien tiene el SO en oscuro pero prefiere el sitio en claro (o al revés) no tiene salida.
- Fix: `:root{color-scheme:light dark}`, dos meta theme-color con `media`, y toggle sol/luna con `data-theme` + `localStorage` (script inline en head para no parpadear).

### 8.4 [MEDIA] Separación de superficies casi invisible en oscuro
- Evidencia: `--card` 12% sobre `--bg` 8% con borde `--g100` 16% → borde/card 1.13:1; las sombras `hsla(222,30%,20%,.08/.14)` y la del buscador `hsla(258,60%,40%,.18)` son invisibles sobre casi-negro. Las tarjetas se funden con el fondo; solo el borde del buscador (2.80:1, bajo el 3:1 de componente) marca jerarquía. La sección support, además, no recibe su fondo `--p100` (clase no aplicada, 7.5), así que en oscuro ni siquiera hay bloque de donación diferenciado.
- Fix: en dark subir `--card` a ~14–15% o `--g100` (borde) a ~24%, sombra con negro más opaco o anillo `0 0 0 1px` visible; aplicar `.support`.

Lo que está bien en oscuro: grises bien invertidos (g900/bg 15.37, g700/card 8.72, g500/card 5.65 — mejor que en claro), fondos de badge oscurecidos, sin imágenes que desentonen, sin flash de tema (CSS en head + media query).

---

## 10 · Color/contraste (calculado desde las variables)

Tokens claro → oscuro: `--g900` 222/30/12→24/92 · `--g700` 18/32→14/74 · `--g500` 12/52→12/60 · `--g300` 14/80→16/28 · `--g100` 24/94→20/16 · `--bg` 30/98→30/8 · `--card` #fff→26/12 · `--p500` 258/72/56 (sin cambio) · `--p700` 258/72/42 (sin cambio) · `--p100` 80/95→40/20 · `--good` 152/60/36 (sin cambio) sobre `--goodbg` 93→40/16 · `--warn` 32/90/42 (sin cambio) sobre `--warnbg` 36/95/92→50/16 · `--bad` 4/70/48 (sin cambio) sobre `--badbg` 80/95→45/18.

| Par (uso real) | Claro | Oscuro | AA |
|---|---|---|---|
| g900/bg (cuerpo) | 16.39 | 15.37 | ✔ |
| g900/card | 17.22 | 14.06 | ✔ |
| g700/bg (`.sub`) | 8.21 | 9.53 | ✔ |
| g700/card (tag/notes/controles) | 8.63 | 8.72 | ✔ |
| **g500/bg (#meta, footer, stats)** | **3.83** | 6.17 | ✘ claro |
| **g500/card (.meta)** | **4.03** | 5.65 | ✘ claro |
| p500/bg (acento h1, grande) | 5.83 | **3.06** | ✔ grande, justo en oscuro |
| **p700/card (enlaces .meta a, hover título)** | 9.59 | **1.79** | ✘ oscuro |
| blanco/p500 (chip activo, .btn) | 6.12 | 6.12 | ✔ |
| g700/g100 (badge neutro 12px) | 7.45 | 7.74 | ✔ |
| **good/goodbg (badge 12px)** | **3.49** | **3.26** | ✘ ambos |
| **warn/warnbg (badge 12px)** | **3.11** | **3.75** | ✘ ambos |
| **bad/badbg (badge 12px)** | **4.36** | **2.92** | ✘ ambos (claro roza) |
| g900/p100 (th, support) | 14.44 | 12.43 | ✔ |
| **enlace UA #0000ee/bg** | 8.95 | **1.99** | ✘ oscuro |
| **enlace UA #0000ee/card** | 9.40 | **1.82** | ✘ oscuro |
| visitado #551a8b/bg | 10.48 | **1.70** | ✘ oscuro |
| g300/card (borde controles, no-texto) | **1.66** | **1.73** | ✘ ambos (<3) |
| g100/card (borde tarjeta, no-texto) | 1.16 | 1.13 | decorativo, ok si no es único separador |
| p500/card (borde buscador, no-texto) | 6.12 | **2.80** | ✘ oscuro (<3) |
| warn/bg (borde izquierdo .change) | 3.36 | 5.30 | ✔ |

### 10.1 [MEDIA] En claro fallan el texto atenuado y los badges semánticos
- `--g500` (3.83 sobre bg) se usa en `#meta` —la línea «389 services · last verified…», la prueba de frescura— y en el footer 13px. Los badges good/warn a 12px semibold (3.49/3.11) son justo la información de decisión («Free tier», «No card», «Card required», expiración); semibold 12px no cuenta como texto grande.
- Fix (verificado): claro `--g500:hsl(222,14%,44%)` → 5.16:1; `--good:hsl(152,65%,28%)` → 5.07; `--warn:hsl(32,90%,32%)` → 4.94; `--bad:hsl(4,70%,42%)` → 5.39. Alternativa: subir badges a 12.5–13px y oscurecer solo good/warn.

### 10.2 [ALTA] En oscuro el morado de texto/enlace colapsa (ver 8.1/8.2)
- Fix con valores calculados en 8.2; separar `--p-solid` de `--p-text` para no romper blanco-sobre-morado (6.12 hoy, correcto).

### 10.3 [MEDIA] Bordes de control por debajo de 3:1 en ambos temas
- `--g300` sobre card 1.66/1.73: los selects/toggles/chips inactivos se delimitan casi solo por el texto; con sol en pantalla móvil desaparecen. El borde de tarjeta 1.16/1.13 es decorativo (hay sombra en claro; en oscuro no, ver 8.4).
- Fix: claro `--g300:hsl(222,14%,58%)` → 3.29:1; oscuro `--g300:hsl(222,16%,45%)` → 3.23:1. O fondo `--g100` en controles inactivos + borde actual.

### 10.4 [BAJA] Color como único canal y foco
- Bien: los badges llevan texto («No card»/«Card required»), no solo color; ✅/❌ en tabla refuerzan. Mal: `#q{outline:none}` y `.searchbar input{outline:0}` sin `:focus-visible` sustituto — el borde morado ya existe en reposo, así que al enfocar no cambia nada visible (el cursor es la única señal); ningún control tiene estilo de foco propio. Placeholder del buscador con color UA sobre card, sin token.
- Fix: `#q:focus-visible{box-shadow:0 0 0 4px var(--p100),…}` o borde `--p700`; `:focus-visible` global con outline 2px `--p500` offset 2px; `::placeholder{color:var(--g500)}` (con el g500 corregido).

Paleta en sí: coherente y sobria (gris azulado 222 + morado 258 + semáforo), sin colores fuera de sistema salvo emojis y enlaces UA. El problema no es el gusto, es que la mitad de tokens no tiene variante oscura y tres pares claros quedaron bajo AA.

---

## 35 · Animaciones/motion

Inventario completo: **una** transición en todo el sitio — `.card:hover{transform:translateY(-2px);box-shadow:…;transition:.15s}`. Sin `@keyframes`, sin `scroll-behavior`, sin animación de entrada, sin skeleton. `app.js` re-renderiza con `innerHTML` completo en cada tecla.

### 35.1 [MEDIA] La única transición está declarada dentro de `:hover` (entra animada, sale de golpe)
- Evidencia: `transition:.15s` vive en `.card:hover`, no en `.card`. Al entrar el ratón anima 150ms; al salir, sin transición definida en el estado base, la tarjeta salta de vuelta instantáneamente. Además `.15s` sin propiedad = `transition-property:all`.
- Fix: `.card{transition:transform .15s ease,box-shadow .15s ease}` y en hover solo los valores destino.

### 35.2 [MEDIA] Hover que promete clic donde no lo hay + sticky-hover táctil
- La tarjeta entera se eleva, pero solo el título es enlace: affordance falsa (el usuario toca la tarjeta y no pasa nada). En táctil, el `:hover` queda pegado tras el toque hasta tocar otra cosa — tarjeta «levantada» fantasma en móvil. Y animar `box-shadow` grande en 389 tarjetas es repaint caro en gama baja.
- Fix: hacer toda la tarjeta clicable (stretched-link en el título) o quitar el lift y dejar solo cambio de borde/sombra en el título; envolver hover en `@media(hover:hover) and (pointer:fine)`; añadir `:active{transform:translateY(0) scale(.995)}` como feedback táctil.

### 35.3 [MEDIA] Sin `prefers-reduced-motion`
- El lift de 2px es leve, pero no hay media query que lo desactive; si mañana se añade el radar animado o scroll suave, nacerá sin red de seguridad.
- Fix: `@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;scroll-behavior:auto!important}}` como base desde ya.

### 35.4 [MEDIA] Cambios de estado sin transición ni feedback (todo «pop»)
- Teclear en el buscador: re-render total por tecla, tarjetas aparecen/desaparecen de golpe, la altura de página salta y si estabas scrolleado el contenido se mueve bajo el dedo; sin debounce ni fade/stagger (con 389 nodos, un stagger sería peor: mejor fade del contenedor o nada pero con altura estable). Toggle tarjetas↔tabla: intercambio instantáneo con salto de scroll. Chips/toggles: activo/inactivo instantáneo, sin `:active`. Botón Copy: el texto pasa a «Copied» y nunca revierte, sin `aria-live` ni micro-animación — a los 10s ya no sabes si copiaste. Carga: «Loading dataset…» y rejilla vacía → 389 tarjetas de golpe (CLS), y la sección de cambios se des-oculta tras el fetch empujando el contenido.
- Fix: transición de color/fondo 120ms en chips/botones; Copy revierte a los 2s + `aria-live="polite"`; skeleton de 6 tarjetas o `min-height` en la rejilla durante la carga; al filtrar, mantener scroll anclado al título de resultados; opcional fade-in de 150ms del grid solo en el primer render (respetando reduced-motion).

### 35.5 [BAJA] Oportunidad desaprovechada (marca «Radar» sin radar)
- El nombre y el 📡 piden un gesto: barrido radar sutil en el header, pulso en «re-checked daily», conteo animado de servicios. Hoy el sitio es estático al 100% y se siente como una tabla, no como un instrumento vivo — que es su diferenciador frente a listas estáticas.
- Fix (con freno): un solo gesto, barato y desactivable: punto pulsante junto a «last verified» o anillo radar CSS de 24px en el h1, `animation` solo transform/opacity, pausado con reduced-motion y fuera de pantalla. Nada de animar tarjetas en cascada.

Lo que está bien: nada se mueve solo, nada parpadea, 150ms es la duración correcta, y la ausencia de motion hace el sitio rápido y seguro para vestibular — el problema es de pulido y feedback, no de exceso.

---

## Prioridad de arreglo (cruce de frentes)

1. **Enlaces y tokens oscuros** (8.1/8.2/10.2): `a{color}` global + `--p700/--good/--warn/--bad` oscuros. Es ilegibilidad real hoy.
2. **Tabla móvil + sticky buscador** (7.1/7.2): las dos funciones principales rotas en el dispositivo principal.
3. **Contraste claro** (10.1/10.3): `--g500`, badges good/warn, borde `--g300`.
4. **Clases muertas** (7.5): `.tagline/.verified/.support`/Copy — un renombre arregla jerarquía móvil, bloque donación y target táctil a la vez.
5. **Header móvil compacto + targets** (7.3/7.4) y **`color-scheme`/toggle** (8.3).
6. **Motion** (35.1–35.4): transición en base, `@media(hover:hover)`, reduced-motion, feedback Copy/chips.
