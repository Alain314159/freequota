# 49 — Red team: por qué la monetización falla a 52 pageviews, criterios de muerte y pivotes

Fecha: 2026-12-22 · Revisor 49/50 · Solo informe. Sin código, sin gasto,
sin publicar/contactar, sin Gemini.
Estado de partida (`data/monetizacion/PIZARRA.md`): 628 servicios
(462 con free tier), **52 pageviews, 0 donaciones**, bot 627/628,
117 pendientes de re-verificación. Sponsor publicado: 29 USDT/30 días
(`site/sponsor/index.html`). Dataset público MIT (`README.md`, `LICENSE`).

## Veredicto en una línea

**Hoy no hay un problema de monetización; hay ausencia de mercado
demostrado.** Con 52 pageviews (sin periodo especificado, lo cual ya es
un fallo de medición) ninguna vía —ads, donaciones, sponsor, dataset,
API— puede producir ingreso ni siquiera señal estadística. Seguir
optimizando el cobro antes de demostrar demanda es trabajar en el orden
equivocado. La pregunta correcta no es «¿cómo cobramos?» sino
«¿existe alguien que vuelva, comparta o pague, y cuánto cuesta
averiguarlo antes de parar?».

Matiz obligado: 52 pageviews **antes de un lanzamiento** no prueban que
el producto no tenga mercado; prueban que todavía no se ha hecho el
experimento. Por eso este informe no pide matar FreeQuota hoy: pide
**matar el esfuerzo de monetización sin fecha de caducidad** y sustituirlo
por un experimento con puertas numéricas y fecha de muerte escrita antes
de empezar.

## 1. La matemática que mata cada vía hoy

### Ads: ingreso de céntimos contra un mínimo de 100

Con el RPM de planificación ya usado en el repo ($0,50–2,00 por 1.000
pageviews, `data/GROWTH-PLAYBOOK.md` y `05-adsterra.md`):

- 52 pageviews × RPM $0,50–2,00 = **$0,026–0,104 de ingreso total**.
- El mínimo de payout cripto de Adsterra es **$100** (`05-adsterra.md`):
  hacen falta **50.000–200.000 pageviews acumuladas** solo para el primer
  cobro, es decir, entre ~1.000× y ~4.000× el tráfico registrado.
- Activar ads ahora compra tres cosas malas a cambio de cero: creatividades
  de baja calidad sobre una marca que vende «datos verificados», fricción
  de confianza justo en el lanzamiento, y una cuenta/saldo atrapado bajo
  el mínimo. Ads no es una vía a esta escala; es un impuesto a la reputación.

### Donaciones: 0 de 52 no dice nada, y eso es el problema

- Incluso con una conversión donante optimista del 1 % de pageviews,
  52 pageviews esperan **0,52 donaciones**; al 0,1 % (más realista para
  tráfico frío), **0,052**. Observar 0 es el resultado esperado aunque el
  flujo de donación fuera perfecto.
- Conclusión red team: **no se puede distinguir** «nadie quiere donar» de
  «nadie ha venido». Cualquier rediseño del ask, copy o muro de donantes
  hoy es decoración sin instrumento. Primero tráfico con intención y
  medición del funnel (clics al ask, copias de dirección); después, juicio.
- Fricción estructural que sí existirá cuando haya tráfico: pago solo en
  USDT BEP-20, copiando dirección a otra app (`01-donacion-ux.md`). El
  público que busca cosas gratis es, por selección, el menos propenso a
  pagar y el menos probable que tenga USDT en BSC listo. La vía de cobro
  filtra exactamente contra la audiencia.

### Sponsor: 29 USDT sin inventario que lo respalde

- Si las 52 pageviews fueran mensuales (el periodo no consta), el CPM
  implícito de 29 USDT sería **~558 USDT**, frente a CPM de referencia
  para audiencia dev de un dígito bajo (`08-sponsor-oferta.md`). A
  2.000 pageviews/mes en páginas con slot, el CPM implícito baja a 14,5;
  a 10.000, a 2,9 (`10-sponsor-slot.md`). Es decir: el precio solo se
  vuelve defendible con **40–200× el tráfico actual**.
- Hoy el comprador no compra alcance: compra fe. Y el checkout pide abrir
  un issue público en GitHub y enviar un pago irreversible a la misma
  dirección de donaciones, sin entregables cerrados ni informe prometido
  en la página. Para un negocio pequeño —el único que puede pagar 29 USDT
  sin departamento de compras— eso es fricción máxima por valor incierto.
- Riesgo adicional: vender «founding sponsor» sin audiencia quema el
  primer contacto con cada prospecto. Un «no» hoy por falta de tráfico
  suele ser un «no» también dentro de seis meses. La lista de prospectos
  es un activo que se gasta una vez; gastarla a 52 pageviews es quemarla.

### Dataset y API: el producto ya es gratis por diseño

- `data/services.json` completo (628 servicios) es público, MIT y está
  servido en estático; cualquiera puede reutilizarlo comercialmente o
  forkear la última versión (`16-dataset.md`, `18-api-mcp.md`).
- Por tanto **nadie pagará por acceso a los datos**. Lo único vendible es
  lo que el JSON no da: aviso de cambios, histórico, comodidad de consulta,
  frescura garantizada. Ninguna de esas cosas existe hoy como producto
  cobrable, y construir infraestructura de cobro (claves, cuotas, soporte)
  antes de que un solo usuario pida alertas es construir la caja
  registradora de una tienda sin clientes.
- MCP/API gratuita puede ser cuña de distribución (`18-api-mcp.md`), pero
  hay que llamarla por su nombre: **distribución, no monetización**. Cada
  hora en la cuña es una hora no gastada en conseguir los primeros
  1.000 usuarios que la usarían.

## 2. Por qué falla más allá del tráfico (causas estructurales)

1. **La audiencia se autoselecciona contra el pago.** Quien busca «free
   tier sin tarjeta» está optimizando por no gastar. Eso no impide
   monetizar (los directorios de herramientas lo hacen vía sponsor y
   afiliación de los propios servicios listados), pero sí significa que
   donación y pago directo del usuario son las vías más débiles, no las
   principales. El pagador natural es el servicio listado que quiere
   usuarios, no el usuario que quiere gratis.
2. **El uso es episódico, no recurrente.** Se consulta un free tier al
   montar un proyecto y no se vuelve en meses. Sin recurrencia no hay
   hábito, sin hábito no hay donación repetida ni suscripción. El único
   gancho recurrente real —«avísame si recortan el tier que uso»— no está
   productizado; el bot detecta cambios (627/628 con chequeo) pero el
   aviso al usuario final no existe como oferta.
3. **Sustitutos gratuitos y «suficientemente buenos».** Buscador general,
   listas awesome, la propia página de precios del servicio y un LLM que
   responde de memoria compiten contra FreeQuota. La ventaja defendible es
   verificación con fecha y fuente oficial; esa ventaja solo vale si el
   usuario la percibe en el momento de decidir, y a 52 pageviews casi
   nadie está presente en ese momento.
4. **Distribución cero demostrada.** Repo creado el 2026-12-17 con
   0 stars / 0 forks según `04-github-funnel.md`; sin lanzamiento hecho,
   sin dominio propio (regla: no gastar), subdominio `pages.dev`. El
   producto puede ser bueno y aun así no existir para el mercado.
5. **Coste de mantenimiento creciente contra ingreso cero.** 628 entradas,
   117 pendientes de re-verificación y 120 flags el 2026-12-22
   (`data/bot-status.json`). Cada servicio añadido aumenta la superficie
   que caduca. Si la verificación se atrasa, se erosiona justo el activo
   que justificaría cobrar: «verificado y al día». Un directorio de 628
   que se pudre vale menos que uno de 150 impecable.
6. **Medición insuficiente para decidir.** «52 pageviews» sin periodo, sin
   únicos, sin fuente, sin clics salientes ni clics al ask registrados en
   la pizarra. Sin esos números no hay kill criteria posible: solo
   opiniones. Esto es corregible gratis y es requisito previo a cualquier
   puerta de muerte.
7. **Coste de oportunidad.** Esta misma ronda son 50 agentes sobre
   monetización de un activo con $0. El esfuerzo de análisis ya supera con
   creces el valor esperado de corto plazo de todas las vías juntas. La
   señal red team más incómoda: **el proyecto está recibiendo más
   optimización de la que su demanda justifica**, y cada ronda adicional
   sin tráfico nuevo tiene retorno esperado ~0.

## 3. Criterios de muerte (kill criteria) propuestos

Principio: se mata por puertas fechadas y medibles, no por sensaciones.
Hay tres muertes distintas y conviene no confundirlas:

- **Muerte A — del esfuerzo de monetización** (dejar de optimizar cobro).
- **Muerte B — del crecimiento** (congelar alcance: no más servicios ni
  superficies nuevas; solo mantener lo verificado).
- **Muerte C — del proyecto** (archivar: snapshot final del dataset,
  aviso de última verificación, bot apagado o reducido).

### Puerta 0 — antes de contar (esta semana, coste 0)

Sin esto, ninguna otra puerta es interpretable:

- [ ] Analítica con periodo, únicos, fuente y clics salientes / clics a
      `#support` y `/sponsor/` visibles en una sola cifra semanal.
- [ ] Definir la ventana del experimento: p. ej. **90 días desde el
      primer lanzamiento público aprobado por Alain** (no desde hoy, que
      aún no ha habido lanzamiento; `21-lanzamiento.md` lo sitúa como
      «casi listo» para enero).
- [ ] Escribir las puertas 1–3 en la pizarra **antes** de lanzar. Mover
      los postes después es como no tenerlos.

### Puerta 1 — demanda mínima (día 30 tras lanzamiento)

Si tras la secuencia de lanzamiento aprobada (canales gratis, sin gasto)
se cumple **todo** lo siguiente, muere el esfuerzo de monetización (A)
y se congela el crecimiento (B) hasta nueva evidencia:

- < 1.000 pageviews acumuladas en 30 días, **y**
- < 25 stars en GitHub, **y**
- < 50 clics salientes a servicios listados (prueba de uso real, no solo
  visitas), **y**
- 0 consultas de sponsor, 0 donaciones, 0 peticiones de alertas/API.

Lectura: ni siquiera hay curiosidad. Seguir puliendo donaciones o sponsor
sería autoengaño. El activo pasa a modo mantenimiento mínimo.

### Puerta 2 — tracción sin dinero (día 90 tras lanzamiento)

Si hay tráfico pero no dinero, el diagnóstico cambia: el producto gusta
pero no monetiza en su forma actual. Disparadores (cualquiera):

- 1.000–10.000 pageviews/mes sostenidas y **0 ingresos** tras haber
  ofrecido sponsor founding a una lista corta y cualificada (p. ej.
  20 prospectos contactados con sí de Alain) → el sponsor a 29 USDT no
  tiene mercado a este tráfico: bajar precio no arregla la ausencia de
  inventario; se aparca hasta ≥10.000 pageviews/mes o se pivota (sección 4).
- ≥ 5.000 sesiones acumuladas y 0 donaciones con funnel medido (clics al
  ask > 0) → la donación USDT BEP-20 no convierte con esta audiencia:
  dejar de invertir en ella; mantener la dirección pasiva y nada más.
- Ads: no activar por debajo de ~10.000 pageviews/mes sostenidos; si se
  activa, apagar si el RPM medido a 30 días proyecta <$100 en 6 meses
  (criterio ya propuesto en `05-adsterra.md`).

### Puerta 3 — muerte del proyecto (día 90, o antes si se cumple)

Archivar (C) si se cumple cualquiera:

- < 300 pageviews/mes en el mes 3 tras lanzamiento **y** sin crecimiento
  mes a mes: no hay canal orgánico; sin gasto en dominio/ads (regla
  vigente) no hay palanca restante que no sea suerte.
- La cola de re-verificación supera de forma sostenida lo que se puede
  revisar (p. ej. > 25 % del dataset pendiente > 30 días): el activo
  «verificado» deja de ser verdad; mejor un snapshot honesto y fechado
  que un directorio que finge frescura.
- El coste de atención semanal (flags, issues, revisión) supera el tope
  que Alain fije por escrito (sugerencia: 2 h/semana) durante 4 semanas
  seguidas sin ingreso ni crecimiento que lo compense.

Archivar no es borrar: dataset MIT queda en GitHub con fecha de última
verificación, el sitio puede seguir estático a coste ~0, y el aprendizaje
(bot, pipeline, metodología) es reutilizable. La muerte C es barata
precisamente porque no hay dominio pago ni infraestructura cara.

### Lo que NO es criterio de muerte

- 0 donaciones a 52 pageviews (ruido, ver sección 1).
- Un lanzamiento flojo en un solo canal (la mediana de Show HN es baja;
  `21-lanzamiento.md`): se juzga la secuencia completa, no un post.
- Que un sponsor concreto diga no: se juzga la tasa sobre la lista corta.

## 4. Pivotes posibles (ordenados por coste de prueba, no por entusiasmo)

Cada pivote lleva su prueba mínima y su señal de muerte. Ninguno requiere
gasto; todos los que implican publicar/contactar necesitan sí de Alain.

| # | Pivote | Por qué podría funcionar donde lo actual no | Prueba mínima (gratis) | Señal de muerte |
|---|---|---|---|---|
| 1 | **Alertas de cambio como producto** («avísame si recortan el tier que uso») | Es el único dolor recurrente; el bot ya detecta cambios (627/628). Vende frescura, no datos que ya son MIT | Landing/CTA «quiero alertas» + lista de espera (RSS por servicio ya existe como base: `feed.xml`); medir registros 30 días | < 20 registros con ≥ 1.000 visitas a la oferta → no hay dolor pagable |
| 2 | **Estrechar el nicho** (p. ej. solo APIs de IA sin tarjeta, verificadas a fondo) | 628 servicios diluyen frescura y posicionamiento; un nicho estrecho es citable, buscable y patrocinable por los servicios de ese nicho | Página «best» del nicho como producto principal; comparar clics salientes/pageview contra el directorio general | El nicho no supera en clics salientes por visita al general en 60 días |
| 3 | **Distribución embebida: badge + dataset sindicado** (HF/Kaggle/GitHub Release) | El dinero no está en cobrar el dato MIT, sino en que otros sitios enlacen y traigan tráfico (`16-dataset.md`); el badge vivo ya existe | Publicar release citable + ficha HF regenerada (con sí); medir descargas, badges incrustados y referrers 60 días | 0 incrustaciones y 0 referrers tras 60 días → no es canal, es espejo |
| 4 | **MCP/API gratuita como cuña** hacia alertas/sponsor | Pone FreeQuota dentro del flujo del agente que decide qué API usar; canal que el SEO no da (`18-api-mcp.md`) | Endpoint estático/MCP mínimo con atribución y enlace; medir llamadas y clics de atribución | Uso sin atribución ni conversión a visitas/registros en 60 días → coste sin funnel |
| 5 | **Sponsor reempaquetado como patrocinio de nicho** (no CPM: «patrocina la categoría X, founding, informe de clics») | El pagador natural es el servicio listado; a bajo tráfico solo compra asociación y escasez, y hay que venderlo así, sin fingir alcance | Oferta cerrada con entregables e informe; lista corta de ~20 prospectos del nicho (con sí para contactar) | 0 respuestas positivas de 20 → aparcar sponsor hasta ≥10.000 pv/mes |
| 6 | **Afiliación divulgada donde exista programa** | Alinea cobro con el clic saliente que ya es la prueba de uso; no depende de que el usuario «done» | Verificar caso a caso qué servicios listados tienen programa compatible con cobro cripto/sin KYC documental; etiquetar siempre | Ningún programa compatible entre los servicios con más clics salientes → vía cerrada sin culpa |
| 7 | **Informe de datos puntual** («estado de los free tiers 2026»: % con tarjeta, recortes detectados) | Contenido único que nadie más tiene; sirve como lanzamiento, backlinks y prueba de autoridad ante sponsors | Un artículo de hallazgos con metodología (respetando reglas de cada canal; texto de HN a mano de Alain) | Sin tracción ni enlaces tras publicarlo en la secuencia aprobada → no repetir formato |
| 8 | **Congelar como activo pasivo** (no es rendirse: es el pivote por defecto si fallan 1–7) | Coste ~0 en Pages/GitHub; el dataset MIT sigue citable; libera atención para vías con demanda demostrada | Snapshot fechado, bot en mínimo o apagado, sin servicios nuevos | N/A — es el estado al que se cae por las puertas de la sección 3 |

Pivotes descartados por red team (no reabrir sin evidencia nueva):

- **Cerrar el dataset para cobrarlo**: destruye la confianza MIT y
  cualquiera forkea la última versión abierta (`18-api-mcp.md`).
- **Ads ahora**: ver matemática; céntimos contra reputación.
- **Subir el precio del sponsor o crear niveles** sin tráfico: dos precios
  sin inventario suenan a humo (`08-sponsor-oferta.md`).
- **Dominio pago / gasto en promoción**: fuera de las reglas vigentes y,
  además, no arregla la ausencia de demanda demostrada; un dominio no
  crea mercado.
- **Más servicios**: cada alta aumenta la cola de verificación (117
  pendientes hoy). El cuello no es cobertura; es demanda.

## 5. Recomendación operativa (impacto / esfuerzo / sí de Alain)

1. **Parar de optimizar monetización hasta tener tráfico medido.**
   Impacto: alto (libera la atención, que es el recurso escaso).
   Esfuerzo: cero. Necesita sí de Alain: sí, es una decisión de prioridad.
2. **Fijar por escrito ventana de 90 días desde el lanzamiento y las
   puertas 1–3 en la pizarra, antes de lanzar.** Impacto: alto (convierte
   «a ver qué pasa» en experimento con final). Esfuerzo: bajo.
   Necesita sí: sí (fechas y umbrales son suyos; los números de arriba son
   propuesta, no imposición — sin filtros no pedidos: Alain puede mover
   cualquier umbral, pero que quede escrito antes).
3. **Medición mínima semanal** (pageviews con periodo, únicos, fuente,
   clics salientes, clics a support/sponsor, stars, registros de
   alertas). Impacto: alto. Esfuerzo: bajo-medio (puede requerir código,
   fuera de esta tarea). Necesita sí: sí si implica tocar código.
4. **Probar el pivote 1 (alertas) como oferta antes de construirlo**:
   CTA + lista de espera. Es la única vía donde el pagador paga por algo
   que el JSON gratuito no da. Impacto: medio-alto si hay registros.
   Esfuerzo: bajo. Necesita sí: sí (publicar la oferta).
5. **No contactar sponsors ni activar ads hasta cruzar sus umbrales**
   (lista corta solo con oferta reempaquetada; ads solo ≥10.000 pv/mes).
   Impacto: medio (protege prospectos y reputación). Esfuerzo: cero.
   Necesita sí: no, es no hacer.

## Cierre red team

FreeQuota tiene un activo real —628 entradas verificadas contra fuente
oficial con bot diario— y cero evidencia de mercado: 52 pageviews sin
periodo, 0 donaciones, 0 stars según el funnel auditado. A esa escala, la
monetización no «falla»: **no ha empezado a poder fallar**, porque no hay
muestra. El riesgo verdadero no es cobrar mal; es seguir invirtiendo
atención en cobrar antes de saber si alguien viene, mientras la cola de
re-verificación (117) erosiona el único activo vendible. La salida no es
más ingenio de monetización: es un experimento de demanda con fecha de
muerte escrita, un pivote con dolor recurrente (alertas) probado antes de
construirlo, y la disciplina de congelar o archivar si las puertas no se
cruzan. Eso, y no otra ronda de optimización, es lo que convierte 52
pageviews en información útil.
