# 48 — Priorización ICE: los 10 próximos movimientos (desde el growth playbook)

Revisor 48/50 · 2026-12-22 · Solo informe: sin código, sin gasto, sin publicar/contactar, sin Gemini.
Fuentes: `data/GROWTH-PLAYBOOK.md` (2026-12-17, con 389 servicios; hoy son 628),
`data/monetizacion/PIZARRA.md` e informes 01–40 ya entregados, y estado del repo hoy.

Estado de partida (pizarra): **628 servicios / 462 gratis, 52 pageviews, 0 donaciones,
bot 627/628, 117 pending**. Reglas que mandan sobre el playbook: sin gastar, sin dominio
pago, sin lanzar/publicar/contactar sin sí de Alain, sin identidad falsa, sin IA encubierta
donde esté prohibida.

## Método ICE (y sus límites aquí)

ICE = Impact × Confidence × Ease, cada factor 1–10; máximo 1.000.

- **Impact**: efecto esperado sobre el objetivo real — primeros 100 USDT cobrables y
  tráfico que componga — en los próximos ~60 días, no en abstracto.
- **Confidence**: evidencia detrás de la estimación (datos del repo, informes previos,
  cifras del playbook con fuente), no optimismo.
- **Ease**: inverso del esfuerzo de ejecución (10 = menos de 1 hora; 5 = varios días).
  Las puertas de aprobación de Alain **no** bajan el Ease; van en su columna, porque un
  «sí» no es esfuerzo, es decisión.

Advertencia honesta: con 52 pageviews y 0 donaciones no hay ninguna tasa de conversión
medida en FreeQuota. Toda cifra de conversión viene de terceros (playbook) y por eso
ningún Confidence pasa de 9 y los movimientos de conversión pura puntúan menos que los
de medición y distribución: hoy el cuello de botella es que nadie entra (informe 04),
no que quien entra no pague.

## Ranking ICE — top 10

| # | Movimiento | I | C | E | ICE | ¿Sí de Alain? |
|---|---|---|---|---|---|---|
| 1 | Arreglo exprés del funnel de GitHub | 6 | 9 | 10 | **540** | Sí, para tocar el repo público |
| 2 | Indexación + medición: Search Console, sitemap, eventos | 8 | 8 | 8 | **512** | Sí, cuenta de Google |
| 3 | Definir el producto sponsor (qué se vende exactamente) | 9 | 7 | 8 | **504** | Sí, precio y entregable |
| 4 | CTA en las 628 fichas: reclamar / corregir / badge | 8 | 8 | 7 | **448** | Sí, para publicar el cambio |
| 5 | Triaje de los 117 pending y prueba de frescura visible | 7 | 8 | 6 | **336** | No para triar; sí para publicar cambios de datos |
| 6 | Reconstrucción del bloque de donación | 6 | 8 | 7 | **336** | Sí, importes y copy |
| 7 | Ampliar alternatives/compare curados + enlazado interno | 8 | 6 | 6 | **288** | Sí, para publicar páginas |
| 8 | «State of Free Tiers» / página de estadísticas citable | 8 | 6 | 5 | **240** | Sí, para publicar |
| 9 | Sindicación del dataset + API JSON/MCP | 7 | 6 | 5 | **210** | Sí, publicar en cada plataforma |
| 10 | Preparación del lanzamiento secuenciado (enero) | 10 | 4 | 5 | **200** | Sí, canal por canal; texto HN a mano suya |

ICE ordena por retorno por esfuerzo, **no es el orden de ejecución**: el nº 10 se prepara
en paralelo y se ejecuta el último (depende de 1–8), y el nº 3 debe estar cerrado antes
de cualquier outreach aunque el nº 1 se haga antes por ser de una hora.

## Los 10, uno a uno

### 1. Arreglo exprés del funnel de GitHub — ICE 540
Playbook «Now» nº 8. Evidencia (informe 04, verificado hoy): 0 stars/watchers/forks,
descripción del repo aún dice «627» cuando el dataset dice 628, solo 5 de 20 topics
posibles (faltan `free-api`, `llm-api`, `open-data`…), y no consta campo homepage hacia
freequota.pages.dev. Es la superficie de descubrimiento gratuita que ya existe y está
al 25 %. Impact 6 (no crea tráfico de la nada, pero deja de desperdiciar el que llegue
y el que traiga el lanzamiento); Confidence 9 (hechos comprobados, arreglo mecánico);
Ease 10 (<1 h: descripción, topics, homepage, revisar FUNDING.yml que ya existe).
Éxito: descripción y topics correctos; a partir de ahí, stars/semana como métrica.

### 2. Indexación + medición — ICE 512
Playbook «Now» nº 4 y nº 9. Evidencia (informe 11): robots/sitemap/canonical están bien,
pero falta dar de alta Search Console y enviar el sitemap, hay un `lastmod` en el futuro
y 135 páginas sin enlazado interno suficiente. Cloudflare Web Analytics ya está en la
home; faltan los eventos que importan (búsqueda con cero resultados = lista de servicios
que faltan; `outbound_click` = la conversión real). Sin esto, sponsor y donaciones se
venden a ciegas y ningún experimento posterior es interpretable. Impact 8 (desbloquea
SEO, la única fuente de tráfico compuesto sin gasto, y toda medición futura);
Confidence 8; Ease 8 (alta + envío + arreglo de fechas; los eventos, algo más).
Éxito: sitemap aceptado, primeras queries en Search Console, eventos registrando.

### 3. Definir el producto sponsor — ICE 504
Playbook: la escalera de dinero pone sponsor/featured primero, y «un founding sponsor de
100 USDT = objetivo, sin depender de tráfico». Evidencia (informes 08 y 10): hoy
`/sponsor/` cobra 29 USDT/30 días por una colocación **no definida en ninguna parte**
(ni dónde, ni formato, ni cuándo empieza, ni cuántos slots). No se puede vender —ni
Alain puede aprobar outreach— sobre un entregable indefinido. El diseño ya está hecho
en el informe 10 (slot único exclusivo etiquetado, fuera de las listas ordenadas,
home + `/best/` + línea en README) y los prospectos segmentados en el 09; falta
decidir y escribirlo en la página, con reglas de confianza del playbook nº 3
(pago = etiquetado Sponsored, nunca mueve el ranking orgánico; `/methodology` ya existe).
Impact 9 (único movimiento que puede cerrar los 100 USDT con un solo cliente);
Confidence 7 (el precio es defendible según comparables del playbook, pero con 52 pv
la venta es por encaje/fundacional, no por audiencia: nadie ha dicho que sí todavía);
Ease 8 (decisión + texto de página, sin construir nada nuevo).
Éxito: página que un proveedor entiende y puede pagar sin reunión. **Contactar sigue
necesitando sí destinatario a destinatario** (plantillas listas en informe 38).

### 4. CTA en las 628 fichas: reclamar / corregir / badge — ICE 448
Playbook «Linkable assets» nº 5 (claim + badge loop). Evidencia (informe 34): las 628
páginas de servicio no tienen ningún CTA accionable —ni corregir un dato, ni reclamar
la ficha, ni llevarse el badge— solo un «Sponsor» genérico en el pie. El badge ya
existe (`site/badge/`); falta el bucle: cada proveedor que lo incrusta = un backlink y
una relación comercial caliente para el nº 3. Impact 8 (convierte la superficie mayor
del sitio en canal de backlinks y de prospectos sponsor); Confidence 8 (mecanismo
probado por SaaSHub según playbook; el hueco está verificado en el repo); Ease 7
(plantilla única generada, pero hay que diseñar claim sin cuentas ni KYC).
Éxito: CTA visible en ficha; métricas: correcciones recibidas, badges incrustados.

### 5. Triaje de los 117 pending y frescura visible — ICE 336
Playbook nº 9 (la frescura visible por entidad es lo que citan buscadores e IA; páginas
citadas, 25,7 % más nuevas). Evidencia: 117 flags pendientes de re-verificación
(pizarra; el README reporta 120 el 2026-12-22) sobre un dataset cuya última verificación
completa es del 2026-12-19. La marca entera es «verificado a diario»; cada semana de
pending sin triar erosiona justo lo que se vende en los nº 3, 6 y 8. Impact 7 (no trae
tráfico, protege el activo que monetiza todo lo demás); Confidence 8; Ease 6 (trabajo
de revisión real, no automatizable sin bajar el listón; el bot no edita solo).
Éxito: pending por debajo de ~20 y fecha de verificación visible y honesta por ficha.

### 6. Reconstrucción del bloque de donación — ICE 336
Playbook «Now» nº 6. Evidencia (informes 01, 02, 03, 36): presets $3/$5/$10/$25 con $5
preseleccionado (por debajo del mínimo de retiro de Binance según informe 03), sin QR ni
deep-link, la prueba de confianza (bot, fechas, metodología) no está junto al botón y el
muro de donantes vacío promete lo que aún no hay. Arreglo: presets 10/25/50/100 USDT con
el segundo preseleccionado, QR + copiar, aviso BEP-20 claro sin asustar, prueba de
proceso al lado del botón, termómetro **solo tras la primera donación**. Impact 6, no más:
la matemática del playbook dice que 10 donantes × $10 exige 625–10.000 visitantes según
conversión (0,1–1,6 %); con 52 pv el bloque perfecto sigue rindiendo ~0 hasta que haya
tráfico. Se hace porque es barato y porque el lanzamiento (nº 10) no debe pillar el
bloque roto. Confidence 8; Ease 7. Éxito: bloque listo antes de enero; la métrica real
(donaciones) solo se lee tras el lanzamiento.

### 7. Ampliar alternatives/compare curados + enlazado interno — ICE 288
Playbook «Now» nº 2. Estado hoy: 20 páginas alternatives y 15 compare generadas, 6 hubs
`/best/`, 628 fichas. El playbook pide ~50 alternatives (≥4 alternativas reales) y 30–50
compare curados, **nunca combinatorios** (75.466 pares = spam), y las alternatives
convierten 8,43 % de media frente a 0,5–2 % del contenido blog. Sumar el enlazado
interno de las 135 páginas huérfanas del informe 11. Impact 8 (es la apuesta SEO de
mayor intención de búsqueda); Confidence 6 (la cifra de conversión es de terceros y el
dominio es un subdominio gratuito, sin autoridad aún); Ease 6 (generación desde el
dataset, pero curaduría real por página: sin eso es thin content).
Éxito: 50/30 páginas con contenido sustantivo, indexadas según Search Console (nº 2).

### 8. «State of Free Tiers» / estadísticas citables — ICE 240
Playbook «Linkable assets» nº 1 y nº 6. Estadísticas que nadie más tiene, computadas del
dataset (% que exige tarjeta, % recortado, mediana de `paid_from` por categoría), con
anclas por estadística y botón de copiar cita; las páginas de estadísticas ganan 4,25×
dominios referentes por página (Foundation, vía playbook). El informe 35 ya marca la
línea: prueba de proceso verificable, cero cifras de audiencia inventadas. Es también la
munición del artículo de datos de dev.to previo al lanzamiento (nº 10) y del media kit
(informe 37). Impact 8; Confidence 6 (el activo es único, la difusión no está garantizada);
Ease 5 (cómputo + redacción cuidada; se regenera con cada dataset).
Éxito: página publicada y citada al menos una vez fuera; si en 90 días nadie la enlaza,
no se invierte más en ella.

### 9. Sindicación del dataset + API JSON/MCP — ICE 210
Playbook «Linkable assets» nº 3 y nº 4. Informes 16 y 18 coinciden: canal de
descubrimiento y atribución, no producto de pago (el dataset ya es público y MIT;
lo vendible sería frescura + avisos, y eso es fase posterior). Hugging Face + Kaggle +
Zenodo DOI + CITATION.cff, y JSON estático con OpenAPI → directorios de APIs; MCP
(`search_free_tiers`, `recent_changes`) → registro oficial, citado dentro de clientes IA.
Impact 7 (llega a devs y agentes en el momento de decidir, el público que dona y el que
compra sponsor); Confidence 6; Ease 5 (varias plataformas, cada una con su sí de Alain
para publicar; el MCP es construcción nueva). Orden interno: primero sindicación
(solo empaquetar lo que hay), MCP después si hay señales de uso de la API.
Éxito: dataset citado/descargado fuera de GitHub; llamadas a la API si se miden.

### 10. Preparación del lanzamiento secuenciado — ICE 200 (impacto 10, confianza 4)
Playbook «Launch». Show HN como evento principal, pero: listas curadas excluidas y texto
escrito por LLM prohibido (marzo 2026) → **lo escribe Alain a mano**, enlazando al
comparador usable, ángulo herramienta + dataset abierto + bot diario. Mediana de Show HN:
2 puntos; portada (5–20k visitas) es un escenario del 1–3 %. Por eso Impact 10 y
Confidence 4 a la vez: es el único movimiento que puede multiplicar el tráfico de golpe
y también el que más probablemente rinda poco. Secuencia del playbook: cuentas calientes
→ artículo de datos en dev.to (hallazgos, no anuncio; sale del nº 8) → HN → X el mismo
día → Reddit escalonado → Indie Hackers con números reales → Product Hunt opcional y
tarde (directorios no se destacan; esperar <500 visitas). Evitar 24 dic–1 ene;
lanzamiento suave en diciembre no aplica ya: **principal a mediados de enero**, con
1–8 cerrados y UTM por canal desde el día uno. Nunca liderar con USDT ni anuncios.
La preparación (borradores, cuentas, UTM, checklist del informe 21) se hace ya; publicar,
canal por canal, solo con sí de Alain.

## Lo que el playbook pide y aquí NO entra (y por qué)

- **Dominio propio** (playbook «Now» nº 1): bloqueado por la regla vigente de no gastar
  ni dominio pago. Es la mayor divergencia con el playbook: SaaSHub rechaza subdominios
  gratuitos y AADS exige dominio de ≥3 meses, así que el reloj que el playbook quería
  arrancar pronto sigue sin arrancar. Si Alain levanta la regla algún día, este movimiento
  entra directo en el top 3 por ICE; mientras tanto, ni se propone como gasto encubierto.
- **Adsterra / anuncios**: el propio playbook los pone últimos y con disparador de
  5–10k pv/mes; el informe 05 lo fija en ~10.000 pv/mes sostenidos y solo si el RPM real
  proyecta cobrar los $100 en ≤6 meses (a $0,50–2,00/1k pv, el primer cobro exige
  50k–200k pv acumuladas). Con 52 pv, ICE hoy ≈ 1×8×9 = 72: fuera del top 10.
  Cuando toque: solo banner + native etiquetado, nunca popunder/Social Bar.
- **Newsletter de pago (Buttondown $9/mes)**: gasto, fuera por regla. El puente gratuito
  (RSS ya existe: `site/feed.xml`; digest semanal vía GitHub Release y prueba de
  follow.it/Kit free) queda como tarea menor dentro del nº 8/10, no como movimiento
  propio: sin audiencia, una lista vacía no monetiza.
- **Afiliación**: secundaria y declarada según playbook; sin tráfico ni programas
  verificados en el dataset (informe 09), no compite con los 10 de arriba.
- **A/B testing de donaciones**: imposible con este tráfico (informe 40); fingirlo sería
  peor. Se revisita cuando haya miles de pv/mes.
- **Termómetro de meta**: solo tras la primera donación (playbook e informes 02/36);
  un 0 % visible es prueba negativa.
- **Product Hunt como evento**: degradado por el propio playbook; opcional ≥2 meses
  después y con una función producto (alertas/API), no con el directorio solo.

## Secuencia sugerida (dependencias, no solo ICE)

1. **Esta semana, sin esperar a enero:** nº 1 (1 h), nº 2 (alta y envío), nº 3 (decisión
   de Alain sobre entregable y precio), nº 5 en curso continuo.
2. **Antes del lanzamiento:** nº 4, nº 6, nº 7 (primera tanda), nº 8 (alimenta el
   artículo de dev.to), preparación del nº 10.
3. **Mediados de enero:** nº 10 en la secuencia del playbook, con UTM por canal.
4. **Tras el lanzamiento, según datos:** nº 9 completo, outreach sponsor (con sí por
   destinatario) usando cifras reales del lanzamiento, y re-priorizar con la primera
   conversión medida: en cuanto exista una tasa real, este ICE se rehace con Confidence
   de verdad en vez de comparables.

## Qué necesita sí de Alain (resumen)

- Tocar el repo público y el sitio (nº 1, 4, 6, 7, 8): sí por cambio o por tanda.
- Cuenta de Google para Search Console (nº 2).
- Precio y entregable sponsor cerrados (nº 3); contactar prospectos, sí por destinatario.
- Publicar en cada plataforma externa (nº 9) y en cada canal de lanzamiento (nº 10);
  el texto de Show HN lo escribe él a mano.
- Nada de lo anterior gasta dinero ni usa identidad falsa; el dominio pago queda fuera
  salvo que él cambie la regla.
