from __future__ import annotations

from dataclasses import replace

from chrono_align.ingest.loader import TrackRecord


def align_streams(
    records: list[TrackRecord],
    gap_threshold_ms: int = 1500,
) -> list[TrackRecord]:
    ordered = sorted(records, key=lambda r: (r.ts_ms, r.source, r.track_id))
    aligned: list[TrackRecord] = []

    prev_ts: int | None = None
    for rec in ordered:
        status = rec.status
        if prev_ts is not None and (rec.ts_ms - prev_ts) > gap_threshold_ms:
            status = "GAP"
        aligned.append(replace(rec, status=status))
        prev_ts = rec.ts_ms

    return aligned