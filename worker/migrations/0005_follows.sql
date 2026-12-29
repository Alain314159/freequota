-- Follow-a-service verified-change alerts. Worker also creates these
-- lazily (ensureFollows); migration is belt-and-braces for a fresh D1.
-- Email/webhook target is stored only with explicit consent, only to
-- send the alerts the user asked for; unsubscribe deletes the row.
CREATE TABLE IF NOT EXISTS follows(
  id INTEGER PRIMARY KEY, service_id TEXT NOT NULL,
  channel TEXT NOT NULL, target TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending', -- pending|active
  token_hash TEXT NOT NULL, created_at INTEGER NOT NULL,
  confirmed_at INTEGER, UNIQUE(service_id, channel, target));
CREATE TABLE IF NOT EXISTS follow_deliveries(
  follow_id INTEGER NOT NULL, change_key TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued', -- queued|sent|failed
  created_at INTEGER NOT NULL, sent_at INTEGER,
  PRIMARY KEY(follow_id, change_key));
CREATE TABLE IF NOT EXISTS follow_outbox(
  id INTEGER PRIMARY KEY, follow_id INTEGER NOT NULL,
  kind TEXT NOT NULL, -- confirm|alert
  change_key TEXT, payload TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued', -- queued|sent
  created_at INTEGER NOT NULL, sent_at INTEGER);
