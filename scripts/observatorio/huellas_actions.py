import json,urllib.request,concurrent.futures,re,collections
services=json.load(open('data/services.json'))
patterns={'Next.js':r'_next/','Astro':r'_astro/','WordPress':r'wp-content','Webflow':r'webflow','Framer':r'framer','Mintlify':r'mintlify','Docusaurus':r'docusaurus','Nuxt':r'_nuxt/','Gatsby':r'gatsby','Stripe':r'stripe\.com','Paddle':r'paddle\.com','HubSpot':r'hubspot'}
def fetch(s):
 u=s.get('source_url') or s.get('url')
 try:
  req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})
  with urllib.request.urlopen(req,timeout=20) as r: html=r.read(300000).decode('utf-8','ignore');status=r.status
  tool=next((k for k,p in patterns.items() if re.search(p,html,re.I)),'desconocido')
  return {'id':s['id'],'herramienta':tool,'status':status}
 except Exception as e:return {'id':s['id'],'herramienta':'desconocido','status':type(e).__name__}
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:results=list(ex.map(fetch,services))
json.dump(results,open('huellas-actions.json','w'))
print(collections.Counter(r['herramienta'] for r in results))
