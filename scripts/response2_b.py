#!/usr/bin/env python3
"""Response2 B: card-unknown closure gate, candidate ingest filter, tool/hygiene checks.
No autopublish: candidates and card candidates are review queues only."""
import json, re, hashlib, urllib.request, pathlib, collections
ROOT=pathlib.Path(__file__).resolve().parent.parent
def load_services():
    s=json.loads((ROOT/'data/services.json').read_text()); return s if isinstance(s,list) else s.get('services',[])
EXPLICIT_FALSE=re.compile(r'no (credit )?card|without (a )?(credit )?card|card[- ]free|no payment method',re.I)
EXPLICIT_TRUE=re.compile(r'card required|payment method required|requires? (a )?(credit )?card',re.I)
def card_closure(services):
    unknown=[s for s in services if s.get('card_required') is None]
    cand=[]
    for s in unknown:
        text=' '.join(str(s.get(k,'')) for k in ('free_tier','notes','tagline'))
        layer='unknown'; val=None
        if EXPLICIT_FALSE.search(text): layer,val='explicit-in-record',False
        elif EXPLICIT_TRUE.search(text): layer,val='explicit-in-record',True
        elif not s.get('has_free_tier',True): layer='inferred-marked'; val=None
        cand.append({'id':s['id'],'layer':layer,'candidate':val,'source_url':s.get('source_url') or s.get('url'),'action':'verify-official-before-apply'})
    pct=round(100*len(unknown)/max(1,len(services)),1)
    return {'total':len(services),'unknown':len(unknown),'unknown_pct':pct,'goal_pct':15,'scale_gate':'blocked' if pct>=15 else 'open',
            'layers':dict(collections.Counter(c['layer'] for c in cand)),'queue':cand}
def shingles(t): 
    t=re.sub(r'[^a-z0-9 ]','',t.lower()); w=t.split(); return {' '.join(w[i:i+2]) for i in range(len(w)-1)} or {t}
def minhash(t,n=32):
    return [min(int(hashlib.md5(f'{i}:{x}'.encode()).hexdigest()[:8],16) for x in shingles(t)) for i in range(n)]
def jaccard_est(a,b): return sum(x==y for x,y in zip(a,b))/len(a)
def filter_candidates(cands,services,threshold=0.55):
    existing=[(s['id'],minhash(s.get('name','')+' '+s.get('tagline',''))) for s in services]
    out=[]
    for c in cands:
        h=minhash(c.get('name','')+' '+c.get('tagline',''))
        best=max(((jaccard_est(h,e),i) for i,e in existing),default=(0,None))
        out.append({**c,'nearest':best[1],'similarity':round(best[0],3),'status':'duplicate-review' if best[0]>=threshold else 'candidate-review','autopublish':False})
    return out
SOURCES={'openrouter':'https://openrouter.ai/api/v1/models','hn':'https://hn.algolia.com/api/v1/search?query=free%20tier%20api&tags=story&hitsPerPage=20','hf':'https://huggingface.co/api/models?sort=downloads&direction=-1&limit=20','github-trending':'https://github.com/trending?since=weekly'}
def fetch_candidates(timeout=8):
    got={}
    for name,url in SOURCES.items():
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'FreeQuota-candidate-ingest/1.0'})
            raw=urllib.request.urlopen(req,timeout=timeout).read(200000).decode('utf-8','ignore')
            items=[]
            if name=='openrouter':
                for m in json.loads(raw).get('data',[])[:50]:
                    if ':free' in m.get('id',''): items.append({'name':m.get('name',m['id']),'tagline':'OpenRouter free model','source':name,'url':'https://openrouter.ai/'+m['id']})
            elif name=='hn':
                for h in json.loads(raw).get('hits',[]): items.append({'name':h.get('title',''),'tagline':'HN story','source':name,'url':h.get('url')})
            elif name=='hf':
                for m in json.loads(raw)[:20]: items.append({'name':m.get('id',''),'tagline':'HF model','source':name,'url':'https://huggingface.co/'+m.get('id','')})
            else:
                for repo in re.findall(r'href="/([\w.-]+/[\w.-]+)"',raw)[:40]: items.append({'name':repo,'tagline':'GitHub trending repo','source':name,'url':'https://github.com/'+repo})
            got[name]={'ok':True,'items':items}
        except Exception as e: got[name]={'ok':False,'error':type(e).__name__,'items':[]}
    return got
def hygiene():
    site=ROOT/'site'; checks={}
    idx=(site/'index.html').read_text(errors='ignore') if (site/'index.html').exists() else ''
    checks['todo_visible']=bool(re.search(r'\bTODO\b|lorem ipsum',idx,re.I))
    checks['turnstile_worker']='TURNSTILE_SECRET' in (ROOT/'worker/src/index.js').read_text()
    checks['turnstile_site_widget']='cf-turnstile' in idx
    import shutil, importlib.util
    checks['lychee_installed']=bool(shutil.which('lychee'))
    checks['datasketch_installed']=importlib.util.find_spec('datasketch') is not None
    checks['datasketch_fallback']='pure-python MinHash in this script'
    return checks
def main():
    services=load_services(); closure=card_closure(services)
    fetched=fetch_candidates(); cands=[i for v in fetched.values() for i in v['items'] if i.get('name')]
    report={'card_closure':{k:v for k,v in closure.items() if k!='queue'},'sources':{k:{'ok':v['ok'],'count':len(v['items']),'error':v.get('error')} for k,v in fetched.items()},
            'candidates':filter_candidates(cands,services),'hygiene':hygiene()}
    (ROOT/'data/card-unknown-closure.json').write_text(json.dumps(closure,indent=1))
    (ROOT/'data/candidate-ingest.json').write_text(json.dumps(report,indent=1))
    print(json.dumps({k:report[k] for k in ('card_closure','sources','hygiene')},indent=1)); print('candidates',len(report['candidates']))
if __name__=='__main__': main()
