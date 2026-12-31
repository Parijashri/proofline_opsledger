PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS desks(
 id TEXT PRIMARY KEY, opened TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts(
 desk TEXT NOT NULL REFERENCES desks, account TEXT NOT NULL, customer TEXT NOT NULL,
 tier TEXT NOT NULL CHECK(tier IN ('Standard','Enterprise')), region TEXT NOT NULL, customer_notes TEXT NOT NULL,
 PRIMARY KEY (desk,account)
);
CREATE TABLE IF NOT EXISTS orders(
 desk TEXT NOT NULL, id TEXT NOT NULL, account TEXT NOT NULL, item TEXT NOT NULL,
 purchased TEXT NOT NULL, paid INTEGER NOT NULL CHECK(paid>0), condition TEXT NOT NULL,
 hold INTEGER NOT NULL CHECK(hold IN (0,1)), PRIMARY KEY (desk,id),
 FOREIGN KEY(desk,account) REFERENCES accounts
);
CREATE TABLE IF NOT EXISTS shipments(
 desk TEXT NOT NULL, id TEXT NOT NULL, carrier TEXT NOT NULL, delivered TEXT,
 status TEXT NOT NULL CHECK(status IN ('Delivered','In transit','Preparing','Cancelled')),
 PRIMARY KEY (desk,id), FOREIGN KEY(desk,id) REFERENCES orders
);
CREATE TABLE IF NOT EXISTS conversations(
 desk TEXT NOT NULL REFERENCES desks, chat TEXT NOT NULL, title TEXT NOT NULL, updated TEXT NOT NULL,
 current_id TEXT, intent TEXT, revision INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(desk,chat)
);
CREATE TABLE IF NOT EXISTS messages(
 seq INTEGER PRIMARY KEY, desk TEXT NOT NULL, chat TEXT NOT NULL, at TEXT NOT NULL, body TEXT NOT NULL,
 FOREIGN KEY(desk,chat) REFERENCES conversations
);
CREATE TABLE IF NOT EXISTS operations(
 key TEXT PRIMARY KEY, desk TEXT NOT NULL, chat TEXT NOT NULL, id TEXT NOT NULL,
 amount INTEGER NOT NULL CHECK(amount>0), action TEXT NOT NULL CHECK(action IN ('refund','cancel')),
 snapshot TEXT NOT NULL, chaos INTEGER NOT NULL, created TEXT NOT NULL, approved TEXT,
 state TEXT NOT NULL CHECK(state IN ('Pending','Declined','Superseded','Approved','Shipment cancelled','Timed out','Completed','Reconciled','Compensated','Escalated','Expired')),
 events TEXT NOT NULL, FOREIGN KEY(desk,chat) REFERENCES conversations,
 FOREIGN KEY(desk,id) REFERENCES orders
);
CREATE UNIQUE INDEX IF NOT EXISTS active_write ON operations(desk,id)
 WHERE state IN ('Approved','Shipment cancelled','Timed out','Escalated');
CREATE TABLE IF NOT EXISTS refunds(
 desk TEXT NOT NULL, id TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0), refunded TEXT NOT NULL,
 receipt TEXT NOT NULL UNIQUE, source TEXT NOT NULL, PRIMARY KEY (desk,id),
 FOREIGN KEY(desk,id) REFERENCES orders
);
CREATE TABLE IF NOT EXISTS activity(
 seq INTEGER PRIMARY KEY, desk TEXT NOT NULL REFERENCES desks, at TEXT NOT NULL, label TEXT NOT NULL, chat TEXT
);
CREATE INDEX IF NOT EXISTS by_chat ON messages(desk,chat,seq);
CREATE INDEX IF NOT EXISTS by_desk ON activity(desk,seq);
CREATE TABLE IF NOT EXISTS execution_steps(
 seq INTEGER PRIMARY KEY, desk TEXT NOT NULL REFERENCES desks,
 operation TEXT NOT NULL REFERENCES operations(key), detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS trace_desk ON execution_steps(desk,seq);

CREATE TABLE IF NOT EXISTS evaluation_runs (
 id TEXT PRIMARY KEY, desk TEXT NOT NULL REFERENCES desks,
 started TEXT NOT NULL, touched TEXT NOT NULL, finished TEXT,
 state TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL,
 suite TEXT NOT NULL, results TEXT NOT NULL, error TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS evaluation_slot ON evaluation_runs ((1))
 WHERE state IN ('Queued','Running');
CREATE INDEX IF NOT EXISTS evaluation_history ON evaluation_runs(desk,started);

CREATE TABLE IF NOT EXISTS request_windows(
 client_hash TEXT PRIMARY KEY, window_start BIGINT NOT NULL, hits INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS window_expiry ON request_windows(window_start);
