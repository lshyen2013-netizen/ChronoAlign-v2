CREATE TABLE IF NOT EXISTS alignment_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    input_path TEXT NOT NULL,
    min_confidence REAL NOT NULL,
    gap_threshold_ms INTEGER NOT NULL,
    raw_count INTEGER NOT NULL,
    fused_count INTEGER NOT NULL,
    aligned_count INTEGER NOT NULL,
    merged_count INTEGER NOT NULL,
    gap_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS aligned_tracks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES alignment_runs(run_id) ON DELETE CASCADE,
    ts_ms INTEGER NOT NULL,
    source TEXT NOT NULL,
    track_id TEXT NOT NULL,
    x REAL NOT NULL,
    y REAL NOT NULL,
    conf REAL NOT NULL,
    status TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_aligned_tracks_run_ts
    ON aligned_tracks(run_id, ts_ms);
