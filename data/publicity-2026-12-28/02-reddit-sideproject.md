<!--
Reddit — DO NOT POST until: (1) the zorvanx account is confirmed as Alain's
with some non-promotional history/karma, (2) live rules/sidebar/pinned posts
re-read on posting day, (3) numbers updated. Verdicts for all subs:
00-README-RULES-VERDICTS.md. Never cross-post the same text same-day.
Answer comments yourself, in the moment.
-->

# r/SideProject — ready text (gated, see above)

**Title (sidebar format):**
FreeQuota - I verify 628 free tiers daily so cuts don't break your project

**Body:**

Hi r/SideProject — I built this, so disclosure up front.

On Dec 14, Groq cut its free tier for its main chat models from 1,000 to
100 requests/day. That was the last straw in a year of cuts (Mistral and
Hugging Face removed free tiers on Nov 1, GitHub Models shut down Jul 30,
Brave Search API killed its free plan Feb 1). Every free-tier list I found
still stated the old numbers.

FreeQuota is my fix: 628 AI APIs and developer services, each entry
recording the real limit, whether a card is required (yes / no / not stated
on the official page — unknown stays unknown, no guessing), and when it
expires, linked to the official pricing page. 462 have a free tier; 166
are documented as having none and stay listed so you don't waste an
afternoon rediscovering that.

What makes it more than a list: a bot re-checks the official pages daily
(627/628 entries covered) and flags changed pages for human
re-verification. Honest limit: the bot flags, a human verifies the new
number — a flag doesn't prove the limit moved.

It's free, no signup, and the dataset is open (MIT):
https://freequota.pages.dev/
https://github.com/Alain314159/freequota

Feedback I actually want:
1. Which service is missing that you depend on?
2. Would a "changed this week" view or email alerts for services you use
   be worth paying for, or is the directory enough?
3. Is the card-required filter the first thing you'd reach for, or is it
   just me?

— zorvanx

*Disclosure: this post was drafted with AI assistance and checked against
the official pages linked in the dataset before posting.*

---

# Variants and skeletons for other subs (adapt, never copy-paste)

## r/coolgithubprojects (gated, days after SideProject)
Link the repo first, not the site. Title idea:
[Directory] FreeQuota - 628 free tiers verified daily against official pages
Body: shorten the SideProject text to problem -> how the bot works ->
repo link -> one feedback question. Mention MIT.

## r/sideprojects (plural, gated)
Same substance as SideProject plus: required flair, explicit tech/resources
line (static site, open MIT dataset in JSON, daily checker bot), no
affiliate links, no "DM me". Ownership transparency is already in line one.

## r/EntrepreneurRideAlong (gated)
Story format, not an announcement: adapt the Indie Hackers post
(01-indie-hackers-post.md) — cuts, building the tracker, $0 so far, the
monetization question. Do not paste it verbatim.

## r/opensource — SKELETON ONLY, Alain writes it himself
Recent rule reads: Promotional flair, self-promo ~10% of activity,
OSI-licensed repo, AI-generated content treated as low-effort/prohibited.
So no ready text. Points to cover in his own words: what the dataset is,
MIT license, how the daily checker works and its limits, how to contribute
a correction with an official source, repo link. Use the Promotional flair.

## r/webdev — SKELETON ONLY, Alain writes it himself, Showoff Saturday
Projects not products, no commercial promotion (no sponsor/donation
mention at all), AI-written posts banned in recent rule reads. Points to
cover in his own words: the problem, the comparator/filters he built, the
daily-checker approach, what feedback he wants. Saturday only, correct flair.

## r/SaaS and r/indiehackers — do not post now
r/SaaS: 1 mention/3 links per 60 days, affiliation disclosed, AI text
banned — skip. r/indiehackers: one self-promotion post per product with
Self Promotion flair — save the single shot for when there are results
to report.
