"""Shadow vote trafilatura+selectolax: comparison only, zero authority."""
import re
def _fallback(html):
 return re.sub(r"<[^>]+>"," ",html)
def extract(html):
 votes={}
 try:
  import trafilatura;votes["trafilatura"]=trafilatura.extract(html) or ""
 except Exception:votes["trafilatura"]=""
 try:
  from selectolax.parser import HTMLParser;votes["selectolax"]=HTMLParser(html).body.text(separator=" ") if HTMLParser(html).body else ""
 except Exception:votes["selectolax"]=""
 if not any(votes.values()):votes["fallback"]=_fallback(html)
 toks={k:set(re.findall(r"[a-z0-9$%./-]+",v.lower())) for k,v in votes.items()}
 keys=list(toks);agree=1.0
 if len(keys)>1:
  a,b=toks[keys[0]],toks[keys[1]];agree=len(a&b)/max(1,len(a|b))
 return {"votes":{k:len(v) for k,v in votes.items()},"agreement":round(agree,4),"authority":"shadow-none","autopublish":False}
