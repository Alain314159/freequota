# 11 — SEO: preparación para indexación (sitemap / robots / canonical / pages.dev / Search Console)

Fecha: 2026-12-22. Revisor 11/50. Solo lectura del repo `~/workspace/free-tier-directory`
(`site/` generado, `scripts/gen_pages.py`) + comprobación pública de `robots.txt` en vivo.
Sin tocar código, sin cuentas, sin gastar, sin publicar.

## Veredicto en una línea

**Técnicamente listo para indexar hoy mismo, pero probablemente aún no indexado de forma
útil**: la base (robots, sitemap, canonical, páginas estáticas) está bien hecha; lo que falta
no es código SEO, es (1) dar de alta Search Console y enviar el sitemap, (2) corregir un
`lastmod` en el futuro y la semántica de fechas, y (3) enlazar internamente 135 páginas de
servicio que hoy solo existen en el sitemap. Sin eso, el tráfico orgánico —la única fuente
gratis y escalable para donaciones/ads/sponsor— seguirá en ~0.

## Evidencia (medido en el repo, 2026-12-22)

| Pieza | Estado medido |
|---|---|
| Páginas HTML en `site/` | 687 (628 servicios, 21 alternatives, 16 compare, 7 es, 6 best, resto sueltas) |
| Sitemap | 683 URLs, 0 duplicadas, 67 KB, todas con archivo real detrás; declarado en `robots.txt` |
| `robots.txt` | `User-agent: * / Allow: /` + línea `Sitemap:` — idéntico en repo y en vivo (verificado por fetch) |
| Canonical | 684/687 páginas, **0 discrepancias** con su propia URL; las 3 sin canonical: `404.html`, `confidence.html`, `badge/` |
| Titles / descriptions | 0 titles vacíos, 0 duplicados; 2 páginas sin description (`404`, `confidence`); 50 titles >60 caracteres (máx. 90) |
| H1 | Exactamente 1 en las 687 páginas |
| Contenido por servicio | 162–503 palabras (mediana 270), ninguna <150: no es contenido fino en masa |
| hreflang | Solo 14 páginas (home + 6 hubs, en/es/x-default recíprocos y correctos); las 628 fichas no tienen versión es, coherente |
| OG / Twitter | `og:*` en 684 páginas, pero **`og:image` en 0** (tarjetas sociales sin imagen) |
| JSON-LD | Solo 1 página (home, `WebSite`); sin `Dataset`/`ItemList`/`FAQ` en fichas ni hubs |
| 404 | `404.html` real con `noindex` (evita el soft-404 SPA de Pages) |
| Peso | `site/` = 699 archivos, 6,2 MB; archivo mayor `data/services.json` 668 KB |

## Hallazgos por prioridad

### P0 — Search Console no está dado de alta (el cuello de botella real)

- No hay meta `google-site-verification` ni archivo de verificación en `site/`, y
  `data/LISTO-PARA-LANZAR.md` lista «Search Console submission» como pendiente. Sin GSC no
  hay envío de sitemap, ni informe de cobertura, ni consultas: se está volando a ciegas
  (52 pageviews totales según la pizarra, sin saber si alguna viene de Google).
- Google puede descubrir el sitio por `robots.txt` + enlaces externos (GitHub), pero para un
  subdominio nuevo sin autoridad eso es lento e incompleto; el sitemap enviado es la vía
  principal de descubrimiento de las 683 URLs.
- Coste: 0. Esfuerzo: ~15 min de Alain (o Muse con su sí, usando su cuenta Google existente).
  Impacto: máximo de todo este informe. **Necesita sí de Alain** (acción en su cuenta).

### P1 — `lastmod` con fecha futura y semántica débil

- `/changes/` declara `<lastmod>2026-12-28</lastmod>`, 6 días en el futuro. Causa:
  `gen_pages.py` usa `max(date)` de `data/changes.json`, y una entrada registra un evento
  futuro («API shutting down after 2026-12-28»), no la fecha de publicación del cambio.
- El resto de fechas: servicios = `verified_at` (17–19 dic), hubs/alternatives/compare/es =
  `latest_verified` global, no la fecha en que esa página cambió de verdad.
- Google solo usa `lastmod` si es «consistentemente y verificablemente exacto»; fechas
  futuras o que se mueven sin cambio de contenido hacen que deje de fiarse del campo en todo
  el sitemap (doc oficial de Search Central). Riesgo concreto si el bot diario actualiza
  `verified_at` en masa: 628 fechas moviéndose a diario sin cambios reales = señal ignorada
  justo cuando un recorte real necesite re-rastreo rápido.
- Arreglo (cuando se autorice tocar código): `lastmod` de `/changes/` = fecha de publicación
  del último cambio, nunca > hoy; en fichas, fecha del último cambio de contenido/datos, no
  de la última verificación sin cambios; omitir `lastmod` donde no se sepa. Esfuerzo: bajo.

### P1 — 135 fichas huérfanas de enlaces internos

- 135/628 páginas de servicio (21 %) no reciben **ningún** enlace interno estático: solo se
  descubren por el sitemap. La home no enlaza estáticamente a ninguna ficha (el directorio
  se renderiza con `app.js`); los 6 hubs `best/` cubren una parte y las fichas enlazan a
  ~5 alternativas cada una, pero queda ese 21 % fuera del grafo.
- Google trata las URLs solo-en-sitemap como de menor prioridad de rastreo e indexación,
  sobre todo en un sitio nuevo sin autoridad. Es el sospechoso n.º 1 si GSC muestra
  «Descubierta: actualmente sin indexar» en masa.
- Arreglo: que cada ficha sea alcanzable por HTML estático — p. ej. ampliar hubs por
  categoría o una página índice de servicios enlazada desde la home, y/o «relacionados»
  que cubran el catálogo completo. Esfuerzo: bajo-medio, todo en el generador.

### P2 — Tres páginas fuera del sitemap, con criterio inconsistente

- `/data/` (descarga del dataset): tiene canonical y description, pero no está en el sitemap
  ni recibe enlaces internos. Es una página con intención de búsqueda propia («free tier
  dataset JSON») y además dice «627 services» cuando ya son 628. Debería entrar en sitemap
  + enlace desde home/about.
- `/badge/`: sin canonical, fuera del sitemap, sin enlaces entrantes. Si se quiere que los
  servicios la encuentren (palanca de backlinks), canonical + sitemap + enlace; si no, noindex.
- `/confidence.html`: página interna de QA, indexable por defecto (sin `noindex`, sin
  canonical, sin description). Hoy no la enlaza nadie, pero si Google la descubre indexará
  una tabla de QA. Marcar `noindex` o excluirla del despliegue público.
- Esfuerzo: mínimo. Decisión de criterio, no técnica.

### P2 — Sin imagen social ni datos estructurados en fichas

- `twitter:card=summary_large_image` sin `og:image` en ninguna página: al compartir en
  X/Reddit/Discord la tarjeta sale vacía, lo que baja el CTR de cualquier difusión gratuita.
  Una sola imagen OG estática para todo el sitio (o por hub) lo resuelve; coste 0.
- JSON-LD solo en home. `Dataset` en `/data/` y `ItemList` en hubs son higiene barata;
  no esperar milagros de rich results para fichas individuales (ya anotado en
  `data/GROWTH-PLAYBOOK.md`: JSON-LD ≈ 0 lift medido). Prioridad baja.

### Correcto, no tocar

- Canonical autorreferente y consistente en todo lo indexable; URLs limpias con barra final
  uniformes entre sitemap, canonical y enlaces.
- `robots.txt` permisivo también para bots de búsqueda IA (OAI-SearchBot, PerplexityBot):
  coherente con la estrategia de citación del playbook.
- Preview deployments de Pages: Cloudflare les pone `X-Robots-Tag: noindex` por defecto
  (doc oficial), así que los `*.freequota.pages.dev` de preview no compiten con producción.
  No hace falta regla en `_headers` mientras el dominio sea el propio `pages.dev`.
- `_headers` sin `X-Robots-Tag` accidental; CSP no bloquea el rastreo (contenido estático,
  no depende de JS salvo el listado de la home).

## Límites de pages.dev (plan Free) frente a uso actual

Fuente: doc oficial de Cloudflare Pages, «Limits» (actualizada 2026-11-28).

| Límite Free | Tope | Uso actual | Margen |
|---|---|---|---|
| Archivos por sitio | 20.000 | 699 | 3,5 % — caben ~30× más fichas |
| Tamaño por archivo | 25 MiB | 668 KB máx. | Sin problema |
| Builds/mes | 500 | bot diario ≈ 30 | Sin problema |
| Ancho de banda / peticiones estáticas | Ilimitado | — | El tráfico SEO no cuesta |
| Reglas en `_headers` | 100 | 2 | Sin problema |

Conclusión: **pages.dev no limita la indexación ni el crecimiento SEO** a esta escala.
El único coste real de no tener dominio propio es de marca/autoridad acumulada (los enlaces
que se ganen apuntan a `freequota.pages.dev`; migrar después exige redirecciones y traspaso
en GSC, viable pero con fricción) y que la propiedad de GSC debe ser de tipo URL-prefix
(ver abajo). Decisión ya tomada: sin dominio de pago por ahora; SEO no la bloquea.

## Search Console gratis: pasos exactos (sin ejecutar nada)

Cuando Alain dé el sí (acción en su cuenta Google, ~15 min):

1. Entrar en Search Console con la cuenta Google existente → **Añadir propiedad** →
   tipo **Prefijo de URL** → `https://freequota.pages.dev/` (con `https://` y barra final).
   - **No** usar propiedad de Dominio: exige registro DNS TXT y no se controla el DNS de
     `pages.dev` (es de Cloudflare). La de prefijo es la única vía en un subdominio de
     plataforma, según la ayuda oficial de Google.
2. Verificar propiedad con **archivo HTML** (descargar `googleXXXX.html` y subirlo a la raíz
   de `site/`, desplegar, pulsar Verificar) o con **etiqueta meta** en el `<head>` de la
   home. El archivo es preferible: sobrevive a regeneraciones de la home si el generador no
   lo borra (comprobar que `gen_pages.py` no limpia archivos ajenos en `site/`).
   No borrar nunca el método de verificación: si desaparece, se pierde la propiedad.
3. **Indexación → Sitemaps** → enviar `sitemap.xml` → comprobar estado «Correcto» y
   URLs descubiertas ≈ 683.
4. **Inspección de URL** en 4–5 URLs clave (home, `/best/free-llm-apis/`, una ficha
   popular, `/es/`, `/changes/`) → «Solicitar indexación» solo en esas; no malgastar la
   cuota diaria en las 628 fichas (el sitemap ya las empuja).
5. A los 3–7 días: **Indexación → Páginas** para ver indexadas vs. «Descubierta sin indexar»
   / «Rastreada sin indexar» (ahí se confirmará si las 135 huérfanas son el problema), y
   **Rendimiento** para las primeras consultas reales — insumo directo para decidir hubs,
   traducción es y qué fichas empujar.
6. Repetir gratis en **Bing Webmaster Tools** (importa la propiedad desde GSC en un clic):
   Bing alimenta también a ChatGPT/Perplexity, relevante para la estrategia de citación.
   IndexNow queda como opcional posterior; no es requisito.

Qué **no** hacer: pagar herramientas SEO, comprar enlaces, crear cuentas falsas para
«acelerar» indexación, enviar el sitemap a servicios de ping (Google retiró el ping en
2023; solo GSC + `robots.txt`, que ya está).

## Orden recomendado (impacto/esfuerzo)

1. **GSC + sitemap + Bing** (P0) — gratis, 15 min, necesita sí de Alain. Desbloquea medir todo lo demás.
2. **Arreglar `lastmod`** (P1) — cambio pequeño en el generador, protege la señal de frescura que es el diferencial del sitio.
3. **Enlazar las 135 fichas huérfanas** (P1) — índice estático de servicios / relacionados completos.
4. **Criterio para `/data/`, `/badge/`, `/confidence.html`** (P2) + corregir «627»→628 en `/data/`.
5. **Imagen OG única** (P2) para que compartir no salga vacío.
6. Medir a 2–4 semanas con datos de GSC antes de invertir en más contenido SEO (hubs nuevos, es completo): la evidencia manda, como ya dice el playbook.

## Fuentes

- Repo: `site/robots.txt`, `site/sitemap.xml`, `site/_headers`, `scripts/gen_pages.py`
  (bloque sitemap ~línea 1007), `data/changes.json`, `data/LISTO-PARA-LANZAR.md`,
  `data/GROWTH-PLAYBOOK.md`. Conteos medidos con script de solo lectura sobre `site/`.
- Cloudflare Pages — Limits: https://developers.cloudflare.com/pages/platform/limits
- Cloudflare Pages — Preview deployments (noindex por defecto):
  https://developers.cloudflare.com/pages/configuration/preview-deployments?cf_page=pages-workers-integrations-monorepos-nextjs-wrangler%2F
- Google — Añadir una propiedad (URL-prefix vs Dominio): https://support.google.com/webmasters/answer/34592
- Google Search Central — Build and submit a sitemap (`lastmod`):
  https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap
