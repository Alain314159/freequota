# Ataque 12 — SEO/meta/OG/schema (23) · Compartibilidad (30) · RSS/retención (46) · Huecos de anuncios (44)

Agente b01f1a06-ataque12 · 2026-12-17 · Solo informe, sin tocar código.
Evidencia: curl en vivo a https://free-tier-radar-9n5.pages.dev/ (home, robots.txt y sitemap.xml: HTTP 200, Cloudflare) + lectura de `site/` (635 URLs en sitemap: home + /changes/ + 6 /best/ + 627 /services/). Nota: curls posteriores a rutas inexistentes (/feed.xml, /ads.txt) dieron timeout (000) por red intermitente, no un 404 limpio; la ausencia se afirma por el contenido de `site/`, que no contiene esos archivos.

## Veredicto en una línea
La base indexable existe (canonical en el 100% de páginas, sitemap completo, robots correcto, títulos con patrón), pero todo lo que convierte una URL en clic/compartido/regreso está ausente: cero og:image en 635 páginas, cero RSS pese a tener un bot diario de cambios, cero botones de compartir, y el "hueco de anuncios" es una sola regla CSS muerta sin ningún elemento en el HTML.

---

## 23 · SEO / meta / OG / schema

### [ALTA] 634 de 635 páginas sin Open Graph, Twitter Card ni JSON-LD
- Evidencia: `grep -rl 'ld+json' site/` → solo `site/index.html`. `grep -r 'og:' site/best/*/index.html site/changes/index.html` → 0 en las 7. Las 627 fichas /services/ tampoco tienen og:/twitter: (ej. /services/groq/: solo title, description, canonical, stylesheet).
- Impacto: las páginas que de verdad se comparten y posicionan por long-tail ("groq free tier", "free llm apis") salen en Google/X/WhatsApp/Telegram/HN sin tarjeta rica; el scraper improvisa con el primer texto que pilla.
- Fix: en el generador de páginas, emitir para TODA página: og:title/description/url/type/site_name/locale, twitter:card/title/description y JSON-LD (ver abajo). Es una plantilla, no 635 ediciones.

### [ALTA] twitter:card=summary_large_image sin ninguna imagen en todo el sitio
- Evidencia: home declara `<meta name="twitter:card" content="summary_large_image">` pero `grep -r 'og:image' site/` → 0 y `twitter:image` → 0. No existe og.png ni carpeta de imágenes en `site/`; el único icono es un favicon emoji 📡 en data-URI.
- Impacto: tarjeta grande prometida y vacía = peor que no prometerla; en X/WhatsApp el enlace se ve pelado frente a cualquier competidor con imagen.
- Fix: una imagen OG 1200×630 de marca como mínimo para home/hubs; idealmente generada por servicio/hub (nombre + límite gratis + "verified <fecha>") en build. Añadir og:image:width/height/alt y twitter:image.

### [ALTA] Meta descriptions que no venden ni describen
- Evidencia hubs: `content="60 verified free options"`, `"48 verified free options"` (duplicada en dos hubs), `"16 verified free options"`… sin la keyword del hub, sin año, sin diferenciador. /changes/: `"Tracked free-tier cuts and changes"`. Servicios: la description es solo el tagline (mediana ≈40 caracteres útiles); Groq: `"Very fast hosted open-model inference"` — no dice "free tier", ni el límite, ni tarjeta, ni fecha de verificación.
- Impacto: Google reescribe el snippet y se pierde el CTR justo en la consulta con intención ("X free tier limits"); descriptions duplicadas entre hubs.
- Fix: plantilla por tipo: servicio = "{Nombre} free tier: {límite corto}. {Card/no card}. Verified {mes año} against official pricing." Hub = "{N} free {tema} compared: real limits, card requirements, expiry — re-checked daily ({año})."

### [ALTA] Enlazado interno casi inexistente: 627 fichas huérfanas salvo sitemap
- Evidencia: el HTML estático de la home no enlaza a ningún /best/* ni a /changes/ (hrefs: canonical, favicon, styles.css, GitHub, data/services.json). Una ficha tipo /services/groq/ solo enlaza a `/`, `/#support` y GitHub: sin breadcrumb al hub, sin "alternativas gratis similares", sin enlace a /changes/. Los hubs sí enlazan a fichas, pero nadie enlaza a los hubs.
- Impacto: PageRank interno no fluye a las páginas dinero (hubs); descubrimiento de fichas depende del sitemap; el usuario que aterriza en Groq no tiene siguiente clic.
- Fix: nav/footer global con los 6 hubs + Changes en toda página; en cada ficha, breadcrumb (Home › Hub › Servicio) + bloque "Also free: {3-5 del mismo tema}"; en home, sección visible "Browse by topic" con los hubs (también ayuda al humano, no solo al bot).

### [MEDIA] Sitemap sin lastmod pese a vender "re-checked every day"
- Evidencia: sitemap.xml = 635 `<loc>`, 0 `<lastmod>`, una sola línea de 50 KB. robots.txt correcto (Allow: / + Sitemap:).
- Impacto: la frescura es el argumento central del producto y no se le comunica al buscador; Google no sabe qué recrawlear tras cada recorte.
- Fix: `<lastmod>` por URL desde la fecha de verificación/cambio de cada servicio; partir en sitemap index si crece. No añadir changefreq/priority (Google los ignora).

### [MEDIA] JSON-LD testimonial: solo WebSite pelado en home
- Evidencia: único bloque schema: `{"@type":"WebSite","name":...,"url":...,"description":...}` sin SearchAction, sin Organization/publisher, sin logo. Hubs sin ItemList; fichas sin SoftwareApplication/Product+Offer(price 0)/BreadcrumbList; /changes/ sin ItemList de eventos.
- Impacto: se renuncia a rich results y a que los buscadores/LLM entiendan la estructura directorio→hub→servicio con precio 0, que es literalmente el dato del sitio.
- Fix: WebSite+SearchAction y Organization en home; ItemList en hubs; SoftwareApplication con offers{price:0, priceCurrency:USD} + BreadcrumbList en fichas. Validar con Rich Results Test.

### [MEDIA] Home invisible para scrapers: contenido 100% JS
- Evidencia: `site/index.html` trae `<div id="grid" class="grid"></div>` vacío y "Loading dataset…"; sin JS no hay ni un servicio, ni conteo, ni hubs. Las fichas/hubs sí son estáticos (bien).
- Impacto: scrapers sociales y algunos crawlers ven una home vacía; el conteo "389/627 servicios" (prueba social) no existe en el HTML.
- Fix: pre-renderizar en build al menos conteos, hubs y top servicios dentro de la home; JS hidrata/filtra encima.

### [MEDIA] Dominio pages.dev como canonical permanente
- Evidencia: canonical/og:url/sitemap/robots apuntan a `free-tier-radar-9n5.pages.dev`.
- Impacto: la autoridad SEO y los enlaces que se consigan en el lanzamiento quedan atados a un subdominio desechable; migrar después exige redirects y re-canonicalizar todo. También pesa en aprobación de redes de anuncios (frente 44).
- Fix: decidir dominio propio antes de promocionar (Show HN/Reddit); si no, asumir pages.dev como definitivo y no migrar a medias.

### [BAJA] Detalles que faltan en bloque
- Sin `hreflang` ni versión ES pese a que el buscador acepta español ("crear fotos"): o se hace i18n de verdad o no se promete. Sin `theme-color`, sin og:site_name/og:locale, sin 404.html propio en `site/`, /changes/ con fechas futuras y desordenadas (2026-12-18 antes que 2026-10-31; 2026-12-28 en mitad) que erosionan la señal de frescura/confianza.

Lo que está bien (no tocar): canonical presente en 627/627 fichas y hubs, títulos con patrón "{Servicio} free tier, models & benchmark | Free Tier Radar", robots y sitemap completos y en vivo con 200.

---

## 30 · Compartibilidad / tarjetas sociales

### [ALTA] Nada que compartir bien: sin imagen, sin botón, sin enlace profundo
- Evidencia: 0 og:image (arriba); `grep -ri 'navigator.share|intent/tweet|sharer' site/` → 0; ningún botón "Share/Copy link" en home, hubs, fichas ni tarjetas.
- Impacto: el caso de uso natural —"mira, Groq recortó a 100 req/día" en un grupo de devs— exige copiar la URL a mano y pega sin tarjeta. Cada compartido pierde CTR.
- Fix: botón Share (Web Share API con fallback copiar enlace) en ficha, hub y cada cambio; texto precargado con el dato ("Groq free tier: 100 req/day, no card — verified Dec 2026").

### [ALTA] El estado de búsqueda/filtros no vive en la URL
- Evidencia: `grep 'URLSearchParams|history.|pushState' site/app.js` → 0 resultados. Buscar "crear fotos" + "No card" no produce URL compartible ni enlazable.
- Impacto: no se puede compartir ni indexar una vista filtrada ("free image APIs, no card"), que es exactamente lo que la gente pega en foros; tampoco hay landing SEO para esas combinaciones más allá de los 6 hubs.
- Fix: sincronizar q/filtros/vista con query params (replaceState) y leerlos al cargar; título dinámico según filtro.

### [MEDIA] Los cambios no tienen permalink ni ancla
- Evidencia: /changes/ es una lista de `<div class='change'>` sin id, sin enlace por entrada; la home esconde la sección (`<section id="changes" hidden>` hasta que JS la rellena).
- Impacto: un recorte concreto (la noticia compartible) no se puede enlazar ni citar; se comparte la página entera o nada.
- Fix: id/ancla por cambio (`/changes/#groq-2026-12-14`) + enlace "copy link" al pasar el ratón/tocar.

### [MEDIA] Favicon emoji data-URI como única identidad visual compartible
- Evidencia: `<link rel="icon" href="data:image/svg+xml,...📡...">`; sin apple-touch-icon, sin iconos PNG, sin manifest.
- Impacto: en marcadores, pestañas fijadas, "añadir a inicio" y algunos scrapers sale genérico o nada; cero reconocimiento de marca en el feed.
- Fix: set de iconos real (svg + 192/512 png + apple-touch) reutilizando el arte de la OG.

---

## 46 · RSS / retención

### [ALTA] Sin RSS/Atom pese a tener el contenido perfecto y un bot diario
- Evidencia: no hay feed.xml/rss.xml/atom.xml en `site/`, ni `<link rel="alternate" type="application/rss+xml">` en ninguna página (`grep -ri 'rss|atom+xml|feed.xml' site/` → 0). Sin embargo existe `site/data/changes.json` (fecha, servicio, resumen, source_url) y una página /changes/ que se actualiza a diario.
- Impacto: el producto es, en esencia, "te aviso cuando recorten un free tier" y no ofrece el canal de aviso más barato y sin cuenta que existe. Quien no vuelve por iniciativa propia, no vuelve.
- Fix: generar en build `/feed.xml` (RSS 2.0) y/o JSON Feed desde changes.json, con autodiscovery en el head de todas las páginas y enlace visible "RSS" en /changes/ y footer. Cada item: título "{Servicio}: {resumen}", link a la ficha, pubDate, guid estable.

### [ALTA] Cero mecanismos de regreso: ni email, ni watchlist, ni seguir
- Evidencia: sin captura de email/newsletter, sin favoritos/watchlist (app.js no usa localStorage para eso), sin "Watch this service", sin manifest PWA, sin CTA de seguir el repo/releases; el único CTA de retorno es "⭐ Star on GitHub" en la sección de donación.
- Impacto: tráfico de lanzamiento (HN/Reddit) entra, mira y se evapora; no hay activo de audiencia que monetizar luego con anuncios/donaciones.
- Fix por coste creciente: 1) RSS (arriba); 2) watchlist local (estrella en tarjeta/ficha, guardada en localStorage, vista "My watched" que resalta cambios); 3) aviso por email/Telegram solo cuando haya audiencia que lo pida — no antes.

### [MEDIA] /changes/ no está pensada para volver a ella
- Evidencia: entradas desordenadas y con fechas futuras mezcladas (ver 23), sin agrupar por mes, sin filtro por servicio/tema, sin enlace a la ficha del servicio afectado (solo texto), sin suscripción.
- Impacto: la página-retención por excelencia se lee como volcado; no se puede seguir "qué cambió en APIs de LLM esta semana".
- Fix: orden cronológico inverso estricto (separar "upcoming shutdowns" de "recent changes"), enlace a ficha en cada entrada, anclas (frente 30) y botón RSS arriba.

---

## 44 · Huecos de anuncios listos

### [ALTA] No hay huecos: hay una regla CSS huérfana
- Evidencia: única mención en todo `site/`: `styles.css:.ad-slot{min-height:90px;display:none}/* reserved: enable when ads go live */`. `grep -r 'ad-slot' site/` no devuelve ningún elemento HTML en home, hubs, fichas ni changes.
- Impacto: "listo para anuncios" hoy significa editar cada plantilla el día que se activen, sin haber probado dónde caben ni cuánto empujan el contenido.
- Fix: insertar los slots (vacíos/house-ad) ya en las plantillas: home tras la primera fila de tarjetas, in-feed cada ~12 tarjetas, hub cada ~10 entradas, ficha bajo la tabla, changes cada ~8 entradas. Activar = pegar el script, no rediseñar.

### [ALTA] `display:none` + min-height:90px garantiza CLS el día del encendido
- Evidencia: con display:none el min-height no reserva nada; al mostrar el anuncio todo lo de abajo salta. Además 90px solo cubre leaderboard 728×90; en móvil (grid 1 columna <640px) el formato natural es 320×50 o 300×250, que no encaja en esa reserva.
- Impacto: salto de layout (CLS, Core Web Vitals) justo en las páginas que deben posicionar; clics accidentales en tarjetas.
- Fix: slot con altura reservada real por breakpoint (aspect-ratio/min-height 250px móvil, 90/250 escritorio según formato), etiqueta "Ad" pequeña, y house-ad de relleno (donación/estrella/RSS) mientras no haya red — así el hueco trabaja desde ya sin parecer vacío.

### [MEDIA] Layout sin sitio natural para el formato que más paga
- Evidencia: `.wrap{max-width:1152px}` columna única; ficha de servicio = tabla a todo ancho; sin sidebar ni columna lateral en ninguna plantilla.
- Impacto: solo caben banners horizontales e in-feed; un 300×600/160×600 lateral (mejor CPM en directorios) exigiría rehacer la ficha.
- Fix: en ficha y hub, grid de 2 columnas en escritorio (contenido + rail 300px sticky con slot + "related"), 1 columna en móvil con el slot tras la tabla.

### [MEDIA] Faltan las páginas que las redes de anuncios piden para aprobar
- Evidencia: en `site/` no hay privacy, about ni contact; tampoco ads.txt. El footer solo enlaza dataset y donación.
- Impacto: aprobación más lenta o denegada en redes serias; sin ads.txt se pierde demanda programática; sin política de privacidad, el consentimiento de cookies queda sin base cuando entre el primer script de terceros.
- Fix: /privacy/ (qué se recoge: nada hoy; qué recogerán anuncios/analítica), /about/ con quién mantiene y cómo se verifica (también es señal de confianza SEO), ads.txt al activar la red, y banner de consentimiento solo si la red lo exige.

### [BAJA] Sin estrategia de carga del anuncio
- Evidencia: no hay hueco pensado para lazy-load (IntersectionObserver), ni `loading` diferido, ni límite de slots por página definido; las listas largas (hub de 60 entradas) invitan a sobrecargar.
- Fix: definir ahora la regla (máx. 3-4 slots/página, lazy bajo el fold, nunca sobre el buscador ni entre título y primer resultado) y dejarla escrita junto a la clase .ad-slot.

---

## Orden de arreglo sugerido (impacto/coste)
1. Plantilla meta completa + og:image de marca (desbloquea 23+30 de golpe).
2. RSS desde changes.json + autodiscovery + enlace visible (retención casi gratis).
3. Enlazado interno: nav de hubs + breadcrumb/related en fichas.
4. Descriptions por plantilla y lastmod en sitemap.
5. Share button + URL con estado de filtros + anclas en /changes/.
6. Slots de anuncio reales con reserva anti-CLS y house-ad; /privacy/ + /about/.
7. JSON-LD completo (ItemList/Offer/Breadcrumb) y home pre-renderizada.
