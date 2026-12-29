# Integración: observatorio principal, bot sombra

Orden de Alain 2026-12-29 vía coordinador. Este frente no toca
producción fuera de `scripts/observatorio/`; el frente FreeQuota
integra cuando el examen lo sostenga. Sin autopublicación.

## Roles durante el examen

- **Observatorio principal**: su cola es la cola de cambio a triaje
  humano (`data-sombra/cola-principal.json`, high/medium).
- **Bot sombra**: `check.py/triage.py/ai_label.py` siguen corriendo
  como están, pero su cola solo sirve de comparación a ciegas; no
  manda sobre la del observatorio ni se borra todavía.
- Etiquetado a ciegas diario compara bot sombra vs observatorio
  principal con las mismas métricas y umbrales de `PROTOCOLO.md`.
- Clasificación congelada: integración es mapeo de salida
  (`contract.py`), no cambia reglas. Si una regla de clasificación
  cambia, se declara y el examen reinicia.

## Contrato de salida (schema_version 1)

Generado por `contract.py` desde la evidencia de cada corrida:

- `cola-principal.json`: high/medium ordenados high primero.
  Item: service_id, class, reason, baseline, field_diffs,
  published_diffs, evidence con citas literales por campo,
  zone_diff, best_signal, second_capture, ai_eligible/ai_called,
  fetch (status, final_url, etag, last_modified, not_modified,
  blocked, error), action=human_triage, autopublish=false.
- `cola-datos.json`: published_mismatch, backlog de datos
  incompletos/contradichos. No es cambio fechado ni entra en
  precisión de cola de cambios.
- `cola-health.json`: health/blocked/error/js_needed.
- low/unchanged: solo evidencia JSONL para auditoría y recall.
- Estado propio: `data-sombra/estado.json` (validadores, hashes
  vistos, última captura, firmas mismatch). El frente FreeQuota
  no debe editarlo; si integra, lo mueve entero o lo regenera con
  una corrida baseline declarada.

## Qué integra el frente FreeQuota (cuando toque)

1. Leer `cola-principal.json` como cola de triaje humano, en vez
   de `pending-flags.json`, manteniendo vista antes/después con
   citas, URL final, fecha y método.
2. Aplicar cambios a `services.json` solo tras triaje humano por
   riesgo: desaparece free, tarjeta pasa a exigirse, cuota cae,
   fuentes en conflicto, selector roto. Enlace flag→cambio en
   `changes.json`.
3. Mantener bot en sombra durante todo el examen para comparar;
   su snapshot deja de ser baseline del observatorio tras el día 1.
4. IA, si se conecta, solo sobre medium elegible con cita literal
   verificada y veto determinista; nunca descarta precio/límite.

## Criterios para quitar el bot

Todos, no uno suelto, y con sí de Alain tras informe del examen:

- Umbrales de `PROTOCOLO.md` cumplidos en examen en vivo:
  precisión high+medium ≥50% etiquetada a ciegas, cero reales
  high perdidos por supresión, avisos/100 ≤ mitad del bot.
- Recall a ciegas no peor que el bot en reales que cualquiera
  avisó; donde el bot gane, explicado y aceptado.
- Health estable: errores/blocked/js_needed con ruta de revisión,
  segunda captura y 304 funcionando varios días.
- Cola de datos mismatch con dueño y cadencia de limpieza, para
  que no se convierta en la nueva cola infinita.
- Rollback probado: reactivar workflow del bot y su snapshot sin
  perder estado del observatorio.

Si no se cumplen, el bot no se quita: se reporta con los mismos
números y Alain decide. Autopublicar campo sigue exigiendo ≥98%
de precisión en ese campo; hoy ninguno lo cumple.
