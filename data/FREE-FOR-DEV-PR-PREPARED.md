# free-for-dev PR — prepared, NOT sent (needs Alain's channel yes)

Status 2026-12-29: prepared only. Do not open this PR from Muse.

## Why it is not sent

- ripienaar/free-for-dev CONTRIBUTING: "If you open a Pull Request that
  was written using AI or does not use this form we will close it
  without reviewing it or discussing it." AI-written submissions are
  prohibited; the PR template has a mandatory anti-AI checkbox.
  Muse therefore cannot author or submit it. Only a human-written
  submission by Alain himself, in his own words, could comply.
- Eligibility is doubtful anyway: the list is for SaaS services with
  a permanent free tier. FreeQuota is a free directory/API/dataset,
  not a SaaS product with a pricing page. A maintainer may reject it
  as a directory/toolbox. That is their call, stated honestly here.

## If Alain decides to submit it himself (his words, his yes)

1. Fork ripienaar/free-for-dev, edit README.md, add ONE line in
   alphabetical order in the closest section (check current section
   names first; candidates: "APIs, Data, and ML" / developer tools).
2. Candidate line (rewrite in his own words before using):
   `* [FreeQuota](https://freequota.pages.dev/) — Verified directory
   of free tiers for AI APIs and developer services: concrete limits,
   card requirement and expiry per service, checked against official
   pricing pages; free JSON API, MCP and MIT dataset.`
3. Fill every box of the PR template truthfully (SaaS? free tier not
   trial? pricing visible? contact? privacy policy:
   https://freequota.pages.dev/privacy/).
4. Answer maintainer comments; accept rejection if it comes.

Facts he can cite: 628 services tracked, 462 with a real free tier,
verified against official pages with date+source per record, MIT
dataset, Zenodo DOI 10.5281/zenodo.25769525, signed zorvanx.
