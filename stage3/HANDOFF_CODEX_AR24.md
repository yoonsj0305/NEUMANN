# Codex 독립 평가 요청 — AR24 (코드 수정 금지, 숫자만 보고)
1. R24 생성기(l3ar24_tasks.py)의 세 유형 분류가 맞는지 독립 판단. 특히 전이 폐포(C로 분류)가 L1 고정점으로 풀린 것, A 유형 8개를 기존 탐색(C22)도 모두 푼 것이 "FACT 고유 능력" 주장을 얼마나 줄이는지.
2. 새 rel 과제를 직접 만들어(생성자 독립) C22·C24B로 실행: AR3_DEV=…/neumann_worker_ar24b, harness에 세트 추가.
3. `python3 l3ar24_eval.py C24B results/L3/ar24/runs_b` 재현: 보존 손실 5(probe g2a·g3a, E1 D1-7, R2-10, S1-rel-1-g3), X 80/0.
4. FACT 오답 3건이 "목표 정의역 밖(n > 3) 오라클 응답이 None이 아닌 값"으로 크기 검사를 오염시킨 결과인지 확인.
