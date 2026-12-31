INSERT OR IGNORE INTO permissions (id, permission_code, description)
VALUES (
    lower(hex(randomblob(16))),
    'judicial_case.import',
    'Importer les références et rattachements des affaires judiciaires historiques'
);

INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.permission_code = 'judicial_case.import'
WHERE r.role_code IN ('greffier', 'greffier_principal');
