# 45 — Data stories: activos enlazables (borradores/esquemas)

Revisor 45/50. Solo esquemas: nada publicado, sin código, sin gasto.
Objetivo: convertir el dataset que ya existe en piezas que otros enlacen
(newsletters dev, blogs de indie hackers, listas «awesome», hilos de
discusión) y que traigan tráfico orgánico recurrente → donaciones/sponsor/ads
después. El activo no es el artículo: es la **tabla/gráfico actualizable con
fecha y metodología**, que el artículo solo presenta.

## Base verificada (2026-12-22, sobre `data/services.json`)

- 628 servicios: **462 con free tier (73,6 %), 166 sin free tier** documentados.
- De los 462 gratis: **250 sin tarjeta confirmada, 11 con tarjeta, 201 sin
  dato** en la página oficial (`card_required` vacío en 296/628 en total).
- **289 gratis «never»** (no expiran); **164 gratis sin tarjeta y sin
  expiración** a la vez. `expires` vacío en 164/628.
- Por categoría: llm-api 24/52 gratis (46 %), ai-infra 4/12 (33 %),
  ai-support 4/11 (36 %), ai-marketing 11/24 (46 %) frente a hosting 14/15,
  database 13/14, ai-education 27/29 (93 %).
- Sin free tier: trials de 14 días (22) y 7 días (21) son lo más común.
- `trains_on_data_free` solo está relleno en 60/628 (44 sí / 16 no) y
  `ads_free_tier` en 53/628: **no** dan para titular de población, solo para
  tabla de los conocidos.
- `changes.json`: 62 cambios registrados; bot con 627/628 entradas vigiladas.
- Verificación de entradas: 2026-12-17 a 2026-12-19.

### Reglas de honestidad para todas las piezas (no negociables)

1. Es un **directorio curado, no un censo del mercado**: decir «de los 628
   servicios que seguimos», nunca «del mercado» ni cuotas de mercado.
2. Todo titular lleva denominador y fecha: «250 de 462 (verificado dic 2026)».
3. «Sin dato» se muestra como categoría propia, no se reparte ni se oculta:
   es parte de la historia (las páginas oficiales no lo dicen).
4. Cada pieza enlaza metodología + fuente oficial por servicio; el gráfico
   lleva «Fuente: FreeQuota, services.json (MIT), actualizado <fecha>» y
   enlace de vuelta. Eso es lo que hace que enlacen a nosotros y no copien.
5. Nada de ranking «mejor» sin criterio declarado; ordenar por dato
   (sin tarjeta + no expira) sí, con el criterio escrito.

---

## Pieza 1 — «Free» que no es free (la principal)

- **Titulares EN:** "1 in 4 'free tiers' we tracked isn't a free tier" /
  "We checked 628 AI & dev services: 166 have no free tier at all"
- **Gancho:** 166/628 (26,4 %) son trial/créditos/recorte, documentados a
  propósito para no redescubrirlos. Trials: 14 días ×22, 7 días ×21.
- **Activo enlazable:** tabla filtrable «sin free tier» por categoría +
  gráfico de barras % gratis por categoría (llm-api 46 % vs hosting 93 %).
  Versión embebible/imagen con fecha para que la citen.
- **Esquema:** 1) el problema (listas que rotan) 2) qué contamos como free
  tier y qué no 3) el 26 % y dónde se concentra (infra, support, LLM API)
  4) trials disfrazados: duraciones típicas 5) cómo comprobarlo en 10 s por
  servicio (enlace a fichas) 6) metodología y límites.
- **Quién enlaza:** newsletters dev/IA, posts «free tools» que necesitan
  corregir su lista, discusiones sobre recortes de free tiers.
- **Enlaces internos:** home/filtros, `/methodology/`, `/changes/`.
- Impacto alto / esfuerzo bajo (datos ya existen). **Primera en salir.**

## Pieza 2 — Sin tarjeta y sin expiración: el subconjunto que importa

- **Titular EN:** "164 free tiers need no card and never expire"
- **Gancho:** de 462 gratis, solo 164 cumplen ambas; 250 sin tarjeta
  confirmada, pero en 201 la página oficial ni lo dice.
- **Activo:** lista corta enlazable (la «shortlist») + gráfico de embudo
  628 → 462 → 250 → 164. El embudo es la imagen que se comparte.
- **Esquema:** 1) por qué tarjeta/expiración son las dos trampas 2) el
  embudo 3) la shortlist por categoría 4) el hueco: 201 sin dato = las
  empresas no lo publican 5) aviso: límites reales siguen aplicando.
- **Quién enlaza:** comunidades de estudiantes/indie, «build for $0»,
  directorios de recursos sin tarjeta.
- Impacto alto / esfuerzo bajo. Complementa la 1 sin canibalizarla
  (1 = diagnóstico, 2 = lista útil).

## Pieza 3 — Dónde el free tier está muriendo (por categoría)

- **Titular EN:** "Free tiers are plentiful in hosting, scarce in LLM APIs"
- **Gancho:** contraste 93 % (hosting/database/education) vs 33–46 %
  (ai-infra, ai-support, llm-api, ai-marketing). Categorías con n<10 fuera
  del gráfico o marcadas como muestra pequeña.
- **Activo:** gráfico de barras ordenado con n visible por categoría;
  tabla descargable CSV (el dataset ya es MIT: ofrecer el corte hecho).
- **Esquema:** 1) mapa por categoría 2) hipótesis marcadas como hipótesis
  (coste de inferencia vs coste marginal ~0 en hosting) 3) qué significa
  si construyes sobre LLM APIs 4) metodología.
- **Quién enlaza:** análisis de industria, blogs de pricing/SaaS.
- Impacto medio-alto / esfuerzo bajo. Ojo: no afirmar causalidad.

## Pieza 4 — El reloj del free tier: expiraciones y resets

- **Titular EN:** "How free tiers expire: never, monthly reset, or gone in 7 days"
- **Gancho:** 289 «never»; el resto: resets mensuales/diarios, créditos de
  una vez que no se renuevan, trials de 7/14 días. `expires` es texto libre
  hoy: antes de publicar hay que agruparlo en 5–6 clases a mano (una pasada
  de clasificación, sin código nuevo si se hace en la propia pieza).
- **Activo:** gráfico de clases de expiración + tabla «créditos que no se
  renuevan» (la trampa menos visible).
- **Esquema:** 1) taxonomía de expiración 2) conteos 3) casos tipo por clase
  (con fuente oficial) 4) regla práctica: qué mirar antes de depender de uno.
- Impacto medio / esfuerzo medio (clasificación manual previa).

## Pieza 5 — Lo que las páginas de pricing no dicen

- **Titular EN:** "Half of pricing pages don't say if a card is required"
- **Gancho:** `card_required` sin dato en 296/628 (47 %); entre los gratis,
  201/462. Es un hallazgo sobre transparencia, no sobre generosidad.
- **Activo:** gráfico «dice / no dice» por categoría + lista de los que sí
  lo dicen claro (ejemplos positivos, sin señalar culpables sin verificar).
- **Esquema:** 1) medimos lo que la página oficial afirma, no lo que
  probamos creando cuentas 2) el 47 % 3) por qué importa (sorpresa en
  checkout) 4) invitación a corregir con fuente (funnel de contribuciones).
- **Quién enlaza:** UX/pricing, defensa del consumidor dev.
- Impacto medio / esfuerzo bajo. Refuerza confianza = donaciones.

## Pieza 6 — ¿Entrenan con tus datos en el plan gratis? (con cautela)

- **Titular EN:** "Of the 60 free tiers that say, 44 train on your data"
- **Gancho real pero parcial:** 44 sí / 16 no **de 60 con dato**; 568 sin
  dato. El titular debe llevar el «of the 60 that say» o no sale.
- **Activo:** tabla de los 60 con fuente; el hueco de 568 es parte del dato.
- **Esquema:** 1) qué dice cada uno 2) el silencio como dato 3) cómo
  leerlo sin exagerar. Antes: ampliar cobertura de este campo en llm-api
  (52) si se quiere titular más fuerte — trabajo de verificación, no de código.
- Impacto alto potencial / esfuerzo medio-alto. No publicar sin el
  denominador en el titular.

## Pieza 7 — Diario de cambios: el free tier se mueve (serie recurrente)

- **Titular EN (serie):** "Free-tier changes this month: <n> tracked"
- **Gancho:** `changes.json` ya tiene 62 registros y el bot vigila 627/628;
  cada mes hay historia nueva sin inventar nada. Es el activo que hace que
  enlacen **cada mes**, no una vez.
- **Activo:** página `/changes/` como destino canónico + resumen mensual
  corto (qué se recortó, qué mejoró, qué cerró) con fuente por cambio.
- **Esquema fijo:** 1) 3 cambios que importan 2) tabla completa del mes
  3) «sin cambios verificados» también se dice. Distinguir siempre
  «página cambió, pendiente de reverificar» de «límite cambió» (regla del bot).
- Impacto alto a plazo / esfuerzo bajo recurrente. Necesita constancia;
  si se abandona, resta credibilidad: solo arrancar si se mantiene.

## Pieza 8 — Stack $0 por caso de uso (evergreen enlazable)

- **Titular EN:** "A $0 stack from verified free tiers: <caso>"
  (p. ej. API LLM + hosting + database + auth, todo sin tarjeta/no expira)
- **Gancho:** cruzar `use_cases`/`category` con sin-tarjeta + never (164)
  da stacks concretos, no listas genéricas. Ya existen `/best/*` y
  `/compare/*`: esta pieza los enlaza, no los duplica.
- **Activo:** tabla del stack con límite real y fuente por pieza + fecha;
  actualizable cuando un componente cambie (vía pieza 7).
- **Esquema:** 1) el caso 2) pieza a pieza con su límite 3) dónde se rompe
  al crecer 4) alternativas del directorio.
- Impacto medio / esfuerzo medio. Una por caso, sin prisa; evergreen SEO.

---

## Orden sugerido y qué necesita sí de Alain

1. Pieza 1 + 2 (mismo trabajo de datos, dos ángulos) → 7 (serie) → 3 → 5.
2. 4 y 6 solo tras su pasada de clasificación/cobertura; 8 cuando haya tráfico.
3. Todo esto es borrador: **publicar, crear páginas nuevas o difundirlo
   fuera necesita sí de Alain** (regla vigente: sin lanzar/publicar/contactar).
4. Formato cuando se apruebe: página en el sitio (destino canónico
   enlazable) + versión corta para compartir; gráfico como imagen con
   fuente y fecha incrustadas; CSV del corte junto al dataset MIT.
5. Medir: enlaces entrantes y pageviews por pieza antes de hacer la
   siguiente; si la 1 no trae nada, no escalar a la serie mensual.
