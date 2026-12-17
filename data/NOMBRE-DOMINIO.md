# Nombre y dominio — decisión (2026-12-17)

## Veredicto: RENOMBRAR. La colisión es real, activa y en el mismo nicho.

## El proyecto anterior no es «anterior»: está vivo y compitiendo

- **FreeTier Radar** de Marcel Kanters: https://freetier-radar.marcelkanters.workers.dev/
  (también /providers/, /rankings/, /developers/, /search-apis/, /changes/).
- Activo hoy: su feed de cambios muestra entradas del **17 dic 2026**; páginas verificadas
  sep–dic 2026; test diario de modelos free a las 06:10 UTC; API pública
  `/api/working.json`. Es, en esencia, el mismo producto: directorio de free tiers de
  IA/APIs con verificación y feed de cambios.
- Consecuencias de quedarnos el nombre: confusión en buscadores (él ya indexa con ese
  nombre exacto), acusación de clon en Show HN/Reddit (fatal para donaciones/sponsors),
  y riesgo de marca: aunque «free tier radar» es descriptivo y probablemente no haya
  marca registrada (no se encontró registro; búsqueda web sin resultados de trademark,
  PH ni HN para ese proyecto), el uso previo en el mismo nicho le da derechos de
  *common law* en EE. UU. y, sobre todo, la narrativa. No vale la pena pelear por un
  nombre descriptivo genérico.
- No se encontró lanzamiento suyo en Product Hunt ni Hacker News (búsqueda 2026-12-17):
  aún no ha ocupado esos canales, pero el nombre ya está quemado en Google.

## Disponibilidad de freetierradar.*

RDAP (rdap.org, siguiendo redirecciones al registro) el 2026-12-17:
404 = sin registro en RDAP (probablemente libre; puede ser premium/reservado,
confirmar en el registrador antes de pagar). 200 = registrado.

| Dominio | Estado RDAP |
|---|---|
| freetierradar.com | **Registrado** (200) |
| freetierradar.dev | Sin registro (404) |
| freetierradar.io | Sin registro (404) |
| freetierradar.app | Sin registro (404) |

GitHub: usuario/org `freetierradar` = 404 (libre). Pero da igual: con el competidor
activo, comprar freetierradar.dev solo compra la confusión.

## Alternativas (evidencia 2026-12-17: RDAP + GitHub API)

| Nombre | Dominios sin registro (404) | Registrados | GitHub org/user | Nota |
|---|---|---|---|---|
| **FreeQuota** ⭐ | freequota.dev, freequota.io | freequota.com | 404 libre | Claro, buscable («free quota»), corto, marca propia. 3 repos menores con ese nombre. |
| TierWatch | tierwatch.dev, tierwatch.io | tierwatch.com | 404 libre | Evoca vigilancia de recortes; 5 repos menores. |
| FreeTier Index | freetierindex.com, freetierindex.dev | — | 404 libre | Descriptivo y con .com; menos marca, más SEO. |
| FreePlan Index | freeplanindex.com, freeplanindex.dev | — | 404 libre | Igual que el anterior, «plan» más amplio que «tier». |
| QuotaRadar | quotaradar.io (quotaradar.dev no respondió) | quotaradar.com | 404 libre | Mantiene «radar»; 7 repos menores. |
| TierRadar | tierradar.io (tierradar.dev no respondió) | — | 404 libre | Corto; pierde «free». |
| ZeroCostStack | zerocoststack.com, zerocoststack.dev | — | **Ocupado** (200) | Bueno para devs, estrecho para apps de consumo. |
| FreeStack | freestack.io | freestack.dev, freestack.com | (no verificado) | Genérico; colisiones probables. |
| FreePlan | freeplan.dev, freeplan.io | freeplan.com | **Ocupado** (200), 224 repos | Demasiado genérico. |
| PlanRadar | planradar.dev, planradar.io | — | **Ocupado** (200) | Descartado por org ocupada. |

Descartados por registrados: freetier.dev, zerobill.dev, tierzero.dev,
freetierwatch.com, quotafox.com, zerotier.dev (además ZeroTier es marca conocida).
freetier.directory: RDAP devolvió 403, sin confirmar.

## Recomendación

**FreeQuota — freequota.dev** (y si el presupuesto da, también freequota.io como
defensa; el .com está registrado por terceros, asumirlo).

- Dice exactamente qué es sin copiar al competidor; «quota» cubre límites de API y
  planes de apps; funciona en inglés y se entiende en español.
- Org de GitHub `freequota` libre según API (404); repo `freequota` o
  `Alain314159/freequota`.
- Tagline de transición: «FreeQuota — every free tier, verified».

Segunda opción si se prefiere .com: **FreeTier Index — freetierindex.com**
(más descriptivo/SEO, menos marca).

## Antes de pagar (no se compró ni registró nada)

1. Confirmar en Cloudflare Registrar/Porkbun que freequota.dev no es premium y su
   precio/renovación (.dev suele ~10–15 USD/año; verificar, no asumir).
2. Re-chequear RDAP el mismo día: un 404 de hoy no reserva nada.
3. Registrar también la org de GitHub `freequota` el mismo día que el dominio.
4. Renombrar repo, Pages, README, FUNDING y borradores de lanzamiento en un solo
   cambio; redirigir free-tier-radar-9n5.pages.dev al dominio nuevo.
