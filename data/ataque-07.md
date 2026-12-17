# Ataque 07 — Confianza (13), donación (14), conversión (43), sponsor (45)

Sitio en vivo revisado 2026-12-17: https://free-tier-radar-9n5.pages.dev/ y
https://github.com/Alain314159/free-tier-radar (0 estrellas, 0 forks, creado
ese mismo día). Repo local solo leído; sin cambios de código.
Datos medidos sobre `site/data/services.json` (627 servicios).

## Veredicto en una línea

El producto pide dinero y estrella con la promesa más fuerte posible
(«verificado, re-comprobado a diario») y la prueba más débil posible:
la promesa no se sostiene con el bot real, el botón de donar está enterrado
tras 627 tarjetas, y para un sponsor no existe ni página, ni métricas, ni
contacto, ni forma de pagar como empresa.

---

## 13 · Señales de confianza

### 13.1 🔴 CRÍTICO — «Re-checked automatically every day» es falso hoy
- **Evidencia:** hero, meta description, OG, `app.js` («re-checked daily by a
  bot») y README («a bot re-checks every source daily») lo afirman de *cada*
  entrada. Pero `data/snapshots.json` solo tiene **110 de 627** servicios
  (17,5 %); **517 nunca han sido comprobados por el bot ni una vez**.
- **Además, aunque corriera:** `scripts/check.py` solo hace hash del texto
  visible; nunca re-verifica límites (su propio docstring lo admite). Un
  cambio de hash = «flagged for re-verification», no «verificado». La frase
  vende re-verificación diaria; la realidad es detección de cambios de texto.
- **Peor:** al detectar cambio, el snapshot se sobrescribe en el acto y
  `verified_at` no se invalida: la tarjeta sigue diciendo «Verified
  2026-12-17» aunque el sistema ya sabe que la página cambió. Hay 4
  servicios así en `changes.json` (Fly.io, Tavily, SambaNova, OpenRouter,
  2026-12-17) presentados a la vez como verificados y como pendientes.
- **Y los fallos son silenciosos:** fetch fallido → `continue`, exit 0
  siempre. Páginas JS/bot-wall que devuelven cáscara vacía o 403 cuentan
  como «sin cambios» o ni cuentan. Nadie ve cuántos fallaron.
- **Arreglo:** bajar la promesa a la verdad («source pages watched daily for
  changes; limits re-verified by a human when flagged») o subir la realidad
  (snapshot de los 627, estado `stale/flagged` visible en tarjeta, contador
  público de fallos de fetch). Publicar «last bot run: fecha, N ok, N
  flagged, N failed» en el hero: eso sí es una señal de confianza.

### 13.2 🔴 ALTO — Las 627 entradas «verificadas» el mismo día
- **Evidencia:** `verified_at = 2026-12-17` en el 100 % de las entradas;
  repo creado 2026-12-17. Nadie verifica 627 páginas oficiales en un día:
  huele a sello en bloque, y un visitante técnico lo detecta en 10 segundos
  abriendo el JSON enlazado en el footer.
- **Agravante:** `app.js` muestra «last verified {max}», el máximo, no la
  mediana ni el mínimo: una sola entrada fresca maquillará a las demás
  para siempre.
- **Arreglo:** mostrar distribución honesta («median verified X · oldest Y»)
  y no re-sellar en bloque; cada re-verificación mueve solo su fecha.

### 13.3 🔴 ALTO — La promesa central está incompleta en la mitad del catálogo
- **Evidencia:** hero promete «whether a card is required, and when they
  expire». Realidad: `card_required` desconocido en **320/627 (51 %)**,
  `expires` vacío en **237/627 (38 %)**, `paid_from` vacío en 193 (31 %),
  y 46 límites dicen literalmente unpublished/not stated/conflict.
  En tarjeta, el desconocido simplemente no se muestra (sin badge): el
  usuario no distingue «no requiere tarjeta» de «no lo sabemos».
- **Arreglo:** badge explícito «Card: unknown» en gris, y % de completitud
  por campo en el hero o en una página de metodología. La honestidad sobre
  el hueco convierte más que el hueco disimulado.

### 13.4 🟠 MEDIO — «Official source» que no prueba nada
- 45 `source_url` son la raíz del dominio (homepage), no la página de
  precios que prueba el límite; en 493/627 (79 %) `source_url == url`, así
  que «official source» y «visitar» son el mismo enlace con dos nombres.
- No hay metodología enlazada: quién verifica, con qué criterio, qué pasa
  si un límite es ambiguo, política de afiliados (los enlaces parecen
  limpios, pero no se declara «no affiliate links» — decirlo es gratis y
  es justo lo que un directorio de free tiers debe declarar), ni botón
  «report wrong limit» por tarjeta (solo existe plantilla de issue en
  GitHub, invisible desde la web).
- `quality_tier` (frontier/strong/good/basic, 112 entradas) y `benchmark`
  aparecen sin fuente ni definición: juicio subjetivo disfrazado de dato,
  en un sitio cuyo valor es «datos, no opiniones».

### 13.5 🟠 MEDIO — El feed de cambios resta confianza en vez de sumarla
- «Recent changes» en home: sin ordenar (18-dic, 31-oct, 30-sep… 28-dic…),
  con **fechas futuras** presentadas como recientes (Mem 2026-12-18,
  Inception 2026-12-28, Chroma 2026-12-22), mezclando recortes curados con
  flags automáticos sin resolver, y sin enlaces (app.js pinta solo texto
  aunque el JSON trae `source_url`). La página `/changes/` ni siquiera está
  enlazada desde la home.
- **Arreglo:** ordenar desc, separar «upcoming» de «happened», enlazar
  fuente, marcar flags como «pending re-verification» con fecha de
  resolución. Este feed es la mejor prueba de vida del proyecto y hoy
  parece un volcado.

### 13.6 🟠 MEDIO — Identidad cero
- Subdominio `*.pages.dev`, sin dominio propio, sin About, sin autor, sin
  contacto, sin foto/nombre. Para leer límites da igual; para enviar USDT
  a una dirección anónima es el freno principal (ver 14). Un clon puede
  copiar la página, cambiar la dirección y nadie puede distinguir el
  original.

---

## 14 · Sección donación

### 14.1 🔴 CRÍTICO — Está donde nadie llega, y el enlace directo no aterriza
- `#support` va después de la rejilla completa: **627 tarjetas sin
  paginación**. Scroll hasta donar = miles de píxeles; en la práctica la
  sección no existe para el visitante normal.
- El deep link `/#support` (el de FUNDING.yml de GitHub y el footer de
  /services/, /best/ y /changes/) salta antes de que `app.js` renderice
  las tarjetas; al expandirse la rejilla, el usuario queda en mitad del
  catálogo, no en la donación. El botón «Sponsor» de GitHub lleva a un
  sitio donde no se ve ninguna donación.
- **Arreglo:** página `/support/` canónica (ya prevista en
  DONACIONES-DECISION.md), enlace en header, y CTA contextual tras el
  momento de valor (ver 43), no solo al final del infinito.

### 14.2 🔴 ALTO — Fricción y miedo máximos, ayuda mínima
- Solo USDT BEP-20: sin QR, sin deep link a wallet, sin importes sugeridos
  (¿2? ¿20? parálisis + miedo a quedar tacaño o pasarse), sin contrato del
  token, sin mínimo de exchange, sin «qué financia tu donación», sin meta,
  sin muro de donantes, sin gracias, sin recibo ni rastro de donaciones
  anteriores. Es una dirección suelta en una página anónima: el patrón
  exacto de una estafa, aunque no lo sea.
- La sección ni siquiera recibe su estilo: el CSS define `.support` y
  `button.copy`, el HTML usa `id="support"` y `class="chip"` → se renderiza
  como texto plano sin caja, el bloque menos diseñado de la página justo
  donde se pide dinero.
- Botón Copy: pone «Copied» sin esperar a la promesa del portapapeles y
  sin fallback; si el navegador lo deniega, miente. Sin huella de
  verificación (primeros/últimos caracteres) para comprobar el pegado.
- **Aviso inexacto:** «other networks will be lost». En redes EVM la misma
  dirección es recuperable (la propia DONACIONES-DECISION.md lo reconoce);
  asustar de más y además mal erosiona la confianza de quien sabe, y no
  protege a quien no sabe (puede enviar BNB u otro token BEP-20 creyendo
  cumplir «only BNB Smart Chain assets»).
- **Arreglo mínimo sin backend:** presets 3/5/10/25 USDT, QR solo-dirección
  vendorizado, huella `0xBFb1…4372` junto a la dirección, texto de destino
  («hosting, dominio y horas de re-verificación; meta: X»), aviso de red
  veraz, y alternativa sin cripto aunque sea «star + compartir» presentado
  como apoyo de primera clase, no como premio de consolación.

### 14.3 🟠 MEDIO — Sin prueba social ni cierre del bucle
- Nadie sabe si alguien ha donado alguna vez, ni el donante recibe nada
  (ni nombre en un muro, ni badge, ni email de gracias: no hay forma de
  dejar contacto). Donar aquí es gritar a un pozo. El diseño de muro/sufijo
  ya está decidido en DONACIONES-DECISION.md; hasta que exista, al menos
  una línea «donations so far: N» actualizada a mano.

---

## 43 · Conversión (donar / estrella / volver)

### 43.1 🔴 ALTO — Ningún CTA en el momento de valor
- El valor ocurre al encontrar el servicio y salir a su web. Ahí no hay
  nada: ni «¿te ahorró una tarjeta? ⭐», ni copiar/compartir resultado, ni
  guardar en una lista. La única petición de estrella está tras las 627
  tarjetas (y en el README tras ~950 líneas de tablas). Con 0 estrellas,
  además, no hay prueba social que mostrar: hay que pedirla donde duele
  no tenerla, no donde nadie mira.
- Los enlaces salientes (tabla y «official source») abren en la misma
  pestaña: el usuario se va y no vuelve; no queda ni pestaña abierta como
  recordatorio.

### 43.2 🔴 ALTO — Cero mecanismo de retorno
- El gancho natural del producto es «este free tier va a morir; entérate»,
  y existe el feed de cambios, pero no hay forma de suscribirse: sin RSS
  enlazado, sin email, sin «watch this repo», sin alertas por servicio o
  categoría, sin bookmark prompt. Cada visita es única y se pierde.
- **Arreglo barato:** RSS/Atom de `changes.json` + botón «🔔 Watch changes»
  (GitHub watch) en header y en cada tarjeta («alert me if this changes»
  → issue/watch). Es la conversión con más futuro de las tres.

### 43.3 🟠 MEDIO — Una sola puerta para cada intención
- Donar = solo cripto BEP-20. Estrella = solo al final. Contribuir =
  invisible desde la web (sin enlace a issues/CONTRIBUTING en home; el
  footer solo enlaza el JSON). Compartir = nada (sin botones ni tarjeta
  OG con imagen; `summary_large_image` sin `og:image`).
- Header sin navegación: no hay enlaces a /best/, /changes/, GitHub ni
  Support en la primera pantalla. Todo lo que convierte está fuera del
  viewport inicial.

---

## 45 · Sponsor listo

### 45.1 🔴 CRÍTICO — No existe oferta para sponsors, en absoluto
- Sin página /sponsor, sin tiers, sin precios, sin inventario (¿logo en
  home? ¿categoría patrocinada? ¿entrada destacada?), sin contacto
  (ni email), sin media kit, sin métricas de audiencia (sin analítica
  visible no hay ni visitas que enseñar), sin dominio propio, 0 estrellas.
  Un sponsor interesado hoy no tiene ni a quién escribir.
- **Pago imposible para una empresa:** solo USDT a una wallet anónima, sin
  factura/recibo, sin contrato, sin identidad fiscal. Ningún departamento
  de marketing aprueba eso. (La vía fiscal-host ya está identificada en
  DONACIONES-DECISION.md §10; sin ella, sponsor = solo individuos cripto.)

### 45.2 🟠 ALTO — Riesgo de marca para el sponsor que sí aparezca
- La promesa diaria no sostenida (13.1), 164/627 entradas «no free tier»
  dentro de un directorio de free tiers, servicios muertos listados
  (PlayHT, Relay.app…) y juicios `quality_tier` sin criterio publicado:
  patrocinar esto sin política editorial escrita (qué se vende: visibilidad,
  nunca posición en rankings ni veredictos; etiquetado «Sponsored» visible)
  expone al sponsor a parecer que compra el ranking — y al sitio, a que el
  primer sponsor lo parezca aunque no lo haga.
- Huecos: el CSS reserva `.ad-slot` oculto, pero no hay slot de sponsor
  diseñado (logo en footer/header, «supported by» vacío esperando). Un
  hueco vacío bien etiquetado («Your logo here — founding sponsor») vende;
  la ausencia total, no.

### 45.3 🟠 MEDIO — Lo que sí hay a favor (y no se enseña)
- 627 servicios en 59 categorías y 6 hubs /best/ = inventario segmentable
  por categoría (un sponsor de LLM APIs no quiere la home, quiere
  /best/free-llm-apis/). Dataset MIT reutilizable = audiencia dev real.
  Nada de esto está empaquetado: ni una línea «sponsor a category» en los
  hubs, que es donde el tráfico de intención comercial aterrizará.

---

## Orden de arreglo sugerido (impacto/esfuerzo)

1. Corregir la promesa diaria a la verdad + contador del bot (13.1) — es
   el activo que se vende a donantes y sponsors; si cae, cae todo.
2. `/support/` canónica + enlace en header + arreglar clases CSS (14.1/14.2).
3. CTA tras valor + RSS/watch de cambios (43.1/43.2).
4. Badges «unknown» y metodología/afiliados declarados (13.3/13.4).
5. Página sponsor mínima: tiers founding, inventario por categoría,
   política editorial, contacto — aunque el pago siga siendo USDT al
   principio (45.1/45.3).
