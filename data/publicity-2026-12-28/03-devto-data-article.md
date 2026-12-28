<!--
dev.to article — ready to paste. Compliance design (see
00-README-RULES-VERDICTS.md): AI-assisted articles on DEV must be disclosed
and must NOT promote any business/program/course including your own.
Therefore: pure data article, dataset linked once as reproducible source,
no product pitch, no CTA, no donation/sponsor mention, no site promotion.
In the editor: select the "AI-Assisted (Some AI)" disclosure tier and use
the tags below (max 4). Do not use AI to write comments/replies.
Suggested tags: ai, apis, opensource, abotwrotethis
-->

# I checked 628 official pricing pages. 47% don't say whether a free tier needs a credit card

Free tiers decide what a lot of side projects and prototypes get built on.
So I went through the official pricing pages of 628 AI APIs and developer
services and recorded three fields for each one: the actual limit, whether
a credit card is required, and when the free tier expires. Every entry
links its official source. Here is what the data says.

## A quarter of "free tier" services don't have one

462 of the 628 services (73.6%) have a real free tier. The other 166
(26.4%) do not: trial-only, one-time credits, or a free plan that was cut.
They are worth recording precisely because search results and old blog
posts keep describing them as free.

The gap is not evenly spread. Among LLM APIs, only 24 of 52 (46%) have a
free tier. AI marketing tools are similar: 11 of 24 (46%). Hosting is the
opposite end: 14 of 15 services still offer something free. If your
architecture assumes "there will be a free LLM API", the odds are worse
than a coin flip for any given provider — and the ones that exist are the
ones most likely to be cut next.

## The card question is mostly unanswered

Across all 628 services, the official page states the card requirement
clearly for only about half: 294 say no card is needed, 39 say a card is
required, and 295 (47.0%) do not say at all.

Restricting to the 462 services that actually have a free tier: 252 (54.5%)
explicitly need no card, 11 (2.4%) require one, and 199 (43.1%) leave it
unstated. That unstated bucket is where surprise bills and abandoned
signups live. "Free" with a card on file and no spending cap is a
different product from "free" without one, and pricing pages rarely treat
the distinction as worth a sentence.

My rule while collecting this: if the official page does not say, the
record says "unknown". Guessing "probably no card" is how directories rot.

## "Never expires" is the minority claim worth checking

Of the 462 free tiers, 289 (62.6%) are recorded as never expiring. The
rest reset daily or monthly, are one-time allowances that never replenish,
or expire on a stated schedule. One-time signup credits dressed as a free
tier are the most common trap: the number looks generous until you notice
it never refills.

2026 supplied the cautionary tales. Groq cut its main chat models from
1,000 to 100 requests/day on December 14. Mistral removed its free
Experiment API tier on November 1, the same day Hugging Face removed its
free monthly inference credit. GitHub Models was fully retired on July 30.
Brave Search API removed its free 2,000 queries/month plan on February 1,
and the replacement credit requires a card. A free tier is a pricing
decision, and pricing decisions get revisited.

## How this was collected, and its limits

Each entry was checked against the provider's official pricing or docs
page, and the source URL is stored with the record. A bot re-fetches those
official pages daily — 627 of the 628 entries have an automated check
(610 against the primary pricing page, 17 against a secondary official
page where the primary blocks bots) — and flags pages that changed for
human re-verification. On the most recent run it fetched 609 pages, 22
failed, and 5 were flagged pending review.

The honest limitation: a flag means the page changed, not that the limit
changed. Verifying the new number is still human work. Any dataset like
this is a snapshot with a monitoring system attached, not ground truth.

The full dataset, with sources and verification dates, is open under the
MIT license for anyone who wants to reproduce or extend the analysis:
https://github.com/Alain314159/freequota

## The takeaway

Treat a free tier as data with an expiry date, not as infrastructure.
Record the limit you depend on, whether a card is on file, the date you
verified it, and what you will do when it is cut. In 2026, "when" was
usually the right word.

Which free tier burned you this year — and did its pricing page ever
actually tell you a card was required?

— zorvanx

*Disclosure: this article was drafted with AI assistance, and every number
in it was computed from the dataset linked above and checked before
publishing.*
