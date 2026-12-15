# Phase II · 감사 기록

## 갱신 경로

- `work/neumann_reconstruction_phase2/entry.py`가 격리 워커에서 C10·AR11의 `AR.ingest`를 선택한다. 후보는 `topology.py`와 Python의 `graphlib.TopologicalSorter`를 사용한다. 두 실행의 공통 Windows 어댑터, 실제 옵션, 예산은 과제별 원시 기록에 남아 있다.
- `topology.py`는 Phase I의 슬롯과 참조 해석 및 기존 `outputs/neumann_common_knowledge/core.py::check`를 호출한다. 후보 워커에서 동결 갱신 호출은 0회였다. 활성 라이브러리에서 제외된 기록의 원인은 반환된 사건 로그에 남는다.
- 합성 그래프의 C1·LC, 다중 부모, 무효 부모의 자손, 충돌 개정, 순환과 그 후손, 무관 가지 시험은 `repair_tests.py`와 `REPAIR_TESTS.json`에 있다. 실제 AR11에서는 `repair`와 `continuation`을 각각 재실행했다. 96개 장기 과제에서 자율 수정 0회이므로 장기 반복 수정의 검증 강도는 다르다.

## 제약과 적용 범위

- `constraint_replay.py`는 고정된 `plan2.py::plan_seq`의 한 단계와 재귀 접미 목표 역상, `l3ar10_invert.py::derive`의 `preimage`를 교체한다. 원래 AST 함수 정의와 정확히 한 번 나타나는 교체 위치를 검사한다. 기호열·정수 목표 양쪽에서 `constraints.py::pullback`을 호출한다.
- 자연수 29개 제출의 기존 증거 라벨은 `VERIFIED(P)` 17개(정답 10, 오답 7), `UNKNOWN` 12개(정답 4, 오답 8)였다. `VERIFIED(P)`는 기존 유한 관측 증거다. `nat-1/1`은 관측 밖 입력 3에서 기대값 1 대신 5를 냈다. `nat-1/2`는 앞선 오답 식의 의존성을 담고 입력 0에서 기대값 0과 일치하지 않았다.
- `authority.py`는 숨은 채점 자료를 오답 식별과 반례 표시에만 사용한다. 실제 적용 권한 판단에는 제공된 관측과 범위만 입력한다. 가설을 라이브러리에 유지하는 선택과 증거 있는 추론의 권한을 구분한다. 보조 권한 검사에서 UNKNOWN을 계산한 것과 본체에서 제출하거나 승인한 것 사이의 차이를 유지했다.

## 재실행 이력

초기 짧은 회귀 실행은 평가용 `Task`의 필드 이름 세 개가 맞지 않아 워커 시작 전 중단됐다. 호출부에서 `dom`, `line`, `gen`으로 고친 뒤 짧은 16개 패널을 실행했다. 먼저 완료한 96개 패널 결과는 그대로 보존했다. 초기 소스와 해시는 `initial/lifecycle.py`와 `LONG_LIFECYCLE_SEAL.json`에 있다.

제약 타이밍 수집의 첫 시도는 의미상 같은 튜플과 JSON 배열을 직접 비교한 검증에서 중단됐다. 두 표현을 같은 JSON 형태로 정규화한 뒤 사전 지정한 세 짝 배치를 수집했다. 이전 소스와 해시는 `initial/constraint_cost.py`와 `AUDITS_INITIAL.sha256`에 있다. 두 수정 모두 동결 워커, 비교 조건, 원시 결과를 변경하지 않았다.
