from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


REQUIRED_KEYS = ("ts_ms", "source", "track_id", "x", "y", "conf")


@dataclass(frozen=True)
class TrackRecord:
    ts_ms: int
    source: str
    track_id: str
    x: float
    y: float
    conf: float
    status: str = "MEASURED"


def load_jsonl(path: str | Path) -> list[TrackRecord]:
    file_path = Path(path)
    records: list[TrackRecord] = []

    with file_path.open("r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue

            data: dict[str, Any] = json.loads(line)
            missing = [k for k in REQUIRED_KEYS if k not in data]
            if missing:
                raise ValueError(f"{file_path}:{line_no} 누락된 필드: {missing}")

            records.append(
                TrackRecord(
                    ts_ms=int(data["ts_ms"]),
                    source=str(data["source"]),
                    track_id=str(data["track_id"]),
                    x=float(data["x"]),
                    y=float(data["y"]),
                    conf=float(data["conf"]),
                )
            )

    return records