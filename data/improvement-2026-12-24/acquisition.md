# FreeQuota — canales gratuitos de adquisición (2026-12-24)

Investigación/preparación solamente. Nada publicado en este frente.
Base: 67 visitas, 0 donaciones, 628 servicios (462 con free tier, 166 sin).
Firma pública: zorvanx. Sin gasto, sin dominio de pago, sin identidad falsa,
sin IA no divulgada donde esté prohibida.

Ya hecho / no duplicar (de `data/LANZAMIENTO-2026-12-23.md`,
`data/GROWTH-PLAYBOOK.md`, `data/DIRECTORIOS-ENVIO-2026-12-23.md` y memoria):
artículos Hashnode EN + Medium ES publicados con IA divulgada, Release
v1.0.0, 4 PR a listas awesome (PR #57 en awesome-free-llm-apis fusionado
el 2026-12-24), pack campo-a-campo para Launching Next / FutureTools /
TinyLaunch / StartupBase, SaaSHub y AlternativeTo descartados con motivo,
dev.to bloqueado (guideline IA + identidad sin confirmar), Reddit bloqueado
(identidad zorvanx sin confirmar), Show HN = texto del dueño.
Este informe añade canales y ángulos que esos archivos no cubren o deja
listos los que sí cubren pero sin texto final.

Regla de calendario (del playbook, sigue vigente): 24 dic–1 ene es mala
semana para canales de conversación (Reddit, Indie Hackers, PH, HN).
Formularios, PRs, datasets y pitches por correo sí se pueden encolar ya;
los posts con comentarios, a partir del ~5–12 ene.

Estimaciones de tráfico: rangos orientativos de planificación, no promesas.
Con 67 visitas de base, cualquier canal que funcione se ve en /api/stats.

---

## Ranking (tráfico esperado / esfuerzo)

| # | Canal | Esfuerzo | Tráfico esperado | Bloqueo |
|---|---|---|---|---|
| 1 | Hugging Face dataset (paquete local listo) | 30 min | Bajo-medio, compuesto (descubrimiento + backlink + Dataset Search) | Cuenta HF zorvanx (nueva, sí del dueño ya dado) + token |
| 2 | Console.dev pitch por correo | 15 min | Medio si entra (newsletter devtools, 2–3 herramientas/semana) | Ninguno; correo firmado zorvanx |
| 3 | DevHunt listing gratuito | 30 min | Bajo (página permanente, enlace nofollow; el launch es de pago) | Cuenta (GitHub/Google login), logo+capturas |
| 4 | Awesome-lists restantes (freellms, RitOnchain) | 20 min/PR | Bajo-medio, compuesto | Revisar CONTRIBUTING de cada una el día del PR |
| 5 | Kaggle dataset | 30 min | Bajo-medio, compuesto | Cuenta + verificación por teléfono para publicar |
| 6 | Zenodo DOI (dataset) | 20 min | Bajo, pero citable permanente + Google Dataset Search | Cuenta (GitHub login sirve); autor = zorvanx |
| 7 | Indie Hackers (producto + milestone con números reales) | 1 h + responder | Medio si engancha | Cuenta; post en enero, no en fiestas |
| 8 | Badge/embed outreach a servicios listados | 2 h primera tanda | Bajo por envío, compuesto si 2–3 incrustan | Correos de contacto reales; sin spam masivo |
| 9 | SEO: huecos concretos (ver §7) | 2–4 h | Medio a 3–6 meses | Ninguno (trabajo en repo) |
| 10 | OpenAlternative / LibHunt / StackShare | 30 min c/u | Bajo | Cuenta; OpenAlternative: precio de listado no publicado, verificar en el flujo y parar si pide pago |
| — | daily.dev | — | — | **Descartado**: prohíbe contenido generado por IA y autopromoción como propósito principal |
| — | free-for-dev PR | 20 min | Alto si entra (138k estrellas) | **Solo mano del dueño**: prohíbe contribuciones hechas por IA; además excluye «toolbox sites» |
| — | sindresorhus/awesome | — | — | **No elegible hoy**: exige repo `awesome-*`, licencia CC (no MIT), README no generado, ≥30 días, no generado por IA |
| — | TAAFT / Toolify / Futurepedia / BetaList | — | — | De pago ($49–437 / $99 / sin ruta pública / de pago). Fuera por regla de no gastar |

---

## 1. Dataset platforms (paquete local: `data/hf-kaggle/`)

El paquete ya existe: `services.csv` (450 KB), `services.json` (681 KB),
`README.md` con dataset card y front-matter HF, `kaggle-dataset-metadata.json`,
`LICENSE.md`. No hay que construir nada; falta publicar.

### 1.1 Hugging Face — primero
- Reglas: cuenta gratuita; dataset repo público; CSV/JSON sin script;
  dataset card = README con front-matter (ya hecho). Sin regla contra
  autopromoción en datasets; enlazar la web en la card es normal.
  Fuente: https://huggingface.co/docs/datasets/v2.2.1/share (consultada
  2026-12-24).
- Requisitos exactos: cuenta `zorvanx` (crear con el sí ya dado, correo
  real del dueño), token de escritura, `huggingface-cli upload` o push git.
  Nombre sugerido: `zorvanx/freequota-free-tiers`.
- Añadir a la card antes de subir: línea de divulgación «Dataset compiled
  and verified with AI assistance against official pricing pages; source
  URL and verified_at date on every row» y enlace a /changes/ y /methodology/.
- Actualización: re-subir CSV/JSON semanal o tras cambios materiales
  (el bot diario ya genera los datos; un script de sync lo deja en 1 comando).

### 1.2 Kaggle — segundo
- Reglas: cuenta gratuita; publicar dataset público exige cuenta verificada
  por teléfono (requisito documentado también en guías de hosting 2026).
  Metadata local ya preparada (`kaggle-dataset-metadata.json`).
- **Flag dueño**: la verificación por teléfono la hace Alain con su número;
  no se puede delegar ni falsear. Si no quiere dar el número, se salta
  Kaggle y no pasa nada (HF + Zenodo cubren el ángulo dataset).
- Extra que multiplica: un notebook público «Which AI APIs still have a
  free tier with no credit card? (2026 data)» que cargue el CSV y responda
  3 preguntas con tablas. Los notebooks se descubren; los datasets solos, menos.
  Divulgación IA en el notebook: sí, una línea.

### 1.3 Zenodo — DOI permanente
- Gratis, operado por CERN, login con GitHub. Publicar = DOI DataCite
  permanente, indexado por Google Dataset Search. Una vez publicado, los
  archivos no se borran (solo nuevas versiones con DOI propio + concept DOI).
  Fuentes: https://zenodo.org/records/17287918/files/PUBL_Cheatsheet15-Publishing-Zenodo-PDFA_20251007_pub.pdf
  y guías citadas en la investigación (consultadas 2026-12-24).
- Campos: tipo Dataset, título «FreeQuota: verified free tiers of 628 AI
  APIs and developer services (2026)», creador zorvanx, descripción con
  metodología y divulgación IA, licencia MIT (o CC BY 4.0 si se quiere
  forzar atribución; decisión del dueño, el playbook lo dejó abierto),
  keywords free-tier, saas-pricing, ai-api, developer-tools.
- Valor real: no es tráfico, es citabilidad (badge DOI en README) y una
  superficie más que los buscadores de datasets y las IA pueden citar.

### 1.4 Google Dataset Search
No se envía a mano: indexa HF/Zenodo/Kaggle y páginas con schema
`Dataset` en JSON-LD. Hueco local: comprobar que la home o /data/ lleva
JSON-LD `Dataset` con `distribution` apuntando al CSV/JSON público.
Si falta, es un arreglo de 20 min en el repo (ver §7).

---

## 2. Newsletters con envío gratuito (pitch, no anuncio)

### 2.1 Console.dev — el mejor encaje gratuito
- Newsletter semanal de developer tools; revisa 2–3 herramientas por número,
  sin reviews patrocinadas. Sugerencias por correo a la dirección publicada
  en su página de criterios de selección (hello@console.dev según fuentes
  secundarias de dic 2026; **confirmar la dirección en
  https://console.dev/selection-criteria el día del envío**, no fiarse de
  terceros). Criterios publicados: usuarios principales desarrolladores,
  alta self-service sin llamada comercial, bien documentado. FreeQuota
  cumple: gratis, sin registro, dataset abierto.
- Sin cuenta, sin formulario, sin CAPTCHA. Coste: un correo.
- Texto listo (firmado zorvanx, divulgación incluida):

> Subject: Tool suggestion: FreeQuota — 628 free tiers verified daily
>
> Hi Console team,
>
> Suggesting a tool for review: FreeQuota (https://freequota.pages.dev),
> an open-source (MIT) directory that tracks the real free-tier limits,
> card requirements and expiry dates of 628 AI APIs and developer
> services, each verified against the official pricing page with the
> source linked. A bot re-checks the sources daily and flags changes for
> human re-verification; the 2026 change history (Groq 1,000→100 req/day,
> Mistral and GitHub Models removing free tiers, etc.) is public at
> https://freequota.pages.dev/changes/. The dataset is open:
> https://github.com/Alain314159/freequota
>
> Disclosure: I'm the maker (zorvanx), and the project is built and
> maintained with AI assistance; every limit is checked against the
> provider's official page before publishing.
>
> Happy to answer anything. Thanks for considering it.
> — zorvanx

### 2.2 Changelog News
- Envío gratuito con formulario, requiere cuenta/sign-in
  (https://changelog.com/news/submit según fuentes dic 2026; verificar en
  vivo). Ángulo: no «mi herramienta», sino la historia de datos («2026 free
  tier cuts, tracked»). Mismo texto base que Console, recortado.
  **Flag**: cuenta nueva; baja prioridad frente a Console.

### 2.3 Descartadas por no tener ruta gratuita
TLDR, The Rundown, Superhuman AI, Ben's Bites, There's An AI For That
(newsletter): donde publican vía de entrada es publicidad de pago.
No insistir; si algún día hay presupuesto, es otra conversación.

---

## 3. Directorios y launch boards (más allá del pack del 23)

Ya cubiertos con campo-a-campo: Launching Next, FutureTools, TinyLaunch,
StartupBase. Nuevos o con veredicto actualizado:

### 3.1 DevHunt — listing gratuito sí, launch no
- Solo herramientas para desarrolladores. Listado permanente gratuito con
  enlace nofollow; el launch semanal cuesta $19 (boost $49) — no pagar.
  Envío: sign-in (GitHub/Google), nombre, web, descripción, logo, capturas.
  Fuentes secundarias consistentes oct–nov 2026 (launchloop.dev,
  makeroo.app, aiidelist.com; consultadas 2026-12-24). Verificar en
  devhunt.org/faq el día del envío.
- **Flag**: necesita logo PNG y capturas (mismo bloqueo que TinyLaunch:
  hoy solo hay favicon emoji SVG). Crear logo+captura una vez desbloquea
  DevHunt + TinyLaunch + StartupBase + Product Hunt.
- Texto: reutilizar descripción canónica del pack del 23; categoría
  Developer Tools / APIs; precio Free; maker zorvanx.

### 3.2 OpenAlternative — verificar precio dentro del flujo
- Directorio de alternativas open source; exige repo público (cumplido,
  MIT). Sign-in por magic link/Google/GitHub. Fuentes contradictorias sobre
  si listar es gratis (unas dicen free submit con expedite de pago; otra,
  dic 2026, dice que no publica precio de listado y solo muestra precios
  de anuncios $147–597/mes). Regla: entrar, y si en algún paso pide pago
  para listar, parar y saltar. Encaje editorial: FreeQuota no es
  «alternativa a X» sino directorio; puede ser rechazado por encaje.
  Prioridad baja-media.
- Fuentes: https://launchalmanac.com/tool-directories-2026 ,
  https://www.gappsy.com/directories/openalternative/ (2026-12-24).

### 3.3 LibHunt / StackShare — relleno barato
- LibHunt: directorio de librerías/proyectos OSS, envío gratuito con cuenta.
  Encaje débil (FreeQuota no es librería). Solo si sobra una tarde.
- StackShare: perfil de herramienta gratuito con cuenta; encaje débil
  (stacks de empresas). Prioridad mínima; no crear cuenta solo para esto.

### 3.4 De pago, fuera (verificado dic 2026 en fuentes secundarias)
TAAFT $49–437, Toolify $99, TopAI.tools $47, AIxploria $79, Futurepedia
sin página pública de envío, BetaList de pago, Uneed/Fazier ya valorados
en el pack del 23 (cola larga / backlink exigido).
Fuentes: https://scienceofapps.com/blog/ai-tools-directories/ ,
https://toolradar.com/vendors/guides/where-to-submit-ai-tools-and-software

### 3.5 Peerlist Launchpad — identidad real, probablemente fuera
- Gratis, semanal (lunes), pero exige perfil individual verificado con
  nombre real y foto; solo top-5 gana backlink. La verificación de
  identidad puede tener coste no publicado; la laboral es gratuita.
  **Flag dueño**: choca con firma pública zorvanx sin identidad personal.
  Solo si Alain quiere perfil con su nombre; si no, descartado sin coste.

---

## 4. Awesome-lists / PRs a listas GitHub

Estado: 4 PR ya abiertos el 23, uno fusionado (mnfst/awesome-free-llm-apis
#57). No repetir esos. Restantes con encaje real:

### 4.1 freellms/awesome-freellm-apis
- Lista activa (actualizada 2026-12-20 según su README), 330 APIs de 29
  proveedores. Añadir proveedores vía issue template o PR con free tier
  genuino y enlace de API key: **FreeQuota no es un proveedor**, no encaja
  como entrada. Encaje posible: sección de recursos relacionados si existe.
  Leer su CONTRIBUTING antes; si no hay sección de recursos, no forzar.
  Fuente: https://github.com/freellms/awesome-freellm-apis

### 4.2 RitOnchain/awesome-free-ai-apis
- 89 proveedores, datos JSON con CI. Mismo problema de encaje: lista de
  proveedores, no de directorios. Solo si tiene sección «related/resources».
  Verificar en el repo el día de intentarlo.

### 4.3 ripienaar/free-for-dev — el grande, pero mano del dueño
- ~138k estrellas, 1.300+ servicios. Dos bloqueos duros:
  1. **Prohíbe contribuciones hechas por IA** (AGENTS.md/CONTRIBUTING desde
     feb 2026; cerrar sin discusión y posible bloqueo de cuenta). Un PR
     redactado por Muse viola su regla aunque se divulgue.
  2. Excluye «general developer toolbox sites» y exige servicio alojado con
     free tier real (no trial, ≥1 año si es temporal), precios visibles sin
     registro, contacto y política de privacidad. FreeQuota es un directorio
     gratuito alojado, pero un mantenedor puede clasificarlo como toolbox.
- Ruta conforme: Alain escribe el PR él mismo (una línea + plantilla),
  en enero, asumiendo posible rechazo por encaje. Texto de referencia para
  que lo adapte con sus palabras (no pegar tal cual):
  «FreeQuota — directory tracking verified free-tier limits, card
  requirements and expiry for 628 AI/dev services, re-checked daily
  against official pricing pages.»
  Fuentes: https://pasqualepillitteri.it/en/news/18023/free-for-dev-list-free-tier-services ,
  https://git-homed.org/repo/ripienaar__free-for-dev (2026-12-24).
  **Flag dueño: identidad + texto propio.**

### 4.4 sindresorhus/awesome — no elegible, no intentar
Exige: repo llamado `awesome-*`, ≥30 días, README no generado, licencia
Creative Commons (CC0 recomendada, no MIT), no generado por IA, revisar
4 PR ajenos, awesome-lint limpio. FreeQuota incumple nombre, licencia y
README generado. Renombrar/licenciar solo para esto no compensa.
Fuente: plantilla de PR oficial, https://github.com/sindresorhus/awesome/pull/4271
y https://github.com/sindresorhus/awesome/pull/4237 (2026-12-24).

### 4.5 Regla general para cualquier PR nuevo
Leer CONTRIBUTING + plantilla + últimos PR fusionados de esa lista el mismo
día; una entrada por PR; sin parámetros UTM/ref; descripción factual sin
superlativos; divulgar autoría («I'm the maker») en el cuerpo del PR.
Si la lista prohíbe PRs de IA o productos comerciales, se respeta y se salta.

---

## 5. Comunidades

### 5.1 Indie Hackers — el post que sí encaja (enero)
- Sin página oficial de reglas de autopromoción; la guía del fundador pide
  discusiones, lecciones y números, no anuncios. Formato que funciona:
  página de producto + milestone con historia y cifras honestas.
  Sin cláusula explícita sobre IA en fuentes revisadas; divulgar igual.
  Fuentes: https://launchloop.dev/blog/how-to-launch-on-indie-hackers ,
  https://venturelist.app/guides/self-promotion-rules-founder-communities
- **Flag**: cuenta nueva zorvanx; responder comentarios es de Alain
  (o con su sí explícito por respuesta; no IA no divulgada en comentarios).
- Texto listo (actualizar cifras el día de publicar):

> Title: I built a radar for free-tier cuts. 67 visits, 0 donations, 628 services tracked — here's what I learned
>
> In 2026 the free tiers my side projects depended on kept shrinking:
> Groq cut 1,000→100 requests/day in December, Mistral removed its free
> API tier in November, GitHub Models shut down in July. Every "awesome
> free tier" list I found was already out of date, so I built FreeQuota:
> 628 AI APIs and dev services with the real limit, whether a card is
> required, and when it expires — each entry verified against the
> official pricing page, with the source linked. A bot re-checks the
> pages daily and flags changes; a human verifies the new number.
>
> Honest numbers so far: 67 visits, 0 donations, launched Dec 23 with an
> open MIT dataset. What I learned: (1) the hard part isn't collecting
> limits, it's knowing when they changed; (2) "unknown" is a valid value
> — guessing card requirements destroys trust; (3) directories that look
> free mostly charge now, so distribution is the real bottleneck.
>
> Disclosure: built and maintained with AI assistance; limits are checked
> against official pages before publishing. Site: https://freequota.pages.dev
> Dataset: https://github.com/Alain314159/freequota
>
> What would make this useful enough to bookmark: a weekly "what changed"
> digest, an API, or per-service alerts?
> — zorvanx

### 5.2 daily.dev — descartado con motivo
Sus guías oficiales rechazan contenido generado por IA, contenido cuyo
propósito principal es autopromoción y contenido hecho para SEO/AEO.
Un post de lanzamiento de FreeQuota incumple las tres. No publicar ahí
ni como Squad gratuita con texto de IA.
Fuentes: https://docs.daily.dev/content-guidelines/ ,
https://docs.daily.dev/content-moderation/ (2026-12-24).

### 5.3 Lobsters / HN / Reddit / dev.to
Sin cambios respecto al pack del 23: Lobsters es por invitación y marca
autopromoción; HN = texto del dueño; Reddit y dev.to bloqueados por
identidad/regla IA. No reabrir sin que cambie el bloqueo.

### 5.4 Hashnode / Medium — ya publicados, siguiente pieza
Ya salieron las piezas de lanzamiento. La siguiente no es otro anuncio:
es el informe de datos de enero («State of Free Tiers: what changed in
2026», con estadísticas del dataset: % que exige tarjeta, % recortado en
2026, mediana de precio de entrada por categoría). Esa pieza es la que se
puede pitchar a Console/Changelog y enlazar desde directorios.
Divulgación IA como en las anteriores.

---

## 6. Badge/embed outreach a servicios listados

Activo local ya existente: `site/badge/` (free-tier-verified.svg + página).
Falta el bucle: que los servicios listados incrusten su badge
«Verified free tier — checked <fecha>» enlazando a su ficha. Cada embed
es un backlink y tráfico cualificado; también es la puerta a la venta de
sponsor (playbook: el dinero está en los proveedores listados, no en ads).

Reglas para no convertirlo en spam:
- Solo servicios con free tier real y ficha verificada reciente.
- Contacto por canal público del servicio (correo de soporte/contacto
  publicado, o formulario). Nada de listas compradas ni correos adivinados.
- Tandas pequeñas (10–15), personalizadas con su dato concreto, un solo
  recordatorio máximo, opt-out claro. Firmado zorvanx, divulgación de que
  es el mantenedor.
- Priorizar servicios pequeños/indie (responden) sobre gigantes (no).

Texto listo:

> Subject: Your free tier is listed on FreeQuota — free verified badge
>
> Hi <name> team,
>
> I maintain FreeQuota, an open directory that verifies free-tier limits
> against official pricing pages. <Service> is listed with its current
> free tier (<limit>, card required: <yes/no>, last verified <date>):
> https://freequota.pages.dev/services/<slug>/
>
> If it's useful, there's a free embeddable badge showing your verified
> free tier and last-checked date — it updates when we re-verify:
> <embed snippet>
>
> If any detail on your listing is wrong, tell me and I'll fix it the
> same day; corrections from providers are exactly what keeps the data
> honest. No payment involved, and listing/ranking is never for sale.
>
> — zorvanx (maker; the directory is maintained with AI assistance and
> every entry links its official source)

Nota: el snippet debe ser el real de `site/badge/`; si hoy el badge es
genérico y no por servicio con fecha, ese es el arreglo previo (el dataset
card ya promete `/badge/<id>.svg`: verificar que existe por servicio).

---

## 7. SEO — huecos concretos (estado local comprobado 2026-12-24)

Ya existe: 628 fichas, 21 páginas alternatives, 16 compare, 6 best,
/changes/ con RSS, /es/ parcial, sitemap, robots permisivo.
Huecos accionables, en orden:

1. **JSON-LD `Dataset`** en home o /data/ con distribution CSV/JSON
   (alimenta Google Dataset Search sin depender de HF/Zenodo).
2. **llms.txt** — no existe. El playbook dice que el 97 % recibe cero
   peticiones; es higiene barata (30 min), no una estrategia. Hacerlo
   una vez y olvidarlo.
3. **Página /statistics** («State of Free Tiers»): % con tarjeta, % recortado
   en 2026, medianas por categoría, con anclas por estadística y cita
   copiable. Es el activo enlazable que falta y la materia prima del
   artículo de enero (§5.4). Todo computable del dataset local.
4. **Páginas de cambio permanentes** /changes/<servicio>-<fecha> con
   antes/después + fuente + alternativa de migración. Hoy /changes/ es
   una sola página; cada recorte futuro merece URL propia indexable
   (las búsquedas «<servicio> free tier removed» llegan solas).
5. **Alternatives hasta ~50** (hoy 21) solo donde haya ≥4 alternativas
   reales del dataset; compare curados (hoy 16) sin combinatoria.
6. **Long-tail por modificador**: categorías × «no credit card» /
   «no card required» — es literalmente el dato diferencial de FreeQuota
   y la búsqueda que hacen los devs. Una página por categoría con ese
   filtro, generada del dataset, con fecha de verificación visible.
7. **Search Console + Bing Webmaster**: verificar propiedad del subdominio
   pages.dev (meta tag) para ver consultas reales; sin eso el SEO es a
   ciegas. **Flag**: cuenta Google del dueño; 10 min suyos o con su sí.

---

## 8. Secuencia recomendada (enero, sin gasto)

Semana del 29 dic (sin conversación pública):
1. Logo PNG + 3 capturas (desbloquea DevHunt/TinyLaunch/StartupBase/PH).
2. Publicar HF dataset; Zenodo DOI; Kaggle si Alain verifica teléfono.
3. Correo a Console.dev; encolar Launching Next + FutureTools (pack del 23).
4. DevHunt listing gratuito. OpenAlternative solo si el flujo no pide pago.
5. JSON-LD Dataset + llms.txt + /statistics en el repo.

Semana del 5–12 ene (conversación):
6. Indie Hackers milestone (§5.1) con cifras actualizadas.
7. Reddit r/SideProject y dev.to solo si se resuelven identidad/regla IA.
8. Artículo «State of Free Tiers» en Hashnode/Medium + pitch a Changelog.
9. Primera tanda badge outreach (10–15 servicios indie).
10. PR free-for-dev escrito por Alain si quiere intentarlo.
11. Product Hunt solo con capturas, primer comentario suyo y semana normal.

Medición: /api/stats antes/después de cada canal, anotado en
`data/LANZAMIENTO-LOG-2026-12-23.md` (no backdatear). UTM por canal donde
el enlace lo permita (directorios sí; PRs de awesome no, lo prohíben las
normas de formato).

## Flags que necesitan al dueño
- Kaggle: verificación por teléfono (su número) o saltar.
- Peerlist: perfil con nombre real/foto o descartado.
- free-for-dev y Show HN: texto escrito por él.
- Reddit/dev.to: confirmar identidad zorvanx.
- Search Console: su cuenta Google.
- Licencia del dataset en Zenodo: MIT (actual) vs CC BY 4.0 (atribución).
- Todo lo demás (HF, Zenodo, Console, DevHunt, directorios gratuitos,
  Indie Hackers, badge outreach) cabe en el «sí para lo que necesites»,
  firmado zorvanx, sin gasto y con divulgación IA donde aplique.
