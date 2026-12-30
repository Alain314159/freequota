#!/usr/bin/env python3
"""Response3 B: mutation, change classification, accuracy, budgets, claims,
separate qualities, 5-state geography, infra expansion, DuckDB-compatible SQL.
Honest unknowns; never blends quality dimensions into one score."""
import json, re, sqlite3, copy, sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent))
from seo_head import seo_head
from collections import Counter
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(n): return json.loads((ROOT/'data'/n).read_text())
def age_days(s,today=None):
    today=today or date.today()
    try: return (today-date.fromisoformat(s)).days
    except Exception: return None
def freshness(s,today=None):
    a=age_days(s,today)
    return None if a is None else round(100*0.5**(max(a,0)/90),1)
def geography(svc):
    r=(svc.get('regions') or '').strip()
    if not r: return 'unknown'
    low=r.lower()
    if 'available in' in low or 'countries/territories on' in low: return 'available_list_published'
    if any(x in low for x in ('restricted locations','bar accessing','prohibits use','not be located','naming cuba','embargoed countries')): return 'restricted_countries_named'
    if any(x in low for x in ('sanction','export-control','export control','ofac','embargo')): return 'sanctions_generic_no_list'
    if 'no supported-country list' in low: return 'no_list_published'
    return 'other_official_statement'
GEO_STATES=['available_list_published','restricted_countries_named','sanctions_generic_no_list','no_list_published','unknown','other_official_statement']
def classify_change(c):
    t=(c.get('summary') or '').lower()
    rules=[('correction',('__type_correction__',)),('closure',('closed','shutdown','discontinued','sunset')),('card',('card',)),('price',('price','$','paid from','cost')),('quota',('quota','limit','credits','requests','tokens')),('free_tier_status',('free tier','no longer free','now free')),('expiry',('expir','trial ends','ends on'))]
    kind='correction' if c.get('type')=='correction' else next((k for k,ws in rules[1:] if any(w in t for w in ws)),'other')
    severity='high' if kind in ('closure','free_tier_status','card') else 'medium' if kind in ('price','quota','expiry') else 'low'
    return {**c,'kind':kind,'severity':severity}
def lint_record(s):
    errs=[]
    if s.get('has_free_tier') and not s.get('free_tier'): errs.append('free_without_quota')
    if not s.get('source_url'): errs.append('missing_source')
    if age_days(s.get('verified_at','')) is None: errs.append('bad_verified_at')
    if s.get('card_required') not in (True,False,None): errs.append('bad_card')
    if s.get('benchmark') and not s.get('benchmark_source_url'): errs.append('benchmark_without_source')
    return errs
def mutation_report(services):
    muts=[]
    def run(name,fn):
        caught=0; total=0
        for s in services[:100]:
            m=copy.deepcopy(s); fn(m); total+=1
            if lint_record(m)!=lint_record(s): caught+=1
        muts.append({'mutation':name,'caught':caught,'total':total,'score':round(caught/total,3) if total else None})
    run('remove_source',lambda m:m.update(source_url=''))
    run('bad_card_value',lambda m:m.update(card_required='maybe'))
    run('bad_date',lambda m:m.update(verified_at='not-a-date'))
    run('free_without_quota',lambda m:m.update(has_free_tier=True,free_tier=''))
    run('benchmark_without_source',lambda m:m.update(benchmark='99',benchmark_source_url=''))
    return {'mutations':muts,'mean_score':round(sum(m['score'] for m in muts)/len(muts),3)}
def claims(s):
    out=[]
    for field in ('free_tier','card_required','expires','paid_from','regions'):
        if s.get(field) not in (None,''):
            out.append({'field':field,'value':s[field],'source_url':s.get('source_url'),'verified_at':s.get('verified_at'),'evidence_freshness':freshness(s.get('verified_at',''))})
    return out
def qualities(s):
    # Separate, never blended.
    return {'quota_present':bool(s.get('free_tier')),'model_benchmark':s.get('benchmark'),'benchmark_is_free_model':s.get('is_free_model_benchmarked'),'evidence_freshness':freshness(s.get('verified_at','')),'card_known':s.get('card_required') is not None,'geography_state':geography(s)}
INFRA=['hosting','database','auth','email','storage','queues','cms','maps','observability','error-tracking','feature-flags','forms','uptime','scheduling','secrets','security','testing','monitoring','payments','sms','analytics','workflow-automation','ai-infra']
def build():
    services=load('services.json'); changes=[classify_change(c) for c in load('changes.json')]
    geo=Counter(geography(s) for s in services)
    ages=[age_days(s.get('verified_at','')) for s in services]; ages=[a for a in ages if a is not None]
    buckets=Counter('0-30' if a<=30 else '31-90' if a<=90 else '91-180' if a<=180 else '180+' for a in ages)
    cats=Counter(s['category'] for s in services)
    # Provider budget: minutes to reverify, by evidence difficulty; $0 infra.
    budget=[]
    for s in services:
        mins=6+(4 if s.get('card_required') is None else 0)+(3 if not s.get('regions') else 0)+(2 if s.get('benchmark') else 0)
        budget.append({'id':s['id'],'reverify_minutes':mins,'due_in_days':max(0,90-(age_days(s.get('verified_at','')) or 90))})
    total_min=sum(b['reverify_minutes'] for b in budget)
    data={'generated_for':'response3-b','generated_at':date.today().isoformat(),'services':len(services),'mutation':mutation_report(services),
      'changes_classified':{'total':len(changes),'by_kind':dict(Counter(c['kind'] for c in changes)),'by_severity':dict(Counter(c['severity'] for c in changes)),'items':changes},
      'accuracy_history':{'verified_changes':len(changes),'corrections':sum(1 for c in changes if c['kind']=='correction'),'note':'Corrections are published, not hidden; audit samples in data/AUDIT-DATA-ACCURACY.md'},
      'geography_states':{k:geo.get(k,0) for k in GEO_STATES},
      'degradation_freshness_buckets':dict(buckets),
      'provider_budget':{'total_reverify_minutes':total_min,'total_reverify_hours':round(total_min/60,1),'infra_cost_usd':0,'maintenance_note':'Cloudflare free tier + GitHub Actions; cost is agent/human minutes, not cash','items':sorted(budget,key=lambda x:x['due_in_days'])[:50]},
      'infra_expansion':{'infra_services':sum(cats[c] for c in INFRA),'by_category':{c:cats.get(c,0) for c in INFRA},'thin_categories':[c for c in INFRA if cats.get(c,0)<5]},
      'separate_qualities_example':{s['id']:qualities(s) for s in services[:5]},
      'individual_claims_example':{s['id']:claims(s) for s in services[:5]},
      'duckdb':duckdb_verify(services)}
    (ROOT/'data'/'response3-b.json').write_text(json.dumps(data,indent=1,ensure_ascii=False))
    page(data)
    return data
def duckdb_verify(services):
    sql="SELECT category, COUNT(*) n, SUM(CASE WHEN card_required IS NULL THEN 1 ELSE 0 END) card_unknown FROM services GROUP BY category ORDER BY n DESC LIMIT 5"
    try:
        import duckdb; con=duckdb.connect(); con.execute("CREATE TABLE services(category VARCHAR, card_required BOOLEAN)")
        con.executemany("INSERT INTO services VALUES (?,?)",[(s['category'],s.get('card_required')) for s in services])
        rows=con.execute(sql).fetchall(); engine='duckdb'
    except Exception as e:
        con=sqlite3.connect(':memory:'); con.execute("CREATE TABLE services(category TEXT, card_required INTEGER)")
        con.executemany("INSERT INTO services VALUES (?,?)",[(s['category'],None if s.get('card_required') is None else int(s['card_required'])) for s in services])
        rows=con.execute(sql).fetchall(); engine=f'sqlite-fallback (duckdb unavailable: {type(e).__name__})'
    return {'engine':engine,'sql':sql,'top_categories':[{'category':r[0],'n':r[1],'card_unknown':r[2]} for r in rows]}
GEO_LABELS={'available_list_published':('Supported-country list published','Lista de países admitidos publicada'),
 'restricted_countries_named':('Restricted countries named','Países restringidos nombrados'),
 'sanctions_generic_no_list':('Generic sanctions/export note, no list','Nota genérica de sanciones/exportación, sin lista'),
 'no_list_published':('No supported-country list published','Sin lista de países admitidos publicada'),
 'unknown':('Unknown (official page silent)','Desconocido (la página oficial no dice nada)'),
 'other_official_statement':('Other official statement','Otra declaración oficial')}
def page(d):
    for path,title,lang in [('site/quality/index.html','Quality, accuracy and geography','en'),('site/es/calidad/index.html','Calidad, precisión y geografía','es')]:
        es=lang=='es'; p=ROOT/path; p.parent.mkdir(parents=True,exist_ok=True)
        geo=''.join(f"<li>{GEO_LABELS.get(k,(k,k))[1 if es else 0]}: {v}</li>" for k,v in d['geography_states'].items())
        nav=(f"<nav><a href='/{'es/' if es else ''}'>FreeQuota</a> · "
             f"<a href='/quality/'>EN</a> · <a href='/es/calidad/'>ES</a> · "
             f"<a href='/{'es/' if es else ''}transparency/'>{'Transparencia' if es else 'Transparency'}</a></nav>")
        if es:
            body=(f"<p>{d['services']} servicios. Puntuación de mutación {d['mutation']['mean_score']}; "
              f"cambios clasificados {d['changes_classified']['total']}; correcciones publicadas "
              f"{d['accuracy_history']['corrections']}.</p><h2>Estados de geografía</h2><ul>{geo}</ul>"
              f"<p>Las calidades van separadas, nunca mezcladas en una nota única. Presupuesto de "
              f"reverificación: {d['provider_budget']['total_reverify_hours']} horas, infraestructura 0 USD. "
              f"La comprobación SQL de categorías se ejecuta al generar esta página.</p>")
        else:
            body=(f"<p>{d['services']} services. Mutation score {d['mutation']['mean_score']}; "
              f"changes classified {d['changes_classified']['total']}; corrections published "
              f"{d['accuracy_history']['corrections']}.</p><h2>Geography states</h2><ul>{geo}</ul>"
              f"<p>Qualities are separate, never blended. Reverify budget "
              f"{d['provider_budget']['total_reverify_hours']} hours, infra $0. "
              f"The category SQL cross-check runs when this page is generated.</p>")
        _desc=(f"{d['services']} servicios: calidades separadas, estados de geografía, correcciones publicadas y presupuesto de reverificación. Nunca una nota única mezclada." if es else f"{d['services']} services: separate qualities, geography states, published corrections and reverify budget. Never one blended score.")
        _head=seo_head(title,_desc,'/es/calidad/' if es else '/quality/',lang=lang,alternates=(('en','/quality/'),('es','/es/calidad/')))
        p.write_text(f"<!doctype html><html lang='{lang}'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{title} — FreeQuota</title>{_head}<link rel='stylesheet' href='/styles.css?v=33'></head><body><main>{nav}<h1>{title}</h1>{body}<p><a href='/data/response3-b.json'>{'Datos JSON' if es else 'Data JSON'}</a></p></main></body></html>")
    # expose json under site/data
    q=ROOT/'site'/'data'/'response3-b.json'; q.parent.mkdir(exist_ok=True); q.write_text((ROOT/'data'/'response3-b.json').read_text())
if __name__=='__main__':
    d=build(); print(d['mutation'],d['geography_states'],d['duckdb']['engine'])
