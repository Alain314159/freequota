# Ataque de diseño/UX — consolidado (50 frentes, 13 agentes, 2026-12-17)
Informes por frente: data/ataque-01..13.md · Pizarra: data/PIZARRA-DISENO.md
Veredicto: los datos/diferenciador son reales y nadie los lidera; la superficie los esconde y varias promesas no se cumplen hoy.

## P0 — rompe confianza o función
1. Promesa falsa: "re-checked every day" pero snapshots 110/627 (17,5%); bot solo hashea texto y sobrescribe snapshot dejando "Verified" en cambios pendientes. Copy honesto + contador de cobertura. (07,06,13)
2. Búsqueda: 42/126 frases (33%) dan 0 con inventario real (quitar fondo, transcribir audio, resumir pdf, clonar voz, estudiar inglés...). Ranking = orden del dataset: crear fotos→Kling/Cloudinary/Mapbox; crear logo→PostHog/Sentry top10, Tailor Brands #87. Stemming ES/EN + verbos ES + haystack con pesos + relajación AND=0. (03,02)
3. Clases fantasma: JS emite .tagline/.verified, CSS define .tag/.meta; .support/.change/.stats/.searchbar muertas. Texto secundario más grande/oscuro que el límite; donación sin panel. Renombrado = arreglo de 10 min en 627 tarjetas. (04,05,06,01)
4. Sin paginación real en vivo: 627 tarjetas, ~10.383 nodos, re-render por tecla sin debounce (65-559ms), donación/footer inalcanzables. Show-more 60 + debounce + haystack precalculado. (02,09,10)
5. Home sin red: init() sin try/catch; fallo fetch = "Loading dataset…" eterno, controles muertos; teclear durante carga se pierde. (09,10)
6. Dark mode roto: enlaces UA #0000ee sobre oscuro 1.8:1, --p700 1.79:1, badges 2.9-3.75:1, sin color-scheme. Tokens oscuros + a{color}. (05,11)
7. Donación inalcanzable: tras 627 tarjetas, ancla #support no aterriza, CSS no casa, sin QR/presets/meta/muro/identidad, Copy miente si clipboard falla. /support/ canónica + CTA en momento de valor. (07,09)
8. Páginas huérfanas: home no enlaza hubs ni /changes/; fichas callejón sin salida (sin breadcrumb/hub/alternativas); 423/627 fuera de hubs. Nav + enlazado interno en generador. (08,11,12)
9. Feed cambios desordenado, fechas futuras como recientes, sin enlaces/fuente, ruido bot mezclado. Ordenar + tipos + enlaces. (08,07)
10. Soft-404: URLs malas/favicon/og.png/ads.txt devuelven 200+home (fallback SPA). 404.html real. (10,01,09)

## P1 — degrada mucho
- Hero: H1 es el nombre no la promesa; stats llegan tarde/pequeñas/grises o nunca; 5 controles compiten; sticky no pega (padre header); placeholder bilingüe truncado; cambios secuestran 1ª pantalla+CLS; hero genérico sin señal de producto. (01)
- Filtros: cat/use sin UI; API excluye 159 both; No-card oculta 320 desconocidos (51%) en silencio; Never-expires regex falla; sin conteos/clear-all; 164 sin free tier por defecto. (02)
- Tarjetas: mediana 364 chars, 4-8 badges con frases-píldora, slug crudo llm-api, Specialist 87%, calidad siempre verde, decisión tras ~870 chars, hover sin CTA, cero logos. Monograma determinista. (04,13)
- Tabla: compara prosa, 8 cols sin scroll/sticky/sort/zebra, 82% celdas modelos/benchmark vacías, Card? 51% sin leyenda, móvil aplastada. (04,05)
- Datos: benchmark = párrafo de descargos (cifra de pago captura el ojo), fuentes benchmark/regiones nunca renderizadas, regiones texto legal sin estado, commercial/trains/ads/watermark capturados y no pintados, acantilado 18% enriquecido. (04)
- Hubs: corte 140 chars a media palabra (~180/271), "Best" sin ranking, contaminación (hub LLM incluye Mailgun/Softr), lista plana 71 sin filtros. (08)
- Fichas: 164 sin free tier con H1 "X free tier" sin banner; title promete benchmark en 627 (515 sin él); meta=tagline 47 chars; enums crudos. (08,12)
- SEO/OG: 634/635 sin OG/Twitter/JSON-LD, og:image=0 pese a summary_large_image, descriptions inútiles, sitemap sin lastmod, home 100% JS. (12)
- Accesibilidad: 0 :focus, outline:none, ~1263 tab stops sin skip link, 0 aria-live, 634/635 sin <main>, enlaces "official source" x627, th sin scope. (11)
- Print: 0 @media print; oscuro = blanco sobre blanco en 635 págs. (11)
- Rendimiento: JSON 655KB/148KB wire = 94% payload; índice ligero -57%; CLS cambios; caché max-age=0. (10)
- Retención/compartir: sin RSS/email/watch pese a bot diario; estado búsqueda fuera de URL; sin share/copy-link. (12,07,02)
- Ads/sponsor: .ad-slot display:none sin elementos (CLS al encender), sin ads.txt/privacy/about; sponsor sin oferta/tiers/métricas/contacto/dominio. (12,07)
- Analítica cero: lanzar sin medir desperdicia el pico. CF Web Analytics + eventos. (10)
- Seguridad: sin HSTS/CSP/frame-ancestors (donación enmarcable), esc() no valida esquemas URL. _headers. (10)
- i18n: lang=en en 635, sin hreflang/ES, pero se busca en español; expires texto libre. (06)
- Competidores: TAAFT/Futurepedia/AlternativeTo abren con conteos/feed/logos; nosotros "Loading…". Prerender stats+12 tarjetas. Criterios de inclusión públicos (free-for-dev). (13)

## P2 — pulido
Tipografía 13/15px rampa embarrada, espaciado fuera de escala, line-height único, enums como copy, microcopy 4 nombres para tarjeta, vacío sin botón limpiar, motion única transición en :hover sin reduced-motion, selects 14px zoom iOS, targets <44px, README 958 líneas sin TOC/badges/screenshot, workflow weekly-check.yml corre diario, favicon solo 1/635 págs.

## Orden de arreglo (impacto/esfuerzo)
1. Clases fantasma + tokens dark + a{color} + :focus-visible (CSS, horas)
2. Copy honesto promesa + stats prerenderizadas + H1 promesa
3. Show-more 60 + debounce + try/catch fetch + listeners antes
4. Búsqueda: stemming+verbos ES+ranking con pesos+relajación
5. Nav home→hubs/cambios + breadcrumb/alternativas fichas + ordenar feed
6. /support/ + donación en camino de valor + Copy honesto
7. 404.html + _headers + OG/meta plantilla + lastmod + RSS
8. Analítica CF + eventos; monogramas; tabla kit móvil
9. Hubs con criterio/ranking; banner no-free; descriptions desde límite
10. README escaparate; criterios inclusión; /es/ parcial
