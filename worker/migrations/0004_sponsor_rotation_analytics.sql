-- 3 rotating founding sponsor slots + 50-click guarantee + analytics
-- uniques/sessions. The Worker also creates/adds all of this lazily
-- (ensureSponsors/ensureAnalytics), so this migration is belt-and-braces
-- for a fresh D1. For an existing sponsors table the Worker adds the new
-- columns itself (SQLite has no ADD COLUMN IF NOT EXISTS).
CREATE TABLE IF NOT EXISTS sponsors(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, tagline TEXT NOT NULL, link TEXT NOT NULL,
  amount_micro INTEGER NOT NULL, period_days INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'accepted', copy_approved_at INTEGER NOT NULL,
  accepted_at INTEGER NOT NULL, reserved_until INTEGER,
  tx_hash TEXT UNIQUE, log_index INTEGER, block_number INTEGER, from_addr TEXT,
  paid_confirmed_at INTEGER, starts_at INTEGER, ends_at INTEGER,
  confirm_token_hash TEXT, logo_url TEXT, founding INTEGER NOT NULL DEFAULT 0,
  guarantee_target INTEGER NOT NULL DEFAULT 50, price_locked_until INTEGER,
  extension_starts_at INTEGER, extension_ends_at INTEGER,
  extension_granted_at INTEGER, extension_reason TEXT);
CREATE TABLE IF NOT EXISTS sponsor_metrics_daily(
  sponsor_id INTEGER NOT NULL, day TEXT NOT NULL, kind TEXT NOT NULL,
  count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(sponsor_id, day, kind));
CREATE TABLE IF NOT EXISTS sponsor_click_dedupe(
  sponsor_id INTEGER NOT NULL, day TEXT NOT NULL, dedupe_hash TEXT NOT NULL,
  PRIMARY KEY(sponsor_id, day, dedupe_hash));
CREATE TABLE IF NOT EXISTS analytics_visitors(
  visitor_hash TEXT PRIMARY KEY, first_day TEXT NOT NULL, last_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS analytics_visitor_days(
  visitor_hash TEXT NOT NULL, day TEXT NOT NULL, pageviews INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(visitor_hash, day));
CREATE TABLE IF NOT EXISTS analytics_sessions(
  session_hash TEXT NOT NULL, day TEXT NOT NULL, pageviews INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(session_hash, day));
