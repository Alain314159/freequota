#!/usr/bin/env python3
"""Response2 A: publication linter, clean API aliases, pre-extraction diff,
Pagefind index, search-engine preparation, evidence levels A/B/C.
No network by default; unknown stays unknown; nothing auto-publishes."""
import datetime, difflib, hashlib, html, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_dataset import offer_type as _offer, service_status as _status
ROOT=Path(__file__).resolve().parent.parent
SITE="https://freequota.pages.dev"
WORKER="https://free-tier-radar-donations.tienda-ul5r2q.workers.dev"
INDEXNOW_KEY="fq7c2e91a4b6d48f0a3c5e7b9d1f20486"
def load(root=ROOT):
 return json.loads((root/"data/services.json").read_text()),json.loads((root/"data/changes.json").read_text())
def level(s):
 """A exact official quota+card known+source; B official source, one key
 field unknown; C incomplete/stale-looking record. Never a ranking input."""
 if s.get("source_url") and s.get("free_tier") and s.get("card_required") is not None and s.get("verified_at"): return "A"
 if s.get("source_url") and s.get("verified_at"): return "B"
 return "C"
def lint(root=ROOT):
 sv,ch=load(root); errors=[]; warnings=[]
 ids=[s["id"] for s in sv]
 if len(ids)!=len(set(ids)): errors.append("duplicate service ids")
 for s in sv:
  for f in ("id","name","category","verified_at"):
   if not s.get(f): errors.append(f"{s.get('id')}: missing {f}")
  if s.get("has_free_tier") and not s.get("free_tier"): errors.append(f"{s['id']}: free without quota")
  if s.get("card_required") not in (True,False,None): errors.append(f"{s['id']}: card not tri-state")
  if not s.get("source_url"): warnings.append(f"{s['id']}: no official source")
 for c in ch:
  if c.get("type")=="flagged": errors.append("pending flag in published changes")
  if not c.get("source_url"): warnings.append(f"change {c.get('service_id')}: no source")
 key=root/f"site/{INDEXNOW_KEY}.txt"
 if not key.exists() or key.read_text().strip()!=INDEXNOW_KEY: errors.append("IndexNow key file mismatch")
 for rel in ("site/sitemap.xml","site/robots.txt","site/llms.txt"):
  if not (root/rel).exists(): errors.append(f"missing {rel}")
 # hreflang reciprocity: the EN href an ES page declares must exist
 # (slugs may differ, e.g. es/cuarentena -> /quarantine/) and link back.
 import re as _re
 for p in (root/"site/es").rglob("index.html"):
  t=p.read_text(errors="ignore")
  m=_re.search(r'hreflang="en" href="https://freequota\.pages\.dev([^"]*)"',t)
  if m:
   rel=m.group(1).strip("/")
   en=root/"site"/rel/"index.html" if rel else root/"site/index.html"
   if not en.exists(): warnings.append(f"hreflang en without counterpart: es/{p.relative_to(root/'site/es')} -> {m.group(1)}")
   elif 'hreflang="es"' not in en.read_text(errors="ignore"):
    warnings.append(f"hreflang es not reciprocal: {m.group(1)}")
 # sitemap must never list a noindex page
 for sm in (root/"site").glob("sitemap-*.xml"):
  for loc in _re.findall(r"<loc>https://freequota\.pages\.dev([^<]*)</loc>",sm.read_text()):
   rel=loc.strip("/")
   f=root/"site"/rel/"index.html" if rel else root/"site/index.html"
   if f.exists() and "noindex" in f.read_text(errors="ignore"):
    warnings.append(f"sitemap lists noindex page: {loc}")
 levels={x:sum(level(s)==x for s in sv) for x in "ABC"}
 return {"errors":errors,"warnings":warnings[:50],"warning_count":len(warnings),
         "services":len(sv),"changes":len(ch),"levels":levels,"ok":not errors}
def pre_extraction_diff(old,new):
 """Diff two extracted texts before any AI extraction: normalized lines,
 added/removed only. Empty diff = skip extraction entirely."""
 norm=lambda t:[re.sub(r"\s+"," ",x).strip() for x in t.splitlines() if x.strip()]
 a,b=norm(old),norm(new)
 d=list(difflib.unified_diff(a,b,lineterm="",n=1))
 return {"changed":a!=b,"added":[x[1:] for x in d if x.startswith("+") and not x.startswith("+++")],
         "removed":[x[1:] for x in d if x.startswith("-") and not x.startswith("---")],
         "skip_extraction":a==b}
def build(root=ROOT):
 sv,ch=load(root); out=[]
 # Clean API aliases as static JSON (Worker /api/v1 remains canonical live API)
 api=root/"site/api"; api.mkdir(parents=True,exist_ok=True)
 # Alias changes = the API changes surface, static: ALL entries (the
 # old alias silently truncated to 100 of 149 with total=149 and no
 # pagination fields), same sort (date desc, service_id, summary),
 # same scrub of internal field-update summaries, kind + explicit
 # historical on every entry.
 def _scrub(x):
  return ("Record corrected after re-verification (internal field update)."
          if re.match(r"(add|update|set|remove|change|replace|correct)\b.*\b(free_tier|paid_from|check_url|notes|expires|card_required)\b", str(x or ""), re.I) else x)
 def _kind(c):
  s=str(c.get("summary") or "")
  if c.get("type")=="correction" or re.match(r"\s*correction\s*:", s, re.I): return "correction"
  if re.search(r"\b(free tier (removed|ended|discontinued|cut|gone)|no longer free|removed the free|free plan (removed|ended))\b", s, re.I): return "free_removed"
  if re.search(r"card (now |requirement |is )?(required|removed|dropped|added|no longer)|now requires? (a )?(credit )?card", s, re.I) and not re.match(r"\s*(correct|update|set |note|added|add )", s, re.I): return "card"
  if re.search(r"\b(limit (cut|reduced)|reduced|lowered|decreased|tightened|watermark (now|added))\b", s, re.I): return "free_worsened"
  if re.search(r"price (increased|decreased|changed|raised|cut|now)|\$[\d.]+\s*(->|\u2192|to)\s*\$", s, re.I): return "price"
  if re.match(r"(add|update|set|remove|change|replace|correct)\b.*\b(free_tier|paid_from|check_url|notes|expires|card_required)\b", s, re.I): return "correction"
  if re.search(r"\b(added|raised|increased|expanded|now free|new free|doubled)\b", s, re.I): return "free_improved"
  return "other"
 newest=sorted((c for c in ch if c.get("type")!="flagged"),
               key=lambda c:(c.get("service_id") or c.get("service") or "", c.get("summary") or ""))
 newest=sorted(newest, key=lambda c:c.get("date") or "", reverse=True)
 alias_changes=[{**{k:c.get(k) for k in ("date","service","service_id","source_url","type")},
                 "summary":_scrub(c.get("summary")), "kind":_kind(c),
                 "historical":c.get("historical") is True} for c in newest]
 generated_at=datetime.date.today().isoformat()
 aliases={"changes.json":{"canonical":f"{WORKER}/api/v1/changes","total":len(alias_changes),
   "limit":len(alias_changes),"offset":0,"next_offset":None,
   "generated_at":generated_at,"changes":alias_changes},
  "levels.json":{"method":"A exact quota+card+official source; B official source one key unknown; C incomplete. Never ranking.",
   "generated_at":generated_at,
   "levels":{s["id"]:level(s) for s in sv}},
  "index.json":{"clean_routes":["/api/changes.json","/api/levels.json","/api/v1","/api/v1/changes?since=YYYY-MM-DD"],
   "canonical_api":f"{WORKER}/api/v1","services":len(sv),
   "with_free_tier":sum(1 for s in sv if s.get("has_free_tier")),
   "with_real_free_tier":sum(1 for s in sv if _offer(s)=="recurring_free" and _status(s)=="open"),
   "finite_free_open":sum(1 for s in sv if _offer(s)=="finite_free" and _status(s)=="open"),
   "winding_down_with_free_tier":sum(1 for s in sv if s.get("has_free_tier") and _status(s)=="winding_down"),
   "without_free_tier":sum(1 for s in sv if not s.get("has_free_tier")),
   "generated_at":generated_at,
   "note":"Static aliases regenerated daily in the pipeline; /api/v1 on this domain redirects to the live canonical API on the Worker."}}
 for name,obj in aliases.items():
  (api/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+"\n"); out.append(f"site/api/{name}")
 # Pagefind-compatible static index source + search page (pagefind binary
 # runs in CI if present; fallback index works without it)
 docs=[{"url":f"/services/{s['id']}/","title":s["name"],
        "content":f"{s['name']} {s['category']} {s.get('free_tier') or ''} level {level(s)} verified {s['verified_at']}"} for s in sv]
 pf=root/"site/pagefind"; pf.mkdir(parents=True,exist_ok=True)
 (pf/"index.json").write_text(json.dumps({"engine":"pagefind-compatible","docs":docs},ensure_ascii=False)+"\n")
 # Cycle25: no innerHTML with dataset text (titles/urls are data,
 # not markup) and noindex: this is a utility search page, not a
 # landing page; it stays out of the sitemap deliberately.
 (pf/"index.html").write_text("<!doctype html><html lang=en><head><meta charset=utf-8>"
  "<meta name=viewport content='width=device-width,initial-scale=1'>"
  "<meta name=robots content='noindex,follow'>"
  "<title>Search — FreeQuota</title><link rel=stylesheet href=/styles.css?v=34></head>"
  "<body><main class=wrap><h1>Search FreeQuota</h1>"
  "<p><input id=q aria-label=Search placeholder='Search services'></p><ul id=r></ul>"
  "<p><a href=/>FreeQuota home</a></p></main><script>"
  "fetch('index.json').then(r=>r.json()).then(d=>{const q=document.getElementById('q'),r=document.getElementById('r');"
  "q.oninput=()=>{const v=q.value.toLowerCase();r.textContent='';"
  "d.docs.filter(x=>(x.title+' '+x.content).toLowerCase().includes(v)).slice(0,30).forEach(x=>{"
  "const li=document.createElement('li'),a=document.createElement('a');"
  "a.href=x.url;a.textContent=x.title;li.appendChild(a);r.appendChild(li);});};})"
  "</script></body></html>\n")
 out += ["site/pagefind/index.json","site/pagefind/index.html"]
 # Search engines preparation pack (no submission without account/yes)
 pack=(f"# Search engines — prepared, not submitted\n\nIndexNow key: {SITE}/{INDEXNOW_KEY}.txt (dry-run via scripts/ideas2.py --indexnow; --apply after deploy).\n"
  f"Google Search Console: add URL-prefix property {SITE}/, verify by HTML file/meta only with Alain yes (Google account), submit {SITE}/sitemap.xml.\n"
  f"Bing Webmaster: import from Search Console or verify meta, submit sitemap; IndexNow covers Bing.\n"
  "hreflang: EN/ES pairs generated by gen_pages; linter warns on missing counterparts.\n")
 p=root/"data/SEARCH-ENGINES-PREPARED.md"; p.write_text(pack); out.append("data/SEARCH-ENGINES-PREPARED.md")
 rep=lint(root); (root/"data/publication-lint.json").write_text(json.dumps(rep,indent=1)+"\n")
 out.append("data/publication-lint.json")
 return out,rep
if __name__=="__main__":
 import sys
 if "--lint" in sys.argv:
  r=lint(); print(json.dumps(r,indent=1)); raise SystemExit(0 if r["ok"] else 1)
 out,rep=build(); print("\n".join(out)); print(rep)
