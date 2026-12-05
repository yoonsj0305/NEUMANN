# 실패 뒤의 실행 구조 합성 (STRUCT) — 사전 등록 (2026-12-05, 실행 전에 커밋)

## 배경
- **REPAIR (예, 59a2416):** Delétang 7/15.
- **남은 8개의 원인 (엔진 기록 + 분석):** 유한 상태로는 풀 수 없다. 필요한 것은 다음과 같다.
  - 위치로 읽기: odds_first.
  - 찾기 + 상대 위치: missing_duplicate.
  - 세기·순위: bucket_sort.
  - 스택: stack_manipulation, 괄호, 방정식.
  - 산술: compute_sqrt, modular_arithmetic.
- **검토의 요구:**
  - 스택·포인터를 정답으로 주지 말고, 범용 요소(읽기·비교·세기·분기)로 합성하게 한다.
  - Delétang은 개발에 썼으므로 따로 미공개 외부 집합으로 검증한다.
  - REPAIR 규칙을 처음부터 켠 대조군을 둔다.

## 엔진 STRUCT (이 커밋에서 동결) = REP + 실패 뒤 구조 합성
- 모든 방법과 유도기가 실패한 과제에서 실행한다.
  - 먼저 앞서 찾은 구조를 다시 쓴다(기억).
  - 그다음 입력 전체(쓰인 그대로)에 대해 출력 위치 i의 프로그램을 범용 요소에서 크기 순으로 합성한다. 관찰 동치를 쓰고, 15초 하드 한도를 둔다.
- **요소** (`struct_synth.py`):
  - **정수:** I, N, 0·1·2, FIRST(a), CNT(P), +, −, //2, ×2.
  - **술어 P(k, p):** tok[k] = tok[p], tok[k] < tok[p], tok[k] = a, k < p, k > p, 그리고 and·or.
  - **출력:** READ(e), READ(INV(P, e)), CONST, IF(e1 < e2, A, B).
  - **출력 길이 법칙:** (a·n + b) // c.
  - **READ의 색인은 파이썬 규칙이다(−1 = 마지막).** dev에서 missing_duplicate의 길이 1 예(입력 [1] → 1)를 맞추려고 정했다. 그 과제를 보고 정한 것이다.
- **넣지 않은 것:** 수를 기호로 쓰는 출력, 스택, 과제·영역 이름. 개발 과제가 요구하지 않은 요소도 넣지 않았다.
  - 미공개 집합(아래)을 이 커밋 전에 정했으므로, 그 집합을 보고 요소를 더하지 않았다는 것을 밝혀 둔다.
  - 예: 히스토그램은 수 출력이 필요한데 넣지 않았다.
- **받아들이는 조건:** 학습 데이터 200행 검사, 그리고 자기 검사(스스로 만든 긴 입력에서 실행 가능 + 길이 법칙)를 통과해야 한다.
- **dev (Delétang만, 경험 없음):** 7/15.
  - 구조 합성으로 odds_first, bucket_sort, missing_duplicate를 풀었다. 분포 밖 1.000(오프라인 확인).
  - 찾은 프로그램:
    - odds_first: IF(I < N//2, x[I − CNT(k > I)], x[2(I − N//2)]). 첫 가지는 음수 색인으로 2I+1을 읽는다.
    - bucket_sort: x[첫 j : #{k : tok[k] < tok[j] 또는 (tok[k] = tok[j] 그리고 k < j)} = I]. 순위다.
    - missing_duplicate: FIRST(<missing>)와 N//2로 반대편을 읽는다.

## 미공개 외부 집합 `rasp` (이 커밋에서 생성기를 고정, 한 번도 실행하지 않음)
- 출처는 둘이다.
  - Weiss et al. 2021 (RASP): reverse, hist, double_hist, sort, most_freq, Dyck-1, Dyck-2.
  - Zhou et al. 2023 (RASP-L): mode, copy.
- Delétang과 겹치는 것(parity, addition)은 뺐다.
- 우리가 정한 세부는 `indep.make_rasp` 설명에 있다.
- 학습 1–10, 판정 11–20 / 21–30 / 31–40이다.

## 조건 (흐름 ind → rep → fsm → del → fin → rasp; 씨앗 = 이 커밋 해시 + ":x", ":y")
| 이름 | 설정 | 씨앗 |
|---|---|---|
| STRUCT | `--inv 1 --repair 1 --struct 1` | x, y |
| NOSTRUCT | `--inv 1 --repair 1 --struct 0` (= REPAIR 엔진) | x, y |
| STRUCT-nomem | `--struct 2` (구조 기억 끔) | x |
| REPAIR-from-start | `--repair 2 --struct 1` (규칙이 관찰 없이 처음부터 허용) | x |

## 통과 기준
1. **외부 (Delétang):** 두 씨앗 각각에서 REPAIR가 못 푼 8개 중 STRUCT가 ≥ 3개를 분포 밖 모든 구간 ≥ 0.99로 푼다.
2. **미공개 외부 (rasp 9):** 두 씨앗 각각에서 STRUCT는 풀고 NOSTRUCT는 못 푸는 과제가 ≥ 2개다.
3. **인과:** NOSTRUCT는 기준 1의 과제를 하나도 풀지 못한다.
4. **오채택 0:** 판정을 마친 모든 실행에서다. 판정이 끝나지 않은 실행은 따로 적는다.
- 1–4가 모두 참이면 "예"다.

## 보고만
- 찾은 구조 프로그램 전체, 그리고 쓰인 요소로 분류한 결과.
  - 위치 산술 읽기 = 포인터.
  - CNT = 세기.
  - INV = 순위.
  - FIRST = 찾기.
- 구조 기억의 재사용 수(nomem과 비교).
- REPAIR-from-start와 경험 조건 규칙의 해결 수·비용 비교.
- 단계별 과제 CPU, 전체 프로세스 CPU, 최대 메모리. 실패 비용(미해결 과제의 CPU).
- **100배 질문:** 보고만 한다.

## 동결 2 (실행 전 수정, 2026-12-05)
- **첫 실행 ST_struct_x가 죽었다.** 미공개 집합의 첫 과제(rasp_w_double_hist)에서 구조 합성이 메모리를 2.3 GB까지 썼다. 기계 전체가 7 GB를 넘어 프로세스가 종료됐다(OOM, 추적 없음).
  - 로그는 `LOG_ST_struct_x_crash_oom`에 보존했다.
  - 그때까지의 단계 결과는 부분 기록 `*_crash_oom.json`에 있다.
- **수정:** 정수 특징을 크기 순으로 최대 6,000개만 두고 int32로 저장한다. 부분 후보의 출력 배열은 저장하지 않는다.
  - 같은 과제에서 420 MB로 줄었다.
  - dev 세 과제의 해와 시간은 그대로다(odds_first 1.5초, bucket_sort 8.3초, missing_duplicate 1.0초).
- **영향:** NOSTRUCT 실행(구조 합성 없음)은 이 수정의 영향을 받지 않는다. 다만 한 커밋으로 맞추려고 처음부터 다시 돌린다.
- 기준은 바꾸지 않았다.
