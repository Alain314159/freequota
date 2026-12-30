#!/usr/bin/env python3
"""Ideas2 A: search landing pages, transparency+donation goal, data
journalism draft, IndexNow, dataset mirror manifest. Honest numbers only
from data/services.json + data/changes.json; unknown stays unknown."""
import datetime, hashlib, html, json, re, sys, urllib.request
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from seo_head import seo_head
from export_dataset import offer_type as _offer, service_status as _status
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SITE = "https://freequota.pages.dev"
INDEXNOW_KEY = "fq7c2e91a4b6d48f0a3c5e7b9d1f20486"
def _real(s): return _offer(s)=="recurring_free" and _status(s)=="open"
QUERIES = [("free-llm-api-no-credit-card","Free LLM APIs with no credit card",lambda s:s["category"]=="llm-api" and _real(s) and s["card_required"] is False),
("free-ai-coding-tools","Free AI coding tools",lambda s:s["category"]=="ai-coding" and _real(s)),
("free-tier-no-card","Free tiers that need no card",lambda s:_real(s) and s["card_required"] is False),
("free-image-generation","Free image generation",lambda s:"image" in s["category"] and _real(s)),
("free-hosting-database","Free hosting and databases",lambda s:s["category"] in("hosting","database","backend") and _real(s))]
def expired(s):
    text=" ".join(str(s.get(k) or "") for k in ("free_tier","expires","notes")).lower()
    today=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return any(d<today for d in re.findall(r"20\d\d-\d\d-\d\d",text)) and any(w in text for w in ("through","until","retired","winding down","ends","expired"))
def load():
    return json.loads((ROOT/"data/services.json").read_text())
def stats(sv):
    return {"services":len(sv),"free":sum(_offer(s)=="recurring_free" and _status(s)=="open" for s in sv),
      "no_card":sum(s["card_required"] is False for s in sv),
      "card_unknown":sum(s["card_required"] is None for s in sv),
      "verified_through":max(s["verified_at"] for s in sv)}
def page(title,body,lang="en",path="/",description="",alternates=()):
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
      f'<meta name="viewport" content="width=device-width,initial-scale=1">'
      f'<title>{html.escape(title)} — FreeQuota</title>'
      + seo_head(title, description or title, path, lang=lang,
                 alternates=alternates)
      + f'<link rel="stylesheet" href="/styles.css?v=33"></head><body>'
      f'<nav><a href="/">FreeQuota</a></nav><h1>{html.escape(title)}</h1>{body}'
      f'<footer>Verified against official pages · signed zorvanx · '
      f'<a href="/transparency/">Transparency</a></footer></body></html>\n')
def build(root=ROOT):
    sv=load(); st=stats(sv); out=[]
    for slug,title,f in QUERIES:
        rows=[s for s in sv if f(s) and not expired(s)]
        items="".join(f'<li><a href="/services/{s["id"]}/">{html.escape(s["name"])}</a> — '
          f'{html.escape((s["free_tier"] or "")[:160])} <small>verified {s["verified_at"]}</small></li>'
          for s in sorted(rows,key=lambda x:x["name"].lower())[:60])
        body=(f'<p>{len(rows)} verified matches of {st["services"]} tracked, '
          f'verified through {st["verified_through"]}. Card unknown is never '
          f'counted as no-card. <a href="/?q={slug}">Open in search</a></p><ul>{items}</ul>')
        p=root/f"site/search/{slug}/index.html"; p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(page(title,body,path=f"/search/{slug}/",
          description=f"{len(rows)} verified matches of {st['services']} tracked services, verified through {st['verified_through']}. Card unknown is never counted as no-card."))
        out.append(str(p.relative_to(root)))
    goal=100; raised=0
    body=(f'<p>Dataset: {st["services"]} services, {st["free"]} with a real free tier, '
      f'{st["no_card"]} confirmed no-card, {st["card_unknown"]} card unknown, '
      f'verified through {st["verified_through"]}.</p>'
      f'<h2>Donation goal</h2><p>{raised} of {goal} USDT confirmed toward keeping '
      f'FreeQuota running. Donations are verified on-chain automatically; the '
      f'wall shows only confirmed donations, never pledges. Payment never buys '
      f'ranking, verdict or order.</p>'
      f'<h2>Mirrors</h2><ul><li><a href="/data/services.csv">CSV</a></li>'
      f'<li><a href="/data/manifest.json">Mirror manifest with hashes</a></li>'
      f'<li><a href="https://huggingface.co/datasets/zorvanx/freequota-free-tiers">Hugging Face</a></li>'
      f'<li><a href="https://doi.org/10.5281/zenodo.25769525">Zenodo DOI</a></li></ul>')
    body_es=(f'<p>Datos: {st["services"]} servicios, {st["free"]} con nivel '
      f'gratuito recurrente, {st["no_card"]} confirmados sin tarjeta, '
      f'{st["card_unknown"]} con tarjeta desconocida, verificados hasta '
      f'{st["verified_through"]}.</p>'
      f'<h2>Meta de donaciones</h2><p>{raised} de {goal} USDT confirmados '
      'para mantener FreeQuota. Las donaciones se verifican en cadena '
      'automáticamente; el muro muestra solo donaciones confirmadas, nunca '
      'promesas. Pagar nunca compra posición, veredicto ni orden.</p>'
      '<h2>Espejos</h2><ul><li><a href="/data/services.csv">CSV</a></li>'
      '<li><a href="/data/manifest.json">Manifiesto de espejos con hashes</a></li>'
      '<li><a href="https://huggingface.co/datasets/zorvanx/freequota-free-tiers">Hugging Face</a></li>'
      '<li><a href="https://doi.org/10.5281/zenodo.25769525">DOI de Zenodo</a></li></ul>')
    for rel,lang,title,bd,path,desc in [
            ("site/transparency/index.html","en","Transparency",body,
             "/transparency/",
             f"Dataset: {st['services']} services, {st['free']} with a real free tier, {st['no_card']} confirmed no-card, {st['card_unknown']} card unknown. Donation goal and dataset mirrors."),
            ("site/es/transparency/index.html","es","Transparencia",body_es,
             "/es/transparency/",
             f"Datos: {st['services']} servicios, {st['free']} con nivel gratuito, {st['no_card']} confirmados sin tarjeta, {st['card_unknown']} con tarjeta desconocida. Meta de donaciones y espejos.")]:
        p=root/rel; p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(page(title,bd,lang,path=path,description=desc,
             alternates=(("en","/transparency/"),("es","/es/transparency/"))))
        out.append(rel)
    (root/f"site/{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY+"\n")
    out.append(f"site/{INDEXNOW_KEY}.txt")
    cats=Counter(s["category"] for s in sv)
    draft=(f"# {st['free']} of {st['services']} developer services really have a free tier\n\n"
      f"AI disclosure: drafted with AI assistance from the FreeQuota dataset, "
      f"verified through {st['verified_through']}. Not published automatically.\n\n"
      f"Of {st['services']} services checked against official pages, {st['free']} "
      f"have a recurring free tier and {st['services']-st['free']} do not. "
      f"{st['no_card']} confirm no card is required; for {st['card_unknown']} the "
      f"official page is silent, and we say unknown instead of guessing.\n\n"
      f"Largest categories: "+ ", ".join(f"{c} ({n})" for c,n in cats.most_common(5))+
      f".\n\nMethod, data and weekly changes: {SITE}/methodology/ · {SITE}/changes/weekly/\n")
    p=root/"data/weekly-drafts/data-journalism-draft.md"; p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(draft); out.append(str(p.relative_to(root)))
    return out
def indexnow(urls,apply=False):
    payload={"host":"freequota.pages.dev","key":INDEXNOW_KEY,
      "keyLocation":f"{SITE}/{INDEXNOW_KEY}.txt","urlList":urls}
    if not apply: return {"dry_run":True,"payload":payload}
    req=urllib.request.Request("https://api.indexnow.org/indexnow",
      data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=20) as r: return {"status":r.status}
def mirror_check(root=ROOT):
    m=json.loads((root/"site/data/manifest.json").read_text()); bad=[]
    for rel,meta in m["files"].items():
        p=root/rel
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=meta["sha256"]:
            bad.append(rel)
    return bad
if __name__=="__main__":
    import sys
    if "--indexnow" in sys.argv:
        urls=[f"{SITE}/search/{q[0]}/" for q in QUERIES]+[f"{SITE}/transparency/"]
        print(indexnow(urls,apply="--apply" in sys.argv))
    elif "--check-mirrors" in sys.argv:
        bad=mirror_check(); print("mirrors OK" if not bad else f"stale: {bad}")
        raise SystemExit(1 if bad else 0)
    else:
        print("\n".join(build()))
