# Phase III · 재현

Python 3.14가 있는 Windows의 새 폴더에 순서대로 세 번들을 푼다. 먼저 [C10 독립 평가 ZIP](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)을 풀고 루트의 `BUNDLE_CONTENTS.sha256`을 `C10_BUNDLE_CONTENTS.sha256`으로 이름을 바꾼다. 다음으로 [Phase II ZIP](https://github.com/yoonsj0305/NEUMANN/blob/b31f5f9/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE2.zip)을 풀고 루트 체크섬 파일을 `PHASE2_BUNDLE_CONTENTS.sha256`으로 바꾼다. 마지막으로 Phase III ZIP을 같은 폴더에 푼다. 세 체크섬 목록은 추출 폴더를 기준으로 한다.

원시 기록에서 집계를 재현하려면 `outputs/neumann_reconstruction_phase3/SUMMARY.json`을 보존 후 이름만 바꾸고 `summarize.py`를 실행한다. 결과 전체를 재실행하려면 그 아래 `RAW_RESULTS`를 복사하거나 이름을 바꾼다. 작업 스크립트는 기존 파일을 덮어쓰지 않는다.

```powershell
$phase = 'work/neumann_reconstruction_phase3'
foreach ($area in 'A', 'B', 'C') { py -3.14 -B "$phase/seal.py" verify $area }
py -3.14 -B "$phase/replay.py" causes
py -3.14 -B "$phase/replay.py" apply
py -3.14 -B "$phase/replay.py" remove
py -3.14 -B "$phase/inverse.py"
py -3.14 -B "$phase/ripple.py"
py -3.14 -B "$phase/short.py"
```

후속 실험은 초기 원시 기록을 바이트 단위로 참조하므로 실행 선택이 두 가지다. 배포된 원본 `apply`·`remove` 기록이 있을 때는 원본 `SUPPLEMENT_SEAL.json`을 유지하고 `followup.py run`을 실행한다. A를 새로 재생했다면 그 작업용 폴더의 `SUPPLEMENT_SEAL.json`을 보존 후 이름을 바꾸고 `followup.py seal`, `followup.py run`을 실행한다. 이후 `summarize.py`로 새 기록을 집계한다. 시간과 메모리 값은 변동할 수 있으므로 원본 수치와 재실행 측정을 별도 보관한다.
