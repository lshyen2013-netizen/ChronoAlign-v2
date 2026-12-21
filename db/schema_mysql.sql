CREATE DATABASE IF NOT EXISTS chrono_align
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE chrono_align;

CREATE TABLE IF NOT EXISTS alignment_runs (
    run_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    input_path VARCHAR(512) NOT NULL,
    min_confidence DOUBLE NOT NULL,
    gap_threshold_ms BIGINT NOT NULL,
    raw_count INT NOT NULL,
    fused_count INT NOT NULL,
    aligned_count INT NOT NULL,
    merged_count INT NOT NULL,
    gap_count INT NOT NULL,
    PRIMARY KEY (run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aligned_tracks (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    run_id BIGINT UNSIGNED NOT NULL,
    ts_ms BIGINT NOT NULL,
    source VARCHAR(128) NOT NULL,
    track_id VARCHAR(128) NOT NULL,
    x DOUBLE NOT NULL,
    y DOUBLE NOT NULL,
    conf DOUBLE NOT NULL,
    status VARCHAR(32) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_aligned_tracks_run_ts (run_id, ts_ms),
    CONSTRAINT fk_aligned_tracks_run
        FOREIGN KEY (run_id) REFERENCES alignment_runs(run_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;