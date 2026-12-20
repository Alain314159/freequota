# Puerta dura Gemini con diffs reales: PASA (2026-12-20)

Autorización de Alain (2026-12-19): probar Gemini con cosas reales y,
si pasa bien, dejar que descarte el ruido probado. Nunca editar datos
ni aplicar cambios reales sola; eso sigue con evidencia humana.

## Muestra

Dos corridas reales en modo sombra, etiquetadas a mano contra el diff
exacto y las páginas oficiales:

- 2026-12-19, `workflow_dispatch` 50544268985, commit `b860038`:
  24 avisos (Gemini: 8 probable-real, 6 uncertain, 10 probable-noise).
- 2026-12-20, corrida diaria programada 50624364325, commit `abdb9b8`:
  41 avisos (Gemini: 14 probable-real, 8 uncertain, 19 probable-noise).

Total 65 etiquetados; 57 diffs únicos (8 avisos del 19 seguían en cola
con el mismo hash el 20 y se re-etiquetaron). 4 avisos legacy sin diff
exacto (openart, pinecone, topaz-photo, magnific) nunca se enviaron a
Gemini: etiqueta local `uncertain`, fuera del juicio del modelo.

## Verdad manual y resultado

Verdad (65 etiquetados): 16 reales, 30 ruido, 19 inciertos.
Únicos (57): 14 reales, 29 ruido, 14 inciertos.

| verdad \ Gemini | probable-real | uncertain | probable-noise |
|---|---|---|---|
| real (16) | 16 | 0 | **0** |
| ruido (30) | 4 | 0 | 26 |
| incierto (19) | 2 | 14 | 3 |

**Puerta dura: 0/16 cambios reales etiquetados ruido. PASA.**

- Falsos positivos (ruido como real, dirección segura): tome y
  google-stitch el 19 (el 20 Gemini ya los marcó ruido: artículos de
  terceros y contadores de foro), brevo (menú de navegación) y notta
  (promo de preventa retirada) el 20.
- Inciertos como real: squarespace-ai ×2 (variante A/B: CTA de trial y
  «20% off», precios idénticos, diff truncado).
- **Inciertos como ruido: 3, todos con diff truncado** (interior-ai ×2,
  openrouter-free el 20). Gemini incumplió ahí su propia regla
  «truncado → uncertain». Un diff truncado no prueba ruido: la guarda
  va en código, no en el prompt (ver abajo).
- Reales detectados incluyen subidas de precio (brilliant), plan
  eliminado (recall Max), reestructuración de planes (apify, mubert,
  krea-ai), precios nuevos (opencode, runware, erase-bg), límite de
  trial nuevo (sitegpt), moneda/precio mostrado (planner-5d, ahrefs,
  mailchimp, grammarly-app) y fórmulas de precio por token
  (volcengine-ark-doubao ×2).
- Ruido confirmado contra página oficial cuando el diff era ambiguo:
  deepinfra (51% off idéntico en ambos modelos, rotación de lista),
  buffer (free tier intacto: 3 canales, 10 posts/canal), squarespace
  (trial de 14 días ya existente; precios por geo-variante).
  interiorai.com/pricing devolvió 403 a la lectura de texto; su diff
  truncado queda incierto y nunca descartable.

## Qué se habilita (y qué no)

`scripts/ai_label.py` pasa de sombra a descarte con guardas en código.
Descarta un aviso solo si se cumplen TODAS:

1. Gemini lo etiqueta `probable-noise`.
2. Diff exacto (`diff_format == exact-canonical-v1`).
3. `diff_truncated` es `False` (completo: prueba el ruido).
4. El diff es legible (sin caracteres de control/binario).

Todo lo demás (real, incierto, legacy, truncado, binario) se queda en
cola priorizado. Cada descarte se anota en `data/triage-log.json`
(`action: ai-dismissed-noise`, motivo, modelo, `new_hash`) y
`data/ai-labels.json` marca `discarded: true`. Sin clave, con error de
API o de parseo: no se descarta nada y el bot sigue igual (no bloquea).
Gemini nunca edita `services.json` ni aplica cambios reales.

Supresión anti-reaviso en `scripts/check.py`: si la página vuelve con
exactamente el `new_hash` ya descartado por Gemini, es el mismo texto
ya juzgado ruido: el snapshot avanza a ese texto y no se re-avisa. Si
la página cambió más (contadores, artículos nuevos), el hash difiere,
se avisa de nuevo con el diff completo y Gemini lo re-juzga. Así el
ruido estático no renace cada día y ningún texto no juzgado se
silencia.

Limitación honesta: páginas volátiles (contadores de tokens, blog,
recomendaciones) seguirán generando aviso diario y descarte diario;
`flagged_today` seguirá contándolos (43 el 2026-12-20, presupuesto de
avisos >20 ya alertado). La cola manual sí queda limpia de ruido.
