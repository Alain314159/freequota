# 16 — Distribución del dataset: Hugging Face / Kaggle / GitHub Releases

Fecha: 2026-12-22. Alcance: solo informe. No se subió nada, no se creó
ninguna cuenta, no se ejecutó código del repo ni se gastó nada.

## Veredicto

Vale la pena, pero como **canal de descubrimiento y atribución**, no como
producto de pago: el dataset ya es público y MIT en el repo, así que cobrar
por copias en HF/Kaggle no es viable ni coherente. El dinero, si llega,
llega por el embudo: descarga/cita → sitio vivo (fresco) → estrella en
GitHub / badge incrustado → página de sponsor/donación USDT.

Orden recomendado: **1) GitHub Release** (sin cuenta nueva, versión
canónica citable), **2) Hugging Face** (público dev/IA, el que más encaja),
**3) Kaggle** (público data-science, más trabajo de ficha). Cada paso
necesita el sí de Alain (lista al final).

Impacto estimado: medio-bajo a corto plazo (hoy: 52 pageviews, 0
donaciones según PIZARRA.md), medio a largo plazo si las fichas rankean en
buscadores internos de HF/Kaggle y en Google. Esfuerzo: bajo para GitHub,
bajo-medio HF, medio Kaggle; coste recurrente real = mantener los espejos
frescos (ver cadencia).

## Evidencia: estado del paquete `data/hf-kaggle/`

- Existe y está generado por `scripts/export_dataset.py`: `services.csv`
  (436 KB), `services.json` (662 KB), `README.md` con frontmatter HF
  (`license: mit`, tags, `size_categories: n<1K`), `LICENSE.md` y
  `kaggle-dataset-metadata.json` plantilla.
- **Está desactualizado y no se debe subir tal cual**: el paquete dice
  627 servicios / 465 con free tier / verificado 2026-12-18; el repo ya va
  en 628 / 462 / 2026-12-19 (README y `data/services.json`). También
  `site/data/schema.md` y `site/data/services.csv` quedaron en 627. Subir
  la copia vieja como estreno daña justo el activo que se vende:
  "verificado y al día". Antes de cualquier subida hay que regenerar con
  el exportador existente (necesita sí: es ejecutar código).
- Ficha HF: `task_categories: tabular-classification` es engañoso (no hay
  etiqueta objetivo; es un directorio consultable). Mejor dejar solo
  `text-retrieval` o ninguna tarea. Faltan: cita/BibTeX, aviso de
  caducidad ("foto del día X; el dato vivo está en el sitio"), enlace a
  sponsor/donación (hoy solo enlaza sitio y repo) y snippet de badge.
- Kaggle: la plantilla solo trae título, licencia, keywords y recursos.
  Sin subtítulo, descripción, descripciones por columna, portada,
  procedencia ni frecuencia de actualización, el *usability score* de
  Kaggle saldrá bajo y la ficha casi no se descubrirá. El título mide
  exactamente 50 caracteres (límite de Kaggle: 6–50), al borde.
  `id` sigue con el placeholder `YOUR_KAGGLE_USERNAME`.
- No hay tags ni releases en git, ni `CITATION.cff`: hoy no existe una
  versión citable del dataset, solo el HEAD mutable del repo.

## Licencia y atribución

- Hoy: MIT en el repo (`LICENSE`, copyright Alain314159) y MIT declarado
  en la ficha HF y en la plantilla Kaggle. `data/hf-kaggle/LICENSE.md` es
  un resumen de 3 líneas, no el texto MIT: MIT exige incluir el aviso de
  copyright y el texto de permiso en las copias, así que el paquete debe
  llevar el texto completo, no solo "attribution appreciated".
- Opciones, sin decidir por Alain:
  - **Seguir MIT en todo** (recomendado): máxima reutilización, cero
    fricción, coherente con el repo. La atribución exigible es solo el
    aviso de copyright; el enlace al sitio se pide, no se impone. Riesgo
    asumido: clones comerciales legales.
  - **CC-BY-4.0 para los datos**: licencia pensada para datos y atribución
    jurídicamente exigible, pero crea doble régimen (código MIT / datos
    CC-BY) y las copias ya publicadas bajo MIT siguen siendo MIT.
  - **CC0**: máxima difusión, cero atribución: mata el embudo. No.
  - **ODbL (share-alike)**: protege de clones cerrados pero espanta
    reutilización empresarial. No encaja con el objetivo tráfico.
- **Kaggle**: su lista de licencias de dataset es de licencias de datos
  (CC0, CC-BY, ODC-BY, "Other (specified in description)"…); MIT puede no
  ser aceptado como valor en el metadato. Al subir habría que elegir
  "Other" y especificar MIT en la descripción, o CC-BY-4.0 si Alain
  prefiere. Verificar en el momento de la subida; no asumir que la
  plantilla actual pasa tal cual.
- Los límites y marcas son de cada servicio (ya está en la ficha: bien).
  Mantener el descargo "confirmar en la página oficial" en las tres
  fichas: un dato caducado en un espejo no debe leerse como promesa.

## Comparativa de canales

| Canal | Público / descubrimiento | Trabajo inicial | Mantenimiento | Cuenta nueva |
|---|---|---|---|---|
| GitHub Release | Quien ya sigue el repo; notificable a watchers; citable por tag | Adjuntar CSV/JSON/schema/LICENSE + notas de versión | Un release por hito | No |
| Hugging Face | Devs/IA; buscador y filtros por tags/licencia; `load_dataset()` y visor de tabla | Subir paquete + pulir dataset card | Re-subir archivos (es un repo git) | Sí |
| Kaggle | Data science; buscador interno, votos, notebooks derivados | Ficha completa + portada + descripciones por columna (+ notebook de ejemplo sube el score) | Nueva versión por CLI/web | Sí |

Notas de mecánica (docs oficiales HF; guías Kaggle):
- HF acepta CSV/JSON tal cual y genera visor; Parquet es el formato
  recomendado pero no obligatorio para 628 filas. No hace falta convertir
  para estrenar; sí ayudaría un `services.jsonl` si se quiere carga
  tabular limpia. Cada subida es un commit: el historial versiona solo.
- Kaggle versiona con `kaggle datasets version`; el slug es inmutable tras
  crear, así que el nombre se decide una vez. Un notebook público de
  ejemplo ("filtrar APIs LLM sin tarjeta") es lo que más mueve votos y
  usabilidad, pero es trabajo extra y opcional.
- GitHub Release: tag tipo `dataset-2026.12.22`, assets
  `services.csv`, `services.json`, `schema.md`, `LICENSE` y checksums;
  notas con conteos (total/con free tier/sin), fecha de verificación y
  cambios materiales. Opcional después: `CITATION.cff` (GitHub muestra
  "Cite this repository") y DOI vía Zenodo (cuenta + sí aparte; el DOI
  ayuda a citas académicas, no a donaciones).

## Embudo de atribución (diseño propuesto)

Cada ficha (HF/Kaggle/release) abre con lo mismo, en este orden:
1. Qué es + conteos + fecha de verificación + "foto fija; dato vivo y
   buscador en https://freequota.pages.dev".
2. Cita lista para copiar (texto + BibTeX) con enlace al sitio.
3. "Si te ahorró una sorpresa de facturación": estrella en el repo,
   badge incrustable (`/badge/<id>.svg` ya existe) y enlace a
   sponsor/donación. Sin pedir dinero dentro de la ficha más allá de un
   enlace: HF/Kaggle no son pasarela y un tono comercial baja votos.
4. Enlaces con `?utm_source=huggingface|kaggle|github-release` hacia
   `/data/` y `/sponsor/` para poder medir qué canal trae visitas.
5. Cómo corregir un dato: issue en el repo (convierte usuarios del
   dataset en contribuidores y en señal de frescura).

Medición y criterio de continuidad: descargas/likes/votos por canal,
sesiones referidas a `/data/` y `/sponsor/`, estrellas nuevas. Revisar a
60–90 días: canal sin descargas ni referidos se deja de actualizar (se
queda la foto con su fecha, sin prometer frescura).

## Cadencia y riesgos

- El bot re-chequea a diario pero los cambios confirmados son irregulares
  (117 pending según PIZARRA). Prometer "actualizado a diario" en HF/Kaggle
  sería falso si la subida es manual. Cadencia honesta: espejos
  actualizados **semanalmente o ante cambio material**, con la fecha en la
  ficha. Automatizar con tokens en GitHub Actions es posible pero mete
  secretos de HF/Kaggle en el repo: decisión aparte, con sí expreso.
- Riesgo principal: espejos caducados que rankeen por encima del sitio y
  enseñen límites viejos con la marca FreeQuota. Se mitiga con fecha
  visible, enlace canónico al sitio en la primera línea y no publicar en
  un canal que no se vaya a mantener.
- Identidad: el trabajo público se firma zorvanx, pero el repo y el
  copyright dicen Alain314159. El nombre de usuario en HF/Kaggle y el
  autor en una eventual cita/DOI los decide Alain antes de crear nada;
  nada de cuentas con identidad inventada.
- Sin gasto en ningún canal: los tres son gratis para datasets públicos
  de este tamaño. No hace falta dominio de pago para esto.

## Necesita sí de Alain (nada de esto está hecho)

1. Regenerar el paquete (`scripts/export_dataset.py`) y ajustar la ficha:
   quitar `tabular-classification`, añadir cita, aviso de caducidad,
   enlaces sponsor/badge con UTM y texto MIT completo.
2. **GitHub Release**: publicar el primer release del dataset (y decidir
   si se añade `CITATION.cff` y con qué autor).
3. **Hugging Face**: crear/usar cuenta, elegir username (¿zorvanx?) y
   nombre del dataset, generar token y subir el paquete.
4. **Kaggle**: crear/usar cuenta, elegir username y slug definitivo,
   decidir licencia en su formulario (MIT vía "Other" vs CC-BY-4.0),
   generar API token y subir; opcional portada y notebook de ejemplo.
5. Automatización futura de espejos (tokens en Actions) y DOI Zenodo:
   solo si el canal demuestra tracción.

Fuentes: paquete y repo locales (verificado 2026-12-22);
https://huggingface.co/docs/hub/main/datasets-adding.md ;
https://huggingface.co/docs/datasets/main/upload_dataset ;
https://www.kaggle.com/discussions/general/516662
