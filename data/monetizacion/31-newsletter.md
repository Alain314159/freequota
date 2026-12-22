# 31 — Newsletter / alertas: RSS bridge, digest semanal y sponsor en el digest

Fecha: 2026-12-22 · Alcance: monetización por newsletter/alertas con herramientas
gratuitas, puente RSS→email y slot sponsor dentro del digest.
Método: lectura del repo (`site/feed.xml`, `site/changes/`, `site/index.html`,
`scripts/gen_pages.py:767-858`, `data/changes.json`, `data/alert-digest.md`,
`data/GROWTH-PLAYBOOK.md`, `data/monetizacion/PIZARRA.md`) y precios públicos
leídos vía buscador el 2026-12-22. **Sin registro en ninguna plataforma, sin
código, sin gasto, sin Gemini, sin contactar a nadie.**

## Veredicto en una línea

FreeQuota ya tiene el activo difícil (bot diario + 62 cambios confirmados en
`data/changes.json` + RSS publicado) y le falta solo el puente a email, pero
**con 52 pageviews y 0 suscriptores el digest hoy vale 0 como inventario
sponsor**: su valor inmediato es retención y prueba de audiencia para vender
después el slot *bundled* con el sponsor de 29 USDT/30 días que ya existe.
La ruta $0 correcta no es «newsletter diaria automática desde el RSS actual»
(eso enviaría correcciones triviales y un item con fecha futura), sino
**un digest semanal curado por severidad** distribuido por RSS + un puente
gratuito, y el sponsor se vende solo cuando haya 500–1.000 suscriptores
medidos o como extra founding sin precio separado.

## 1. Estado actual: qué hay y qué falta (evidencia)

| Pieza | Estado | Fuente |
|---|---|---|
| RSS | Existe: `site/feed.xml`, 62 items, título «FreeQuota — free tier changes», autodiscovery en páginas generadas | `site/feed.xml`, `gen_pages.py:136` |
| Página de cambios | `/changes/` lista los 62, enlaza «Subscribe via RSS» | `site/changes/index.html` |
| Descubribilidad RSS | **La home no tiene autodiscovery ni enlace RSS** (nav: hubs, «Recent cuts», Support); el README tampoco enlaza el feed. Solo footer de páginas generadas + `/changes/` | `site/index.html:1-52`, `README.md` |
| Captura email | No existe: ni formulario, ni proveedor, ni lista | grep repo |
| Digest interno | `data/alert-digest.md` semanal (2026-12-21): 39 cambios confirmados/7 días, pero mezcla 69 flags pendientes y ruido de triage (114 descartados). Es material de trabajo, **no publicable tal cual** | `data/alert-digest.md` |
| Audiencia | 52 pageviews, 0 donaciones, 628 servicios/462 gratis | `PIZARRA.md` |
| Sponsor actual | 29 USDT/30 días founding, sin slot definido (ver informe 08) | `site/sponsor/` |

### Defectos del feed que romperían un puente RSS→email hoy

1. **Item con fecha futura**: el primer item es 2026-12-28 (Inception Mercury,
   cierre anunciado) y `lastBuildDate` también es 2026-12-28. Muchos lectores
   y puentes email retienen o descartan items futuros; un bridge podría no
   enviarlo nunca o enviarlo tarde. La fecha del cambio (efectiva) y la fecha
   de publicación deben separarse antes de conectar email.
2. **GUIDs duplicados**: el GUID es solo `fecha-servicio`
   (`gen_pages.py:837`). Hay pares el mismo día para el mismo servicio
   (p. ej. dos items de Cerebras y dos de Hostinger AI Builder el 2026-12-19):
   comparten GUID, así que lectores y puentes deduplican y **pierden un item**.
3. **Sin severidad**: el feed mezcla recortes reales (Groq 1.000→100 req/día,
   cierres, tarjeta nueva obligatoria) con correcciones menores de
   `paid_from` y aclaraciones de redacción. Como RSS está bien; como email
   por-item sería spam: 39 items en la última semana registrada.
4. **Sin categorías en el item**: no hay `<category>`, así que no se pueden
   ofrecer alertas por hub (llm-api, hosting…) sin regenerar el feed, aunque
   `services.json` sí tiene categoría por servicio (52 llm-api, 37 ai-coding,
   15 hosting, 14 database, 6 email, etc.).

Conclusión de esta sección: conectar hoy un RSS→email directo al `feed.xml`
actual produce una mala primera impresión exactamente en el canal que se
quiere monetizar. Primero digest, después puente.

## 2. El producto: qué enviar (y qué no)

Tres carriles, todos derivados de datos que ya existen, sin trabajo editorial
nuevo salvo clasificar severidad al confirmar cada cambio:

| Carril | Contenido | Cadencia | Canal |
|---|---|---|---|
| **Cortes** | Solo severidad alta: recorte de límite, fin de free tier, cierre, tarjeta pasa a obligatoria, crédito que expira antes | Cuando ocurra (raro) | RSS cortes + email/Telegram inmediato |
| **Digest semanal** | Resumen: cortes de la semana primero, luego subidas de límite y servicios nuevos verificados, 1 línea por cambio + enlace a la ficha y a la fuente oficial | 1/semana, día fijo | Email + página `/digest/AAAA-WW/` + 1 item RSS |
| **Todo** | El feed completo actual, para quien quiera el detalle | Continuo | Solo RSS, nunca email por-item |

Reglas que protegen la confianza (el activo que se vende al sponsor):

- **Nunca enviar flags sin confirmar.** El bot flaggea páginas que cambiaron;
  eso no prueba que el límite cambió (el propio README lo dice). El digest
  solo lleva cambios confirmados contra la página oficial, igual que
  `/changes/` hoy. El `alert-digest.md` interno (con su cola de 69 pendientes)
  jamás se reenvía.
- **Severidad explícita en `changes.json`** al aplicar cada cambio
  (`cut` / `shutdown` / `card` / `increase` / `correction`). Sin ese campo,
  cualquier automatización de email vuelve al problema del §1.3. Las
  correcciones de `paid_from` quedan fuera del email o en una línea final
  agrupada («N correcciones menores»).
- **Un item RSS por digest**, no por cambio: el puente email lee un feed
  `digest.xml` separado con 1 item/semana. Así cualquier herramienta
  gratuita sirve, aunque envíe por-item, porque hay un solo item.
- Asunto honesto y contable: «FreeQuota weekly: 2 cuts, 1 shutdown,
  5 limit increases» — el conteo es el gancho y es verificable en la página
  del digest. Nada de asuntos clickbait: la audiencia dev los castiga y el
  sponsor paga por esa confianza.
- Cada digest enlaza la ficha y la fuente oficial, igual que el feed actual.
  El email es un índice, no una copia: el tráfico vuelve al sitio (donde
  están donaciones, sponsor y futuros ads).

Trabajo recurrente estimado si se automatiza la generación desde
`changes.json` clasificado: revisión humana de minutos por semana. Si la
clasificación no se hace, el digest semanal manual es el coste real y hay
que contarlo como tal antes de prometer cadencia a un sponsor.

## 3. Herramientas gratuitas: opciones con datos (sin registro)

Precios/límites públicos leídos el 2026-12-22 vía buscador; verificar en la
página oficial antes de registrarse, porque cambian (MailerLite recortó su
free en junio de 2026; beehiiv renombró planes en octubre de 2026).

| Herramienta | Free | RSS→email en free | Lista exportable | Monetización en free | Fricción / riesgo |
|---|---|---|---|---|---|
| **follow.it** (publisher Basic) | $0, seguidores y emails ilimitados, hasta 5 feeds, actualización cada 6 h | **Sí, es su función**: lee el RSS y envía por email/Telegram/push; el lector elige instantáneo/diario/semanal | Acceso a emails de seguidores es función de planes de pago según su tabla; en free asumir **no exportable** | «Feed monetization» (newsletter de pago) aparece en su tabla; ads de follow.it en los emails free, sin marca propia | Ads ajenos dentro de tu email dañan el slot sponsor propio; lista cautiva = puente temporal, no casa. https://follow.it/features-and-pricing |
| **Kit** (ex-ConvertKit) | $0 hasta 10.000 suscriptores, broadcasts ilimitados, tags/segmentos, formularios | **No**: RSS campaigns y automatizaciones son del plan Creator ($39/mes a 1.000 subs) | Sí (es una lista de email normal) | Vender productos/suscripciones en free (vía Stripe, 3,5 % + $0,30); sponsorships de su red son de pago | Envío manual semanal (pegar el digest) — aceptable a 1/semana; branding Kit en free. https://newsletterpricing.com/guides/is-kit-worth-it/ |
| **beehiiv** | $0 hasta 2.500 subs, envíos ilimitados, web + red de recomendaciones (crecimiento cruzado gratis) | No consta RSS→email en free; automatizaciones desde Lite | Sí | **No en free**: Ad Network, recomendaciones pagadas y suscripciones de pago exigen Lite ($59/mes, $49 anual a 1.000 subs); cobro por Stripe Express | El salto free→Lite es el más caro de la tabla; la red de recomendaciones sí ayuda a crecer desde 0. https://thesenddesk.com/2026/11/30/beehiiv-review/ |
| **Substack** | $0 sin límite de suscriptores ni envíos | No: publicación manual | Sí, CSV | Suscripciones de pago en cualquier tamaño: 10 % Substack + Stripe (2,9 % + $0,30 + 0,7 % billing); sponsor directo propio sin comisión de plataforma | Cobro solo vía Stripe; descubrimiento (Notes/recomendaciones) a cambio de vivir en su dominio y su marca. https://letterduck.com/pricing/substack |
| **Buttondown** | $0 hasta 100 subs, editor Markdown, API, export CSV | **No en free**: RSS-to-email es add-on de $9/mes (incluido desde Basic $9/mes hasta 1.000) | Sí | Suscripciones de pago add-on $9; «sponsorships» en el nivel $29 | Es la mejor casa dev (Markdown/API/CLI) pero el free se agota a los 100 y todo lo útil cuesta: hoy viola «sin gastar». Candidata cuando haya ingreso. https://newsletterpricing.com/guides/buttondown-free-plan/ |
| **MailerLite** | $0 hasta 250 subs / 2.500 emails/mes (recortado en 2026 desde 500/12.000), 3 automatizaciones | No: RSS campaigns desde Comfort ($12/mes a 500 subs) | Sí | Producto digital en free (1) | Techo bajo; a 250 subs el digest semanal ya consume 1.000 emails/mes. https://support.mailerlite.com/en/articles/15457810-free-plan-update-what-you-need-to-know |
| **Brevo** | $0, hasta 100.000 contactos guardados, **300 emails/día** | Integración RSS declarada en comparativas; verificar plan antes de registrar | Sí | — | A >300 subs el digest tarda días en llegar a todos (requeue manual); logo Brevo en free. https://www.creatormailstack.com/comparisons/mailerlite-vs-brevo |
| **GitHub Releases/Watch** | $0, sin cuenta nueva | N/A: quien hace Watch→Releases recibe email de GitHub | No hay lista: es audiencia de GitHub | Ninguna directa; alimenta stars/donaciones/sponsor | Solo llega a quien ya está en GitHub; pero es el canal donde FreeQuota ya vive y cuesta cero mantener (release semanal = digest). |
| **Telegram (canal)** | $0 | Vía bot propio o puente tipo follow.it | No | Sponsor directo en el canal cuando haya audiencia | Otra cuenta que crear/mantener; audiencia distinta de la dev-email. Ya estaba en `AUDIT-MISSING.md` como idea. |

### Lectura para FreeQuota (opciones, decide Alain)

- **A. Puente inmediato $0 — follow.it sobre un `digest.xml` semanal.**
  Pros: cero trabajo semanal una vez generado el digest, seguidores
  ilimitados, multi-canal. Contras: ads de follow.it en el email (compiten
  con tu futuro sponsor y con la imagen «verificado sin humo») y lista no
  exportable en free: cada suscriptor ganado ahí es difícil de mudar.
  Solo tiene sentido como puente con fecha de salida, no como casa.
- **B. Casa $0 con envío manual — Kit free (10.000) o Substack (ilimitado).**
  Pros: lista propia exportable desde el día 1, techo alto, formularios y
  tags (Kit) o descubrimiento (Substack). Contras: pegar el digest a mano
  cada semana (minutos si el digest se genera en Markdown), branding de la
  plataforma, y todo cobro de plataforma va por Stripe (ver §5).
  Kit encaja mejor con audiencia dev y con segmentar por categoría después;
  Substack encaja mejor si se prioriza descubrimiento sobre control.
- **C. Sin email todavía — RSS arreglado + GitHub Release semanal.**
  Pros: cero cuentas nuevas, cero riesgo de lista cautiva, el release es el
  digest y GitHub manda el email a los watchers. Contras: no se construye
  lista propia, que es el activo que un sponsor paga; cada semana sin
  captura es audiencia que se pierde cuando haya tráfico.
- **D. beehiiv free por la red de recomendaciones.** Pros: crecimiento
  cruzado real desde 0 y web incluida. Contras: techo 2.500 y el primer
  plan útil cuesta $49–59/mes, el salto más caro; Ad Network fuera del
  free. Solo si el descubrimiento manda sobre el coste futuro.

Recomendación de este informe: **C ahora mismo (arreglar feed + release
semanal) y B (Kit) en cuanto Alain dé el sí a crear la cuenta**, con el
formulario en home, `/changes/` y fichas. follow.it (A) solo si se quiere
email automático sin tocar nada y aceptando ads ajenos y lista cautiva.
Buttondown queda como destino natural cuando el primer ingreso cubra
$9/mes, porque su RSS→email + API elimina el pegado manual.

Nota de entregabilidad: el sitio vive en `freequota.pages.dev`, sin dominio
propio, así que no se puede configurar SPF/DKIM/DMARC propios. En free se
envía desde el dominio de la plataforma: funciona, pero la reputación es
prestada y migrar de proveedor cambia el remitente. Es otro motivo para que
la lista sea exportable (opción B) y para no prometer a un sponsor métricas
de apertura que aún no existen. También verificar antes del registro qué
dirección postal exige cada proveedor en el pie del email (requisito legal
tipo CAN-SPAM en varias plataformas): no se debe inventar una identidad ni
una dirección; si el proveedor no ofrece alternativa, esa opción queda
descartada por ese motivo concreto y se pasa a la siguiente.

## 4. Sponsor en el digest: cuánto vale y cuándo venderlo

Benchmarks públicos 2026 para newsletters dev/técnicas (rangos de mercado,
no garantías): CPM $25–60 por slot primario según Newsletrix
(https://newsletrix.com/blog/newsletter-sponsorship-pricing-guide), $60–150
según sponsorships.ai (https://sponsorships.ai/newsletter-sponsorships), y
rate cards reales de newsletters dev pequeñas: $200–500 por issue a
5.000–10.000 subs (https://www.studio1hq.com/blog/developer-newsletter-sponsorships).
Con el rango conservador $25–60 CPM sobre suscriptores:

| Suscriptores | Valor por issue (1 slot primario) | 4 issues/mes |
|---|---|---|
| 100 | $2,50–6 | $10–24 |
| 500 | $12,50–30 | $50–120 |
| 1.000 | $25–60 | $100–240 |
| 2.500 | $62–150 | $250–600 |
| 5.000 | $125–300 | $500–1.200 |

Lectura honesta contra el estado actual (52 pageviews, 0 subs):

1. **Hoy el slot vale $0** y venderlo como inventario sería humo. Su primer
   uso es como **extra founding dentro del sponsor existente de
   29 USDT/30 días**: «logo en el sitio + mención etiquetada en los 4
   digests del mes + enlace permanente en el archivo de digests». Eso
   arregla en parte el problema del informe 08 (entregable indefinido) sin
   inventar audiencia: se vende presencia temprana, no impresiones.
2. **Umbral para precio separado: ~500–1.000 suscriptores con aperturas
   medidas.** Ahí un slot semanal a $25–60/issue ya supera al sponsor web
   actual. Antes de eso, cualquier precio separado obliga a explicar por
   qué un email a 80 personas cuesta lo mismo que el sitio entero.
3. **Formato que no quema la lista**: 1 solo slot por digest, arriba o tras
   la sección de cortes, máximo ~50 palabras + enlace, etiquetado
   «Sponsored» de forma visible, y el sponsor nunca aparece dentro de la
   lista de cambios ni altera qué cambios entran ni su orden. Esa cláusula
   ya existe en `/sponsor/` y `/methodology/`; extenderla al digest por
   escrito es parte del entregable.
4. **Quién compraría**: los mismos prospectos del sponsor web (servicios
   listados con free tier que quieren devs que comparan límites), con un
   argumento mejor: el lector del digest está activamente buscando
   alternativas porque su servicio actual recortó. Ese intent es el que
   justifica CPM dev y no CPM genérico.
5. **Medición mínima antes de cobrar por issue**: suscriptores, aperturas y
   clics del slot por envío (la plataforma los da; en Kit/beehiiv/Substack
   sí, en follow.it free probablemente no). Sin esos tres números no hay
   renovación, solo una primera venta por simpatía.

## 5. Cobro: qué encaja con las reglas de Alain

- **Sponsor directo en el digest: encaja.** Se cobra igual que el sponsor
  web, 29 USDT BEP-20 (o el precio que se fije por issue), sin plataforma
  de por medio, sin KYC de documento/selfie, y el entregable es texto en un
  email que FreeQuota ya envía. Es la única vía de newsletter que hoy
  cumple «cripto/USDT, sin KYC» sin verificar nada más.
- **Ad Network de beehiiv / recomendaciones pagadas / suscripciones de
  pago de plataforma: cobro vía Stripe (Express en beehiiv).** Eso implica
  cuenta Stripe con sus requisitos de identidad/banco y no es USDT. No se
  descarta por país — se constata la mecánica: antes de contar con ese
  ingreso hay que verificar si Alain puede abrir y cobrar por esa vía sin
  documento/selfie y sin datos falsos. Si no, esas funciones son decoración
  en la tabla de precios y la monetización real sigue siendo sponsor
  directo + donaciones.
- **Newsletter de pago para lectores (alertas por servicio, «my stack»)**:
  no ahora. Con 0 suscriptores gratuitos, un muro de pago no convierte; y
  cobrarlo en USDT manual no escala (altas/bajas a mano). Queda como
  opción futura si la lista crece y aparece demanda de alertas por
  servicio concreto; el digest general debe seguir gratis porque es el
  inventario sponsor y el motor de retorno al sitio.
- **Afiliados dentro del digest**: solo con enlace etiquetado y solo si el
  programa paga en cripto/tarjeta regalo sin KYC, verificando la mecánica
  antes (regla general del proyecto). Un afiliado mal elegido dentro de un
  digest de «recortes verificados» daña justo la confianza que se vende.

## 6. Secuencia propuesta (impacto/esfuerzo, sin gastar)

| # | Paso | Esfuerzo | Impacto | Necesita sí de Alain |
|---|---|---|---|---|
| 1 | Arreglar el feed: GUID único por item, separar fecha efectiva de fecha de publicación (nada futuro en `pubDate`), añadir `<category>` | Bajo (generador) | Desbloquea cualquier puente sin perder items | Sí: es código |
| 2 | Campo severidad en `changes.json` al confirmar cambios; generar página de digest semanal + `digest.xml` (1 item/semana) desde los confirmados | Medio | Convierte el bot en producto enviable; archivo indexable | Sí: código + cadencia |
| 3 | Autodiscovery RSS en la home + enlace RSS/digest en nav, README y `/changes/` | Bajo | Captura lectores RSS que hoy no encuentran el feed | Sí: código |
| 4 | GitHub Release semanal con el digest (Watch→Releases = email gratis) | Bajo, recurrente | Primer canal de alerta sin cuentas nuevas | Sí: publicar |
| 5 | Cuenta Kit free (o la opción que elija Alain) + formulario en home/`/changes/`/fichas, doble opt-in | Medio | Lista propia exportable, activo sponsor | **Sí: registro** (verificar dirección postal y términos antes) |
| 6 | Redefinir sponsor 29 USDT incluyendo mención en 4 digests + archivo, con cláusula de independencia extendida | Bajo (texto) | Entregable vendible sin inventar audiencia | Sí: texto/precio |
| 7 | A 500–1.000 subs medidos: slot digest con precio por issue según CPM §4 y reporte de aperturas/clics | Bajo | Primer ingreso recurrente plausible | Sí: precio y contacto |
| 8 | Con primer ingreso: Buttondown $9/mes (RSS→email + API) o seguir manual si la lista es pequeña | Bajo | Elimina pegado manual | Sí: gastar |

Qué **no** hacer: email diario por cambio, enviar flags sin confirmar,
popup agresivo de captura (quema la confianza dev y con 52 pageviews no
hay volumen que lo justifique), comprar suscriptores, prometer a un sponsor
aperturas que no se han medido, ni registrarse en varias plataformas a la
vez dispersando la lista.

## 7. Riesgos y límites de este análisis

- Precios y límites de plataformas leídos vía buscador el 2026-12-22, no en
  cuentas reales (sin registro por orden). Verificar en la página oficial
  del proveedor elegido antes de crear la cuenta, en especial: RSS en
  Brevo free, exportación en follow.it free y requisito de dirección postal.
- Los CPM son rangos de mercado US 2026 de terceros; una lista pequeña y
  nueva suele cobrar por debajo o no cobrar hasta tener aperturas
  demostradas. La tabla del §4 es techo orientativo, no previsión.
- Sin tráfico no hay lista: el digest retiene y monetiza audiencia que
  otros frentes (SEO, GitHub, lanzamiento) tienen que traer primero. Este
  frente no sustituye al de tráfico; lo convierte en activo.
- La cadencia semanal es un compromiso público: si una semana no hay
  cambios confirmados, el digest debe decirlo en una línea o no salir,
  pero no rellenarse con ruido del bot.
