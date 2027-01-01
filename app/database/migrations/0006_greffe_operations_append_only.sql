CREATE TRIGGER IF NOT EXISTS greffe_operations_no_update
BEFORE UPDATE ON greffe_operations
BEGIN
    SELECT RAISE(ABORT, 'greffe operations are append-only');
END;

CREATE TRIGGER IF NOT EXISTS greffe_operations_no_delete
BEFORE DELETE ON greffe_operations
BEGIN
    SELECT RAISE(ABORT, 'greffe operations are append-only');
END;
