#!/usr/bin/env python3
"""Starter stacks + ending-soon pages from verified fields only."""
import json, re, html
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sv=json.loads((ROOT/'data/services.json').read_text())
by={s['id']:s for s in sv}
BASE='https://freequota.pages.dev'
STACKS={
 'ai-app-starter':('AI app starter stack',['groq','supabase','vercel','resend','upstash']),
 'indie-dev-starter':('Indie dev starter stack',['cloudflare-pages','supabase','vercel','sentry','umami-cloud']),
 'content-starter':('Content starter stack',['canva-ai-app','capcut-app','elevenlabs','grammarly-app']),
}
def esc(x): return html.escape(str(x or ''))
def page(title,body,lang='en',path='/',description='',alternates=(),footer=None):
 es=lang=='es'
 alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{p}">' for l,p in alternates)
 if footer is None:
  footer=('Solo niveles gratuitos verificados; la tarjeta desconocida se muestra como desconocida, nunca se adivina. Los benchmarks describen calidad, no cuota gratuita.'
          if es else
          'Only verified free tiers; card unknown is shown as unknown, never guessed. Benchmarks describe quality, not free quota.')
 return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
  f'<meta name="viewport" content="width=device-width,initial-scale=1">'
  f'<title>{esc(title)} — FreeQuota</title>'
  f'<meta name="description" content="{esc(description)}">'
  f'<link rel="canonical" href="{BASE}{path}">{alt}'
  f'<link rel="stylesheet" href="/styles.css"></head><body><main class="wrap">'
  f'<p><a href="{"/es/" if es else "/"}">FreeQuota</a></p>'
  f'<h1>{esc(title)}</h1>{body}<p>{footer}</p></main></body></html>')
def li(s,lang='en'):
 es=lang=='es'
 card=('sin tarjeta' if s.get('card_required') is False else 'pide tarjeta' if s.get('card_required') is True else 'tarjeta desconocida') if es else \
      ('no card' if s.get('card_required') is False else 'card required' if s.get('card_required') is True else 'card unknown')
 verified='verificado' if es else 'verified'
 source='fuente oficial' if es else 'official source'
 return f"<li><a href=\"/services/{s['id']}/\"><strong>{esc(s['name'])}</strong></a> — {esc(s['free_tier'])} · {card} · {verified} {esc(s.get('verified_at'))} · <a href=\"{esc(s.get('source_url'))}\" rel=\"noopener\">{source}</a></li>"
def date_kind(s,lang='en'):
 """What the dated expiry actually is, from the verified text only:
 a claim-by deadline is not a shutdown, and neither is an offer end."""
 es=lang=='es'
 text=f"{s.get('expires') or ''} {s.get('free_tier') or ''}".lower()
 if re.search(r'claimable until|claim (by|before|until)|redeem by',text):
  return 'fecha límite para reclamar' if es else 'claim-by deadline'
 if re.search(r'shut ?down|winding down|wind-down|shutdown|retired|discontinu|service (closed|ends)|read-only',text):
  return 'cierre del servicio' if es else 'service shutdown'
 if re.search(r'valid (through|until)|offer ends|ends on|expires on|through 20\d\d',text):
  return 'fin de la oferta' if es else 'offer end date'
 return 'fecha indicada en el vencimiento' if es else 'date stated in expiry'
def main():
 out=[]
 for slug,(title,ids) in STACKS.items():
  items=[by[i] for i in ids if i in by and by[i].get('has_free_tier')]
  for lang,prefix in [('en',''),('es','es/')]:
   es=lang=='es'
   body='<ul>'+''.join(li(s,lang) for s in items)+'</ul><p><a href="/?stack='+','.join(s['id'] for s in items)+'">'+('Abrir esta pila en Mi Stack' if es else 'Open this stack in Mi Stack')+'</a></p>'
   d=ROOT/f'site/{prefix}starter-stacks/{slug}';d.mkdir(parents=True,exist_ok=True)
   (d/'index.html').write_text(page(title,body,lang,path=f'/{prefix}starter-stacks/{slug}/',
    description=(f'Pila inicial verificada: {", ".join(s["name"] for s in items)}. Niveles gratuitos, tarjeta y fuente oficial de cada servicio.' if es else
                 f'Verified starter stack: {", ".join(s["name"] for s in items)}. Free tier, card requirement and official source for each service.'),
    alternates=(('en',f'/starter-stacks/{slug}/'),('es',f'/es/starter-stacks/{slug}/'))))
   out.append(str(d))
 # ending soon: explicit date in expires; future dates are "ending
 # soon", past dates are already ended and listed separately, never
 # presented as upcoming. Sorted by date inside each section. Each row
 # labels what kind of date it is (claim-by / shutdown / offer end).
 import datetime
 today=datetime.date.today().isoformat()
 dated=[]
 for s in sv:
  m=re.search(r'(20\d\d-\d\d-\d\d)',s.get('expires') or '')
  if m: dated.append((m.group(1),s))
 dated.sort(key=lambda x:x[0])
 future=[x for x in dated if x[0]>=today]; ended=[x for x in dated if x[0]<today]
 def rows(items,lang):
  return '<ul>'+''.join(
   f"<li><strong>{d}</strong> ({esc(date_kind(s,lang))}) — "+li(s,lang)[4:]
   for d,s in items)+'</ul>'
 for lang,prefix,title in [('en','','Ending soon'),('es','es/','Termina pronto')]:
  es=lang=='es'
  nav=(f"<nav><a href='/{prefix}'>FreeQuota</a> · <a href='/{prefix}changes/'>"
       f"{'Cambios' if es else 'Changes'}</a> · <a href='/ending-soon/'>EN</a> · "
       f"<a href='/es/ending-soon/'>ES</a></nav>")
  body=(nav+f"<p>{len(future)} {'ofertas con fecha de fin futura y' if es else 'offers with a future end date and'} "
        f"{len(ended)} {'ya terminadas' if es else 'already ended'} "
        f"({'de' if es else 'of'} {len(sv)} {'servicios seguidos' if es else 'tracked services'}). "
        f"{'Cada fila dice qué tipo de fecha es: límite para reclamar, cierre del servicio o fin de la oferta; no son lo mismo.' if es else 'Each row says what kind of date it is: a claim-by deadline, a service shutdown or an offer end date; they are not the same thing.'}</p>"
        f"<h2>{'Termina pronto (fechas futuras)' if es else 'Ending soon (future dates)'}</h2>"
        +(rows(future,lang) if future else f"<p>{'Ninguna fecha futura consta.' if es else 'No future end date is stated.'}</p>")
        +f"<h2>{'Ya terminó (fechas pasadas)' if es else 'Already ended (past dates)'}</h2>"+rows(ended,lang)
        +f"<p>{'Las fechas salen literalmente del campo de vencimiento verificado; los servicios sin fecha indicada no se listan. Las filas ya terminadas incluyen servicios cerrados sin nivel gratuito: se listan para documentar el cierre, no como ofertas.' if es else 'Dates are taken verbatim from verified expiry fields; services without a stated date are not listed. Already-ended rows include closed services with no free tier: they are listed to document the closure, not as offers.'}</p>")
  d=ROOT/f'site/{prefix}ending-soon';d.mkdir(parents=True,exist_ok=True)
  (d/'index.html').write_text(page(title,body,lang,path=f'/{prefix}ending-soon/',
   description=(f'{len(future)} ofertas con fecha de fin futura y {len(ended)} ya terminadas, de {len(sv)} servicios seguidos: límite para reclamar, cierre o fin de oferta, con fuente oficial.' if es else
                f'{len(future)} offers with a future end date and {len(ended)} already ended, of {len(sv)} tracked services: claim-by deadline, shutdown or offer end, with official source.'),
   alternates=(('en','/ending-soon/'),('es','/es/ending-soon/')),
   footer=('Fechas y tarjeta salen de la página oficial verificada; la tarjeta desconocida se muestra como desconocida, nunca se adivina. Una fecha pasada documenta un cierre o un fin, no una oferta vigente.'
           if es else
           'Dates and card status come from the verified official page; card unknown is shown as unknown, never guessed. A past date documents a closure or an ending, not a live offer.')))
  out.append(str(d))
 print(len(out),'pages',len(future),'future',len(ended),'ended')
if __name__=='__main__': main()
