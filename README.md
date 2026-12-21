# ChronoAlign

IR 드론 및 교차로 CCTV 트랙 로그를 대상으로 **로그 파싱·필터링·중복 병합·시간 정렬/갭 태깅·리포트 생성**을 수행하는 결정론적 Python CLI 엔진입니다. 웹/프런트엔드 의존성을 걷어내고 백엔드 정합성과 회귀 검증에 집중합니다.

## 프로젝트 구조

```text
chrono-align/
├── README.md
├── pyproject.toml
├── config/
│   └── rules.yaml            # 허용 시간 오차, 중복 거리, 신뢰도 임계값
├── data/
│   └── samples/
│       └── tracks.jsonl      # 드론/CCTV 샘플 로그
├── db/
│   └── schema.sql            # 핵심 스키마 정의
├── src/
│   └── chrono_align/
│       ├── cli.py            # CLI 진입점 (align, validate, report)
│       ├── config.py         # rules.yaml 로더
│       ├── ingest/           # JSONL 로딩 및 스키마 검증
│       ├── fusion/           # 저신뢰도 필터링 및 중복 병합(MERGED)
│       ├── sync/             # 정렬 및 결측 구간 태깅(GAP)
│       └── report/           # JSON / Markdown 요약 리포트 생성
└── tests/
    └── test_sync.py          # 파이프라인·역전 정렬·CLI 오버라이드 테스트