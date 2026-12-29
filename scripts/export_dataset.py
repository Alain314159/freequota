#!/usr/bin/env python3
"""Export data/services.json as a reusable dataset (free, no accounts).

Generates:
  site/data/services.csv          flat CSV served by the site
  site/data/schema.md             column documentation
  data/hf-kaggle/services.csv     Hugging Face / Kaggle package (upload manually)
  data/hf-kaggle/services.json    same, JSON copy
  data/hf-kaggle/README.md        dataset card (HF frontmatter + Kaggle notes)
  data/hf-kaggle/LICENSE.md       license note (MIT, as the repo)
  data/hf-kaggle/kaggle-dataset-metadata.json  Kaggle CLI metadata template
  worker/src/services-badge.js    minimal id -> badge info bundled in the Worker
  worker/src/dataset.js           agent API/MCP dataset bundled in the Worker

Run: python3 scripts/export_dataset.py   (validates counts against services.json)
"""
import csv
import io
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://freequota.pages.dev"
REPO = "https://github.com/Alain314159/freequota"

# Preferred column order; any extra keys in the data are appended sorted.
COLUMNS = [
    "id", "name", "category", "tagline", "has_free_tier", "free_tier",
    "card_required", "expires", "access_type", "paid_from", "url",
    "source_url", "verified_at", "use_cases", "specialty", "free_models",
    "paid_models", "context_window", "quality_tier", "best_for", "benchmark",
    "benchmark_source_url", "regions", "regions_source_url",
    "commercial_use_free", "trains_on_data_free", "ads_free_tier",
    "watermark_free", "decision_notes", "notes", "check_url",
]
DESCRIPTIONS = {
    "id": "Stable slug; page at /services/<id>/ and badge at /badge/<id>.svg",
    "name": "Service display name",
    "category": "Category slug (e.g. llm-api, image-generation)",
    "tagline": "One-line summary",
    "has_free_tier": "true if a real free tier exists (not just a trial)",
    "free_tier": "Free-tier limits as published by the provider",
    "card_required": "true/false if a payment card is required; empty = unknown",
    "expires": "When the free tier expires ('never', a duration, ...); empty = unknown",
    "access_type": "How it is accessed (api, web, app, ...)",
    "paid_from": "Cheapest paid entry point, as published",
    "url": "Official product/pricing URL",
    "source_url": "Official page proving the free-tier claim",
    "verified_at": "Date the entry was last checked against source_url (YYYY-MM-DD)",
    "use_cases": "Semicolon-separated use cases (chat; code; image; ...)",
    "specialty": "What the service specializes in",
    "free_models": "Models available on the free tier (AI services)",
    "paid_models": "Models only on paid tiers (AI services)",
    "context_window": "Context window of free models, as published",
    "quality_tier": "Rough quality tier of the free offering",
    "best_for": "What the free tier is best for",
    "benchmark": "Benchmark evidence for the models offered",
    "benchmark_source_url": "Source for the benchmark claim",
    "regions": "Regional availability notes, as published",
    "regions_source_url": "Source for the regions claim",
    "commercial_use_free": "Commercial use allowed on free tier; empty = unknown",
    "trains_on_data_free": "Provider may train on free-tier data; empty = unknown",
    "ads_free_tier": "Ads shown on the free tier; empty = unknown",
    "watermark_free": "Watermark on free-tier output; empty = unknown",
    "decision_notes": "Short guidance for choosing this service",
    "notes": "Caveats and fine print",
    "check_url": "URL the daily bot re-checks for changes",
}


def cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "; ".join(str(v) for v in value)
    return str(value)


def main():
    services = json.loads((ROOT / "data/services.json").read_text())
    assert isinstance(services, list) and services, "services.json must be a non-empty list"
    ids = [s["id"] for s in services]
    assert len(ids) == len(set(ids)), "duplicate service ids"
    extra = sorted({k for s in services for k in s} - set(COLUMNS))
    columns = COLUMNS + extra
    free = sum(1 for s in services if s.get("has_free_tier"))
    verified_max = max(s.get("verified_at", "") for s in services)

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for s in services:
        writer.writerow({c: cell(s.get(c)) for c in columns})
    csv_text = buf.getvalue()
    # Validate round-trip count.
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert len(rows) == len(services), (len(rows), len(services))

    def write(rel, text):
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(f"wrote {rel} ({len(text)} bytes)")

    write("site/data/services.csv", csv_text)
    write("data/hf-kaggle/services.csv", csv_text)
    write("data/hf-kaggle/services.json",
          json.dumps(services, indent=2, ensure_ascii=False) + "\n")

    schema = [
        "# FreeQuota dataset schema", "",
        f"{len(services)} services ({free} with a free tier, "
        f"{len(services) - free} without), last verified {verified_max}.",
        f"Source: {REPO} · Site: {SITE} · CSV: {SITE}/data/services.csv",
        "Generated by `scripts/export_dataset.py` from `data/services.json`; "
        "do not edit by hand.", "",
        "Booleans are `true`/`false`; empty means unknown/not applicable. "
        "List fields are semicolon-separated.", "",
        "| Column | Type | Filled | Description |", "|---|---|---|---|",
    ]
    for c in columns:
        types = sorted({type(s[c]).__name__ for s in services if s.get(c) is not None})
        filled = sum(1 for s in services if s.get(c) not in (None, "", []))
        schema.append(f"| `{c}` | {'/'.join(types) or '-'} | {filled}/{len(services)} "
                      f"| {DESCRIPTIONS.get(c, '')} |")
    write("site/data/schema.md", "\n".join(schema) + "\n")

    card = f"""---
license: mit
task_categories:
  - tabular-classification
  - text-retrieval
language:
  - en
tags:
  - free-tier
  - saas
  - ai-tools
  - pricing
  - developer-tools
size_categories:
  - n<1K
pretty_name: FreeQuota — verified free tiers of {len(services)} services
---

# FreeQuota dataset

Verified free tiers (and confirmed absences of one) for **{len(services)}
services** — {free} with a free tier, {len(services) - free} without.
Every row carries the official `source_url` proving the claim and a
`verified_at` date (latest: {verified_max}); a daily bot re-checks sources
for changes. Live site: {SITE} · Source repo: {REPO}

## Files

- `services.csv` — flat table, one row per service (schema: {SITE}/data/schema.md)
- `services.json` — same data as JSON (list of objects)

## Columns

{chr(10).join(f"- `{c}` — {DESCRIPTIONS.get(c, '')}" for c in columns)}

## License

MIT (see LICENSE.md). Free-tier limits belong to their respective services;
always confirm on the official page before depending on a free tier.

## Kaggle

This folder is also the Kaggle package: `kaggle-dataset-metadata.json` is the
CLI metadata template (fill in your Kaggle username in `id` before
`kaggle datasets create -p .`). No upload has been performed by the exporter.
"""
    write("data/hf-kaggle/README.md", card)
    write("data/hf-kaggle/LICENSE.md",
          "# License\n\nMIT, same as the FreeQuota repository "
          f"({REPO}). Attribution appreciated: link {SITE}. "
          "Service names, limits and trademarks belong to their owners.\n")
    write("data/hf-kaggle/kaggle-dataset-metadata.json", json.dumps({
        "title": "FreeQuota — verified free tiers of online services",
        "id": "YOUR_KAGGLE_USERNAME/freequota-free-tiers",
        "licenses": [{"name": "MIT"}],
        "keywords": ["free tier", "saas", "ai tools", "pricing"],
        "resources": [
            {"path": "services.csv", "description": "One row per service; see schema at " + SITE + "/data/schema.md"},
            {"path": "services.json", "description": "Same data as JSON"},
        ],
    }, indent=2) + "\n")

    badge = {s["id"]: {"name": s["name"], "free": bool(s.get("has_free_tier")),
                       "verified_at": s.get("verified_at", "")} for s in services}
    write("worker/src/services-badge.js",
          "// GENERATED by scripts/export_dataset.py — do not edit by hand.\n"
          f"// {len(badge)} services, {free} with a free tier, verified up to {verified_max}.\n"
          "export const BADGE_SERVICES = "
          + json.dumps(badge, ensure_ascii=False, separators=(",", ":")) + ";\n")

    # Agent API/MCP bundle: decision fields only (full record stays in
    # services.json), each with verified_at + official source_url.
    fields = ["id", "name", "category", "tagline", "has_free_tier",
              "free_tier", "card_required", "expires", "access_type",
              "paid_from", "url", "source_url", "verified_at", "use_cases",
              "specialty", "over_limit_behavior"]
    slim = [{k: s.get(k) for k in fields if s.get(k) is not None}
            for s in services]
    changes = json.loads((ROOT / "data/changes.json").read_text())
    meta = {"latest_verified_at": verified_max,
            "generated_at": verified_max, "services": len(services),
            "with_free_tier": free}
    write("worker/src/dataset.js",
          "// GENERATED by scripts/export_dataset.py — do not edit by hand.\n"
          f"// {len(slim)} services, {free} with a free tier, "
          f"verified up to {verified_max}. MIT.\n"
          "export const META = " + json.dumps(meta, ensure_ascii=False) + ";\n"
          "export const SERVICES = "
          + json.dumps(slim, ensure_ascii=False, separators=(",", ":")) + ";\n"
          "export const CHANGES = "
          + json.dumps(changes, ensure_ascii=False, separators=(",", ":")) + ";\n")

    print(f"OK: {len(services)} services, {free} free, "
          f"{len(services) - free} no free tier, verified up to {verified_max}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
