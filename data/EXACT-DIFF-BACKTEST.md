# Diff exacto + re-backtest IA: estado (2026-12-19)

## Problema

Workers AI y Gemini fallaron la puerta dura del backtest de 166 avisos
(152 ruido / 11 reales / 3 inciertos): marcaron 7/11 y 6/11 cambios
reales como ruido. Causa raíz: el diff guardado era una ventana en
orden de página con tope de 2.000 caracteres. Lo que divergía primero
(reformateo JSON-LD, un banner insertado arriba) gastaba el
presupuesto y el cambio real de precio/límite quedaba truncado fuera
del diff. El diff guardado parecía ruido de verdad; la IA no podía
ver lo que no estaba. Lo mismo pasaba con los excerpts: primeros
4.000 caracteres de líneas de precio, ventana que se desplaza con
cualquier inserción al principio.

## Arreglo (reglas primero, sin IA conectada)

`scripts/check.py`:

- `exact_diff` / `flag_evidence`: diff sobre texto **canónico**
  (el mismo `canonical_for_compare` que decide si hay aviso), así el
  reformateo JSON-LD, contadores volátiles, reordenación de menús,
  años de copyright y whitespace no pueden inundar ni desplazar el
  diff. El veto precio/límite queda intacto: la canonicalización
  nunca quita un número con contexto de precio/límite
  («100 users included» sigue siendo límite, no contador).
- Líneas cambiadas literales (≤320 caracteres enteras; líneas
  gigantes, ventanas de tokens cambiados exactos con contexto
  mínimo; línea gigante insertada, ventanas alrededor de tokens
  precio/límite/dígito para que un precio al final se vea).
- **Precio/límite primero**, después dígitos, después el resto;
  orden de página dentro de cada nivel. Tope 2.000 caracteres.
- Toda omisión/abreviación marca `diff_truncated: true` +
  «… (more changes truncated)»: evidencia parcial nunca prueba
  ruido. `diff_format: "exact-canonical-v1"` identifica el formato.
- Excerpts anclados al cambio: líneas cambiadas primero
  (precio/límite primero) + contexto de precio sin cambios idéntico
  en ambos lados con el mismo presupuesto. Ya no hay ventana
  desplazada.
- Nota: el diff/excerpt canónico va en minúsculas; precio y límite
  aparecen literales (`$14/month`, `500 credits per month`).

`scripts/triage.py`: respeta `diff_truncated` explícito (un diff
exacto completo prueba ruido aunque llegue al tope; uno truncado no
prueba nada aunque sea corto). Entradas legacy sin esos campos —
incluida la cola actual de 5 inciertos — mantienen la heurística
anterior exactamente. Verificado: `triage.py --dry-run` sigue
dejando los 5 en cola, 0 descartados.

Verificación adversaria sobre los 545 snapshots con texto: inserción
de 60 banners arriba + precio/límite nuevo al final → el diff
contiene el precio literal en 545/545, siempre ≤2.000 caracteres.
Mutación solo-ruido (copyright + contador) → diff vacío 200/200.

## Re-backtest histórico: NO fue posible, con evidencia

Reconstruir diffs exactos de los 166 exige el texto viejo y el nuevo
de cada página. El viejo existe y está probado en 166/166
(`pricing_excerpt` del snapshot guardado == `old_excerpt` del aviso).
El nuevo **nunca se guardó en el aviso**: solo excerpt de 4.000
caracteres, diff truncado y `new_hash`. Un snapshot posterior solo
cuenta como texto nuevo exacto si
`sha256(texto.lower()) == new_hash` del aviso. Buscando en todas las
revisiones de `data/snapshots.json` desde `62a586b^`:

| etiqueta | viejo probado | nuevo probado por hash |
|---|---|---|
| ruido (152) | 152 | 24 |
| real (11) | 11 | 2 |
| incierto (3) | 3 | 0 |
| **total (166)** | **166** | **26** |

Reproducible con `python3 scripts/ai_backtest.py
--audit-reconstruction`. Re-correr la puerta sobre 26 avisos con
solo 2/11 reales no probaría nada; no se inventa un resultado.
Descargar las páginas hoy tampoco es fiel: han cambiado desde el
aviso y el extractor es v3.

## Harness listo para la próxima corrida real

`scripts/ai_backtest.py` (+ tests en CI, sin red):

- Solo acepta diffs exactos (`diff_format`); rechaza diffs legacy
  salvo `--allow-legacy-diff`, y esa corrida se marca NO válida
  para la puerta.
- Prompt con ejemplos (precio, créditos, «users included»,
  reordenación JSON-LD, contador, copyright, diff truncado →
  incierto), lotes de 10, temperatura 0, respuesta JSON validada:
  etiqueta ausente o inválida = fallo, nunca pase silencioso.
- Puerta dura idéntica: **0 reales como `probable-noise`** y todo
  real etiquetado; si no, exit 1. Inciertos se reportan aparte.
- Clave solo por variable de entorno `GEMINI_API_KEY`, nunca por
  argumento ni en logs. `--dry-run` muestra lotes/tamaños sin red.

Uso tras la próxima corrida diaria + triaje humano con etiquetas:

```bash
GEMINI_API_KEY=... python3 scripts/ai_backtest.py \
    --pending data/pending-flags.json --labels labels.json
# labels.json: {"service_id": "noise"|"real"|"uncertain", ...}
```

## Qué queda / decisión pendiente

- **Ninguna IA conectada al workflow diario.** Reglas primero se
  quedan; el triaje por reglas sigue siendo el único que descarta.
- Si el harness pasa la puerta con diffs exactos de una corrida
  real, conectar Gemini en GitHub Actions exigiría crear un secreto
  nuevo del repo (`GEMINI_API_KEY`): **decisión pendiente de Alain**,
  no se crea sin su sí. La clave del conector de Muse no se puede
  extraer ni reutilizar en Actions.
- La cola actual de 5 inciertos lleva diffs legacy truncados; se
  resolverán por revisión humana o re-aviso con diff exacto en la
  próxima corrida (el snapshot sigue retenido).
