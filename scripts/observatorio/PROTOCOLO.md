# Protocolo de neutralidad — observatorio vs bot (orden de Alain 2026-12-29)

Congelado el 2026-12-29T20:51Z, antes del examen en vivo.
Hashes del código congelado: `data-sombra/codigo-congelado.sha256`.
Si se toca una regla tras ver resultados del examen, el examen
reinicia y lo anterior pasa a ser ajuste. Sin excepciones.

## Declaración de no-neutralidad ya ocurrida (no se disimula)

- El backtest 24–29 dic es **conjunto de ajuste**, no examen: las
  reglas (puerta de señal en zona, mismatch publicado, precio de
  plan, shutdown nuevo) se ajustaron viendo sus resultados día a
  día. Sus números son desarrollo, no veredicto.
- En el backtest el observatorio reconstruye desde el diff exacto
  que produjo el bot: ventaja de entrada declarada. A cambio no
  tiene HTML/JSON-LD/JSON embebido/ETag/RSS que sí tendrá en vivo:
  desventaja declarada. No es comparación pura de entradas.
- La corrida en vivo completa lanzada antes de este protocolo corre
  código anterior a la puerta de señal: es humo de infraestructura,
  no examen. El examen empieza con la primera corrida completa del
  código congelado.
- Etiquetas del backtest: manuales posteriores del triaje, no a
  ciegas. Sirven para ajuste; el examen etiqueta a ciegas.

## Examen (sombra en vivo, 7–14 días desde la primera corrida congelada)

1. Mismos días y mismos servicios para bot y observatorio. El
   observatorio decide solo con la página de ese día y estado
   anterior propio/publicado; nunca etiquetas ni futuro.
2. Métricas congeladas, por día y total:
   - avisos high/medium por 100 servicios comprobados;
   - precisión de cola sobre etiquetados a ciegas
     (reales / (reales+ruido); inciertos fuera del cociente y
     reportados aparte para los dos);
   - recall sobre reales etiquetados a ciegas que cualquiera de
     los dos avisó, y reales perdidos por cada uno;
   - ruido evitado: ruido etiquetado que el bot encoló y el
     observatorio no, y al revés;
   - inciertos de reconstrucción/fetch para los dos;
   - health: errores, blocked, JS-needed, stale;
   - segunda captura: confirmados / no confirmados / fallidos;
   - 304/ETag/Last-Modified desde el día 2;
   - mismatch publicado nuevo (cola de datos aparte, no mezcla
     con precisión de cambios).
3. Umbrales de decisión escritos ahora:
   - Autoridad para suprimir medium/low solo si en el examen:
     precisión high+medium ≥ 50% sobre etiquetados, cero reales
     high perdidos por supresión, y avisos/100 ≤ mitad del bot.
   - Autopublicar campo solo si precisión ≥ 98% en ese campo en
     golden test + examen; por debajo, humano. (Orientativo del
     informe; la decisión final es de Alain.)
   - Si el bot gana en recall o el observatorio no baja avisos,
     se reporta igual y no se propone autoridad.
4. Etiquetado a ciegas: muestra de avisos de ambos, mezclada y sin
   fuente, etiquetada real/ruido/incierto por agentes que no saben
   quién avisó; desacuerdos a un segundo etiquetador.
5. Inciertos cuentan inciertos para los dos.
6. Verificador independiente: `verifier.py` rehace el conteo desde
   evidencia cruda JSONL + triage-log + bot-status git, sin importar
   la lógica de clasificación, y compara contra el resumen.
7. Donde el bot gane y donde el observatorio pierda se reporta con
   los mismos números, en la misma tabla.

Enmienda infraestructura 2026-12-29T21:00Z, antes de empezar el
examen: la corrida de humo murió por timeout 900 s sin escribir
evidencia (sondas sitemap/feed secuenciales). Se paralelizan las
sondas y se añade progreso; clasificación, métricas y umbrales no
cambian. Hash nuevo de run_shadow.py registrado abajo; el resto de
hashes sigue como en codigo-congelado.sha256.
run_shadow.py 6ee2954c2433a1e21b7972fb217a6d1bdefda8eeb7a7b1fb687672970742e59b
Enmienda infraestructura 2: checkpoint de evidencia tras captura;
la corrida interrumpida por reinicio no cuenta como examen.
