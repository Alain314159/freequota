#!/usr/bin/env python3
"""IA3 B: verification debt, field-by-field audit, Transparency Report.
Existing: 3 rotating sponsors, Mi Stack account sync, free domain claim,
category-segmented newsletter. This adds the public audit layer over them.
Unknown stays unknown; debt is counted, never hidden."""
import json, html
from collections import Counter
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def load(p): return json.loads((ROOT/p).read_text())
def audit(services, today=None):
    today=today or date.today()
    fields=sorted({k for s in services for k in s})
    fa={}
    for f in fields:
        missing=sum(1 for s in services if s.get(f) in (None,"",[],{}))
        fa[f]={"present":len(services)-missing,"missing_or_unknown":missing,
               "coverage_pct":round(100*(len(services)-missing)/len(services),1) if services else 0}
    ages=[]
    for s in services:
        try: ages.append((today-date.fromisoformat(s["verified_at"])).days)
        except Exception: ages.append(9999)
    buckets={"0_30d":sum(a<=30 for a in ages),"31_90d":sum(30<a<=90 for a in ages),
             "91_180d":sum(90<a<=180 for a in ages),"over_180d":sum(a>180 for a in ages)}
    # debt score: age + key unknowns (card, expiry, paid_from, regions)
    debt=[]
    for s,a in zip(services,ages):
        u=sum(s.get(k) is None for k in ("card_required","expires","paid_from","regions"))
        debt.append({"id":s["id"],"age_days":a,"key_unknowns":u,"debt_score":a+30*u,
                     "verified_at":s.get("verified_at"),"source_url":s.get("source_url")})
    debt.sort(key=lambda x:-x["debt_score"])
    return {"generated":today.isoformat(),"services":len(services),
      "free_tier":sum(bool(s.get("has_free_tier")) for s in services),
      "card_unknown":fa.get("card_required",{}).get("missing_or_unknown"),
      "field_audit":fa,"freshness_buckets":buckets,
      "verification_debt_top50":debt[:50],
      "debt_total_score":sum(d["debt_score"] for d in debt),
      "products":{"sponsors":{"slots":3,"rotating":True,"price_usdt_30d":29,
                    "click_guarantee":50,"never_buys_ranking":True},
        "mi_stack":{"account_sync":True,"public_opt_in":True,"readme_card":True},
        "claim":{"free":True,"methods":["dns_txt","domain_email","badge_embed"],
                 "never_says_verified":True},
        "newsletter":{"segmented_by_category":True,"double_opt_in":True,
                      "zero_mail_empty_week":True}}}
def page(r,es=False):
    rows="".join(f"<tr><td>{html.escape(k)}</td><td>{v['present']}</td><td>{v['missing_or_unknown']}</td><td>{v['coverage_pct']}%</td></tr>" for k,v in r["field_audit"].items())
    debt="".join(f"<li>{html.escape(d['id'])} — {d['age_days']}d, {d['key_unknowns']} key unknowns</li>" for d in r["verification_debt_top50"][:10])
    t="Informe de transparencia" if es else "Transparency Report"
    return f"""<!doctype html><html lang="{'es' if es else 'en'}"><head><meta charset=utf-8><title>{t} — FreeQuota</title></head><body>
<h1>{t}</h1><p>{r['generated']} · {r['services']} services · {r['free_tier']} free tier · card unknown {r['card_unknown']}</p>
<p>Sponsors: 3 rotating slots, 29 USDT/30d, 50-click guarantee, payment never buys ranking. Mi Stack syncs with a passwordless account, public only opt-in. Claim is free by domain and never says verified. Newsletter is segmented by category, double opt-in, no mail on empty weeks.</p>
<h2>Verification debt</h2><p>Freshness {html.escape(str(r['freshness_buckets']))}; total debt score {r['debt_total_score']} (age days + 30 per key unknown).</p><ol>{debt}</ol>
<h2>Field-by-field audit</h2><table><tr><th>Field</th><th>Present</th><th>Missing/unknown</th><th>Coverage</th></tr>{rows}</table>
<p><a href="/data/ia3-b.json">JSON</a> · <a href="/transparency/">Transparency</a> · <a href="/sponsor/">Sponsor</a> · <a href="/claim/">Claim</a> · <a href="/newsletter/">Newsletter</a> · <a href="/account/">Mi Stack</a></p></body></html>"""
def main():
    r=audit(load("data/services.json"))
    (ROOT/"data/ia3-b.json").write_text(json.dumps(r,indent=1))
    (ROOT/"site/data").mkdir(parents=True,exist_ok=True)
    (ROOT/"site/data/ia3-b.json").write_text(json.dumps(r,indent=1))
    for p,es in [("site/transparency-report/index.html",False),("site/es/transparency-report/index.html",True)]:
        f=ROOT/p; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(page(r,es))
    print(r["services"],r["card_unknown"],r["freshness_buckets"])
if __name__=="__main__": main()
