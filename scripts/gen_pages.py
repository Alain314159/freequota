import json, os, html, shutil
d=json.load(open('data/services.json')); changes=json.load(open('data/changes.json'))
BASE='https://free-tier-radar-9n5.pages.dev'
def esc(x): return html.escape(str(x or ''))
def page(title,desc,body,path):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Free Tier Radar</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{BASE}{path}"><link rel="stylesheet" href="/styles.css"></head>
<body><div class="wrap"><header style="padding:24px 0"><a href="/">← Free Tier Radar</a></header>{body}
<footer>Verified against official pages · <a href="/#support">Support with USDT</a> · <a href="https://github.com/Alain314159/free-tier-radar">Dataset on GitHub (MIT)</a></footer></div></body></html>"""
for s in d:
    rows=[('Free tier',s['free_tier']),('Free models',s.get('free_models')),('Paid unlocks',s.get('paid_models')),
          ('Paid from',s.get('paid_from')),('Benchmark',s.get('benchmark')),('Best for',s.get('best_for')),
          ('Regions',s.get('regions')),('Context window',s.get('context_window')),
          ('Access',s.get('access_type')),('Specialty',s.get('specialty')),('Notes',s.get('notes') or s.get('decision_notes'))]
    body=f"<h1>{esc(s['name'])} free tier</h1><p class='sub'>{esc(s['tagline'])}</p><table>"+"".join(
        f"<tr><th>{k}</th><td>{esc(v)}</td></tr>" for k,v in rows if v)+"</table>"+(
        f"<p>Source: <a href='{esc(s['source_url'])}'>official page</a> · Verified {esc(s['verified_at'])} · <a href='{esc(s['url'])}'>Visit {esc(s['name'])}</a></p>")
    os.makedirs(f"site/services/{s['id']}",exist_ok=True)
    open(f"site/services/{s['id']}/index.html",'w').write(page(f"{s['name']} free tier, models & benchmark",s['tagline'],body,f"/services/{s['id']}/"))
HUBS={'free-ai-image-generators':('images','Free AI image generators'),'free-ai-video-generators':('video','Free AI video generators'),
'free-llm-apis':('code','Free LLM & coding APIs'),'free-ai-music-generators':('music','Free AI music generators'),
'free-ai-writing-tools':('write','Free AI writing tools'),'free-ai-chatbots':('chat','Free AI chatbots')}
for slug,(use,title) in HUBS.items():
    items=[s for s in d if use in (s.get('use_cases') or []) and s.get('has_free_tier')]
    items.sort(key=lambda s:0 if s.get('quality_tier')=='frontier' else 1)
    body=f"<h1>{title}</h1><p class='sub'>{len(items)} services with a real free tier, verified against official pages.</p>"+"".join(
        f"<div class='change'><a href='/services/{s['id']}/'><b>{esc(s['name'])}</b></a> — {esc(s['free_tier'][:140])}</div>" for s in items)
    os.makedirs(f"site/best/{slug}",exist_ok=True)
    open(f"site/best/{slug}/index.html",'w').write(page(title,f"{len(items)} verified free options",body,f"/best/{slug}/"))
body="<h1>Free tier changes & cuts</h1>"+"".join(f"<div class='change'><b>{esc(c['date'])}</b> · {esc(c['service'])} — {esc(c.get('summary') or c.get('change') or '')}</div>" for c in changes)
os.makedirs("site/changes",exist_ok=True)
open("site/changes/index.html",'w').write(page("Free tier changes 2026","Tracked free-tier cuts and changes",body,"/changes/"))
urls=[BASE+"/",BASE+"/changes/"]+[f"{BASE}/best/{k}/" for k in HUBS]+[f"{BASE}/services/{s['id']}/" for s in d]
open("site/sitemap.xml",'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join(f"<url><loc>{u}</loc></url>" for u in urls)+"</urlset>")
print('pages',len(d),'hubs',len(HUBS),'sitemap',len(urls))
