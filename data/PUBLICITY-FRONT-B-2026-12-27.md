# FreeQuota publicity front B — directories + dataset mirrors (2026-12-27)

Scope: API/email only, no browser, no spending, no fake identity, public
signature zorvanx, AI assistance disclosed. Canonical data re-verified
2026-12-27 from `data/services.json`: 628 services, 462 with a free tier,
166 documented with none, latest `verified_at` 2026-12-27.
Site: https://freequota.pages.dev/ · Repo: https://github.com/Alain314159/freequota
HF dataset: zorvanx/freequota-free-tiers (already public).
Contact email used where a private contact was required: zorvanx1@gmail.com
(the zorvanx email Alain chose 2026-12-27; Himalaya account `zorvanx` exists
but its token is broken — envelope list fails in Ortie — so no email could
be sent from the zorvanx identity in this front).

Already done before this front (do not duplicate): DevHunt free listing,
TinyLaunch free (launch date 2027-01-25), FutureTools and Launching Next
in review, Console.dev pitch sent 2026-12-24 with auto-ack, 4 awesome-list
PRs (1 merged), Medium + Hashnode articles, HF dataset.

## Executed in this front (receipts)

1. **PostLaunchKit** — official agent API, free, human review, no account,
   no badge required (badge only turns the link dofollow; not added).
   Checked first: `GET /api/v1/projects?q=FreeQuota` = 0 results.
   `POST https://postlaunchkit.com/api/v1/submit` → 202
   `{"status":"pending_review","id":"5ddf273c-e0e4-4918-a6cf-e288fbd9686f"}`
   Status: https://postlaunchkit.com/api/v1/submissions/5ddf273c-e0e4-4918-a6cf-e288fbd9686f
   (re-checked: still `pending_review`). Category `developer`, contact
   zorvanx1@gmail.com (private), built_by zorvanx, AI assistance disclosed,
   pricing stated honestly (free, MIT dataset, optional labelled sponsor).
2. **Stepthrough AI tools directory (ynteractive.com)** — official free
   submit API for agents, no key/account/CAPTCHA. Checked first: directory
   search `FreeQuota` = 0 matches in both AI-tools and SaaS directories.
   Dry-run validated, then real `POST .../functions/v1/submit-tool` → 200
   `{"ok":true,"status":"received","submission_id":3158}`,
   `newsletter_opt_in:false`, category `Coding & developer`, description
   states it is a dataset/directory (not an AI tool itself) and discloses
   AI assistance. **Blocker to go live:** they email zorvanx1@gmail.com
   within a day or two and list only after the maker replies to that
   email. That reply needs the Gmail web session (Himalaya zorvanx token
   broken). Expected page if accepted:
   https://ynteractive.com/content/ai-tools/coding-developer
3. **Software Heritage mirror** — anonymous Save Code Now API, no account.
   Origin was 404 (not archived); `POST /api/1/origin/save/git/url/https://github.com/Alain314159/freequota/`
   → 200, save request id 2817818, status accepted → running.
   Track: https://archive.softwareheritage.org/api/1/origin/save/2817818/
   Archived copy will live under
   https://archive.softwareheritage.org/browse/origin/https://github.com/Alain314159/freequota
   Repeat the POST after major releases to refresh the snapshot.

## Tried, blocked

- **MadeWithStack** (agent API, free manual review): both
  `GET /api/v1/search?q=FreeQuota` and `GET /api/v1/tools` returned
  503 `usage_exceeded` on 2026-12-27. Not retried in a loop. Payload ready
  below; retry once on a later day, first re-checking search + valid
  tool_slugs (do not guess slugs).
- **Email directories**: no email sent. The only working Himalaya sender
  is the personal Gmail account; sending signed zorvanx from it would
  associate the personal address. The zorvanx Himalaya account has no
  valid token. Fix that first, then the email pack below can go out.

## Browser pack (free, no account, no badge, no CAPTCHA on record)

Copy fields from `data/launch-assets/SUBMISSION-PACK.md` (canonical copy,
logo-512.png, screenshots). Contact email: zorvanx1@gmail.com. Re-check
inside each site for an existing FreeQuota listing before submitting
(web search found none on 2026-12-27). Never pay an upsell; never add a
badge without Alain's yes.

1. **AI SaaS Radar** — https://aisaasradar.com/submit — best fit: software
   does not have to use AI (labelled "No AI" without a visible AI
   feature), free, no account, checked about daily, same-day listing
   observed 2026-12-27, nofollow link. Fields: Product name `FreeQuota`,
   Website `https://freequota.pages.dev/`, Category: closest to
   Developer Tools / Data (pick from live list), Price `Free`,
   What it does: canonical short description + "open-source MIT dataset",
   Tags: `free tier, AI APIs, developer tools, open source, dataset`,
   email zorvanx1@gmail.com, **tick "Don't email me about paid options"**.
   Note: policy wants a contact on the site and a privacy policy if it
   handles personal data — verify both are visible before submitting.
   Optional paid review on next page: decline.
2. **AI DevList** — https://aidevlist.io/submit — editorial weekly list of
   links for AI engineers; accepts open-source projects. Fields: URL
   `https://freequota.pages.dev/`, Title `FreeQuota — verified free tiers
   for 628 AI APIs and dev services`, name `zorvanx`, email
   zorvanx1@gmail.com, note: one line + dataset link
   (huggingface.co/datasets/zorvanx/freequota-free-tiers) + AI-assistance
   disclosure. No promise of publication.
3. **AppDirectory.org** — https://appdirectory.org/get-listed — curated
   free web apps / apps with a free tier only; review may take months;
   submit once only. Use canonical copy; pricing Free.
4. **SaaS Place** — https://saasplace.io/submit/ — hand review within 3
   business days, free. Tagline max 60 chars, no superlatives:
   `Verified free tiers for 628 AI and dev services` (47). Description
   2–3 sentences from canonical copy. Categories: pick up to 2 from live
   list (Developer Tools / Data). Pricing Free. Role: maker (zorvanx).
5. **tools8020** — https://tools8020.com/submit/ — opinionated, tests and
   scores tools, replies within 5 business days, mainstream business
   categories (weak fit; optional). Fields include role and "why it
   earns a spot": answer with the daily re-verification + documented
   absences, disclose AI assistance.
6. **Hau AI** — https://hau.xyz/submit — guest submission, no account or
   email, human review ~48h, dofollow. AI-tools-only framing: submit as
   a developer resource about AI APIs, honestly described; rejection as
   an aggregator is possible. Logo: logo-512.png.
7. **AI Compare / aibrew** — https://aicompare.to/submit ·
   https://www.aibrew.io/submit — free, no account, hand review 1–5
   business days, AI-products-only (same aggregator-rejection risk as
   FutureTools). Optional, one submission each, canonical copy.

## Email pack (send only from a working zorvanx mailbox, via Himalaya)

- **All My Faves** — suggestion email to info@allmyfaves.com, editorial
  consideration, paid featuring optional (decline). Subject:
  `Suggestion: FreeQuota — verified free tiers for 628 AI/dev services`.
  Body: 3 lines (what it is, URL, free/MIT, built by zorvanx with AI
  assistance, numbers checked against official pages).
- Do not re-email Console.dev (already in review since 2026-12-24).

## MadeWithStack retry payload (when API stops returning 503)

POST https://www.madewithstack.com/api/v1/submit with name `FreeQuota`,
url `https://freequota.pages.dev/`, description = canonical short
description + AI-assistance disclosure, email zorvanx1@gmail.com,
tool_slugs = only slugs confirmed live from `GET /api/v1/tools`
(e.g. a Cloudflare/Claude slug if present — verify, never guess),
founder_name `zorvanx`, audience_tags `["for-developers"]`.
Qualification claim only if truthful in their terms (agent-built);
otherwise submit as a plain listing. Free tier only; ignore upgrade_url.

## Skipped, with reason (checked 2026-12-27)

- **SaaSolution**: stopped taking new products in December 2026; site
  goes offline February 2027. Do not submit.
- **Tiny Startups agent API**: agent submissions have no free launch
  (from £69) and free subdomains are refused. Do not submit.
- **ScratchDB**: free listing now requires their badge on the site
  (checked live 2026-12-27; older records said optional). Needs Alain's
  badge decision; paid fast-track $19 not authorised.
- **Another Directory**: API submission is free only with their badge on
  a public page of the site; without badge it is $12+. Needs Alain's
  badge decision. (Their check endpoint can validate a draft without
  saving; do not create an unpublished draft that expires in 30 days.)
- **Listicle**: not executed in this front.
- **SaaSHub / AlternativeTo**: already ruled out (free subdomain rejected
  + human must submit; directories of AI tools declined).
- **Agents.NET / MCPMails / Shyft**: AI agents / MCP servers only;
  FreeQuota is neither. Do not mislabel it.
- **Yesaas / Zearches**: subdomains share one profile / one submission
  per domain — a pages.dev listing would not be FreeQuota's own. Skip.
- **SaaShelf**: rejects scraped directories; FreeQuota is a verified
  original dataset, but the classification risk plus claim-to-follow
  flow makes it optional at best.

## Dataset mirrors

Existing: GitHub repo (MIT), HF zorvanx/freequota-free-tiers, site with
schema.org Dataset JSON-LD already present (checked in `site/`), so
Google Dataset Search markup needs no action. Software Heritage mirror
requested in this front (above).

### Zenodo — feasible, best DOI route, needs one browser account step
- Free (CERN), DOI per version + concept DOI, files up to 50 GB.
- Account required: sign up with GitHub (Alain314159, display zorvanx),
  ORCID, or local account (username, full name, affiliation, email,
  password; email confirmation required before first upload). No Zenodo
  account/token was found in memory/workspace, so this cannot be done
  API-only today.
- Two routes after account creation:
  a) GitHub integration: link account, enable the freequota repo, each
     GitHub release is archived with a DOI. Lowest maintenance.
  b) Direct deposit via API with a personal token (scopes deposit:write,
     deposit:actions): create deposition, upload
     `data/hf-kaggle/services.csv` + `services.json` + README + LICENSE,
     set metadata, publish. Published records cannot be deleted; new
     versions get new DOIs.
- Creator name decision for Alain: citation creator can be `zorvanx`
  (pseudonym, consistent with public signature) — confirm before
  publishing, since DOI metadata is permanent. Affiliation optional.
- Ready metadata: title `FreeQuota — verified free tiers of 628 AI APIs
  and developer services`, resource type Dataset, license MIT,
  keywords free-tier, AI APIs, developer tools, pricing, dataset,
  description = canonical long description + column list from
  `data/hf-kaggle/README.md`, related identifiers: site URL, repo URL,
  HF dataset URL.

### Figshare — feasible, second DOI option
- Free for individual researchers (up to 20 GB), DOI on publish, API with
  personal token after account creation (browser step). Same files and
  metadata as Zenodo. Only worth it if a second DOI is wanted; one DOI
  (Zenodo) is enough for citation.

### Kaggle — blocked as known
- Package ready in `data/hf-kaggle/` (kaggle-dataset-metadata.json needs
  the real Kaggle username in `id`). Publishing requires a phone-verified
  account + API token. No workaround without fake identity; do not use
  temporary/VoIP numbers.

### OpenML — possible but poor fit, not recommended
- Free account + API key, upload via openml-python. OpenML is for ML
  datasets/tasks; FreeQuota has no target variable or ML task, so it
  would be an off-topic tabular dump with little discovery value.
  Prepare only if Alain explicitly wants every mirror.

### Internet Archive — feasible after account
- Free account, IA-S3 keys from archive.org/account/s3.php, then API
  upload of a versioned zip (services.csv/json + README + LICENSE) with
  metadata (creator zorvanx, license MIT). Good permanent mirror, no DOI.

### Dataverse (Harvard) / data.world — possible, low priority
- Harvard Dataverse: researchers from any institution can deposit, DOI,
  account + API token, required citation fields (title, author,
  description, contact email, subject). data.world: account + API token,
  dataset create/upload via API, DOI association possible. Both duplicate
  Zenodo's value; skip unless Alain wants maximum mirrors.

### OSF — closed for this use
- No new OSF projects/components since 2026-11-16; existing projects
  read-only from 2027-02-19. Do not start there.

## Decisions needed from Alain / parent
1. Reply to the Stepthrough confirmation email at zorvanx1@gmail.com
   (listing only goes live after that reply).
2. Zenodo: create/link account via GitHub in browser, choose GitHub
   integration vs direct deposit, confirm creator name `zorvanx` for the
   permanent DOI metadata.
3. Badge decisions (ScratchDB, Another Directory, PostLaunchKit dofollow)
   — none added in this front.
4. Fix Himalaya zorvanx token so email submissions can go out as zorvanx.
