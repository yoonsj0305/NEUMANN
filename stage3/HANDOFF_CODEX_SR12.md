# Codex 인계 — SR12 D′ 동결본의 독립·다세대 평가 (2026-12-12)

근거는 DECISIONS.md 2026-12-12 13:25다. 이 문서는 실행 방법과 측정 항목이다. 판정 규칙과 문제군은 Codex가 사전등록한다.

## 동결본
| 이름 | 경로 | SHA-256 (DEPLOYMENT.json) | 모드 |
|---|---|---|---|
| SR12 D′ (평가 대상) | `deploy/neumann_worker_sr12/` | `0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa` | `D` |
| SR9 (기준) | `deploy/neumann_worker/` | `8d3fbbd60b6bb15c8405c5b2c34a2a4c91f49d9097d281bf69f4798bc74b913e` | `WG` |

- **같은 배포본의 내부 대조 모드:**
  - `U0`: 망각, 지식 없음.
  - `U1`: 무조건 기억, 모든 지식이 가설 공간에 들어감.
  - `D`: 선택적 기억.
  - 셋은 같은 코드이고 모드 인자만 다르다.
- 결과를 보고 워커를 고치지 않는다. 고치면 새 후보로 새 해시를 만든다.

## 실행 (줄 단위 JSON, `python3 -B l3w_worker.py D`, 작업 디렉터리 = 배포본)
- **요청:**
  ```
  {"kind":"law-session","public":{"domain":"nat|list|rel","tasks":[{"id":"<불투명>","fit":[[x,y],...]}],"library":[{"id":..,"spec":..}]}}
  ```
  - 값 인코딩: nat = 정수, list = 정수 배열, rel = `[정점 수, 비트마스크]`.
- **워커 → 호스트:** `["observe", id, x]`. 호스트는 y(또는 null)를 한 줄로 답한다.
- **마지막 응답:** `["result", {...}]`
  - `records[id]`: spec, L_T, L_D, stage, status, cpu, queries, cegis.select_cpu, cegis.classes.
  - `library`: 이번 세션이 획득한 법칙.
  - `denied_access`, `cpu`.
- **다세대:** 세대 k 세션의 `library`를 세대 k+1 요청의 `library`에 이어 붙인다. 코드와 모드는 바꾸지 않는다.
- **상태 표시:**
  - `status = "UNKNOWN(knowledge deferred)"`: 불확실 지식을 예산 0 때문에 탐색하지 않은 미해결.
  - 연산자 언어 소진(UNSOLVED)과도, 불가능 증명과도 구분해서 집계해야 한다.
- **Codex 형식 호환:** `relation-c2` 요청도 그대로 받는다.
- **자원:** 워커가 RLIMIT_AS 2 GiB를 스스로 건다. 호스트 쪽 OS 격리는 Codex가 맡는다.

## 측정할 비용 (생애주기)
| 항목 | 출처 |
|---|---|
| 최초 획득(학습) | `records[id].cpu`(선택 비용 포함) |
| 지식 선택 | `records[id].cegis.select_cpu` |
| 실행 | 호스트가 채택 법칙을 평가 정의역에서 실행한 CPU |
| 독립 검증 | 호스트 검증기 CPU |
| 저장 | `library` 크기(항목 수, JSON 바이트) |
| 메모리 | 자식 프로세스 최대 RSS(호스트가 실측) |

## 알려진 한계 (평가에서 확인할 것)
- 경계는 Python 수준이다(감사 훅). OS 격리는 호스트 몫이다.
- 중복 제거는 "관측 전체에서 값이 같음"에 근거한다. 일반 동등성의 증명이 아니다.
- 크기 1 선별은 관련 개념을 놓칠 수 있다(개발 자료 mod_three dev4).
  - 예산 0 정책은 필요한 재사용(깊은 결합)에서 해결 능력을 제한할 수 있다. 이 정책은 검증 대상이다.
- 개발 자료 수치(184/196 인증, 학습 CPU 647.7 대 망각 697.5초)는 개발 자료 결과다. 일반성 근거가 아니다.
