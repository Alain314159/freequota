# 05 — Adsterra: readiness para FreeQuota

Fecha de verificación web: 2026-12-22. Estado FreeQuota (pizarra): 628 servicios / 462 gratis, 52 pageviews, 0 donaciones.
Alcance: solo investigación. No se creó cuenta, no se tocó código, no se gastó nada.

## Veredicto en una línea

Adsterra es **viable como red** (sin mínimo de tráfico, payout en USDT), pero **no ahora**: con 52 pageviews el ingreso esperado es céntimos y el coste es de confianza (audiencia dev, lanzamiento por venir). Activar como prueba medida al llegar a **~10.000 pageviews/mes sostenidos**, y mantener solo si el RPM real proyecta cobrar los $100 en ≤6 meses. Formatos: solo **banner display + native etiquetado**; nunca popunder, Social Bar ni Smartlink encubierto.

## 1. Requisitos oficiales actuales

Fuente oficial (guía de requisitos de Adsterra, actualizada para 2026):

- **Sin mínimo de tráfico**: «no Adsterra minimum traffic requirements for publishers… accepts publishers of all sizes». Aprobación anunciada en <10 minutos, moderación «muy flexible».
- Registro como publisher + confirmar email + añadir la web con URL completa HTTPS + elegir categoría y formato + pegar el código.
- **Tráfico real y humano**: prohibido tráfico bot o incentivado.
- Registro gratuito; retirada mínima anunciada de $5 (solo Paxum, ver §2).

Matices de los Términos para publishers (actualizados 2026-06-29, según resúmenes que citan el texto oficial):

- Adsterra puede rechazar a su discreción sitios **en construcción, incompletos o con audiencia extremadamente limitada**, además de contenido ilegal, infracción de copyright/marca, malware, spam o contenido engañoso.
- Publisher mayor de 18 años, una sola cuenta.
- La web debe tener **política de privacidad** que divulgue la recogida de datos y aviso de consentimiento de cookies si se ponen cookies.

Implicación para FreeQuota hoy:

- El sitio está completo y es contenido original agregado con fuentes, así que el riesgo de rechazo no es de contenido sino de «audiencia extremadamente limitada» (52 pageviews). Aunque aprueben, no hay nada que monetizar todavía.
- **Hueco de readiness real: no hay página de privacidad en `site/`** (comprobado: no existe `privacy*`, `terms*` ni `ads.txt`; solo `about/` y `sponsor/`). La analítica actual es sin cookies (Cloudflare Web Analytics + contadores agregados propios, ver `data/ANALYTICS.md`), pero en cuanto entre un script de ads habrá cookies/datos de terceros: la página de privacidad y el consentimiento deben existir **antes** de pegar ningún código.
- El dominio es subdominio `freequota.pages.dev`: la guía pide URL HTTPS completa, no exige dominio propio. No consta prohibición de subdominios en las fuentes oficiales revisadas; confirmar en el alta (si el subdominio diera problema, es otro argumento para esperar al dominio, que no se compra sin sí de Alain).

## 2. Payout en USDT: redes, mínimo, comisiones, plazos

Fuente oficial: Help Center de publishers, «Receiving and Tracking Payouts» (2026-10-22). La tabla oficial lista los sistemas con iconos; los nombres de red se corroboran con dos lecturas independientes de esa misma tabla (oct/nov 2026) que coinciden:

| Método | Mínimo | Comisión | Entrega |
|---|---|---|---|
| Paxum | $5 | $1 | 1–2 días laborables |
| WebMoney | $5 | 1% (WMZ) / 2% (WMT) | 1–2 días |
| PayPal (Hyperwallet) | $25 | $0,65 | 1–2 días |
| Local Bank Transfer | $25 | $7 + tipo de cambio | hasta 5 días |
| **Cripto: USDT (TRC20 o ERC20) y BTC, vía INXY Payments / CoinsPaid** | **$100** | **1% + fee de red** | 1–2 días |
| Wire | $1.000 | $50 USD / $0 EUR | hasta 5 días |

Puntos clave para FreeQuota:

- **USDT solo TRC20 o ERC20. No hay BEP20** en la tabla oficial ni en las lecturas corroboradas (un agregador menciona BEP20 de pasada, en conflicto con el resto: tratarlo como no disponible hasta verlo en el dashboard). Esto importa porque las donaciones de FreeQuota son USDT BEP-20: **haría falta una dirección TRC20 separada** para cobrar de Adsterra, y nunca enviar el payout a la dirección BEP-20 publicada. Entre TRC20 y ERC20, TRC20 tiene fee de red mucho menor; ERC20 puede comerse varios dólares de un payout de $100.
- **Mínimo cripto $100** es el verdadero umbral económico (el «desde $5» de la publicidad es Paxum/WebMoney, vías que no encajan con la regla de cobro cripto/USDT).
- **KYC**: la página oficial solo exige KYC con documento para Wire y Local Bank Transfer (y KYB si se cobra como entidad legal). Para la vía cripto no se menciona KYC documental en la fuente oficial. Aun así: (a) la disponibilidad de métodos «varía según la cuenta» y se confirma en la página *Payout information* del dashboard; (b) el procesador (INXY/CoinsPaid) podría pedir verificaciones propias no documentadas en la ayuda de Adsterra; (c) la vía USDT/BTC consta como no disponible en UE/EEE en las lecturas de la tabla. Todo esto se verifica **dentro** de la cuenta antes de invertir esfuerzo, con el país real declarado.
- **Plazos**: al alcanzar el mínimo, el payout se programa automáticamente con **hold de 2 semanas** y luego tarda 1–2 días laborables (oficial). Los términos citados por terceros añaden calendario quincenal NET15 (días 1–2 y 16–17). En la práctica: mínimo alcanzado hoy → dinero en wallet unas 2–4 semanas después.

## 3. Formatos: cuáles son seguros para la confianza

Formatos oficiales (Help Center, «Selecting the Right Ad Unit», 2026-09-09): Social Bar, Popunder, Smartlink, Native Banners y Display Banners (160×300, 160×600, 300×250, 320×50, 728×90, 468×60). Modelos de precio oficiales: Social Bar 75% CPA / 20% CPM / 5% CPC; Popunder 50/50 CPM/CPA; Smartlink 50/50 CPM/CPA; Native mezcla CPM/CPA/CPC; **Display Banner solo CPA** (ingreso más irregular: se cobra por acción, no por impresión).

| Formato | Riesgo para FreeQuota | Decisión |
|---|---|---|
| Display Banner (300×250, 728×90, 320×50 móvil) | Bajo: caja visible, separable del contenido, etiquetable como «Ad». No responsive: hay que servir tamaño por dispositivo. | **Sí, formato principal** |
| Native Banner | Medio: por diseño «se funde con el contenido». En un directorio, un bloque native dentro de la rejilla de servicios puede parecer un servicio más o un ranking pagado → daño directo a la credibilidad del dato, que es el producto. | **Solo con etiqueta «Ad/Sponsored» visible, fuera de la rejilla de resultados** (p. ej. bajo el contenido, nunca entre tarjetas de servicios) |
| Social Bar / in-page push / interstitial | Alto: notificaciones falsas, burbujas de chat, quizzes sobre la página. Audiencia dev = adblock + rechazo; en un lanzamiento (HN/Reddit) es el formato que convierte un post en «sitio con ads de spam». | **No** |
| Popunder | Alto: pestaña nueva a pantalla completa tras un clic. El que más paga y el que más confianza quema. | **No, nunca** (ya fijado en `data/GROWTH-PLAYBOOK.md`) |
| Smartlink | Alto si se disfraza de enlace normal (botón/enlace que lleva a una oferta). | **No** en la web; solo tendría sentido como enlace de anuncio explícito, y aun así no compensa |

Controles de calidad imprescindibles al activar:

- **BOOST CPM desactivado.** La guía oficial lo dice claro: activado = «allow all types of ads»; si la audiencia es sensible a ciertos tipos, dejarlo inactivo. Para FreeQuota: inactivo siempre, aunque pague menos. Es la diferencia entre ads mainstream y categorías adult/non-mainstream.
- Pedir a Partner Care / soporte el bloqueo de categorías incompatibles (adult, gambling, descargas engañosas, «premios») y confirmar por escrito qué filtros existen para banner/native; la ayuda pública no documenta un panel de bloqueo por categorías, así que no asumir que existe autoservicio.
- Una sola unidad al principio, con espacio reservado (sin CLS), carga diferida, lejos de los botones de donación/sponsor y de los enlaces «official» de cada servicio (un clic accidental en un ad junto a un enlace de datos parece trampa).
- Etiqueta «Ad» visible y separación visual del contenido editorial. Nada de ads en páginas de sponsor/donación.
- Revisión manual periódica de creatividades servidas (capturas móvil y desktop) y reporte a soporte de cualquier creatividad engañosa; si aparecen ads de estafa de forma recurrente, se apaga: el ingreso no paga un solo hilo de «FreeQuota muestra scams».

## 4. Cuándo activarlo: umbral de tráfico con números

Adsterra no publica CPM garantizado; depende de país, dispositivo, formato y calidad del tráfico. Las referencias de terceros para banner/native mainstream oscilan mucho (rate cards $1–3,5 CPM; casos reales publicados ~$0,57 CPM en native con 1,28M impresiones). Con BOOST CPM apagado y solo banner/native, planificar con **RPM conservador de $0,50–2,00 por 1.000 pageviews** (el rango ya usado en `GROWTH-PLAYBOOK.md`), entendiendo RPM como ingreso total por 1.000 pv con 1–2 unidades.

Pageviews mensuales necesarios para alcanzar el mínimo de $100:

| RPM | En 1 mes | En 3 meses | En 6 meses | Ingreso/mes a 10k pv | Ingreso/mes a 25k pv |
|---|---|---|---|---|---|
| $0,50 | 200.000 | ~67.000 | ~33.000 | $5 | $12,50 |
| $1,00 | 100.000 | ~33.000 | ~17.000 | $10 | $25 |
| $2,00 | 50.000 | ~17.000 | ~8.300 | $20 | $50 |

Lectura: hoy (52 pv totales) el ingreso esperado es de $0,03–0,10 en total. Incluso a 5.000 pv/mes serían $2,50–10/mes: 10–40 meses para el primer cobro, a cambio de ads visibles durante el lanzamiento, cuando la confianza vale más que nunca.

**Umbral recomendado (dos etapas):**

1. **Prueba a ~10.000 pv/mes sostenidos 2 meses seguidos** (medidos con la analítica actual, tráfico humano real). Una unidad banner (o native etiquetado bajo el contenido), BOOST CPM off, 30 días de medición: RPM real, rebote/duración de sesión antes-después, quejas, creatividades servidas.
2. **Mantener solo si el RPM medido proyecta $100 en ≤6 meses** (≥ ~$17/mes: p. ej. 17k pv/mes a RPM $1, u 8,5k a RPM $2) **y** no hay daño medible en sesión/quejas. Si el RPM sale <$0,50 o las creatividades son malas, se retira el código y se reevalúa a 25–50k pv/mes o con otra red.

Esto refina el disparador de 5–10k pv/mes del playbook: 5k es demasiado pronto para el mínimo de $100 en cripto; 10k como prueba con criterio de apagado es defendible. Antes de ese umbral, el esfuerzo rinde más en sponsor/donaciones (un sponsor de $100 no depende del tráfico; los ads sí).

## 5. Checklist de readiness (cuando se llegue al umbral)

Sin gastar y sin código hasta el sí de Alain:

1. Página de privacidad + aviso de cookies publicada (divulgar ads de terceros y su recogida de datos).
2. Cuenta publisher creada con datos reales, email confirmado, web añadida con HTTPS; verificar que no rechazan por audiencia/subdominio.
3. En *Payout information*: confirmar que la vía USDT TRC20 aparece para la cuenta, mínimo $100 y comisión 1% + red; preparar dirección TRC20 separada de la BEP-20 de donaciones. Si la vía cripto no aparece o pide documento/selfie, parar y reevaluar (no cambiar de país ni de identidad).
4. BOOST CPM desactivado; formatos solo banner (+ native etiquetado si se decide); pedir a soporte bloqueo de categorías y confirmación de filtros.
5. Implementación: 1 unidad, espacio reservado, lazy-load, etiqueta «Ad», fuera de rejilla de servicios y de páginas de donación/sponsor; verificar en móvil y desktop, con y sin adblock.
6. Medición 30 días contra la línea base (RPM, sesión, quejas, creatividades) y decisión mantener/apagar con el criterio de §4.

## Impacto / esfuerzo

- Impacto: bajo a corto plazo (cero hoy), medio como ingreso pasivo si el tráfico llega a decenas de miles de pv/mes; nunca será la vía principal frente a sponsor/donaciones a esta escala.
- Esfuerzo: bajo técnico (pegar un script), medio de gobernanza (privacidad/cookies, filtros, revisión de creatividades, medición). El coste real es reputacional si se activa pronto o con formatos intrusivos.
- Riesgo principal: creatividades de baja calidad en una marca que vende datos verificados; mitigado con BOOST CPM off, formatos pasivos, etiqueta y criterio de apagado.

## Qué necesita sí de Alain

1. Crear la cuenta de Adsterra (datos reales, su email) — no antes del umbral salvo que él quiera verificar la vía USDT cuanto antes.
2. Publicar página de privacidad/cookies y activar ads en el sitio (cambio visible; nada se pega sin su sí).
3. Usar una dirección USDT TRC20 suya para el payout (distinta de la BEP-20 de donaciones).
4. Confirmar la política de formatos: banner + native etiquetado sí; popunder/Social Bar/Smartlink no.

## Fuentes

Oficiales Adsterra (verificadas 2026-12-22):

- Guía de requisitos publisher 2026: https://adsterra.com/blog/set-up-publishers-dashboard/
- Payouts (mínimos, comisiones, hold 2 semanas, KYC solo wire/local bank): https://help-publishers.adsterra.com/en/articles/5385757-receiving-and-tracking-payouts
- Formatos y modelos de precio: https://help-publishers.adsterra.com/en/articles/5210727-selecting-the-right-ad-unit

Corroboración de terceros sobre la tabla oficial (nombres de red TRC20/ERC20, calendario NET15, términos):

- https://adbench.io/adsterra-propellerads-monetag-for-crypto/ (lectura de la tabla, oct 2026)
- https://adnetworkrank.com/ (tabla comprobada 2026-11-29)
- https://www.bannertag.com/adsterra-review/ (términos y payout, dic 2026)
- https://affmaven.com/ad-networks-cpm-rates/ (rangos CPM y caso real native $0,574 CPM)

Nota de honestidad: los CPM/RPM son rangos de planificación de terceros, no tarifas oficiales; el RPM real de FreeQuota solo se conoce con la prueba de 30 días. La disponibilidad exacta de la vía USDT y cualquier verificación del procesador solo se confirma dentro de la cuenta.
