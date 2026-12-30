#!/usr/bin/env python3
"""Starter stacks + ending-soon pages from verified fields only."""
import json, re, html
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sv=json.loads((ROOT/'data/services.json').read_text())
by={s['id']:s for s in sv}
STACKS={
 'ai-app-starter':('AI app starter stack',['groq','supabase','vercel','resend','upstash']),
 'indie-dev-starter':('Indie dev starter stack',['cloudflare-pages','supabase','vercel','sentry','umami-cloud']),
 'content-starter':('Content starter stack',['canva-ai-app','capcut-app','elevenlabs','grammarly-app']),
}
def esc(x): return html.escape(str(x or ''))
def page(title,body,lang='en'):
 return f"<!doctype html><html lang=\"{lang}\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>{esc(title)} — FreeQuota</title><link rel=\"stylesheet\" href=\"/styles.css\"></head><body><main class=\"wrap\"><p><a href=\"/\">FreeQuota</a></p><h1>{esc(title)}</h1>{body}<p>Only verified free tiers; card unknown is shown as unknown, never guessed. Benchmarks describe quality, not free quota.</p></main></body></html>"
def li(s):
 card='no card' if s.get('card_required') is False else 'card required' if s.get('card_required') is True else 'card unknown'
 return f"<li><a href=\"/services/{s['id']}/\"><strong>{esc(s['name'])}</strong></a> — {esc(s['free_tier'])} · {card} · verified {esc(s.get('verified_at'))} · <a href=\"{esc(s.get('source_url'))}\" rel=\"noopener\">official source</a></li>"
def main():
 out=[]
 for slug,(title,ids) in STACKS.items():
  items=[by[i] for i in ids if i in by and by[i].get('has_free_tier')]
  body='<ul>'+''.join(li(s) for s in items)+'</ul><p><a href="/?stack='+','.join(s['id'] for s in items)+'">Open this stack in Mi Stack</a></p>'
  for lang,prefix in [('en',''),('es','es/')]:
   d=ROOT/f'site/{prefix}starter-stacks/{slug}';d.mkdir(parents=True,exist_ok=True);(d/'index.html').write_text(page(title,body,lang));out.append(str(d))
 # ending soon: explicit date in expires; future dates are "ending
 # soon", past dates are already ended and listed separately, never
 # presented as upcoming. Sorted by date inside each section.
 import datetime
 today=datetime.date.today().isoformat()
 dated=[]
 for s in sv:
  m=re.search(r'(20\d\d-\d\d-\d\d)',s.get('expires') or '')
  if m: dated.append((m.group(1),s))
 dated.sort(key=lambda x:x[0])
 future=[x for x in dated if x[0]>=today]; ended=[x for x in dated if x[0]<today]
 def rows(items): return '<ul>'+''.join(f"<li><strong>{d}</strong> — "+li(s)[4:] for d,s in items)+'</ul>'
 for lang,prefix,title in [('en','','Ending soon'),('es','es/','Termina pronto')]:
  es=lang=='es'
  nav=(f"<nav><a href='/{prefix}'>FreeQuota</a> · <a href='/{prefix}changes/'>"
       f"{'Cambios' if es else 'Changes'}</a> · <a href='/ending-soon/'>EN</a> · "
       f"<a href='/es/ending-soon/'>ES</a></nav>")
  body=(nav+f"<p>{len(future)} {'ofertas con fecha de fin futura y' if es else 'offers with a future end date and'} "
        f"{len(ended)} {'ya terminadas' if es else 'already ended'} "
        f"({'de' if es else 'of'} {len(sv)} {'servicios seguidos' if es else 'tracked services'}).</p>"
        f"<h2>{'Termina pronto (fechas futuras)' if es else 'Ending soon (future dates)'}</h2>"
        +(rows(future) if future else f"<p>{'Ninguna fecha futura consta.' if es else 'No future end date is stated.'}</p>")
        +f"<h2>{'Ya terminó (fechas pasadas)' if es else 'Already ended (past dates)'}</h2>"+rows(ended)
        +f"<p>{'Las fechas salen literalmente del campo de vencimiento verificado; los servicios sin fecha indicada no se listan.' if es else 'Dates are taken verbatim from verified expiry fields; services without a stated date are not listed.'}</p>")
  d=ROOT/f'site/{prefix}ending-soon';d.mkdir(parents=True,exist_ok=True);(d/'index.html').write_text(page(title,body,lang));out.append(str(d))
 print(len(out),'pages',len(future),'future',len(ended),'ended')
if __name__=='__main__': main()
