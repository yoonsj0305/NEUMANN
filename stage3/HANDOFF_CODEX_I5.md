# I5 독립 검증 인계 (Codex용)

- 대상: AR5 통합 후보 I5. 동결 배포 `deploy/neumann_worker_ar5b`, 배포 트리 해시 `f182044fde9629491b7b10939c0544071090332cb50024d2cb8e3d078df205c9`(l3w_build 규칙: .py 파일별 sha256의 정렬 JSON을 다시 sha256). 기록은 results/L3/ar5/FREEZE.md.
- 실행은 반드시 무결성 실행기 `stage3/i5_launch.py`를 거친다:
  `python3 i5_launch.py <배포 디렉터리> LQYFU --log run_identity.jsonl`. 다과제 세션은 `LQYU`.
  - 시작할 때 배포 해시·모드·옵션 해시를 확인한다. 어긋나면 `["integrity-error", 이유]`를 출력하고 종료 코드 3으로 멈춘다.
  - 모든 law-session 요청에 I5 옵션을 넣는다. 다른 옵션이 실린 요청은 거부한다.
  - 모든 결과에 `run_identity`(배포 해시, 모드, 옵션 해시)를 붙인다.
  - 프로토콜은 EVAL1_PROTOCOL.md와 같다(줄 JSON, observe 응답).
- 시험: tests/test_i5_launch.py.
  - 실행기 출력이 같은 옵션의 맨 워커와 같다(명세·상태·질의 수).
  - 해시·모드·옵션이 어긋나면 거부한다.
- 외부 CPU 25 s·메모리 2 GiB 한도는 평가자가 건다(EVAL1_PROTOCOL §10). 과제 CPU 24 s는 public.task_cpu로 준다.
- 설계 채팅의 평가 요구(DECISIONS 2026-12-14 16:39): 새 생성기·문제군, 평가자 개입 없는 자율 수정, 수정 제거·기억 제거 대조, 같은 문법의 STD-INC(`stage3/l3ar3_stdinc.py`) 비교, 학습·발견·검증 비용 포함 효율, 24 CPU s·2 GiB.
  - 수정 제거 대조: 옵션에서 ss_revise를 뺀 것. 실행기는 고정 옵션만 허용하므로, 대조 팔은 같은 배포의 맨 워커에 옵션 파일 I5_OPTS에서 ss_revise만 뺀 요청으로 돌리고, 그 사실을 기록한다.
  - 기억 제거 대조: 라이브러리를 비운다.
