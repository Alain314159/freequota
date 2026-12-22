# 21 — Lanzamiento por canales gratis: readiness y secuencia (2026-12-22)

Veredicto: **casi listo para un lanzamiento suave en enero, no para publicar ya.**
El producto se puede probar sin cuenta (https://freequota.pages.dev/), hay
analítica y donaciones cableadas en el repo, pero quedan verificaciones en
vivo, borradores obsoletos y una regla dura: el texto de HN lo escribe Alain
a mano. Nada de esto se publica sin su sí, canal por canal.

## Estado verificado en el repo (2026-12-22)

- 628 servicios, 462 con free tier, 166 sin free tier documentados;
  última verificación del dataset: 2026-12-19 (README).
- Bot: cobertura 627/628; el 2026-12-22 fetched 613 páginas
  (596 primary + 17 secondary), 15 fallos, 117 servicios pendientes de
  re-verificación (data/bot-status.json). No afirmar «todo verificado hoy»:
  un flag significa «la página cambió», no «el límite cambió».
- Tráfico/dinero: 52 pageviews, 0 donaciones (PIZARRA.md).
- Bloqueos de data/LISTO-PARA-LANZAR.md (2026-12-18) ya resueltos en repo:
  CSP permite beacon de Cloudflare y el worker de donaciones
  (site/_headers); el formulario de nombre/claim y el muro de donantes están
  en site/index.html; beacon de Cloudflare Web Analytics presente.
  Falta confirmar que eso está desplegado y vivo en Pages, no solo en repo.
- Sin og:image en site/index.html: al compartir en dev.to/Reddit/X la tarjeta
  saldrá pobre. Arreglo gratis antes de anunciar.
- Borradores: REVISION-TOTAL.md dice que los borradores de lanzamiento dicen
  «55 servicios y 17 desconocidos» y van en orden contrario al playbook.
  En este repo no hay ningún archivo de borrador localizable (grep
  dev.to/Show HN solo da playbook/auditorías): o viven fuera o se perdieron.
  En cualquier caso están obsoletos por un orden de magnitud; no reutilizar
  cifras ni orden. Proactividad útil = dejar ángulos y datos frescos listos
  (abajo), no textos publicables escritos por IA para HN.

## Reglas por canal (verificadas 2026-12-22; releer antes de publicar)

### Hacker News — el evento principal, y el más frágil
- Show HN es para algo hecho por ti que otros pueden probar; off-topic:
  blog posts, newsletters, **listas** y material de lectura, landing pages y
  fundraisers (guidelines de Show HN). FreeQuota roza la línea «curated
  list»: el ángulo tiene que ser la herramienta usable (buscar/filtrar/
  comparar sin cuenta) + dataset abierto MIT + bot diario que detecta
  cambios, enlazando directo al comparador, no a una landing ni a donaciones.
- **Texto generado por LLM prohibido**, también para editar/pulir: guidelines
  del sitio («Please don't put generated text in HN posts») y nota de dang
  de 2026-03-28 («Write your text by hand. Don't use an LLM to generate any
  of it, not even a tiny bit, including to edit or spruce it up»). Esto
  incluye comentarios de respuesta. Consecuencia práctica: Muse no redacta
  ni corrige el Show HN ni las respuestas; Alain escribe todo, con sus
  palabras, y está presente en el hilo. Muse sí puede darle datos/ángulos
  en crudo antes (este informe) — la redacción es suya.
- Nada de pedir votos/comentarios de apoyo, nada de lenguaje de marketing,
  título factual. Expectativa honesta (playbook): mediana Show HN = 2 puntos;
  portada (5–20k visitas) es escenario 1–3%, no el plan.

### dev.to — artículo de datos, no anuncio
- Términos: contenido no diseñado principalmente para promoción/backlinks y
  con contenido sustancial, no un enlace a otro sitio. #showdev existe para
  mostrar proyectos, «community-driven and not overly corporate or salesy».
- IA: las guidelines de artículos asistidos por IA exigen declarar la ayuda
  (#ABotWroteThis o en el texto), verificar exactitud, y que no promuevan un
  negocio, «including your own»; tampoco comentarios generados por IA.
  Conclusión: un post de lanzamiento redactado por Muse incumple dos veces
  (promoción propia + IA). Opciones limpias: (a) Alain escribe el artículo y
  enlaza FreeQuota al final; (b) artículo de hallazgos sin pitch, con
  declaración de IA, donde el enlace es referencia, no el objetivo.
- Formato que encaja: hallazgos del dataset que nadie más tiene
  (% que exigen tarjeta, % sin free tier, caducidades típicas, qué cambió
  desde que corre el bot), con metodología y enlace al dataset MIT.
  Eso es contenido; «lancé mi directorio» no.

### Reddit — subreddit a subreddit, cuenta de Alain
- No hay prohibición sitewide de autopromoción; manda la regla de cada
  comunidad + política anti-spam (participar auténticamente, no manipular
  votos, 9:1 como regla práctica: 1 de cada 10 aportaciones propia).
- r/SideProject: hecho para compartir proyectos y pedir feedback; formato de
  título «[Project name] - [Short description]», demo/captura y preguntas
  concretas de feedback, no URL pelada.
- r/webdev: solo Showoff Saturday con flair, proyectos no productos;
  promoción comercial prohibida incluso ese día. Publicar otro día = borrado.
- Releer sidebar/reglas en vivo el mismo día (cambian; las fuentes de arriba
  son copias de sep–nov 2026). Declarar que es su proyecto. Comentarios de
  respuesta escritos por Alain, sin IA encubierta. Escalonar subs, nunca el
  mismo texto pegado en varios el mismo día (patrón spam).

## Secuencia propuesta (gratis, sin gastar, sin dominio pago)

Evitar 24 dic–1 ene para posts que dependen de conversación (playbook).
Todo en enero, un canal cada vez, aprendiendo del anterior:

1. **Pre-vuelo (antes de cualquier post, con sí de Alain):** confirmar deploy
   en vivo de Pages (CSP + beacon + formulario de donaciones), og:image,
   prueba móvil real, UTM por canal en cada enlace que se comparta, y bajar
   la cola de 117 pendientes lo bastante para no anunciar cifras que el bot
   ya marcó como dudosas. Decidir si pages.dev es la casa definitiva para
   este lanzamiento (sin dominio pago por regla; migrar después cuesta
   redirects/re-canonicalizar, ataque-12).
2. **dev.to primero (suave):** artículo de hallazgos escrito por Alain
   (o declarado si hay ayuda IA y sin pitch). Sirve de prueba de mensaje y
   deja un activo enlazable. Responder comentarios él mismo.
3. **Show HN después (evento principal, mediados de enero):** texto 100%
   manuscrito de Alain, enlace directo a la herramienta, ángulo
   herramienta+dataset+bot, límites conocidos declarados (117 pendientes,
   1 sin chequeo automático, cobertura secondary más débil). Sin mencionar
   USDT/ads como gancho. Estar disponible en el hilo ese día.
4. **Reddit escalonado tras HN:** r/SideProject un día, r/webdev el sábado
   siguiente en Showoff Saturday si el encaje «proyecto, no producto» se
   sostiene; adaptar texto a cada comunidad, pedir feedback concreto.
   X/Indie Hackers solo como amplificador opcional con números reales de
   los pasos anteriores; Product Hunt despriorizado (directorios/listas no
   se featuran; <500 visitas esperado sin feature).
5. **Medir y parar:** por canal, visitas (Cloudflare/UTM), búsquedas sin
   resultado, clics salientes, estrellas GitHub, donaciones. Si un canal da
   cero, no repetirlo con otro texto: el pico no se repite y la reputación
   de la cuenta vale más que un segundo intento.

## Ángulos/datos listos para que Alain escriba (no son borradores)

- Problema: las listas de free tiers se pudren; límites recortados, tarjeta
  que pasa a ser obligatoria, créditos que caducan sin aviso.
- Qué hay: 628 servicios con límite real, tarjeta sí/no/no consta,
  caducidad y fuente oficial por entrada; 166 sin free tier documentados a
  propósito (la ausencia también es dato).
- Cómo se mantiene: bot diario sobre páginas oficiales (627/628 con chequeo,
  610 primary + 17 secondary), flags a re-verificación humana, nada se
  publica sin revisar.
- Abierto: dataset MIT en GitHub, RSS de cambios, badges por servicio.
- Límites honestos: 117 pendientes hoy, 15 páginas que el bot no pudo
  bajar, verificación humana como cuello de botella.

## Impacto / esfuerzo

- Impacto: es el único pico de tráfico gratis plausible; incluso sin
  portada, dev.to + r/SideProject dejan backlinks, estrellas y las primeras
  búsquedas sin resultado (señal de qué servicios faltan). Donaciones
  esperadas del pico: bajas (conversión fría cripto 0,05–0,3% según
  REVISION-TOTAL); el valor real es audiencia y credibilidad para sponsor.
- Esfuerzo: pre-vuelo ~medio día de Muse con sí de Alain; el coste escaso
  es tiempo de Alain escribiendo (dev.to + HN + respuestas), no dinero.

## Necesita sí de Alain (needs-yes)

1. Sí a lanzar en enero y a la secuencia dev.to → HN → Reddit escalonado
   (o cambiar el orden/fecha; sin su sí no se publica nada en ningún canal).
2. Escribir él, a mano y sin edición de IA, el texto del Show HN y sus
   respuestas en HN; decidir si el artículo de dev.to lo escribe él o va
   con declaración de IA y sin pitch.
3. Usar sus cuentas propias (dev.to/HN/Reddit) y estar presente en los
   hilos el día de cada post; nada de cuentas falsas ni votos pedidos.
4. Sí al pre-vuelo técnico (deploy en vivo, og:image, UTM) y a asumir
   freequota.pages.dev como URL del lanzamiento sin comprar dominio.
5. Confirmar dónde están los borradores viejos o darlos por muertos:
   no se reutilizan cifras (55 servicios) ni textos para HN.

Fuentes: data/GROWTH-PLAYBOOK.md, data/LISTO-PARA-LANZAR.md,
data/REVISION-TOTAL.md, data/bot-status.json, README.md, site/index.html,
site/_headers; reglas HN/dev.to/Reddit verificadas por búsqueda web
2026-12-22 (guidelines Show HN y nota dang 2026-03-28; términos y AI
guidelines de DEV; política anti-spam de Reddit y reglas r/SideProject /
r/webdev Showoff Saturday según copias sep–nov 2026, a releer en vivo).
