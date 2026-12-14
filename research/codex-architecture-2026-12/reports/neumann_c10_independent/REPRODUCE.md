# C10·AR11 검증 재현

ZIP을 빈 폴더에 풀고 해당 루트에서 Windows Python 3.14로 실행한다. 동결 배포의 `.py` 파일과 옵션은 원본 해시와 대조된 바이트로 포함된다. `BUNDLE_CONTENTS.sha256`은 번들 전체 파일 목록이다. `SEAL.json`, `SUPPLEMENT.sha256` 및 `FOLLOWUP.sha256`은 단계별 입력과 방법을 고정한다.

원시 실행 기록과 쓰기가 충돌하지 않도록 실행 명령은 별도 작업 사본에서 사용한다. `check.py grade`는 새 `SCORES.json`을 배타적으로 생성하므로 재집계 시 해당 파일을 다른 이름으로 보존한 작업 사본에서 실행한다. CPU는 호스트마다 달라질 수 있다. 초기 기록과 정정 기록을 분리한다.

```powershell
python -B work/neumann_c10_independent/audit/check.py grade
python -B work/neumann_c10_independent/audit/check.py static
python -B work/neumann_c10_independent/audit/check.py ripple
```

새 실행 기록이 들어갈 경로를 비운 작업 사본에서 다음 순서로 전체 평가를 실행한다. `supplied`와 같은 기억을 공급받는 증분 대조군은 C10 원시 실행에 의존한다. Python 표준 라이브러리와 번들에 포함한 Windows Job 계측 모듈을 사용한다.

```powershell
python -B work/neumann_c10_independent/run.py diagnostics c10 no-lc no-memory dirty no-revision std-inc supplied ar11 rip0
python -B work/neumann_c10_independent/audit/fault_trial.py
python -B work/neumann_c10_independent/audit/supplement.py std-inc-lc-own std-inc-lc-same
python -B work/neumann_c10_independent/audit/fault_trial_checked.py
python -B work/neumann_c10_independent/audit/boundary_probe.py
```

공개 자료에는 이미 평가를 마친 과제만 포함한다. 기존 동결 모듈을 다시 만들려면 `rebuild.py`가 가리키는 공개 소스 커밋을 별도로 확보한다. ARC·FSM·기타 외부 봉인 자료는 이 번들에서 읽지 않는다.
