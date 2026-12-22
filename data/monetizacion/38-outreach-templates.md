# 38 — Plantillas de outreach: sponsor, badge y afiliación (solo borradores)

Revisor de monetización 38/50 · 2026-12-22 · **Draft only: no se ha contactado
a nadie.** Sin código, sin gasto, sin envío. Todo uso futuro necesita el sí
expreso de Alain, destinatario a destinatario.

## Estado verificado del que parten las plantillas

- FreeQuota: 628 servicios, 462 con free tier real, 166 sin free tier
  (README y `/about/`); bot diario sobre páginas oficiales donde puede
  obtenerlas. Tráfico registrado en la pizarra: 52 pageviews, **sin periodo
  especificado** — ninguna plantilla puede decir «al mes» ni prometer
  impresiones, clics o conversiones.
- `/sponsor/` ya anuncia «founding sponsorship: 29 USDT for 30 days», pago
  USDT en BNB Smart Chain (BEP-20), placement etiquetado y «paid placement
  never affects ranking», alta abriendo un issue de GitHub. **Pero no define
  dónde aparece el patrocinador** (ver informes 08 y 10): hasta que Alain
  apruebe la definición del slot, la plantilla de sponsor lleva ese hueco
  como `[SLOT DEFINITION — fill only after approval]` y no debe enviarse
  prometiendo superficies concretas.
- `/badge/` ya existe y es gratis: badge estático y badge vivo por servicio
  (muestra fecha de verificación o se pone rojo si el free tier desaparece),
  enlazando a la ficha. La página dice «tracks 627 services», cifra ya
  desactualizada frente a 628: corregirla es trabajo de código fuera de esta
  tarea, pero ninguna plantilla debe copiar el 627.
- No hay afiliación declarada en el sitio ni en el README (búsqueda
  affiliate/afiliado: sin resultados en la superficie pública). Las
  plantillas de afiliación son para *preguntar* si existe programa y bajo qué
  términos, no para afirmar que FreeQuota ya participa en ninguno. El dataset
  no contiene programas de afiliados ni contactos comerciales (informe 09):
  cada destinatario y cada programa hay que verificarlos caso a caso antes
  de cualquier envío.

## Reglas que toda plantilla lleva dentro (no negociables)

1. **Disclosure antes que venta.** Sponsor = «Sponsored / Patrocinado» junto
   al nombre, antes del clic, sin eufemismos (nada de Featured, Partner,
   Recommended). Afiliado = «Affiliate link» visible junto al enlace, antes
   del clic. Son dos etiquetas distintas y nunca se disfrazan la una de la
   otra; si un servicio es ambas cosas, lleva ambas.
2. **El dinero no compra el dato.** Ninguna plantilla ofrece ni insinúa
   posición en listas, inclusión en el dataset, cambio de límites, quitar el
   estado «sin free tier», verificación más suave, vista previa, veto, ni
   enlace dofollow. El enlace pagado/afiliado va con
   `rel="sponsored nofollow noopener"`.
3. **El enlace de fuente nunca es el enlace que paga.** La ficha sigue
   enlazando la página oficial como fuente de verificación, sin tracking de
   afiliado. Si hay afiliación, es un CTA separado y etiquetado; mezclarlos
   destruye la prueba de que el límite se leyó en la fuente oficial.
4. **Badge sin cuerdas.** Es gratis, no exige enlace de vuelta como
   condición, no es un aval («verified» = límites comprobados contra la
   página oficial en una fecha, no «recomendado»), y solo lo pueden lucir
   servicios con free tier real verificado. Un servicio sin free tier o solo
   con trial no recibe invitación de badge.
5. **Honestidad de métricas.** Solo cifras comprobables con fecha y periodo.
   Hoy: 628/462 servicios y tráfico pequeño sin periodo registrado. La frase
   honesta es «founding sponsorship of a small, growing directory», no ROI.
6. **Identidad real y salida fácil.** Firma con el nombre público que Alain
   apruebe (`[SIGNATURE]`; el trabajo público va firmado zorvanx), un solo
   follow-up, línea de opt-out («reply 'no' and I won't write again»), asunto
   que no engaña, contacto solo por canales comerciales públicos del
   destinatario. Nada de envíos masivos, nada de abrir issues/PRs en repos
   ajenos para vender, nada de IA encubierta donde el canal la prohíba: si
   el canal exige declarar asistencia de IA, se declara o no se usa.
7. **Cobro confirmado por escrito antes de revelar/entregar.** Para sponsor:
   importe, red exacta (USDT, BNB Smart Chain BEP-20), qué recibe y qué no,
   antes del pago. Para afiliación: método y red de cobro, mínimo de retiro,
   y si exige KYC con documento/selfie — si lo exige o solo paga por vías
   que Alain no puede cobrar, se declina con la plantilla 10, sin discutir.

## Campos de personalización (rellenar desde el dataset, verificar el día del envío)

`[SERVICE]`, `[CATEGORY]`, `[LISTING_URL]` (https://freequota.pages.dev/services/<id>/),
`[VERIFIED_LIMIT]` (el límite tal como figura en la ficha), `[CARD_STATUS]`
(no card / card required / not stated), `[LAST_VERIFIED]`, `[CONTACT_NAME]`
(solo si es público), `[SIGNATURE]`. Si un campo no se puede verificar ese
día, la plantilla no sale: un outreach con el límite mal copiado quema el
único activo que se vende, que es la exactitud.

---

## 1. Sponsor — correo frío (indie/mediano con free tier + plan de pago)

Asunto: `Founding sponsor slot on FreeQuota — [SERVICE] is listed`

> Hi [CONTACT_NAME / team],
>
> I maintain FreeQuota (freequota.pages.dev), a verified directory of free
> tiers for AI and developer services: 628 services tracked, 462 with a real
> free tier, each checked against its official pricing page and re-checked
> daily by a bot where the page can be fetched. [SERVICE] is listed under
> [CATEGORY] with [VERIFIED_LIMIT] ([CARD_STATUS], last verified
> [LAST_VERIFIED]): [LISTING_URL]
>
> I'm opening one founding sponsor slot: 29 USDT for 30 days. What it is:
> [SLOT DEFINITION — fill only after approval]. It is labelled "Sponsored"
> next to your name, and the link carries rel="sponsored nofollow".
>
> What it is not, so there's no misunderstanding later: it does not change
> your position in any list, your recorded limits, your free-tier status or
> how you're verified. If your free tier changes during the month, the
> listing says so, same as everyone else's. Sponsorship also doesn't buy
> inclusion — you're listed because you belong in the dataset.
>
> Honest scale: traffic is small and growing (52 pageviews recorded so far),
> so this is a founding sponsorship of a niche directory people read while
> comparing limits before choosing a stack — not an ad buy with impression
> guarantees. The price is set for that scale, and the founding sponsor is
> recorded permanently on the sponsor page.
>
> Details: https://freequota.pages.dev/sponsor/ — if it's a fit, reply here
> and I'll confirm the exact terms in writing before any payment. If not,
> reply "no" and I won't write again.
>
> [SIGNATURE], maintainer of FreeQuota

Variante si el servicio **no tiene free tier** (segmento delicado del
informe 09; usar solo si Alain decide aceptar ese dinero): añadir tras el
segundo párrafo, sin suavizar nada:

> Your listing currently records no free tier ([TRIAL_DETAIL]), and that
> stays exactly as it is if you sponsor — the sponsored block would say so
> too ("Sponsored — no free tier, [TRIAL_DETAIL]"). If that transparency
> doesn't work for you, sponsorship isn't a fit, and that's fine.

## 2. Sponsor — versión corta (formulario de contacto / DM donde esté permitido)

> Hi — I maintain FreeQuota, a verified free-tier directory (628 AI/dev
> services, limits checked against official pages). [SERVICE] is listed:
> [LISTING_URL]. I'm opening one founding sponsor slot, 29 USDT/30 days,
> clearly labelled "Sponsored"; it never affects ranking, limits or
> verification. Traffic is small, so it's founding support at a founding
> price, not an impressions buy. Details: freequota.pages.dev/sponsor/.
> Worth a look, or should I not write again? — [SIGNATURE]

## 3. Sponsor — follow-up único y cierre

Follow-up (un solo envío, ~7 días después, mismo hilo):

> Hi [CONTACT_NAME] — one follow-up on the founding sponsor slot for
> [SERVICE] (29 USDT/30 days, labelled "Sponsored", ranking and listing
> untouched, details at freequota.pages.dev/sponsor/). Happy to answer
> questions or confirm terms in writing. If it's not a fit, a "no" is
> enough and I'll close the loop. — [SIGNATURE]

Cierre (solo si respondió «quizá» y luego silencio; si nunca respondió, el
follow-up ya fue el último mensaje):

> Closing the loop on my side — the founding slot stays listed at
> freequota.pages.dev/sponsor/ if [SERVICE] ever wants it, at whatever the
> then-current terms are. Thanks for your time. — [SIGNATURE]

## 4. Sponsor — respuesta a un «me interesa» (términos por escrito)

> Thanks — here are the exact terms before anything is paid:
>
> - Slot: [SLOT DEFINITION], 30 calendar days from publication, not from
>   payment. One sponsor at a time.
> - Label: "Sponsored — paid placement, ranking unchanged" appears before
>   your name; link rel="sponsored nofollow noopener". No dofollow, no
>   position in any list, no change to your listing, limits, free-tier
>   status or verification, no preview or veto of listing changes.
> - Creative: name (≤40 characters), one factual tagline (≤90 characters),
>   one link. Claims are checked against your official page like every
>   listing — if the tagline says "free", it has to be a real free tier, not
>   a trial, and it can't contradict your FreeQuota listing.
> - Price: 29 USDT on BNB Smart Chain (BEP-20) only, to the address on
>   freequota.pages.dev/sponsor/. Send only BEP-20 assets; other networks
>   will be lost. Publication happens after the payment confirms on-chain
>   and the tagline checks out.
> - Report: at the end of the period I'll send aggregate pageviews for the
>   pages carrying the slot (and aggregate slot clicks if counting exists
>   by then). No impression or click guarantees — traffic is small, as
>   stated.
> - If I take the block down early for my own reasons, prorated refund or
>   equivalent extension, your choice. If the tagline turns out to be false
>   and isn't corrected within 48 hours, the block comes down without
>   refund. Your name, slot and dates stay in the public sponsor archive
>   either way.
>
> If that all works, send me the name, tagline and link you'd like, and
> I'll confirm them before you pay anything. If any term is a dealbreaker,
> tell me which — some are fixed by design (label, ranking, verification),
> and I'd rather know now.
>
> [SIGNATURE]

## 5. Badge — invitación a un servicio listado con free tier real

Asunto: `[SERVICE]'s free tier is verified on FreeQuota — free badge if you want it`

> Hi [CONTACT_NAME / team],
>
> [SERVICE] is listed on FreeQuota, a verified directory of free tiers for
> AI and developer services, with [VERIFIED_LIMIT] ([CARD_STATUS], last
> verified [LAST_VERIFIED] against your official pricing page):
> [LISTING_URL]
>
> If it's useful, there's a free "Free tier verified" badge you can put on
> your site or README. The live version shows the verification date — and
> turns red if the free tier ever disappears, which is exactly why it's
> worth showing while it's true. Snippets (Markdown and HTML):
> https://freequota.pages.dev/badge/
>
> No strings: it's free, there's no required link back beyond the badge's
> own link to your listing, and using it doesn't affect your listing or
> position in any way. "Verified" means the limits were checked against
> your official page on that date — it's not an endorsement or a ranking.
>
> Two favours either way: if the listing's limits, card requirement or
> expiry are wrong or outdated, tell me (or open an issue/PR with the
> official page) and I'll fix it; and if you'd rather not hear from me
> again, reply "no".
>
> [SIGNATURE], maintainer of FreeQuota

## 6. Badge — versión corta

> Hi — [SERVICE] is verified on FreeQuota ([VERIFIED_LIMIT], checked
> [LAST_VERIFIED]): [LISTING_URL]. There's a free "Free tier verified"
> badge for your site/README; the live one shows the verification date and
> turns red if the free tier disappears: freequota.pages.dev/badge/. No
> cost, no obligation, no effect on your listing. And if the listing is
> wrong anywhere, tell me and I'll fix it. — [SIGNATURE]

Nota de canal: **no** abrir PRs añadiendo el badge a READMEs ajenos sin
invitación previa; un PR no pedido es spam y pone el badge en el repo de
alguien que no lo eligió. La invitación va por el canal comercial público o,
si el repo tiene un canal explícito de sugerencias, como propuesta breve con
esta plantilla, aceptando el no sin insistir.

## 7. Badge — cuando la ficha puede estar desactualizada (corrección primero)

> Hi [CONTACT_NAME / team] — I maintain FreeQuota, a verified free-tier
> directory. [SERVICE]'s listing shows [VERIFIED_LIMIT] ([CARD_STATUS]),
> last verified [LAST_VERIFIED]: [LISTING_URL]. Before I suggest the free
> "Free tier verified" badge (freequota.pages.dev/badge/), I want the
> listing itself to be right: is that limit still current on your official
> pricing page? If it changed, point me to the page and I'll update the
> listing first — the badge only means something if the data behind it is
> exact. — [SIGNATURE]

## 8. Afiliación — preguntar si existe programa y en qué términos

Asunto: `Does [SERVICE] have an affiliate program? (FreeQuota listing)`

> Hi [CONTACT_NAME / team],
>
> I maintain FreeQuota (freequota.pages.dev), a verified directory of free
> tiers for AI and developer services — 628 services, each checked against
> its official pricing page. [SERVICE] is listed under [CATEGORY]:
> [LISTING_URL]
>
> Does [SERVICE] run an affiliate or referral program open to directories
> like this? If so, could you share the terms: commission and cookie
> window, payout method and network (I can receive USDT; which chains do
> you support?), minimum payout threshold, and whether joining or getting
> paid requires identity documents or a selfie check?
>
> So you know how it would appear: any affiliate link on FreeQuota is
> labelled "Affiliate link — we may earn a commission; ranking unchanged"
> next to the link, before the click, with rel="sponsored nofollow". The
> listing's source link always stays your official page with no affiliate
> tracking, and affiliation never changes position, limits, free-tier
> status or verification. If your program requires undisclosed links,
> dofollow, or favourable placement, it won't be a fit and no hard
> feelings.
>
> If there's no program, a one-line "no" is plenty. Either way, if the
> listing is wrong anywhere, tell me and I'll fix it.
>
> [SIGNATURE], maintainer of FreeQuota

## 9. Afiliación — aceptación y confirmación de términos

> Thanks — confirming in writing before I place any link:
>
> - Program: [COMMISSION], [COOKIE_WINDOW] cookie, payout via
>   [METHOD_AND_NETWORK], minimum threshold [THRESHOLD], no identity
>   document/selfie required to join or withdraw [confirm or correct me].
> - Placement on FreeQuota: a separate call-to-action on [SERVICE]'s
>   listing labelled "Affiliate link — we may earn a commission; ranking
>   unchanged", rel="sponsored nofollow noopener". The official-source
>   link in the listing stays untracked. No position change, no limit or
>   status change, no review or endorsement implied.
> - If [SERVICE] also sponsors FreeQuota at any point, the two are labelled
>   separately ("Sponsored" and "Affiliate link") — neither disguises the
>   other.
> - Either side can end this at any time; if the program terms change
>   (commission, payout method, disclosure rules), tell me before they
>   apply and I'll update or remove the link.
>
> Send me the affiliate link/ID when ready and I'll confirm where it went
> live. — [SIGNATURE]

## 10. Afiliación/sponsor — declinar cuando el término rompe la regla

> Thanks for the details. I can't take that on: [REQUIREMENT — undisclosed
> link / dofollow / top placement / editing the listing / payout only via
> a method I can't receive / identity document or selfie required] is
> exactly what FreeQuota's methodology rules out, and the directory's only
> asset is that readers can trust the labels. Your listing stays as it is,
> verified the same way as everyone else's, and if the terms ever change
> I'm happy to revisit. — [SIGNATURE]

## 11. Objeciones frecuentes (respuestas cortas, sin discutir)

- **«El tráfico es demasiado pequeño.»**
  > It is small — that's why it's priced as founding sponsorship (29 USDT)
  > and why I won't promise impressions. If you need measurable reach,
  > wait until the numbers justify it; the sponsor page will show the
  > current terms whenever that is.
- **«¿Podemos pagar con tarjeta / factura / orden de compra?»**
  > Not today: payment is USDT on BNB Smart Chain (BEP-20) only, confirmed
  > on-chain before publication. I understand that rules us out for some
  > finance processes; I'd rather say so plainly than improvise.
- **«¿Nos pones primeros / enlace dofollow?»**
  > No — the label and rel="sponsored nofollow" are the product. Paid
  > placement never affects ranking; that's written in the methodology
  > and it's what makes the slot worth anything.
- **«Antes de patrocinar, ajusta nuestra ficha.»**
  > Listings change only against the official page, through the same
  > public channel as everyone (issue/PR with the source). If the listing
  > is wrong, I'll fix it today, sponsor or not; if it's right, it stays.
- **«29 USDT es mucho / poco.»**
  > It's the founding price while traffic is small, same for everyone,
  > published on the sponsor page. It gets repriced when the audience
  > grows; founding sponsors stay in the public archive either way.
- **«¿El badge implica que nos recomiendan?»**
  > No. It states the free-tier limits were checked against your official
  > page on a date. It carries no ranking, score or endorsement, and the
  > live badge turns red if the free tier disappears.

## Etiquetas de disclosure canónicas (texto exacto a usar en el sitio)

- Sponsor EN: `Sponsored — paid placement, ranking unchanged`
- Sponsor ES: `Patrocinado — espacio pagado, el orden no cambia`
- Afiliado EN: `Affiliate link — we may earn a commission; ranking unchanged`
- Afiliado ES: `Enlace de afiliado — podemos ganar una comisión; el orden no cambia`
- Ambos a la vez: las dos etiquetas, cada una junto a su enlace. Nunca
  «Partner», «Featured», «Destacado» ni «Recomendado» para algo pagado.

## Checklist interno antes de cualquier envío (cuando Alain lo autorice)

1. Destinatario verificado: servicio real del dataset, no cerrado, contacto
   comercial público, un solo mensaje por empresa y canal.
2. Ficha re-verificada ese día contra la página oficial; campos de
   personalización copiados de la ficha, no de memoria.
3. Badge solo si free tier real vigente; sponsor sin free tier solo si Alain
   aprobó ese segmento; afiliación solo preguntando, nunca afirmando
   participación.
4. Definición del slot aprobada y rellenada en la plantilla 1/4; sin eso,
   la plantilla de sponsor no sale.
5. Cifras con fecha y periodo; nada de «al mes» sin periodo registrado,
   nada de promesas de impresiones/clics/conversiones.
6. Firma aprobada por Alain; opt-out presente; un follow-up máximo;
   registro en una tabla simple (empresa, plantilla, fecha, respuesta,
   términos confirmados) para no escribir dos veces a quien dijo no.
7. Si el canal prohíbe IA sin declarar, se declara o no se usa ese canal.

## Impacto / esfuerzo

- Impacto: las plantillas no venden nada por sí solas (52 pageviews, slot
  sin definir, 0 ventas hasta hoy); su valor es que el primer contacto, si
  Alain lo autoriza, ya nace con disclosure, límites y términos por escrito,
  sin improvisar bajo presión de un interesado. El badge es el outreach con
  mejor relación esfuerzo/retorno: gratis para el servicio, y cada badge
  colocado es un enlace entrante y una ficha que su propio dueño vigila.
  La afiliación es ingreso hipotético hasta verificar programa, cobro en
  USDT y ausencia de KYC documento/selfie caso a caso.
- Esfuerzo: hecho en este documento. El esfuerzo real futuro es por
  destinatario (verificar ficha y contacto, personalizar, registrar
  respuesta), no de redacción.

## Qué necesita el sí de Alain

1. Aprobar la definición del slot (informes 08/10) para rellenar
   `[SLOT DEFINITION]`; sin eso no se envía la plantilla de sponsor.
2. Decidir si se acepta sponsor de servicios sin free tier (variante de la
   plantilla 1) y si la afiliación entra en el modelo, con qué cobro mínimo.
3. Firma pública a usar (`[SIGNATURE]`) y canales permitidos por plantilla.
4. Cualquier envío concreto: destinatario, plantilla y texto final, uno a
   uno. Este documento no autoriza contactar a nadie.
