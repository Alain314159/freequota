# 17/50 — Badge: distribución, embed y backlinks (solo borrador)

Fecha: 2026-12-22 · Revisor 17/50 · Solo informe. No se escribió código,
no se contactó a nadie, no se gastó nada, sin Gemini. Las plantillas de
contacto ya viven en `38-outreach-templates.md`; esto es el diseño del
producto badge y de su distribución, no otro outreach.

## Veredicto en una línea

**El badge ya existe y es el activo de backlinks más barato que tiene
FreeQuota, pero hoy no está distribuible: la página `/badge/` es huérfana,
el mapa vivo está desactualizado y ninguna ficha ofrece el snippet.**
Arreglados esos tres puntos (trabajo bajo, sin gasto), cada badge
incrustado por un servicio es un enlace entrante voluntario a su ficha y
una superficie de confianza que ningún anuncio compra. El badge no se
vende ni se condiciona: monetiza indirectamente (tráfico referido →
ficha → sponsor/donación) y su valor se destruye si el verde se puede
comprar o si el dato que muestra está viejo.

Impacto potencial: medio-alto a largo plazo (compuesto: cada embed
persiste y trae referidos), bajo a corto (hoy 52 pageviews, 0 donaciones
según `PIZARRA.md`; nadie incrusta un badge de un directorio que no
conoce). Esfuerzo: bajo para dejarlo distribuible; el coste real es la
distribución (informe 38) y mantener el dato fresco. Riesgo principal:
distribuir con datos viejos o prometer «verified» sin fecha creíble.

## 1. Evidencia: estado actual verificado en el repo

| Pieza | Estado |
|---|---|
| Badge estático | `site/badge/free-tier-verified.svg` («free tier \| verified by FreeQuota», verde), servido desde `freequota.pages.dev` |
| Badge vivo por servicio | Worker `free-tier-radar-donations`: `GET /badge/<id>.svg` → «free tier \| verified AAAA-MM-DD» verde, «free tier \| none» rojo, id desconocido = 404 gris «unknown service» (`worker/src/lib.js`, `worker/src/index.js`). `Cache-Control: public, max-age=3600`, CORS abierto, SVG shields-style sin dependencias, con `role="img"` y `<title>` |
| Página de embed | `site/badge/index.html`: snippet Markdown/HTML del estático y Markdown del vivo (ejemplo `google-gemini-api`). Sin canonical, fuera del sitemap y **sin enlaces entrantes** desde el sitio (confirmado también en `11-seo-indexacion.md`) |
| Snippet en fichas | **Ninguno**: las 628 páginas `/services/<id>/` no mencionan el badge ni enlazan a `/badge/` (verificado por grep; coincide con informes 34 y 48) |
| Mapa del badge vivo | `worker/src/services-badge.js`, generado por `scripts/export_dataset.py`: **627 entradas, 465 con free tier, `verified_at` 2026-12-17 (571) y 2026-12-18 (56)** |
| Dato canónico | `data/services.json` / README: **628 servicios, 462 con free tier**, verificado 2026-12-19 |

Tres bloqueos antes de distribuir, en orden:

1. **El mapa vivo está viejo y contradice al dato canónico**: 627/465
   frente a 628/462. Al menos un servicio falta y el neto de «free»
   difiere en 3: hoy el badge puede decir verde de un servicio cuyo free
   tier ya se recortó, y todas las fechas dicen 17–18 dic. Distribuir así
   quema justo el activo que se vende («verificado y al día»). Antes de
   cualquier invitación hay que regenerar el mapa con el exportador
   existente y desplegar el Worker (necesita sí: es ejecutar código y
   publicar). Y hace falta cadencia: si el mapa solo se regenera a mano,
   el badge envejece en silencio; la fecha visible es la defensa (se ve
   vieja) y a la vez el problema (parece abandonado pasadas unas semanas).
2. **La página `/badge/` es inencontrable**: sin enlaces internos, sin
   canonical, fuera del sitemap, y con el conteo viejo («tracks 627
   services»). Quien reciba la invitación del informe 38 llega a una
   página que no enlaza a su ficha, no explica qué significa «verified»,
   no dice qué pasa si el free tier desaparece y no ofrece snippet HTML
   del badge vivo (solo Markdown).
3. **La URL viva es `free-tier-radar-donations.tienda-ul5r2q.workers.dev`**:
   un subdominio `workers.dev` con nombre de otro proyecto. Para un
   servicio que va a pegar eso en su README o su web es una señal de
   desconfianza y un riesgo de rotura si el Worker se renombra. Además
   cada fetch consume la cuota Workers free compartida con donaciones y
   analytics (100.000 req/día por cuenta; análisis en `18-api-mcp.md`):
   un badge incrustado en un README popular no debería poder tumbar el
   flujo de donación.

## 2. Diseño del producto: tres variantes, un solo significado

Regla de integridad, no negociable en el diseño: **el verde significa
«free tier comprobado contra la página oficial en la fecha mostrada» y
nada más**. No es recomendación, no es sponsor, no se vende, no se
acelera por pagar. Si un sponsor quiere visibilidad, eso es el slot de
sponsor (informes 08–10), visualmente distinto. Mezclarlos mata el badge.

| Variante | Texto | Para quién | Enlace destino |
|---|---|---|---|
| A. Vivo por servicio (principal) | `free tier \| verified 2026-12-19` | Los 462 servicios con free tier, en su web/README/docs | Su ficha `/services/<id>/` |
| B. Estático genérico | `free tier \| verified by FreeQuota` | Dataset reutilizado, artículos, «listed on FreeQuota» donde no hay id propio | `/` o `/data/` |
| C. Sin free tier | `free tier \| none` (rojo) | Nadie lo va a incrustar voluntariamente; existe como estado honesto del vivo si el tier desaparece, no como producto | Su ficha |

Decisiones de diseño a tomar antes de distribuir (borrador, decide Alain):

- **Host canónico único**: servir también el vivo desde
  `freequota.pages.dev/badge/<id>.svg` como SVG estáticos precomputados
  por id en el build (628 archivos pequeños) o vía ruta de Pages. Gana:
  URL con la marca, cero cuota Workers, caché de CDN. Pierde: la
  frescura pasa a depender de la cadencia de publicación del sitio, no
  del Worker. Con `max-age=3600` actual, la diferencia práctica es
  pequeña si el sitio se republica al regenerar datos. La URL
  `workers.dev` puede seguir viva como alias para no romper embeds.
- **Frescura visible sin castigo**: la fecha es el diferenciador frente a
  listas que rotan sin verificar, pero una fecha de hace 40 días espanta.
  Opciones: (a) fecha siempre (honesto, exige re-verificar a ritmo);
  (b) `verified Dec 2026` (mes: envejece más lento, menos preciso);
  (c) estado ámbar `re-check pending` cuando el bot marcó la página y
  aún no hay re-verificación humana — es información real que el
  pipeline ya tiene (~117–120 flags pendientes) y convierte el badge en
  presión sana para mantener la cola baja. Recomendación: (a) ahora,
  (c) cuando la cola de flags esté bajo control; nunca quitar la fecha.
- **Qué muestra si el tier se recorta**: rojo `none` es honesto pero el
  servicio quitará el badge ese día (y con él el backlink). Es el trato
  correcto: el badge vale porque puede ponerse rojo. Avisar antes por el
  canal que haya (issue/correo si existe relación) es cortesía, no
  obligación, y nunca se negocia el color.
- **Uso indebido del estático**: cualquiera puede copiar el SVG estático,
  incluido un servicio sin free tier o trial-only. No hay forma técnica
  barata de impedirlo; la defensa es que el estático enlaza a FreeQuota y
  el vivo (con id y fecha) es el «de verdad». La página `/badge/` debe
  decirlo: el estático es para reutilizadores del dataset; los servicios
  usan el vivo con su id. Términos de uso en 3 líneas en la propia
  página: solo si tu servicio figura con free tier, enlaza a tu ficha,
  retíralo si el tier desaparece (el vivo lo hará solo poniéndose rojo).

## 3. Embed: snippets listos para copiar (borrador)

La fricción manda: un clic para copiar, variantes Markdown y HTML, alt
descriptivo y neutro (nada de anchor optimizado: ver §5). Con host
canónico `freequota.pages.dev` supuesto; si se mantiene el Worker, cambia
solo el host del `src`.

Markdown (README/docs, el caso principal):

```markdown
[![Free tier verified by FreeQuota](https://freequota.pages.dev/badge/<id>.svg)](https://freequota.pages.dev/services/<id>/?utm_source=badge&utm_medium=embed&utm_campaign=<id>)
```

HTML (web del servicio, pricing page, footer de docs):

```html
<a href="https://freequota.pages.dev/services/<id>/?utm_source=badge&utm_medium=embed&utm_campaign=<id>">
  <img src="https://freequota.pages.dev/badge/<id>.svg" alt="Free tier verified by FreeQuota" width="190" height="20" loading="lazy">
</a>
```

Notas de mecánica:

- El `utm_campaign=<id>` va en el **enlace**, no en la imagen: permite
  atribuir clics por servicio sin tocar el SVG ni contar fetches. El
  snippet que se ofrece ya lo lleva puesto; si el servicio lo quita, el
  enlace sigue valiendo.
- En GitHub, las imágenes externas pasan por el proxy Camo, que respeta
  el `Cache-Control` del origen: con `max-age=3600` el badge de un README
  puede tardar hasta ~1 h en reflejar un cambio de estado, y el servidor
  ve al proxy, no a los lectores. Consecuencias: no prometer «se pone
  rojo al instante» (prometer «en horas») y **no usar fetches del badge
  como métrica de visitas** (mide proxies y cachés, no personas).
- `width`/`height` en el HTML evitan salto de layout en la web ajena;
  el ancho real varía con la fecha, así que o se fija un ancho por id al
  generar el snippet en la ficha, o se omite y se deja el tamaño natural
  del SVG. Mejor omitir que deformar.
- Ofrecer también el snippet en la propia ficha de cada servicio
  («¿Es tu servicio? Llévate el badge») con su id ya puesto: es el bucle
  que el informe 48 puntúa como prioridad 4 (CTA reclamar/corregir/badge
  en las 628 fichas) y el único canal de distribución que no depende de
  contactar a nadie: el servicio que llega a su ficha se auto-sirve.

## 4. Distribución: quién lo incrusta y por qué (sin contactar a nadie aquí)

El badge es una señal de confianza para quien **vende** un free tier, no
para quien lo consume. Por orden de probabilidad real de adopción:

1. **Devtools indie / startups pequeñas con free tier genuino** (la
   mayoría de los 462): compiten contra incumbentes y «verificado por un
   tercero con fecha» les ayuda en su pricing page y su README. Son
   también los prospectos de sponsor de mañana: el badge crea la relación
   antes que la venta.
2. **Proyectos open source que dependen de un servicio listado**: no
   incrustan «su» badge, pero sí enlazan la ficha al documentar «esto
   corre gratis con X». Para ellos el activo es la ficha enlazable y el
   dataset, no el badge; no forzar.
3. **Reutilizadores del dataset** (HF/Kaggle/GitHub Releases, informe 16):
   badge estático + cita en su ficha. Cada espejo que enlaza al sitio
   vivo es un backlink y una defensa contra copias caducadas.
4. **Listas awesome-* y directorios**: no badge; enlace editorial a la
   categoría/ficha si la lista acepta recursos. Sin PRs no pedidos con el
   badge dentro: el informe 38 ya lo marca como spam, y lo es.

Canales propios antes que outreach (todo borrador, nada publicado):

- Ficha de cada servicio con snippet personalizado (§3) + enlace interno
  a `/badge/` desde el pie y desde `/sponsor/` y `/data/`.
- Página `/badge/` reescrita: qué significa verified, ejemplo vivo con
  fecha, los dos snippets con botón copiar, términos en 3 líneas, «no
  estás listado / tu dato cambió» → issue. Canonical + sitemap (informe
  11) y conteos al día (628/462).
- README del repo: una línea «Running a service with a free tier? Get
  the badge» enlazando a `/badge/`, junto al ask de estrella/donación ya
  existente (informe 04). El propio repo puede lucir el badge de un
  servicio de ejemplo solo si no confunde; mejor no.
- Dataset y fichas HF/Kaggle: snippet del estático en la card (informe
  16, embudo de atribución paso 3).

El contacto directo (a quién, con qué texto, en qué orden) es el informe
38 y necesita sí expreso de Alain por tanda; aquí no se contacta a nadie.

## 5. Backlinks: mecánica honesta y límites

- **Qué se gana**: un enlace `<a>` con imagen dentro, alt «Free tier
  verified by FreeQuota», destino la ficha del servicio. Es un enlace
  editorial voluntario en un sitio temáticamente relevante (la web/README
  del propio servicio): exactamente el perfil que un directorio nuevo
  necesita para que sus fichas se descubran e indexen mejor (informe 11).
  El valor principal a corto plazo es referido humano + descubrimiento,
  no «autoridad» abstracta.
- **Qué no hacer** (política de spam de enlaces de Google): nada de
  exigir el enlace como condición de estar listado, nada de anchor text
  con keywords («best free LLM API»), nada de pagar ni intercambiar
  enlaces, nada de footer sitewide impuesto. Google lista como link spam
  los enlaces keyword-rich u ocultos en widgets distribuidos y los
  intercambios excesivos; un badge visible, descriptivo, voluntario y
  revocable por quien lo pone está en el lado correcto, y hay que dejar
  explícito que pueden añadir `rel="nofollow"` si quieren: pedir lo
  contrario convierte un activo de confianza en un esquema.
- **Expectativas**: la adopción será lenta y desigual (los grandes no lo
  pondrán; los pequeños sí, de uno en uno). Diez badges en sitios reales
  de devtools valen más que cien en directorios basura. No prometer
  cifras de tráfico ni de ranking: hoy no hay base (52 pageviews) para
  proyectar nada, igual que en el informe 18.
- **Supervivencia del enlace**: el embed persiste mientras el servicio
  quiera lucirlo; si el tier se recorta y el badge se pone rojo, lo
  quitarán. Esa mortalidad es el precio de la credibilidad y además
  genera la señal más valiosa: un servicio que corrige su dato o discute
  su ficha es un contribuidor/sponsor en potencia.

## 6. Medición (diseño, sin instrumentar nada todavía)

- Clics: UTM del enlace (§3) → sesiones referidas a fichas con
  `utm_source=badge`, por `utm_campaign=<id>`. Es la métrica reina.
- Adopción: lista manual/simple de embeds conocidos (quién, dónde,
  fecha) alimentada por referidos y por búsqueda periódica del host del
  badge; sin rastrear a nadie. Fetches del SVG solo como señal gruesa de
  «algo se está sirviendo», agregados por id y día, sin IP ni PII, y
  sabiendo que Camo/CDN los distorsionan.
- Salud del dato: edad media de `verified_at` de los badges incrustados
  y nº de badges en rojo/ámbar: si la fecha media envejece, la
  distribución se pausa hasta re-verificar. El badge distribuido crea una
  obligación de frescura que hoy, con ~117 flags pendientes, hay que
  tomarse en serio antes de escalar invitaciones.
- Criterio de continuidad a 60–90 días desde dejarlo distribuible: si
  hay ≥5 embeds reales o referidos medibles, seguir empujando vía
  informe 38; si hay cero pese a fichas con snippet y página decente, el
  problema es de demanda/confianza del directorio, no del badge, y el
  esfuerzo vuelve a tráfico/SEO/sponsor.

## 7. Impacto / esfuerzo / riesgos

- Impacto: **medio-alto** compuesto (backlinks + confianza + relación con
  futuros sponsors), **bajo** inmediato. Es de las pocas palancas que
  mejora a la vez SEO, credibilidad y embudo comercial sin gastar.
- Esfuerzo: **bajo** dejarlo distribuible (regenerar mapa, reescribir
  `/badge/`, snippet en fichas, enlaces internos, canonical/sitemap);
  **medio** el host canónico estático si se hace; el coste recurrente es
  frescura del dato, que ya existe sin badge.
- Riesgos: (1) distribuir con el mapa viejo → descrédito inmediato;
  (2) cuota Workers compartida si un embed se hace popular (mitigado con
  SVG estáticos en Pages); (3) lectura de «verified» como recomendación
  o aval comercial → texto claro en `/badge/` y en la ficha;
  (4) presión futura de un sponsor por verde garantizado → la regla de
  integridad de §2 se escribe ahora, antes de que exista la presión;
  (5) hotlink/abuso del endpoint: con estáticos en CDN deja de importar.

## 8. Qué necesita sí de Alain (nada de esto está hecho)

1. Regenerar el mapa de badges (`scripts/export_dataset.py`) y desplegar
   el Worker, o decidir el host canónico estático en Pages y generarlo
   en el build. Sin esto, no distribuir.
2. Reescribir/publicar la página `/badge/` (copy de §4, conteos 628/462,
   canonical, sitemap, términos de uso) y enlazarla desde pie, `/data/`
   y `/sponsor/`.
3. Añadir el CTA con snippet personalizado a las 628 fichas (con el
   informe 34/48) y la línea en el README del repo.
4. Decidir formato de fecha del badge (completa vs mes) y si existirá
   estado ámbar «re-check pending».
5. Cualquier invitación a servicios concretos: por tandas, con las
   plantillas del informe 38 y su sí previo. Sin PRs no pedidos, sin
   cuentas nuevas, sin gasto ni dominio de pago: todo cabe en el free
   actual.

## Fuentes

- Repo (verificado 2026-12-22): `site/badge/index.html`,
  `site/badge/free-tier-verified.svg`, `worker/src/lib.js` (`badgeSvg`,
  `serviceBadge`), `worker/src/index.js` (`/badge/<id>.svg`,
  `max-age=3600`), `worker/src/services-badge.js` (627 entradas, 465
  free, fechas 2026-12-17/18), `scripts/export_dataset.py`,
  `data/services.json` y `README.md` (628/462), `data/monetizacion/
  PIZARRA.md`, `11-seo-indexacion.md`, `16-dataset.md`, `18-api-mcp.md`,
  `38-outreach-templates.md`, `48-prioridades.md`.
- Google Search Central, políticas de spam (link spam: widgets,
  intercambios, enlaces exigidos):
  https://developers.google.com/search/docs/essentials/spam-policies
- Caché de imágenes en GitHub vía Camo y respeto de `Cache-Control`:
  https://html2img.com/articles/image-proxy-caching/
