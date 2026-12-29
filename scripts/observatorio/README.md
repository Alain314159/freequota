# Observatorio híbrido en sombra — FreeQuota bot/datos

Encargo aprobado por Alain 2026-12-29 vía ★ Reconocimiento · Coordinador.
Sombra 7–14 días, **sin autoridad**: no autopublica, no edita
`services.json`, no gasta, no toca `check.py`/`triage.py`/`ai_label.py`
ni producción (del frente FreeQuota). Todo lo suyo vive aquí:
`scripts/observatorio/` y sus datos en `scripts/observatorio/data-sombra/`.

## Embudo por capas (informe-guias-skills-2026-12-29 §11)

1. **Señal barata**: GET condicional ETag/Last-Modified (304 salta el
   parseo; nunca única señal), sitemap `lastmod` solo para priorizar la
   cola jamás para decidir «no cambió», RSS/changelog/GitHub releases
   donde exista (máxima señal, cobertura parcial).
2. **Extracción acotada**: intentar antes API/JSON interno y
   JSON-LD/microdata/JSON embebido; zona de precios fuera de
   nav/footer/banners; Playwright solo JS/bloqueados/cambiados con
   locale/viewport fijos y ambos toggles mensual/anual (aquí solo se
   marca `js_needed`: no hay Playwright en la VM y no se instala sin
   aprobación). 403/429/challenge = `blocked` y retroceder, no evadir.
3. **Normalización determinista** antes del diff: moneda/formato
   numérico, periodos, unidades (1k=1000), listas ordenadas por clave.
4. **Campos con esquema estable y cita literal obligatoria**:
   `free_plan_exists`, `paid_from`, `card_required`
   (true/false/**unknown** si no se dice), `trial_days`, `limits`
   (valor+unidad+periodo), planes con evidencia. La cita debe ser
   substring exacto de la fuente; sin cita no hay campo.
5. **Diff por campos primero; IA solo al final** sobre diff limpio de
   zona sin diff de campo, con cita literal verificada y **veto
   determinista**: Gemini nunca descarta solo un diff de precio/límite/
   free/tarjeta/trial ni lenguaje de cierre. En sombra no se llama a
   ningún modelo (sin clave/presupuesto en la VM): se prepara el prompt
   y se aplica el veto en código.
6. **Segunda captura de confirmación** para candidatos high/medium y
   memoria de hashes vistos para flip-flop A/B/geo.
7. **Evidencia completa siempre**: status, URL final, ETag/Last-Modified,
   hash HTML, zona recortada, campos con citas, diff de zona; también en
   suprimidos low/unchanged (resumen por servicio en el JSONL).
8. **Avisos de gente como propuesta**: `data-sombra/propuestas-entrada.json`
   se valida (servicio conocido, campo del esquema, URL oficial https,
   cita literal) y queda en `propuestas.json` como `proposed`/`rejected`.
   Nunca se aplica solo. Diseño futuro: formulario/issue con esos campos
   y revisión humana por riesgo; contacto opcional y no publicado.

## Mejor señal por servicio

`data-sombra/registro-senales.json`: señales ordenadas con motivo —
GitHub releases > RSS > changelog > JSON embebido > JSON-LD > zona de
precios > check_url secundario > página completa > propuestas de gente.

## Golden y medición

`golden.py`: 72 servicios estratificados (categoría × free, forzando
secundarios, capados 60k, fallos y pendientes del bot actual), etiquetas
de plata desde `services.json` con unknown donde el registro calla,
mutaciones sintéticas (precio arriba, cuota abajo, tarjeta añadida,
free eliminado, solo redacción). Métricas por campo
(precisión cuando responde / recall / cobertura / abstención) y cambios
perdidos en mutaciones. Umbral orientativo del informe: ~98% precisión
en precio/tarjeta en test para autopublicar; por debajo, humano.
La precisión real de la cola exige etiquetado de avisos: no se inventa.

## Uso

```bash
cd scripts/observatorio
python3 -m pytest tests/ -q        # o python3 tests/test_observatorio.py
python3 run_shadow.py --limit 10    # humo en vivo
python3 run_shadow.py --offline-snapshots --limit 50
python3 run_shadow.py --sitemap-sample 30 --feed-check 40
```

Salidas en `data-sombra/`: `resumen-<run>.json`,
`evidencia-<run>.jsonl`, `registro-senales.json`, `golden.json`,
`estado.json` (validadores + hashes vistos + última captura).
Skills aplicadas: competitor-monitor (diff de señales, no HTML crudo),
pricing-packaging-tracker (esquema estable tiers/límites/frontera free),
local-scrape (estático gratis primero; Trafilatura no es extractor de
campos de pricing), eval-harness-first (golden antes que autoridad),
structured-outputs (esquema cerrado + validación), seo-drift (hash como
cortocircuito). Librerías: stdlib only a propósito (igual en VM y en
GitHub Actions); lxml existe en la VM pero no se usa por portabilidad.
