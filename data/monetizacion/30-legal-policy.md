# 30 — Legal / policy: ads, sponsor, afiliados, licencia del dataset y privacidad sin cookies

Fecha: 2026-12-22. Alcance: revisión del repo tal como está (628 servicios,
52 pageviews según pizarra, 0 donaciones). Sin código, sin gasto, sin
contactar a nadie. Esto es una revisión de policy para decidir, **no
asesoría legal**: antes de cobrar el primer sponsor/afiliado o meter una
red de ads, las decisiones marcadas «sí de Alain» son suyas, y si el
ingreso deja de ser trivial, toca abogado de verdad.

## Veredicto en una línea

La postura actual es limpia y vendible —sin ads, sin afiliados, sponsor
etiquetado, dataset MIT, analítica agregada sin cookies— pero tiene tres
grietas que hay que cerrar **antes** de monetizar: (1) no existe página de
privacidad y la frase «no cookies, no personal data» de la home es más
amplia que la realidad técnica; (2) el sponsor está prometido en
principios, no definido en términos (qué se compra, qué pasa si el
servicio corta su free tier durante el mes pagado, reembolso, archivo);
(3) MIT es licencia de software aplicada a un dataset de hechos: funciona,
pero deja ambiguos la atribución, el derecho *sui generis* de base de
datos UE/UK y las marcas de terceros. Ninguna grieta exige gastar; las
tres se cierran con texto y reglas.

## Estado verificado en el repo (evidencia)

- **Ads: ninguno.** Ningún script de red publicitaria en `site/`; la CSP de
  `site/_headers` solo permite scripts propios + `static.cloudflareinsights.com`
  y conexiones al Worker de donaciones y a Cloudflare Insights. Meter ads
  exige abrir la CSP: es un cambio visible y deliberado, no algo que se
  cuele.
- **Afiliados: ninguno.** Sin enlaces con `ref=`/parámetros de afiliado ni
  `rel="sponsored"` en `site/index.html`, `site/app.js`,
  `scripts/gen_pages.py` ni en el dataset (los campos `url`/`source_url`
  son las páginas oficiales limpias). Los enlaces salientes llevan solo
  `rel="noopener"`.
- **Sponsor: prometido, no vendido todavía.** `site/sponsor/index.html`:
  29 USDT / 30 días en BEP-20, «Sponsored placement is always clearly
  labelled», el pago nunca afecta ranking, límites, estado free-tier ni
  verificación, y no compra inclusión. `site/methodology/index.html`
  repite la regla de ranking. Alta vía issue de GitHub + envío USDT.
- **Licencia: MIT en todo.** `LICENSE` (MIT, Copyright 2026 Alain314159),
  README y `site/data/index.html` dicen «License: MIT. Attribution
  appreciated». Sin cláusula de licencia para contribuidores en
  `CONTRIBUTING.md`.
- **Privacidad: sin cookies, pero no sin datos.**
  - Analítica propia (`worker/src/index.js`, `worker/src/lib.js`,
    migración `0002`): contadores agregados por día/tipo/clave en D1.
    Pageview guarda la ruta normalizada; `search`/`search_zero` guardan el
    **texto de búsqueda normalizado** (≤60 caracteres, rechaza `@` y
    secuencias de 7+ dígitos). El hash de IP para rate-limit vive solo en
    memoria del isolate. `GET /api/stats` publica totales, top paths y
    **top searches**.
  - Cloudflare Web Analytics: beacon solo en `site/index.html` (1 página).
    Cloudflare declara que no usa cookies ni recoge datos personales de
    visitantes; es un tercero que recibe la visita igualmente.
  - `localStorage` en `site/app.js`: `freequota.stack.v1` (Mi Stack),
    `freequota.lastVisit.v1` y `freequota.seenChanges.v1` (aviso de
    cambios). Nada sale del navegador, pero es almacenamiento en el
    dispositivo.
  - Favicons vía `https://www.google.com/s2/favicons` por tarjeta: el
    navegador del visitante pide a Google un icono por servicio mostrado,
    con su IP. Tercero no mencionado en ningún texto del sitio.
  - Donaciones (`worker/migrations/0001_init.sql`): `pledges` guarda
    nombre público opcional + `ip_hash` **persistido en D1 sin borrado
    programado**; `donations` guarda nombre, importe, `tx_hash`,
    `from_addr`. `/api/donors` publica nombre, importe y enlace a la tx.
    El claim (`/api/claim`) adjunta un nombre a una tx con solo conocer
    su hash, sin probar propiedad de la wallet.
  - **No hay página `/privacy/`** ni enlace de privacidad en el footer
    (`scripts/gen_pages.py` genera Methodology · About · Sponsor ·
    Changes · RSS · Dataset). La única frase de privacidad es la de la
    home: «Visit counts are aggregate only: no cookies, no personal data.»
- **Badge** (`site/badge/`): «Free tier verified by FreeQuota» enlazando a
  la ficha. Hoy es gratuito y no condicionado; si algún día se cobra o se
  exige algo a cambio, pasa a ser placement pagado a efectos de
  disclosure y de `rel="sponsored"`.

## 1. Ads (redes publicitarias)

**Impacto de meterlos hoy: alto en policy, bajo en ingreso.** Con 52
pageviews ninguna red paga nada que compense lo que rompe:

1. **Rompe la promesa sin cookies.** Prácticamente toda red (contextual o
   programática) pone cookies o fingerprinting, exige banner de
   consentimiento para UE/UK (ePrivacy art. 5(3) cubre almacenar/leer en
   el dispositivo, no solo «cookies»), política de privacidad con
   terceros nombrados, y en la práctica consentimiento también para el
   tratamiento (GDPR). El activo «no cookies, no personal data» —que es
   parte de por qué un dev confiaría en el directorio— desaparece el
   primer día.
2. **Rompe la CSP y la superficie de seguridad.** Habría que permitir
   scripts/iframes de terceros en `site/_headers`; cada red es código
   ajeno ejecutándose junto al bloque de donaciones USDT.
3. **Policy de la red manda sobre ti.** Categorías prohibidas, tráfico
   inválido, clics propios, requisitos de contenido/privacidad,
   umbrales de pago, formularios fiscales y KYC de cobro, y elegibilidad
   geográfica del editor son condiciones de la red, no negociables: hay
   que verificarlas **por escrito antes** de integrar, incluida si pagan
   a un editor en Cuba y por qué vía (cripto/tarjeta regalo o no). No es
   un filtro nuestro; es que el contrato lo pone ellos.
4. **Conflicto editorial específico:** ads contextuales de servicios IA
   aparecerían junto a fichas que dicen «🚫 sin free tier» de ese mismo
   anunciante o de su rival, sin control fino de qué anuncio sale dónde.
   El sponsor directo sí permite ese control; la red no.

Regla propuesta: **nada de red de ads mientras el tráfico no pague el
banner de consentimiento**. Si algún día se revisa, el formato compatible
con la postura actual es el anuncio directo estático (imagen/texto
autoalojado, enlace con `rel="sponsored noopener"`, sin script de
tercero): eso es sponsor, no red, y no toca cookies ni CSP.

## 2. Sponsor: disclosure y términos que faltan

Lo prometido ya cumple el núcleo que piden FTC (Endorsement Guides,
16 CFR Part 255: conexión material divulgada de forma clara y conspicua,
difícil de pasar por alto y entendible, junto a la recomendación, sin
clic para verla) y la lógica UE (contenido editorial pagado sin
identificar = práctica comercial desleal; DSA art. 26 exige identificar
el anuncio, a quién se anuncia y quién paga en plataformas que presentan
ads). Falta bajarlo a reglas operativas antes del primer cobro:

1. **Etiqueta exacta, bilingüe y antes del clic.** «Sponsored — paid
   placement. Does not affect ranking.» / «Patrocinado — espacio pagado.
   No afecta al orden.» junto al nombre/logo, en texto (no solo color ni
   icono), legible sin hover y para lector de pantalla. Prohibidos los
   eufemismos «Featured / Destacado / Recomendado / Partner», que implican
   mérito editorial.
2. **`rel="sponsored noopener"` en todo enlace pagado.** Google pide
   marcar ads y placements pagados con `rel="sponsored"` (o `nofollow`);
   un enlace pagado sin cualificar es link spam a sus ojos. El `rel` no
   sustituye la etiqueta visible: uno habla a buscadores, la otra a
   personas.
3. **Qué se compra, por escrito, en `/sponsor/`:** ubicación exacta
   (¿home, categoría, ficha?), tamaño/formato, fechas de inicio/fin
   (¿desde el pago o desde la publicación?), si hay exclusividad de
   categoría (recomendado: no; bloquear rivales vende el directorio),
   y qué **no** incluye: README de GitHub, dataset, badge, RSS,
   comparativas, orden en ninguna lista.
4. **Si la realidad cambia durante el mes:** si el sponsor corta su free
   tier, cierra o su ficha pasa a 🚫, la ficha se actualiza igual y el
   slot, si sigue, repite el estado real («Sponsored — no free tier,
   14-day trial»). Derecho de FreeQuota a retirar el slot con reembolso
   prorrateado si la creatividad es engañosa, ilegal o el servicio deja
   de existir; sin reembolso por cambios editoriales veraces. USDT es
   irreversible y la red equivocada pierde fondos: ya se avisa; añadir
   que no hay factura fiscal ni reembolso por envío erróneo, y qué
   comprobante se da (la tx + el issue).
5. **Creatividad bajo el mismo estándar que el dataset:** ninguna
   afirmación («gratis», «sin tarjeta», «el mejor», «#1») que no esté
   probada en página oficial, igual que una ficha. El sponsor no aprueba
   ni veta cambios editoriales de su ficha ni de las ajenas; sin preview
   privilegiado de cortes.
6. **Archivo público de sponsors** (nombre, fechas, ubicación) aunque sea
   una lista en `/sponsor/`: la transparencia retrospectiva es lo que
   hace creíble el «nunca afectó al ranking» cuando ya no se ve la
   etiqueta.
7. **Sponsor ≠ donación:** no prometer deducibilidad ni trato de
   donativo a un placement comercial; y el muro de donantes no debe
   mezclar sponsors como si fueran donantes.

Impacto/esfuerzo: texto en `/sponsor/` + metodología, esfuerzo bajo,
impacto alto (es el contrato que se vende). Necesita sí de Alain en:
ubicación del slot, exclusividad sí/no, política de reembolso.

## 3. Afiliados

Hoy cero; si se activan, la comisión es la conexión material clásica de
la FTC: hay que divulgarla donde está el enlace, antes de que el lector
actúe, con lenguaje que se entienda («Paid link — we may earn a
commission» / «Enlace pagado: podemos ganar una comisión»), no un
«affiliate link» a secas ni una nota solo en el footer/about.

Reglas mínimas antes del primer enlace de afiliado:

1. **El dataset queda limpio.** `url` y `source_url` siguen siendo las
   URLs oficiales sin parámetros, siempre. El enlace de afiliado vive
   solo en la capa de presentación (web), nunca en `services.json`,
   CSV, README ni badge: el dataset es MIT y se redistribuye; meter ahí
   un enlace pagado lo propagaría a terceros sin disclosure y convertiría
   la fuente de verificación en canal comercial.
2. **`rel="sponsored noopener"`** en cada enlace de afiliado, igual que
   sponsor.
3. **La disponibilidad de afiliado no entra en el ranking** y la
   metodología lo dice explícitamente (hoy dice «paid placement»; una
   comisión por conversión es placement pagado aunque nadie pague por
   adelantado). Ideal: que ni siquiera se sepa qué servicios tienen
   programa al ordenar.
4. **Términos del programa verificados por escrito antes de enlazar:**
   elegibilidad geográfica del afiliado, vía y umbral de cobro (¿cripto
   o solo banco/PayPal?), KYC/documento para cobrar, formularios
   fiscales, duración de cookie de atribución (esa cookie la pone el
   destino tras el clic: hay que decirlo en privacidad), claims
   prohibidos, uso de marca, y qué pasa si terminan el programa.
   Enlazar primero y descubrir el KYC al cobrar es el error a evitar.
5. **Nada de acortadores propios que oculten el destino** ni redirects
   que disfracen que es enlace comercial; si se usa redirect para medir,
   el `rel` y la etiqueta van igual en el enlace visible.
6. **Coherencia con la ficha:** un servicio 🚫 sin free tier con enlace
   de afiliado a su trial es el caso delicado (igual que sponsor
   segmento 5 del informe 09): la etiqueta de pagado y el 🚫 tienen que
   verse juntos, o no se pone el enlace.

Impacto/esfuerzo: esfuerzo medio (disclosure por enlace + verificación
de términos por programa), impacto solo si hay tráfico que convierta.
Necesita sí de Alain por programa, no en bloque.

## 4. Licencia del dataset

MIT sobre código: perfecto. MIT sobre el dataset: permisivo y usable,
pero con tres ambigüedades que conviene resolver con una aclaración,
no necesariamente cambiando de licencia:

1. **Hechos vs. compilación.** Los límites («100 créditos/mes») son
   hechos; en EE. UU. los hechos no tienen copyright, y en UE/UK la
   inversión en obtener/verificar/presentar la base puede generar
   derecho *sui generis* de base de datos. MIT habla de «software and
   associated documentation files»: no menciona datos ni ese derecho.
   Quien reutilice en serio (una empresa) puede dudar de si tiene
   permiso sobre la base como tal. Las licencias de datos pensadas para
   esto son CC0 / CC BY 4.0 / ODbL, que sí cubren el *sui generis*.
2. **Atribución contradictoria.** MIT exige conservar aviso de copyright
   y texto de licencia en copias o porciones sustanciales;
   `site/data/index.html` dice «Attribution appreciated», que suena a
   opcional. O se pide lo que MIT exige, o se pasa el dato a CC0 y la
   atribución es de verdad solo apreciada. Lo que no debe seguir es la
   mezcla.
3. **Lo que MIT no concede:** marcas y logos de los 628 servicios (los
   nombres se usan de forma nominativa para identificarlos; el badge
   «verified by FreeQuota» tampoco debe leerse como aval del servicio
   ni como licencia de la marca FreeQuota), ni los textos de terceros
   citados (benchmarks, páginas oficiales enlazadas). Las notas propias
   (`notes`, `decision_notes`, `tagline`) sí son obra licenciable.
4. **Contribuidores:** `CONTRIBUTING.md` no dice bajo qué licencia entra
   una contribución. Sin una línea tipo «al contribuir aceptas que tu
   aportación se publique bajo la misma licencia del repo», relicenciar
   el dataset mañana (p. ej. a CC BY) puede requerir permiso de cada
   contribuidor. Añadirla ahora, que hay pocos, es gratis.
5. **Irrevocabilidad práctica:** lo ya publicado bajo MIT sigue bajo MIT
   para quien lo obtuvo; un cambio de licencia solo rige hacia adelante.
   Por eso la decisión es: ¿se quiere atribución obligatoria (CC BY
   4.0 para datos + MIT para código) o máxima reutilización sin fricción
   (CC0 para datos + MIT para código, atribución apreciada de verdad)?
   Para monetizar, CC BY da visibilidad/atribución enlazada; CC0 da
   adopción. Vender el dataset como tal queda descartado en ambos casos
   si es abierto: lo monetizable es la verificación continua, el badge
   vivo, el sponsor y el soporte, no la copia de hoy.

Impacto/esfuerzo: una aclaración en `LICENSE`/README/`/data/` +
línea en `CONTRIBUTING.md`; esfuerzo bajo. Necesita sí de Alain:
CC BY vs CC0 vs seguir MIT-con-aclaración.

## 5. Privacidad «sin cookies»: lo que hay que corregir o declarar

La buena noticia: la arquitectura (contadores agregados, sin cuentas,
sin cookies, localStorage funcional) permite seguir sin banner de
consentimiento en la mayoría de lecturas UE/UK **si** se declara bien y
no se añade tracking. La mala: hoy no hay página de privacidad y la
frase de la home promete de más. Puntos concretos:

1. **«No personal data» es inexacto tal cual.** Hay nombre público de
   donante (opcional), `from_addr` y tx (públicos en cadena, pero
   vinculados a un nombre por nosotros), `ip_hash` persistido en
   pledges, y texto de búsquedas guardado como clave de contador. La
   frase honesta: «No cookies. Aggregate visit counts only; searches
   counted in aggregate. Donor names only if you add one.» O similar,
   en EN y ES.
2. **Página `/privacy/`** enlazada en el footer, que enumere: qué se
   cuenta (pageview por ruta, búsqueda normalizada, search_zero), qué
   no se guarda (IP en claro, user-agent, cookies), localStorage y para
   qué (Mi Stack, última visita, cambios vistos; cómo borrarlo),
   terceros que reciben algo (Cloudflare Pages/Worker/Web Analytics,
   Google favicons, GitHub al salir, BscScan al pulsar una tx),
   donaciones (nombre público opcional, tx pública, retención), y un
   contacto para pedir borrado de un nombre del muro. Sin esto, sponsor
   y afiliados heredan un agujero de transparencia.
3. **Búsquedas guardadas = riesgo de PII residual.** Los guardas
   (`@`, 7+ dígitos, 60 caracteres) reducen, no eliminan: un nombre
   propio o un dato personal corto puede quedar como clave y salir en
   el `top_searches` público de `/api/stats` si se repite. Mitigaciones
   a decidir: no publicar top_searches con conteo bajo (umbral mínimo),
   o dejar de guardar texto y contar solo search_zero agregado por
   categoría. Impacto en producto bajo; en privacidad, es el punto más
   débil del diseño actual.
4. **`ip_hash` de pledges sin caducidad.** Se guarda para anti-abuso
   (1 hora de ventana) pero no se borra nunca, y si `IP_SALT` no está
   configurado el salt por defecto es conocido (`"ftr"`), con lo que el
   hash de una IPv4 es reversible por fuerza bruta. Policy: retención
   corta declarada (p. ej. borrar pledges expirados) y salt secreto
   obligatorio. (Esto es policy; el arreglo es código y no se toca aquí.)
5. **Claim de donación sin prueba de propiedad:** cualquiera con el
   hash de una tx ajena puede ponerle un nombre en el muro. Riesgo de
   suplantación/broma y de tener que retirar nombres: hace falta regla
   publicada (podemos retirar un nombre a petición o si es ofensivo/
   suplantador) y vía de contacto. `filterName` ya bloquea enlaces y
   reservados; falta el procedimiento humano.
6. **Favicons de Google:** o se declara en privacidad, o se sirven
   iconos propios/placeholder. Declararlo cuesta una línea; es el tipo
   de tercero invisible que desmiente un «no tracking» absoluto.
7. **localStorage funcional:** Mi Stack es servicio pedido por el
   usuario (equivalente a carrito: exento de consentimiento en la
   lectura ePrivacy habitual); última visita/cambios vistos es
   funcionalidad del propio sitio, defendible como necesaria para la
   función «qué cambió desde tu visita», pero hay que declararlo. Si
   algún día se guarda algo de marketing ahí, pasa a necesitar
   consentimiento.
8. **Si entran ads de red o afiliados con cookie de atribución**, todo
   lo anterior cambia: banner de consentimiento previo, terceros
   nombrados, y la frase «no cookies» se retira el mismo día. Esa es la
   frontera que no se cruza sin decisión explícita.

## Orden recomendado (impacto / esfuerzo)

| # | Acción | Impacto | Esfuerzo | Sí de Alain |
|---|---|---|---|---|
| 1 | Página `/privacy/` + corregir frase de la home (EN/ES) | Alto: cierra la promesa falsa | Bajo (texto) | Texto final |
| 2 | Términos de sponsor completos en `/sponsor/` (etiqueta, slot, cambio de estado, reembolso, archivo) | Alto: es el producto que se vende | Bajo (texto) | Slot, exclusividad, reembolso |
| 3 | Regla «dataset limpio» + `rel="sponsored"` + disclosure por enlace, escrita en metodología antes de cualquier afiliado | Alto preventivo | Bajo | Por programa |
| 4 | Aclaración de licencia de datos (CC BY / CC0 / MIT aclarado) + línea de contribuidores | Medio: reutilización y atribución | Bajo | Elegir licencia |
| 5 | Umbral/borrado para top_searches y retención de pledges | Medio: PII residual | Bajo-medio (código, fuera de este informe) | Umbral y plazo |
| 6 | Red de ads | Negativo hoy: rompe sin-cookies por ~0 ingreso | Alto (consentimiento, CSP, policy de red) | No sin tráfico que lo pague |

## Fuentes

- FTC, Endorsement Guides (16 CFR Part 255) y su FAQ: conexión material
  (pago, comisión de afiliado) divulgada clara y conspicuamente junto a
  la recomendación.
- Google Search Central, «Qualify your outbound links»:
  `rel="sponsored"` para ads/placements pagados.
- UE: Directiva ePrivacy art. 5(3) (almacenar/leer en el dispositivo;
  excepción de lo estrictamente necesario), GDPR (IP como dato personal,
  transparencia), prácticas comerciales desleales (editorial pagado sin
  identificar), DSA art. 26 (identificación de anuncios en plataformas).
- Cloudflare, docs de Web Analytics/RUM beacon: sin cookies ni
  almacenamiento en el navegador, sin datos personales de visitantes
  según el proveedor.
- Licencias de datos: CC0/CC BY 4.0/ODbL cubren derecho *sui generis* de
  base de datos UE/UK; MIT está redactada para software.
