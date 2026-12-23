from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import pymysql

from chrono_align.ingest.loader import TrackRecord
from chrono_align.report.summary import AlignmentReport


@dataclass(frozen=True)
class MySQLConfig:
    host: str = "127.0.0.1"
    port: int = 3306
    database: str = "chrono_align"
    user: str = "root"
    password: str = ""

    @classmethod
    def from_env(cls) -> MySQLConfig:
        return cls(
            host=os.getenv("MYSQL_HOST", "127.0.0.1"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            database=os.getenv("MYSQL_DB", "chrono_align"),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
        )


def init_mysql_db(cfg: MySQLConfig, schema_path: str | Path = "db/schema_mysql.sql") -> pymysql.Connection:
    conn = pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        autocommit=False,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            sql_text = Path(schema_path).read_text(encoding="utf-8-sig")
            for stmt in sql_text.split(";"):
                statement = stmt.lstrip("﻿").strip()
                if statement:
                    cur.execute(statement)
        conn.commit()
    except Exception:
        conn.rollback()
        conn.close()
        raise

    conn.select_db(cfg.database)
    return conn


def save_alignment_run_mysql(
    conn: pymysql.Connection,
    *,
    input_path: str,
    min_confidence: float,
    gap_threshold_ms: int,
    report: AlignmentReport,
    records: list[TrackRecord],
) -> int:
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO alignment_runs (
                    input_path, min_confidence, gap_threshold_ms,
                    raw_count, fused_count, aligned_count, merged_count, gap_count
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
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

            if records:
                cur.executemany(
                    """
                    INSERT INTO aligned_tracks (
                        run_id, ts_ms, source, track_id, x, y, conf, status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (run_id, r.ts_ms, r.source, r.track_id, r.x, r.y, r.conf, r.status)
                        for r in records
                    ],
                )
        conn.commit()
        return run_id
    except Exception:
        conn.rollback()
        raise
