-- Accounts and learning progress (F8, F9). Applied to fresh databases after
-- schema.sql, and to version 1 databases by the migration in store.py.
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    notice_version INTEGER NOT NULL,
    notice_at TEXT NOT NULL,
    store_reasons INTEGER NOT NULL DEFAULT 0,
    store_reasons_version INTEGER,
    store_reasons_at TEXT,
    created_at TEXT NOT NULL,
    last_signin_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS accounts_last_signin_at ON accounts (last_signin_at);
CREATE TABLE IF NOT EXISTS signin_states (
    state TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    nonce TEXT NOT NULL,
    code_verifier TEXT NOT NULL,
    redirect_uri TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS signin_states_expires_at ON signin_states (expires_at);
-- Progress rows belong to exactly one owner: a guest session or an account.
CREATE TABLE IF NOT EXISTS completions (
    id INTEGER PRIMARY KEY,
    session_id TEXT,
    account_id TEXT,
    scenario_id TEXT NOT NULL,
    choice TEXT NOT NULL,
    allocation_pct REAL NOT NULL,
    reason_preset TEXT,
    reason_text TEXT,
    created_at TEXT NOT NULL,
    CHECK ((session_id IS NULL) != (account_id IS NULL))
);
CREATE INDEX IF NOT EXISTS completions_session ON completions (session_id);
CREATE INDEX IF NOT EXISTS completions_account ON completions (account_id);
CREATE TABLE IF NOT EXISTS lessons (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    account_id TEXT,
    scenario_id TEXT NOT NULL,
    topic_id TEXT NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('ai', 'authored')),
    fallback_reason TEXT,
    lesson_json TEXT NOT NULL,
    question_ids TEXT NOT NULL,
    created_at TEXT NOT NULL,
    CHECK ((session_id IS NULL) != (account_id IS NULL))
);
CREATE INDEX IF NOT EXISTS lessons_session ON lessons (session_id);
CREATE INDEX IF NOT EXISTS lessons_account ON lessons (account_id);
CREATE TABLE IF NOT EXISTS quiz_answers (
    lesson_id TEXT NOT NULL,
    question_id TEXT NOT NULL,
    topic_id TEXT NOT NULL,
    option_id TEXT NOT NULL,
    correct INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (lesson_id, question_id)
);
CREATE INDEX IF NOT EXISTS sessions_account ON sessions (account_id);
