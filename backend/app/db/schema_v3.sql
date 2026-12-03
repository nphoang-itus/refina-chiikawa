-- Generated practice scenarios (F11), owned by a guest session or an account.
CREATE TABLE generated_scenarios (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    account_id TEXT,
    topic_id TEXT NOT NULL,
    habit_id TEXT,
    scenario_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    CHECK ((session_id IS NULL) != (account_id IS NULL))
);
CREATE INDEX generated_scenarios_session ON generated_scenarios (session_id);
CREATE INDEX generated_scenarios_account ON generated_scenarios (account_id);
