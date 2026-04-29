CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL DEFAULT 1,
    title       TEXT NOT NULL,
    start_date  TEXT,
    time_window TEXT
                CHECK (time_window IS NULL OR time_window IN ('morning', 'afternoon', 'evening')),
    device      TEXT NOT NULL DEFAULT 'any'
                CHECK (device IN ('phone', 'desktop', 'any')),
    completed   INTEGER NOT NULL DEFAULT 0
                CHECK (completed IN (0, 1)),
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);
