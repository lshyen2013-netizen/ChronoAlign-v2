from __future__ import annotations

import argparse
from pathlib import Path

from chrono_align.config import load_rules
from chrono_align.fusion.filter import filter_and_dedup
from chrono_align.ingest.loader import load_jsonl
from chrono_align.report.summary import build_report, write_reports
from chrono_align.sync.aligner import align_streams


def main() -> None:
    parser = argparse.ArgumentParser(prog="chrono-align")
    sub = parser.add_subparsers(dest="command", required=True)

    align_cmd = sub.add_parser("align", help="로그 로드, 필터/병합, 정렬 및 갭 태깅")
    align_cmd.add_argument("--input", required=True, type=Path)
    align_cmd.add_argument("--config", default=Path("config/rules.yaml"), type=Path)
    align_cmd.add_argument("--min-conf", type=float, default=None)
    align_cmd.add_argument("--gap-ms", type=int, default=None)
    align_cmd.add_argument("--report-dir", type=Path, default=None)

    args = parser.parse_args()

    if args.command == "align":
        rules = load_rules(args.config)
        min_conf = args.min_conf if args.min_conf is not None else rules.fusion.min_confidence
        gap_ms = args.gap_ms if args.gap_ms is not None else rules.sync.gap_threshold_ms

        raw = load_jsonl(args.input)
        fused = filter_and_dedup(
            raw,
            min_confidence=min_conf,
            dedup_distance_m=rules.sync.dedup_distance_m,
        )
        aligned = align_streams(fused, gap_threshold_ms=gap_ms)

        print(f"입력: {len(raw)}건 -> 정제 후: {len(aligned)}건 (min_conf={min_conf}, gap_ms={gap_ms})")
        for r in aligned:
            print(
                f"[{r.status:8s}] ts={r.ts_ms} src={r.source:10s} "
                f"id={r.track_id} pos=({r.x:.1f}, {r.y:.1f}) conf={r.conf:.2f}"
            )

        if args.report_dir is not None:
            report = build_report(raw, fused, aligned)
            write_reports(report, args.report_dir)
            print(f"리포트 저장 완료: {args.report_dir / 'report.json'}, {args.report_dir / 'report.md'}")


if __name__ == "__main__":
    main()