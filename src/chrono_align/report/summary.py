# src/chrono_align/report/summary.py
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

from chrono_align.ingest.loader import TrackRecord


@dataclass(frozen=True)
class AlignmentReport:
    raw_count: int
    fused_count: int
    aligned_count: int
    merged_count: int
    gap_count: int


def build_report(
    raw: list[TrackRecord],
    fused: list[TrackRecord],
    aligned: list[TrackRecord],
) -> AlignmentReport:
    return AlignmentReport(
        raw_count=len(raw),
        fused_count=len(fused),
        aligned_count=len(aligned),
        merged_count=sum(1 for r in aligned if r.status == "MERGED"),
        gap_count=sum(1 for r in aligned if r.status == "GAP"),
    )


def write_reports(report: AlignmentReport, out_dir: str | Path) -> None:
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    (target / "report.json").write_text(
        json.dumps(asdict(report), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    md = "\n".join(
        [
            "# ChronoAlign Report",
            "",
            f"- Raw records: {report.raw_count}",
            f"- After fusion/dedup: {report.fused_count}",
            f"- Aligned output: {report.aligned_count}",
            f"- MERGED: {report.merged_count}",
            f"- GAP: {report.gap_count}",
        ]
    )
    (target / "report.md").write_text(md + "\n", encoding="utf-8")