# 50 — Checklist de implementación inmediata segura (sin gastar / lanzar / contactar)

Revisor 50/50 · 2026-12-22 · Solo informe. **No se editó código.**
Estado de partida (`PIZARRA.md`): 628 servicios / 462 gratis, 52 pageviews,
0 donaciones, bot 627/628, 117 pending. Reglas vigentes: sin gastar, sin
dominio pago, sin lanzar/publicar/contactar sin sí de Alain, sin identidad
falsa, bot Gemini intacto.

## Qué significa «inmediato seguro» aquí

Un ítem entra solo si cumple **todo** esto:

- $0, sin cuentas nuevas, sin red publicitaria, sin contactar a nadie,
  sin publicar/anunciar nada fuera del repo.
- No cambia precio ni oferta (sponsor sigue 29 USDT/30 días), no cambia
  ranking/inclusión/límites, no toca el bot ni `data/services.json`.
- Reversible con un revert; si se despliega por accidente, no cobra, no
  promete y no expone datos nuevos.
- Reutiliza lo que ya existe (Worker de donaciones/analytics, CSP actual,
  generador `scripts/gen_pages.py`): ninguna dependencia nueva.
- Implementarlo en local/PR es seguro; **desplegar a Pages/Worker sigue
  necesitando el sí de Alain**, como todo lo demás.

**Orden = tamaño de cambio de código, de menor a mayor.** Tamaño = líneas
escritas a mano estimadas (LOC), **sin contar** el diff generado
(`site/services/**`, `sitemap.xml`, `README.md` regenerados pueden ser
cientos de archivos por un cambio de 2 líneas en la plantilla; eso es
ruido de revisión, no riesgo, pero hay que regenerar y commitear junto).
Estimaciones, no mediciones: ±50 % es normal.

## Tabla resumen (menor → mayor)

| # | Ítem | LOC mano | Archivos mano | Riesgo |
|---|------|---------:|---------------|--------|
| 1 | RSS autodiscovery en la home EN | 1 | `site/index.html` | nulo |
| 2 | `lastmod` del sitemap nunca en el futuro | 2–4 | `scripts/gen_pages.py` | nulo |
| 3 | Quitar conteos duros caducados (627≠628) en badge/data | 4–6 | `site/badge/index.html`, `site/data/index.html` | nulo |
| 4 | Preset deja de marcarse al teclear importe libre | 3–5 | `site/app.js` | nulo |
| 5 | Enlace «Support» en el pie de páginas generadas | 2–4 | `scripts/gen_pages.py` | nulo |
| 6 | Enlaces Support/Sponsor en pie de home + README | 4–8 | `site/index.html`, `scripts/build_readme.py` | nulo |
| 7 | About/Sponsor enlazan al formulario con copiar, no solo dirección cruda | 4–8 | `scripts/gen_pages.py` | bajo |
| 8 | Reordenar `#support`: camino anónimo primero, nombre opcional al final | 10–20 movidas | `site/index.html` | bajo |
| 9 | Snippet de badge por servicio en su ficha | 10–18 | `scripts/gen_pages.py` | bajo |
| 10 | CTA de apoyo discreto en fichas/hubs/changes (plantilla) | 20–35 | `scripts/gen_pages.py`, `site/styles.css` | bajo |
| 11 | JSON-LD `Dataset`/`ItemList` en home y hubs | 20–40 | `site/index.html`, `scripts/gen_pages.py` | bajo |
| 12 | Eventos de funnel de donación (agregados, sin PII) | 45–80 | `site/app.js`, `worker/src/lib.js`, `worker/src/index.js`, tests | medio-bajo |
| 13 | Cerrar fichas huérfanas de enlazado interno + test que lo vigile | 40–90 | `scripts/gen_pages.py`, test nuevo | medio-bajo |
| 14 | Slot de sponsor **dormido** (vacío por defecto, etiquetado, fuera del ranking) | 80–140 | `scripts/gen_pages.py`, `site/app.js`, `site/styles.css`, `data/sponsor.json` nuevo | medio |

Total si se hace todo: ~250–450 LOC a mano. Los ítems 1–11 son una sola
sesión corta; 12–14 merecen PRs separados.

---

## Detalle y criterio de aceptación

### 1. RSS autodiscovery en la home EN — 1 LOC
- [ ] Añadir en `site/index.html` el mismo
  `<link rel="alternate" type="application/rss+xml" … href="/feed.xml">`
  que ya tienen `site/es/index.html` y todas las páginas generadas
  (`scripts/gen_pages.py:136`). Hoy la home EN es la única sin él.
- Por qué monetiza: el feed de cambios es el activo de retención gratis;
  sin autodiscovery los lectores no lo encuentran desde la página principal.
- Aceptación: `grep -c 'application/rss+xml' site/index.html` = 1.

### 2. `lastmod` nunca en el futuro — 2–4 LOC
- [ ] En `scripts/gen_pages.py` (bloque sitemap, `latest_change`), capar
  cada `lastmod` a la fecha de hoy UTC. Hoy el sitemap declara
  `2026-12-28` (fecha futura de un cambio programado) — señal SEO mala y
  falsa: la página no cambió en el futuro.
- Aceptación: tras `python3 scripts/gen_pages.py`, ningún `lastmod` >
  hoy; el resto del sitemap idéntico salvo esa fecha.

### 3. Quitar conteos duros caducados — 4–6 LOC
- [ ] `site/badge/index.html` y `site/data/index.html` dicen «627
  services»; el dataset tiene 628. Son páginas a mano que el generador no
  toca, así que volverán a caducar. Arreglo seguro: quitar el número
  («AI and developer services…») en vez de actualizarlo a 628.
- Por qué monetiza: un sponsor/donante que ve dos cifras distintas en el
  mismo sitio descuenta confianza; y cada conteo duro es deuda.
- Aceptación: `grep -rn '627' site/badge site/data/index.html` sin
  resultados; ninguna cifra de conteo escrita a mano fuera de generadores.

### 4. Preset desmarcado al teclear importe libre — 3–5 LOC
- [ ] En `bindSupport()` (`site/app.js`), el handler de `customIn`
  limpia `exactAmount` pero deja `aria-pressed="true"` en el preset $5
  mientras se muestra otro importe. Al teclear importe libre, poner
  todos los presets a `aria-pressed="false"`.
- Por qué monetiza: estado visual/lector de pantalla contradictorio justo
  en el paso de pagar; es el tipo de detalle que hace dudar antes de enviar.
- Aceptación: teclear «7» → ningún preset marcado, salida «7 USDT»;
  pulsar un preset → limpia el campo libre (ya lo hace) y marca solo ese.

### 5. «Support» en el pie de las páginas generadas — 2–4 LOC
- [ ] El pie que emite `page()` en `scripts/gen_pages.py` (EN y ES)
  enlaza Methodology/About/Sponsor/Changes/RSS/GitHub, pero no a la
  donación. Añadir `♥ Support` → `/#support` (ES: `♥ Apoyar` → `/#support`
  mientras no exista bloque ES; no inventar página nueva aquí).
- Por qué monetiza: hoy el ask de donación vive solo en la home tras 60
  tarjetas; las ~683 páginas generadas solo ofrecen patrocinio de negocio.
- Aceptación: regenerar; una ficha, un hub y `/changes/` muestran el
  enlace en el pie; diff generado = solo esa línea por página.

### 6. Support/Sponsor en pie de home y en README — 4–8 LOC
- [ ] Pie de `site/index.html`: añadir enlaces a `#support` y
  `/sponsor/` (hoy solo dataset + explicación de Mi Stack).
- [ ] `scripts/build_readme.py`: junto a la dirección cruda (bloques
  Support de cabecera y cierre), enlazar `https://freequota.pages.dev/#support`
  —donde hay presets y botón de copiar— y `/sponsor/`. La dirección se
  queda (quien ya está en su wallet no necesita el sitio), pero deja de
  ser el único camino. `.github/FUNDING.yml` ya apunta a `/#support`: no tocar.
- Aceptación: `python3 scripts/build_readme.py` y el README muestra ambos
  enlaces; ninguna otra línea del README cambia salvo conteos del día.

### 7. About/Sponsor: camino al formulario con copiar — 4–8 LOC
- [ ] `donation_block` en `scripts/gen_pages.py` imprime la dirección en
  crudo, sin copiar ni importe: copiar 42 caracteres a mano en móvil es
  donde se pierde el pago. Añadir una línea: enlace a `/#support`
  («copy the address and pick an amount there») manteniendo dirección y
  aviso de red para quien pague directo.
- No añadir botón copiar con JS nuevo en páginas generadas en este paso:
  el enlace reutiliza el formulario ya probado y no mete script en 683
  páginas. Si luego se quiere copiar in situ, es otro ítem con su test.
- Aceptación: `/about/` y `/sponsor/` regeneradas con el enlace; la
  dirección sigue coincidiendo con `site/index.html` (el generador ya
  aborta si no).

### 8. Reordenar `#support`: anónimo primero — 10–20 LOC movidas, 0 JS
- [ ] Orden actual (`site/index.html`): presets → nombre → importe libre
  → botón «Get my exact amount» → «Send … to:» → nota que aclara que se
  puede donar anónimo sin ese botón. El botón primario no dona: pide un
  importe exacto al Worker. Quien solo quiere enviar 5 USDT debe deducirlo.
- [ ] Reordenar solo HTML: presets + importe libre juntos → dirección +
  copiar dirección/importe + aviso de red → bloque opcional «¿Quieres
  salir en el muro?» con nombre + botón de importe exacto → claim plegado
  (ya está bien) → muro. Mismos `id` que usa `bindSupport()`: no renombrar
  ninguno, así `app.js` no cambia.
- Por qué monetiza: quita el trámite aparente del camino corto sin tocar
  la lógica de pledge/claim ni la oferta.
- Aceptación: donar anónimo se entiende sin leer letra pequeña; pledge con
  nombre y claim siguen funcionando en local contra el Worker actual;
  orden de tabulación = orden visual.

### 9. Snippet de badge en cada ficha — 10–18 LOC
- [ ] El badge vivo por servicio ya existe (Worker `/badge/<id>.svg` +
  página `/badge/`), pero la ficha del servicio no lo ofrece. Añadir al
  final del cuerpo de ficha en `scripts/gen_pages.py` un bloque plegado
  `<details>` con el Markdown listo para pegar, enlazando a la propia ficha.
- Por qué monetiza: cada badge incrustado es un backlink y tráfico gratis
  permanente; es distribución sin contactar a nadie (lo descubre quien ya
  visita su ficha). No prometer nada al servicio por incrustarlo.
- Aceptación: una ficha muestra el snippet con su `id` correcto; el SVG
  referenciado es el del Worker ya existente; sin JS nuevo.

### 10. CTA de apoyo en el momento de valor — 20–35 LOC
- [ ] Una línea discreta y reutilizable en plantilla (helper en
  `scripts/gen_pages.py` + clase en `site/styles.css`): al final de
  fichas de servicio, hubs y `/changes/`, p. ej. «FreeQuota is free and
  verified daily — ♥ support it» → `/#support`. Una por página, nunca
  dentro de la tabla de límites ni entre resultados.
- Guardas: sin popups, sin sticky, sin cuenta atrás, sin cifras de
  recaudación (hoy 0 donaciones: no inventar prueba social). Texto ES en
  páginas ES si se aplica allí; si no, dejar ES fuera de este ítem.
- Aceptación: regenerar y revisar 3 plantillas en móvil 390px: el CTA no
  desplaza contenido (sin CLS nuevo) ni compite con «Visit <servicio>».

### 11. JSON-LD `Dataset` / `ItemList` — 20–40 LOC
- [ ] La home ya trae `WebSite`; las generadas no traen datos
  estructurados. Añadir `Dataset` (home y `/data/` si se toca) e
  `ItemList` en hubs desde `page()`/plantilla de hub, solo con datos ya
  visibles en la página (nombre, URL, descripción). Nada de `offers`,
  precios ni ratings inventados.
- Por qué monetiza: elegibilidad para resultados enriquecidos de dataset
  y mejor comprensión por buscadores = tráfico orgánico, el cuello real
  con 52 pageviews.
- Aceptación: JSON válido (parsea), URLs = canónicas existentes, ningún
  campo que no esté ya en el HTML visible.

### 12. Eventos de funnel de donación — 45–80 LOC (PR propio)
- [ ] Hoy solo hay `pageview`/`search`/`search_zero`
  (`worker/src/lib.js: EVENT_TYPES`) y la home es la única que emite
  `pageview` (`site/app.js: sendEvent`). El funnel de donación es invisible:
  no se sabe si nadie ve `#support` o si lo ven y no copian la dirección.
- [ ] Añadir tipos agregados al allowlist y emitirlos desde `bindSupport()`:
  `support_view` (IntersectionObserver, una vez por carga),
  `support_copy_address`, `support_copy_amount`, `support_preset`,
  `support_pledge_ok`, `support_claim_ok`. Clave = path normalizado como
  en `pageview`. **Sin importe, sin nombre, sin dirección, sin tx**: solo
  conteos por día/tipo/path en la tabla D1 que ya existe. Sin cookies.
- [ ] Extender `/api/stats` con los totales por tipo (ya agrupa por tipo;
  probablemente basta exponerlos) y tests en `worker/test/` para el
  allowlist y el rechazo de claves con PII.
- Guardas: `validateEvent` debe seguir rechazando todo lo no listado;
  rate-limit existente intacto; si el Worker cae, la donación por
  dirección sigue funcionando (los eventos ya fallan en silencio).
- Aceptación: en local, cada acción suma 1 en su contador y ninguna
  fila guarda importe/nombre; con 52 pageviews esto no da tasas, da el
  denominador para cuando haya tráfico. No hacer A/B con este volumen.

### 13. Fichas huérfanas de enlazado interno + test — 40–90 LOC (PR propio)
- [ ] El informe 11 midió ~135 fichas sin enlaces internos entrantes:
  existen en el sitemap pero ninguna página las enlaza, así que el
  buscador las descubre peor y el visitante nunca llega. Cerrar el hueco
  desde plantilla (p. ej. bloque «More in <categoría>» determinista en la
  ficha, o ampliar alternativas) sin tocar ranking de hubs ni límites.
- [ ] Test/guardia en el generador o script de test: tras generar, toda
  ficha tiene ≥1 enlace interno entrante desde otra página generada;
  si una futura alta queda huérfana, el CI lo dice.
- Por qué monetiza: es tráfico orgánico sobre páginas que ya existen y ya
  están verificadas; el activo está pagado, falta que se encuentre.
- Aceptación: conteo de huérfanas = 0 medido sobre `site/` regenerado;
  ninguna ficha enlaza a sí misma como único entrante; diff de contenido
  limitado al bloque nuevo.

### 14. Slot de sponsor dormido — 80–140 LOC (PR propio, el mayor)
- [ ] Preparar el inventario sin venderlo ni anunciarlo: `data/sponsor.json`
  con estado vacío/`null` por defecto; render en plantilla (home bajo el
  buscador o sobre el pie, y/o hubs) **solo si** hay sponsor activo, con
  etiqueta visible «Sponsored», `rel="sponsored noopener"`, altura
  reservada anti-CLS (reutilizar el criterio de `.ad-slot` en
  `site/styles.css`, hoy `display:none` y sin uso) y fecha de fin que lo
  apaga solo al caducar.
- [ ] Cortafuegos por construcción: el slot no lee ni escribe ranking,
  inclusión, límites ni verificación; un test comprueba que con sponsor
  activo de ejemplo el orden de hubs/fichas no cambia, y que con el JSON
  vacío el HTML generado es idéntico al actual (salvo el propio slot ausente).
- Por qué ahora y dormido: cuando Alain apruebe vender, activar es editar
  un JSON, no diseñar bajo presión con un pagador esperando. Hoy no se
  contacta a nadie, no se cobra y no se muestra nada.
- Aceptación: con JSON vacío, diff visual cero; con fixture local, slot
  etiquetado, caduca solo, y ningún enlace de sponsor sin `rel="sponsored"`.

---

## Explícitamente fuera de este checklist (necesitan sí/decisión aparte)

- **Activar anuncios** (Adsterra u otra red): cuenta, script de tercero,
  ampliar CSP y umbral de tráfico. El `.ad-slot` dormido se queda como está;
  no insertar huecos visibles vacíos «para preparar».
- **Contactar sponsors, publicar/lanzar** (HN, dev.to, Reddit, directorios),
  dar de alta Search Console u otra cuenta externa.
- **Cambiar precio/oferta** de sponsor o presets de donación, añadir redes
  de cobro nuevas (otras cadenas/tokens) o cuentas de pago.
- **QR / deep-link de pago** (`ethereum:…transfer`): sin probar en wallet
  real un importe/decimales mal codificados pueden perder fondos del
  donante; no es «seguro» hasta verificarlo con una transacción real
  aprobada por Alain. El copiar dirección+importe ya cubre el camino.
- **`og:image`**: no hay imagen social en el repo (solo el SVG del badge,
  que las tarjetas sociales no renderizan bien). Crear/aprobar el asset es
  decisión de diseño; cuando exista, son ~4 LOC de meta en `page()` + home.
- **A/B tests**: con 52 pageviews y 0 conversiones no hay señal; primero
  ítem 12 (medir), luego tráfico, luego experimentar.

## Orden de ejecución sugerido y verificación

1. **Lote A (una sesión, ~30–60 LOC):** ítems 1–7. Todo nulo/bajo riesgo.
2. **Lote B:** ítems 8–11 (reordenar support + badge + CTA + JSON-LD).
3. **PRs separados:** 12 (funnel), 13 (huérfanas), 14 (slot dormido),
   en ese orden: medir antes que vender inventario.

Verificación tras cada lote (comandos que ya usa el repo):

```bash
python3 scripts/validate.py        # esquema del dataset, exit 0
python3 scripts/gen_pages.py       # regenera site/ + sitemap; revisar diff
python3 scripts/build_readme.py    # solo si se tocó el README builder
node --test worker/test/           # solo si se tocó el Worker (ítem 12)
git diff --stat                    # el diff generado debe ser solo lo esperado
```

Y a mano, en local: home en móvil (390px) sin scroll horizontal, camino
anónimo de donación comprensible sin abrir el bloque opcional, una ficha
y un hub con su pie/CTA nuevos, y ninguna cifra en pantalla que el repo
no pueda sostener hoy (628/462, 0 donaciones, sin totales inventados).

## Qué necesita sí de Alain

- **Para implementar en local/PR:** nada de este checklist gasta, contacta
  ni publica; aun así, el orden y el texto exacto del CTA (ítem 10) y del
  reordenado (ítem 8) son suyos si quiere verlos antes.
- **Para desplegar** cualquier lote a Pages/Worker: su sí, como siempre.
- **Para activar** sponsor (ítem 14 con datos reales), anuncios, QR o
  lanzamiento: decisiones separadas, fuera de este documento.
