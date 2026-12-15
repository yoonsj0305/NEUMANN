# Phase IV · 증거 및 무결성 감사

| 검사 | 증거 | 적용 범위 |
| --- | --- | --- |
| 버전 공간 | `possibility.py`의 명시적 목록과 비트맵, 행 제약을 `exact_model_audit`의 독립 직접 계산과 비교했다. | 104개 관측·정정 상태에서 가능한 전체 벡터 집합 일치. |
| 관측의 최소성 | `optimum`의 잔차 공간 경로와 `exhaustive_minimum`의 질의 부분집합을 비교했다. | 주어진 선형 계약, 고정 비용, 공개 질의 메뉴에 한정. 적응형 경로도 결과를 승인하는 지점에서 행공간 조건을 만족해야 한다. |
| 권한 및 근거 | `certify`가 기존 `Common Knowledge.check`에 범위 권한과 관측 키를 요청하고, 플러그인이 XOR 증서를 검증한다. | 숨은 오라클의 목표 답은 채점에만 사용했다. 클래스 완전성은 봉인 시험의 계약이다. |
| 새로운 평가 자료 | 개발은 수작업 3변수 관계, 결과는 동결 소스와 무작위 봉인한 신규 16개 사례다. `SEAL.json`은 생성 시의 소스·증거 해시를 갖는다. | 한 호스트의 독립 생성·채점 경로다. 독립 연구기관의 검증이나 악의적 프로세스에 대한 격리를 주장하지 않는다. |
| 기존 원리 계승 | `history.py`는 Phase III C10/제거/피드백 원시 제출식과 기존 평가기의 자연수 실행을 재사용한다. 기존 SR의 후보/정당화 구분, RI의 경쟁 예측 분리, Goal Scope Transfer의 관측 충분성 기준은 선행 설계 근거로 사용했다. | SR 전체 발견기나 RI의 환경 학습기를 새 경로에 연결하지 않았다. 신규 실험은 일반 버전 공간 필터와 선형 제약 비교다. |
| 근거 철회와 상충 | 네 사례의 잘못 저장된 첫 값, 재질의로 얻은 새 값, 수정 전후 상태를 보존했다. 반대인 두 사실을 함께 입력하면 공집합을 승인하지 않는다. | 명시적으로 잘못 준 자료를 철회하는 대조다. 자율적인 다세대 오류 수정 성과는 Phase III의 범위를 유지한다. |
| 상태 압축 손실 | `ASSAY.json`의 `loss_counterexample`에서 두 제약 상태가 같은 목표값 집합을 갖지만 다음 증거 후 서로 다른 결론을 보임을 확인했다. | 원래 모든 가능 구조를 구별하는 데 필요한 상관 관계를 잃는 압축은 기각했다. |

기존 아키텍처 비교와도 일치한다. R2에서는 고정점 요약이 합성에 필요한 상호작용을 잃었고, 충분한 관계 요약은 기존 방식으로 재현됐다. R4에서는 관측 인터페이스가 구별을 허용하는 경우와 모든 허용 실험에서 구별 불가능한 경우가 공존했다. 이번 범위에서도 비슷한 경계가 실제 C10 회귀와 두 선형 의미에서 확인됐다.

시계 분해능 후속 도구의 첫 시도는 `experiment`라는 이름이 Common Knowledge 디렉터리의 모듈을 먼저 찾아, 실험 전에 import 단계에서 중단됐다. 가져오기 순서만 고쳤다. 최초 소스는 `work/neumann_reconstruction_phase4_timing/initial/measure.py`에 보존했다. SHA-256은 `65a4865f81344d8626eb642f6e72200502ee8856d4c10c3b016d1942d4addc55`다. 최초 과제 결과와 봉인은 변경하지 않았다.

후속 계측과 공개 아카이브에는 결과가 이미 소비된 `CONSUMED_FIXTURES.json`만 들어 있다. 봉인을 열기 전에 소스와 생성물을 고정했다. 이번 자료는 다음 독립 평가의 회귀 자료로만 사용할 수 있다.

[Phase III 기준](https://github.com/yoonsj0305/NEUMANN/blob/d5da611/research/codex-architecture-2026-12/reports/neumann_reconstruction_phase3/REPORT.md) · [Goal Scope Transfer 기준](https://github.com/yoonsj0305/NEUMANN/tree/d5da611/research/codex-architecture-2026-12/reports/neumann_goal_scope_transfer) · [경쟁 모델 범위 기준](https://github.com/yoonsj0305/NEUMANN/tree/d5da611/research/codex-architecture-2026-12/reports/neumann_competing_model_scope)
