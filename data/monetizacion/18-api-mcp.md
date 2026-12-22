# 18/50 — API / MCP / producto de datos como cuña de monetización

Fecha: 2026-12-22 · Revisor 18/50 · Solo informe, sin código, sin gasto, sin publicar nada.

## Veredicto en una línea

**Sí como cuña de distribución, no (todavía) como producto de pago directo.**
La API/MCP gratuita puede traer a los usuarios correctos (devs y agentes que
buscan tiers gratis *en el momento de decidir*), pero cobrar por los datos
choca con un hecho del repo: el dataset completo ya es público y MIT. Lo
vendible no es el dato, es **frescura + aviso de cambios + comodidad +
cuota**. Y con 52 pageviews y 0 donaciones (PIZARRA.md), construir
infraestructura de cobro antes de tener señal de demanda sería quemar el
esfuerzo en el orden equivocado: primero cuña gratis medible, después pago
solo si alguien pide más.

Impacto potencial: medio-alto (canal nuevo, no depende de SEO ni de ads).
Esfuerzo: bajo si es estático/precomputado; alto y peligroso si se hace como
API dinámica ingenua sobre el Worker actual. Riesgo principal: **abuso que
agota la cuota compartida de Cloudflare free y tumba donaciones/badges**.

## 1. La paradoja de partida: ya regalamos el producto

Estado verificado en el repo:

- `data/services.json`: 628 servicios (462 con free tier), 665 KB, MIT
  (LICENSE), enlazado desde el README como dataset.
- Ya servido en estático: `site/data/services.json`, `services.csv`,
  `changes.json`, `confidence.json`, `schema.md`, con
  `Cache-Control: public, max-age=3600` en `/data/*` (`site/_headers`).
- Ya hay exportador (`scripts/export_dataset.py`) que genera CSV, esquema,
  paquete HF/Kaggle y el mapa de badges del Worker.
- Ya hay un Worker en producción (`worker/`, `free-tier-radar-donations`)
  con `/api/pledge`, `/api/claim`, `/api/donors`, `/api/event`,
  `/api/stats`, `/badge/<id>.svg` y cron cada 5 min, sobre D1.

Consecuencia: **nadie pagará por "acceso a los datos"** — están a un `curl`
de distancia, con licencia que permite reutilizarlos comercialmente. Cerrar
el dataset ahora para venderlo destruiría la confianza y el posicionamiento
("verified, open, MIT") y cualquiera puede forkear la última versión MIT.
No tocar la licencia.

Lo que sí puede valer dinero, porque no está en el JSON:

1. **Aviso de cambios** (el bot ya detecta: 627/628 con chequeo, ~117-120
   flags pendientes según PIZARRA/README). "Avísame cuando el free tier que
   uso se recorte o empiece a pedir tarjeta" es un dolor real y recurrente;
   el JSON estático no avisa a nadie. Webhook/email/RSS por servicio o por
   categoría, con el diff verificado, es el candidato nº 1 a pago.
2. **Histórico de cambios** (`changes.json` hoy es pequeño): serie temporal
   de recortes/subidas por servicio. Valor para quien evalúa proveedores.
3. **Consulta normalizada y pequeña**: búsqueda/filtros que devuelven 10
   resultados con campos justos, en vez de descargar 665 KB y parsearlos.
   Para un agente LLM eso ahorra contexto y tokens: eso sí es comodidad
   vendible o, al menos, adoptable.
4. **Confianza/frescura por entrada** (`verified_at`, `confidence.json`):
   "verificado hace 3 días contra la página oficial" es el diferenciador
   frente a listas que rotan sin verificar.
5. **Cuota, SLA informal y soporte**: lo clásico de API de pago, solo si
   hay volumen que lo pida.

## 2. Por qué MCP encaja como cuña (y sus límites)

- El usuario natural de FreeQuota en 2026 ya no es solo un humano en Google:
  es un agente de código al que le piden "monta esto sin gastar" y que
  necesita saber qué API tiene free tier sin tarjeta. Un MCP con tools
  tipo `search_free_tiers(categoria, sin_tarjeta)`, `get_service(id)`,
  `recent_changes(dias)`, `compare(ids)` pone a FreeQuota *dentro* de ese
  flujo de decisión. Cada respuesta puede citar la web (atribución) y
  enlazar la ficha: distribución que el SEO no da.
- Pero la evidencia externa es fría sobre cobrar por MCP en sí: la mayoría
  de servidores MCP públicos son gratis y menos del 5 % cobra algo; el
  dinero fluye a quien usa MCP como canal de un producto existente, no al
  peaje por llamada (https://codepuke.com/articles/the-state-of-mcp-monetization-in-2026).
  El protocolo no trae pagos: hay que poner API key/OAuth y cobrar fuera
  (https://zeroraised.com/blog/how-to-monetize-an-mcp-server).
- Los directorios MCP (registry oficial, Smithery, PulseMCP, Glama, mcp.so)
  dan descubrimiento, no ingresos. Listar es gratis; vender exige canal
  propio o marketplace con comisión. Conclusión: MCP = **canal**, la
  monetización sigue siendo donación/sponsor/alerta de pago detrás.

## 3. Coste y abuso en Cloudflare free: el diseño manda

Límites free verificados (docs oficiales, dic 2026):

- Workers Free: **100.000 requests/día por cuenta** (reset 00:00 UTC),
  **10 ms de CPU por invocación**; al pasar el tope diario, error 1027
  hasta medianoche UTC (https://developers.cloudflare.com/workers/platform/pricing/).
- Los **assets estáticos de Pages son gratis e ilimitados** en requests y
  ancho de banda; las Pages Functions consumen la misma cuota Workers.
- D1 free: 5 M filas leídas/día, **100.000 filas escritas/día**, 5 GB
  (https://developers.cloudflare.com/d1/platform/pricing).
- KV free: 100.000 lecturas/día pero solo **1.000 escrituras/día**.

Trampas concretas para FreeQuota:

1. **Cuota compartida por cuenta.** La API/MCP competiría con donaciones,
   badges, analytics y el cron (288 ejecuciones/día solo de cron) por los
   mismos 100k. Un abuso o un pico viral de la API dejaría sin servicio
   los badges incrustados en repos ajenos y el flujo de donación el resto
   del día. Separar en otro Worker **no** separa la cuota: es por cuenta.
2. **10 ms de CPU.** Parsear/filtrar 665 KB de JSON por request en el
   Worker es justo el perfil que revienta ese límite (auth, SSR y payloads
   grandes típicamente 10-20 ms según la propia doc). La API dinámica
   ingenua fallará con error 1102 bajo carga, no "costará más": en free no
   hay factura sorpresa, hay corte. Eso protege el bolsillo pero mata la
   fiabilidad justo cuando hay éxito.
3. **Contadores y logs escriben.** Registrar cada llamada en D1 quema las
   100k escrituras/día (con índices, cada insert cuenta varias filas) y
   usar KV para rate-limit por IP/key quema las 1.000 escrituras/día en
   minutos. El rate-limiting "casero" con escritura por request es
   inviable en free; hay que apoyarse en caché y en límites gruesos.
4. **Abuso específico de agentes.** Un humano consulta 3 veces/semana; un
   agente en bucle de reintentos, 3 veces/segundo. Además el handshake MCP
   (initialize + list tools + call) multiplica requests por uso "lógico".
   Sin topes por key/IP y respuestas pequeñas, un solo cliente roto agota
   el día entero.
5. **Cache-busting y amplificación.** Query params aleatorios para saltar
   caché, pedir el dataset completo en cada llamada, enumeración de ids:
   todo eso convierte respuestas de 665 KB en arma contra la cuota. Como
   el dato ya es público, el scraping no es pérdida de IP; es pérdida de
   disponibilidad para los demás.
6. **Keys gratuitas = farming.** Si la key gratis da más cuota, habrá
   registro masivo con correos desechables. Sin verificación fuerte (que
   no queremos: fricción y datos personales), la key solo sirve para
   revocar y para medir, no como barrera real.

Diseño que sí cabe en free (orden de preferencia):

- **Fase 0 — 100 % estático (coste cero, abuso irrelevante).** Precomputar
  en el build shards pequeños: por categoría, por id, `changes` recientes,
  índice ligero de búsqueda (id, nombre, categoría, sin-tarjeta,
  verificado). Servir desde Pages con ETag/`max-age` largo y
  `stale-while-revalidate`. Una "API" de ficheros estáticos bien nombrados
  + OpenAPI estático + `llms.txt` cubre el 80 % del uso de agentes sin
  tocar la cuota Workers. El MCP local (stdio, paquete que lee los shards
  o el JSON) tampoco consume cuota nuestra: corre en la máquina del
  usuario.
- **Fase 1 — Worker fino solo si hay demanda.** MCP remoto / API de
  búsqueda sobre índice precomputado en memoria del isolate o en KV de
  solo lectura (lecturas sobran; escrituras casi nulas: se actualiza al
  publicar datos, no por request). Respuestas con tope duro: máx. 10-20
  resultados, campos en lista blanca, sin regex del usuario, sin
  `?full=1`. Caché agresiva por URL normalizada (ignorar params no
  permitidos). Presupuesto interno: la API no debería poder consumir más
  de, p. ej., el 50 % de la cuota diaria sin degradarse a "solo estático"
  (devolver 429 con enlace al shard estático, que sigue vivo).
- **Nunca** log por request en D1; métricas agregadas por día/endpoint con
  muestreo. Nunca contadores KV por llamada.
- **Degradación elegante:** si el Worker muere por cuota, la web, los
  shards y el dataset siguen en Pages. Solo se resiente lo dinámico
  (donaciones/badges comparten riesgo: valorar mover badges a estático
  precomputado por id, que ya casi son — el mapa va bundleado en el
  Worker; como SVG estáticos en Pages saldrían de la cuota).

## 4. Modelo de monetización propuesto (hipótesis, no pronóstico)

Sin inventar cifras de ingresos: hoy no hay base (52 pageviews, 0
donaciones) para proyectar nada. Lo que se puede diseñar es la escalera:

| Nivel | Qué incluye | Para qué |
|---|---|---|
| Abierto (sin key) | Dataset MIT, shards estáticos, MCP local, búsqueda con cuota baja por IP | Adopción, atribución, enlaces |
| Key gratis | Cuota mayor, `recent_changes`, watchlist de hasta N servicios por RSS/webhook | Medir demanda real, crear hábito |
| Pago (USDT manual al principio) | Alertas verificadas inmediatas, histórico completo, cuota alta, export fresco, soporte | Cobrar por frescura/aviso, no por datos |

- Cobro coherente con las reglas de Alain: USDT, sin KYC documento/selfie.
  A volumen bajo, aprovisionar keys a mano tras pago USDT es viable y
  evita Stripe/PayPal y sus bloqueos. Precio a testar, no a prometer:
  rango indie típico de APIs de datos pequeñas (p. ej. 5-9 USD/mes
  personal, 19 equipo) es solo referencia de mercado; el precio real lo
  decide la primera conversación con un usuario que pida alertas.
- Sponsor: una API/MCP usada por agentes es un activo que un sponsor de
  devtools entiende mejor que pageviews. "Powered by / verified by
  FreeQuota" en respuestas MCP es inventario patrocinable sin ads en la web.
- Donaciones: cada respuesta MCP/API puede llevar una línea de atribución
  con enlace a la ficha y a donar. No esperar mucho de ahí; es el mismo
  embudo que hoy da 0, pero con usuarios de mayor intención.

## 5. Puertas de decisión (antes de construir pago)

No construir nivel de pago hasta ver al menos una señal:

1. ≥ 20 keys gratuitas pedidas sin empujar, o ≥ 5 peticiones explícitas de
   alertas/cuota mayor (issues, correo, lo que sea medible).
2. Uso sostenido de shards/MCP: descargas del dataset o llamadas que
   crezcan semana a semana, no un pico de un día.
3. Un sponsor o usuario dispuesto a pagar por alertas aunque sea 5 USD:
   una sola transacción real vale más que cualquier proyección.

Si en ~60 días desde listar el MCP/shards no hay señal, la cuña se queda
como canal gratuito de distribución (que ya justifica la fase 0) y el
esfuerzo vuelve a tráfico/SEO/sponsor.

Métricas a mirar (agregadas, sin PII): descargas de `services.json`/shards,
llamadas por tool MCP, keys emitidas/activas, watchlists creadas, clics de
atribución a fichas, cuota Workers consumida por endpoint.

## 6. Impacto / esfuerzo / riesgos

- Impacto: **medio-alto** como canal (llega al agente que decide), **bajo**
  como ingreso directo a corto plazo. Es la cuña con mejor encaje con el
  producto: FreeQuota *es* un producto de datos; la web es solo una vista.
- Esfuerzo: fase 0 (shards + docs + MCP local) = bajo, reutiliza
  `export_dataset.py` y el build actual. Fase 1 (Worker MCP remoto con
  topes) = medio. Nivel de pago con alertas = medio-alto (bot ya detecta;
  falta verificar flags a tiempo: con ~117 pendientes, vender "alerta
  inmediata verificada" hoy sería prometer lo que el pipeline aún no
  cumple — primero bajar la cola o vender alerta *sin verificar* etiquetada
  como tal, con el diff).
- Riesgos: abuso/cuota compartida (mitigado con estático + topes),
  mantenimiento de otro surface público, expectativas de SLA que free no
  puede dar, y distracción del cuello de botella real: tráfico y
  verificación de datos.

## 7. Qué necesita sí de Alain

1. Publicar/listar el MCP y la "API estática" en directorios (registry
   oficial, Smithery, PulseMCP, Glama, mcp.so) y anunciarlo: es
   lanzamiento, no se hace sin su sí.
2. Crear cuentas en esos directorios/marketplaces si las piden (con su
   identidad/seudónimo zorvanx según corresponda), sin identidad falsa.
3. Aprobar el modelo de pago (USDT manual, precio de prueba) y cualquier
   texto público de precios antes de ofrecer nivel de pago.
4. Decidir si los badges pasan a SVG estáticos en Pages para sacarlos de
   la cuota Workers (cambio de comportamiento público).
5. Nada de dominio pago ni Workers Paid: todo el diseño anterior cabe en
   free; si un día la cuota se queda corta por uso legítimo, ese será el
   momento de decidir gastar, con datos.

## Fuentes

- Repo: `README.md`, `LICENSE`, `data/services.json`, `site/_headers`,
  `scripts/export_dataset.py`, `worker/wrangler.toml`, `worker/src/index.js`,
  `data/monetizacion/PIZARRA.md` (628 servicios, 52 pageviews, 0 donaciones).
- Cloudflare Workers pricing/límites (100k req/día, 10 ms CPU, estáticos
  gratis): https://developers.cloudflare.com/workers/platform/pricing/
- Cloudflare D1 pricing (5 M lecturas, 100k escrituras/día, 5 GB):
  https://developers.cloudflare.com/d1/platform/pricing
- Monetización MCP, modelos y necesidad de key/pago externo:
  https://zeroraised.com/blog/how-to-monetize-an-mcp-server
- Estado de monetización MCP 2026 (<5 % cobra; MCP como canal):
  https://codepuke.com/articles/the-state-of-mcp-monetization-in-2026
