# 24 — Afiliados de los servicios listados: cripto/tarjeta regalo sin KYC documental + disclosure

Revisor 24/50 · 2026-12-22 · Solo informe. Sin registro, sin código, sin gasto.
Estado de partida (PIZARRA.md): 628 servicios / 462 gratis, 52 pageviews, 0 donaciones.
Filtro aplicado (el pedido): el programa debe pagar en **cripto o tarjeta regalo** y **sin documento/selfie** al cobrar. Cuba no se usó como filtro. Skills usadas: `find-and-verify-affiliate-program` (términos en la página de la marca/red, no en blogs), `check_payout_eligibility_before_recommending` y `affiliate-disclosure-compliance`.

## Veredicto corto

**Cero programas verificados pasan los dos filtros a la vez** entre los servicios listados con programa público revisados. No es que no haya afiliados: los hay y algunos pagan bien (Framer 50%, ElevenLabs 22%, Hostinger hasta 40–60%), pero **la red que paga decide el método**, y todas las redes que usan los listados pagan por PayPal/Stripe/banco/Wise o en créditos de la propia plataforma. El único carril cripto real encontrado (Dub, USDC) **exige documento oficial + selfie en vivo** antes de conectar la wallet, así que cae por el segundo filtro. Con 52 pageviews, además, ningún mínimo de cobro ($100–$200 en los programas serios) es alcanzable: hoy esto es preparar el diseño y esperar tráfico, no una vía de ingreso.

Alcance honesto: no se auditaron los 628 uno a uno. Se revisaron los listados con programa de afiliado/referido público y intención de compra (hosting, builders, IA de consumo, APIs, GPU) y los cripto-nativos, que son donde un pago en cripto podría existir. La cola larga de SaaS sin programa público no cambia el patrón: si pagan, pagan por las mismas 5 redes de abajo.

## Por qué cae todo: la red manda

| Red / carril | Servicios listados que la usan (ejemplos verificados) | Cómo paga | ¿Pasa el filtro? |
|---|---|---|---|
| PartnerStack | ElevenLabs, Gamma, Notion, monday.com, RunPod (tier cash) | PayPal, Stripe o depósito directo; mínimo $5; formulario fiscal al retirar | No: ni cripto ni tarjeta regalo |
| Impact | Semrush, Shopify, Wix, Lovable, Base44 | EFT/banco o PayPal; documento fiscal al superar umbral en EE. UU. | No |
| FirstPromoter / Rewardful / Tolt | Apify (FirstPromoter), AI/ML API (Rewardful) | PayPal/Wise/banco según términos de cada marca | No en los términos publicados de las marcas revisadas (ver nota) |
| Cello | Bolt.new, Pitch | Solo PayPal/Venmo; la propia Cello dice que banco, Wise, tarjetas regalo y cripto «are not currently supported», y que maneja KYC e impuestos | No |
| Dub Partners | Framer, v0 by Vercel | Banco vía Stripe Express o **USDC** (comisión 0,5%, en minutos) | **Cripto sí, pero exige documento + selfie: no pasa** |
| Directo de la marca | Hostinger, Novita AI, Vast.ai, Backblaze | PayPal/banco/Wise | No |
| Créditos de plataforma | Venice AI, Akash, Civitai, Airtable, RunPod (tier base), Novita (referido) | Crédito interno no retirable | No es ingreso; ver abajo |

Nota FirstPromoter/Tolt: como plataforma soportan «mass payouts» en cripto, pero eso solo existe si la marca lo activa y lo escribe en sus términos. Apify, el caso revisado en sus términos oficiales, lista únicamente PayPal, transferencia o Wise. Sin una marca listada que lo declare por escrito, no hay programa que recomendar: sería inventar el método de cobro.

## Candidatos revisados, uno a uno

### El carril cripto que cae por KYC: Dub (Framer y v0)

- **Framer** (`ai-design`): 50% de la suscripción durante 12 meses vía Dub, cookie 90 días, mínimo de cobro **$200**, pago mensual con dos meses de retraso. Su ayuda oficial dice que los pagos van por Stripe; terceros que leen los términos de Dub confirman la opción USDC según país.
- **v0 by Vercel** (`ai-coding`): $5 por lead cualificado + 30% durante 6 meses, vía Dub, aprobación manual.
- **El bloqueo, en la ayuda oficial de Dub**: «Before you can connect a stablecoin wallet, you'll need to verify your identity… upload a government-issued picture ID and take a live selfie.» Es decir, el único pago en cripto de un servicio listado exige exactamente el documento + selfie que el filtro excluye. Además Dub recoge W-9/W-8. Sin el sí de Alain a ese KYC, Framer y v0 quedan fuera aunque la comisión sea la mejor del directorio.
  - Fuentes: https://dub.co/help/article/receiving-payouts · https://www.framer.com/help/articles/how-affiliate-links-work/

### Pagan bien, pero por PayPal/banco (fuera por método, no por comisión)

- **ElevenLabs** (`speech`): 22% durante 12 meses (11% en Business) vía PartnerStack, mínimo $5, retención ~90 días por disputas. Método: Stripe, PayPal o depósito. https://openaffiliate.dev/best/ai-affiliate-programs
- **Gamma** (`ai-app`): 25% durante 12 meses vía PartnerStack, PayPal o Stripe, cookie 60 días. Misma fuente.
- **Hostinger AI Builder** (`ai-design`): hasta 40% (hasta 60% en planes AI Builder mensuales, tope $300/venta), cookie 30 días. Cobro: PayPal desde $100 o banco desde $500, con **3 conversiones aprobadas** y comisiones de más de 45 días. https://www.hostinger.com/affiliates/faqs
- **Apify** (`scraping`): 20% los 3 primeros meses y 30% después, tope $2.500/cliente. Cobro mensual por PayPal, banco o Wise desde $100 y con 3 clientes referidos; alternativa: crédito Apify con +15% (términos del programa Apify en FirstPromoter, leídos 2026-12-22).
- **Novita AI** (`llm-api`): afiliado cash 10% del consumo pagado durante 180 días, cookie 60 días, mínimo $5, liquidación trimestral por PayPal o banco. https://novita.ai/affiliate-new
- **Semrush / Shopify / Wix / Lovable / Base44** (`ai-marketing`, `ai-ecommerce`, `ai-coding`): comisiones altas (Semrush hasta $450/venta, Shopify hasta $150, Lovable/Base44 hasta $100 por suscriptor), todo vía Impact con EFT/PayPal. Semrush además pide ≥1.000 visitantes únicos/mes o seguidores para entrar: con 52 pageviews totales, ni la puerta se abre.
- **Bolt.new** (`ai-coding`): referido (no programa de publisher) 15% con tope $50 por persona, vía Cello a PayPal/Venmo. Cello no ofrece cripto ni tarjetas regalo y hace KYC fiscal. https://docs.cello.so/guides/support/faqs

### Créditos internos: no son ingreso (y algunos lo dicen expresamente)

- **Venice AI** (`llm-api`): $10 en créditos API para ambas partes cuando el referido pasa a Pro. No es cripto ni retirable; solo vale si Alain consume Venice. https://venice.ai/changelog/2026-03
- **Akash Network** (`ai-infra`): 5% durante 3 meses en crédito de Console; sus términos: «it can't be withdrawn as cash». https://akash.network/community/referral-program/
- **Civitai** (`image`): tokens de referido y Blue Buzz; términos: no canjeables por «fiat currency, cryptocurrency, gift cards, or anything else» fuera de la plataforma. https://civitai.com/content/referrals/terms
- **RunPod** (`ai-infra`): tier base en créditos (3% Pod / 5% Serverless, 6 meses, caducan a 90 días); el cash vía PartnerStack se desbloquea tras **25 referidos que paguen**. Doble bloqueo: puerta y método.
- **Vast.ai** (`ai-infra`): 3% de por vida en créditos; se puede retirar el 75% vía Stripe Connect, PayPal o Wise. Método fuera del filtro. https://docs.vast.ai/guides/reference/referral-program
- **Airtable** (`docs`): $10 en créditos por referido verificado, sin retirada en efectivo.
- **Backblaze B2** (`storage`): trampa de encaje — la comisión del 10% es solo por Computer Backup; B2, que es lo listado, **no paga comisión**. Enlazar la ficha B2 a un afiliado de Backup sería vender otra cosa con la ficha de B2: no hacer. https://www.backblaze.com/partners/msp-guide-faq
- **Brave Search API** (`search-api`): el programa de referidos en BAT cerró en 2020 (creadores, 2023). No hay programa vivo que enlazar.

## La cuenta con el tráfico actual

52 pageviews totales. Incluso con supuestos generosos (10% de clic saliente a un servicio con afiliado, 5% de esos clics convirtiendo a pago), salen ~0,26 ventas esperadas: menos de una. Y los mínimos reales son $100 (Hostinger/Apify) o $200 (Framer), con retenciones de 45–90 días y puertas de entrada (3 conversiones, 25 referidos pagando, 1.000 visitantes/mes). Conclusión práctica: **afiliados no es una palanca de ingreso hoy**; es una palanca que se activa sola si el tráfico crece dos o tres órdenes de magnitud. El trabajo útil ahora es dejar el diseño de disclosure listo (abajo) y una condición de reactivación escrita, no registrarse en nada.

Condición de reactivación propuesta (decisión de Alain): revisar de nuevo cuando haya ≥5.000 pageviews/mes sostenidas, o cuando un servicio listado anuncie pago en cripto/tarjeta regalo sin documento/selfie en sus términos oficiales, o si Alain decide relajar el filtro de método de cobro (p. ej. aceptar PayPal/banco o el KYC de Dub). Sin una de esas tres, cada hora en afiliados es una hora no gastada en tráfico, que es el cuello de botella real.

## Disclosure: cómo tendría que verse si algún día hay enlaces

Hoy el sitio enlaza limpio: el nombre del servicio y «official source» van con `rel="noopener"` (`site/app.js:637,646`) y la metodología promete «Paid placement never affects ranking». Si entra un enlace de afiliado, el diseño mínimo para no romper esa promesa ni la norma de disclosure (FTC 16 CFR 255: conexión material clara y conspicua, junto a la recomendación; Google: `rel="sponsored"` en enlaces pagados):

1. **Campo separado, nunca sustitución.** `affiliate_url` aparte de `url`/`source_url`. El enlace «official source» y el de verificación quedan siempre limpios y sin tracking: son la prueba, no el anuncio. Junto al enlace de afiliado se mantiene visible el enlace oficial normal, para que quien no quiera generar comisión tenga la misma ruta.
2. **Etiqueta junto al enlace, antes del clic.** Texto inequívoco tipo «Paid link — we may earn a commission if you buy» pegado al botón/enlace, en cada tarjeta y cada página `/services/`, `/best/`, `/alternatives/` y `/compare/` donde aparezca. No vale solo en el footer, en `/about/` o en la metodología: el disclosure tiene que verse sin buscarlo y sin hacer clic. «Affiliate link» a secas no basta como wording.
3. **`rel="sponsored noopener"`** en todo enlace de afiliado (también en README si algún día llevara alguno; en el dataset MIT, mejor ninguno: quien reutiliza los datos no debe heredar comisiones ajenas sin saberlo).
4. **Lista pública en metodología.** Qué servicios tienen enlace de afiliado, desde cuándo, y la frase ya existente extendida: la comisión no afecta inclusión, orden, límites registrados ni estado free-tier; un servicio con afiliado que pierda su free tier se marca 🚫 igual que los demás. Esa lista es lo que convierte el disclosure en señal de confianza en vez de letra pequeña.
5. **Créditos también se declaran.** Si algún día se usa un referido que paga en créditos (Venice, Akash), también es conexión material: misma etiqueta. Que no sea efectivo no lo exime.
6. **Nada de autorreferido ni clics propios**, y respetar las prohibiciones de cada programa (paid search en Apify, etc.) si se entra en alguno.

Esto es revisión de cumplimiento contra reglas publicadas, no asesoría legal.

## Necesita sí de Alain

- **Registrarse en cualquier programa** (incluido crear cuenta en PartnerStack/Impact/Dub): nada se ha registrado para este informe.
- **Relajar el filtro**: aceptar PayPal/banco/Wise, o aceptar el documento + selfie de Dub para cobrar USDC de Framer/v0. Con el filtro actual, la respuesta es cero programas y no hay nada que enlazar.
- **Contactar a un programa** para pedir pago en cripto fuera de sus términos publicados (p. ej. Apify o Novita): es contacto externo, no se hace sin su sí.
- **Poner el primer enlace de afiliado** en el sitio/README y el texto exacto del disclosure.
- **La condición de reactivación** (umbral de tráfico) si quiere dejarla fijada.

## Lo que no hacer

No enlazar afiliados «por si acaso» sin poder cobrar (saldo atrapado en PayPal/banco o tras un KYC no aceptado), no sustituir el enlace oficial por el de afiliado, no esconder el disclosure en metodología/footer, no usar el afiliado de un producto distinto al listado (caso Backblaze B2/Backup), no prometer ingresos de afiliado en la página `/sponsor/` ni en el README, y no bajar el listón de verificación de un servicio porque pague comisión: el activo que se vendería a patrocinadores es exactamente que el directorio dice la verdad aunque duela.
