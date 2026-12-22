# 09 — Prospectos de sponsor entre los 628 servicios listados

Fecha: 2026-12-22. Alcance: solo segmentación a partir de `data/services.json`
(628 servicios, 462 con free tier, 166 sin free tier) y del estado de la
pizarra de monetización (52 pageviews, 0 donaciones). Sin contactar a nadie,
sin código, sin gasto. Los ejemplos son nombres tal como figuran en el dataset;
que un servicio aparezca como ejemplo **no** significa que tenga programa de
patrocinio, presupuesto ni contacto conocido: el dataset no contiene tamaño de
empresa, financiación, contacto comercial ni programa de afiliados, así que
todo «quién pagaría» de abajo es hipótesis razonada por tipo de negocio, no un
dato verificado de esa empresa.

## La restricción que manda: hoy no se vende alcance

Con 52 pageviews no hay inventario publicitario que vender por impresiones o
clics: cualquier sponsor de hoy pagaría por otra cosa —apoyar el proyecto
(founding/goodwill), aparecer asociado a un directorio verificado antes de que
crezca, o probar barato un canal de nicho—. La oferta vigente en `/sponsor/`
(29 USDT / 30 días, BEP-20, placement etiquetado, sin efecto en ranking) encaja
con ese precio de «apuesta pequeña», pero tiene dos fricciones para empresas:

1. **Cobro solo en USDT BEP-20 y alta vía issue de GitHub.** Para un indie o un
   equipo pequeño puede ser aceptable; para una empresa con compras/finanzas
   (factura, orden de compra, proveedor aprobado) es un bloqueo casi seguro,
   independientemente del interés. Esto segmenta más que el sector: el pagador
   plausible es quien puede pagar 29 USDT sin pasar por un departamento.
2. **Sin métricas que enseñar.** Sin analítica de visitas/clics salientes por
   servicio no se puede prometer ni reportar resultado; el argumento honesto es
   «founding, precio de entrada, audiencia de nicho en construcción», no ROI.

Señales observables en el dataset para puntuar un prospecto sin inventar datos:
tiene `paid_from` (522/628; hay algo que vender tras el free tier), tiene free
tier real (462) frente a solo trial (61 con expiración tipo trial; 166 sin free
tier), `access_type` api/both (362) frente a app (266), y categoría. La
combinación más «vendible» en teoría: **free tier + plan de pago + audiencia que
compara antes de elegir** (383 servicios cumplen free + `paid_from`). La menos:
sin free tier y sin plan claro, o servicio cerrado (p. ej. PlayHT, Relay.app,
Tome figuran cerrados en el dataset: excluir siempre).

## Segmentos

### 1. Infraestructura dev con free tier como captación (PLG)

El clúster hosting + database + auth + email + cms + observability + ci +
storage + analytics + scraping + search-api + embeddings + workflow y afines
suma ~132 servicios, 125 con free tier. Ejemplos del dataset: Resend, Brevo,
Clerk, Kinde, Logto Cloud, Neon, Supabase, Turso, Convex, Appwrite Cloud,
PostHog, Sentry, Langfuse Cloud, Axiom, Honeycomb, Trigger.dev, Svix, Doppler,
GrowthBook, ConfigCat, Cal.com, UploadThing, Tigris, Tavily, Brave Search API,
Voyage AI, Mixedbread, Browserbase, ZenRows, Make, Pipedream, Activepieces.

- **Por qué pagaría:** su free tier ya es gasto de captación; el visitante de
  FreeQuota está literalmente comparando límites antes de meter una dependencia
  en su stack, que es el momento de mayor intención de todo el directorio. Un
  usuario que se queda vale suscripción recurrente, así que un coste de
  captación pequeño se justifica con muy pocas conversiones.
- **Quién dentro del segmento:** los gigantes del clúster (Cloudflare Workers/
  Pages/R2/D1, Vercel, Netlify, GitHub Actions, Firebase, MongoDB Atlas) no
  necesitan un directorio de 52 pageviews ni pueden pagar en USDT por un issue;
  el prospecto plausible es el proveedor mediano/indie del mismo clúster, donde
  una persona puede decir sí. El dataset no permite distinguir tamaño: habría
  que verificarlo caso a caso antes de cualquier contacto (fuera de este
  informe).
- **Riesgo:** es también el segmento donde la independencia más se nota: si un
  hosting patrocina y su ficha dice «sin tarjeta» mientras un rival dice
  «tarjeta requerida», la etiqueta de sponsor tiene que ser imposible de pasar
  por alto (ver etiquetado abajo).

### 2. APIs LLM e inferencia que compiten contra los grandes

`llm-api` es la categoría mayor (52) y la más dura: solo 24 con free tier y 28
sin él. Con free tier y upsell: Google AI Studio / Gemini API, OpenRouter,
Cohere, SambaNova Cloud, Perplexity API / Sonar, Alibaba Qwen / DashScope.
Sin free tier: Cerebras Inference, Mistral La Plateforme, Together AI,
Hugging Face Inference Providers, entre otros. Adyacentes: `embeddings` (7),
`search-api` (13), `ai-infra` (12, solo 4 con free tier: Baseten, io.net,
Daytona; sin free tier RunPod, Lambda, Vast.ai).

- **Por qué pagaría:** el lector compara precio/límites/modelos entre
  proveedores intercambiables; un retador gana si entra en la lista corta de
  quien hoy usa al líder. Es el segmento con comparación más directa del sitio
  (páginas de alternativas/comparativas ya existen para algunos).
- **Contra:** el buscador de «API gratis» convierte mal a pago (viene por el
  free tier, no por la marca), los líderes no necesitan esto, y varios
  retadores ya regalan créditos como captación, con lo que el sponsor compite
  contra su propio gasto en créditos. Hipótesis: interés real solo cuando haya
  tráfico medible en las páginas de la categoría.

### 3. Herramientas de código IA

`ai-coding`: 37 servicios, 30 con free tier. Ejemplos: Cursor, Windsurf,
Muse Free, JetBrains AI Assistant, Amazon Q Developer, Google Jules;
sin free tier: Tabnine, Augment Code, Sourcegraph Cody, Poolside.

- **Por qué pagaría:** suscripción de prosumer/desarrollador con alta
  disposición a pagar y guerra abierta por cambiar de editor/asistente; el
  lector de FreeQuota es exactamente su público.
- **Contra:** los nombres con presupuesto son los que menos necesitan un
  directorio pequeño, y la categoría cambia tan rápido que un sponsor puede
  quedar desactualizado dentro de su propio mes pagado. El hueco plausible es
  la herramienta pequeña que busca primeros usuarios pagantes, no el líder.

### 4. Apps creativas y de marketing para prosumer/SMB

Clúster grande y heterogéneo: `ai-video` (23), `image` (22),
`ai-image-editing` (25), `ai-audio` (19), `speech` (19), `ai-design` (26),
`ai-marketing` (24, solo 11 con free tier), `ai-writing` (18),
`ai-presentations` (11), `music-audio` (5). Ejemplos con free tier y upsell:
HeyGen, Synthesia, invideo AI, Fliki, VEED, Leonardo.Ai, Recraft, fal.ai,
Photoroom, Pixelcut, ElevenLabs, Deepgram, Cartesia, Gladia, Mubert, Suno,
Stable Audio, Kittl, Framer, Webflow, Buffer, Later, Metricool, Semrush,
Ahrefs, Rytr.

- **Por qué pagaría:** venden suscripciones a creadores y equipos pequeños,
  están acostumbrados a pagar por aparecer en directorios de herramientas IA
  (es el modelo de los directorios generalistas), y una demo visual se entiende
  en un slot patrocinado mejor que una API.
- **Contra:** parte de su público no es el desarrollador que hoy define
  FreeQuota; si el tráfico real resulta ser dev, este segmento convierte peor
  que el 1 y el 2. También es el segmento con más servicios «sin free tier»
  disfrazados de trial en marketing propio, donde el choque con la ficha
  honesta de FreeQuota es más probable.

### 5. Sin free tier / solo trial: el segmento delicado

166 servicios sin free tier; 61 con expiración tipo trial. Ejemplos: Jasper,
Copy.ai, Writesonic, Sudowrite (`ai-writing`), Lindy, Relevance AI, AutoGPT
(`ai-agents`), Intercom Fin, Zendesk AI, Chatbase (`ai-support`, solo 4/11 con
free tier), Surfer, Hootsuite, AdCreative.ai (`ai-marketing`), todo
`ai-legal` (5/5 sin free tier: Harvey, Spellbook, CoCounsel, DoNotPay),
Twilio (`sms`), Paddle (`payments`).

- **Por qué pagaría:** precisamente porque su ficha dice 🚫 sin free tier:
  querría contexto («trial de 14 días», «para equipos») junto a esa marca, o
  presencia en la categoría aunque no tenga plan gratis que enseñar.
- **Por qué es el más peligroso:** es donde el pago puede *parecer* que compra
  suavizar el 🚫. Si se acepta dinero de este segmento, la ficha, el estado
  «sin free tier», los límites y la verificación no pueden cambiar ni en tono;
  el slot patrocinado va separado de la ficha y etiquetado, y conviene que el
  propio slot repita el estado real (p. ej. «Sponsored — no free tier, 14-day
  trial») para que nadie lo lea como aval. Sin esa disciplina, este segmento
  destruye el activo que se vende a los demás: que el directorio dice la verdad
  aunque duela. Es una decisión de Alain, no un detalle de diseño.

### 6. Open source / self-hosted con nube de pago

38 fichas mencionan open source o self-hosted en su texto. Ejemplos: n8n,
CrewAI, Langflow, Flowise, Dify, GrowthBook, Flagsmith, Infisical, Penpot
Cloud, Baserow Cloud, Umami Cloud, Typesense Cloud, LiveKit Cloud, Aider.
(Ojo: no todo OSS es prospecto; p. ej. Continue tiene el hub alojado
discontinuado y Cline cerró registros nuevos según el dataset.)

- **Por qué pagaría:** cultura de patrocinio ya existente en su ecosistema
  (GitHub Sponsors, Open Collective), afinidad con un dataset MIT verificado
  por bot, y una nube alojada que monetizar sobre la versión gratuita.
- **Contra:** presupuestos de marketing pequeños o inexistentes; muchos
  «patrocinarían» con difusión, no con USDT. Valor probable: primeros logos
  founding que den credibilidad social a la página `/sponsor/`, más que ingreso.

### 7. Gigantes de consumo y educación: presencia sin pagador

`ai-app` (26: ChatGPT Free, Claude Free, Gemini app, Microsoft Copilot free,
Perplexity free, Grok free, Canva AI, CapCut, Character.AI, Poe) y
`ai-education` (29, 27 con free tier: Duolingo, Quizlet, Photomath,
Khanmigo, Wolfram|Alpha), más `ai-productivity` de consumo (Todoist, ClickUp,
Grammarly free vía `ai-app`).

- **Por qué no pagaría (hipótesis):** captación masiva ya resuelta, compras por
  departamento con factura y marca que proteger; 29 USDT en BEP-20 vía issue de
  GitHub no encaja en su proceso aunque el precio sea trivial para ellos.
- **Uso en el directorio:** son el tráfico y la comparación que da valor a los
  segmentos 1–4 («alternativas a X»), no el cliente del sponsor.

## Resumen comparativo (hipótesis, no ranking cerrado)

| Segmento | Tamaño en dataset | Motivo de pago | Fricción principal |
|---|---|---|---|
| 1. Infra dev PLG | ~132 (125 free) | Intención de stack, LTV recurrente | Gigantes no; pago USDT |
| 2. LLM API / inferencia | 52 (24 free) + adyacentes | Entrar en la lista corta | Buscador de gratis convierte mal |
| 3. Código IA | 37 (30 free) | Guerra por el editor, público exacto | Líderes no lo necesitan |
| 4. Creativo/marketing prosumer | ~190 entre 10 categorías | Costumbre de pagar directorios | Público puede no ser el real |
| 5. Sin free tier / trial | 166 (61 trial) | Contexto junto al 🚫 | Riesgo de parecer pay-to-hide |
| 6. OSS/self-hosted con nube | 38 menciones | Afinidad y cultura sponsor | Poco presupuesto |
| 7. Gigantes consumo/educación | 26 + 29 | — | Proceso de compra incompatible |

Ningún segmento paga hoy por alcance (52 pageviews). El orden realista de
primer pagador, si lo hay, es: indie/mediano del segmento 1 o 6 que apoya el
proyecto y puede pagar en USDT sin burocracia, antes que cualquier marca
grande de cualquier segmento. Eso es una hipótesis de trabajo para cuando Alain
autorice contacto; este informe no contacta ni prepara mensajes.

## Etiquetado ético: reglas mínimas antes de aceptar el primer USDT

La página `/sponsor/` ya promete tres cosas: placement siempre etiquetado como
sponsored, el pago nunca afecta ranking, y patrocinar no compra inclusión.
Para que eso sea creíble en la práctica, el slot concreto debería cumplir:

1. **Etiqueta antes del clic, en texto, no solo color:** «Sponsored» /
   «Patrocinado» visible junto al nombre/logo, en el idioma de la página,
   legible sin hover y para lector de pantalla. Nada de «Featured»,
   «Destacado» o «Recomendado» como eufemismo: esas palabras implican mérito.
2. **Separación física del ranking orgánico:** slot fijo y distinguible
   (borde/fondo propio) fuera de la lista ordenada; nunca intercalado en
   posición que parezca resultado, nunca «n.º 1» por pago, y excluido de
   comparativas «best/alternatives» como ganador. Si aparece en una página de
   alternativas, etiquetado igual y sin alterar el orden de los demás.
3. **La ficha no se toca:** límites, tarjeta, expiración, estado free/no-free,
   notas y fecha de verificación del sponsor siguen el mismo proceso y la
   misma fuente oficial que los demás; el sponsor no previsualiza ni edita su
   ficha, y una corrección suya entra por el mismo canal público que la de
   cualquiera. Si su free tier se recorta durante el mes pagado, la ficha lo
   dice igual y el slot no lo oculta (ver segmento 5).
4. **Enlace marcado como publicidad:** `rel="sponsored nofollow"` en el enlace
   del slot, para no vender posicionamiento SEO encubierto.
5. **Transparencia de la relación:** página pública con sponsor actual,
   periodo pagado y precio de la tarifa (ya es público: 29 USDT/30 días);
   archivo de sponsors pasados con fechas. Si algún día hay afiliación además
   de sponsor, etiquetarla aparte: afiliado ≠ patrocinado y ninguno de los dos
   se disfraza del otro.
6. **Límites de inventario:** máximo de slots simultáneos y, si puede ser, uno
   por categoría, para que ninguna categoría parezca comprada entera; sin
   exclusividad que impida listar o criticar a competidores.
7. **Salida limpia:** si el servicio cierra, cambia a algo engañoso o pide
   alterar su ficha, se retira el slot (con reembolso proporcional si Alain lo
   decide así) y queda constancia en el archivo de sponsors. El dinero no
   compra permanencia contra los hechos.
8. **Nada de datos del lector como parte del trato:** el sponsor recibe, como
   mucho, cifras agregadas de impresiones/clics de su slot; nunca datos
   personales ni segmentación encubierta.

## Qué falta para pasar de segmento a prospecto (sin hacerlo aquí)

- Analítica mínima (visitas y clics salientes por servicio/categoría) para
  saber qué segmento tiene audiencia real; hoy se segmenta por oferta, no por
  demanda observada.
- Verificación por empresa (tamaño, si vende a devs/prosumer, si puede pagar en
  cripto, contacto público) — el dataset no lo trae y no se debe inventar.
- Decisión de Alain sobre el segmento 5 (aceptar o no dinero de servicios sin
  free tier) y sobre si el cobro seguirá siendo solo USDT BEP-20, que es el
  filtro práctico más fuerte de todos.
- Autorización expresa de Alain antes de cualquier contacto, publicación o
  cambio en `/sponsor/`.

Impacto/esfuerzo de este frente: esfuerzo bajo (la oferta ya existe), impacto
hoy limitado por tráfico (52 pageviews) y por la fricción de cobro; el valor
del trabajo previo es tener segmentos y reglas de etiquetado cerrados antes de
que llegue el primer interesado, no después.
