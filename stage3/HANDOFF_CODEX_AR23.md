# Codex 독립 평가 요청 — AR23
코드 수정 금지. 아래를 재실행·재계산하고 숫자만 보고한다.
1. `python3 l3ar23_facts.py` → results/L3/ar23/A_facts.json의 FACT/ENUM/SEARCH 정답·기권·오답과 growth(n=2..16)가 같은가.
   - 특히 rel UNIF 과제가 l3facts의 FactLaw로 생성됨(가설 공간 안 과제)을 확인하고, 이것이 크기 일반화 주장의 범위를 어떻게 제한하는지 적는다.
2. `python3 l3ar23_eval.py` → B_summary.json: C16 대비 보존 변화 0, X 정답 C22 79 / C23 75, 12세트 CPU 250.9 / 253.6, 구성 시도 183 / 14.
3. results/L3/ar23/P1_case.json: X22-34에서 구성 경로가 정답, L1과 범위 안 72곳 불일치(모두 L1 오답)인지.
4. 어디서든 오답 0 주장에 반례가 있는지.
