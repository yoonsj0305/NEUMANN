# Phase V · 재현

Python 3.14가 있는 Windows에서 같은 작업공간 형식에 다음 실험 ZIP을 순서대로 푼다. 각 번들의 루트 `BUNDLE_CONTENTS.sha256` 파일은 번들 이름을 덧붙여 보관하고 다음 파일을 푼다.

1. [C10](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)
2. [Phase II](https://github.com/yoonsj0305/NEUMANN/blob/b31f5f9/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE2.zip)
3. [Phase III](https://github.com/yoonsj0305/NEUMANN/blob/d5da611/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE3.zip)
4. [Phase IV](https://github.com/yoonsj0305/NEUMANN/blob/3d11ac9/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE4.zip)
5. 현재 Phase V ZIP

새로 평가할 작업용 복사본의 Phase V `RAW_RESULTS`에서 `CONSUMED_FIXTURES.json`을 남겨두고, `ASSUMPTIONS.json`, `native`, `transfer`를 별도 이름으로 보존한다. `panel.py`는 새로운 봉인을 만들기 때문에 배포 결과를 재생할 때 실행하지 않는다.

```powershell
$phase = 'work/neumann_reconstruction_phase5'
py -3.14 -B "$phase/assumptions.py"
py -3.14 -B "$phase/native.py" native
py -3.14 -B work/neumann_reconstruction_phase5_recovery/resume.py run
```

`resume.py`는 이미 존재하는 전이 결과를 건너뛴다. 깨끗한 복사본에서는 교정된 평가 장치로 8쌍을 실행한다. 최초 복구에서 완료된 첫 번째 쌍은 GitHub 원본 ZIP에서 그대로 확인할 수 있다. CPU나 메모리 값이 재생에서 바뀔 수 있다.

후속 감사는 원래 원시 파일의 SHA-256을 사용한다. `native`와 `transfer`가 배포본 그대로인 복사본에서 `FOLLOWUP.json`과 `BALANCED_GOALS.json`을 보존 후 이름을 바꾸고 다음 명령을 실행한다. 새로운 재실행 기록으로 후속을 재현하려면 후속 seal 두 개를 작업 복사본에서 보존하고 각각 `seal`을 실행한 뒤 `run`을 실행한다.

```powershell
py -3.14 -B work/neumann_reconstruction_phase5_followup/audit.py run
py -3.14 -B work/neumann_reconstruction_phase5_followup/balance.py run
```

봉인 스크립트 및 생성 자료는 모두 이 평가에서 소비됐다. 후속 독립 평가를 설계할 때는 별도 자료를 사용한다.
