# 재현 안내

먼저 [기존 C10 재현 번들](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)을 빈 폴더에 풀고 루트의 `BUNDLE_CONTENTS.sha256`을 `C10_BUNDLE_CONTENTS.sha256`으로 이름을 바꾼다. 같은 폴더에 이 연구 번들을 풀면 C10·AR11의 두 동결 배포와 공개 회귀 자료를 함께 사용할 수 있다. 작업 디렉터리는 두 번들의 루트, 실행 환경은 Windows Python 3.14다.

```powershell
python -B work/neumann_selective_reconstruction/experiment.py run
python -B work/neumann_selective_reconstruction/audit/reconcile.py
```

새 실행은 기존 파일과 충돌하면 중단하므로 별도의 추출 사본에서 `RAW_RESULTS.json`, `RECONCILED.json`을 각각 보존하고 실행한다. `experiment.py run`은 저장소의 C10 봉인과 이번 연구의 최초 판정표·실험 규칙·고정 원시 자료의 해시를 검증한다. 포함한 `inventory.py`의 인벤토리 재생에는 `work/neumann_archive_push`에 고정 Git 객체가 필요하다. 일상적인 점검은 번들의 원본 인벤토리를 그대로 사용할 수 있다.

`audit/reconcile.py`는 동결 AR11 해시, 직접·간접 범위, 부재 근거의 전파, 원래 호출의 우회, 표준 대조와의 동일한 저장 출력 및 기존 후속 과제 채점을 검사한다. 파일에 기록된 타이밍은 원래 환경의 값이며 실행 시간은 호스트에 따라 다르다. 이 공개 자료는 모두 과거에 소비한 회귀 자료다.
