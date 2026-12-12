# L3-SR2 결과 — 반증이 이끄는 발견과 문제군 사이의 원리 전이 (2026-12-10)

- 계약: `L3_SR2_CONTRACT.md` (aea11dcb). 변경 1회(0단계 + 캐시 상한, 기록됨).
- 구현: efab5dff, 변경 1: 74fd0a37.
- 범위: dev 6가족(rel 폐포 계열), 시드 dev1. 교육과정 순서는 고정 섞기 결과다: redundant_edges_removed → transitive_closure → equivalence_closure → strong_component_equivalence → mutual_reachability → common_descendant.
- 평가자(독립): 커널 rel n = 1..4 (66,066), 감사(관측 밖 입력 536–540), 반증 탐색 2,000개(n = 5..12, 정책과 다른 시드).

## 질문에 대한 답 (dev 신호; L3 판정은 독립 평가 뒤)
- **Q3-dev: 예.**
  - AF만 있고 기억이 없는 군(F)이 transitive_closure에서 FIX 결합자 `LOOP{DUP P0 SWAP OVER EQ}`(P0 = union(x, compose(x, x)))를 스스로 얻었다. 사람이 고정점 반복을 주지 않았다.
  - 참조 FIX와 SAMPLED 동치이고 FINITE_EXHAUSTIVE(U = 3) 동치다.
  - 커널·감사·반증 모두 VERIFIED다.
  - 강한 표준 S(사람 스키마)는 6가족 모두 UNSOLVED다.
- **Q6-dev: 예.** 서로 다른 생성 법칙의 4가족에서 획득 결합자를 재사용해 풀었다.
  - 교육과정 2–6번째에서 L 5 VERIFIED / 0 WRONG, F 1 / 0, R 1 / 1. L > max(F, R)이고 WRONG ≤.
- **성장-dev: 예 (단서 있음).**
  - L에서 새 결합자가 기억에 들어간 단계 4번의 획득 CPU: 12.8 / 85.5 / 9.3 / 17.4초.
  - 같은 가족의 F는 획득하지 못했다(UNKNOWN; CPU 294–657초에서 메모리·시간 상한). 따라서 비율은 ≤ 0.03–0.29다. 기준(≤ 0.5가 2번 이상)을 넘는다.
  - **단서:** 새 결합자는 FIX를 포함한 합성이다. 새 기본 원리가 아니라 이미 얻은 원리 위에 쌓인 합성 지식이다.
- **효율:** S는 같은 과제를 풀지 못했다. 그래서 "같은 능력에서의 비용 비교"는 불가능하다. 10배 목표는 판정하지 않는다.

## 결과 표
| 가족 (교육과정 순서) | L (AF + 기억) | F (AF, 망각) | R (AF, 무작위 기억) | N (AF 없음, 기억) | S (사람 스키마) |
|---|---|---|---|---|---|
| 1 redundant_edges_removed | UNKNOWN (메모리, 555s) | UNKNOWN (559s) | UNKNOWN (500s) | UNKNOWN (508s) | UNSOLVED (0.2s) |
| 2 transitive_closure | **VERIFIED** 48.4s · FIX 획득 | VERIFIED 48.6s | VERIFIED 47.5s | VERIFIED 45.6s | UNSOLVED |
| 3 equivalence_closure | **VERIFIED** 12.8s · 기억 0(FIX) 사용 | UNKNOWN (486s) | UNKNOWN (891s) | WRONG 139s (반증 탐색 반박) | UNSOLVED |
| 4 strong_component_equivalence | **VERIFIED** 85.5s · 기억 1 사용 | UNKNOWN (295s) | UNKNOWN (893s) | UNKNOWN (351s) | UNSOLVED |
| 5 mutual_reachability | **VERIFIED** 9.3s · 기억 0 사용 | UNKNOWN (657s) | WRONG 175s (무작위 기억 토큰) | UNKNOWN (686s) | UNSOLVED |
| 6 common_descendant | **VERIFIED** 17.4s · 기억 1 사용, AF 반례 1개로 근사 기각 | UNKNOWN (437s) | UNKNOWN (894s) | WRONG 53s (커널 REFUTED, 감사 9/536) | UNSOLVED |
| 합계 VERIFIED / WRONG | **5 / 0** | 1 / 0 | 1 / 1 | 1 / 2 | 0 / 0 |
| 생애주기 CPU초 (실패·상한 포함) | **729** | 2,482 | 3,401 | 1,782 | 1.9 |

- L이 얻은 해(정책 수용 → 평가자 VERIFIED):
  - transitive_closure: `LOOP{DUP P0 SWAP OVER EQ}`, P0 = union(x, compose(x, x)).
  - equivalence_closure: `P0 FIX[P1]`, P0 = union(x, ident x), P1 = compose(x, conv x).
  - strong_component_equivalence: `P0 FIX[P1] P2`. 기억 1이 equivalence_closure에서 얻은 결합자다(2단 지식 사슬).
  - mutual_reachability: `FIX[P0] P1`, P1 = inter(x, conv x).
  - common_descendant: `P0 FIX[P1] P2`, P0 = conv x, P2 = compose(conv x, x).
- 지식 사슬: TC에서 FIX를 얻었고, EC가 FIX를 썼고, SCE와 CD는 EC가 만든 결합자를 다시 썼다.
- M1: FIX는 SAMPLED 동치이면서 FINITE_EXHAUSTIVE(U = 3) 동치다. PROVED는 주장하지 않는다.

## 인과 해석과 한계
1. **AF의 역할 (N과 비교):**
   - 반증이 없는 N은 equivalence_closure와 common_descendant에서 작은 관계에만 맞는 근사를 받아들였다(WRONG 2).
   - 같은 단계에서 L은 AF로 근사를 기각하고 계속 탐색해 정답에 닿았다.
   - 다만 N과 L은 기억 토큰 사용도 다르다. 그래서 AF의 단독 효과는 "WRONG 2 → 0" 쪽만 깨끗하게 보인다.
2. **기억의 역할 (F와 R 비교):**
   - AF만으로는 TC 외의 가족이 0단계 비용 상한(14) 안에 들어오지 않아 1단계로 넘어갔고, 거기서 메모리·시간 상한에 닿았다.
   - 획득한 FIX가 토큰 하나로 들어오자 같은 가족이 9–86초에 풀렸다.
   - 무작위 기억(R)은 도움이 되지 않았다. 해 1개, 오답 1개였고, 토큰이 분기 수만 늘려 시간 상한에 닿았다.
3. **AF와 평가자의 범위 차이:** R의 mutual_reachability 오답은 AF(n ≤ 9)가 놓치고 평가자 반증(n ≤ 12)이 잡았다. 정책의 반증 범위가 곧 정책의 신뢰 범위다.
4. **이 결과가 말하지 않는 것:**
   - 영역 간 전이(rel → nat·list)는 시험하지 않았다.
   - 독립 평가 문제군(Codex 봉인 예정, 그리고 rel eval의 reflexive_transitive_closure·unreachable 등)은 돌리지 않았다.
   - 6가족이 모두 같은 하위 원리(폐포)를 공유하므로 "공통 원리의 발견과 재사용"의 가장 쉬운 형태다.
   - 첫 가족(redundant_edges_removed)은 모든 군에서 UNKNOWN이다. 교육과정 순서상 기억이 비어 있었다.
   - 프런티어 비교와 10배 효율 판정은 S가 풀지 못해 같은 능력 기준의 비교 상대가 없다.
