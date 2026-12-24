PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS facilities (
    id TEXT PRIMARY KEY,
    official_name TEXT NOT NULL,
    facility_type TEXT NOT NULL,
    province TEXT,
    territory TEXT,
    commune TEXT,
    address TEXT,
    timezone TEXT NOT NULL DEFAULT 'Africa/Kinshasa',
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS persons (
    id TEXT PRIMARY KEY,
    family_name TEXT NOT NULL,
    given_names TEXT NOT NULL DEFAULT '',
    other_names TEXT,
    aliases TEXT,
    date_of_birth TEXT,
    date_of_birth_precision TEXT NOT NULL DEFAULT 'unknown'
        CHECK (date_of_birth_precision IN ('exact', 'estimated', 'unknown')),
    place_of_birth TEXT,
    sex_as_recorded TEXT,
    nationality TEXT,
    occupation TEXT,
    usual_residence TEXT,
    origin_commune TEXT,
    created_at TEXT NOT NULL,
    created_by TEXT,
    updated_at TEXT,
    updated_by TEXT
);

CREATE TABLE IF NOT EXISTS person_identifiers (
    id TEXT PRIMARY KEY,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    identifier_type TEXT NOT NULL,
    identifier_value TEXT NOT NULL,
    issuing_authority TEXT,
    issue_date TEXT,
    expiry_date TEXT,
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_by TEXT,
    verified_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS penal_files (
    id TEXT PRIMARY KEY,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    facility_id TEXT NOT NULL REFERENCES facilities(id) ON DELETE RESTRICT,
    local_file_reference TEXT NOT NULL,
    opened_at TEXT NOT NULL,
    file_state TEXT NOT NULL DEFAULT 'active'
        CHECK (file_state IN ('active', 'archived')),
    archived_at TEXT,
    archive_reason TEXT,
    created_by TEXT,
    UNIQUE (facility_id, local_file_reference)
);

CREATE TABLE IF NOT EXISTS judicial_cases (
    id TEXT PRIMARY KEY,
    case_number TEXT NOT NULL,
    jurisdiction_name TEXT NOT NULL,
    jurisdiction_level TEXT,
    office_name TEXT,
    prosecutor_or_judge_reference TEXT,
    offence_description_as_received TEXT,
    case_state TEXT NOT NULL DEFAULT 'open',
    opened_at TEXT,
    closed_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS person_cases (
    id TEXT PRIMARY KEY,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    judicial_case_id TEXT NOT NULL REFERENCES judicial_cases(id) ON DELETE RESTRICT,
    procedural_role TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    supporting_decision_id TEXT,
    created_at TEXT NOT NULL,
    UNIQUE (person_id, judicial_case_id, procedural_role, valid_from)
);

CREATE TABLE IF NOT EXISTS judicial_decisions (
    id TEXT PRIMARY KEY,
    judicial_case_id TEXT NOT NULL REFERENCES judicial_cases(id) ON DELETE RESTRICT,
    decision_type TEXT NOT NULL,
    issuing_authority TEXT NOT NULL,
    office_name TEXT,
    decision_reference TEXT NOT NULL,
    decision_date TEXT,
    received_at TEXT NOT NULL,
    effective_from TEXT,
    effective_until TEXT,
    summary_as_recorded TEXT,
    source_document_id TEXT,
    entered_by TEXT,
    entered_at TEXT NOT NULL,
    verified_by TEXT,
    verified_at TEXT,
    UNIQUE (issuing_authority, decision_reference)
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    owner_entity_type TEXT NOT NULL,
    owner_entity_id TEXT NOT NULL,
    document_category TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_relative_path TEXT NOT NULL UNIQUE,
    mime_type TEXT,
    size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    received_at TEXT NOT NULL,
    document_date TEXT,
    confidentiality_level TEXT NOT NULL DEFAULT 'restricted',
    uploaded_by TEXT,
    uploaded_at TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_by TEXT,
    verified_at TEXT
);

CREATE TABLE IF NOT EXISTS detention_titles (
    id TEXT PRIMARY KEY,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    judicial_case_id TEXT REFERENCES judicial_cases(id) ON DELETE RESTRICT,
    judicial_decision_id TEXT REFERENCES judicial_decisions(id) ON DELETE RESTRICT,
    title_type TEXT NOT NULL,
    title_reference TEXT NOT NULL,
    issuing_authority TEXT NOT NULL,
    issuing_office TEXT,
    issued_at TEXT,
    received_at TEXT NOT NULL,
    valid_from TEXT,
    valid_until TEXT,
    title_status TEXT NOT NULL DEFAULT 'received'
        CHECK (title_status IN ('received', 'to_verify', 'confirmed', 'replaced', 'expired', 'contested', 'cancelled_by_act')),
    status_reason TEXT,
    source_document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE RESTRICT,
    checked_by TEXT,
    checked_at TEXT,
    created_by TEXT,
    created_at TEXT NOT NULL,
    replaced_by_title_id TEXT REFERENCES detention_titles(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS number_sequences (
    facility_id TEXT NOT NULL REFERENCES facilities(id) ON DELETE RESTRICT,
    sequence_name TEXT NOT NULL,
    next_value INTEGER NOT NULL CHECK (next_value >= 1),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (facility_id, sequence_name)
);

CREATE TABLE IF NOT EXISTS committal_records (
    id TEXT PRIMARY KEY,
    facility_id TEXT NOT NULL REFERENCES facilities(id) ON DELETE RESTRICT,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    penal_file_id TEXT NOT NULL REFERENCES penal_files(id) ON DELETE RESTRICT,
    detention_title_id TEXT NOT NULL REFERENCES detention_titles(id) ON DELETE RESTRICT,
    register_number INTEGER NOT NULL CHECK (register_number >= 1),
    admitted_at TEXT NOT NULL,
    registered_at TEXT NOT NULL,
    admission_authority TEXT,
    admission_operator_id TEXT,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'registered', 'corrected', 'closed')),
    paper_register_volume TEXT,
    paper_page TEXT,
    register_entry_snapshot TEXT NOT NULL,
    created_at TEXT NOT NULL,
    created_by TEXT,
    corrected_from_id TEXT REFERENCES committal_records(id) ON DELETE RESTRICT,
    UNIQUE (facility_id, register_number)
);

CREATE TABLE IF NOT EXISTS case_events (
    id TEXT PRIMARY KEY,
    penal_file_id TEXT NOT NULL REFERENCES penal_files(id) ON DELETE RESTRICT,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    source_document_id TEXT REFERENCES documents(id) ON DELETE RESTRICT,
    description_neutral TEXT,
    recorded_by TEXT,
    verified_by TEXT,
    supersedes_event_id TEXT REFERENCES case_events(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS user_accounts (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    must_change_password INTEGER NOT NULL DEFAULT 1 CHECK (must_change_password IN (0, 1)),
    created_at TEXT NOT NULL,
    last_login_at TEXT
);

CREATE TABLE IF NOT EXISTS roles (
    id TEXT PRIMARY KEY,
    role_code TEXT NOT NULL UNIQUE,
    role_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS permissions (
    id TEXT PRIMARY KEY,
    permission_code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id TEXT NOT NULL REFERENCES user_accounts(id) ON DELETE RESTRICT,
    role_id TEXT NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_id TEXT NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    permission_id TEXT NOT NULL REFERENCES permissions(id) ON DELETE RESTRICT,
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE IF NOT EXISTS audit_events (
    id TEXT PRIMARY KEY,
    occurred_at_utc TEXT NOT NULL,
    user_id TEXT REFERENCES user_accounts(id) ON DELETE RESTRICT,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT,
    reason TEXT,
    before_hash TEXT,
    after_hash TEXT,
    session_id TEXT,
    application_version TEXT,
    previous_event_hash TEXT,
    event_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS legal_alerts (
    id TEXT PRIMARY KEY,
    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE RESTRICT,
    detention_title_id TEXT NOT NULL REFERENCES detention_titles(id) ON DELETE RESTRICT,
    alert_type TEXT NOT NULL,
    trigger_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'acknowledged', 'resolved', 'dismissed')),
    assigned_to TEXT REFERENCES user_accounts(id) ON DELETE RESTRICT,
    acknowledged_at TEXT,
    resolution_note TEXT,
    related_document_id TEXT REFERENCES documents(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_person_name ON persons(family_name, given_names);
CREATE INDEX IF NOT EXISTS idx_titles_person ON detention_titles(person_id, title_status);
CREATE INDEX IF NOT EXISTS idx_titles_expiry ON detention_titles(valid_until);
CREATE INDEX IF NOT EXISTS idx_committals_person ON committal_records(person_id, registered_at);
CREATE INDEX IF NOT EXISTS idx_events_file ON case_events(penal_file_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_alerts_status_trigger ON legal_alerts(status, trigger_at);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_events(entity_type, entity_id, occurred_at_utc);

CREATE TRIGGER IF NOT EXISTS audit_events_no_update
BEFORE UPDATE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events are append-only');
END;

CREATE TRIGGER IF NOT EXISTS audit_events_no_delete
BEFORE DELETE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events are append-only');
END;
