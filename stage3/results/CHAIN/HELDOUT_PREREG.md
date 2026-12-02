# 보류 사슬 사전 등록 (2026-12-02 21:5x KST, 실행 전에 커밋)
- 엔진: `a1fb623`에서 동결한 `stage3/chain.py`의 탐색 코드. 이 커밋은 과제 생성기(데이터)만 더한다. `git diff a1fb623 -- stage3/chain.py`는 추가만 있다.
- 새 과제 9개(`HELD_OUT`). 이 엔진으로 한 번도 돌린 적이 없다.
  - 십진: dec_mul4(a·b·c·d), dec_sqplus(a²+b), dec_cube(a³, 입력 한 구획).
  - 이진: bin_mul4(a·b·c·d), bin_poly(a·b+c).
  - 문자열: pal4(4중 회문), str_dup(x·x), str_dup_pal(pal(x)·pal(x)), str_pal_dup(pal(x·x)).
- 설정: 평생 학습. 기존 9과제와 새 9과제를 한 교과과정에 넣고, 순서 시드 3으로 섞고, 고정점 순회를 한다.
  - 학습 있음: `--admit 1 --order 3 --top 7`
  - 대조: `--admit 0 --order 3 --top 7`
- 판정 구간은 위 표의 두 구간이고, 예 단위 정확 일치다.
- **질문:** 동결 엔진이 처음 보는 과제 중, 앞의 발견을 필요로 하는 과제를 학습 있음 조건에서만 푸는가?
- **통과 기준 (미리 정함):**
  1. 새 과제 중 앞 단계 발견이 필요한 과제(dec_mul4, dec_sqplus, dec_cube, bin_mul4, bin_poly, pal4, str_dup_pal, str_pal_dup = 8개)에서, 학습 있음이 ≥6개를 풀고 판정 두 구간 모두 ≥0.99다.
  2. 대조는 그 8개 중 ≤1개를 푼다.
- **사전 예상 [추정]:** dec_cube는 실패할 것이다. 입력이 한 구획인데, 활성화 규칙이 인자 수가 과제 구획 수보다 큰 모듈(dec_mul, 인자 2)을 끄기 때문이다. 동결 엔진의 알려진 한계이고, 고치지 않는다.
