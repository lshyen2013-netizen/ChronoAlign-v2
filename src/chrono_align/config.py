# src/chrono_align/config.py (신규)
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass(frozen=True)
class SyncRules:
    max_clock_skew_ms: int = 500
    gap_threshold_ms: int = 1500
    dedup_distance_m: float = 3.0


@dataclass(frozen=True)
class FusionRules:
    min_confidence: float = 0.5
    max_jump_m: float = 25.0


@dataclass(frozen=True)
class Rules:
    sync: SyncRules
    fusion: FusionRules


def load_rules(path: str | Path = "config/rules.yaml") -> Rules:
    file_path = Path(path)
    if not file_path.exists():
        return Rules(SyncRules(), FusionRules())

    data = yaml.safe_load(file_path.read_text(encoding="utf-8")) or {}
    sync_raw = data.get("sync") or {}
    fusion_raw = data.get("fusion") or {}

    return Rules(
        sync=SyncRules(
            max_clock_skew_ms=int(sync_raw.get("max_clock_skew_ms", 500)),
            gap_threshold_ms=int(sync_raw.get("gap_threshold_ms", 1500)),
            dedup_distance_m=float(sync_raw.get("dedup_distance_m", 3.0)),
        ),
        fusion=FusionRules(
            min_confidence=float(fusion_raw.get("min_confidence", 0.5)),
            max_jump_m=float(fusion_raw.get("max_jump_m", 25.0)),
        ),
    )