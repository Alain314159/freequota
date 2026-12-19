# Pizarra — Bot autónomo (que no se repita el triaje de 191)

Objetivo (Alain, 2026-12-19): el bot debe hacerlo bien siempre; nada de revisar 191 avisos a mano otra vez.
Contexto: triaje 93d340f = 179 ruido / 9 reales / 3 inciertos. Patrón dominante: reformateo JSON-LD que desplazaba excerpts truncados. Extractor migrado el 2026-12-18 infló flags.

Reglas duras:
- Nunca auto-aplicar cambios reales de datos sin evidencia; lo real queda en cola priorizado.
- Solo auto-descartar clases de ruido PROBADAS, con log auditable.
- Sin gastar, sin cuentas nuevas, sin desplegar Pages (padre).

Frentes disjuntos:
- A: scripts/check.py — normalización canónica JSON-LD, excerpts estables, contadores volátiles, reordenación/whitespace no flag; precio/límite sí flag.
- B: scripts/triage.py — auto-descartar ruido probado (clases del triaje), log auditable, prioridad cola real, auto-supersede.
- C: scripts/test_*.py — regresión: reformateo/reorden/whitespace/contadores = sin flag; precio/límite = flag. Solo tests.
- D: .github/workflows/weekly-check.yml + digest — presupuesto de flags >20/día alerta (issue deduplicado), digest semanal, workflow verde.

Integración (coordinador): tests, check dry-run, workflow_dispatch, commit+push, informe flags/día esperados con prueba.
- E: scripts/ai_triage.py + data/ai-triage-prompt.md + scripts/test_ai_triage.py — capa IA (Alain: "añade una IA pequeña, enséñale qué mirar"). Reglas primero; IA solo diffs restantes; nunca edita datos.
- Diff exacto (2026-12-19): stored diff/excerpt ya no son ventanas desplazadas; diff canónico precio/límite-primero con diff_truncated explícito. Re-backtest histórico imposible con fidelidad (26/166 reconstruibles, 2/11 reales; ver data/EXACT-DIFF-BACKTEST.md). Harness scripts/ai_backtest.py listo para la próxima corrida real; ninguna IA conectada, secreto Gemini = decisión pendiente de Alain.
