# 02 — Donación: señales de confianza (metodología, fechas verificadas, muro vacío)

Revisor 02/50 · 2026-12-22 · Solo informe, sin código.
Estado de partida (PIZARRA.md): 628 servicios / 462 gratis, 52 pageviews, **0 donaciones**, bot 627/628, 117 pending.
Skill search: `monetize`/`open-source-marketing` localizados; el primero es de ingreso personal (no aplica), no se usó ninguno como receta.

## Veredicto corto

La confianza **ya existe en el producto** (metodología honesta, fecha + fuente oficial por tarjeta, bot que no edita solo), pero **no está presente en el momento de donar**: el bloque «Support the radar» pide dinero sin enlazar metodología, confianza ni cambios, y promete un muro de donantes que hoy está vacío. El arreglo no es inventar prueba social, es **trasladar la prueba que ya hay** (cobertura del bot, fechas, historial de cambios, repo MIT) junto al botón, y corregir una frase de fecha que exagera sin querer.

## Evidencia (repo + vivo, 2026-12-22)

### Lo que ya genera confianza

- `site/methodology/index.html`: fuente oficial enlazada con fecha por servicio; «not stated» en vez de adivinar; trial nunca presentado como free tier; el bot **marca para re-verificación humana y nunca edita límites solo**; «Paid placement never affects ranking»; correcciones solo con fuente oficial. Es una metodología mejor que la de la mayoría de directorios.
- Cada tarjeta (`site/app.js:637`): «Verified <fecha> · official source · report an error». La fecha no es decorativa: está junto a la fuente comprobable.
- Datos: 628/628 entradas con `source_url`; `verified_at` 2026-12-17 (482), 12-18 (73), 12-19 (73); `data/staleness-report.md` (12-22): 628 fresh ≤30d, 0 stale. `site/confidence.html` (generado 12-22): 507 high, 121 medium, 0 low, calculado, no a mano.
- Bot (`data/bot-status.json`, 12-22): cobertura 627/628 (610 primary + 17 secondary), 613 páginas traídas ese día, 15 fallos, 120 flagged pending. El README lo cuenta con esa granularidad, incluida la debilidad de «secondary».
- Dirección de donación **idéntica** en home, `/about/`, `/sponsor/` y README (`0xBFb1…4372`, BEP-20) con aviso de red e irreversibilidad. Consistencia = señal anti-suplantación. Claim por tx hash verificado on-chain (`app.js:1129-1146`).
- El muro vacío **no se muestra**: `loadDonors()` oculta `#donors-wall` si hay 0 donantes (`app.js:1160`). Bien resuelto; nadie ve un muro vacío.

### Los huecos, en orden de daño

1. **El bloque de donación no prueba nada.** `site/index.html:66-100` («Support the radar») no enlaza metodología, confianza, cambios ni dataset; solo «Star on GitHub». Quien llega ahí desde un buscador dona (o no) sin ver ni una cifra: ni 628 servicios, ni 627/628 de cobertura, ni última verificación. La prueba está a 2 clics; la petición, a 0.
2. **«Last verified» usa la fecha máxima y exagera.** Home (`app.js:1185-1188`) y README dicen «last verified 2026-12-19», pero solo 73/628 son de ese día; 482 son del 12-17. Hoy es inocuo (todo fresh), pero el mecanismo seguirá diciendo la fecha más nueva aunque el grueso envejezca. Es el tipo de detalle que un donante técnico detecta y que convierte «verified» en sospechoso.
3. **La metodología promete cifras que no da.** `/about/` remite a «the coverage split in the methodology», pero `/methodology/` no contiene ningún número: ni cobertura primary/secondary, ni fecha del último run, ni distribución de `verified_at`. Dice que se cuenta «in the README and data/bot-status.json» — un JSON crudo no es una señal de confianza para un humano.
4. **`confidence.html` es huérfana.** Generada y con datos buenos (507/121/0), pero ningún enlace desde home, metodología, about o sponsor (grep en `site/` + `scripts/`). Además sin stylesheet ni navegación: si alguien llega, parece página abandonada, lo contrario de su propósito.
5. **El muro promete lo que no tiene.** Aunque el muro se oculta vacío, el formulario lo vende tres veces («Public name for the donors wall», «decimals identify you on the wall», claim). Con 0 donantes, el primer donante no recibe prueba social: la *aporta*, con nombre + importe + tx enlazada públicos. Y el texto defensivo «No live total or progress bar is shown here, so we won't claim a goal is partly funded» llama la atención sobre el cero y además contradice el código: cuando haya donantes, `app.js:1167` sí muestra «Total received: X USDT in N donation(s)».
6. **About y Sponsor piden con dirección pelada.** `/about/` y `/sponsor/` muestran la dirección sin presets, sin muro y sin enlace al bloque completo de la home: dos superficies de donación peores que la principal, y otra copia de la dirección que mantener sincronizada.
7. **«Checked daily» ≠ «verified».** La home dice «re-checked daily by a bot»; la tarjeta dice «Verified <fecha>». Son dos cosas distintas (hash de página vs lectura humana del límite) y la metodología lo explica bien, pero en la home se mezclan. Cuando las fechas humanas cumplan un mes, «verified» sin cadencia de re-verificación declarada pierde fuerza; hoy no hay SLA ni compromiso de frescura escrito en ninguna parte.

## Arreglos seguros (sin gastar, sin publicar nada nuevo, sin inventar)

| # | Arreglo | Impacto | Esfuerzo |
|---|---|---|---|
| 1 | Línea de prueba dentro del bloque Support, generada de los datos que ya existen: «628 services · bot checks 627/628 source pages daily · limits human-verified 2026-12-17…19» + enlaces a Methodology / Changes / dataset. Nada de cifras nuevas: son las del README/bot-status. | Alto | Bajo (texto en plantilla + 3 enlaces) |
| 2 | Corregir «last verified <máx>» por rango o «628 entries verified 2026-12-17–19» (y a futuro «X% verified in the last 30 days», que `staleness-report.md` ya calcula). Home y README. | Alto (protege la palabra «verified») | Bajo |
| 3 | Caja de estado en `/methodology/` generada en build desde `bot-status.json` + `services.json`: fecha del run, cobertura primary/secondary/sin check, traídas/fallidas, rango de `verified_at`. Cumple lo que `/about/` ya promete. | Alto | Medio (generador) |
| 4 | Enlazar `confidence.html` desde metodología y bloque Support, con el stylesheet del sitio y una frase de qué mide y qué no garantiza. | Medio | Bajo |
| 5 | Reescribir el texto del muro para el estado cero sin fingir: nombre opcional y anónimo por defecto en el copy; quitar la frase defensiva del «no live total» (o hacerla cierta también cuando haya total). Nunca donantes semilla ni totales inventados. | Medio | Bajo (copy) |
| 6 | `/about/` y `/sponsor/`: sustituir la dirección pelada por enlace a `/#support` (una sola superficie de donación que mantener) o replicar presets. | Medio-bajo | Bajo |
| 7 | Separar vocabulario en la home: «source pages checked daily by a bot; limits verified by a human on the date shown». Una frase, ya es verdad según metodología. | Medio | Bajo |
| 8 | Junto a la dirección: «same address published in the GitHub README» con enlace. La dirección ya está en el repo; decirlo convierte el repo en prueba anti-suplantación sin exponer nada nuevo. | Medio | Bajo |

Nota sobre el 120 flagged pending: publicarlo en la caja del punto 3 es la opción honesta y coherente con el README, enmarcado como ya hace la metodología («flagged ≠ limit changed; espera lectura humana»). Pero es una decisión de transparencia con coste comercial posible: va a la lista de abajo.

## Necesita sí de Alain

- **Enmarcar al primer donante** («be the first name on the wall» / founding donor): convierte el cero en escasez honesta, pero es tono y promesa pública; sin su sí, copy neutro del punto 5.
- **Publicar el pending (117/120) en la web** y no solo en README/JSON: transparencia total vs susto al donante.
- **Enlace a explorador (BscScan) de la dirección**: verificable por cualquiera, pero hoy muestra historial vacío; decisión suya.
- **Meta u objetivo con cifra** (p. ej. «X USDT/mes cubre mantenimiento») y **equivalencias** («5 USDT = re-verificar N servicios»): hoy no hay base de costes documentada; sin números reales suyos sería inventar, no se propone cifra.
- **Cualquier identidad de mantenedor** más allá de lo ya público (zorvanx/GitHub): no se sugiere exponer nada personal; si quiere una línea «maintained by …», la dicta él.
- **Compromiso de frescura** (p. ej. «toda entrada re-verificada cada 90 días»): solo si se va a cumplir; es una promesa operativa, no copy.

## Lo que no hacer

Donantes o totales semilla, barra de progreso sin total real, testimonios, «trusted by» sin nombres comprobables, ni bajar el aviso de red/irreversibilidad para «suavizar» el bloque: ese aviso, tal cual, es de las señales de confianza más creíbles de la página.
