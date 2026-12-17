# Ataque 03+04 — Calidad de resultados de búsqueda ES y EN/frases

Agente af5e575c · Solo informe, sin tocar código · Frentes 3 y 4 de PIZARRA-DISENO.md

## Método (evidencia reproducible)

Extraje literalmente `SYN`, `norm`, `edit1`, `matchesQuery` y `score` de `site/app.js`
(por corte de texto del archivo, sin transcribir a mano) y los ejecuté en Node contra
`data/services.json` (627 servicios; verificado idéntico a `site/data/services.json`),
replicando el orden de `render()`: `filtered().sort(score desc)` (sort estable = el
empate conserva el orden del dataset). **126 frases probadas** (ES, EN, typos, frases
del placeholder). Resultado global: **42/126 (33 %) devuelven 0 resultados**, y casi
todas teniendo inventario real en el dataset.

El placeholder promete: `Search anything: crear fotos, make music, code for free, DeepSeek…`
Esas 4 funcionan (95 / 22 / 100 / 20). El problema es todo lo que un usuario escribe después.

---

## 1. P0 — Frases ES centrales devuelven CERO teniendo inventario

| Frase | Result. | Inventario real que queda invisible |
|---|---|---|
| quitar fondo / quitar fondo a una foto / fondo | **0** | Photoroom, PicWish, Clipdrop, SnapEdit, Erase.bg («background remover» en tagline) |
| transcribir audio / transcribir / pasar audio a texto | **0** | TurboScribe, Otter.ai, Gladia, Fireflies, Deepgram, AssemblyAI (24 servicios con «transcri*») |
| resumir pdf / resumir un documento / resumir | **0** | ChatPDF, SciSpace, Recall («summarizes … PDFs») |
| clonar voz / clonar | **0** | ElevenLabs, Kits AI, Fish Audio, Resemble, PlayHT (8 con «clon*») |
| estudiar inglés / aprender inglés / inglés | **0** | Duolingo (#2 en «estudiar» a secas) |
| escribir un ensayo | **0** | 18 ai-writing + 124 use_case=write («write essay» EN da 130) |
| buscar trabajo / buscar empleo | **0** | 9 ai-resume (Teal, Kickresume, Rezi…) |
| corregir gramática / corregir texto | **0** | Grammarly, LanguageTool, ProWritingAid |
| mejorar foto / mejorar calidad foto | **0** | Remini, SnapEdit, PicWish, LetsEnhance |
| subtítulos para video | **0** | CapCut, VEED, Kapwing, Submagic, Captions (10 con subtitle/caption) |
| hacer tarea / hacer deberes / estudiar matemáticas | **0** | Brainly, Gauth, Solvely, Photomath, Symbolab |
| tienda online / vender online | **0** | 6 ai-ecommerce |
| automatizar tareas / quitar objetos / parafrasear | **0** | 26 automation / SnapEdit / QuillBot+LanguageTool |

**Causa raíz (una sola):** `matchesQuery` es AND de tokens, cada token casa por
`[token, ...SYN[token]]` como substring del haystack en inglés. `SYN` solo cubre
sustantivos de categoría (foto, música, voz, código…); **ningún verbo de acción ES**
(quitar, transcribir, resumir, clonar, corregir, mejorar, generar, editar, parafrasear)
ni sustantivos como fondo/inglés/ensayo/tarea/subtítulos tienen entrada. Un solo token
sin traducción mata la frase entera, aunque el otro token case perfecto
(«clonar **voz**»: voz→voice/speech casa con 61 servicios; clonar lo anula todo).
El estado vacío («No services match. Try clearing filters.») no sugiere nada: el
usuario concluye que el sitio no tiene quitafondos, cuando tiene 6+.

Trampa extra: **«resumen» → 9 resultados, todos creadores de CV** (Teal, Kickresume,
Rezi…), porque `resumen` casa como substring/edit1 con `resume`. Falso amigo ES→EN
en la frase más probable de un estudiante.

## 2. P0 — Cuando sí responde en ES, el ranking es casi aleatorio

`score()` solo premia: nombre =/empieza/contiene la query completa, use_case literal
contenido en la query, `has_free_tier` +5, frontier +3. Para ES el bonus use_case casi
nunca aplica («fotos» no contiene «images»; «música» sí contiene «music» por accidente
ortográfico, por eso Suno/Udio salen bien). El resto empata a 5 y manda **el orden de
inserción en el dataset** (oleadas), no la relevancia:

- **crear fotos (95):** #1 Kling AI (video), #3 Cloudinary y #4 ImageKit (CDN de
  imágenes, no generan), **#7 Mapbox** (casa porque su free_tier dice «50,000 static
  images requests»), #8 OCR.Space. Leonardo #5. Ideogram #75 y Midjourney #76
  (sin free tier, score 0: enterrarlos es defendible en este sitio, pero quedan bajo
  Mapbox/OCR, que no pintan nada).
- **crear logo (132):** el peor. `logo:["design","images"]` es OR sustitutivo: basta
  ser de diseño o imágenes, «logo» no hace falta. #1 Kling, #5 PostHog, #6 Sentry,
  #7 Clerk, #8 Auth0. Tailor Brands (logo maker real) #87, Looka #110, Brandmark
  **#132 de 132**. «hacer un logo gratis» (61): mismo top, Kling #1.
- **hacer videos (75):** #2 Daily y #3 LiveKit Cloud (APIs de videollamada/WebRTC)
  por encima de Runway #4 y Hailuo #5; PixVerse #18.
- **programar (133):** #2 Voyage AI (embeddings), top-10 casi todo APIs LLM;
  Muse #3, Cursor #28, Continue #30.
- **chat con ia (114) / hablar con ia (155) / agentes de ia (86) / crear una web (171):**
  `ia`, `de`, `web` son tokens válidos y casan por **substring** dentro de cualquier
  palabra/campo. «crear una web» → #1 ElevenLabs, #2 Suno. «web:["hosting","app"]`
  convierte «web» en «casi todo».
- **crear fotos gratis sin tarjeta (32):** #2 Cloudinary, #4 Serper (API de búsqueda
  Google; casa por «images» en su free_tier), #5 Gemini app. Bing #1 correcto.
- **traducir texto (9):** top correcto (Google Translate #1) pero **DeepL ausente**:
  `texto:["write"]` y el haystack de DeepL no contiene «write». El token genérico
  expulsa al especialista.
- **voz (61) / texto a voz (31):** #2 Groq (casa «speech» en free_models:
  «whisper speech-to-text»). Speechify #9 en text-to-speech.
- Lo que sí funciona en ES: hacer música/canciones (22, Suno/Udio top), editar fotos
  (11, Photoroom/Pixelcut/Fotor top — «editar» casa con «editor» por edit1, suerte),
  hacer presentaciones (17, Gamma/SlidesAI), estudiar (32, Khanmigo/Duolingo/Quizlet),
  detectar ia (3, aunque Grammarly #1 sobre GPTZero #2), curriculum (12, pero
  **Relume #1**: edit1 resume~relume).

## 3. P1 — EN/frases: el AND de tokens castiga la frase natural

| Frase | Result. | Problema |
|---|---|---|
| free image generator | 10 | «generator» expulsa a Leonardo, Ideogram, Recraft, Krea, Playground (dicen «generation»). Top: Kling, Bing, **fal.ai #3 (pay-per-use)**, Khroma (paletas de color) #4, Google Stitch (UI) #5 |
| ai music generator | 3 | vs «hacer música» 22. Mubert/AIVA/Beatoven fuera por «generator» |
| transcribe audio | **0** | el haystack dice «transcription/speech-to-text», nunca «transcribe»+audio a la vez. TurboScribe invisible también en EN |
| learn english / english tutor | **0** | ningún tagline contiene «english»; Duolingo invisible |
| summarize pdf / pdf summarizer | 1 | solo Recall; ChatPDF y SciSpace fuera («summarize»≠su tagline) |
| chatgpt alternative / midjourney alternative / duolingo alternative | **0** | «alternative» mata todo; es LA frase de búsqueda de directorios (TAAFT/Futurepedia viven de ella) |
| ai homework helper | **0** | Brainly/Gauth/Solvely existen |
| text to speech vs speech to text | 18 = 18 | **conjuntos idénticos**: «to» es token y casa por substring en todo; la dirección TTS/STT se pierde. AssemblyAI (STT) #4 en TTS, Groq #2 en ambas, PlayHT #17 |
| voice cloning | 8 | Cartesia #2 y Speechify #3 (sin cloning en tagline) sobre Kits AI #4, Fish Audio #5, Resemble #7 |
| remove background / background remover | 6 | fal.ai #1 (su free_tier menciona «background remover» entre browser tools), Erase.bg **#6 último** (sin free tier), Pixelcut/Leonardo/VistaCreate ausentes |
| write essay | 130 | top = APIs LLM (Gemini, Poe, Groq…), no herramientas de escritura |
| resume builder | 9 | **Relume #1** (edit1), Teal #2 |
| logo maker | 7 | Steve AI #1, Alai #2, Venngage #3 (presentaciones), Tailor Brands #4 |
| ai detector | 3 | Grammarly #1 sobre GPTZero (casa «detector» en una nota de su free_tier: «not reliable as an ai-text detector») |
| upscale image | 3 | fal.ai/Clipdrop sobre LetsEnhance (el upscaler real, último, sin free tier) |
| best free ai tools | 36 | #1 ElevenLabs, #2 fal.ai, #3 Amp… orden dataset |
| free ai image generator no sign up | 1 | **fal.ai pay-per-use es el único** resultado de «no sign up» |
| vpn free | 2 | Suno y OpenRouter: «vpn» casa en el campo `regions` («including through a vpn» / «using vpns/proxies … is prohibited»). No hay VPNs en el dataset: debería ser 0 honesto |
| grammar checker | 1 | solo LanguageTool; Grammarly fuera («checker» no está en su haystack) |
| humanizer | 3 | Solvely (homework) #2 sobre Undetectable AI #3 |
| coding assistant | 10 | Copilot/Cursor ausentes («assistant» no casa); ChatGPT/Claude #4/#5 |

EN que funciona: make music, video generator (8, Kling/Hailuo/invideo), photo editor /
image editor (11), meeting notes (10), ai video editor (14), tts (12) / stt (5),
ocr (6), remove bg (1, Erase.bg), DeepSeek (20, Chat #1/API #2 — nombre exacto sí rankea).
Ceros por hueco de inventario (no bug de búsqueda): meme generator, qr code generator,
password manager, ai girlfriend, roleplay chat (hay Replika/Kindroid como «companion»).

## 4. P1 — gratis / sin tarjeta: filtro bueno, presentación engañosa

- «gratis» → 463, «sin tarjeta» → 272, «gratis sin tarjeta» → 232. La lógica de frase
  (`gratis|free` exige has_free_tier; `sin tarjeta|no card|no credit` exige
  card_required===false) es lo mejor del buscador. Pero:
- **«sin tarjeta» incluye 40 servicios sin free tier** (Fireworks, Replicate, RunPod…)
  porque no implica gratis. Quien busca «sin tarjeta» quiere usarlo gratis.
- **222 servicios con free tier y card_required desconocido quedan invisibles** en
  «sin tarjeta» (solo 232 de 454 free pasan). Sin nota en UI, parece que no existen.
- Ranking de estas frases = frontier + orden dataset (Gemini, ElevenLabs, Copilot,
  Exa, Poe…), sin relación con ninguna intención.

## 5. P2 — Typos y substring

- edit1 ayuda en nombres (elevenlab→ElevenLabs, midjurney→Midjourney, bideos→17)
  pero no en conceptos ES: muscia→0, imajenes→0, chatgtp→0, trascribir→0.
- edit1 siempre-activo crea falsos: resume~relume, generar~general («generar» → 9
  resultados encabezados por NVIDIA NIM y Figma, vía «general»), editar~editor (útil
  por accidente).
- Substring sin límites de palabra: ia/ai/to/de/code casan dentro de otras palabras;
  campos ancilares del haystack (`regions`, `free_models`, `paid_models`, `free_tier`)
  generan los falsos más absurdos (vpn, Mapbox, Serper, Groq, Grammarly-detector).
  `notes`/`benchmark`/`decision_notes` NO están en el haystack (bien), pero
  `best_for` sí.

---

## Arreglos propuestos (sin tocar código; ordenados por impacto/esfuerzo)

1. **Stemming ligero ES+EN antes que más sinónimos** (resuelve la mayoría de ceros de
   una vez): casar por prefijo de raíz en palabras tokenizadas —
   `transcri*`, `resum*`→summar*, `clon*`, `generat*/generar→generat*`, `edit*`,
   `remov*/quitar`, `enhanc*/mejorar`, `paraphras*`, `summar*`, `caption*/subtit*`.
   «transcribe audio», «free image generator», «summarize pdf» dejan de depender de la
   forma exacta que escribió quien redactó el tagline.
2. **SYN de verbos ES** (la otra mitad): quitar/eliminar/borrar→[remove], fondo→[background],
   transcribir→[transcription,speech], resumir→[summarize,summary] (y **resumen→[summary],
   nunca resume**), clonar→[cloning,clone], inglés→[english,language], ensayo→[essay],
   tarea/deberes→[homework,study], gramática→[grammar], corregir→[grammar,proofread],
   subtítulos→[subtitles,captions], matemáticas→[math], generar→[generator,generation],
   mejorar→[enhance,upscale], parafrasear→[paraphrase], objetos→[objects,remove],
   online→[] (stopword), texto→[text] o stopword (arregla DeepL).
3. **Stopwords**: añadir de/la/el/en/y/o/a/por/puedo/donde/cual (ES) y to/of/in/on/with/
   alternative/alternativa/no-sign-up→frase, ai/ia como stopword (en un directorio de IA
   no discrimina; «detector» solo ya funciona). «chatgpt alternative» pasaría a buscar
   chatgpt → y con relajación (punto 5) a chatbots.
4. **Haystack por capas con peso, no boolean**: nombre/tagline/use_cases/categoría =
   fuerte; free_tier/best_for = débil; **fuera `regions`, `free_models`, `paid_models`**
   (matan vpn/Mapbox/Serper/Groq/Grammarly-detector). Ranking por suma de pesos:
   token exacto en nombre > tagline > use_case (con SYN expandido: fotos→images da
   bonus) > categoría > sinónimo > substring débil. Así «crear logo» pone Looka/Tailor/
   Brandmark arriba y PostHog desaparece; «crear fotos» deja de ser orden de oleada.
   SYN debe **sumar** relevancia, no sustituir el token (logo≠images).
5. **Relajación si AND = 0**: reintentar soltando el token más raro / OR rankeado por
   nº de tokens casados + sugerencias en el estado vacío («¿Buscabas: quitar fondo →
   Photoroom, PicWish…?»). Nunca devolver 0 teniendo inventario parcial.
6. **edit1 solo como fallback** cuando exacto+sinónimos da <3 resultados (mata
   Relume/generar~general sin perder elevenlab/midjurney). Y casar por palabra/prefijo,
   no substring libre, para tokens cortos (ia, ai, to, de, code).
7. **Frases con dirección/intención**: text-to-speech ≠ speech-to-text (bigramas o
   use_case tts/stt), «sin registro/no sign up» como filtro, «sin tarjeta» implicando
   gratis (o etiqueta visible en los 40 sin free tier) y nota «+222 con tarjeta
   desconocida» junto al conteo.
8. **Desempate con sentido**: tras relevancia, free tier > no-free, card_required=false,
   quality_tier completo (no solo frontier), y solo al final orden dataset. Hoy un
   servicio de la oleada 5 (Brandmark, idx 623) pierde siempre contra uno de la 1.

Veredicto: el buscador acierta cuando la frase es «sustantivo de categoría que ya está
en SYN» (música, fotos, videos, presentaciones) o nombre propio; **falla en la frase
de intención completa**, que es como busca la gente («quitar fondo», «resumir pdf»,
«free image generator», «chatgpt alternative»). 42/126 ceros con inventario presente
es el dato a arreglar primero; el ranking por orden de dataset, el segundo.
