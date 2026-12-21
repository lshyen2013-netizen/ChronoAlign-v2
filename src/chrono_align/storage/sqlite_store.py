from __future__ import annotations

import sqlite3
from pathlib import Path

from chrono_align.ingest.loader import TrackRecord
from chrono_align.report.summary import AlignmentReport


def init_db(db_path: str | Path, schema_path: str | Path = "db/schema.sql") -> sqlite3.Connection:
    conn = sqlite3.connect(Path(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    return conn


def save_alignment_run(
    conn: sqlite3.Connection,
    *,
    input_path: str,
    min_confidence: float,
    gap_threshold_ms: int,
    report: AlignmentReport,
    records: list[TrackRecord],
) -> int:
    with conn:
        cur = conn.execute(
            """
            INSERT INTO alignment_runs (
                input_path, min_confidence, gap_threshold_ms,
                raw_count, fused_count, aligned_count, merged_count, gap_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                input_path,
                min_confidence,
                gap_threshold_ms,
                report.raw_count,
                report.fused_count,
                report.aligned_count,
                report.merged_count,
                report.gap_count,
            ),
        )
        run_id = int(cur.lastrowid)
        conn.executemany(
            """
            INSERT INTO aligned_tracks (
                run_id, ts_ms, source, track_id, x, y, conf, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (run_id, r.ts_ms, r.source, r.track_id, r.x, r.y, r.conf, r.status)
                for r in records
            ],
        )
    return run_id
