# AR26 · 재현

Windows Python 3.14가 있는 새 폴더에서 [독립 C10 번들](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)과 [Phase II 번들](https://github.com/yoonsj0305/NEUMANN/blob/b31f5f9/research/codex-architecture-2026-12/bundles/NEUMANN_RECONSTRUCTION_PHASE2.zip), 현재 AR26 번들을 순서대로 추출한다. 각 선행 ZIP의 루트 `BUNDLE_CONTENTS.sha256`은 덮어쓰기 전에 이름을 바꾼다. 실행 위치는 추출 루트다.

기존 결과 파일은 먼저 보존한다. 아래 재집계는 기존 원시 기록에 기반한다. `LINEAGE_CHECKED.json`과 `SUMMARY.json`만 이름을 바꿔 작업하면 된다. `WRONG_REFERENCE`라고 표시된 원본은 최초 결함을 재현하기 위한 별도 증거다.

```powershell
py -3.14 -B work/neumann_ar26_validation/validation.py regrade
py -3.14 -B work/neumann_ar26_validation/summary.py
```

실제 신규 계보를 재실행하려면 `RAW_RESULTS/lineages`만 이름을 바꾼 다음 아래 명령을 사용한다. 기존 봉인 자료 `CONSUMED_FIXTURES.json`, `SEAL.json`을 사용한다. `lineages.py seal`은 새 과제를 만드는 명령이다. 원본 수치와 재실행 CPU를 구분한다.

```powershell
py -3.14 -B work/neumann_ar26_independent/lineages.py 0 1 2 3
```

공개 L26·probe 비교는 `RAW_RESULTS/replay`를 보존한 뒤 `validation.py L26 C26F` 등으로 실행할 수 있다. 두 옵션과 두 세트를 사용한다. 수정 비교는 `REPAIR.json`이나 `PHASE2_REPAIR_CONTROL.json`의 원본을 보존한 뒤 각각 `repair.py`, `repair_control.py`를 실행한다. 공개 FACT 제거 대조의 원래 봉인은 오프라인 재채점 수정 이전의 `validation.py`에 대한 것이다. 작업 복사본에서 현재 스크립트를 보존하고 `initial/validation.py`를 그 자리에 복사한 뒤 `PUBLIC_ABLATIONS.json`을 이름 변경하고 `public_ablation.py run`으로 당시 조건을 재실행한다. 현재 스크립트와 새 공개 입력 기록을 사용하려면 작업 복사본에서 기존 `CONTROL_FOLLOWUP_SEAL.json`을 보존하고 `seal`, `run`을 차례로 실행한다.

워커 소스를 처음부터 다시 구축하려면 NEUMANN Git 복제본에서 `design/discovery-chain`의 참조를 받은 뒤 `50c2962`의 `stage3/l3w_build.py`를 사용한다. 파일 내용의 CRLF를 LF로 정규화한 원본 SHA-256을 `IDENTITY.json`에서 확인한다. 포함된 `prepare.py materialize`는 로컬 Git 복제본 `work/neumann_archive_push`의 동일 소스 객체와 `b4df330`의 공개 기록을 읽는다. 개발 머신 경로가 들어 있는 공식 하니스 소스는 번들에서 제외했고 옵션을 펼친 `OPTS.json`을 제공했다.
