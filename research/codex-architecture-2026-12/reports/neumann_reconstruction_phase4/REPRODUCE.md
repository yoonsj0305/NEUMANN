# Phase IV · 재현

Python 3.14가 있는 Windows의 새 폴더에 아래 ZIP을 순서대로 푼다. 각 ZIP을 푼 다음 루트의 `BUNDLE_CONTENTS.sha256`을 해당 단계 이름으로 바꾸고 다음 ZIP을 푼다.

1. [C10 독립 평가](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)
2. [Phase II](https://github.com/yoonsj0305/NEUMANN/blob/b31f5f9/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE2.zip)
3. [Phase III](https://github.com/yoonsj0305/NEUMANN/blob/d5da611/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE3.zip)
4. 현재 Phase IV ZIP

원시 기록을 유지한 작업 복사본에서 아래 명령을 사용한다. 먼저 Phase IV의 `HISTORY.json`, `ASSAY.json`, `TIMING.json`은 원본 이름을 바꾸어 보관한다. `CONSUMED_FIXTURES.json`과 `SEAL.json`은 그대로 둔다. `fixtures.py`는 새 과제를 봉인하는 도구이므로 기존 결과 재현에는 호출하지 않는다.

```powershell
$phase = 'work/neumann_reconstruction_phase4'
py -3.14 -B "$phase/history.py"
py -3.14 -B "$phase/experiment.py"
```

측정 변동 때문에 새 `HISTORY.json`과 `ASSAY.json`은 파일 해시가 달라질 수 있다. 원본 결과로 후속 반복 측정을 실행하려면 첫 두 파일의 원래 버전을 먼저 되돌린 뒤 다음 명령을 실행한다.

```powershell
py -3.14 -B work/neumann_reconstruction_phase4_timing/measure.py run
```

두 선행 패널을 새로 재생한 결과를 반복 측정하려면 작업 복사본의 `TIMING_SEAL.json`을 보존 후 이름을 바꾸고 `measure.py seal`을 먼저 실행한다. `TIMING_PROTOCOL.md`에 포함 비용과 새 피드백 판정을 기록했다. 재실행의 CPU와 커밋은 따로 보존하고 인증·질의·전체 후보 집합·정정 상태를 비교한다.
