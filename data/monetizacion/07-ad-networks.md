# 07 — Otras redes publicitarias: gratis, sin KYC documental, pago cripto, sitios pequeños

Fecha de verificación web: 2026-12-22. Alcance: solo mecánica de cobro y entrada
como publisher. Sin crear cuentas, sin código, sin gasto. Cuba no se usó como
filtro en ningún caso; los únicos filtros aplicados son los pedidos: unirse
gratis, que el cobro en cripto no exija documento/selfie, que pague en cripto
y que admita sitios pequeños. Todo lo demás (formatos, marca, verticales) va
como dato para que Alain decida.

Estado de partida (PIZARRA.md): 628 servicios, 52 pageviews, 0 donaciones,
sitio en `freequota.pages.dev` (subdominio gratuito, sin dominio pago).

## Resumen en una frase

Hay redes que cumplen los cuatro criterios en papel, pero con 52 pageviews
ninguna paga nada todavía: el problema hoy no es la red, es el tráfico y, en
varias, el subdominio `pages.dev`. La mecánica de cobro más favorable para un
sitio pequeño es Popzu ($5 en USDT, semanal), seguida de Bitmedia ($20 en BTC)
y Adcash ($50 en BTC/USDC); las generalistas grandes (Adsterra, HilltopAds,
Monetag) ponen el mínimo cripto en $100 aunque anuncien "$5".

## La matemática que manda (antes que la tabla)

Ingreso ≈ pageviews / 1.000 × eCPM. Con 52 pageviews:

| eCPM supuesto | Ingreso con 52 pv | Pv para cobrar $5 | Pv para $20 | Pv para $50 | Pv para $100 |
|---|---|---|---|---|---|
| $0,50 | $0,026 | 10.000 | 40.000 | 100.000 | 200.000 |
| $1 | $0,052 | 5.000 | 20.000 | 50.000 | 100.000 |
| $3 | $0,156 | 1.667 | 6.667 | 16.667 | 33.333 |

Referencias de eCPM publicadas: A-ADS ronda $0,04 de CPM medio (su propia
página de estadísticas reparte ~$35–55/mes entre ~2.000 publishers);
Cointraffic vende display/native desde ~€6 CPM al anunciante (el publisher
recibe una parte no publicada); HypeLab cita eCPM de publisher $1,50–5+ pero
solo para sitios cripto/finanzas; EthicalAds ~$2,50 para tráfico EU/NA.
Un directorio dev en inglés con tráfico mayoritariamente no Tier-1 debería
planificar con $0,50–1 de eCPM banner, no con $3. Conclusión práctica: hasta
~5.000–10.000 pageviews/mes, solo un mínimo de $5 es alcanzable en un plazo
razonable; un mínimo de $100 es, hoy, dinero bloqueado durante años.

## Tabla comparativa (solo mecánica de cobro y entrada)

"Gratis" = sin depósito para ser publisher en todas las de la tabla (los
depósitos que citan las reseñas son del lado anunciante, no aplican aquí).

| Red | Mín. tráfico / dominio | KYC documental para cobrar en cripto | Mín. cripto | Red/moneda | Plazo | Comisión |
|---|---|---|---|---|---|---|
| **Popzu** | Sin mínimo; revisión manual; verificación por DNS/archivo/meta | No bajo $3.000; sí (ID+selfie Didit) desde $3.000 o si detecta riesgo | **$5** | USDT TRC20/BEP20, BTC | Semanal, hold 7 días | No publicada |
| **Bitmedia** | Revisión manual; no-cripto "caso a caso" | No: nombre real y dirección postal en el perfil | **$20** | Solo BTC | Pendiente 7 días + hasta 7 días al pedir | FAQ: sin comisión |
| **Adcash** | Sin mínimo publicado; revisión de calidad | No claro: una fuente secundaria dice verificar identidad + 2FA antes de cobrar | **$50** BTC/USDC (otra fuente: USDC $100) | BTC, USDC ERC20 | NET+30 por defecto; NET+15/7/1 retiene 3/5/10% | La retención si se acelera |
| **ExoClick** | Sin mínimo publicado; rechaza dominios de hosting gratuito/compartido | No publicado para cripto directo | **$50** (BTC solo: $500) | USDT BEP20/TRC20/ERC20, USDC, +30 monedas | Semanal NET7 (lunes) o mensual día 20 | Fee de red en la moneda (USDT BEP20 0,6; TRC20 2,5; ERC20 10) |
| **RollerAds** | Sin mínimo estricto; moderación manual | No publicado | $50 | USDT, ETH | 2 veces/semana, hold 3–7 días | Fees del proveedor a cargo del publisher |
| **MyBid** | Sin mínimo estricto publicado; moderación manual, gestión por manager | No publicado | $50 | BTC, USDT/USDC ERC20 | A petición, 3–7 días | No publicada |
| **EvaDav** | Sin mínimo (FAQ: 100 visitas/día vale); HTTPS | No publicado | $25 según su página de publishers; $100 según FAQ/términos | USDT TRC20 entre 25 métodos | Semanal, martes | Sin comisión según reseñas |
| **Adsterra** | Sin mínimo de tráfico | **No para cripto** (oficial: KYC solo wire/local bank) | $100 | USDT TRC20/ERC20, BTC, USDC | 2 veces/mes (1–2 y 16–17), hold 2 semanas | 1% + fee de red |
| **HilltopAds** | Sin mínimo; revisión manual 24 h; verificación archivo/meta/DNS | No consta en su ayuda oficial (el selfie con ID que citan reseñas es para reembolsos de anunciante) | $100 USDT / $200 BTC | USDT TRC20/ERC20, BTC | Semanal NET7, martes | USDT 0,35% + $4; BTC 1% + $1 |
| **Monetag** (PropellerAds) | Sin mínimo, pero exige dominio propio (no Blogspot/Wix/etc.) | **Puede exigirlo** según método (ayuda oficial); memoria previa: documento+selfie | $100 | BTC, USDT TRC20/ERC20/BEP20, TON | Mensual NET30 por defecto; 4 y 19 opcional | Sin comisión propia; la del proveedor sí |
| **A-ADS** (referencia, ya conocida) | Sin mínimo de tráfico, pero dominio ≥3 meses y **sin subdominios gratuitos** | No | 0,001 BTC on-chain; **sin mínimo por Lightning** | Solo BTC | Diario, automático | Retiene 20% del gasto; sin fee de retiro |
| **Kadam** | **500 únicos/día durante 14 días** | No publicado; wallet moderada antes del 1er pago | **$15** | USDT TRC20 | Semanal, jueves (pedir miércoles 15:00 UTC); 1er pago puede retenerse 10 días hábiles | 0% en USDT |
| **Cointraffic** | **5.000 únicos/mes**, contenido cripto, **sin dominios de tercer nivel** | No: solo dirección postal | €25 | BTC (banco €300) | Lun/mié/vie | Fees de transacción/conversión al publisher |
| **HypeLab** | Solo sitios/apps cripto-finanzas; revisión individual | Definido en términos, nunca invocado según reseñas de términos | $50 | USDC, USDT | NET30 mensual | Sin comisión de plataforma |
| **CoinAdMedia** | Sitios cripto; revisión individual, respuesta 48 h | No declarado | €50 (FAQ) / **$100 (términos)** | BTC, USDT | Mensual | No publicada |
| **Galaksion → ProfitOn** | **1.000 usuarios/día** | Sí según reseña (excepto WebMoney) | $50 | USDT TRC20/ERC20, BTC | Días 1 y 16 | 0,5–2% |
| **Clickadu** | ~1.000 visitas/día en sitios directos, revisión manual | Reseñas: KYC antes de aprobar | Cripto $50–150 según fuente (conflicto) | BTC, USDT, ETH, LTC | Semanal NET7 o días 7 y 22 | No clara |

## Detalle y matices que la tabla no muestra

### Cumplen los cuatro criterios en papel (sin mínimo de tráfico)

- **Popzu** — La mecánica más favorable encontrada: $5 el mismo mínimo para
  todos los métodos, USDT en TRC20 y **BEP20** (red que ya usa FreeQuota para
  donaciones), pago semanal automático tras hold de 7 días, sin mínimo de
  tráfico, verificación de propiedad por archivo/meta (viable en pages.dev).
  Contras: red nueva y pequeña (operador ZU PAGE LLC, Wyoming), sin historial
  de pagos verificable de terceros; sus términos reservan pedir ID+selfie
  (Didit) ante "riesgo" aunque sea bajo $3.000, y formularios fiscales
  W-8BEN; formatos popunder/Social Bar/banner/interstitial — el banner existe,
  pero su inventario fuerte es pop. Riesgo principal: que no haya demanda de
  anunciantes y el eCPM real sea ~0, o que cierre con saldo dentro.
- **Bitmedia** — $20 en BTC, sin documento: solo nombre real, país y dirección
  completa en el perfil antes de cobrar. Ganancias en pendiente 7 días y
  hasta 7 días más tras pedir el retiro. Contras: solo BTC (hay que convertir
  si se quiere USDT); su landing de publishers aún dice "mínimo 0,01 BTC"
  contra los $20 de FAQ y términos — conflicto interno a confirmar por
  escrito antes de poner código; es red cripto y un directorio dev no-cripto
  entra "caso a caso", sin garantía de aprobación ni de fill.
- **Adcash** — Sin mínimo de tráfico, $50 en BTC/USDC, NET+30 gratis o más
  rápido pagando retención. Contras: fuentes en conflicto sobre USDC ($50 vs
  $100); una fuente secundaria afirma verificación de identidad al abrir
  cuenta y 2FA obligatorio antes de cobrar (no confirmado en página oficial
  leída); quejas recurrentes de cuentas cerradas al pedir pago e inactividad
  de 150 días con cargo del 10% del saldo (mínimo $100) — con tráfico bajo,
  ese cargo puede comerse el saldo acumulado.
- **ExoClick** — Mecánica sólida y antigua (desde 2006): $50 cripto directo,
  USDT BEP20 con fee de solo 0,6, semanal. Contras: es la red adulta de
  referencia (también tiene inventario mainstream, pero la marca y parte de
  la demanda son adultas; dato para decidir, no filtro aplicado); rechaza
  dominios de hosting gratuito/compartido, lo que probablemente incluye
  `pages.dev`; retención fiscal española si no se acredita alta como
  autónomo/empresa según reseñas de sus términos.
- **RollerAds / MyBid / EvaDav** — $50/$50/$25–100, sin KYC documental
  publicado, pero información oficial pública escasa o contradictoria
  (EvaDav: $25 en su página actual, $100 en FAQ/términos; RollerAds: $50
  frente a $5/$30/$100 en reseñas). Formatos push/pop principalmente. Sin
  confirmación escrita del mínimo cripto y del KYC, no se puede afirmar que
  cumplen; quedan como "verificar antes".
- **Adsterra / HilltopAds** — Las generalistas serias sin mínimo de tráfico.
  Adsterra confirma oficialmente que el KYC documental es solo para
  wire/local bank, no para cripto; HilltopAds no lo menciona para publishers
  en su ayuda oficial. El problema es solo el mínimo: $100 en USDT (Hilltop
  además cobra 0,35% + $4; BTC $200). Con el tráfico actual es inalcanzable;
  con 10.000 pv/mes a $1 eCPM serían 10 meses para el primer cobro.
  Formatos con banner/native disponibles sin obligación de popunder.

### Bloqueadas hoy por tráfico, dominio o temática (no por cobro)

- **A-ADS**: sin KYC y Lightning sin mínimo sería ideal, pero exige dominio
  propio de ≥3 meses y rechaza subdominios gratuitos: `freequota.pages.dev`
  no entra. Además su CPM medio (~$0,04) hace que incluso con dominio el
  ingreso sea céntimos hasta decenas de miles de pv.
- **Kadam**: la mejor mecánica tras Popzu ($15 USDT TRC20, 0%, semanal), pero
  exige 500 únicos/día sostenidos 14 días (≈15.000/mes). Es la primera a
  revisar cuando el tráfico llegue ahí.
- **Cointraffic**: 5.000 únicos/mes + contenido cripto + dominio propio.
  FreeQuota no es contenido cripto; triple barrera hoy.
- **HypeLab / CoinAdMedia**: solo vertical cripto/finanzas. CoinAdMedia
  además con señales de confianza débiles (términos €50 vs $100, empresa no
  localizada en el registro estonio según reseña de términos, contadores
  propios de ~€2.000/mes pagados y "2+ anunciantes activos").
- **Galaksion/ProfitOn y Clickadu**: 1.000/día y KYC según reseñas.
- **EthicalAds / Carbon Ads**: encaje perfecto de audiencia dev y formato
  (un banner, sin tracking), pero **no pagan en cripto** (PayPal/Stripe,
  $50/$20) y piden ~50.000 / ~10.000 pv mensuales. Fuera por el criterio de
  cobro dado, no por calidad; si algún día el criterio cambia, son las
  primeras para un directorio dev.

### Fuera por KYC documental explícito en el cobro cripto

- **Coinzilla**: verificación de identidad iDenfy para individuos antes de
  operar/cobrar; €50 mínimo en BTC/ETH/USDC. Incumple el criterio dado.
- **AdMaven**: mínimos cripto bajísimos ($2 USDT ERC20, $5 BTC, NET+30), pero
  su ayuda oficial (actualizada 2026-10-25) exige subir foto de ID o pasaporte
  para configurar pagos cripto siendo publisher nuevo. Incumple el criterio.
- **Monetag**: cripto $100 y su ayuda oficial dice que algunos métodos pueden
  requerir KYC y que puede pedirse tras cambiar de método; además exige
  dominio propio. Ya estaba descartada en memoria por documento+selfie; la
  verificación actual no lo contradice.

## Impacto / esfuerzo

- Impacto hoy: **cero** con cualquier red (52 pv ≈ $0,03–0,16 teóricos, bajo
  cualquier mínimo salvo Lightning en A-ADS, bloqueada por subdominio).
- Impacto a 5.000–10.000 pv/mes: $2,50–10/mes a $0,50–1 eCPM; solo Popzu
  ($5) pagaría en 1–2 meses; Bitmedia ($20) en 2–8 meses.
- Esfuerzo de integración cuando toque: bajo (un tag/slot banner), pero el
  coste real es de confianza/UX si se aceptan popunder/push; banner-only
  reduce eCPM y fill en redes pop-céntricas. Decisión de formato = de Alain.
- Riesgo de saldo atrapado: mínimo alto + inactividad (Adcash 150 días,
  Bitmedia 6 meses con recuperación del 60%, A-ADS 6 meses) castiga justo al
  sitio pequeño que tarda en llegar al mínimo.

## Qué necesita el sí de Alain (nada hecho todavía)

1. Si se prueba alguna red ahora como experimento de medición (sabiendo que
   no pagará hasta miles de pv) o se espera a tener tráfico: recomendación
   de este informe, esperar; poner ads con 52 pv solo añade peso y riesgo
   de marca sin ingreso.
2. Formatos tolerados: solo banner/native, o también Social Bar/in-page
   push/popunder (cambia qué redes tienen sentido).
3. Red de cobro preferida cuando toque: USDT BEP20/TRC20 (Popzu, ExoClick,
   Kadam) frente a BTC (Bitmedia, Cointraffic) frente a Lightning (A-ADS).
4. Dominio propio sí/no en el futuro: desbloquea A-ADS, Monetag y
   Cointraffic (esta última también exige temática cripto); sin dominio,
   Popzu/Adsterra/HilltopAds/Adcash son las vías por archivo/meta.
5. Antes de registrarse en cualquiera: confirmar por escrito (soporte) tres
   cosas — mínimo cripto vigente, si piden documento/selfie para cobrar en
   cripto a un individuo, y si aceptan `pages.dev`. Varias redes se
   contradicen entre su FAQ, su landing y sus términos (Bitmedia, EvaDav,
   Adcash, CoinAdMedia, Clickadu); la respuesta escrita manda.

## Fuentes (leídas 2026-12-22; oficiales primero)

- Adsterra, ayuda oficial de publishers (mínimos, KYC solo wire/local):
  https://help-publishers.adsterra.com/en/articles/5385757-receiving-and-tracking-payouts
- HilltopAds, ayuda oficial (mínimos por método, NET7 martes):
  https://hilltopads.com/publishers-help/en/articles/12811129-step-6-how-to-receive-your-payouts
- AdMaven, ayuda oficial (mínimos y KYC ID/pasaporte para cripto nuevo):
  https://publishers-help.ad-maven.com/en/article/payment-method-fees-policy-1ltqfqd/
- Monetag, ayuda oficial (cripto $100, KYC posible):
  https://help.monetag.com/en/articles/6745951-payment-methods-available-in-monetag
- Bitmedia, términos de publisher (mínimo $20, datos reales) y FAQ:
  https://bitmedia.io/publisher-terms · https://bitmedia.io/faq/publishers ·
  https://bitmedia.io/become-a-publisher (dice 0,01 BTC: conflicto)
- Kadam, página oficial de publishers (500/día, $15 USDT, jueves):
  https://www.kadam.net/en/publisher/
- Popzu, términos y docs oficiales ($5, hold 7 días, KYC desde $3.000/riesgo):
  https://popzu.io/legal/terms · https://popzu.io/docs/payouts ·
  https://popzu.io/publishers
- EvaDav, página oficial de publishers ($25, USDT; en conflicto con FAQ $100):
  https://www.evadav.io/publishers
- CoinAdMedia, términos oficiales de publisher ($100, mensual):
  https://www.coinad.media/legal/publisher
- Adcash, comparativa oficial (sin mínimo de tráfico, desde $5 según método):
  https://adcash.com/knowledge/best-ad-networks-for-publishers-compared/
- Reseñas que citan términos/ayuda de cada red, leídas como contraste:
  https://adbench.io/crypto-ad-network-publisher-requirements/ ·
  https://adbench.io/cointraffic-alternatives/ ·
  https://adbench.io/a-ads-vs-coinzilla/ ·
  https://adbench.io/adsterra-propellerads-monetag-for-crypto/ ·
  https://adnetworkrank.com/ · https://pubsleuth.com/ad-networks/hilltopads ·
  https://pubsleuth.com/ad-networks/kadam ·
  https://pubsleuth.com/ad-networks/admaven ·
  https://pubsleuth.com/ad-networks/evadav ·
  https://pubsleuth.com/ad-networks/galaksion
