-- Aggregate analytics counters only: one row per (day, type, normalized key).
-- No cookies, no IP addresses, no user agents, no PII are ever stored.
CREATE TABLE IF NOT EXISTS analytics_counters(
  day TEXT NOT NULL,            -- UTC YYYY-MM-DD
  type TEXT NOT NULL,           -- pageview | search | search_zero
  key TEXT NOT NULL,            -- normalized path (pageview) or query (search*)
  count INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(day, type, key));
CREATE INDEX IF NOT EXISTS idx_analytics_type_day ON analytics_counters(type, day);
