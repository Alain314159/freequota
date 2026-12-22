# 04 — GitHub repo as funnel (README, FUNDING, topics, stars → site → donate)

Reviewer 04/50 · 2026-12-22 · Solo lectura: sin código, sin gasto, sin publicar/contactar.
Repo: `Alain314159/freequota` (público, main @ 9ee7003) → sitio https://freequota.pages.dev/ → donación USDT BEP-20.

## Evidencia (verificada hoy)

**Estado del embudo: existe, pero con 0 tráfico en la entrada.**
- GitHub (página pública del repo, leída hoy): **0 stars, 0 watchers, 0 forks, 0 releases**, creado 2026-12-17, 73 commits. Pizarra: 52 pageviews totales, 0 donaciones. El embudo no falla en conversión: falla en que nadie entra.
- Descripción del repo: «FreeQuota — every free tier, verified: **627** AI & dev services…» — desactualizada: README/dataset ya dicen **628** (462 gratis). La descripción es lo que se ve en búsqueda de GitHub y en shares; un número viejo resta credibilidad justo en el escaparate.
- Topics actuales (5 de 20 posibles): `ai-api`, `awesome-list`, `dataset`, `developer-tools`, `free-tier`. Faltan los términos que la gente busca: `free-api`, `llm-api`/`llm`, `open-data`, `awesome`, `artificial-intelligence`, `saas`, `pricing`, `api`. Topics = superficie de descubrimiento gratis dentro de GitHub; se está usando el 25%.
- Campo *homepage/website* del repo: no consta en los metadatos leídos. Si está vacío, se pierde el enlace más visible (junto a la descripción, encima del README) hacia el sitio, que es donde está el flujo de donación completo (presets, muro de donantes, claim).
- `.github/FUNDING.yml`: un solo `custom: ["https://freequota.pages.dev/#support"]`. Correcto y coherente (sin cuentas, sin KYC), pero: (a) no pude verificar en el texto extraído que el botón ♥ Sponsor se renderice — hay que mirarlo visualmente; (b) el enlace va sin UTM, igual que el enlace al sitio en el README, así que **hoy es imposible atribuir una donación o visita a GitHub** frente a otras fuentes (Cloudflare Web Analytics existe según `data/ANALYTICS.md`, pero sin UTM todo GitHub cae en un mismo referrer genérico o directo).
- README (980 líneas, ~172 KB, 746 filas de tabla; **generado** por `scripts/build_readme.py` — nunca editar a mano):
  - Bien: enlace al sitio en la línea 11, dataset MIT enlazado, badge de daily-check vivo, ask de star+donación arriba (línea 22) y repetido al final (## Support). Dirección USDT consistente en README, sitio, /sponsor/ y /about/ (misma `0xBFb1…4372`, aviso BEP-20 en todos).
  - Mal para funnel: el ask llega **antes** de demostrar valor (línea 22, antes de «Why» y de cualquier tabla) y con la dirección cruda: quien dona desde el README salta el flujo del sitio (monto exacto identificable, muro de donantes, claim con TXID) → donación anónima no atribuible y sin prueba social que mostrar al siguiente.
  - Sin tabla de contenidos, sin screenshot/GIF del sitio, categorías con slug crudo (`## ai-agents`, `## other-dev`): 59 secciones planas. Quien aterriza desde búsqueda de GitHub no tiene mapa ni ve el producto (el sitio con filtros) sin hacer clic a ciegas.
  - El párrafo de bot-coverage (líneas 14–20) es honesto pero denso y defensivo para un primer pantallazo: ocupa el espacio prime del funnel con metodología antes que con el beneficio. Ya existe /methodology/ para eso.
  - Sin sección «Recently changed/cut» en el README: el bot genera ese contenido (changes/feed) y es el gancho de retorno/watch; hoy el README es estático entre regeneraciones y no da motivo para *watch* (0 watchers) ni para volver.
- Sin releases (0) y sin workflow de release: no hay canal de notificación a watchers ni «versión» citable del dataset; el feed RSS del sitio no se anuncia en el README.
- CONTRIBUTING.md e issue template existen y son sólidos (regla «no source, no merge»); pero ni CONTRIBUTING ni el template mencionan star/sitio/donación: el contribuyente que llega a corregir un dato es el visitante con más intención y no recibe ningún ask.
- Identidad: el repo vive bajo el usuario personal `Alain314159` y el README no firma `zorvanx`. Según la regla vigente (trabajo público firmado zorvanx, username se queda), el display name debería ser zorvanx; no verifiqué el perfil, solo el repo. Marcar para confirmar, no asumir.
- `data/GROWTH-PLAYBOOK.md` §8 ya diagnosticó casi todo esto (ToC, nombres humanos, hook «recently cut», badges, topics, awesome-index tras ≥30 días). Este informe lo confirma con el estado real y lo ordena por funnel; no hace falta re-investigar, hace falta ejecutar con sí.

## Safe fixes (propuestas, sin aplicar — todo vía `build_readme.py`/settings, $0)

Ordenadas por impacto/esfuerzo dentro del embudo:

1. **Descripción + homepage + topics** (settings del repo, 5 min): descripción con 628 y gancho («verified daily, card required?, expires?»), website = https://freequota.pages.dev/, subir a ~15 topics con los términos de búsqueda de arriba. Impacto alto/esfuerzo mínimo: es la única superficie de descubrimiento que ya existe.
2. **UTM en los dos enlaces GitHub→sitio** (README línea 11 y FUNDING.yml): `?utm_source=github&utm_medium=readme|funding`. Sin esto nunca se sabrá si el funnel convierte; con esto, cada donación futura es atribuible. Ojo: el ancla `#support` va después del query.
3. **Reordenar el primer pantallazo del README** (en `build_readme.py`): beneficio → screenshot del sitio → «Browse & filter» → 3 bullets de diferenciación → ask. Mover el párrafo de bot-coverage a una línea con enlace a /methodology/. El ask de donación en el README debería enlazar a `/#support` (flujo completo con muro) y dejar la dirección cruda solo en la sección final ## Support, no arriba.
4. **ToC + nombres humanos de categoría** en el generador (mapa slug→nombre ya implícito en el sitio): convierte 172 KB de muro en índice navegable y mejora el matching con búsquedas internas de GitHub.
5. **Sección «Recently cut/changed»** generada desde `data/changes.json` (ya existe) arriba de las tablas + enlace a /changes/ y al RSS: contenido fresco = motivo de star/watch/retorno, y es el diferenciador frente a listas estáticas.
6. **Ask en CONTRIBUTING + issue template** (una línea: star + sitio) y badge de stars cuando haya >0 (hoy un badge «0» resta; no ponerlo aún).
7. **Release semanal del dataset** (tag + nota con cambios, automatizable en el workflow existente): da canal a watchers y URL citable; las notas de release son otra superficie indexable con enlace al sitio/donación. Sin prometer cadencia que el bot no cumpla.
8. Verificar visualmente que el botón ♥ Sponsor aparece (FUNDING.yml válido ≠ botón visible si el repo tiene sponsors desactivado en settings).

Lo que **no** recomiendo: pedir stars en el título/descripción, badges de «0 stars», GitHub Sponsors (exige cuenta/banco/KYC — incompatible con la regla cripto sin documento), ni comprar/intercambiar stars (falso, prohibido por reglas del proyecto).

## Necesita sí de Alain

- **Todo cambio público**: descripción, homepage, topics, texto del README (vía generador), FUNDING.yml, CONTRIBUTING. Nada se ha tocado.
- Confirmar identidad pública del repo/perfil (display name `zorvanx`) antes de cualquier promoción.
- **Awesome-index / listas externas** (awesome, awesome-llm, etc.): es publicar/contactar en repos ajenos → sí explícito por cada envío, y el playbook dice esperar ≥30 días desde el 2026-12-17 (≈2027-01-16) + lint. Sin sí, no se prepara ni el PR.
- Cualquier lanzamiento (Show HN, Product Hunt, Reddit): fuera de este frente y parado por regla general sin su orden.
- Decidir si el ask principal del README pasa a ser el sitio (/#support) en vez de la dirección cruda: es decisión de cobro/atribución, suya.

## Veredicto funnel

La tubería repo→sitio→donación está construida y es coherente (FUNDING, #support, dirección única, aviso de red). Lo que falta es entrada (0 stars = 0 descubrimiento) y medición (sin UTM). Los fixes 1–3 son de una tarde y $0; sin ellos, cualquier tráfico futuro que llegue por GitHub se perderá sin dejar rastro medible.
