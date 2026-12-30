-- Waze-style quick reports (one-tap options), stored for human review.
-- A report never edits the dataset by itself. Reporter identity is a
-- salted daily-rotating IP hash only (rate limit + dedupe); raw IP is
-- never stored. The Worker also creates this lazily (ensureReports),
-- so applying this migration is belt-and-braces for a fresh D1.
-- Provider seal + badge verify.json need no table: they read the
-- existing service_claims rows and the bundled dataset.
CREATE TABLE IF NOT EXISTS service_reports(
  id INTEGER PRIMARY KEY, service_id TEXT NOT NULL, option TEXT NOT NULL,
  note TEXT, source_url TEXT,
  status TEXT NOT NULL DEFAULT 'pending_review', -- pending_review|accepted|dismissed
  reporter_hash TEXT NOT NULL, created_at INTEGER NOT NULL,
  reviewed_at INTEGER, review_note TEXT);
CREATE INDEX IF NOT EXISTS idx_service_reports_queue
  ON service_reports(status, created_at);
CREATE INDEX IF NOT EXISTS idx_service_reports_reporter
  ON service_reports(reporter_hash, created_at);
