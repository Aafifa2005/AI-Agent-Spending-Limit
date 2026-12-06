import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS account (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    authorized_microdollars INTEGER NOT NULL CHECK (authorized_microdollars >= 0)
);
CREATE TABLE IF NOT EXISTS task_runs (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    idempotency_key TEXT NOT NULL UNIQUE,
    task_name TEXT NOT NULL,
    estimated_microdollars INTEGER NOT NULL CHECK (estimated_microdollars >= 0),
    reserved_microdollars INTEGER NOT NULL CHECK (reserved_microdollars >= 0),
    actual_microdollars INTEGER,
    status TEXT NOT NULL CHECK (status IN ('reserved', 'settled', 'released', 'rejected')),
    result TEXT,
    error TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (actual_microdollars IS NULL OR (
        actual_microdollars >= 0 AND actual_microdollars <= reserved_microdollars
    ))
);
"""
class Ledger:
    def __init__(self, db_path, authorized_microdollars):
        if type(authorized_microdollars) is not int or authorized_microdollars <= 0:
            raise ValueError("authorized budget must be a positive integer")
        self.db_path = str(db_path)
        self.authorized_microdollars = authorized_microdollars
        self._initialize()

    def connect(self):
        return sqlite3.connect(self.db_path, timeout=5.0, isolation_level=None)

    def _initialize(self):
        connection = self.connect()
        try:
            connection.executescript(SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT authorized_microdollars FROM account WHERE id = 1").fetchone()
            if row is None:
                connection.execute("INSERT INTO account(id, authorized_microdollars) VALUES(1, ?)", (self.authorized_microdollars,))
            elif row[0] != self.authorized_microdollars:
                raise ValueError("existing ledger uses a different authorized budget")
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def state(self, connection=None):
            owns_connection = connection is None
            if owns_connection:
                connection = self.connect()
            try:
                row = connection.execute("""
                    SELECT a.authorized_microdollars,
                        COALESCE(SUM(CASE WHEN t.status = 'settled' THEN t.actual_microdollars ELSE 0 END), 0),
                        COALESCE(SUM(CASE WHEN t.status = 'reserved' THEN t.reserved_microdollars ELSE 0 END), 0)
                    FROM account AS a LEFT JOIN task_runs AS t ON 1 = 1
                    WHERE a.id = 1 GROUP BY a.authorized_microdollars
                """).fetchone()
                authorized, spent, reserved = row
                return {"authorized": authorized, "spent": spent, "reserved": reserved, "available": authorized - spent - reserved}
            finally:
                if owns_connection:
                    connection.close()

    def history(self):
            connection = self.connect()
            try:
                return connection.execute("""
                    SELECT idempotency_key, task_name, estimated_microdollars,
                        reserved_microdollars, actual_microdollars, status, result, error
                    FROM task_runs ORDER BY sequence
                """).fetchall()
            finally:
                connection.close()