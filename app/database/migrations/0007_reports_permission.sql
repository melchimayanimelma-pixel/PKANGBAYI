INSERT OR IGNORE INTO permissions (id, permission_code, description)
VALUES (lower(hex(randomblob(16))), 'reports.view', 'Consulter et exporter les rapports du greffe');

INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r JOIN permissions p ON p.permission_code = 'reports.view'
WHERE r.role_code IN ('greffier', 'greffier_principal');
