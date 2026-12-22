# 20 — Fuentes de tráfico gratis rankeadas: reglas y qué necesita sí

Revisor 20/50 · 2026-12-22 · Solo informe: **no se publicó, envió ni contactó
nada**; sin código, sin gasto, sin Gemini.
Estado de partida (PIZARRA.md): 628 servicios / 462 gratis, 52 pageviews,
0 donaciones, bot 627/628, 117 pending. Reglas que mandan: sin gastar, sin
dominio pago, sin lanzar/publicar/contactar sin sí de Alain, sin identidad
falsa, sin IA encubierta donde esté prohibida. Canales ya cerrados por Alain
y **fuera de este ranking**: X, Facebook y Pinterest (fuera), Reddit
(pausado el 2026-12-20; su secuencia queda en el informe 21 si él lo
reactiva). Este informe ordena el resto y no repite el detalle de los
informes 04 (GitHub), 11 (SEO), 16 (dataset) y 21 (lanzamiento): los cita
como escalones.

## Veredicto en una línea

Con 52 pageviews el tráfico gratis útil no es un pico, es **componer**:
primero las fuentes que quedan (SEO, GitHub, badge de proveedores, dataset),
después los picos que dejan backlinks (dev.to → HN, informe 21), y al final
directorios y tablones de lanzamiento, que hoy rinden poco y dos de los
grandes (SaaSHub, AlternativeTo) tienen reglas que chocan con FreeQuota tal
como está (subdominio `pages.dev`, sitio de contenido). Todo canal de abajo
necesita el sí de Alain antes de tocarse, uno por uno.

## Ranking (impacto compuesto a 60 días / esfuerzo / regla que decide)

| # | Fuente | Tipo | Impacto | Esfuerzo | Regla que decide si entra |
|---|---|---|---|---|---|
| 1 | SEO: Search Console + sitemap + enlazado interno (inf. 11) | Compuesto | Alto | Bajo | Ninguna externa; falta dar de alta la cuenta y enviar el sitemap |
| 2 | GitHub: topics/homepage/README (inf. 04) + PRs a listas awesome temáticas | Compuesto | Alto | Bajo–medio | Cada lista manda su CONTRIBUTING; PRs generados por IA rechazados en las grandes |
| 3 | Bucle badge/claim en las 628 fichas → proveedores incrustan | Compuesto | Alto | Medio | Enlaces de widget: branded y nofollow-safe (política de Google, playbook) |
| 4 | Dataset: GitHub Release → Hugging Face → Kaggle (inf. 16) | Compuesto | Medio | Bajo–medio | MIT ya público: descubrimiento y atribución, no venta |
| 5 | dev.to: artículo de hallazgos del dataset (inf. 21) | Pico + backlink | Medio-alto | Medio (escribe Alain) | Nada de promoción/backlinks como fin; IA declarada o texto suyo |
| 6 | Show HN (inf. 21) | Pico | Alto si portada, ~0 si no | Medio (escribe Alain) | Texto LLM prohibido, también editar; listas off-topic: ángulo herramienta |
| 7 | Newsletters dev con pitch editorial gratis: Console.dev, Changelog News | Pico cualificado | Medio | Bajo (1 email/formulario) | Console: sin reviews patrocinadas, criterios publicados; Changelog: nada comercial, encuadre OSS |
| 8 | OpenAlternative (cola gratis) | Compuesto | Medio-bajo | Bajo | OSS con repo público sí; exige nombrar el producto propietario que sustituye |
| 9 | AlternativeTo (sugerencia gratis) | Compuesto | Medio-bajo | Bajo, espera meses | Rechaza sitios de contenido/guías; cola gratis de miles, sin fecha |
| 10 | Tablones: DevHunt, Uneed, Fazier, Peerlist | Pico menor | Bajo-medio | Bajo | Uneed gratis ≥50 días y score ≥10/20; Fazier gratis exige backlink en el sitio |
| 11 | Indie Hackers: post de números/lecciones | Pico menor | Bajo-medio | Bajo (escribe Alain) | Sin reglas formales; norma: enseñar con números reales, no anunciar |
| 12 | daily.dev: post/Squad propio | Pico menor | Bajo | Medio | <250 de reputación no llega a feeds ajenos; autopromoción y contenido IA rechazados |
| 13 | Stack Overflow: respuestas con afiliación declarada | Compuesto lento | Bajo | Alto (tiempo de Alain) | Declarar afiliación en cada post; contenido generado por IA prohibido |
| — | SaaSHub | **Aparcado** | — | — | Rechaza subdominios gratis (`pages.dev`): incompatible con «sin dominio pago» |
| — | Product Hunt | **Despriorizado** | Bajo | Medio | Directorios/listas no se featuran (playbook); <500 visitas sin feature |

## Los escalones, uno a uno

### 1–4. Lo que compone (hacer antes de cualquier pico)
SEO (11), GitHub (04), badge/claim y dataset (16) ya están diagnosticados;
aquí solo el orden: sin indexación ni medición, un pico de HN se evapora sin
dejar queries ni atribución, y sin el bucle de badge cada proveedor listado
es una oportunidad de backlink desperdiciada. Son además las únicas fuentes
sin reglas de autopromoción de terceros: dependen de sí de Alain y de trabajo
en el repo, no de que un moderador acepte nada.

Matiz nuevo sobre el nº 2, listas awesome: hay dos vías distintas y no hay
que confundirlas. (a) **PR a una lista temática existente** (p. ej. de APIs
LLM gratis): manda el CONTRIBUTING de esa lista; varias exigen antigüedad
(>30 días) y algunas, estrellas mínimas. (b) **Entrar en el índice
sindresorhus/awesome**: hoy FreeQuota **no cumple** — el repo no se llama
`awesome-*`, la licencia es MIT (exigen Creative Commons), tiene menos de
30 días (creado el 2026-12-17; cumpliría antigüedad hacia el 2027-01-16) y
los PR totalmente generados por IA no se aceptan, además de pedir revisar
otros PR abiertos. No perseguir (b) sin renombrar/relicenciar, que es
decisión de Alain y probablemente no vale la pena; (a) sí, lista a lista,
con PR escrito o revisado por él donde la lista prohíba IA.
Ojo con free-for-dev, la lista vecina más grande: su alcance es servicios
SaaS con free tier para infra/DevOps y rechaza sitios «toolbox»/directorios;
desde 2026-02 su repo prohíbe contribuciones hechas por IA (cierre y bloqueo
de cuenta). Encaje dudoso + riesgo de cuenta: **no intentarlo** sin que Alain
lo escriba a mano y acepte el rechazo probable.

### 5–6. Picos que dejan activo (secuencia del informe 21)
dev.to primero como prueba de mensaje, HN después como evento, en enero y
fuera del 24 dic–1 ene. Reglas ya verificadas en el 21: en HN el texto lo
escribe Alain a mano, sin edición de IA, y el ángulo es herramienta +
dataset + bot, no «lista»; en dev.to, artículo de hallazgos, no anuncio, con
declaración si hay ayuda de IA. Expectativa honesta: mediana Show HN = 2
puntos; el plan no puede depender de portada.

### 7. Newsletters dev con entrada editorial gratis
De las grandes, TLDR y Bytes son solo publicidad pagada (fuera por «sin
gastar»); las que aceptan pitch gratis y encajan: **Console.dev** (sugerencia
por email, criterios de selección publicados, sin reviews patrocinadas:
devtools con signup self-serve y docs claras — FreeQuota no pide cuenta, eso
juega a favor) y **Changelog News** (formulario tras login; rechaza productos
comerciales, así que el encuadre tiene que ser noticia OSS/dataset, no
lanzamiento comercial). Un pitch por editor, personalizado, sin reenvíos en
masa; cada envío es un contacto y necesita sí con destinatario concreto.
Valor: audiencia dev pequeña pero exacta; un sí vale más que diez tablones.

### 8. OpenAlternative
Directorio de alternativas OSS a software propietario; FreeQuota tiene repo
público MIT, pero la ficha exige nombrar **qué producto propietario
sustituye**, y un directorio de free tiers no sustituye a uno claro (¿listas
de precios? ¿SaaSHub?). Las fuentes de dic-2026 se contradicen sobre si la
cola gratis existe o todo es de pago (97–197 USD los paquetes): verificar
dentro del flujo tras login antes de prometer nada, y si solo hay pago,
fuera. Si la cola gratis existe, enlace nofollow: vale como descubrimiento,
no como SEO.

### 9. AlternativeTo
Sugerencia gratis con cuenta y email verificado, pero la cola gratis es de
miles de apps y «normalmente dura al menos unos meses», sin fecha ni
posición; el atajo de revisión prioritaria es de pago (fuera). Riesgo de
rechazo real: su FAQ declina sitios de contenido (blogs, guías, sitios de
reseñas) y herramientas web simples; FreeQuota es un directorio con
herramienta de filtrado, zona gris. Si se intenta, que sea una sola
sugerencia honesta como app web, sin UTM (los rechazan en el enlace oficial)
y asumiendo meses de espera. Enlace nofollow.

### 10. Tablones de lanzamiento gratis
DevHunt (solo devtools; listado gratis sin semana de lanzamiento), Uneed
(gratis con fecha asignada ≥50 días —en nov-2026 la cola real pasaba de 170
días— y necesita score de votos ≥10 para seguir publicado y ≥20 para enlace
dofollow), Fazier (gratis revisado en ≤30 días **a cambio de un backlink a
Fazier en home o footer**: eso es un cambio visible en el sitio y un enlace
recíproco, decisión de Alain, no un trámite) y Peerlist (perfil individual
verificado). Rendimiento esperado bajo; su valor es backlink y una línea más
en el media kit. Nada de pedir votos: en Uneed el umbral se alcanza con la
audiencia que ya exista o no se alcanza.

### 11–13. Comunidad, solo con la voz de Alain
Indie Hackers no tiene página de reglas; la norma del fundador es discusión,
lecciones y números reales — encaja un post «628 servicios verificados a
diario, 52 visitas, 0 donaciones: qué aprendí» cuando haya números de enero
que contar, no antes. daily.dev rechaza contenido «principalmente
autopromoción», contenido SEO/AEO y contenido generado por IA, y con menos
de 250 de reputación los posts a «Everyone» no llegan a feeds ajenos: vía
realista, un Squad temático ajeno que acepte el artículo de hallazgos, no
cuenta nueva anunciando. Stack Overflow: respuestas completas que resuelvan
sin el enlace, afiliación declarada en cada post y **IA prohibida** para
generar contenido; además las preguntas de «recomiéndame una herramienta»
son off-topic, así que el encaje es estrecho y el coste es tiempo de Alain
respondiendo bien durante semanas. Lobsters queda fuera de la práctica:
solo invitación, 70 días sin poder publicar lo propio y autopromoción <25 %
de la actividad; no es un canal de lanzamiento.

### Aparcados / fuera, con motivo
- **SaaSHub**: gratis y con verificación, pero rechaza productos en
  subdominios gratis y la verificación pide email del dominio o snippet;
  con `freequota.pages.dev` y la regla de no comprar dominio, hoy no entra.
  Revisitar solo si Alain cambia la regla del dominio.
- **Directorios IA de pago**: There's An AI For That cobra la ficha (las
  fuentes de dic-2026 dan 49 USD la básica; una menciona formulario gratis
  para herramientas gratis/OSS y otra, un único elegido al mes desde un hilo
  en X — X está fuera por orden de Alain, y la contradicción obliga a
  verificar en vivo antes de contar con ello). Futurepedia no muestra
  formulario público de envío (404 en dic-2026) y sus tiers históricos eran
  de pago. Sin gastar = fuera, salvo que se confirme la vía OSS gratis de
  TAAFT en su página oficial.
- **Product Hunt**: despriorizado en el playbook (listas no featuradas);
  solo tras ≥2 meses y con una función-producto (alertas/API), no como
  directorio.

## Impacto / esfuerzo global

El orden importa más que la lista: 1–4 componen y no dependen de moderadores
(esfuerzo de Muse + sí de Alain); 5–7 son los únicos picos con audiencia dev
real y exigen texto de Alain o pitch personalizado; 8–13 son goteo
oportunista para rellenar semanas muertas, nunca el plan. Con la conversión
fría a donación USDT estimada en el playbook (0,1–1,6 %), ni el mejor pico
gratis garantiza los primeros 100 USDT: el tráfico gratis construye la
audiencia y la credibilidad que hacen vendible el sponsor (informes 08–10),
que sigue siendo la vía corta al dinero.

## Necesita sí de Alain (needs-yes)

1. Sí al orden: primero componer (SEO/GitHub/badge/dataset), picos en enero
   según el informe 21, directorios/tablones solo como goteo. Sin su sí no
   se publica, envía ni contacta nada en ningún canal.
2. Escribir él, sin edición de IA donde esté prohibida (HN, Stack Overflow,
   listas que lo exijan, daily.dev), los textos de HN, dev.to/Indie Hackers
   si van con su firma, y cualquier PR a listas awesome que prohíba IA.
3. Sí destinatario a destinatario para pitches a newsletters (Console.dev,
   Changelog News) y para cada envío a directorio/tablón (OpenAlternative,
   AlternativeTo, DevHunt, Uneed, Fazier, Peerlist), usando sus cuentas
   propias; nada de cuentas falsas ni votos pedidos.
4. Decidir el backlink recíproco de Fazier en home/footer si se usa su vía
   gratis; sin ese sí, Fazier queda fuera.
5. Confirmar que SaaSHub sigue aparcado mientras no haya dominio propio, y
   que X/Reddit/Facebook/Pinterest siguen fuera/pausados para FreeQuota
   (este ranking los excluye por sus órdenes vigentes).

Fuentes: data/monetizacion/PIZARRA.md e informes 04, 11, 16, 21;
data/GROWTH-PLAYBOOK.md; reglas verificadas por búsqueda web 2026-12-22
(plantilla de PR de sindresorhus/awesome y requisitos ≥30 días/CC/sin PR de
IA; free-for-dev alcance SaaS y prohibición de contribuciones IA;
AlternativeTo/SaaSHub FAQ y páginas de envío según lecturas de dic-2026 en
https://askaiforit.com/blog/how-to-get-listed-on-alternativeto y
https://saas-mrr.com/blog/best-saas-directories; OpenAlternative según
https://backlinkbadger.com/provider/openalternative/ con contradicción
señalada; newsletters según https://devhunt.org/promote y
https://tracert.site/routes/tool-newsletters-free-submission; tablones
según https://askaiforit.com/blog/betalist-uneed-fazier-peerlist-devhunt;
daily.dev https://docs.daily.dev/content-guidelines/ y
https://docs.daily.dev/how-to-get-featured/; Lobsters/Indie Hackers según
https://venturelist.app/guides/self-promotion-rules-founder-communities;
Stack Overflow según su política de promoción citada en
https://engagementfarm.com/rules/; TAAFT/Futurepedia según lecturas de
dic-2026 en https://findly.tools/blog/ai-tool-directories y
https://todays.tools/blog/ai-tool-directories/). Releer la regla en vivo el
día de cada envío: cambian sin avisar.
