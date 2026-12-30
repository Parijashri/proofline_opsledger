"""Keep the SQL dialect boundary small. Both engines use the same ledger schema."""

from pathlib import Path

import psycopg
from psycopg.rows import dict_row


class Postgres:
    def __init__(self, url):
        self.conn = psycopg.connect(
            url, row_factory=dict_row, connect_timeout=10, prepare_threshold=None
        )

    def execute(self, sql, params=()):
        return self.conn.execute(sql.replace("?", "%s"), params)

    def executescript(self, sql):
        # Serialize concurrent cold starts and install the equivalent trigger.
        self.conn.execute("SELECT pg_advisory_xact_lock(719304)")
        common = sql.replace("PRAGMA journal_mode=WAL;", "").replace(
            "seq INTEGER PRIMARY KEY", "seq BIGSERIAL PRIMARY KEY"
        )
        self.conn.execute(common)
        self.conn.execute(Path(__file__).with_name("approval.pg.sql").read_text())
