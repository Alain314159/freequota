# 37 — Media kit / one-pager de sponsor (borrador)

Revisor de monetización 37/50 · 2026-12-22 · Solo borrador de contenido:
sin contactar a nadie, sin código, sin gastar, sin publicar.

## Regla de este documento

Cada cifra de abajo sale de un archivo del repo y lleva su fuente y fecha.
Lo que no consta (estrellas de GitHub, visitantes únicos, demografía,
países, clics salientes, conversiones) **no se afirma**: aparece como
`[PENDIENTE: medir]` y no puede salir en una versión enviada hasta que
exista el dato. El tráfico conocido es pequeño y se dice tal cual: esto
se vende como patrocinio fundador de un directorio verificado, no como
compra de impresiones (coherente con `09-sponsor-prospectos.md` y
`10-sponsor-slot.md`).

## Datos reales disponibles (2026-12-22)

| Dato | Valor | Fuente |
|---|---|---|
| Servicios en el dataset | 628 | `data/services.json`, `README.md` |
| Con free tier real | 462 | `data/services.json` (`has_free_tier`) |
| Sin free tier, documentados como tales | 166 | `data/services.json` |
| Categorías | 59 | `data/services.json` (`category`) |
| Categoría mayor | `llm-api` (52), luego `ai-coding` (37) | `data/services.json` |
| Free tier sin tarjeta requerida | 250 de los 462 | `data/services.json` (`card_required=false`) |
| Con plan de pago tras el free tier | 383 (free + `paid_from`) | `data/services.json` |
| Última verificación de fichas | 2026-12-17 a 2026-12-19 (las 628) | `data/services.json` (`verified_at`) |
| Cobertura del bot diario | 627/628 (610 primaria + 17 secundaria) | `README.md`, `data/bot-status.json` |
| Última corrida del bot | 2026-12-22: 613 páginas obtenidas, 15 fallos, 120 marcadas para re-verificación humana | `data/bot-status.json` |
| Páginas del sitio | 687 HTML (628 fichas `/services/`, 6 `/best/`, 20 `/alternatives/`, 15 `/compare/`, home EN + ES) | `site/` |
| Dataset | MIT, público en GitHub | `LICENSE`, `README.md` |
| Analítica | Agregada, sin cookies ni PII | `data/ANALYTICS.md` |
| Pageviews registradas | 52 (periodo no especificado en la fuente) | `data/monetizacion/PIZARRA.md` |
| Donaciones recibidas | 0 | `data/monetizacion/PIZARRA.md` |
| Precio publicado | 29 USDT / 30 días, USDT en BNB Smart Chain (BEP-20) | `site/sponsor/index.html` |

No consta y no se inventa: estrellas/forks de GitHub, visitantes únicos,
sesiones, países, idioma de la audiencia, clics salientes por servicio,
posiciones en buscadores, suscriptores RSS, tasa de conversión. Todo eso
es `[PENDIENTE: medir]` antes de cualquier envío que lo mencione.

Aviso de coherencia: `/sponsor/` ya anuncia precio y reglas de integridad,
pero el slot concreto (dónde aparece el patrocinador) está diseñado en
`10-sponsor-slot.md` y **no consta implementado**. El one-pager de abajo
describe ese slot como la oferta; no debe enviarse a nadie hasta que Alain
apruebe el diseño y el bloque esté publicado (o se reescriba la oferta a
lo que sí exista ese día). Vender un placement que aún no existe sería
exactamente el tipo de afirmación que este directorio existe para no hacer.

---

## One-pager listo para enviar (EN) — tras aprobar el slot

> **FreeQuota — founding sponsorship**
>
> FreeQuota (https://freequota.pages.dev/) is a verified directory of
> free tiers for AI APIs and developer services: **628 services across
> 59 categories** — 462 with a real free tier, 166 documented as having
> none (trial-only, credits-only or cut), so the absence is recorded
> instead of rediscovered. Every entry states the actual limit, whether
> a card is required, when it expires, and links its official source.
>
> **How it stays accurate.** Each entry is checked against its official
> pricing page (all 628 last verified 2026-12-17 to 2026-12-19), and a
> bot re-checks those source pages daily: **627 of 628 entries** have an
> automated check (610 on the primary pricing page, 17 on a secondary
> official page where the primary blocks the bot). When a page changes,
> the entry is flagged for human re-verification before anything is
> published. The dataset is open (MIT) on GitHub.
>
> **Who reads it.** People choosing a service by its free-tier limits —
> developers and builders comparing LLM APIs, coding tools, hosting,
> databases and other AI/dev services before committing to a stack.
> `[PENDIENTE: añadir cifras de audiencia solo cuando existan — hoy el
> tráfico es pequeño y no se promete alcance.]`
>
> **The founding slot — 29 USDT for 30 days.** One exclusive sponsor
> block on the home page (EN + ES) and the six `/best/` pages, plus a
> credit line in the GitHub README and a permanent entry in the public
> sponsor archive. Payment in USDT on BNB Smart Chain (BEP-20).
>
> **What sponsorship never buys.** The block is always labelled
> "Sponsored — paid placement, ranking unchanged", sits outside every
> ranked list, and its link is `rel="sponsored nofollow"`. Sponsorship
> does not affect ranking, inclusion, recorded limits, free-tier status
> or verification — if a sponsor's free tier is cut during the paid
> month, the directory publishes the cut the same way, in the same time.
> That independence is the product: it is why readers trust the list,
> and why being associated with it means something.
>
> **Honest expectations.** This is a founding sponsorship, not an ad
> buy: traffic is small and growing, and there are no impression or
> click guarantees. What you get is presence at the moment readers
> compare free tiers, association with a verified open dataset, and the
> founding price. At the end of the period you receive the aggregate
> pageviews of the pages that carried the slot.
>
> **How to start.** Open an issue on the GitHub repo
> (https://github.com/Alain314159/freequota) saying you want the
> founding sponsorship: https://freequota.pages.dev/sponsor/

Notas sobre el texto (no enviar): la frase de audiencia describe la
intención del sitio, no una demografía medida — es lo máximo afirmable
hoy. Si se quiere una versión sin el hueco `[PENDIENTE]`, se borra la
última frase del párrafo "Who reads it" y se deja el "Honest
expectations" tal cual: la honestidad sobre el tráfico va siempre, con
o sin cifras nuevas.

## Versión corta (3 líneas, para un issue o mensaje breve)

> FreeQuota is a verified directory of 628 AI/dev free tiers (462 real,
> 166 documented as none), each checked against its official page and
> watched daily by a bot (627/628 coverage); dataset MIT on GitHub.
> One founding sponsor slot — home, six `/best/` pages, README credit —
> is 29 USDT/30 days, always labelled, never affecting ranking.
> Details: https://freequota.pages.dev/sponsor/

## Versión ES (mismo contenido, para prospecto hispanohablante)

> **FreeQuota — patrocinio fundador**
>
> FreeQuota (https://freequota.pages.dev/) es un directorio verificado
> de free tiers de APIs de IA y servicios para desarrolladores: **628
> servicios en 59 categorías** — 462 con free tier real y 166
> documentados como sin free tier (solo trial, solo créditos o
> recortado). Cada ficha dice el límite real, si exige tarjeta, cuándo
> caduca y enlaza su fuente oficial.
>
> **Cómo se mantiene exacto.** Cada ficha se comprueba contra su página
> oficial de precios (las 628 verificadas entre el 2026-12-17 y el
> 2026-12-19) y un bot revisa esas páginas a diario: **627 de 628**
> tienen chequeo automático (610 en la página principal de precios, 17
> en una página oficial secundaria). Si una página cambia, la ficha se
> marca para re-verificación humana antes de publicar nada. El dataset
> es abierto (MIT) en GitHub.
>
> **El slot fundador — 29 USDT por 30 días.** Un único bloque exclusivo
> en la home (EN + ES) y en las seis páginas `/best/`, más línea de
> crédito en el README de GitHub y mención permanente en el archivo
> público de patrocinadores. Pago en USDT en BNB Smart Chain (BEP-20).
>
> **Lo que el patrocinio nunca compra.** El bloque va siempre etiquetado
> «Patrocinado — espacio pagado, el orden no cambia», fuera de toda
> lista ordenada, con enlace `rel="sponsored nofollow"`. Patrocinar no
> afecta al orden, la inclusión, los límites registrados, el estado
> free tier ni la verificación: si el free tier de un patrocinador se
> recorta durante el mes pagado, el directorio publica el recorte igual
> y en el mismo plazo.
>
> **Expectativas honestas.** Es un patrocinio fundador, no una compra
> de publicidad: el tráfico es pequeño y creciente, sin garantías de
> impresiones ni clics. Al cerrar el periodo recibes las pageviews
> agregadas de las páginas que llevaron el bloque.
>
> **Cómo empezar.** Abre un issue en el repo de GitHub
> (https://github.com/Alain314159/freequota) diciendo que quieres el
> patrocinio fundador: https://freequota.pages.dev/sponsor/

## FAQ para responder sin improvisar

- **¿Cuánto tráfico tenéis?** Hoy, pequeño: 52 pageviews registradas en
  total según la pizarra interna (periodo sin especificar) y 0
  donaciones. Por eso el precio es de patrocinio fundador y no hay
  garantías de impresiones. `[Actualizar con el dato real del día del
  envío; nunca redondear hacia arriba.]`
- **¿Puedo aparecer primero en mi categoría?** No. El slot va fuera de
  las listas y etiquetado; el orden sigue solo la metodología.
- **¿Y si mi servicio no está en el dataset?** La inclusión no se compra:
  entra si pertenece al directorio y se puede verificar en su página
  oficial, patrocine o no. `[Elegibilidad final: decisión de Alain,
  ver 10-sponsor-slot.md.]`
- **¿El enlace es dofollow?** No: `rel="sponsored nofollow"`. No se vende
  SEO.
- **¿Cómo pago?** 29 USDT en BNB Smart Chain (BEP-20) a la dirección de
  `/sponsor/`, tras abrir el issue. Solo esa red; otra red se pierde.
  `[No hay factura ni otro método hoy: decirlo así, sin prometerlo.]`
- **¿Qué informe recibo?** Pageviews agregadas de las páginas con slot
  al cerrar los 30 días, de la analítica sin cookies. Sin datos de
  usuarios, nunca.
- **¿Puedo renovar?** Preferencia de renovación hasta 7 días antes de
  vencer; sin cobro automático. `[Según diseño 10; confirmar al aprobar.]`

## Afirmaciones prohibidas en cualquier versión

- Cifras de audiencia, alcance, CTR, conversión o «miles de
  desarrolladores» sin medición que las sostenga.
- «El directorio de referencia / líder / n.º 1» — no hay fuente que lo
  respalde.
- Testimonios, logos de clientes o patrocinadores pasados: hoy hay 0.
- Prometer posición, inclusión, dofollow, silencio sobre recortes o
  verificación preferente (contradice `/sponsor/` y `/methodology/`).
- Presentar el slot como activo si aún no está publicado.
- Fechas de verificación más recientes que las de `verified_at`, o
  cobertura del bot redondeada a «100 %» (es 627/628).

## Checklist antes de enviar (cuando Alain lo autorice)

1. Slot aprobado e implementado, o oferta reescrita a lo existente.
2. Cifras refrescadas el mismo día: servicios, free/sin free, cobertura
   del bot (`data/bot-status.json`), `verified_at` más reciente.
3. Pageviews con periodo y fuente (analítica agregada), o la frase
   honesta sin cifra. Nunca la cifra vieja de la pizarra sin fecha.
4. Precio y red de pago confirmados contra `/sponsor/` publicado.
5. Sin nombre personal: firma del proyecto (FreeQuota) y canal GitHub,
   como ya dice `/sponsor/`.

## Impacto / esfuerzo

- Impacto: deja el material de venta escrito y verificado contra datos
  reales; el cuello de botella no es el texto, es que el slot exista y
  haya a quién enseñárselo (52 pageviews, 0 donaciones hoy). Con el
  precio actual, 4 pagos de 29 USDT cruzan los 100 (116 USDT).
- Esfuerzo: este borrador, hecho. Lo siguiente sería decisión de Alain:
  aprobar el slot de `10-sponsor-slot.md`, publicarlo en estado vacío y
  solo entonces usar este one-pager. Nada de eso se hace en esta tarea.
