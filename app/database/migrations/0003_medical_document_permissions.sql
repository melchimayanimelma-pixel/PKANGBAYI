ALTER TABLE documents ADD COLUMN medical_confidential INTEGER NOT NULL DEFAULT 0 CHECK (medical_confidential IN (0, 1));

-- Grant confidential medical-document permissions only to the greffier principal role.
INSERT OR IGNORE INTO permissions (id, permission_code, description)
VALUES
    (lower(hex(randomblob(16))), 'document.medical.register', 'Enregistrer une pièce médicale confidentielle'),
    (lower(hex(randomblob(16))), 'document.medical.view', 'Consulter une pièce médicale confidentielle'),
    (lower(hex(randomblob(16))), 'document.medical.verify', 'Vérifier une pièce médicale confidentielle');

INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.permission_code IN (
    'document.medical.register', 'document.medical.view', 'document.medical.verify'
)
WHERE r.role_code = 'greffier_principal';
