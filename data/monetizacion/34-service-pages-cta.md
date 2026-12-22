# 34 — CTA en páginas de servicio: claim, corrección y upsell a sponsor

Fecha: 2026-12-22. Alcance: revisión del repo `free-tier-directory`, sin código,
sin contactar a nadie, sin gasto. Estado de partida (PIZARRA.md): 628 servicios
/ 462 con free tier / 166 sin free tier, 52 pageviews, 0 donaciones.

## Veredicto en una línea

Las 628 páginas de servicio —la superficie que un dueño de servicio y un
visitante de buscador van a pisar— hoy no tienen **ningún** CTA accionable:
ni corregir un dato, ni reclamar la ficha, ni llevarse el badge; solo un
«Sponsor» genérico en el pie. Es el hueco de monetización más barato de cerrar
(un bloque de plantilla) y el único que convierte sin tráfico: el dueño que
busca su propio nombre llega con intención máxima aunque el sitio tenga 52
pageviews. Pero el orden importa éticamente: **corregir es gratis siempre,
claim es gratis siempre, y el sponsor se ofrece después y aparte** — si el
upsell se mezcla con la corrección, parece peaje por arreglar un dato, y eso
mata la confianza que es el único activo vendible del directorio.

## Evidencia: qué hay hoy

Verificado contando sobre las páginas generadas en `site/services/*/index.html`
(628) y leyendo `scripts/gen_pages.py`, `site/app.js`, `site/sponsor/`,
`site/badge/`, `site/methodology/`:

| CTA | En página de servicio | Dónde sí existe |
|---|---|---|
| «Report an error» / corregir dato | **0/628** | Solo en las tarjetas de la home: `reportErrorUrl()` en `site/app.js:51` genera un issue de GitHub pre-rellenado (`[data] Wrong info: <nombre>`, con página y preguntas guía) |
| «Is this your service?» / claim | **0/628** | En ningún sitio |
| Badge «free tier verified» | **0/628** enlazan a `/badge/` | `/badge/` existe con badge estático y badge vivo por servicio (Worker `/badge/<id>.svg`, verde con fecha o rojo si desaparece el free tier), pero está huérfano: ninguna ficha lo ofrece a su dueño |
| Sponsor | 628/628, solo como enlace de pie | `/sponsor/`: founding 29 USDT / 30 días BEP-20, placement etiquetado, «paid placement never affects ranking», alta por issue de GitHub |
| Donación | 0/628 | Home (`#support`), `/about/`, README |

La asimetría es el problema: la home —donde el visitante ya está dentro—
tiene corrección en un clic; la ficha estática —donde aterriza quien busca
«<servicio> free tier» en un buscador, incluido el propio dueño— no tiene ni
eso. La página de ejemplo (`site/services/groq/index.html`) termina en
fuente/fecha/«Visit Groq» + alternativas + pie. Quien detecta un error ahí
tiene que irse a `/methodology/` (sección Corrections: «open an issue or pull
request on GitHub with the official page proving the current limit») o
adivinar el repo. Cada paso extra es una corrección que no llega, y las
correcciones de dueños son el dato más valioso que puede entrar gratis.

### Por qué el dueño querría tocar su ficha (dato, no hipótesis)

El dataset tiene huecos que solo el dueño puede cerrar rápido y que hoy se
muestran como desconocidos (conteo sobre `data/services.json`, 628):

- `card_required` sin declarar: **296/628 (47%)**. Es el segundo dato que el
  visitante mira; una ficha «Card: unknown» compite mal contra una «No card».
- `expires` desconocido/ausente: 164/628. `paid_from` ausente: 106/628.
- Campos de decisión casi vacíos: `commercial_use_free` ausente en 574/628,
  `trains_on_data_free` en 568/628.

Eso da al claim un beneficio honesto y no monetario que ofrecer: «tu ficha
dice *unknown* en tarjeta/expiración; si tu página oficial lo declara, lo
actualizamos con esa fuente». No es un favor al dueño ni una amenaza: es
completar un dato público con fuente oficial, el mismo estándar que para
cualquiera. Y cada hueco cerrado mejora el producto para todos los visitantes
siguientes, pague o no pague nadie.

Nota de higiene detectada de paso: `/badge/` dice «FreeQuota tracks 627
services» (628 reales). Si se enlaza desde las fichas, corregir ese número o,
mejor, no poner cifra que caduca.

## La regla ética que gobierna todo el diseño

Tres líneas rojas, derivadas de lo que `/sponsor/` y `/methodology/` ya
prometen públicamente («paid placement never affects ranking, inclusion,
limits or verification»):

1. **La exactitud no se vende.** Corregir un límite, una tarjeta o un «no
   free tier» es gratis, sin cuenta de pago, sin sponsor previo, y con el
   mismo estándar probatorio (página oficial) pague o no el servicio. Nunca
   «paga para corregir», nunca «paga para quitar el 🚫», nunca revisión más
   rápida para quien paga sin decirlo (y mejor no vender velocidad de
   revisión en absoluto: con un solo mantenedor, prometer SLA es vender
   humo y crea la apariencia de que el no-pagador espera a propósito).
2. **El claim no concede control editorial.** Reclamar ≠ poder editar la
   ficha, suavizar notas de decisión, borrar el historial de recortes ni
   vetar alternativas. Claim solo acredita «soy del equipo» a efectos de
   badge, avisos de cambio y contacto sponsor. Si el claim diera control, el
   directorio dejaría de ser verificación independiente y pasaría a ser
   escaparate — invendible como sponsor y como dataset.
3. **El upsell nunca condiciona ni se disfraza.** Sponsor se ofrece en un
   bloque separado, etiquetado, después de la vía gratuita, con el precio y
   el «no afecta ranking/límites/verificación» a la vista. Nada de
   pre-marcar interés, nada de meter el sponsor dentro del formulario de
   corrección como paso, nada de lenguaje de presión («tu ficha está
   incompleta, patrocina para completarla» = extorsión percibida).

Corolario práctico: **en las 166 fichas sin free tier no va upsell de sponsor
en la ficha.** Ahí un «patrocina» junto al veredicto «no free tier» se lee,
inevitablemente, como «paga y lo quitamos», aunque el texto diga lo contrario.
Esas fichas llevan corrección + claim (si el veredicto está mal, que lo
demuestren con fuente oficial, gratis) y el sponsor queda en el pie genérico
como hoy. Lo mismo en fichas con recorte reciente (`/changes/`): nada de
upsell pegado a una mala noticia sobre ese servicio.

## Diseño propuesto: un bloque «owner box» al final de cada ficha

Posición: después de la línea de fuente/fecha y **después** de alternativas
(no competir con la tarea del visitante, que es decidir y salir a «Visit
<servicio>»; no intercalar entre la tabla y la fuente). Un solo bloque, tres
líneas, jerarquía decreciente. Copia exacta propuesta (la ficha es EN):

> **Is this your service, or is something wrong?**
> Corrections are free and always will be — paid placement never changes a
> listing's limits, status or ranking.
> - [Report an error] — wrong limit, card or expiry? Tell us with a link to
>   the official page and we'll re-verify.
> - [Claim this listing] — get the live «free tier verified» badge for your
>   site/README and a heads-up when we flag a change on your pricing page.
> - Want to support the verification work? [Founding sponsorship: 29 USDT /
>   30 days] — labelled placement, no effect on ranking. *(solo fichas con
>   free tier; ver corolario)*

Por qué así:

- **Corrección primero y para todos** (no solo dueños): reutiliza tal cual el
  patrón ya probado en la home (`reportErrorUrl`, issue pre-rellenado con
  nombre, id, URL de la ficha y preguntas guía). Paridad home↔ficha, cero
  backend nuevo, cero cuentas. Es el 80% del valor por el 10% del esfuerzo.
- **Claim como issue pre-rellenado distinto**, no como sistema de cuentas.
  Con 52 pageviews construir registro/login/verificación de dominio es
  sobreingeniería; el claim v1 es un issue con título
  `[claim] <nombre> (<id>)` y cuerpo que pide: relación con el servicio,
  URL oficial, y dos casillas opcionales (quiero el badge / me interesa el
  founding sponsorship). El mantenedor verifica a mano que quien escribe
  plausiblemente es del equipo (cuenta de GitHub de la org, correo de dominio
  citado en el issue, etc.) antes de dar por reclamada la ficha. Sin
  verificación no se concede nada — y como el claim no concede control
  editorial (regla 2), el riesgo de suplantación queda acotado a «alguien
  pidió un badge ajeno», que además enlaza a la ficha correcta.
- **El badge es el anzuelo gratuito y el canal de distribución.** Ya existe
  (estático + vivo por slug en el Worker). En la ficha del dueño, el snippet
  debe venir **pre-rellenado con su slug**, no con el ejemplo
  `google-gemini-api` de `/badge/`: copiar-pegar sin editar. Cada badge
  embebido es un backlink a `/services/<id>/` y tráfico de intención alta —
  probablemente vale más que los 29 USDT en esta etapa. Gratis para siempre:
  cobrar por el badge mataría justo el bucle que trae dueños.
- **Sponsor como tercera línea, no como banner.** Mismo precio y condiciones
  que `/sponsor/` (29 USDT/30 días, BEP-20, etiquetado, sin efecto en
  ranking); la ficha solo enlaza allí, no duplica dirección de pago ni
  condiciones (una sola fuente de verdad, menos superficie de error de red:
  el aviso «solo BEP-20» ya vive en `/sponsor/`).

### Qué NO hacer (tentaciones a descartar explícitamente)

- **«Verified owner» como insignia de prestigio en la ficha.** «Verified» en
  FreeQuota ya significa «dato verificado contra página oficial el día X»;
  reutilizarlo para el dueño confunde y sugiere aval comercial. Si algún día
  se marca ficha reclamada, que sea «Listing claimed by the <servicio> team»
  en texto neutro, sin check dorado ni ventaja visual en listados.
- **Formulario propio / cuentas / panel de dueño.** Backend, abuso, spam,
  contraseñas, RGPD: todo coste, cero demanda demostrada. GitHub issue es
  feo para un dueño no-dev, sí — es la fricción conocida de la v1 y se acepta
  hasta que haya señal (ver umbrales abajo). No publicar un correo personal
  como alternativa sin decidirlo Alain: un buzón público sin filtrar es spam
  y suplantación.
- **Paywall de datos «premium» para dueños** (estadísticas de su ficha,
  clics salientes). Hoy no hay analítica por servicio que vender y prometerla
  sería inventar; si algún día existe, vender *medición* es ético, vender
  *exactitud* no. Fuera de alcance hasta tener tráfico que medir.
- **Urgencia/escasez fabricada** («solo 3 founding spots») si no es verdad
  operativa. Si el founding se limita de verdad (p. ej. un sponsor por
  categoría para no diluir), decirlo con el número real; si no, no decirlo.

## Impacto / esfuerzo, con los números de hoy

Honestidad primero: con 52 pageviews totales, el ingreso esperado a corto
plazo de este bloque es **~0 USDT**. No es una palanca de caja inmediata; es
infraestructura de conversión lista antes de que llegue el tráfico, y su
retorno inicial es en datos y backlinks, no en dinero:

| Pieza | Esfuerzo (cuando Alain dé el sí) | Impacto esperado | Riesgo |
|---|---|---|---|
| 1. «Report an error» en las 628 fichas (paridad con home) | S: portar el patrón `reportErrorUrl` a la plantilla de ficha en `gen_pages.py` | Correcciones que hoy se pierden; cada una sube la calidad del activo que se vende a sponsors | Spam de issues: bajo, GitHub exige cuenta; plantilla ya pide fuente oficial |
| 2. Owner box con claim (issue pre-rellenado) + badge con slug propio | S–M: bloque en plantilla + texto; sin backend | Primer canal dueño→FreeQuota; badges = backlinks y tráfico cualificado; lista de dueños interesados sin contactar a nadie | Suplantación acotada (regla 2); fricción GitHub para no-devs |
| 3. Línea sponsor en owner box (solo fichas con free tier) | S: una línea + enlace a `/sponsor/` | El único momento en que un pagador plausible está mirando su propia ficha; convierte el founding de página huérfana a oferta contextual | Percepción de peaje si se mezcla con corrección → mitigado por orden, separación y exclusión de fichas sin free tier |
| 4. Registro de claims / avisos automáticos al dueño | L: backend, verificación, correo | Solo con demanda demostrada | Sobreingeniería hoy; no hacer |

Orden de ejecución si se aprueba: 1 → 2 → 3 en el mismo cambio de plantilla
(es un bloque), pero conceptualmente 1 es innegociable aunque 3 se rechace:
una ficha sin vía de corrección es un defecto de confianza, no una decisión
de monetización.

### Señales para decidir el siguiente paso (sin inventar métricas)

- Contar, aunque sea a mano al principio: issues `[data] Wrong info` que
  vengan de ficha (el cuerpo ya incluye la URL de la ficha, distinguible de
  la home), issues `[claim]`, badges embebidos (referers / búsqueda del
  slug del Worker), clics a `/sponsor/` desde ficha si la analítica
  agregada existente lo permite sin PII (verificar la lista de eventos
  permitidos del Worker antes de añadir nombres de evento nuevos).
- Umbral para construir claim «de verdad» (verificación de dominio, panel):
  ≥3 claims reales de dueños distintos, o 1 sponsor pagado que pida gestión.
  Antes de eso, issue + mano es suficiente y más seguro.
- Umbral para revisar precio/formato del upsell: primer sponsor pagado o
  ~10.000 pageviews/mes (mismo orden que el informe 05 propone para ads);
  hasta entonces 29 USDT founding es precio de apuesta pequeña y no hay datos
  para optimizarlo.

## Qué necesita el sí de Alain

1. **Publicar el bloque en las fichas** (cambio en `gen_pages.py` + regenerar
   + desplegar): es código y publicación, fuera de este informe. Incluida la
   decisión de excluir el upsell de las 166 fichas sin free tier.
2. **La copia exacta** del owner box (arriba) o su variante: especialmente la
   frase «Corrections are free and always will be», que es un compromiso
   público permanente — vale la pena asumirlo a sabiendas, porque es
   exactamente lo que hace creíble el sponsor.
3. **Si el claim promete «heads-up» de cambios al dueño**: hoy el bot marca
   flags para revisión humana y no avisa a nadie externo; prometer aviso
   implica un proceso manual (comentar en el issue de claim cuando su ficha
   se marque). Viable con 0–3 claims; que Alain confirme que quiere asumirlo
   o se quita esa promesa de la copia.
4. Nada de contactar dueños, nada de gasto, nada de cuentas nuevas: todo el
   diseño es entrante (inbound) vía issue, coherente con las reglas de la
   pizarra.

## Resumen para la pizarra

Fichas hoy: 0/628 con corrección, claim o badge; sponsor solo en el pie.
Propuesta: un owner box al final de cada ficha — corrección gratis primero
(paridad con la home), claim gratis con badge pre-rellenado por slug después,
sponsor founding (29 USDT/30 días, etiquetado, sin efecto en ranking) como
tercera línea y **nunca** en fichas sin free tier ni pegado a una corrección.
Ingreso inmediato esperado ~0 con 52 pageviews; el retorno es datos mejores
(296 fichas con tarjeta desconocida que el dueño puede cerrar con fuente
oficial), backlinks de badges y estar listo cuando un dueño —el pagador más
plausible— aterrice en su propia ficha. Esfuerzo S, un bloque de plantilla,
sin backend ni cuentas hasta ≥3 claims reales.
