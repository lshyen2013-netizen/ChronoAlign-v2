from __future__ import annotations

from dataclasses import replace

from chrono_align.ingest.loader import TrackRecord


def apply_clock_offsets(
    records: list[TrackRecord],
    offsets_ms: dict[str, int] | None = None,
) -> list[TrackRecord]:
    if not offsets_ms:
        return list(records)

    adjusted: list[TrackRecord] = []
    for rec in records:
        offset = offsets_ms.get(rec.source, 0)
        adjusted.append(replace(rec, ts_ms=rec.ts_ms + offset))
    return adjusted
