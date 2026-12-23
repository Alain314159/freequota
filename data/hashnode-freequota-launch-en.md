<!--
FreeQuota launch article for Hashnode (zorvanx.hashnode.dev), ready to paste.
Adapted from data/LANZAMIENTO-2026-12-23.md section 2.1 (EN).
Editorial framing on purpose: non-Pro Hashnode blogs are automoderated and
overtly promotional posts can be auto-removed. Keep links as-is (3 total,
no repeated CTA).
Suggested tags (max 5): ai, apis, open-source, web-development, developer-tools
Subtitle suggestion: What the 2026 cuts taught me about treating free tiers as data with an expiry date
-->

# 2026 was a bloodbath for free tiers. I tracked 628 of them so the next cut doesn't break your project

On December 14, Groq cut its free tier for its main chat models from 1,000
to 100 requests per day. No long warning, no grandfathering — if your side
project was built on that limit, it broke that week.

Groq was not an exception. It was the pattern of 2026:

- **Feb 1** — Brave Search API removed its free 2,000 queries/month plan;
  the replacement credit requires a card.
- **Feb 3** — Firebase removed Cloud Storage from the free Spark plan.
- **Apr 14** — Netlify doubled its bandwidth/compute credit rates, halving
  what the 300 free credits buy.
- **Jul 30** — GitHub Models was fully retired: playground, catalog and
  inference API shut down.
- **Aug 1** — Algolia cut free-plan included records from 1,000,000 to 50,000.
- **Nov 1** — Mistral removed its free Experiment API tier; Hugging Face
  removed the free monthly inference credit the same day.
- **Dec 14** — Groq, 1,000 → 100 requests/day.
- **Dec 22** — Chroma Cloud announced it is closing.

There was exactly one raise worth celebrating: Clerk went from 10,000 to
50,000 monthly retained users in February. One raise against that list
tells you the direction of travel.

## Why every "awesome free tier" list is already rotting

The problem is not that lists are wrong on the day they are written. The
problem is that nothing watches them afterwards. Limits get cut, cards
become mandatory, credits gain expiry dates — and the list keeps stating
the old number with total confidence. The three fields that actually
decide whether a free tier fits your project are the ones lists record
worst: the real limit, whether a card is required, and when it expires.

## What I built

FreeQuota is a verified directory of 628 AI APIs and developer services —
462 with a free tier, and 166 documented as having none (trial-only,
credits-only or cut), kept so the absence is recorded instead of
rediscovered. Every entry links its official pricing page, and records
the limit, the card requirement (yes / no / not stated — unknown means
unknown, I would rather mark it than guess) and the expiry.

A bot re-checks the official pages daily where they can be fetched —
627 of the 628 entries have an automated check — and flags the ones that
changed. Honest limitation: flagging is automatic, verifying the new
number is human. A flagged page means "this changed, re-verify it", not
"the limit definitely moved". The change history above is public, with
sources, at https://freequota.pages.dev/changes/ and the whole dataset is
open (MIT) at https://github.com/Alain314159/freequota — browse and
filter at https://freequota.pages.dev/ , no signup.

## The lesson I took from 2026

Treat a free tier as data with an expiry date, not as infrastructure.
Record the limit you depend on, the date you verified it, and what you
will do when it is cut — because in 2026, "when" was usually the right
word.

Which free tier burned you this year, and which service should I add next?

— zorvanx

*Disclosure: this article was drafted with AI assistance and checked
against the official pages linked above before publishing.*
