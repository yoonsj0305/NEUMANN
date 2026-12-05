# 기록만 한 버그 (CLAUDE.md 규칙 3)

- 2026-11-18 · `stage1/record_run.py`의 푸시 대상이 `stage1/baselines`로 고정돼 있어 다른 브랜치에서는 푸시가 일어나지 않는다(결과 영향 없음; 기록 커밋 뒤 `stage1/candidate`를 손으로 푸시함).
- 2026-11-18 · 위 버그를 고쳤다: 기록 스크립트가 현재 브랜치로 푸시한다 (설계 채팅 지시, C3-1 시작 시).
- 2026-11-18 · `stage1/record_run.py`는 재개 구간의 중단 사유를 "세션 백그라운드 2시간 한도"로 고정해 적는다. 컨테이너 재시작 같은 다른 사유도 같은 문구가 된다(값 영향 없음; RESULTS.md 정정 항목으로 바로잡음).
- 2026-11-26 · `stage3/e0.py`와 `stage2/e0.py`(E-0)가 모듈 이름이 같다. stage1·stage2를 sys.path 앞에 두고 `import e0`하면 E-0 모듈이 잡힌다. 스크립트로 실행할 때는 영향이 없다(3-E0 결과 영향 없음).
- 2026-12-03 · CHAIN META: 조건 A·B·C가 같은 결과 파일 이름(partial_admit1_order8.json, chain_admit1_order8_n9_...json)을 써서 A의 프로그램이 B에 덮였다. A는 벽시계 9,000초 한도에 걸려 판정 전에 끝났다. chain2.py는 --tag로 이름을 나눈다.
- 2026-12-04 · LEAN6: A2 seed f 첫 실행이 OOM으로 죽었다(내 REP 개발 실행과 동시 실행, 자원 규칙 위반). g·h 뒤에 다시 돌린다. 로그 l6A2_f_killed.
- 2026-12-05 · ADDM dev: `plan2.op_kind`·`seq_faithful`·`learn_module`가 계산 전에 캐시 값을 먼저 쓴다(재귀 방지용). 하드 CPU 한도가 그 사이를 끊으면 반쯤 쓴 사실이 남아 bin_mul이 곱셈으로 인식되지 않았다(dev에서 WITHIN-ind 19/24). 인터럽트 시 새로 쓴 키를 지우는 래퍼로 고쳤다. 정상 실행의 의미는 같다.
- 2026-12-05 · ADDM dev: SIGPROF 한도가 함수 반환 직후 finally 안에서 터져 실행이 죽었다(d6). 무장 플래그와 바깥 try로 고쳤다. 늦게 온 신호는 BUDGET으로 흡수된다.
- 2026-12-05 · ADDM dev: 두 실행을 동시에 돌려 OOM으로 하나가 죽었다(7 GB 기계, 각 3.3 GB). 이후 순차 실행만 한다.
- 2026-12-05 · REPAIR 시험: REP_norep_v 실행 중 클라우드 환경 재시작으로 중단, 같은 명령으로 처음부터 다시 돌림(결과 없음, 덮어쓰기 아님).
- 2026-12-05 · REPAIR 시험: AMNESIA 대조군이 fin 앞에서 'last' 모듈을 지운 뒤, 마지막 판정 단계에서 del 단계 해(last 호출)를 평가하다 KeyError로 죽었다(풀이는 끝난 뒤; fin 해결 0/24 v·w, 로그 보존: LOG_REP_amnesia_*_crash_judge). 판정 전에 last를 되돌리게 고치고 REP_amnesia2_*로 다시 돌림.
