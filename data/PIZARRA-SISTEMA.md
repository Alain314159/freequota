
## Frente 1 — Data accuracy audit
- Estado: HECHO (2026-12-18) — muestra estratificada 80/627; 9/80 con ≥1 campo confirmado erróneo (estimación ponderada 9,2%), 31/80 con error/incompleto/ausente publicado; 30 entradas corregidas en services.json, validate 0 errores; ver data/AUDIT-DATA-ACCURACY.md; sin deploy
- Alcance: muestra estratificada aleatoria ~80 de 627 en data/services.json; verificar free_tier, has_free_tier, card_required, expires, paid_from, free_models, benchmark, regions vs source_url oficial.
- Entrega: data/AUDIT-DATA-ACCURACY.md; corregir solo errores inequívocos en services.json; sin deploy.

## Frente 4 — Schema/validation audit
- Estado: HECHO (2026-12-18) — validate 0 errores/30 warnings, 14 tests OK; ver data/AUDIT-SCHEMA.md
- Alcance: data/services.json (627) consistencia de campos, enums, semántica null, duplicados/casi-duplicados, servicios muertos, verified_at; reforzar scripts/validate.py (errores vs warnings).
- Entrega: data/AUDIT-SCHEMA.md con conteos; fixes de datos solo seguros con evidencia; commit+push; sin deploy.

## Frente 6 — System improvements
- Estado: HECHO (2026-12-18) — 13 tests OK, validate OK; ver data/IMPROVEMENTS.md
- Alcance: confianza por entrada (build, no a mano), tiers de staleness,
  cola de re-verificación, relevancia de diffs compartida, digest semanal.
- Archivos: scripts/system_improvements.py, scripts/test_system_improvements.py,
  data/IMPROVEMENTS.md, generados site/data/confidence.json,
  site/confidence.html, data/staleness-report.md, data/reverify-queue.json,
  data/alert-digest.md, un paso en .github/workflows/weekly-check.yml.
  No toca site/app.js, index.html, styles.css, gen_pages.py ni services.json.
