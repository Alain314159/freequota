#!/usr/bin/env python3
"""Response3 A: static no-JS core, ES layer, card/over-limit states,
public dataset vs private engine, discrepancies/contradictions.
Generates only its own pages; never guesses unknown fields."""
import html, json, collections, datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from seo_head import seo_head
ROOT=pathlib.Path(__file__).resolve().parents[1]
CARD={False:("no card required","sin tarjeta"),True:("card required","tarjeta requerida"),None:("card not stated","tarjeta no consta")}
OVER={"stop":"stops","queue":"queues","degrade":"degrades","bill":"bills overage","unknown":"not stated"}
def esc(x): return html.escape(str(x or ""))
def card_state(v):
 if isinstance(v,str): v={"false":False,"true":True}.get(v.lower(),None)
 return CARD.get(v,CARD[None])
def over_state(s):
 v=s.get("over_limit_behavior")
 return OVER.get(v,"not stated") if v else "not stated"
def contradictions(rows,today=None):
 today=today or datetime.date.today(); out=[]
 for s in rows:
  if s.get("benchmark") and not s.get("benchmark_source_url"): out.append((s["id"],"benchmark without source"))
  exp=s.get("expires")
  if exp and exp not in ("never","unknown"):
   # Date inside descriptive expires text counts too ("New sign-ups
   # closed 2026-12-16; ... until 2027-01-15" is winding down, and a
   # passed end date beside has_free_tier is a contradiction).
   import re as _re
   for m in _re.finditer(r"20\d\d-\d\d-\d\d", str(exp)):
    try:
     d=datetime.date.fromisoformat(m.group(0))
    except ValueError:
     continue
    window=str(exp)[max(0,m.start()-45):m.end()+45].lower()
    bare = str(exp).strip() == m.group(0)
    if d<today and s.get("has_free_tier") and (bare or any(k in window for k in
        ("until","through","ends","closed","retired","expired","shutdown"))):
     out.append((s["id"],f"expired {m.group(0)} but has_free_tier"))
     break
  if s.get("has_free_tier") and s.get("service_status") in ("closed","winding_down"):
   out.append((s["id"],f"has_free_tier but service_status={s['service_status']}"))
  if s.get("has_free_tier") and s.get("offer_type") in ("trial_credit","one_time_package","paid_only"):
   out.append((s["id"],f"has_free_tier but offer_type={s['offer_type']}"))
  if s.get("has_free_tier") and not s.get("free_tier"): out.append((s["id"],"free tier claimed, quota empty"))
  if not s.get("source_url"): out.append((s["id"],"missing official source"))
 return out
SEO={('core','en'):('/core/','Static no-JavaScript core: every tracked service by category, card in 3 states, over-limit only when stated, verified date and official source.',(('en','/core/'),('es','/es/core/'))),
('core','es'):('/es/core/','Núcleo estático sin JavaScript: cada servicio por categoría, tarjeta en 3 estados, al agotar solo si consta, fecha y fuente oficial.',(('en','/core/'),('es','/es/core/'))),
('discrepancies','en'):('/discrepancies/','Discrepancies and contradictions published, not hidden: validator errors, open review warnings and internal contradictions with counts.',(('en','/discrepancies/'),('es','/es/discrepancias/'))),
('discrepancies','es'):('/es/discrepancias/','Discrepancias y contradicciones publicadas, no ocultas: errores del validador, avisos de revisión abiertos y contradicciones internas con conteos.',(('en','/discrepancies/'),('es','/es/discrepancias/'))),
('boundary','en'):('/data-boundary/','Data boundary: the public MIT dataset versus the private engine. What is published, what never is.',(('en','/data-boundary/'),('es','/es/limite-datos/'))),
('boundary','es'):('/es/limite-datos/','Límite de datos: el dataset público MIT frente al motor privado. Qué se publica y qué nunca.',(('en','/data-boundary/'),('es','/es/limite-datos/')))}
def page(title,lang,body,kind='core'):
 path,desc,alts=SEO[(kind,lang)]
 return f"<!doctype html><html lang='{lang}'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{esc(title)} · FreeQuota</title>{seo_head(title,desc,path,lang=lang,alternates=alts)}<link rel='stylesheet' href='/styles.css?v=29'></head><body><main>{body}</main><footer><a href='/'>FreeQuota</a> · <a href='/core/'>Core (no JS)</a> · <a href='/es/core/'>Núcleo ES</a> · <a href='/discrepancies/'>Discrepancies</a> · <a href='/data-boundary/'>Data boundary</a></footer></body></html>"
def core(rows,lang):
 es=lang=="es"; by=collections.defaultdict(list)
 for s in rows: by[s.get("category") or "other"].append(s)
 parts=[f"<h1>{'Núcleo estático sin JavaScript' if es else 'Static core — no JavaScript needed'}</h1>",
 f"<p>{len(rows)} {'servicios; tarjeta en 3 estados (sin tarjeta / requerida / no consta) y comportamiento al agotar cuota solo si consta; desconocido nunca se adivina.' if es else 'services; card in 3 states (no card / required / not stated) and over-limit behavior only when stated; unknown is never guessed.'}</p><nav>"]
 for c in sorted(by): parts.append(f"<a href='#{esc(c)}'>{esc(c)} ({len(by[c])})</a> · ")
 parts.append("</nav>")
 for c in sorted(by):
  parts.append(f"<h2 id='{esc(c)}'>{esc(c.replace('-',' '))}</h2><ul>")
  for s in sorted(by[c],key=lambda x:x["name"].lower()):
   card=card_state(s.get("card_required"))[1 if es else 0]
   parts.append(f"<li><a href='/services/{esc(s['id'])}/'><b>{esc(s['name'])}</b></a> — {esc(s.get('free_tier') or ('sin nivel gratuito' if es else 'no free tier'))} · {card} · {'al agotar' if es else 'over limit'}: {esc(over_state(s))} · {'verificado' if es else 'verified'} {esc(s.get('verified_at'))} · <a href='{esc(s.get('source_url'))}' rel='noopener'>{'fuente oficial' if es else 'official source'}</a></li>")
  parts.append("</ul>")
 return page("Núcleo" if es else "Core",lang,"".join(parts),kind="core")

_ES_RULES={"benchmark without source":"benchmark sin fuente","free tier claimed, quota empty":"nivel gratuito declarado, cuota vacía","missing official source":"sin fuente oficial","no-free-but-free-plan-text":"sin nivel gratuito pero el texto habla de plan gratuito","never-but-trial-text":"nunca vence pero el texto menciona prueba","free-but-trial-only-text":"gratuito pero el texto dice solo prueba","card-false-but-text-requires":"sin tarjeta pero el texto exige tarjeta","card-true-but-text-no-card":"tarjeta requerida pero el texto dice sin tarjeta","benchmark-without-source":"benchmark sin fuente","regions-without-source":"regiones sin fuente","expired-but-free":"vencido pero marcado gratuito","verified-in-future":"verificación en el futuro"}
def _es_line(w):
 # Translate validator/contradiction lines for the ES page; service ids,
 # field names and quoted evidence stay as verified (English source text).
 import re as _re
 w=str(w)
 for en,es in sorted(_ES_RULES.items(),key=lambda kv:-len(kv[0])):
  w=w.replace(en,es)
 subs=[(r"benchmark: no year in the text; benchmarks go stale silently without a date","benchmark: sin año en el texto; sin fecha caduca en silencio"),
 (r"duplicate url:","URL duplicada:"),(r"duplicate source_url:","source_url duplicada:"),
 (r"share ","comparten "),(r"null/missing:","nulo/ausente:"),(r"explicit null=","nulo explícito="),
 (r"missing=","ausente="),(r"singleton categories","categorías con un solo servicio"),
 (r"merge into a neighbour or grow them deliberately","fusionar con una vecina o hacerlas crecer a propósito"),
 (r"non-canonical free-text values","valores de texto libre no canónicos"),
 (r"url/source_url host differs on","el host de url/source_url difiere en"),
 (r"entries \(often docs vs pricing; review, not error\)","fichas (a menudo docs frente a precios; revisar, no es error)"),
 (r"free_models present but has_free_tier=false on","free_models presente pero has_free_tier=false en"),
 (r"models may be trial/one-time only -- check the wording","los modelos pueden ser solo de prueba/únicos: revisar el texto"),
 (r"dead-service risk: has_free_tier=true but own text mentions shutdown/discontinued/closed sign-ups on","riesgo de servicio muerto: has_free_tier=true pero su texto menciona cierre/descontinuado/registro cerrado en"),
 (r"re-verify each \(some mention a predecessor\)","reverificar cada uno (algunos mencionan un predecesor)"),
 (r"trial/one-time mention: has_free_tier=true but own text mentions trial/one-time credits on","mención de prueba/créditos únicos: has_free_tier=true pero su texto menciona prueba o créditos únicos en"),
 (r"often a recurring tier plus a one-time bonus -- review, not auto-error; explicit trial/one-time-only text is an error above","a menudo es nivel recurrente más bono único: revisar, no es error automático"),
 (r"changes: (\d+) change\(s\) dated after the service verified_at","cambios: \\1 cambio(s) con fecha posterior al verified_at del servicio"),
 (r"re-verify the entry or correct the change date","reverificar la ficha o corregir la fecha del cambio"),
 (r"verified_at: oldest","verified_at: el más antiguo"),(r"days ago","días atrás"),
 (r"expired (\S+) but has_free_tier","vencido el \\1 pero marcado gratuito")]
 for a,b in subs: w=_re.sub(a,b,w)
 return w
def discrepancies(rows,conflicts,lang="en"):
 # Derived fields (offer_type/service_status/api_free_tier) must be
 # present: raw dataset rows lack them, so contradictions that depend
 # on them were silently invisible.
 try:
  from export_dataset import enrich_derived as _enrich
  rows=[_enrich(dict(r)) for r in rows]
 except Exception:
  pass
 es=lang=="es"
 # Publish the full intra-service contradiction set (ia4a rules), not
 # only this page's narrower subset: a published 0 beside 37 known
 # contradictions is exactly the hiding this page exists to prevent.
 from ia4a import contradictions as _ia4a_contra
 contra=[(c["id"],f'{c["rule"]}: {c["evidence"]}')
         for s in rows for c in _ia4a_contra(s)]
 contra += [(i,r) for i,r in contradictions(rows)
            if (i,r) not in contra]
 counts=collections.Counter(str(s.get("card_required")) for s in rows)
 # Current rules, not a bare subset: run the real validator over the
 # dataset + change log and publish its error/warning counts. A zero
 # here means "no error under today's rules", never "no discrepancy
 # exists" -- review warnings (trial mentions, dead-service risk,
 # unknowns) are counted and shown alongside.
 import sys as _sys; _sys.path.insert(0,str(ROOT/"scripts"))
 from validate import validate as _validate
 _changes=json.loads((ROOT/"data/changes.json").read_text()) if (ROOT/"data/changes.json").exists() else []
 errors,warnings=_validate(rows,_changes)
 # Every validator warning is published, not a filtered subset.
 review=list(warnings)
 body=f"<h1>{'Discrepancias y contradicciones' if es else 'Discrepancies & contradictions'}</h1>"
 _total=len(conflicts)+len(errors)+len(review)+len(contra)
 body+=(f"<p><strong>{'Total publicado' if es else 'Published total'}: {_total}</strong> "
   f"({'conflictos + errores + avisos + contradicciones' if es else 'conflicts + errors + warnings + contradictions'}). "
   f"{'Conflictos publicados' if es else 'Published conflicts'}: {len(conflicts)}. "
   f"{'Errores con las reglas actuales del validador' if es else 'Errors under the current validator rules'}: {len(errors)} "
   f"({'de' if es else 'of'} {len(rows)} {'servicios' if es else 'services'}; "
   f"{'cero errores no significa cero discrepancias' if es else 'zero errors does not mean zero discrepancies'}). "
   f"{'Avisos de revisión abiertos' if es else 'Open review warnings'}: {len(review)}. "
   f"{'Contradicciones internas (reglas ia4a + esta página)' if es else 'Internal contradictions (ia4a + this page rules)'}: {len(contra)}. "
   f"{'Tarjeta' if es else 'Card'}: {'sin' if es else 'no'}={counts['False']}, {'con' if es else 'yes'}={counts['True']}, {'no consta' if es else 'not stated'}={counts['None']}.</p>")
 if errors: body+=f"<h2>{'Errores' if es else 'Errors'}</h2><ul>"+"".join(f"<li>{esc(_es_line(e) if es else e)}</li>" for e in errors[:100])+"</ul>"
 if review: body+=f"<h2>{'Avisos de revisión' if es else 'Review warnings'}</h2><ul>"+"".join(f"<li>{esc(_es_line(w) if es else w)}</li>" for w in review)+"</ul>"
 body+=f"<h2>{'Contradicciones internas' if es else 'Internal contradictions'}</h2><ul>"+"".join(f"<li><a href='/services/{esc(i)}/'>{esc(i)}</a>: {esc(_es_line(r) if es else r)}</li>" for i,r in contra[:200])+"</ul>"
 if conflicts: body+="<pre>"+esc(json.dumps(conflicts,indent=1)[:8000])+"</pre>"
 body+=f"<p>{'Nada se corrige en silencio: cada discrepancia queda publicada hasta resolverla con fuente oficial.' if es else 'Nothing is silently fixed: each discrepancy stays published until resolved with an official source.'}</p>"
 return page("Discrepancias" if es else "Discrepancies",lang,body,kind="discrepancies")
def boundary(lang="en"):
 es=lang=="es"
 body=("<h1>Límite de datos: público vs motor privado</h1><h2>Público (dataset CC BY 4.0, código MIT)</h2><p>Dataset de servicios, cuotas, tarjeta en 3 estados, al-agotar si consta, fecha y fuente oficial, historial de cambios aceptados, API/MCP de lectura.</p><h2>Privado (nunca publicado)</h2><p>Colas internas de revisión, señales sin verificar, secretos, analítica cruda, correos de suscriptores/dueños. El motor privado propone; solo lo verificado y aceptado entra al dataset público.</p>" if es else
 "<h1>Data boundary: public dataset vs private engine</h1><h2>Public (dataset CC BY 4.0, code MIT)</h2><p>Service dataset, quotas, 3-state card, over-limit when stated, verification date and official source, accepted-change history, read-only API/MCP.</p><h2>Private (never published)</h2><p>Internal review queues, unverified signals, secrets, raw analytics, subscriber/owner emails. The private engine proposes; only verified, accepted facts enter the public dataset.</p>")
 return page("Límite de datos" if es else "Data boundary",lang,body,kind="boundary")
def main():
 rows=json.loads((ROOT/"data/services.json").read_text())
 conflicts=json.loads((ROOT/"data/conflicts.json").read_text()) if (ROOT/"data/conflicts.json").exists() else []
 for path,content in [("site/core/index.html",core(rows,"en")),("site/es/core/index.html",core(rows,"es")),
  ("site/discrepancies/index.html",discrepancies(rows,conflicts,"en")),("site/es/discrepancias/index.html",discrepancies(rows,conflicts,"es")),
  ("site/data-boundary/index.html",boundary("en")),("site/es/limite-datos/index.html",boundary("es"))]:
  p=ROOT/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content)
 (ROOT/"data/CARD-OVERLIMIT-STATES.md").write_text("# Card & over-limit states\n\nCard: `false`=no card required, `true`=card required, `null`=not stated on official source (never guessed/inferred as fact; any inference must be labelled inferred).\n\nOver-limit (`over_limit_behavior`): `stop|queue|degrade|bill|unknown`; absent/null = not stated. Populate only from official source with date.\n")
 print(f"core {len(rows)} contradictions {len(contradictions(rows))} conflicts {len(conflicts)}")
if __name__=="__main__": main()
