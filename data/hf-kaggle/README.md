---
license: cc-by-4.0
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
pretty_name: FreeQuota — verified free tiers of 628 services
configs:
  - config_name: default
    data_files:
      - split: train
        path: services.csv
---

# FreeQuota dataset

Verified free tiers (and confirmed absences of one) for **628
services** — 417 with a real free tier (recurring, open),
11 with a finite free quota (open, does not renew),
2 with a free tier but winding down, and
198 with no free tier. The 211
without a *real* free tier are those last three groups together, not
211 services with nothing free.
Every row carries the official `source_url` proving the claim and a
`verified_at` date (latest: 2026-12-30); a daily bot re-checks sources
for changes. Live site: https://freequota.pages.dev · Source repo: https://github.com/Alain314159/freequota

## Files

- `services.csv` — flat table, one row per service (schema: https://freequota.pages.dev/data/schema.md)
- `services.json` — same data as JSON (list of objects)

## Columns

- `id` — Stable slug; page at /services/<id>/ and badge at /badge/<id>.svg
- `name` — Service display name
- `category` — Category slug (e.g. llm-api, image-generation)
- `tagline` — One-line summary
- `has_free_tier` — true if a real free tier exists (not just a trial)
- `offer_type` — Derived offer class: recurring_free | finite_free (free but non-renewing/finite) | trial_credit | one_time_package | paid_only | unknown; derived conservatively from free_tier/expires text, unknown when ambiguous, never guessed
- `service_status` — Derived closure state: closed | winding_down when the verified text says so (including closed to new sign-ups with a legacy free tier); open = no closure recorded in the verified text (not a guarantee the service is up)
- `api_free_tier` — true only when access includes API and no explicit no-free-API statement; false when the verified text says the API has no free tier (app-only free); empty = unknown/not applicable
- `free_tier` — Free-tier limits as published by the provider
- `card_required` — true/false if a payment card is required; empty = unknown
- `expires` — When the free tier expires ('never', a duration, ...); empty = unknown
- `access_type` — How it is accessed (api, web, app, ...)
- `paid_from` — Cheapest paid entry point, as published
- `url` — Official product/pricing URL
- `source_url` — Official page proving the free-tier claim
- `verified_at` — Date the entry was last checked against source_url (YYYY-MM-DD)
- `use_cases` — Semicolon-separated use cases (chat; code; image; ...)
- `specialty` — What the service specializes in
- `free_models` — Models available on the free tier (AI services)
- `paid_models` — Models only on paid tiers (AI services)
- `context_window` — Context window of free models, as published
- `quality_tier` — Rough quality tier of the free offering
- `best_for` — What the free tier is best for
- `benchmark` — Benchmark evidence for the models offered
- `benchmark_source_url` — Source for the benchmark claim
- `is_free_model_benchmarked` — true only if benchmark text says the benchmarked model is the free one; false if paid/flagship/not-free; empty = unknown
- `regions` — Regional availability notes, as published
- `regions_source_url` — Source for the regions claim
- `region_scope` — unknown | terms-restricted | supported-list | excluded-list, from sourced regions text; unknown never means global
- `excluded_countries` — ISO codes explicitly excluded in sourced regions text; empty = none recorded, not proof of availability
- `supported_country_count` — Country count stated for a supported list, when published
- `commercial_use_free` — Commercial use allowed on free tier; empty = unknown
- `trains_on_data_free` — Provider may train on free-tier data; empty = unknown
- `ads_free_tier` — Ads shown on the free tier; empty = unknown
- `watermark_free` — Watermark on free-tier output; empty = unknown
- `over_limit_behavior` — What happens over the free limit (stop | queue | degrade | bill) only when the official page states it; empty/null = not stated, never guessed
- `decision_notes` — Short guidance for choosing this service
- `notes` — Caveats and fine print
- `check_url` — URL the daily bot re-checks for changes
- `generosity_score` — Known generosity points out of 100, terms only (not quota size); never rescaled to 100 at partial coverage; empty = not scored (no free tier)
- `generosity_coverage` — Share of generosity inputs known, 0-1
- `generosity_provisional` — true only for a scored entry with coverage < 100% (unscored entries are provisional=false)
- `generosity_score_min` — Generosity floor: known points (score if every unknown input were unfavourable); empty = not scored
- `generosity_score_max` — Generosity ceiling: known points + unknown weight (score if every unknown input were favourable); empty = not scored
- `generosity_basis` — terms_not_quota when scored: generosity rates the terms of the free offer, never the size of the quota; empty = not scored
- `listing_completeness_percent` — Listing completeness % over applicable checks (10, or 9 when expires is not_applicable for no-free-tier); unknown never counts as present; percent = present/(present+missing)
- `listing_completeness_missing` — Semicolon-separated completeness checks not met
- `listing_completeness_not_applicable` — Checks not applicable (expires when no free tier); excluded from percent denominator

## License

Dataset compilation: CC BY 4.0 (attribution required: "FreeQuota by
zorvanx — https://freequota.pages.dev" plus the snapshot date; see
LICENSE.md). Code in the source repo: MIT. The CC BY grant is
additional and does not revoke the MIT grant over the repository.
Free-tier limits belong to their respective services; always confirm
on the official page before depending on a free tier.

## Kaggle

This folder is also the Kaggle package: `kaggle-dataset-metadata.json` is the
CLI metadata template (fill in your Kaggle username in `id` before
`kaggle datasets create -p .`). No upload has been performed by the exporter;
this package is the synced local mirror, kept identical to the site CSV/JSON
by `scripts/export_dataset.py` (`--check` reports drift, `manifest.json`
carries SHA-256 of every mirror file).

## Citation

Cite via `CITATION.cff` in the source repo (https://github.com/Alain314159/freequota), or the archived
Zenodo dataset by zorvanx: concept DOI
[10.5281/zenodo.25769525](https://doi.org/10.5281/zenodo.25769525)
(always the latest version; this version:
[10.5281/zenodo.25769526](https://doi.org/10.5281/zenodo.25769526)).
Hugging Face mirror:
[zorvanx/freequota-free-tiers](https://huggingface.co/datasets/zorvanx/freequota-free-tiers).

```bibtex
@misc{freequota,
  author = {zorvanx},
  title = {FreeQuota — verified free tiers of 628 AI APIs and developer services},
  url = {https://doi.org/10.5281/zenodo.25769525},
  doi = {10.5281/zenodo.25769525},
  note = {Dataset verified against official pricing pages; latest verification 2026-12-30. Dataset CC BY 4.0, code MIT. Site: https://freequota.pages.dev}
}
```
