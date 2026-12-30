#!/usr/bin/env python3
"""Regenerate README.md tables + site data copies from data/services.json.

README.md is generated: edit data/services.json (and this script for
layout), never README.md by hand.
"""
import json
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from export_dataset import offer_type as _offer, service_status as _status

ROOT = Path(__file__).resolve().parent.parent
DONATION_ADDRESS = "0xBFb17191B4f4E5f18463E6Fb7a3640ff64574372"
REPO_URL = "https://github.com/Alain314159/freequota"
# TODO(domain): switch to https://freequota.dev once purchased.
SITE_URL = "https://freequota.pages.dev/"


def card(s):
    return {True: "⚠️ yes", False: "✅ no"}.get(s.get("card_required"), "❔")


def cell(value) -> str:
    """Escape a value for a Markdown table cell (pipes, newlines)."""
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def main() -> None:
    services = json.loads((ROOT / "data/services.json").read_text())
    services.sort(key=lambda s: (s["category"], s["name"].lower()))
    latest = max(s["verified_at"] for s in services)
    with_free = sum(1 for s in services if s.get("has_free_tier"))
    real_free = sum(1 for s in services if _offer(s) == "recurring_free" and _status(s) == "open")
    # Finite count is open-only (cycle25): a winding-down finite
    # offer (Cline) is not an available finite tier.
    finite_free = sum(1 for s in services if _offer(s) == "finite_free"
                      and _status(s) == "open")
    without_free = len(services) - with_free
    # Winding-down with a free tier (Deno Deploy, Cline): neither real
    # nor finite-open nor no-free. Named so the bases sum to the total.
    winding_free = sum(1 for s in services if s.get("has_free_tier")
                       and _status(s) == "winding_down")
    assert real_free + finite_free + winding_free + without_free == len(services)

    snapshots_path = ROOT / "data/snapshots.json"
    snapshots = json.loads(snapshots_path.read_text()) if snapshots_path.exists() else {}
    # Coverage split, same rule as scripts/check.py coverage_counts():
    # snapshot hash present = covered; check_kind "secondary" counts
    # separately, absent check_kind = legacy primary snapshot.
    cov_primary = cov_secondary = 0
    for s in services:
        snap = snapshots.get(s["id"], {})
        if snap.get("hash"):
            if snap.get("check_kind") == "secondary":
                cov_secondary += 1
            else:
                cov_primary += 1
    covered = cov_primary + cov_secondary
    uncovered = len(services) - covered
    bot_status = {}
    status_path = ROOT / "data/bot-status.json"
    if status_path.exists():
        try:
            bot_status = json.loads(status_path.read_text())
        except (OSError, ValueError):
            bot_status = {}

    sponsors_path = ROOT / "data/sponsors.json"
    sponsors = json.loads(sponsors_path.read_text()) if sponsors_path.exists() else []
    sponsor_lines = []
    if sponsors:
        sponsor_lines = ["## Founding sponsors", ""]
        for sp in sponsors:
            logo = f'<img src="{sp["logo_url"]}" alt="{sp["name"]}" height="32"> ' if sp.get("logo_url") else ""
            sponsor_lines.append(f'{logo}[{sp["name"]}]({sp["link"]}) — {sp.get("period", "")}')
        sponsor_lines.append("")
    lines = [
        "# 📡 FreeQuota",
        "",
        f"[![Daily check]({REPO_URL}/actions/workflows/weekly-check.yml/badge.svg)]"
        f"({REPO_URL}/actions/workflows/weekly-check.yml) "
        f"[![Services](https://img.shields.io/badge/services-{len(services)}-blue)]"
        "(data/services.json) "
        "[![License: MIT](https://img.shields.io/badge/code-MIT%20%7C%20dataset-CC%20BY%204.0-green)](LICENSE)",
        "",
        "**Verified free tiers for AI APIs and developer services** — real limits,",
        "whether a card is required, and when they expire. Every entry is checked",
        "against its official page, and a bot re-checks source pages daily where",
        "they can be fetched, flagging pages that changed for human",
        "re-verification (unreviewed flags are not published).",
        "",
        f"🌐 **Browse & filter:** {SITE_URL}  ",
        f"📰 **Changes:** {SITE_URL}changes/ · **En español:** {SITE_URL}es/ "
        "(categorías, alternativas, comparaciones, cambios, estadísticas, datos, "
        "insignia, metodología; fichas en inglés) · "
        f"**Methodology:** {SITE_URL}methodology/  ",
        f"📦 **Dataset:** [`data/services.json`](data/services.json) (dataset CC BY 4.0, attribution required; code MIT, {len(services)} services: "
        f"{real_free} with a real free tier (recurring, open), {finite_free} with a finite free quota (open, does not renew), {winding_free} with a free tier but winding down, {without_free} with no free tier; last verified {latest}) · "
        f"CSV/schema/manifest {SITE_URL}data/ · Hugging Face dataset "
        "[zorvanx/freequota-free-tiers](https://huggingface.co/datasets/zorvanx/freequota-free-tiers) "
        "(package [`data/hf-kaggle/`](data/hf-kaggle/), synced by "
        "`scripts/export_dataset.py`, `--check` reports drift) · Zenodo archive "
        "by zorvanx, concept DOI [10.5281/zenodo.25769525](https://doi.org/10.5281/zenodo.25769525) "
        "(version DOI 10.5281/zenodo.25769526)  ",
        f"📰 **Weekly newsletter:** {SITE_URL}newsletter/ (one email a week at "
        "most, only with verified changes, double opt-in) · "
        f"**Claim your listing (free):** {SITE_URL}claim/ (domain proof; "
        "never affects ranking or verified status)  ",
        f"🏷️ **Verified badge:** embed the dated per-service badge (shows its "
        f"`verified_at` date) — docs {SITE_URL}badge/ · en español {SITE_URL}es/badge/  ",
        f"🤖 **Bot coverage:** {cov_primary} primary + {cov_secondary} secondary = "
        f"{covered}/{len(services)} entries have an automated check. Primary means the",
        "bot hashes the official pricing/source page; secondary means that page blocks",
        "the bot, so it hashes a secondary official page instead (`check_url`: docs,",
        "changelog, status page or official releases) — a weaker signal, counted",
        "separately. Coverage counts entries with a stored snapshot"
        + (f"; on {bot_status.get('date')} the bot actually fetched "
           f"{bot_status.get('fetched_today')} pages "
           f"({bot_status.get('fetched_today_primary')} primary + "
           f"{bot_status.get('fetched_today_secondary')} secondary), "
           f"{bot_status.get('failed_today')} failed, "
           f"{bot_status.get('flagged_today')} flagged pending review"
           if isinstance(bot_status.get('fetched_today'), int) else "")
        + f". The other {uncovered} entries have no automated check yet and are",
        "queued for manual review in the weekly `coverage-review` issue. A flagged",
        "change means the checked page changed and the entry needs human",
        "re-verification — it does not by itself prove the limit changed.",
        "",
        "💛 **Donate:** if this saved you from a surprise bill, a star helps others",
        f"find it. Donations (any amount, optional public donors wall) at {SITE_URL}#support.",
        "Donations are voluntary and irreversible, with no live total or progress bar claimed.",
        "🤖 **For agents:** read-only JSON API "
        "`https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/api/v1` "
        "and remote MCP (Streamable HTTP, no auth) "
        "`https://free-tier-radar-donations.tienda-ul5r2q.workers.dev/mcp` "
        f"— tools buscar_servicios/obtener_servicio/listar_categorias/cambios_recientes/historial_servicio/estadisticas; "
        f"docs {SITE_URL}developers/ · llms.txt {SITE_URL}llms.txt · "
        f"llms-full.txt {SITE_URL}llms-full.txt  ",
        f"🏢 **Sponsor (businesses):** {SITE_URL}sponsor/ — founding sponsorship is",
        "separate from donations: 3 rotating labelled slots, 29 USDT for 30 days,",
        "50-click guarantee (next month free under 50 clicks), logo/link here and",
        "on the sponsors page, price locked 6 months for founders. Paid placement",
        "never affects ranking, inclusion or recorded limits.",
        "USDT on **BNB Smart Chain (BEP-20) only**: "
        f"`{DONATION_ADDRESS}` — send only BNB Smart Chain assets to this address;",
        "other networks/assets will be lost.",
        "",
        *sponsor_lines,
        "## Why",
        "",
        "Free-tier lists rot fast: limits get cut, cards become mandatory, credits",
        "expire. This directory records the limit, the card requirement, the expiry",
        "and the official source for every entry — and watches those sources so",
        "changes surface instead of silently breaking your project.",
        "",
        "🚫 marks entries with **no free tier** (trial-only, credits-only or cut),",
        "kept so the absence is documented instead of rediscovered. Card column:",
        "✅ no card, ⚠️ card required, ❔ not stated on the official page.",
        f"Card requirement is unknown (official page silent, never guessed) for "
        f"{sum(1 for s in services if s.get('card_required') is None)} of "
        f"{len(services)} tracked services "
        f"({100 * sum(1 for s in services if s.get('card_required') is None) / len(services):.1f}%), "
        f"including {sum(1 for s in services if s.get('card_required') is None and _offer(s) == 'recurring_free' and _status(s) == 'open')} "
        f"of the {real_free} with a real free tier.",
        "",
    ]

    for cat in sorted({s["category"] for s in services}):
        lines += [
            f"## {cat}", "",
            "| Service | Free tier | Card? | Expires | Source |",
            "|---|---|---|---|---|",
        ]
        for s in services:
            if s["category"] != cat:
                continue
            marker = "" if s.get("has_free_tier") else " 🚫 no free tier"
            lines.append(
                f"| [{cell(s['name'])}]({s['url']}){marker} "
                f"| {cell(s['free_tier'])} | {card(s)} "
                f"| {cell(s.get('expires') or 'unknown')} "
                f"| [official]({s['source_url']}) |"
            )
        lines.append("")

    lines += [
        "## Contributing",
        "",
        "Found a free tier that's missing, or a limit that changed? Open a PR editing",
        "`data/services.json` — every entry needs an official `source_url` proving the",
        "limit. No source, no merge. See [CONTRIBUTING.md](CONTRIBUTING.md) for the",
        "full schema, then run `python3 scripts/validate.py` and",
        "`python3 scripts/build_readme.py`.",
        "",
        "## Donations",
        "",
        "If this saved you from a surprise bill, a star helps others find it.",
        f"Donate any amount at {SITE_URL}#support — donations are voluntary and",
        "irreversible, no live total or progress bar is claimed, and donors can",
        "join the public donors wall.",
        "",
        "## Sponsorship",
        "",
        "Sponsorship is separate business support, not a donation: 3 rotating,",
        f"clearly labelled founding slots at {SITE_URL}sponsor/ (29 USDT for",
        "30 days, 50-click guarantee with the next month free under 50 clicks,",
        "logo/link on the sponsors page and here, changes-feed mention,",
        "aggregate views/clicks report, founding price locked 6 months). Paid",
        "placement never affects ranking, inclusion or recorded limits.",
        "",
        *sponsor_lines,
        "",
        "Donations in USDT on **BNB Smart Chain (BEP-20) only**:",
        "",
        f"`{DONATION_ADDRESS}`",
        "",
        "⚠️ Send only BNB Smart Chain assets to this address; other networks/assets will be lost.",
        "",
        "Maintained by zorvanx. Built with AI assistance; entries are checked",
        "against the official pages linked above, and bot-flagged changes are",
        "re-verified by a human before the recorded limit is updated.",
        "",
        "## License",
        "",
        "Dataset compilation CC BY 4.0, attribution required (FreeQuota by zorvanx); code MIT. CC BY is additional and does not revoke the MIT grant. Limits belong to their respective services; always confirm on the",
        "official page before depending on a free tier in production.",
        "",
    ]

    (ROOT / "README.md").write_text("\n".join(lines))
    site_data = ROOT / "site/data"
    site_data.mkdir(exist_ok=True)
    # Site dataset copy is enriched (offer_type/generosity/completeness/watermark)
    # so card, compare, dataset and API show identical derived values.
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "scripts"))
    from export_dataset import enrich_derived as _enrich
    from export_dataset import listing_completeness as _lc
    _trap = {}
    _tf = ROOT / "data/trap-fields.json"
    if _tf.exists():
        _trap = {x["id"]: x for x in json.loads(_tf.read_text()).get("services", [])}
    enriched = []
    for s in services:
        e = dict(s); tr = _trap.get(s["id"], {})
        e.setdefault("watermark_free", tr.get("watermark_free"))
        for k in ("commercial_use_free","trains_on_data_free","ads_free_tier","expires","quality_tier"):
            e.setdefault(k, None)
        # offer_type + generosity (known points, min/max range,
        # terms_not_quota basis; null when no free tier), identical
        # to the dataset/API export.
        _enrich(e, tr)
        c = _lc(e)
        e["listing_completeness_percent"] = c["percent"]
        e["listing_completeness_missing"] = c["missing"]
        e["listing_completeness_not_applicable"] = c.get("not_applicable",[])
        enriched.append(e)
    (site_data / "services.json").write_text(json.dumps(enriched, ensure_ascii=False, indent=1))
    src = ROOT / "data" / "changes.json"
    if src.exists():
        shutil.copy(src, site_data / "changes.json")
    # Lite dataset for first paint: search/card fields only; heavy fields
    # (notes, benchmark, regions...) load lazily from services.json.
    import json as _json
    # paid_models/best_for/regions ride in lite too (cycle16): they are
    # search-index text, so first paint must find them before the lazy
    # enrich delta lands. regions is truncated like benchmark; the full
    # text arrives in the delta and reindexes.
    keep = ("id","name","category","tagline","free_tier","card_required","expires",
            "url","source_url","verified_at","has_free_tier","offer_type","access_type","paid_from",
            "use_cases","specialty","api_free_tier","free_models","paid_models","best_for","regions",
            "benchmark","service_status","context_window","trains_on_data_free",
            "ads_free_tier","commercial_use_free","watermark_free","quality_tier",
            "is_free_model_benchmarked","region_scope","excluded_countries","supported_country_count",
            "generosity_score","generosity_coverage","generosity_provisional",
            "generosity_score_min","generosity_score_max","generosity_basis",
            "over_limit_behavior",
            "listing_completeness_percent","listing_completeness_missing","listing_completeness_not_applicable")
    # Decision fields ship as explicit null when unknown: a missing key
    # must never be read as a confirmed value (or as unknown by accident).
    explicit_null = ("card_required", "expires", "commercial_use_free",
                     "trains_on_data_free", "ads_free_tier", "watermark_free",
                     "quality_tier", "is_free_model_benchmarked",
                     "generosity_score", "generosity_score_min",
                     "generosity_score_max", "generosity_basis", "over_limit_behavior")
    # Benchmark text truncated in lite (search index only; full text
    # arrives with the services.json enrich and reindex).
    lite = [{k: (s.get(k) if k in explicit_null else
                 s[k][:140] if k in ("benchmark", "regions") and isinstance(s[k], str)
                 else s[k])
             for k in keep
             if k in explicit_null or (k in s and s[k] not in (None, "", [])
                                        and not (k == "service_status"
                                                 and s[k] == "open"))}
            for s in enriched]
    (site_data / "services-lite.json").write_text(
        _json.dumps(lite, separators=(",", ":"), ensure_ascii=False))
    # Enrich delta: only the fields lite omitted or truncated (notes,
    # decision_notes, regions, best_for, paid_models, full benchmark...),
    # so the lazy enrich download is the delta, not services.json again.
    delta = []
    for s, l in zip(enriched, lite):
        d = {"id": s["id"]}
        for k, v in s.items():
            if k == "id" or v in (None, "", []):
                continue
            if k == "service_status" and v == "open":
                continue  # lite omits it; missing already means open
            if l.get(k) != v:
                d[k] = v
        delta.append(d)
    (site_data / "services-enrich.json").write_text(
        _json.dumps(delta, separators=(",", ":"), ensure_ascii=False))
    print(f"README built: {len(services)} services, bot coverage "
          f"{cov_primary} primary + {cov_secondary} secondary = {covered}/{len(services)}")


if __name__ == "__main__":
    main()
