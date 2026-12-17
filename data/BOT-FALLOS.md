# Auditoría del bot diario — puntos de fallo (2026-12-17)
10 frentes, informes en data/bot-audit-*.md. Veredicto: detecta cambios de página, pero el diff no dice qué cambió, 70/627 nunca se revisan y varios fallos pierden trabajo en silencio.

## P0/P1 principales
1. **Diff inútil**: excerpt = primeros 500 chars (nav); 0/15 flags reales muestran el cambio. Guardar texto completo o extracto centrado en precios/límites.
2. **70 sin baseline, 0/70 arreglables en GH Actions**: 28 bot-wall 403, 22 shells JS, 15 conexión cortada, 2×404 (perplexity-app, beatoven: arreglar URL), 2×429, 1 timeout. Sesgo: apps de consumo, lo más volátil. Allowlist fuera del umbral + alerta por delta.
3. **Cliff de umbral**: 70/627=11,2% fallo permanente vs 15% → 25 fallos transitorios = run rojo; 94 fallos/día pasan en verde.
4. **Trabajo perdido al fallar** (ARREGLADO): commit sin if:always descartaba snapshots/flags en CI. Ahora commit !cancelled + gate que re-falla.
5. **Escritura no atómica, orden perdedor** (ARREGLADO): tmp+os.replace, changes antes que snapshots, encoding utf-8, estado ausente = error duro salvo --baseline, umbral validado.
6. **Hash página entera**: nav/fechas/A-B/geo = falsos positivos (Gemini 114k chars; Supabase llms-full 1,39M, truncado a 4MB en silencio). Precios en JSON/script invisibles. Soft-error/geo/login 200 se aceptan y re-baselinean.
7. **Flags sin revisar**: snapshot avanza al flaggear (un disparo), trim 200 borra sin revisar, gen_pages publica flagged en /changes/+RSS. Cola pending fuera de publicación.
8. **Nadie se entera**: sin notificación/issue/heartbeat; muerte silenciosa (60 días sin actividad desactiva schedule). Dead-man externo + issue de alarma.
9. **Seguridad**: regex script sin cerrar = DoS cuadrático (62KB→4,7s; usar html.parser lineal); SSRF en source_url (validate acepta IPs privadas/localhost/userinfo), redirects a http/privado sin validar; excerpt reconstruye HTML (XSS latente si se renderiza); changes source_url javascript: clicable.
10. **Workflow**: timeout 30m < peor caso 35,7m y guardado solo al final; carrera con pushes humanos sin reintento; actions por tag sin pin SHA; git add demasiado ancho.
11. **Dry-run real**: cerebras/openrouter flaggeados el mismo día del baseline con excerpts idénticos (contenido dinámico); idempotente en estable; revert de commit bot resucita flags (rollback = revert + --baseline --only ids).

## Bien, no tocar
Fallo nunca re-baselinea; dedup new_hash; concurrency sin cancelación; validate antes; check nunca edita límites; cero dependencias; token contents:write sin workflows; coste Actions 0 (repo público, ~1,5-4 min/día).

## Orden de arreglo restante
1. Diff útil (texto completo/extracto de precios) + parser lineal html.parser
2. Arreglar 2×404 + allowlist 70 + alerta delta cobertura + issue/heartbeat
3. Cola pending de flags + no publicar sin revisar
4. Deadline global + guardado parcial; validación destino SSRF/redirects
5. Normalización (nav/fechas fuera, JSON-LD dentro), pin SHA, git add explícito
