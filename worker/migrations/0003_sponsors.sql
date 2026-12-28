-- Sponsor registry: one exclusive founding slot, 29 USDT / 30 days.
-- A sponsor is registered only after manual copy approval (admin endpoint,
-- SPONSOR_ADMIN_SECRET); the payment is then confirmed automatically
-- on-chain (RPC quorum + 30 confirmations, exact amount, matched by hash)
-- and excluded from donations. The worker also creates this table lazily
-- (ensureSponsors), so applying this migration is belt-and-braces.
CREATE TABLE IF NOT EXISTS sponsors(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, tagline TEXT NOT NULL, link TEXT NOT NULL,
  amount_micro INTEGER NOT NULL, period_days INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'accepted', copy_approved_at INTEGER NOT NULL,
  accepted_at INTEGER NOT NULL, reserved_until INTEGER,
  tx_hash TEXT UNIQUE, log_index INTEGER, block_number INTEGER, from_addr TEXT,
  paid_confirmed_at INTEGER, starts_at INTEGER, ends_at INTEGER,
  confirm_token_hash TEXT);
CREATE INDEX IF NOT EXISTS idx_sponsors_status ON sponsors(status);
