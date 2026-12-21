from __future__ import annotations

import math
from dataclasses import replace

from chrono_align.ingest.loader import TrackRecord


def filter_and_dedup(
    records: list[TrackRecord],
    min_confidence: float = 0.5,
    dedup_distance_m: float = 3.0,
    dedup_window_ms: int = 300,
) -> list[TrackRecord]:
    filtered = [r for r in records if r.conf >= min_confidence]
    filtered.sort(key=lambda r: r.ts_ms)

    kept: list[TrackRecord] = []
    for rec in filtered:
        is_dup = False
        for idx in range(len(kept) - 1, -1, -1):
            prev = kept[idx]
            if rec.ts_ms - prev.ts_ms > dedup_window_ms:
                break
            dist = math.hypot(rec.x - prev.x, rec.y - prev.y)
            if dist <= dedup_distance_m and rec.source != prev.source:
                best = rec if rec.conf > prev.conf else prev
                kept[idx] = replace(best, status="MERGED")
                is_dup = True
                break
        if not is_dup:
            kept.append(rec)

    return kept