# Retention round A (2026-12-29)

Implemented in own files only (parallel rounds own index.js/gen_pages.py):
- `worker/src/account.js` — passwordless magic-link account (single-use
  15-min token via outbox/Himalaya, hashed 30-day session, no password),
  favorites sync (merge with local Mi Stack), opt-in public stack,
  README card SVG + Markdown snippet, account deletion.
- `site/retention.js` + `/account/`, `/stack0/`, `/quiz/` and ES twins.
  Stack-0: one verified free pick per category, $0 inside stated quotas,
  unknown card labelled never guessed. Quiz: verified fields only
  (use_cases, card_required, access_type, trains_on_data_free).

Wiring done 2026-12-29 (account route in index.js, account outbox in
follow_dispatch.py, footer/home/sitemap links via gen_pages.py).
Original parent wiring list:
1. `worker/src/index.js`: import { handleAccount } from "./account.js";
   route `const acc = await handleAccount(req, env); if (acc) return acc;`
   alongside handleNewsletter/handleClaim. Include account.js in the
   Worker module upload.
2. `scripts/follow_dispatch.py`: add `/api/account/outbox` to the
   outbox list it drains via Himalaya (same admin-secret pattern).
3. Link /account/, /stack0/, /quiz/ from home/footer + sitemap-core
   via gen_pages.py when that file's owner round closes.

Tests: `node --test worker/test/account.test.js` (3/3).
