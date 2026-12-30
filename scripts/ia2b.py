#!/usr/bin/env python3
"""IA2 B: review classes, secondary routes for card-unknown, volume tiers, tooling verdict, 30-day order."""
import json, collections, pathlib, shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(p,d):
    try: return json.loads((ROOT/p).read_text())
    except Exception: return d
def build():
    services=load('data/services.json',[]); rows=services if isinstance(services,list) else services.get('services',[])
    unknown=[r for r in rows if r.get('card_required') is None]
    queue=load('data/review-queue.json',{})
    classes={
      'A-veto':{'rule':'price/limit/card/closure/free/trial: human review, never autopublish','sla_hours':24},
      'B-mismatch':{'rule':'published vs official mismatch: evidence before/after, separate queue','sla_hours':72},
      'C-health':{'rule':'fetch/coverage health: retry secondary route, no data change','sla_hours':168},
      'D-noise':{'rule':'proven noise only: shadow vote may discard, sampled audit 10%','sla_hours':None}}
    routes=[]
    for r in sorted(unknown,key=lambda x:(x.get('category',''),x.get('name',''))):
        routes.append({'id':r.get('id'),'name':r.get('name'),'category':r.get('category'),'access_type':r.get('access_type'),
          'primary':r.get('source_url'),'secondary':['official docs/billing page','official help/FAQ search: payment method required','official signup terms (no account creation)','official changelog/status'],
          'accept':'explicit official quote only; inferred marked inferred, never card_required','state':'unknown'})
    cats=collections.Counter(r.get('category') for r in unknown)
    tiers=[{'tier':'high','min_unknown_in_category':20,'batch_per_day':20,'categories':[c for c,n in cats.items() if n>=20]},
           {'tier':'medium','min_unknown_in_category':8,'batch_per_day':10,'categories':[c for c,n in cats.items() if 8<=n<20]},
           {'tier':'low','min_unknown_in_category':0,'batch_per_day':5,'categories':[c for c,n in cats.items() if n<8]}]
    worker_pkg=load('worker/package.json',{})
    tooling={'hono':{'present':bool(worker_pkg.get('dependencies',{}).get('hono')),'verdict':'not adopted: worker is vanilla modules, adding Hono is migration without measured routing pain; revisit if routes >40 or middleware duplication >3'},
             'ruff':{'present':bool(shutil.which('ruff')),'verdict':'adopt as CI lint only when pinned; not installed in this env, do not claim green until CI runs it'}}
    plan=[{'days':'1-7','theme':'hygiene','exit':'linter/publish gate green, broken links 0, queue classes A-D applied'},
          {'days':'8-14','theme':'indexation','exit':'sitemaps/hreflang/IndexNow verified live, thin pages noindex'},
          {'days':'15-21','theme':'quality','exit':'card unknown <15% explicit-or-inferred-marked, mismatch queue halved'},
          {'days':'22-30','theme':'traffic','exit':'weekly report/newsletter/widget live, north metric weekly outbound-click visitors measured'}]
    return {'total':len(rows),'card_unknown':len(unknown),'card_unknown_pct':round(100*len(unknown)/max(1,len(rows)),1),
      'review_classes':classes,'queue_counts':{k:len(queue.get(k,[])) for k in ('queue','mismatch_queue','health')},
      'secondary_routes':routes,'volume_tiers':tiers,'tooling':tooling,'plan_30d':plan}
if __name__=='__main__':
    out=build(); (ROOT/'data/ia2b-plan.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
    md=['# IA2 B — clases, rutas secundarias, tiers, herramientas, orden 30 días','',
        f"Card unknown: {out['card_unknown']}/{out['total']} ({out['card_unknown_pct']}%). Rutas secundarias generadas para todos, estado unknown honesto.",'',
        '## Clases de revisión']+[f"- {k}: {v['rule']} (SLA {v['sla_hours']}h)" for k,v in out['review_classes'].items()]+['','## Tiers de volumen']+[f"- {t['tier']}: {t['batch_per_day']}/día, categorías {', '.join(t['categories']) or '—'}" for t in out['volume_tiers']]+['','## Hono / Ruff',f"- Hono presente: {out['tooling']['hono']['present']}. {out['tooling']['hono']['verdict']}",f"- Ruff presente: {out['tooling']['ruff']['present']}. {out['tooling']['ruff']['verdict']}",'','## Orden 30 días']+[f"- Días {p['days']} {p['theme']}: {p['exit']}" for p in out['plan_30d']]
    (ROOT/'data/IA2B-PLAN.md').write_text('\n'.join(md)+'\n'); print(out['card_unknown'],out['queue_counts'])
