CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    account_id TEXT,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    prior_id TEXT,
    digest TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('running', 'done', 'failed')),
    stage TEXT CHECK (stage IN ('analysing', 'searching', 'reading', 'preparing')),
    error_code TEXT,
    error_reason TEXT,
    started_at TEXT NOT NULL,
    checked_at TEXT,
    status TEXT CHECK (status IN ('done', 'incomplete')),
    report_json TEXT,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS snapshots_session_digest
    ON snapshots (session_id, digest, checked_at);
CREATE TABLE IF NOT EXISTS idempotency (
    session_id TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    key TEXT NOT NULL,
    request_digest TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending', 'done', 'failed')),
    status_code INTEGER,
    response_json TEXT,
    started_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    PRIMARY KEY (session_id, endpoint, key)
);
CREATE TABLE IF NOT EXISTS usage (
    id INTEGER PRIMARY KEY,
    provider TEXT NOT NULL,
    task TEXT NOT NULL,
    day TEXT NOT NULL,
    reserved_cost REAL NOT NULL,
    actual_cost REAL,
    state TEXT NOT NULL CHECK (state IN ('reserved', 'settled', 'kept')),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS usage_provider_day ON usage (provider, day);
CREATE TABLE IF NOT EXISTS quota_charges (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('review_session', 'review_ip', 'reflection_session', 'lesson', 'signin_ip')),
    subject TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS quota_kind_subject
    ON quota_charges (kind, subject, created_at);

CREATE INDEX IF NOT EXISTS sessions_expires_at ON sessions (expires_at);
CREATE INDEX IF NOT EXISTS snapshots_expires_at ON snapshots (expires_at);
CREATE INDEX IF NOT EXISTS snapshots_session_id ON snapshots (session_id);
CREATE INDEX IF NOT EXISTS idempotency_expires_at ON idempotency (expires_at);
CREATE INDEX IF NOT EXISTS usage_created_at ON usage (created_at);
CREATE INDEX IF NOT EXISTS quota_charges_created_at ON quota_charges (created_at);
