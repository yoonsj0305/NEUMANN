# C26F 동결 (AR26 판정 2026-12-16 18:05: 통합 기준선 승인)
- 엔진: l3ar_harness 팔 "C26F" = C16 + struct="unified"(rel: FACT 구성 먼저, 실패 시 C22 순서: 탐색 → l3struct 부분), unit_base(빈 값 관측), gate(단일 채택점), knowledge_forms="construct".
- 배포: ar26a, sha256 f044a0910052dcf3afef9d6dbcf00ef43ae37404638dc86acfa0486be17d1a4d; 코드 커밋 50c29629; 결과 results/L3/ar26/runs.
- 지식 자격: C26F = CONCEPT_FORMS(L1, L2, L3, L4x, L4r, C1, C2, LC) + FACT + STRUCT. C26A = 예측기가 만들어지는 모든 채택 법칙(추가로 K2, K4, R 등; STRUCTURE·STANDARD 제외). **K2·K4·R은 C26F에서 지식이 아니다.**
- 효율: 세 문제군 합산 CPU C22 346.2 s, C26F 351.7 s(+1.6%, 측정 변동 안), C26A 473.2 s. 총효율 우위는 주장하지 않는다.
- 이 팔과 그 결과는 수정하지 않는다.
