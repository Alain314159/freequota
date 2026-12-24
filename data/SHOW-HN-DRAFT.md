# Show HN — borrador para que Alain lo reescriba (NO publicar tal cual)

Preparado el 2026-12-24. Esto NO es el texto del post. Es un esqueleto con
huecos, preguntas y números verificados para que Alain escriba el post él
mismo, con sus palabras.

## La regla que manda (Hacker News)

- HN prohíbe texto generado o editado por IA en posts y comentarios. El
  consejo oficial de los moderadores para Show HN (editado el 2026-03-28)
  dice, en resumen: escribe tu texto a mano, no uses un LLM para generar
  nada de él, ni siquiera para editarlo o pulirlo.
  Fuentes: https://news.ycombinator.com/newsguidelines.html y
  https://news.ycombinator.com/showhn.html
- Por eso: **no copies ninguna frase de este archivo**. Úsalo solo como
  lista de qué contar y en qué orden. Si una frase suena a ti, escríbela
  de otra forma, como la dirías tú. Lo mismo vale para las respuestas en
  los comentarios: las escribes tú, sin IA.
- Show HN es para algo que hiciste y que la gente puede probar ya. Una
  lista a secas no encaja bien en Show HN. Por eso el post debe poner
  delante la herramienta que se puede tocar: el **comparador** y los
  filtros, no "una lista de 628 servicios".
- Nada de lenguaje de marketing, nada de pedir votos, nada de que amigos
  comenten para empujar. Título simple: "Show HN: " + qué es, en plano.

## Cuándo publicar (consejo, no regla)

- No en fiestas: entre Navidad y Año Nuevo HN está flojo y tú no vas a
  estar pendiente de responder. Tampoco la primera semana de enero,
  cuando todo el mundo publica lo que guardó.
- Ventana sugerida: **martes 2027-01-12, miércoles 2027-01-13 o jueves
  2027-01-14**, por la mañana hora de la costa este de EE. UU.
  (aprox. 8:00–10:00 ET), que es cuando HN tiene más gente despierta.
  El lunes 2027-01-18 es feriado en EE. UU. (Martin Luther King Jr. Day):
  evítalo también.
- El día que publiques tienes que estar disponible varias horas para
  responder comentarios tú mismo. Si ese día no puedes, mueve el día.
- Antes de publicar, actualiza los números de abajo con los de ese día
  (README y data/bot-status.json). Los de aquí son del 2026-12-24 y
  habrán cambiado.

## Números honestos (2026-12-24, verificar de nuevo al publicar)

- 628 servicios en total: **462 con free tier** y **166 documentados sin
  free tier** (solo trial, solo créditos, o recortado). Los 166 se quedan
  a propósito, para que la ausencia quede registrada.
- 59 categorías (dato del 2026-12-23).
- Bot diario: 627/628 entradas con chequeo automático (610 primaria: el
  bot descarga y hashea la página oficial de precios; 17 secundaria: la
  página oficial bloquea al bot y se hashea otra página oficial, señal
  más débil). El 2026-12-24 descargó 608 páginas, 23 fallaron y 22
  quedaron marcadas pendientes de revisión humana.
- Comparador: 15 comparaciones lado a lado en
  https://freequota.pages.dev/compare/ — límites, si pide tarjeta,
  cuándo expira, modelos; sin declarar ganador.
  Ejemplo concreto para contar: Groq vs Cerebras. Groq: 100
  peticiones/día en los modelos principales de chat, sin tarjeta (antes
  1.000/día; recorte el 2026-12-14). Cerebras: no hay free tier
  permanente, es un crédito de prueba de 5 USD que pide método de pago
  verificado y expira a los 30 días.
- Dataset abierto MIT: https://github.com/Alain314159/freequota
  Web sin registro: https://freequota.pages.dev/
  Cambios con fuentes: https://freequota.pages.dev/changes/
- Honestidad que suma en HN (decidir si lo cuentas, con números del día):
  al 2026-12-23 había 52 pageviews totales y 0 donaciones. Es un
  proyecto nuevo y pequeño; decirlo tal cual funciona mejor que inflarlo.
- Limitación honesta, decirla tú antes de que te la señalen: el bot marca
  que una página cambió; verificar el número nuevo sigue siendo humano.
  Una marca no prueba que el límite cambió. Y cuando la página oficial
  no dice si pide tarjeta, la ficha dice "unknown", no se adivina.

## Opciones de título (patrones para reescribir, no copiar)

Elige la idea y escríbela con tus palabras. Sin mayúsculas de adorno,
sin signos de exclamación, sin "best" ni promesas.

1. Idea comparador primero:
   Show HN: FreeQuota – compare free tiers side by side (limits, card, expiry)
2. Idea problema primero:
   Show HN: I track free-tier cuts so they don't break my projects
3. Idea número honesto (actualizar el número el día de publicar):
   Show HN: FreeQuota – [___] free tiers checked daily against official pages
4. Idea recorte concreto (si ese recorte te tocó de verdad):
   Show HN: After [servicio] cut its free tier, I built a radar for the rest

## Esqueleto del texto (rellena los huecos con tus palabras)

Orden que piden los moderadores: historia de cómo llegaste a esto, qué
es exactamente, qué lo hace distinto. Corto. Primera persona. Frases
simples, como hablas tú.

Párrafo 1 — el problema, en tu vida real:
"Hi HN, I'm [tu nombre o cómo quieres presentarte]. I built this because
[el recorte o susto concreto que te pasó a ti: qué servicio, qué cambió,
qué se te rompió o casi]. [Una frase: qué buscaste y por qué lo que
había no te servía — listas viejas, sin decir si pide tarjeta, sin fecha
de expiración...]."

Párrafo 2 — qué es, con el comparador delante:
"FreeQuota is [tu frase simple]. The part I use most is the comparator:
[ejemplo tuyo, p. ej. Groq vs Cerebras y qué descubriste comparando].
There are [15] side-by-side comparisons and filters for [categoría / sin
tarjeta / que no expire — los que tú uses]. No winner is declared; the
rows are there so you can decide."

Párrafo 3 — cómo se mantiene, con la limitación honesta:
"There are [628] services: [462] with a free tier and [166] documented
as having none. Every entry links the official pricing page and records
the limit, whether a card is required, and when it expires. A bot
re-checks the official pages daily ([627/628] covered) and flags changes
for human re-verification. Honest limit: [tu frase — el bot marca, un
humano verifica; si la página no dice lo de la tarjeta, pongo unknown]."

Párrafo 4 — abierto y cierre con pregunta real:
"The dataset is open (MIT): [repo]. Try it here: [web]. [Si quieres:
número honesto de uso/donaciones de ese día.] I'd like feedback on
[lo que de verdad quieres saber: ¿qué servicio falta? ¿una vista de
'cambió esta semana'? ¿el comparador debería dejar elegir cualquier par?]."

Firma: [zorvanx o como firmes en HN]. Recuerda: el nombre de usuario de
HN no debe ser el nombre del proyecto.

## Antes de darle a publicar (checklist de Alain)

- [ ] Texto escrito por ti desde cero, sin copiar frases de este archivo
      y sin pasarlo por ninguna IA para pulirlo.
- [ ] Números actualizados a los de ese día (total, con/sin free tier,
      cobertura del bot, comparaciones).
- [ ] La web carga bien y el comparador funciona desde el enlace que
      pongas. Pruébalo tú en el teléfono.
- [ ] Día elegido fuera de fiestas (sugerido: 12–14 ene 2027, mañana ET)
      y tú disponible para responder durante horas.
- [ ] Nada de pedir votos ni avisar a amigos para que comenten.
- [ ] Respuestas en comentarios escritas por ti, en el momento.
