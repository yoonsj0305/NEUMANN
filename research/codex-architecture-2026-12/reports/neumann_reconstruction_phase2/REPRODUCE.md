# Phase II · 재현

Python 3.14가 있는 Windows에서 작업한다. [C10 독립 평가 번들](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)을 새 폴더에 먼저 풀고, 그 루트의 `BUNDLE_CONTENTS.sha256`을 `C10_BUNDLE_CONTENTS.sha256`으로 이름을 바꾼다. Phase II ZIP을 그 폴더에 이어서 푼다. 두 번들의 체크섬은 풀어 놓은 작업공간을 기준으로 한 SHA-256이다. Phase II에는 정확한 upstream 소스 사본, 소비된 8세대 관측 및 채점 자료, 변경 경로와 양쪽의 원시 결과가 들어 있다.

재생용 복사본에서 작업한다. 원본 결과를 보관하려면 Phase II의 `RAW_RESULTS`와 `SUMMARY.json`을 이름만 바꾸어 둔다. 스크립트는 기존 원시 파일에 덮어쓰지 않는다. 초기 파일의 해시는 `LONG_LIFECYCLE_SEAL.json`의 `lifecycle.py`를 `initial/lifecycle.py`에, `AUDITS_INITIAL.sha256`의 `constraint_cost.py`를 `initial/constraint_cost.py`에 대입해 검사한다.

```powershell
$phase = 'work/neumann_reconstruction_phase2'
py -3.14 -B "$phase/repair_tests.py" run
foreach ($domain in 'nat', 'rel', 'list') {
    py -3.14 -B "$phase/lifecycle.py" long $domain
    py -3.14 -B "$phase/lifecycle.py" short $domain
}
py -3.14 -B "$phase/constraint_replay.py" run
py -3.14 -B "$phase/constraint_cost.py"
py -3.14 -B "$phase/authority.py"
py -3.14 -B "$phase/summarize.py"
```

기존 원시 파일에서 결과만 다시 집계하려면 `SUMMARY.json`의 사본을 보관한 다음 마지막 명령만 실행한다. 시간이 변동할 수 있으므로 별도 재실행은 판정, 실행식, 질의, 호출 횟수 및 숨은 반례를 비교한다. 동결 워커의 원래 파일은 수정하지 않는다. 결과가 알려진 이 패널은 다음 독립 평가의 학습 외부 검증 자료로 사용할 수 없다.
