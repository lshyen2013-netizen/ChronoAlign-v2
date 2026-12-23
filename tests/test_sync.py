from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from chrono_align.config import load_rules
from chrono_align.fusion.filter import filter_and_dedup
from chrono_align.ingest.loader import TrackRecord
from chrono_align.report.summary import build_report
from chrono_align.sync.aligner import align_streams


def test_pipeline_filters_dedups_and_marks_gap() -> None:
    rows = [
        TrackRecord(1000, "ir_drone_1", "T1", 10.0, 20.0, 0.82),
        TrackRecord(1120, "cctv_cam_4", "C9", 10.8, 20.4, 0.74),
        TrackRecord(1400, "ir_drone_1", "T1", 11.2, 21.0, 0.31),
        TrackRecord(3600, "ir_drone_1", "T1", 14.0, 25.0, 0.88),
    ]

    fused = filter_and_dedup(rows, min_confidence=0.5)
    aligned = align_streams(fused, gap_threshold_ms=1500)
    report = build_report(rows, fused, aligned)

    assert len(aligned) == 2
    assert aligned[0].status == "MERGED"
    assert aligned[1].status == "GAP"
    assert report.raw_count == 4
    assert report.merged_count == 1
    assert report.gap_count == 1


def test_out_of_order_and_determinism() -> None:
    rows = [
        TrackRecord(3600, "ir_drone_1", "T1", 14.0, 25.0, 0.88),
        TrackRecord(1120, "cctv_cam_4", "C9", 10.8, 20.4, 0.91),
        TrackRecord(1000, "ir_drone_1", "T1", 10.0, 20.0, 0.82),
    ]

    run1 = align_streams(filter_and_dedup(rows, min_confidence=0.5), gap_threshold_ms=1500)
    run2 = align_streams(filter_and_dedup(rows, min_confidence=0.5), gap_threshold_ms=1500)

    assert run1 == run2
    assert run1[0].source == "cctv_cam_4"
    assert run1[0].conf == 0.91
    assert run1[0].status == "MERGED"


def test_cli_overrides_rules_yaml(tmp_path: Path) -> None:
    rules_file = tmp_path / "rules.yaml"
    rules_file.write_text(
        "sync:\n  gap_threshold_ms: 5000\n  dedup_distance_m: 3.0\nfusion:\n  min_confidence: 0.9\n",
        encoding="utf-8",
    )

    loaded = load_rules(rules_file)
    assert loaded.fusion.min_confidence == 0.9
    assert loaded.sync.gap_threshold_ms == 5000

    report_dir = tmp_path / "out"
    env = {"PYTHONPATH": "src", "PATH": ""}
    # 기존 환경변수 유지하면서 PYTHONPATH만 덮어쓰기
    import os

    merged_env = os.environ.copy()
    merged_env["PYTHONPATH"] = str(Path("src").resolve())

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "chrono_align.cli",
            "align",
            "--input",
            "data/samples/tracks.jsonl",
            "--config",
            str(rules_file),
            "--min-conf",
            "0.5",
            "--gap-ms",
            "1500",
            "--report-dir",
            str(report_dir),
        ],
        capture_output=True,
        text=True,
        env=merged_env,
        check=True,
    )

    assert "min_conf=0.5, gap_ms=1500" in proc.stdout
    report_data = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
    assert report_data["gap_count"] == 1
from chrono_align.report.summary import write_reports
from chrono_align.storage.sqlite_store import init_db, save_alignment_run
from chrono_align.sync.offset import apply_clock_offsets


def test_apply_clock_offsets_and_gap_effect() -> None:
    rows = [
        TrackRecord(1000, "ir_drone_1", "T1", 10.0, 20.0, 0.85),
        TrackRecord(3600, "cctv_cam_4", "C9", 14.0, 25.0, 0.90),
    ]

    shifted = apply_clock_offsets(rows, {"cctv_cam_4": -1200})
    assert shifted[0].ts_ms == 1000
    assert shifted[1].ts_ms == 2400

    aligned = align_streams(shifted, gap_threshold_ms=1500)
    assert aligned[1].status == "MEASURED"


def test_sqlite_store_persists_run_and_tracks(tmp_path: Path) -> None:
    rows = [
        TrackRecord(1000, "ir_drone_1", "T1", 10.0, 20.0, 0.82),
        TrackRecord(1120, "cctv_cam_4", "C9", 10.8, 20.4, 0.74),
        TrackRecord(3600, "ir_drone_1", "T1", 14.0, 25.0, 0.88),
    ]
    fused = filter_and_dedup(rows, min_confidence=0.5)
    aligned = align_streams(fused, gap_threshold_ms=1500)
    report = build_report(rows, fused, aligned)

    db_path = tmp_path / "chrono_align.db"
    conn = init_db(db_path, schema_path="db/schema.sql")
    try:
        run_id = save_alignment_run(
            conn,
            input_path="data/samples/tracks.jsonl",
            min_confidence=0.5,
            gap_threshold_ms=1500,
            report=report,
            records=aligned,
        )
        run_count = conn.execute("SELECT COUNT(*) FROM alignment_runs WHERE run_id = ?", (run_id,)).fetchone()[0]
        track_count = conn.execute("SELECT COUNT(*) FROM aligned_tracks WHERE run_id = ?", (run_id,)).fetchone()[0]
    finally:
        conn.close()

    assert run_count == 1
    assert track_count == len(aligned)
    write_reports(report, tmp_path / "reports")
    assert (tmp_path / "reports" / "report.json").exists()
