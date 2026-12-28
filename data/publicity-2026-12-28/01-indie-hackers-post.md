<!--
Indie Hackers post — ready to paste after confirming the zorvanx account
and creating the FreeQuota product page. Post as a milestone/discussion.
Rules verdict: see 00-README-RULES-VERDICTS.md. Update the numbers on
posting day (README + data/bot-status.json). Stay online to answer comments
yourself; do not use AI to write replies without disclosing it.
-->

# I tracked 628 free tiers because they keep getting cut under my projects. Revenue so far: $0. What would you charge for this?

Free tiers are where my side projects live, and 2026 kept pulling the rug:

- Dec 14: Groq cut its free tier for its main chat models from 1,000 to
  100 requests/day.
- Nov 1: Mistral removed its free Experiment API tier; Hugging Face removed
  its free monthly inference credit the same day.
- Jul 30: GitHub Models was fully retired.
- Feb 1: Brave Search API removed its free 2,000 queries/month plan; the
  replacement credit requires a card.

Every "awesome free tier" list I found stated the old numbers with total
confidence. Lists don't rot because they were wrong on day one — they rot
because nothing watches them afterwards.

So I built FreeQuota: a directory of 628 AI APIs and developer services
where every entry records the real limit, whether a card is required
(yes / no / not stated on the official page — unknown means unknown, I
would rather mark it than guess), and when it expires, with a link to the
official pricing page. 462 have a free tier; 166 are documented as having
none (trial-only, credits-only or cut) and stay listed on purpose, so the
absence is recorded instead of rediscovered.

The part that makes it different from a list: a bot re-checks the official
pages daily — 627 of the 628 entries have an automated check — and flags
pages that changed for human re-verification. Honest limitation: flagging
is automatic, verifying the new number is human. A flag means "this
changed, re-verify it", not "the limit definitely moved".

Where it stands, with real numbers: the dataset is open (MIT), the site is
free with no signup, donations so far are $0, and I have a founding
sponsorship slot at 29 USDT for 30 days (always labelled; paid placement
never affects ranking, inclusion or the recorded limits). Nobody has taken
it yet. I am not going to pretend that is traction — it is a useful thing
looking for its first paying supporter.

What I learned building it: the three fields developers actually decide on
— limit, card, expiry — are the ones pricing pages state worst. Of the 462
services with a free tier, 43% do not say on their official page whether a
card is required. That one missing field is most of the product.

My genuine question for this community: what would you charge for this, and
to whom? Sponsorship sold to listed providers, a paid change-alert tier for
teams depending on free tiers in production, or keep it donation-only and
treat it as reputation? If you run a directory or a data product, what
actually converted for you?

Browse and filter (no signup): https://freequota.pages.dev/
Dataset: https://github.com/Alain314159/freequota

— zorvanx

*Disclosure: I built FreeQuota, and this post was drafted with AI assistance
and checked against the official pages and my own dataset before posting.*
