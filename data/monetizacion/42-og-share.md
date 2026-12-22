# 42 — OG / social cards / share previews (2026-12-22)

Veredicto: **la mitad textual ya está hecha; falta la mitad visual entera.**
Hoy todo enlace compartido de FreeQuota sale como texto pelado: cero
`og:image` en todo el sitio. Es el arreglo de distribución más barato que
queda (una imagen + una plantilla) y es requisito previo a cualquier
lanzamiento: cada compartido en X/Telegram/WhatsApp/Reddit/Discord es
tráfico gratis, y ese tráfico es lo que luego vale para donaciones,
sponsor y ads. Sin imagen, el mismo compartido compite en desventaja
contra cualquier enlace con tarjeta grande. No afirmo una cifra de CTR:
con 52 pageviews no hay base para medirla; se mide después (abajo).

Alcance: solo repo, sin tocar código, sin gastar, sin publicar nada.
No verificado en vivo contra freequota.pages.dev.

## Estado verificado en el repo (2026-12-22)

Medido sobre las 687 páginas HTML de `site/`:

- `og:title`/`og:description`/`og:type`/`og:url`: 684/687.
  `og:site_name` y `twitter:title`/`twitter:description`: 682/687.
  Canonical: 684/687. Esto ya se arregló desde `data/ataque-12.md`
  (2026-12-17: «cero og:image en 635 páginas», sin OG en fichas/hubs).
- **`og:image`: 0/687. `twitter:image`: 0/687.** No existe ninguna imagen
  social en `site/`; el único archivo de imagen del sitio es
  `site/badge/free-tier-verified.svg` (462 B), y SVG no lo aceptan como
  preview la mayoría de scrapers (Facebook/X/WhatsApp exigen PNG/JPG).
- `twitter:card=summary` (tarjeta pequeña) en 682 páginas;
  `summary_large_image` solo en la home (`site/index.html`), **sin imagen
  que mostrar**: promete tarjeta grande y entrega vacía, peor que no
  prometerla. Al añadir imagen hay que pasar todo a `summary_large_image`.
- La plantilla única está en `scripts/gen_pages.py:128-135`: un cambio ahí
  cubre fichas (628), hubs (6+6 ES), compare (15), alternatives (21),
  changes, sponsor, about, methodology y ES. La home es HTML a mano y va
  aparte. El workflow diario ya corre `gen_pages.py`
  (`.github/workflows/weekly-check.yml`), así que las tarjetas se
  regeneran solas con el bot.
- Descripciones ya decentes: mediana 132 caracteres, máx. 164; 179/684
  terminan en «…» (truncadas a media frase, p. ej. la ficha de Groq).
  Aceptable; no es el cuello de botella.
- Detalles menores: `og:title` de la home es solo «FreeQuota» (el
  `<title>` vende más: «Verified free tiers for AI APIs & dev services»);
  sin `og:locale` (hay versión ES sin declarar idioma en la tarjeta),
  sin `theme-color`, favicon solo en 2/687 páginas (emoji 📡 en data-URI
  en la home; las fichas compartidas no llevan ni icono);
  `site/data/index.html` dice «627 verified free tiers» (ya son 628) y
  no tiene `og:site_name` ni twitter card; sin OG alguno en
  `site/badge/index.html`, `site/confidence.html` y `site/404.html`
  — la de badge es justo una página de outreach/embed, compartible.
- Compartir hoy: no hay botón de compartir ni intents en ninguna página
  (`navigator.share`, `intent/tweet`, `sharer`: 0 resultados en `site/`).
  Lo único compartible con botón es Mi Stack y Compare
  (`site/app.js:689-710`, «Copy share link»), pero esos enlaces son
  `/?stack=…` y `/?compare=…`: el scraper lee la home, cuyo canonical es
  `/` y cuya tarjeta es la genérica — la preview no dice qué stack ni qué
  comparación se comparte. Con sitio estático no hay OG dinámico por
  query sin Worker; se acepta o se resuelve con páginas `/compare/<a>-vs-<b>/`
  (ya existen 15) como destino compartible.
- `/changes/` — lo más noticioso y compartible («Groq recortó de 1.000 a
  100 req/día») — no tiene anclas ni permalink por cambio: se comparte la
  página entera o nada.

## Por qué es monetización y no cosmética

- **Lanzamiento**: el informe 21 ya lo marca como bloqueo previo
  («Sin og:image… la tarjeta saldrá pobre. Arreglo gratis antes de
  anunciar»). Un post en Reddit/X/dev.to con tarjeta grande y el dato
  («462 free tiers verificados») es el anuncio; sin imagen es un enlace
  más en el feed.
- **Sponsor**: `/sponsor/` compartida hoy es texto que dice «29 USDT for
  30 days» sin marca visual. La misma página con tarjeta de marca es
  parte de la credibilidad que se le vende al sponsor (informes 08-10).
- **Donaciones/ads**: no venden directamente; multiplican el tráfico
  gratis que alimenta todo lo demás. Coste: cero euros y cero cuentas.

## Plan por fases (impacto / esfuerzo)

### P0 — Una imagen de marca para todo (impacto alto / esfuerzo S)

1. `site/og.png` 1200×630 (estándar Facebook/X/Telegram/WhatsApp;
   mantener el contenido clave en el centro: WhatsApp y algunos clientes
   recortan a cuadrado). Texto mínimo y grande: 📡 FreeQuota + «Verified
   free tiers for AI APIs & dev services» + «462 free · 628 tracked ·
   re-checked daily». Sin cifras que caduquen en días si no se regenera
   (ver riesgo abajo); si lleva conteos, que los genere el build.
   PNG < 200 KB (WhatsApp descarta previews pesadas).
2. En la plantilla (`gen_pages.py:128-135`) y en la home: `og:image`
   (URL absoluta), `og:image:width/height/alt`, `twitter:image`,
   `twitter:card=summary_large_image` en todas, `og:locale`
   (`en_US`/`es_ES` según `lang`), `theme-color` y favicon en plantilla.
3. Nombre con versión (`og-v1.png`): los scrapers cachean la imagen por
   URL durante días/semanas; cambiar el diseño sin cambiar la URL no se
   ve. Igual para cualquier imagen futura.
4. Misma arte como *social preview* del repo de GitHub (1280×640):
   quien comparta el repo (dataset MIT) obtiene la misma tarjeta.
   Eso se sube en Settings del repo: lo hace Alain o con su sí.

### P1 — Imagen por hub y por página dinero (impacto medio-alto / esfuerzo M)

Generadas en build desde los datos que ya existen (sin servicio externo,
sin Worker, sin gasto): 6 hubs EN + 6 ES, `/changes/`, `/sponsor/`,
`/badge/`, 15 compare. Cada una: título del hub + «54 verified free
options» + marca. Son las páginas que se comparten en foros
(«free LLM APIs») y las que posicionan; 29 imágenes, no 628.
Generación con Pillow en el workflow diario (ya corre Python 3.12) o
SVG→PNG en build; determinista y regenerada con cada corrida del bot,
así los conteos nunca quedan viejos.

### P2 — Imagen por servicio, solo si P0/P1 mueven tráfico (impacto medio / esfuerzo M-L)

628 PNG con nombre + límite corto + «no card» + fecha de verificación
(los campos ya están en `data/services.json`: `name`, `free_tier`,
`card_required`, `verified_at`). Pegás reales antes de hacerlo:

- **Peso en git**: a 30-80 KB por PNG son ~20-50 MB, y si se regeneran a
  diario con cambios, el historial crece sin parar. Mitigación: generar
  solo para el top de categorías compartidas, o generar en el deploy sin
  commitear (hoy el sitio se commitea; cambiar eso es decisión aparte).
- **Dato horneado = dato que caduca**: una tarjeta que dice «1.000
  req/día» tras un recorte contradice la promesa central del producto.
  Si se hace: fecha visible en la imagen («verified 2026-12-17»), URL
  con hash del contenido para bustear caché de scrapers, y regeneración
  en la misma corrida que actualiza la ficha.
- Sin logos de los servicios (marcas de terceros); nombre en texto es
  nominativo y basta.

Descartado por ahora: OG dinámico con Cloudflare Worker (satori/resvg).
Resuelve stack/compare por query, pero añade superficie, CPU y caché que
mantener para 52 pageviews. Reevaluar si el tráfico compartido despega.

### Compartir sin fricción (impacto medio / esfuerzo S-M)

- Botón «Share» en ficha, hub y cada cambio: Web Share API con fallback
  a copiar enlace (ya existe `copyText` en `app.js:696`), texto
  precargado con el dato («Groq free tier: 100 req/day, no card —
  verified Dec 2026 · freequota.pages.dev/services/groq/»).
- Ancla por cambio en `/changes/` (`#groq-2026-12-14`) + copiar enlace:
  convierte cada recorte en noticia enlazable, que es el contenido que
  otros citan.
- Intents como enlaces planos (X/Telegram/WhatsApp/Reddit), sin JS de
  terceros ni trackers: la CSP actual (`site/_headers`) y la promesa
  «no cookies, no personal data» quedan intactas. Sin UTMs personales;
  si se quiere atribución, `?ref=share` genérico basta y no identifica
  a nadie.

## Verificación (antes de anunciar nada)

- Pasar home, un hub, una ficha y `/sponsor/` por los debuggers:
  Facebook Sharing Debugger, LinkedIn Post Inspector, Telegram
  (@WebPageBot / pegar en un chat propio), WhatsApp (chat propio) y X.
  Comprobar recorte cuadrado, modo oscuro y que la imagen carga sin
  login y con `Content-Type: image/png`.
- Test en el repo que falle si alguna página generada pierde
  `og:image`/`twitter:image` (mismo espíritu que `scripts/validate.py`):
  que no vuelva a pasar en silencio como entre ataque-12 y hoy.
- Medición honesta: referrers en Cloudflare Web Analytics antes/después
  del lanzamiento. Si los compartidos no traen tráfico, P2 no se hace.

## Qué necesita sí de Alain

1. Diseño/texto de la imagen de marca (P0) — es la cara pública; nada se
   publica sin su aprobación, como el resto del lanzamiento.
2. Subir la social preview en Settings del repo de GitHub (o autorizar
   hacerlo).
3. Alcance de P1/P2 (hubs sí/no, servicios top o todos) cuando P0 esté.
4. Cualquier compartido/publicación real sigue necesitando su sí canal
   por canal (informe 21); este informe no publica nada.

Sin gasto, sin dominio pago, sin cuentas nuevas, sin tocar el bot.
