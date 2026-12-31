CREATE TABLE IF NOT EXISTS import_batches (
    id TEXT PRIMARY KEY,
    source_name TEXT NOT NULL,
    source_type TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES user_accounts(id) ON DELETE RESTRICT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'completed_with_duplicates', 'failed')),
    reason TEXT NOT NULL,
    rows_examined INTEGER NOT NULL DEFAULT 0 CHECK (rows_examined >= 0),
    rows_imported INTEGER NOT NULL DEFAULT 0 CHECK (rows_imported >= 0),
    rows_duplicated INTEGER NOT NULL DEFAULT 0 CHECK (rows_duplicated >= 0)
);

CREATE TABLE IF NOT EXISTS import_batch_rows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL REFERENCES import_batches(id) ON DELETE RESTRICT,
    source_row INTEGER NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('imported', 'duplicate', 'invalid', 'ignored')),
    entity_id TEXT,
    details TEXT,
    UNIQUE (batch_id, source_row)
);

CREATE INDEX IF NOT EXISTS idx_import_batches_started ON import_batches(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_import_rows_batch ON import_batch_rows(batch_id, source_row);
