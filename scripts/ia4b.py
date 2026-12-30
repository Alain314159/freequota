#!/usr/bin/env python3
"""IA4 B: jobs, federated CI data, guides, CLI data, crosspost, autopay,
SKU intel, stratified audit 304, review console, healthchecks, evidence
fallback, candidate re-verification. No autopublish; human review gate."""
import hashlib, html, json, re, collections, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from seo_head import seo_head

def load(p, d=None):
    f = ROOT/p
    return json.loads(f.read_text()) if f.exists() else d

def stratified_audit(services, n=304, seed="freequota-304"):
    """Deterministic stratified sample by category x has_free_tier, proportional."""
    strata = collections.defaultdict(list)
    for s in services: strata[(s.get("category"), bool(s.get("has_free_tier")))].append(s)
    out = []
    for key, items in sorted(strata.items(), key=lambda kv: str(kv[0])):
        take = max(1, round(n * len(items) / len(services))) if services else 0
        ranked = sorted(items, key=lambda s: hashlib.sha256(f"{seed}:{s['id']}".encode()).hexdigest())
        out += [{"id": s["id"], "category": key[0], "has_free_tier": key[1],
                 "source_url": s.get("source_url"), "verified_at": s.get("verified_at"),
                 "check": ["free_tier", "card_required", "expires", "paid_from"]} for s in ranked[:take]]
    # trim/pad deterministically to exactly n
    out = sorted(out, key=lambda x: hashlib.sha256(f"{seed}:final:{x['id']}".encode()).hexdigest())
    if len(out) > n: out = out[:n]
    elif len(out) < n:
        have = {x["id"] for x in out}
        rest = sorted((s for s in services if s["id"] not in have),
                      key=lambda s: hashlib.sha256(f"{seed}:pad:{s['id']}".encode()).hexdigest())
        out += [{"id": s["id"], "category": s.get("category"), "has_free_tier": bool(s.get("has_free_tier")),
                 "source_url": s.get("source_url"), "verified_at": s.get("verified_at"),
                 "check": ["free_tier", "card_required", "expires", "paid_from"]} for s in rest[:n-len(out)]]
    return sorted(out, key=lambda x: x["id"])

def sku_intel(services):
    rows = []
    for s in services:
        txt = s.get("paid_from") or ""
        m = re.search(r"\$\s?(\d+(?:\.\d+)?)", txt)
        rows.append({"id": s["id"], "paid_from": txt or None,
                     "first_price_usd": float(m.group(1)) if m else None,
                     "model": ("pay-as-you-go" if "pay-as-you-go" in txt.lower() else
                               "subscription" if re.search(r"/\s?(mo|month)", txt.lower()) else
                               "unknown" if not txt else "other")})
    known = [r for r in rows if r["first_price_usd"] is not None]
    return {"services": len(rows), "with_price": len(known),
            "models": dict(collections.Counter(r["model"] for r in rows)), "rows": rows}

def autopay_match(pledges, transfers):
    """On-chain auto-pay: exact amount+token+network match only; ambiguous stays manual."""
    out = []
    for p in pledges:
        hits = [t for t in transfers if t.get("amount") == p.get("amount")
                and t.get("token") == p.get("token") and t.get("network") == p.get("network")
                and t.get("to") == p.get("to")]
        out.append({"pledge": p.get("id"), "status": "paid" if len(hits) == 1 else
                    "ambiguous-manual" if len(hits) > 1 else "pending",
                    "tx": hits[0].get("tx") if len(hits) == 1 else None})
    return out

def evidence_fallback(service):
    chain = []
    if service.get("source_url"): chain.append({"level": 1, "kind": "official", "url": service["source_url"]})
    if service.get("benchmark_source_url"): chain.append({"level": 2, "kind": "benchmark-source", "url": service["benchmark_source_url"]})
    if service.get("regions_source_url"): chain.append({"level": 3, "kind": "regions-source", "url": service["regions_source_url"]})
    chain.append({"level": 4, "kind": "archive-save-page-now", "url": None,
                  "note": "only for accepted changes; never invent evidence"})
    chain.append({"level": 5, "kind": "unknown", "url": None, "note": "mark unknown, queue re-verification"})
    return chain

def healthchecks():
    return [{"name": n, "url": u, "expect": e} for n, u, e in [
        ("site", "https://freequota.pages.dev/", 200),
        ("api", "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/health", 200),
        ("api-v1", "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1", 200),
        ("feed", "https://freequota.pages.dev/feed.json", 200),
        ("sitemap", "https://freequota.pages.dev/sitemap.xml", 200)]]

def build():
    services = load("data/services.json", [])
    queue = load("data/review-queue.json", {})
    audit = stratified_audit(services)
    candidates = [{"id": q.get("id") or q.get("service_id"), "class": q.get("class"),
                   "status": "re-verify-before-publish", "autopublish": False}
                  for q in (queue.get("queue", []) + queue.get("mismatch_queue", []))]
    jobs = [{"id": j, "public": True, "autopublish": False} for j in
            ["daily-check", "weekly-report", "review-queue", "healthchecks", "stratified-audit-304"]]
    data = {"jobs": jobs, "audit_304": audit, "audit_count": len(audit),
            "sku_intel": {k: v for k, v in sku_intel(services).items() if k != "rows"},
            "candidates_reverify": candidates, "healthchecks": healthchecks(),
            "evidence_fallback_example": evidence_fallback(services[0]) if services else [],
            "do_queues": {"durable_objects": "not configured in wrangler.toml; D1+cron cover current needs",
                          "queues": "not configured; outbox tables + dispatch cron cover email/webhook",
                          "verdict": "do not add DO/Queues until a job needs ordering/stateful coordination"},
            "federated_ci": {"shards": ["validate", "worker-tests", "app-tests", "seo-tests", "ia4b-tests"],
                             "rule": "each shard independent; publish gate requires all green"}}
    (ROOT/"data/ia4b.json").write_text(json.dumps(data, indent=1))
    # public pages: guides (indexable, real content) + jobs (ops, noindex)
    bot = load("data/bot-status.json", {}) or {}
    free_n = sum(1 for s in services if s.get("has_free_tier"))
    guides_en = (
        f"<p class=sub>How to use {len(services)} tracked services "
        f"({free_n} with a recurring free tier) without guessing: every "
        "guide below filters only on verified fields, and unknown is "
        "shown as unknown, never as a pass.</p>"
        "<h2>Choose a free LLM API</h2><p>Start from the "
        "<a href=/best/free-llm-apis/>free LLM APIs list</a>, then check "
        "four fields on each listing: the exact quota, whether a card is "
        "required (confirmed, required, or honestly unknown), what "
        "happens over the limit, and the verified date with its official "
        "source. A benchmark describes model quality, not free quota.</p>"
        "<h2>Build a $0 stack</h2><p>Pick one verified free service per "
        "need with the <a href=/stack0/>Stack-0 calculator</a> or a "
        "<a href=/starter-stacks/ai-app-starter/>starter stack</a>, and "
        "check the <a href=/ceiling/>0 USD ceiling</a> before depending "
        "on any quota in production.</p>"
        "<h2>Read a badge</h2><p>Provider-confirmed is not "
        "FreeQuota-verified: the <a href=/badge/>badge page</a> explains "
        "each state, and <a href=/claim/>claiming a listing</a> is free "
        "and never buys ranking.</p>"
        "<h2>Compare by need, ending soon, changes</h2><p>"
        "<a href=/need/>Compare by need</a> filters exact categories; "
        "<a href=/ending-soon/>ending soon</a> separates claim-by "
        "deadlines, shutdowns and offer ends; <a href=/changes/>the "
        "change log</a> and <a href=/newsletter/>weekly newsletter</a> "
        "carry only verified changes. Method: "
        "<a href=/methodology/>methodology</a> · "
        "<a href=/slo/>public SLO</a> · "
        "<a href=/transparency/>transparency</a>.</p>")
    guides_es = (
        f"<p class=sub>Cómo usar {len(services)} servicios seguidos "
        f"({free_n} con nivel gratuito recurrente) sin adivinar: cada "
        "guía filtra solo por campos verificados, y lo desconocido se "
        "muestra como desconocido, nunca como aprobado.</p>"
        "<h2>Elegir una API LLM gratuita</h2><p>Empieza por la "
        "<a href=/es/best/free-llm-apis/>lista de APIs LLM gratuitas</a> "
        "y revisa cuatro campos en cada ficha: la cuota exacta, si pide "
        "tarjeta (confirmado sin tarjeta, pide tarjeta o desconocido), "
        "qué pasa al agotar la cuota y la fecha de verificación con su "
        "fuente oficial. Un benchmark describe calidad, no cuota.</p>"
        "<h2>Montar un stack de 0 USD</h2><p>Elige un servicio gratuito "
        "verificado por necesidad con la <a href=/es/stack0/>calculadora "
        "Stack-0</a> y revisa el <a href=/es/ceiling/>techo de 0 USD</a> "
        "antes de depender de una cuota en producción.</p>"
        "<h2>Leer una insignia</h2><p>Confirmado por el proveedor no es "
        "verificado por FreeQuota: la <a href=/es/badge/>página de la "
        "insignia</a> explica cada estado, y <a href=/es/claim/>reclamar "
        "la ficha</a> es gratis y nunca compra posición.</p>"
        "<h2>Cambios y método</h2><p><a href=/es/ending-soon/>Termina "
        "pronto</a> separa límites para reclamar, cierres y fines de "
        "oferta; el <a href=/es/changes/>registro de cambios</a> y el "
        "<a href=/es/newsletter/>boletín semanal</a> llevan solo cambios "
        "verificados. Método: <a href=/es/methodology/>metodología</a> · "
        "<a href=/es/slo/>SLO público</a> · "
        "<a href=/es/transparency/>transparencia</a>.</p>")
    for lang, title, body, desc in [
            ("", "Guides", guides_en,
             "Guides to verified free tiers: choose a free LLM API, build a $0 stack, read a badge, compare by need. Unknown is never a pass."),
            ("es/", "Guías", guides_es,
             "Guías de niveles gratuitos verificados: elegir una API LLM gratuita, montar un stack de 0 USD, leer una insignia. Lo desconocido nunca aprueba.")]:
        d = ROOT/f"site/{lang}guides"; d.mkdir(parents=True, exist_ok=True)
        head = seo_head(title, desc, f"/{lang}guides/",
                        lang="es" if lang else "en",
                        alternates=(("en", "/guides/"), ("es", "/es/guides/")))
        (d/"index.html").write_text(
            f"<!doctype html><html lang='{'es' if lang else 'en'}'><head>"
            f"<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{title} — FreeQuota</title>{head}"
            f"<link rel=stylesheet href=/styles.css?v=28></head><body><main class=wrap>"
            f"<p><a href='/{lang}'>FreeQuota</a> · <a href=/guides/>EN</a> · "
            f"<a href=/es/guides/>ES</a></p><h1>{title}</h1>{body}"
            f"</main></body></html>")
    for lang, title in [("", "Jobs, audit and health"), ("es/", "Trabajos, auditoría y salud")]:
        es = bool(lang)
        d = ROOT/f"site/{lang}jobs"; d.mkdir(parents=True, exist_ok=True)
        rows = "".join(f"<li>{j['id']} — public, no autopublish</li>" for j in jobs)
        hc = "".join(f"<li>{h['name']}: {h['url']} expect {h['expect']}</li>" for h in data["healthchecks"])
        # Honest ops state: real last-run dates/counts, never "healthy"
        # by assertion. This page is internal-facing: noindex.
        bot_line = ""
        if bot.get("date"):
            bot_line = (
                f"<p>{'Última pasada del bot' if es else 'Latest bot run'}: "
                f"{html.escape(str(bot['date']))} · "
                f"{bot.get('ok', 0)} {'sin cambios' if es else 'unchanged'} · "
                f"{bot.get('flagged_today', 0)} {'marcados' if es else 'flagged'} · "
                f"{bot.get('failed', 0)} {'fallos de lectura' if es else 'fetch failures'} "
                f"({'de' if es else 'of'} {bot.get('selected', 0)}). "
                f"{'Un fallo de lectura no prueba que el dato esté mal.' if es else 'A fetch failure does not prove the data wrong.'}</p>")
        queue_line = (
            f"<p>{len(candidates)} {'candidatos esperando revisión humana/agente; nada se autopublica.' if es else 'candidates awaiting human/agent review; nothing auto-publishes.'}</p>")
        head = seo_head(title,
                        "FreeQuota internal jobs, audit sample and healthchecks. Operational page, not indexed.",
                        f"/{lang}jobs/", lang="es" if es else "en",
                        alternates=(("en", "/jobs/"), ("es", "/es/jobs/")),
                        indexable=False)
        (d/"index.html").write_text(
            f"<!doctype html><html lang='{'es' if es else 'en'}'><head><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{title} — FreeQuota</title>{head}"
            f"<link rel=stylesheet href=/styles.css?v=28></head><body><main class=wrap>"
            f"<p><a href='/{lang}'>FreeQuota</a></p><h1>{title}</h1>"
            f"<p>{'Página operativa interna (noindex): estado real, sin afirmar salud que no consta.' if es else 'Internal operational page (noindex): real state, no health claimed beyond what is recorded.'}</p>"
            f"{bot_line}{queue_line}<h2>Jobs</h2><ul>{rows}</ul>"
            f"<p>Stratified audit sample: {len(audit)} services (deterministic, by category and free tier).</p>"
            f"<h2>Healthchecks</h2><ul>{hc}</ul><p>Review console data: /data/ia4b.json</p>"
            f"</main></body></html>")
    # review console (static, read-only, noindex: internal queue)
    d = ROOT/"site/review-console"; d.mkdir(parents=True, exist_ok=True)
    items = "".join(f"<li>{html.escape(str(c['id']))} — {html.escape(str(c['class']))} — re-verify, no autopublish</li>" for c in candidates[:100])
    head = seo_head("Review console",
                    "FreeQuota internal review queue. Operational page, not indexed.",
                    "/review-console/", lang="en", indexable=False)
    (d/"index.html").write_text(
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>Review console — FreeQuota</title>{head}"
        "<link rel=stylesheet href=/styles.css?v=28></head><body><main class=wrap>"
        f"<h1>Review console (read-only)</h1><p>{len(candidates)} candidates awaiting human/agent review. "
        f"Internal queue (noindex); nothing here is published data.</p><ul>{items}</ul></main></body></html>")
    # crosspost drafts (prepare only)
    (ROOT/"data/crosspost-prepared.md").write_text(
        "# Crosspost prepared (do not publish without channel yes)\n\n"
        "Hashnode/Medium/dev.to drafts reuse weekly verified changes only, AI disclosure, canonical freequota.pages.dev.\n")
    return data

if __name__ == "__main__":
    d = build(); print("audit", d["audit_count"], "candidates", len(d["candidates_reverify"]), "sku", d["sku_intel"])
