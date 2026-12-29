# Observatorio principal, bot en sombra (Alain 2026-12-29)

- Cola principal de revision: `data/review-queue.json`, generada por
  `scripts/review_queue.py` desde la ultima corrida del observatorio
  (`scripts/observatorio/`, solo lectura para este frente):
  high/medium en `queue`, `published_mismatch` en `mismatch_queue`
  separada, `health` aparte. Evidencia completa por entrada.
- Sin autopublicacion: todo `pending-review`, `autopublish=false`.
  Humano/agente revisa la fuente oficial antes de tocar services.json.
- Veto intacto: precio/limite/tarjeta/cierre/free/trial (`veto=true`)
  nunca se auto-descarta ni auto-aplica.
- Bot viejo en sombra: check.py sin supresion ai-dismissed ni
  auto-advance; triage.py escribe `data/bot-shadow-triage.json`
  (would-dismiss) sin tocar pending/log; ai_label.py etiqueta sin
  descartar (`shadow_mode=true`, `would_discard`). Comparacion en
  `shadow_comparison` de la cola.
- El bot NO se borra: se quita solo cuando el examen en vivo cierre
  con el observatorio ganando o igualando sin perder reales
  (protocolo en scripts/observatorio/PROTOCOLO.md).

## Rollback (probado en scripts/test_review_queue.py)
1. Poner `"mode": "bot-main"` en `data/pipeline-mode.json`
   (o `FREEQUOTA_PIPELINE_MODE=bot-main` en el workflow).
2. Relanzar el workflow Daily free-tier check: check/triage/ai_label
   recuperan su autoridad anterior; review-queue sigue generandose
   como comparacion. Nada de services.json cambia en el rollback.
