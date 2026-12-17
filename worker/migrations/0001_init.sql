CREATE TABLE IF NOT EXISTS pledges(id INTEGER PRIMARY KEY,code INTEGER NOT NULL,base_usdt INTEGER NOT NULL,
 amount_micro INTEGER NOT NULL,name TEXT,ip_hash TEXT,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL,
 status TEXT NOT NULL DEFAULT 'active');
CREATE INDEX IF NOT EXISTS idx_pledges_amount ON pledges(amount_micro,status);
CREATE TABLE IF NOT EXISTS donations(id INTEGER PRIMARY KEY,chain TEXT NOT NULL DEFAULT 'bsc',
 tx_hash TEXT NOT NULL,log_index INTEGER NOT NULL,block_number INTEGER,from_addr TEXT,
 amount_micro INTEGER NOT NULL,name TEXT,pledge_id INTEGER,created_at INTEGER NOT NULL,
 UNIQUE(chain,tx_hash,log_index));
CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT NOT NULL);
