# Codex 독립 검증 의뢰 — AR21 (AR21 판정 2026-12-16 12:45)

기준선 C21(`deploy/neumann_worker_ar21a`, sha256 3c4fdac4…, 옵션 C16 + struct=fallback, `results/L3/ar22/FREEZE_C21.md`)과 C16·C10·AR11 동결을 보존한 채 아래를 독립 검증해 주세요.
- 자료: 브랜치 `design/discovery-chain`, AR21 결과 커밋 7b52639d, 계약 `results/L3/L3_AR21_CONTRACT.md`. 원자료 `results/L3/ar21/runs/*.json`.

| # | 항목 | 우리 수치 | 재현 |
|---|---|---|---|
| 1 | C16 보존 | 12 세트 292과제 판정 변화 0(C21FB 대 C16, 같은 배포) | `AR3_DEV=…ar21a python3 l3ar_harness.py <set> C21FB <out>` |
| 2 | 독립 문제군 능력 확장 | X21 46과제 22 → 38, 오답 0 | `python3 l3ar_harness.py X21 C21FB <out>`. **새 시드의 독립 생성기로 다시** 만들어 주세요. X21·X22(시드 AR21-X·AR22-X)는 개발자 생성입니다 |
| 3 | 구조 지식 재사용 | 세대 간 자동동형 6 → 1회, 5.9배 | `results/L3/ar21/sharing.json` |
| 4 | 범위 불일치 실패 | C21FIRST 구성 오답 17 중 15 범위 불일치(크기 ≤3 범위 안 오답 0) | `results/L3/ar21/first_wrong_analysis.json` |
| 5 | 비등변 rel(FREE-HOM) | 질의 한도 16에서 불가(독립값 ≥17) | 정보량 논증의 확인 |

- 특히 확인을 부탁할 점:
  - (a) X21과 다른 분포(예: 원소 4개 초과 기호, 길이 분포 변경, 다른 rel 크기)에서 표현 선택과 구성이 유지되는지.
  - (b) 집합 표현이 크기 ≤3 열거 우주에 의존하는 한계(AR22 P0-C에서 증가율 측정).
  - (c) 같은 표현(스키마 + 분해 + 기저점)을 쓰는 표준 제약 합성기(SyGuS/ILP)와의 비교.
