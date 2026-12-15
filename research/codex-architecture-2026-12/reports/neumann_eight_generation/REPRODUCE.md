# 재현 안내

먼저 [C10 재현 번들](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)을 빈 폴더에 푼다. 루트의 `BUNDLE_CONTENTS.sha256` 이름을 `C10_BUNDLE_CONTENTS.sha256`으로 바꿔 두 번들의 체크섬을 보존한 뒤, 같은 폴더에 이번 번들을 푼다. 경로를 보존하고 Windows Python 3.14에서 실행한다. `SEAL.json`은 최초 코호트의 입력을, 단계별 `*.sha256`은 후속 진단의 스크립트와 규칙을 고정한다.

별도 사본에서 기존 `SUMMARY.json` 및 `AUDIT_RESULTS.json`의 이름을 바꾼 뒤 아래를 실행하면 집계와 원본 의미 실행기 대조가 재현된다. 같은 출력으로 덮어쓰지 않도록 스크립트는 새 파일만 생성한다.

```powershell
python -B work/neumann_eight_generation/summarize.py
python -B work/neumann_eight_generation/check_rows.py
```

완전 재실행 시 별도 사본에서 `RAW_RESULTS`를 보존한 후 세 영역의 기본 팔을 먼저 실행한다. `dirty`는 각 영역의 기본 실행을 완료한 후 실행한다. 원래 실행은 서로 다른 영역을 병행했고, 과제마다 팔은 순차 실행했다. 측정 CPU는 하드웨어와 스케줄링에 따라 달라질 수 있다. 기존 새로 공개된 시드를 사용하면 같은 소비 자료를 다시 평가한다.

```powershell
python -B work/neumann_eight_generation/run_long.py nat
python -B work/neumann_eight_generation/run_long.py rel
python -B work/neumann_eight_generation/run_long.py list
python -B work/neumann_eight_generation/run_long.py nat dirty
python -B work/neumann_eight_generation/run_long.py rel dirty
python -B work/neumann_eight_generation/run_long.py list dirty
python -B work/neumann_eight_generation/repair.py
python -B work/neumann_eight_generation/probe_cost.py
```

새로운 평가에서는 이 자료의 점수를 독립 성적으로 다시 사용하지 않는다. 이전 증인, 해답, 관측 이력이 없던 생성기와 봉인을 사용한다.
