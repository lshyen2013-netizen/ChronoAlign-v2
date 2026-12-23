USE chrono_align;

-- 1. 실행별 GAP 비율 및 병합 비율
SELECT
    run_id,
    created_at,
    raw_count,
    aligned_count,
    merged_count,
    gap_count,
    ROUND(gap_count * 100.0 / NULLIF(aligned_count, 0), 2) AS gap_rate_pct
FROM alignment_runs
ORDER BY run_id DESC;

-- 2. 소스별 레코드 수, 평균 신뢰도, 상태 분포
SELECT
    run_id,
    source,
    status,
    COUNT(*) AS record_count,
    ROUND(AVG(conf), 3) AS avg_conf
FROM aligned_tracks
GROUP BY run_id, source, status
ORDER BY run_id DESC, source, status;

-- 3. 연속 트랙 간 시간 간격(ms) 점검 (MySQL 8+ 윈도우 함수)
SELECT
    run_id,
    track_id,
    source,
    ts_ms,
    ts_ms - LAG(ts_ms) OVER (PARTITION BY run_id, track_id ORDER BY ts_ms, id) AS delta_ms,
    status
FROM aligned_tracks
ORDER BY run_id DESC, track_id, ts_ms;
