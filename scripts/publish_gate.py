"""Publish Gate: complete pre-publish checks, no autopublish authority."""
import json,pathlib,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(p,d):
 try:return json.loads((ROOT/p).read_text())
 except Exception:return d
def gate():
 checks=[]
 def add(name,ok,detail):checks.append({"name":name,"ok":bool(ok),"detail":detail})
 services=load("data/services.json",[]); changes=load("data/changes.json",[]); queue=load("data/review-queue.json",{})
 add("dataset_nonempty",len(services)>=100,f"{len(services)} services")
 add("official_source_all",all(s.get("source_url") and s.get("verified_at") for s in services),"source+verified_at")
 add("card_unknown_honest",all(s.get("card_required") in (True,False,None) for s in services),"true/false/null only")
 add("changes_evidence",all(c.get("source_url") for c in changes if c.get("type")!="flagged"),f"{len(changes)} changes")
 add("queue_no_autopublish",queue.get("autopublish") in (False,None) and all(x.get("autopublish") in (False,None) for x in queue.get("queue",[])),"human review")
 add("veto_marked",all("veto" in x for x in queue.get("queue",[])),"price/limit/card/closure veto")
 for p in ["site/index.html","site/privacy/index.html","site/es/privacy/index.html","site/sitemap.xml","site/llms.txt"]:
  add("exists:"+p,(ROOT/p).exists(),p)
 txt=(ROOT/"site/sponsor/index.html").read_text(errors="ignore") if (ROOT/"site/sponsor/index.html").exists() else ""
 add("sponsor_no_ranking_sale","never" in txt.lower() and "rank" in txt.lower(),"never-sell list")
 return {"ok":all(c["ok"] for c in checks),"checks":checks,"autopublish":False}
if __name__=="__main__":
 r=gate();print(json.dumps(r,indent=2));sys.exit(0 if r["ok"] else 1)
