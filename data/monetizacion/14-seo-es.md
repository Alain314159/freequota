# 14 — SEO en español (/es/): huecos de monetización

Fecha: 2026-12-22. Revisor 14/50. Solo lectura del repo
`~/workspace/free-tier-directory` (`site/es/`, `scripts/gen_pages.py`,
`data/services.json`, sitemap) y de los informes 11 y 12 de esta carpeta.
Sin tocar código, sin gastar, sin publicar, sin contactar a nadie.
Contexto de la pizarra: 628 servicios / 462 con nivel gratuito,
52 pageviews totales, 0 donaciones. No hay datos de Search Console ni
de tráfico por idioma en el repo: todo lo de demanda en español es
hipótesis a medir, no hecho.

## Veredicto en una línea

**/es/ existe como escaparate, no como canal de ingresos**: 7 páginas
correctas en lo técnico (lang, canonical, hreflang, sitemap) pero
desconectadas del resto del sitio, con el contenido decisivo en inglés
y **sin ningún CTA de donación en español** — aunque hubiera tráfico
hispano mañana, hoy no tendría dónde convertir sin pasar al inglés.

## Evidencia (medido en el repo, 2026-12-22)

| Pieza | Estado medido |
|---|---|
| Páginas ES | 7 de 683 URLs del sitemap (1 %): landing + 6 hubs `/es/best/` |
| Sin versión ES | 628 fichas de servicio, 20 alternatives, 15 compare, sponsor, about, methodology, changes, badge, RSS |
| Cobertura de hubs ES | Enlazan 222 servicios únicos (149 gratuitos) de 462 gratuitos: el 68 % del catálogo gratuito no aparece en ninguna página ES |
| Enlaces internos a /es/ | Landing: 7 entrantes, todos desde sí misma y sus 6 hubs. Cada hub ES: 2 (landing ES + conmutador de su par EN). **Cero enlaces visibles desde la home EN** (solo hreflang en el `<head>`), cero desde las 628 fichas |
| Idioma del cuerpo | Traducción parcial declarada en página: títulos/intro en español, filas de servicio (límites) en inglés. En el hub LLM, los marcadores EN superan a los ES en el texto visible |
| Léxico de búsqueda | «gratis» aparece **0 veces** en las 7 páginas; «sin tarjeta» 0; «mejor/mejores» 0. Todo es «gratuito/a/os/as» |
| Meta | Titles y descriptions únicos y en español; descriptions de 74–148 caracteres (margen sin usar); title de la landing 68 caracteres; sin `og:locale`, sin `og:image`, sin JSON-LD |
| Monetización en página ES | Donación: 0 menciones. USDT: 0. Ads: 0. Newsletter: 0. Único camino: «Patrocinar» en el footer → `/sponsor/` **en inglés** (oferta fundadora 29 USDT/30 días, CTA = abrir issue en GitHub) |
| Sitemap | Las 7 URLs ES están, con `lastmod` 2026-12-19 idéntico para todas |
| Slugs | Ingleses y compartidos con EN (`free-ai-image-generators`), decisión deliberada del generador para emparejar hreflang |

Lo correcto, no tocar: `lang="es"`, canonical autorreferente, hreflang
en/es/x-default recíproco en home y hubs, nota honesta de traducción
parcial, y que los slugs compartidos evitan pares rotos. El problema
no es técnico de indexación (eso es el informe 11); es de cobertura,
relevancia y conversión.

## Los huecos, en orden de la cadena de ingresos

### 1. Descubrimiento: casi no hay superficie indexable en español (P0)

- Las consultas de cola larga que monetizan en este nicho son de tipo
  «X gratis», «alternativas a X», «X vs Y» y por categoría. En español
  solo existen las 6 categorías hub; las 628 fichas, 20 alternatives y
  15 compare —la superficie que captura intención concreta— son solo EN.
- Categorías con masa en el dataset y sin hub en ningún idioma, y por
  tanto tampoco en ES: voz/TTS (speech 19, 16 gratuitos), hosting
  (15/14), bases de datos (14/13), agentes (21/14), educación/estudio
  (29/27), diseño (26/19), presentaciones (11/6), APIs de búsqueda
  (13/11). Son candidatas a hub ES-nativo solo si antes se resuelve el
  valor editorial del hub (informe 12); crearlas como traducción de una
  plantilla débil multiplica el problema en dos idiomas.
- El clúster ES está huérfano: sin enlace visible desde la home ni
  desde las fichas, su única entrada es el sitemap y el hreflang.
  Google puede indexarlo, pero sin enlaces internos temáticos compite
  con autoridad prestada de nadie (detalle de grafo en informe 12).

### 2. Relevancia: la página promete español y entrega los límites en inglés (P0)

- El dato que decide el clic y la confianza —límites concretos del
  nivel gratuito— va en inglés truncado a 140 caracteres, con
  «(ficha en inglés)» en cada fila. Para una consulta en español es
  una página traducida a medias: riesgo de rebote y de que Google la
  trate como menos relevante que una página ES completa de un
  competidor, aunque la nota de honestidad sea correcta y deba quedarse
  mientras dure la parcialidad.
- Léxico: cero «gratis», cero «sin tarjeta», cero «mejores». Es
  plausible —no medido— que parte de la demanda hispana teclee
  «gratis» y «sin tarjeta» antes que «gratuito»; el dataset además
  sostiene la segunda promesa en parte (`card_required` consta en
  332/628). «Sin registro» **no** se puede prometer: no hay campo de
  registro en el dataset; afirmarlo sin verificar sería inventar.
- Los slugs en inglés no son el problema principal (Google no exige
  slug traducido y cambiarlos ahora rompería pares hreflang); el
  hueco es que tampoco hay H2/intro en español que recojan las
  variantes de consulta («gratis», «sin tarjeta», «para qué sirve
  cada uno») dentro de la página.

### 3. Confianza: las páginas que venden la verificación no existen en ES (P1)

- Methodology, about y changes son solo EN. El visitante hispano que
  duda de un límite tiene que fiarse sin poder leer cómo se verifica
  ni qué cambió: justo el activo diferencial del sitio queda fuera
  de su idioma.
- No hay fecha de verificación visible en los hubs ES ni «actualizado»
  en el texto; el `lastmod` del sitemap es idéntico para las 7.
- `regions` consta solo en 114/628 servicios: cualquier promesa de
  disponibilidad por país hispano sería hoy insostenible en masa.
  Dato a completar antes de usarlo como argumento ES, no antes.

### 4. Conversión: el tráfico ES no tiene dónde dejar dinero (P0)

- **Donación**: 0 menciones en las 7 páginas. La donación USDT vive
  en la home EN y en `/about/` EN. Un lector hispano convencido no
  encuentra el CTA en su idioma ni en su página.
- **Sponsor**: el footer ES dice «Patrocinar» y aterriza en una
  página EN con CTA de issue en GitHub. Para un patrocinador
  hispanohablante es fricción doble (idioma + GitHub); la oferta
  (29 USDT/30 días, etiquetado, sin afectar ranking) no se puede leer
  en español en ningún sitio.
- **Ads**: no hay slots en ninguna página; si Adsterra u otra red
  entra (informes 05–07), el inventario ES hoy sería 7 páginas sin
  tráfico medido. El valor publicitario del tráfico ES frente al EN
  es desconocido sin datos: no asumir ni que vale menos ni que vale
  igual; medir RPM por idioma cuando exista.
- **Retención**: RSS solo EN (`/feed.xml` enlazado desde páginas ES
  con título EN), sin newsletter ni «seguir cambios» en español.
  El visitante ES que no convierte en la primera visita se pierde:
  no hay mecanismo de vuelta en su idioma.
- **Compartir**: sin `og:locale` ni `og:image` (informe 11/42); al
  compartir un hub ES la tarjeta sale sin imagen y sin locale,
  bajando el CTR de la difusión gratuita en comunidades hispanas.

### 5. Medición: no se sabe si hay demanda ES ni cuánto vale (P0)

- 52 pageviews totales y sin Search Console en el repo (informe 11):
  no hay impresiones, consultas ni CTR por idioma. Invertir en
  traducir 628 fichas sin esa señal sería gastar esfuerzo a ciegas;
  no hacer nada tampoco, porque sin superficie ES nunca habrá señal.
- El buscador de la home ya entiende tareas en ES/EN (`app.js`), pero
  la home es EN y no enlaza visiblemente a /es/: ni siquiera se mide
  cuánta gente buscaría en español si se le ofreciera.

## Opciones de traducción (pros/contras, decide Alain)

1. **Capa resumen ES desde campos estructurados** (sin traducir texto
   libre): etiquetas y valores de `card_required`, `expires`,
   `commercial_use_free`, `watermark_free`, `quality_tier`,
   `verified_at` en español por plantilla; el texto de límites se
   queda en inglés etiquetado como cita verificada.
   Pros: barato, cero riesgo de alterar cifras/unidades, escala a las
   628 fichas. Contras: la fila sigue siendo bilingüe; relevancia ES
   parcial.
2. **Traducción completa revisada** de `free_tier`/`tagline` (628
   textos cortos) con control de que números, unidades y condiciones
   no cambian. Pros: página ES de verdad, máxima relevancia y
   confianza. Contras: esfuerzo alto y riesgo de error de traducción
   en el dato que es el producto; exige revisión, no volcado automático
   sin control.
3. **Solo hubs ES enriquecidos** (seguir sin fichas ES): intro/H2 en
   español con variantes de consulta, tabla de decisión con los
   campos estructurados, destacados «para quién» desde `best_for`
   (consta en 113), CTA de donación/sponsor en español.
   Pros: concentra esfuerzo donde hay intención de categoría.
   Contras: la cola larga «X gratis/alternativas» sigue sin capturar.

No se propone traducción automática masiva sin revisión: en un sitio
cuyo valor es «límites verificados», una cifra mal traducida destruye
más confianza de la que gana el SEO.

## Orden recomendado (impacto/esfuerzo)

1. **CTA en español en las 7 páginas** (impacto alto, esfuerzo bajo):
   bloque breve de apoyo/donación USDT y enlace a sponsor con la
   oferta resumida en español, sin salir de /es/ para entenderla.
   Sin esto, cualquier tráfico ES futuro se fuga.
2. **Enlazar el clúster** (alto, bajo): enlace visible «Español» en la
   home EN, hubs ES enlazados entre sí y desde su par EN más allá del
   conmutador, y desde cada ficha EN a su hub ES si pertenece a uno.
3. **Search Console + medición por idioma** (alto, bajo; informe 11):
   consultas e impresiones de /es/, clics salientes y clics en CTA
   por página. Es la evidencia que decide entre las opciones 1–3.
4. **Enriquecer los 6 hubs ES** (alto, medio): variantes «gratis /
   sin tarjeta» donde el dato lo sostenga, H2 por sub-intención,
   tabla de decisión, fecha de verificación visible, `og:locale`.
5. **Páginas ES de confianza y sponsor** (medio, bajo): methodology,
   about y sponsor en español (son 3 textos cortos y estables).
6. **Expansión ES solo con señal** (medio, medio-alto): si GSC muestra
   impresiones ES en hubs, extender a alternatives/compare ES de los
   sujetos con demanda y a hubs nuevos con masa (voz, hosting, bases
   de datos); fichas ES según la opción de traducción elegida. Sin
   señal, no generar 628 páginas ES por fe.
7. **Retención ES** (medio, bajo-medio): RSS de cambios en español o
   aviso equivalente cuando exista audiencia que lo pida; antes es
   infraestructura sin lectores.

## Qué necesita el sí de Alain

- Todo cambio de código/publicación (puntos 1, 2, 4, 5, 6, 7) y el
  texto exacto del CTA de donación/sponsor en español.
- Search Console con su cuenta Google (punto 3, pasos en informe 11).
- La opción de traducción (1, 2 o 3) y, si es la 2, el criterio de
  revisión de cifras.
- Cualquier difusión en comunidades hispanas y cualquier red de ads:
  nada se publica ni se contacta sin su sí.
- Nada de esto requiere gastar ni dominio de pago.
