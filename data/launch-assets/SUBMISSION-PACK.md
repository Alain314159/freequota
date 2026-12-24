# FreeQuota — DevHunt + TinyLaunch submission pack (2026-12-24)

Status: **assets and fields ready; nothing submitted yet.** Both platforms
require an account sign-in, so submission needs the live browser (and, for
TinyLaunch, an email one-time code). This pack is the exact field-by-field
input for that step. Free routes only — if any screen asks for payment,
stop and stay on the free route. Public signature: **zorvanx**. No fake
identity. AI assistance is disclosed in the copy below.

Checked 2026-12-24: web search found no existing FreeQuota listing on
either site (`site:devhunt.org FreeQuota`, `site:tinylaunch.com
FreeQuota`); re-check inside each platform before submitting to avoid a
duplicate.

## Assets (this folder)

Generated 2026-12-24 from the site's own files (local render of `site/`,
no live site visit): the logo is the site favicon identity (📡 on
`#171221`, from `site/favicon.svg`) rendered square; screenshots are real
renders of the local site with the live dataset (628 services, last
verified 2026-12-24). Reproduce with `make_assets.py`.

| File | Size | Use |
|---|---|---|
| `logo-512.png` | 512×512, 51,196 B | **TinyLaunch logo** (PNG/JPG/WebP, ≤209,715 B — passes) and general use |
| `logo-220.png` | 220×220, 16,274 B | **DevHunt logo** (220×220 per submission guides) |
| `logo-1024.png` | 1024×1024, 139,244 B | High-res spare |
| `screenshot-1-home.png` | 1600×1000 | Home: search + filters. Upload **first** on DevHunt (first image = social preview) |
| `screenshot-2-cards.png` | 1600×1000 | Service cards with real limits (Services 628) |
| `screenshot-3-table.png` | 1600×1000 | Compare-as-table view (462 with a free tier) |
| `screenshot-4-changes.png` | 1600×1000 | Recent free-tier changes page |
| `banner-og-1200x630.png` | 1200×630 | Copy of the site's existing `site/og.png`; banner/social only — **not** a logo (TinyLaunch explicitly rejects og:image as logo) |

## Canonical fields (copy verbatim)

- Name: `FreeQuota`
- Website URL: `https://freequota.pages.dev/`
- GitHub repo: `https://github.com/Alain314159/freequota`
- Slogan / headline: `Verified free tiers, checked daily for changes`
- Tagline (47 chars, TinyLaunch limit 60): `Verified free tiers for 628 AI and dev services`
- Short description: `Tracks real free-tier limits, card requirements and expiry for 628 AI APIs and developer services, re-checked daily against official pricing pages.`
- Long description (plain text): `FreeQuota tracks 628 AI APIs and developer services with their real free-tier limits, card requirements and expiry dates, each verified against the official pricing page with the source linked. 462 services have a free tier and 166 are documented as having none, so the absence is recorded instead of rediscovered. A bot re-checks the official pages daily (627 of 628 entries covered) and flags changes for human re-verification, so a cut surfaces instead of silently breaking your project. The dataset is open source (MIT), the site is free, and there is no signup. Built by zorvanx with AI assistance; the numbers are checked against the official pages.`
- Tags: `free tier, AI APIs, developer tools, open source, dataset, API pricing`
- Pricing: `Free` (if Free vs Open Source is mutually exclusive, choose
  Free and keep "MIT" in the description)
- Maker / author name: `zorvanx`
- Contact email: **[not in this pack — Alain confirms which email at
  submission time; never invent one]**

First comment (both platforms):

> I built FreeQuota after free tiers kept getting cut without warning.
> It tracks 628 AI APIs and dev services with the real limit, whether a
> card is required, and when the free tier expires — verified against
> the official pricing pages and re-checked daily by a bot, with
> changes flagged for human re-verification. 166 entries are documented
> as having no free tier at all, so you don't rediscover that the hard
> way. The dataset is open source (MIT) and there's no signup. Built
> with AI assistance; the numbers are checked against the official
> pages. Which services am I missing? — zorvanx

---

## 1. DevHunt — free listing only, do not pay the $49 launch

Requirements verified 2026-12-24 against DevHunt's own pages
(https://devhunt.org/faq and its developer launch guide, updated
2026-12-08):

- Developer tools only; open-source projects and APIs are explicitly
  accepted. FreeQuota qualifies as an open-source dataset/tool for
  developers.
- **Listing is free**: permanent page at `devhunt.org/tool/<slug>`,
  nofollow link. **A launch week costs $49** (chosen week, newsletter,
  dofollow link, X post); super boosts cost more. Per the official FAQ
  there is no free launch week — some third-party guides still describe
  a ~6-month free queue, which conflicts with the official pages.
  **Rule for submission: take the free listing; if the form offers a
  free queue week, take it; the moment it asks for $49 (or any amount),
  stop — do not pay.**
- Sign-in required to submit: GitHub, Google, or a one-time email link
  (submit page: https://devhunt.org/account/tools/new, "Free to
  submit"). This is the blocker for a non-browser agent.
- Form: paste website URL (it drafts the listing — rewrite the draft
  with the canonical copy above), tool name, short slogan, website URL,
  optional GitHub repo URL, quick description (HTML supported),
  pricing type, optional categories, logo + screenshots (guides say
  logo 220×220 and at least 3 screenshots; first screenshot is the
  social preview), optional demo video (skip), first comment, launch
  week/plan (free listing only, see above).

Field by field:

1. Sign in: GitHub or Google account Alain authorizes (public identity
   zorvanx where the platform shows a name).
2. Website URL: `https://freequota.pages.dev/`
3. Tool name: `FreeQuota`
4. Slogan: `Verified free tiers, checked daily for changes`
5. GitHub repo URL: `https://github.com/Alain314159/freequota`
6. Description: the long description above (HTML allowed; keep it as
   plain paragraphs, no marketing claims beyond it).
7. Pricing type: `Free` (or `Open Source` if that is a separate option
   and Free is not required — prefer Free).
8. Categories: choose from the live list only; prefer the closest to
   API / Open Source / AI if present. Do not invent category names.
9. Logo: `logo-220.png` (use `logo-512.png` if it asks for larger).
10. Screenshots, in this order: `screenshot-1-home.png`,
    `screenshot-2-cards.png`, `screenshot-3-table.png`,
    `screenshot-4-changes.png`.
11. Demo video: leave empty.
12. First comment: the first comment above.
13. Plan/week: free listing (or free queue week if offered). **Never
    the $49 launch or a super boost.**
14. After submitting: record the permanent `devhunt.org/tool/<slug>`
    URL and date here. Do not embed any DevHunt badge on the site or
    README without Alain's explicit yes.

## 2. TinyLaunch — free Standard launch, account + email OTP required

Requirements verified 2026-12-24 against TinyLaunch's official agent
guide (https://www.tinylaunch.com/llms.txt, crawled 2026-12-10) and
current submission guides:

- Account required: email + 6-digit one-time code (web UI also offers
  Google/GitHub/X OAuth), then a maker profile. This OTP step is the
  blocker for a non-browser agent — Alain must supply/confirm the
  email and read back the code, or sign in himself in the browser.
- **Standard launch is free** (~4-week queue, several days on the
  homepage). Premium is $39 and add-ons cost extra: **choose Free,
  add-ons "None — $0", never pay.**
- Their agent guide requires the user to explicitly confirm: product
  URL, email, maker fields, category, tier (Free/Premium), launch
  date from the real list, and a final explicit "Submit". It also says
  to show the user the chosen logo before sending. The logo here is
  derived from the site's own favicon (not og:image, not a generated
  placeholder), per that guidance.
- Field limits: name 1–30 chars, tagline 1–60, description 1–10,000
  chars restricted HTML (**no links** in the description), logo
  PNG/JPG/WebP ≤209,715 B, exactly one category. Optional gallery
  images (up to 3) exist in the web UI per current guides.
- Confirm-you-won't-self-upvote checkbox in the UI: check it, and
  don't self-upvote.
- Badge/backlink: free launches only get the badge + dofollow backlink
  if they finish top 3 and embed the badge. **Do not embed any badge
  without Alain's explicit yes.**

Field by field (web UI https://www.tinylaunch.com/submit, or the
official API below):

1. Email: [Alain-confirmed email]; enter the 6-digit OTP that arrives.
2. Maker profile: firstName `zorvanx`, lastName skip, handle
   `zorvanx` (5–20 chars, check availability; if taken, ask Alain —
   don't invent a variant silently), xHandle skip.
3. Startup name: `FreeQuota`
4. Tagline: `Verified free tiers for 628 AI and dev services`
5. Website URL: `https://freequota.pages.dev/`
6. Description (HTML, no links): use `tinylaunch.json` in this folder
   (same text as the long description, wrapped in paragraphs, AI
   assistance disclosed).
7. Logo: `logo-512.png` (51,196 B, under the 209,715 B cap).
8. Optional images: `screenshot-1-home.png`,
   `screenshot-2-cards.png`, `screenshot-3-table.png`.
9. Category: `Developer Tools` (category_id `3` in the API; the other
   plausible match is `AI & Machine Learning`, id `2` — Developer
   Tools is the closer fit; confirm the exact name in the live list).
10. No-self-upvote checkbox: checked.
11. Launch type: `Standard Free`; add-ons Directory Submissions and
    AI Visibility Audit: `None — $0`; on any upsell choose
    "Continue with free launch".
12. Launch date: the first date with `bookable_free` available that
    Alain accepts (from the live list, never typed by hand).
13. After submitting: record launch id, public
    `https://www.tinylaunch.com/launch/<id>` URL and date here.
    Moderator review happens before full visibility.

API alternative (official, for an agent with the OTP): `POST
/api/v1/auth/request-code`, `POST /api/v1/auth/verify`, `GET/POST
/api/v1/maker`, `POST /api/v1/startups` (body in `tinylaunch.json`,
logo as `{"filename": "logo-512.png", "content_base64": ...}`),
`GET /api/v1/launch-dates` (filter `bookable_free === true`), `POST
/api/v1/launches` with `{startup_id, date}` and **no** `premium`
field. Keep the access token in memory only, never on disk.

## Blockers summary (what the browser step needs)

1. DevHunt: sign-in (GitHub/Google/email link) + the form itself.
   Free listing only; stop at any payment screen.
2. TinyLaunch: Alain-confirmed email + OTP code (or OAuth sign-in),
   maker handle availability, explicit Free tier + launch-date choice,
   final Submit confirmation.
3. Both: re-check for an existing FreeQuota listing inside the
   platform first; no badge embedding on freequota.pages.dev or the
   README without Alain's yes; record resulting URLs/dates in this
   file after submission.
