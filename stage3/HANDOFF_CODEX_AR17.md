# Codex 독립 검증 의뢰 — AR17 (AR17 판정 2026-12-16 10:54)

C16·C10·AR11 동결을 보존한 채 아래를 독립 재현·비교해 주세요.
- 자료: 브랜치 `design/discovery-chain`, AR17 결과 커밋 0589d8f0, 계약 `results/L3/L3_AR17_CONTRACT.md`, 코드 `l3ar17.py`(P0 = `python3 l3ar17.py P0`).
- 새 독립 시험에는 새 시드를 쓰세요(AR17-*는 재현 대조용).

| # | 항목 | 우리 수치 / 상태 | 재현 경로 |
|---|---|---|---|
| 1 | 14/16과 규칙 제거 대조 | DERIV COMP 14/16, NODERIV 0/16, ABLATE G3 0/8, REDERIV 6/8 | `results/L3/ar17/P0_rows.jsonl`(run2) |
| 2 | 미공개 문제군에서 다단계 유도 | 미수행. AR18에서 같은 원리의 약점이 나왔다: 소수 관측에서 저장 규칙의 단일 일관 후보를 받아들이면 구성 오답이 생긴다(UNI 3, LEGACY 2). 이 점을 꼭 포함해 주세요 | `results/L3/ar18/P0_rows.jsonl` |
| 3 | 같은 표현력·탐색 예산의 표준 합성기 비교 | 내부 대조 COMBENUM(모든 U∘b 열거)만 있다. 후보 3.8–6.8배, 사슬 불가 | 제안: 같은 결합자 문법을 SyGuS/enumerative synthesizer(예: CVC5 SyGuS) 또는 버전 공간 대수에 같은 관측 예산으로 |
| 4 | 구성 규칙 학습 선행 연구와 독창성 비교 | 미수행 | 후보 영역: inductive logic programming의 predicate invention, library learning(DreamCoder, Stitch, LILO), 프로그램 대수의 fusion/promotion 법칙(Bird–Meertens, foldr fusion: h∘foldr f e = foldr g (h e) 조건). 우리 흡수 전제 P(L,c)는 fusion 조건의 특수형일 가능성이 높으니 이를 확인해 주세요 |
| 5 | 최초 규칙 획득부터 후속 해결까지 총비용 | 행마다 cpu·c_src·queries 기록 | P0_rows.jsonl 합계(원천 획득은 첫 HOM 과제의 c_src) |

- 알려진 한계:
  - 사람이 준 것: 스키마 언어, 대입 메타규칙, 과제 생성기.
  - 영역: list 중심이다. AR18 P1에서 nat은 기계적으로 전이되지만 능력 이득이 없고, rel은 유한 기저 분해가 없어 적용 불가였다.
