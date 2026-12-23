from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

from chrono_align.config import load_rules
from chrono_align.fusion.filter import filter_and_dedup
from chrono_align.ingest.loader import load_jsonl
from chrono_align.report.summary import build_report, write_reports
from chrono_align.storage.mysql_store import (
    MySQLConfig,
    init_mysql_db,
    save_alignment_run_mysql,
)
from chrono_align.storage.sqlite_store import init_db, save_alignment_run
from chrono_align.sync.aligner import align_streams
from chrono_align.sync.offset import apply_clock_offsets


def parse_clock_offsets(items: list[str] | None) -> dict[str, int]:
    if not items:
        return {}
    offsets: dict[str, int] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"잘못된 --clock-offset 형식입니다 (예: cctv_cam_4=-120): {item}")
        source, raw_ms = item.split("=", 1)
        offsets[source.strip()] = int(raw_ms.strip())
    return offsets


def _print_runs_sqlite(db_path: str | os.PathLike[str], limit: int) -> None:
    with sqlite3.connect(os.fspath(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT run_id, created_at, input_path, aligned_count, merged_count, gap_count FROM alignment_runs ORDER BY run_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    for r in rows:
        print(dict(r))


def _print_show_sqlite(db_path: str | os.PathLike[str], run_id: int) -> None:
    with sqlite3.connect(os.fspath(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        run = conn.execute("SELECT * FROM alignment_runs WHERE run_id = ?", (run_id,)).fetchone()
        tracks = conn.execute(
            "SELECT * FROM aligned_tracks WHERE run_id = ? ORDER BY ts_ms, id LIMIT 50",
            (run_id,),
        ).fetchall()
    print({"run": dict(run) if run else None, "tracks_preview": [dict(t) for t in tracks]})


def _mysql_conn_from_env():
    import pymysql

    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        database=os.environ.get("MYSQL_DB", "chrono_align"),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        cursorclass=pymysql.cursors.DictCursor,
    )


def _print_runs_mysql(limit: int) -> None:
    conn = _mysql_conn_from_env()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM alignment_runs ORDER BY run_id DESC LIMIT %s", (limit,))
            for r in cur.fetchall():
                print(r)
    finally:
        conn.close()


def _print_show_mysql(run_id: int) -> None:
    conn = _mysql_conn_from_env()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM alignment_runs WHERE run_id = %s", (run_id,))
            run = cur.fetchone()
            cur.execute(
                "SELECT * FROM aligned_tracks WHERE run_id = %s ORDER BY ts_ms, id LIMIT 50",
                (run_id,),
            )
            tracks = cur.fetchall()
        print({"run": run, "tracks_preview": tracks})
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(prog="chrono-align")
    sub = parser.add_subparsers(dest="command", required=True)

    align_cmd = sub.add_parser("align", help="로그 로드, 오프셋 보정, 필터/병합, 정렬 및 갭 태깅")
    align_cmd.add_argument("--input", required=True, type=Path)
    align_cmd.add_argument("--config", default=Path("config/rules.yaml"), type=Path)
    align_cmd.add_argument("--min-conf", type=float, default=None)
    align_cmd.add_argument("--gap-ms", type=int, default=None)
    align_cmd.add_argument("--clock-offset", action="append", default=None, help="source=ms (반복 가능)")
    align_cmd.add_argument("--report-dir", type=Path, default=None)
    align_cmd.add_argument("--backend", choices=["sqlite", "mysql"], default="sqlite")
    align_cmd.add_argument("--db", type=Path, default=None)
    align_cmd.add_argument("--mysql-schema", type=Path, default=Path("db/schema_mysql.sql"))

    runs_cmd = sub.add_parser("runs", help="실행 이력 목록 조회")
    runs_cmd.add_argument("--backend", choices=["sqlite", "mysql"], default="sqlite")
    runs_cmd.add_argument("--db", type=Path, default=Path("reports/chrono_align.db"))
    runs_cmd.add_argument("--limit", type=int, default=20)

    show_cmd = sub.add_parser("show", help="특정 실행 이력 상세 조회")
    show_cmd.add_argument("--backend", choices=["sqlite", "mysql"], default="sqlite")
    show_cmd.add_argument("--db", type=Path, default=Path("reports/chrono_align.db"))
    show_cmd.add_argument("--run-id", type=int, required=True)

    args = parser.parse_args()

    if args.command == "runs":
        if args.backend == "mysql":
            _print_runs_mysql(args.limit)
        else:
            _print_runs_sqlite(args.db, args.limit)
        return 0

    if args.command == "show":
        if args.backend == "mysql":
            _print_show_mysql(args.run_id)
        else:
            _print_show_sqlite(args.db, args.run_id)
        return 0

    if args.command == "align":
        rules = load_rules(args.config)
        min_conf = args.min_conf if args.min_conf is not None else rules.fusion.min_confidence
        gap_ms = args.gap_ms if args.gap_ms is not None else rules.sync.gap_threshold_ms
        offsets_ms = parse_clock_offsets(args.clock_offset)

        raw = load_jsonl(args.input)
        shifted = apply_clock_offsets(raw, offsets_ms)
        fused = filter_and_dedup(
            shifted,
            min_confidence=min_conf,
            dedup_distance_m=rules.sync.dedup_distance_m,
        )
        aligned = align_streams(fused, gap_threshold_ms=gap_ms)
        report = build_report(raw, fused, aligned)

        print(f"입력: {len(raw)}건 -> 정제 후: {len(aligned)}건 (min_conf={min_conf}, gap_ms={gap_ms})")
        for r in aligned:
            print(
                f"[{r.status:8s}] ts={r.ts_ms} src={r.source:10s} "
                f"id={r.track_id} pos=({r.x:.1f}, {r.y:.1f}) conf={r.conf:.2f}"
            )

        if args.report_dir is not None:
            write_reports(report, args.report_dir)
            print(f"리포트 저장 완료: {args.report_dir / 'report.json'}, {args.report_dir / 'report.md'}")

        if args.backend == "sqlite" and args.db is not None:
            conn = init_db(args.db)
            try:
                run_id = save_alignment_run(
                    conn,
                    input_path=str(args.input),
                    min_confidence=min_conf,
                    gap_threshold_ms=gap_ms,
                    report=report,
                    records=aligned,
                )
            finally:
                conn.close()
            print(f"SQLite 저장 완료: {args.db} (run_id={run_id})")

        elif args.backend == "mysql":
            cfg = MySQLConfig.from_env()
            conn = init_mysql_db(cfg, schema_path=str(args.mysql_schema))
            try:
                run_id = save_alignment_run_mysql(
                    conn,
                    input_path=str(args.input),
                    min_confidence=min_conf,
                    gap_threshold_ms=gap_ms,
                    report=report,
                    records=aligned,
                )
            finally:
                conn.close()
            print(f"MySQL 저장 완료: {cfg.host}:{cfg.port}/{cfg.database} (run_id={run_id})")

        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())