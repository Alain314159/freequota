#!/usr/bin/env python3
"""History/changelog evidence, JSON feed, PR diff, Save Page Now.

Accepted = data/changes.json entries with type != flagged (verified,
published). Never archives or publishes pending flags.
"""
import argparse, json, pathlib, subprocess, urllib.parse, urllib.request
ROOT=pathlib.Path(__file__).resolve().parent.parent
SITE="https://freequota.pages.dev"; REPO="https://github.com/Alain314159/freequota"
def load(p,d): 
 p=ROOT/p; return json.loads(p.read_text()) if p.exists() else d
def accepted(changes): return [c for c in changes if c.get("type")!="flagged"]
def text_fragment(url,quote):
 if not url or not quote: return url
 return url.split("#")[0]+"#:~:text="+urllib.parse.quote(quote.strip()[:120])
def evidence(c):
 return {"source_url":c.get("source_url"),"evidence_url":text_fragment(c.get("source_url"),c.get("quote") or c.get("evidence_quote")),
 "archive_url":c.get("archive_url"),"quote":c.get("quote") or c.get("evidence_quote"),
 "before":c.get("before"),"after":c.get("after")}
def git_history(limit=200):
 out=subprocess.run(["git","log",f"-{limit}","--date=short","--pretty=format:%H%x09%ad%x09%s","--","data/services.json","data/changes.json"],cwd=ROOT,capture_output=True,text=True).stdout
 rows=[]
 for line in out.splitlines():
  h,d,s=line.split("\t",2); rows.append({"commit":h,"date":d,"subject":s,"url":f"{REPO}/commit/{h}"})
 return rows
def build():
 changes=accepted(load("data/changes.json",[])); conflicts=load("data/conflicts.json",[])
 hist={"generated_from":"data/changes.json + git log data/services.json data/changes.json",
  "changes":[{**c,"evidence":evidence(c)} for c in sorted(changes,key=lambda c:c.get("date",""),reverse=True)],
  "conflicts":conflicts,"git":git_history()}
 (ROOT/"data/history.json").write_text(json.dumps(hist,indent=2,ensure_ascii=False)+"\n")
 feed={"version":"https://jsonfeed.org/version/1.1","title":"FreeQuota verified free-tier changes",
  "home_page_url":SITE+"/changes/","feed_url":SITE+"/feed.json",
  "items":[{"id":f"{c.get('date')}-{c.get('service_id') or c.get('service')}-{i}",
   "url":f"{SITE}/services/{c['service_id']}/#history" if c.get("service_id") else SITE+"/changes/",
   "title":f"{c.get('service')}: verified change","content_text":c.get("summary") or "",
   "date_published":(c.get("date") or "")+"T00:00:00Z",
   "external_url":evidence(c)["evidence_url"]} for i,c in enumerate(hist["changes"])]}
 (ROOT/"site/feed.json").write_text(json.dumps(feed,indent=2,ensure_ascii=False)+"\n")
 return hist
def pr_body():
 q=load("data/review-queue.json",{}); diff=subprocess.run(["git","diff","--stat","--","data/services.json","data/changes.json"],cwd=ROOT,capture_output=True,text=True).stdout
 lines=["## Verified-change review (automatic diff, human approval required)","","No autopublish: merge only after checking official evidence. Veto fields price/limit/card/closure need explicit review.","",
  f"Queue: {len(q.get('queue',[]))} high/medium, {len(q.get('mismatch_queue',[]))} mismatch, {len(q.get('health',[]))} health.","","```",diff or "no data diff yet","```"]
 for e in (q.get("queue",[])+q.get("mismatch_queue",[]))[:50]:
  lines.append(f"- {e.get('service_id') or e.get('service') or e.get('id')}: {e.get('summary') or e.get('reason') or e.get('signal') or ''} veto={e.get('veto',False)}")
 return "\n".join(lines)+"\n"
def save_page_now(apply=False,limit=5):
 changes=load("data/changes.json",[]); todo=[c for c in accepted(changes) if c.get("source_url") and not c.get("archive_url")][:limit]
 done=[]
 for c in todo:
  url="https://web.archive.org/save/"+c["source_url"]
  if apply:
   req=urllib.request.Request(url,headers={"User-Agent":"FreeQuota zorvanx archive accepted changes"})
   with urllib.request.urlopen(req,timeout=60) as r: c["archive_url"]=r.geturl()
   done.append(c["archive_url"])
  else: done.append(url)
 if apply and done: (ROOT/"data/changes.json").write_text(json.dumps(changes,indent=2,ensure_ascii=False)+"\n")
 return done
if __name__=="__main__":
 ap=argparse.ArgumentParser(); ap.add_argument("cmd",choices=["build","pr-body","save-page-now","pr-create"])
 ap.add_argument("--apply",action="store_true"); ap.add_argument("--limit",type=int,default=5); a=ap.parse_args()
 if a.cmd=="build": h=build(); print(len(h["changes"]),len(h["git"]),len(h["conflicts"]))
 elif a.cmd=="pr-body": print(pr_body())
 elif a.cmd=="save-page-now": print("\n".join(save_page_now(a.apply,a.limit)))
 else:
  body=pr_body(); pathlib.Path("/tmp/fq-pr.md").write_text(body)
  print(subprocess.run(["gh","pr","create","--title","FreeQuota verified changes review","--body-file","/tmp/fq-pr.md"],cwd=ROOT,capture_output=True,text=True).stdout)
