from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from chrono_align.ingest.loader import TrackRecord
from chrono_align.report.summary import AlignmentReport
from chrono_align.storage.mysql_store import (
    MySQLConfig,
    init_mysql_db,
    save_alignment_run_mysql,
)


def test_init_mysql_db_handles_utf8_bom(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    schema_file = tmp_path / "schema_mysql.sql"
    # UTF-8 BOM을 명시적으로 포함
    schema_file.write_bytes(
        b"\xef\xbb\xbfCREATE DATABASE IF NOT EXISTS chrono_align;\nUSE chrono_align;\n"
    )

    cursor = MagicMock()
    cursor.__enter__.return_value = cursor
    conn = MagicMock()
    conn.cursor.return_value = cursor

    monkeypatch.setattr("chrono_align.storage.mysql_store.pymysql.connect", lambda **_: conn)

    cfg = MySQLConfig(host="127.0.0.1", port=3306, database="chrono_align", user="root", password="")
    result = init_mysql_db(cfg, schema_path=schema_file)

    assert result is conn
    executed_sql = [call.args[0] for call in cursor.execute.call_args_list]
    assert executed_sql == [
        "CREATE DATABASE IF NOT EXISTS chrono_align",
        "USE chrono_align",
    ]
    conn.commit.assert_called_once()
    conn.select_db.assert_called_once_with("chrono_align")


def test_save_alignment_run_mysql_rolls_back_on_error() -> None:
    cursor = MagicMock()
    cursor.__enter__.return_value = cursor
    cursor.lastrowid = 7
    cursor.executemany.side_effect = RuntimeError("insert failed")

    conn = MagicMock()
    conn.cursor.return_value = cursor

    report = AlignmentReport(
        raw_count=2,
        fused_count=1,
        aligned_count=1,
        merged_count=1,
        gap_count=0,
    )
    records = [TrackRecord(1000, "ir_drone_1", "T1", 10.0, 20.0, 0.85, "MERGED")]

    with pytest.raises(RuntimeError, match="insert failed"):
        save_alignment_run_mysql(
            conn,
            input_path="data/samples/tracks.jsonl",
            min_confidence=0.5,
            gap_threshold_ms=1500,
            report=report,
            records=records,
        )

    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()