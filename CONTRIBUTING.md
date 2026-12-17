# Contributing

Free tiers change constantly — that's the whole point of this project.
Corrections and additions are very welcome.

## Report a changed or missing free tier

Open an issue with the **Free tier change** template, or send a PR editing
`data/services.json`. Every entry needs:

- `free_tier`: the concrete limit (numbers, not "generous free tier")
- `card_required`: true/false, only if an official page states it (else null)
- `expires`: e.g. "never", "12 months", "$5 credit, 30 days"
- `source_url`: the official pricing/docs page proving the limit
- `verified_at`: today's date

**No official source, no merge.** Secondary blogs don't count as proof;
they're a hint to go check the official page.

## How the daily bot works

`scripts/check.py` fetches every `source_url` daily and hashes the visible
text. When a page changes, it flags the service in `data/changes.json` for
human re-verification. It never edits limits by itself.
