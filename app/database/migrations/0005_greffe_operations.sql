CREATE TABLE IF NOT EXISTS greffe_operations (
    id TEXT PRIMARY KEY,
    operation_type TEXT NOT NULL CHECK (operation_type IN ('transfer', 'incident', 'archive')),
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    penal_file_id TEXT NOT NULL REFERENCES penal_files(id) ON DELETE RESTRICT,
    occurred_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    reference TEXT,
    origin TEXT,
    destination TEXT,
    details TEXT NOT NULL,
    source_document_id TEXT REFERENCES documents(id) ON DELETE RESTRICT,
    recorded_by TEXT NOT NULL REFERENCES user_accounts(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_greffe_operations_file_date
    ON greffe_operations(penal_file_id, occurred_at DESC);

INSERT OR IGNORE INTO permissions (id, permission_code, description)
VALUES
    (lower(hex(randomblob(16))), 'greffe_operation.view', 'Consulter les mouvements, incidents et archives du greffe'),
    (lower(hex(randomblob(16))), 'greffe_operation.transfer', 'Enregistrer un mouvement ou transfert documenté'),
    (lower(hex(randomblob(16))), 'greffe_operation.incident', 'Enregistrer un incident au registre du greffe'),
    (lower(hex(randomblob(16))), 'greffe_operation.archive', 'Enregistrer une opération de classement ou archivage');

INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.permission_code IN (
    'greffe_operation.view', 'greffe_operation.transfer',
    'greffe_operation.incident', 'greffe_operation.archive'
)
WHERE r.role_code IN ('greffier', 'greffier_principal');
