# 08 — Auditoría de la oferta sponsor `/sponsor/` (29 USDT / 30 días, founding)

Fecha: 2026-12-22 · Alcance: precio, entregables, prueba social/tráfico, fricción de checkout.
Método: lectura de `site/sponsor/index.html`, su generador (`scripts/gen_pages.py:934-958`),
home (`site/index.html`), README, `.github/` (FUNDING + plantillas), worker de donaciones
(`worker/src/index.js`) y `data/monetizacion/PIZARRA.md`. Sin tocar código, sin contactar a nadie.

## Veredicto en una línea

El precio no es el problema principal: **se cobra 29 USDT por una «colocación patrocinada»
que no está definida en ninguna parte** (ni dónde, ni qué formato, ni cuándo empieza, ni
cuántos slots hay), sin ninguna cifra de audiencia que la respalde, y el checkout pide pagar
un activo irreversible antes de que exista confirmación de aceptación. Tal como está, un
comprador serio no puede evaluar qué compra; bajar el precio no arregla eso.

## 1. Evidencia: qué dice hoy la página

| Elemento | Estado actual | Fuente |
|---|---|---|
| Precio | 29 USDT / 30 días, «founding» | `site/sponsor/index.html`, meta description incluida |
| Entregable | Solo «sponsored placement is always clearly labelled». Nada más. | idem |
| Slot en el sitio | **No existe**: ni en home, ni en `app.js`, ni en CSS, ni en el generador hay hueco de sponsor (búsqueda `sponsored/sponsor-slot`: 0 resultados fuera del texto de la propia página) | grep repo |
| Prueba | «628 servicios verificados, bot diario». Cero cifras de tráfico, audiencia, stars o sponsors previos | página `/sponsor/` |
| Tráfico real | 52 pageviews (periodo sin especificar) y 0 donaciones | `PIZARRA.md` |
| Checkout | 1) abrir issue público en GitHub, 2) enviar 29 USDT BEP-20 a la misma dirección de donaciones | página `/sponsor/` |
| Confirmación | No se pide tx hash, no hay plazo de respuesta, ni de publicación, ni recibo/factura | idem |
| Descubribilidad | Solo footer de páginas generadas + enlace en `/about/` («sponsor the radar», nombre viejo). La home no enlaza a `/sponsor/` (su nav «♥ Support» va a `#support`, donaciones) y el README tampoco menciona sponsorship (solo donaciones) | `site/index.html`, `README.md:22-24`, `gen_pages.py:932` |
| Plantilla de issue | Solo existe `free-tier-change.md`; quien abre el issue de sponsor cae en el selector genérico sin guía | `.github/ISSUE_TEMPLATE/` |
| FUNDING.yml | Apunta a `/#support` (donaciones), no a `/sponsor/` | `.github/FUNDING.yml` |

Lo que la página sí hace bien y hay que conservar: la cláusula de independencia
(«paid placement never affects ranking… does not buy inclusion») es clara, está repetida en
`/methodology/` y es exactamente lo que un sponsor legítimo quiere ver para no parecer que
compra ranking. Eso es un activo de confianza, no un obstáculo.

## 2. Precio: 29 USDT/30 días

- 29/30 ≈ **0,97 USDT/día**. Como cifra absoluta es un ticket bajo para una empresa.
- Contra CPM de mercado: EthicalAds publica para audiencia AI/ML 4,60 USD CPM
  (3,10 «all developers») con mínimo de compra de 1.000 USD
  (https://www.ethicalads.io/advertisers/pricing/). A ese CPM, 29 USD equivaldrían a
  ~6.300 impresiones. Con 52 pageviews registradas (periodo desconocido, y esa
  indeterminación ya es parte del problema de prueba), **la oferta no se puede vender como
  impresiones**: si esas 52 fueran mensuales, el CPM implícito sería ~558 USD, indefendible.
  Lo que se vende a este tamaño es otra cosa: apoyo founding, presencia temprana en un
  activo que crece, enlace permanente en `/sponsor/`, buena voluntad en la comunidad dev.
  La página debe decirlo así en vez de dejar que el comprador haga la cuenta de CPM y se vaya.
- Contra directorios pequeños comparables (precios *pedidos*, no necesariamente cobrados;
  leídos 2026-12-22 vía buscador):
  - ChatDevelopers (1.025 listados, 2.300+ visitas/30 días declaradas): 19/39/79 USD/mes
    por niveles con tarjeta mayor, newsletter y conteo de clics en el nivel alto
    (https://www.gappsy.com/directories/chatdeveloperscom/).
  - BoilerplateHub: Spotlight 39 USD/mes (1 spot, badge, categoría+comparativas, shoutout),
    Brand card 79 USD/mes (home + categorías) (https://www.gappsy.com/directories/boilerplatehub/).
  - StackDrop (sin tráfico medido aún, <5k únicos/mes): 99 USD/mes slot en página de caso
    de uso, 249 USD/mes home, con garantía «si <5 clics, mes siguiente gratis» y escalera
    de precios por tramo de tráfico publicada (https://stackdrop.ai/sponsor/).
  - Clelp (directorio AI/MCP): founding slot único en home, 150–300 USD/mes según posición,
    texto+enlace sin scripts (https://clelp.ai/advertise).
- Lectura: 29 está en el extremo bajo de lo que directorios igual de pequeños *piden*, pero
  todos ellos definen el slot al detalle (dónde, formato, exclusividad, extras). La
  diferencia no es el número, es la definición. Opciones (decide Alain):
  - **A. Mantener 29 founding con slot definido** (recomendada abajo): precio de entrada
    creíble para el primer sponsor; el «founding» se justifica con precio bloqueado al renovar.
  - **B. Dos niveles** (p. ej. 29 categoría / 79 home): más ingreso potencial, pero con
    52 pageviews dos niveles sin prueba pueden sonar a humo; exige definir dos slots.
  - **C. Bajar a 9–15**: no recomendado como arreglo principal; el bloqueo es definición y
    confianza, no 14 USDT, y un precio demasiado bajo en B2B también genera desconfianza.
  - **D. Subir a 49–99 con garantía** (tipo StackDrop: si no hay X clics, extensión gratis):
    viable solo si se promete y se mide clics; hoy no hay tracking de clics salientes del
    sponsor (hay `/api/event` y `/api/stats` en el worker, pero nada de outbound sponsor).

## 3. Entregables: el hueco central

Preguntas que un comprador hace y la página no responde ninguna:

1. ¿Dónde aparece? ¿Home, categoría, páginas de servicio, README, RSS, `/sponsor/`?
2. ¿Qué formato? ¿Logo, nombre, una línea, enlace? ¿Cuántos caracteres? ¿Quién lo redacta?
3. ¿Exclusividad? ¿Cuántos sponsors simultáneos? ¿«Founding» cuántos son y hasta cuándo?
4. ¿Cuándo empieza el reloj: al pagar o al publicar? ¿En cuánto tiempo se publica?
5. ¿Renovación a qué precio? ¿El founding bloquea precio? ¿Se puede reservar meses?
6. ¿Reporte al final (impresiones/clics)? ¿Enlace con `rel="sponsored"` y UTM propio?
7. ¿Qué pasa si el servicio no encaja o es rechazado *después* de pagar? ¿Reembolso?
8. ¿Categorías excluidas (apuestas, cripto-esquemas, etc.)? ¿Retirada anticipada?

Nota técnica para definir el formato: la CSP del sitio (`gen_pages.py:997`) limita
`img-src` a `'self' data:` + Google + worker, así que un logo externo del sponsor **no
cargaría**; el formato viable sin tocar CSP es texto+enlace, o logo autoalojado en el repo.
Texto+enlace además es lo que hacen Clelp/StackDrop y encaja con «sin scripts de terceros».

Paquete concreto propuesto para decidir (no aplicado; necesita sí):

> **Founding sponsor — 29 USDT / 30 días.** Una tarjeta de texto etiquetada «Sponsored»
> (nombre + una línea de hasta 90 caracteres + enlace con `rel="sponsored noopener"` y UTM
> del sponsor) en la home sobre la parrilla de servicios, más mención permanente en
> `/sponsor/` como founding sponsor. Máximo 3 sponsors founding simultáneos; si hay varios,
> rotan en orden de llegada. El periodo empieza el día de publicación, no el del pago;
> publicación en ≤48 h tras confirmar pago y recibir nombre/línea/URL. Renovación founding
> al mismo precio mientras no se interrumpa. No afecta ranking, inclusión ni verificación.
> Si el sponsor no encaja con el directorio, se le dice **antes** de que pague.

Variantes a elegir: añadir mención en README de GitHub (alto valor percibido, coste cero,
pero mezcla sponsor con dataset MIT: decidir), slot por categoría en vez de home, o
extensión gratis si clics < X (exige medir clics primero).

## 4. Prueba (proof): hoy se vende oferta, no demanda

- La página prueba **suministro** (628 servicios, 462 con free tier, bot diario, metodología)
  pero nada de **demanda**: ni pageviews/mes, ni únicos, ni stars de GitHub, ni suscriptores
  RSS, ni ejemplos de cómo se verá la tarjeta, ni sponsor anterior.
- Con cifras pequeñas, la jugada honesta es la de StackDrop: «aún no medimos un mes completo;
  por eso el precio founding es bajo y queda bloqueado». Eso convierte la debilidad en la
  razón del precio, en vez de esconderla. Inventar o inflar cifras: prohibido por las reglas
  del proyecto y además innecesario a 29 USDT.
- Prueba barata y real disponible ya: nº de páginas indexables (683 URLs en sitemap),
  628 fichas verificadas contra página oficial con fecha, bot diario, dataset MIT reutilizable,
  metodología pública. Todo eso ya existe; falta presentarlo como media-kit mínimo con fecha
  («cifras a 2026-12-22») y actualizarlo cuando haya un mes de analytics.
- Mockup de la tarjeta «Sponsored» tal como se verá: hoy el comprador compra a ciegas.
  Un ejemplo estático en la propia página (marcado «Example») elimina esa incertidumbre.

## 5. Fricción de checkout, paso a paso

Recorrido actual de un interesado:

1. Encuentra `/sponsor/` solo si baja al footer (la home no lo enlaza).
2. Lee la oferta y no sabe qué compra (sección 3).
3. Debe tener cuenta de GitHub, loguearse y abrir un **issue público** — expone su intención
   comercial a competidores — sin plantilla que le pida los datos necesarios (servicio, URL,
   línea de texto, tx hash). No hay email ni formulario alternativo.
4. No sabe si debe esperar aceptación antes de pagar: el texto dice «open an issue… then
   send», sin confirmación intermedia. Si paga y luego no encaja, el USDT es irreversible y
   no hay política de reembolso escrita. Este es el riesgo de confianza mayor del flujo.
5. Pago: solo USDT en **BNB Smart Chain (BEP-20)**. Quien tenga USDT en Tron/Ethereum o
   USDC debe convertir/mover fondos y además tener BNB para gas si paga desde wallet propia,
   o asumir la comisión de retiro de su exchange (que puede hacer que lleguen <29 exactos;
   la página no dice si se acepta «29 enviados» o «29 recibidos»).
6. La dirección se copia a mano: en `/sponsor/` no hay botón «Copy address» ni QR, a
   diferencia de la home, que sí tiene copiar dirección/importe y pledge con importe exacto.
7. Es la **misma dirección que donaciones**, y el bloque reutilizado dice literalmente
   «Donations in USDT…» en plena página de sponsor: confunde si está donando o comprando, y
   mezcla contabilidad sponsor/donación. Tampoco se usa el sistema de pledge/importe exacto
   del worker (`/api/pledge`, decimales identificativos, claim por tx hash) que ya existe
   para donaciones y serviría para identificar el pago del sponsor sin ambigüedad.
8. Tras enviar: nadie le pide el tx hash, no hay plazo de confirmación ni de publicación,
   ni recibo. Queda esperando a que alguien mire la wallet y el issue.

Cada paso por separado es menor; sumados, el flujo pide cuenta pública + cripto en una red
concreta + pago irreversible a ciegas. Para 29 USDT, la fricción debe ser casi cero.

## 6. Arreglos seguros (sin cambiar la oferta; aplicables con un sí general)

No cambian precio, entregable ni condiciones; solo quitan confusión y fricción:

1. En `/sponsor/`, el bloque de pago deja de decir «Donations in USDT…» y dice
   «Sponsorship payment — 29 USDT on BNB Smart Chain (BEP-20) only:» (hoy reutiliza
   `donation_block`, `gen_pages.py:862-867,956`).
2. Añadir botón «Copy address» (y «Copy amount: 29») reutilizando el patrón ya probado de
   la home (`site/index.html:86-89`, `site/app.js:1095`).
3. Enlazar `/sponsor/` desde la sección `#support` de la home («Businesses: sponsor
   FreeQuota →») y desde el README junto a donaciones; corregir «sponsor the radar» →
   «sponsor FreeQuota» en `/about/` (`gen_pages.py:932`).
4. Enlace de issue pre-rellenado (título/cuerpo por URL: servicio, URL, línea propuesta,
   «aún no he pagado») o plantilla `.github/ISSUE_TEMPLATE/sponsor.md`; hoy solo existe la
   de cambios de free tier.
5. Añadir a la página el aviso explícito «Do not send payment until we confirm your slot
   in the issue» — protege al comprador y a Alain; es texto, no cambia la oferta.
6. Bloque «Example» con el aspecto de la tarjeta Sponsored y media-kit mínimo con cifras
   reales fechadas (628/462, 683 URLs, bot diario, MIT), sin inventar tráfico.
7. FAQ corta: ¿afecta al ranking? No. ¿Puedo patrocinar si mi servicio no está listado?
   (respuesta según regla actual: sponsorship no compra inclusión). ¿Qué red/token exactos?
   ¿Qué pasa tras pagar y en qué plazo se publica? (plazo = decisión, ver §7).

## 7. Necesita sí de Alain (decisiones de oferta, no de texto)

1. **Definir el slot** (paquete de §3 o variante): ubicación, formato texto/enlace,
   máx. de sponsors simultáneos, rotación, mención en README sí/no.
2. **Precio y founding**: mantener 29 (opción A) u otra de §2; cuántos founding y hasta
   cuándo; precio de renovación bloqueado sí/no; reserva multi-mes sí/no.
3. **Orden seguro de compra**: confirmar aceptación en el issue antes del pago (recomendado)
   y política si se rechaza tras pagar / retirada anticipada / categorías excluidas.
4. **Redes de cobro**: seguir solo BEP-20 o añadir otras redes que Alain ya controla
   (cada dirección nueva debe confirmarla él antes de publicarse; verificar también que la
   dirección actual publicada es la wallet que quiere seguir usando para cobros).
   Aclarar «29 enviados vs 29 recibidos» ante comisiones de exchange.
5. **Identificación del pago**: reutilizar pledge/importe exacto del worker para sponsors
   o pedir tx hash en el issue (ambos ya existen para donaciones; es conectar, no crear).
6. **Plazos prometidos**: respuesta al issue y publicación tras pago (p. ej. 48 h), y
   reporte final de clics/impresiones sí/no (si sí, antes hay que medir clics salientes).
7. **Canal de contacto alternativo** a GitHub público (email u otro) si quiere captar
   empresas que no abran issues; sin canal nuevo, asumir que el issue es el único camino.
8. **Garantía founding** tipo extensión gratis si clics < X: solo si se decide medir.

## 8. Texto borrador listo para pegar (si se aprueba el paquete de §3)

> ## Founding sponsorship — 29 USDT / 30 days
> One labelled **Sponsored** text card on the homepage (your name, one line up to
> 90 characters, and a link), plus a permanent mention here as a founding sponsor.
> At most 3 founding sponsors at a time. Your 30 days start on the day the card goes
> live — within 48 hours of confirmed payment — not on the day you pay. Founding
> sponsors renew at the same 29 USDT while they stay subscribed.
>
> FreeQuota tracks 628 AI and developer services (462 with a real free tier), each
> verified against its official page and re-checked daily by a bot. We are early and
> traffic is still small — that is exactly why founding sponsorship is 29 USDT and
> why the price stays locked for founding sponsors. Figures as of 2026-12-22.
>
> Sponsorship never affects ranking, inclusion, recorded limits or verification.
> A service is listed only if it belongs in the dataset and can be verified against
> an official page.
>
> ## How to sponsor
> 1. Open a GitHub issue with your service name, URL and the one line you want shown.
>    **Do not pay yet** — we confirm your slot and that your service fits first.
> 2. After confirmation, send exactly 29 USDT on BNB Smart Chain (BEP-20) to the
>    address below and paste the transaction hash in the issue.
> 3. Your card goes live within 48 hours and runs for 30 days from that day.

## 9. Cómo saber si funcionó

- Issues de sponsor abiertos / mes y conversión issue→pago (hoy: sin datos, 0 sponsors).
- Clics salientes de la tarjeta (requiere tracking; §7.6) y pageviews de `/sponsor/`
  (el worker ya registra pageviews por ruta vía `/api/event`).
- Tiempo issue→confirmación→publicación contra el plazo prometido.
- Renovaciones founding al día 30: la señal real de que el slot vale 29.

## Resumen para la pizarra

Oferta sponsor: precio 29 en rango bajo de comparables pequeños (19–99 pedidos), pero
entregable indefinido (no existe ni el slot), cero prueba de audiencia (52 pageviews,
periodo sin especificar) y checkout con pago irreversible antes de aceptación, issue
público sin plantilla, solo BEP-20, misma dirección/texto que donaciones y sin copiar
dirección. Arreglo: definir paquete (tarjeta texto home + mención founding, máx. 3,
30 días desde publicación, renovación bloqueada), venderlo como founding temprano con
cifras honestas fechadas, confirmar antes de cobrar e identificar el pago con el pledge
ya existente. §6 = arreglos seguros de texto/fricción; §7 = decisiones que necesitan sí.
