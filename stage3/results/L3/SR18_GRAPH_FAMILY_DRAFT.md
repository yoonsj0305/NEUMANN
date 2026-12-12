# 새 독립 문제군 설계 초안 — 그래프·관계 기준 포인터 (SR18 준비, 승인 전 구현 금지)

- 근거: DECISIONS.md 2026-12-12 22:46(방향 승인, 세부 계약 미승인), 설계서 12.1-3, 1557행("새 과제에는 동결본을 고치지 않고 먼저 돌린 결과를 첫 결과로 보고").
- 이 문서는 설계 채팅이 결정할 항목을 정리한 초안이다. Claude Code는 승인된 내용만 구현한다.

## 1. 목적
- 한 문제를 푸는 과정에서 다음 여섯 가지가 함께 작동하는지 본다.
  - 제한된 관측
  - 구조 발견
  - 개념 발명
  - 지식 재사용
  - 자기검증
  - 계산 선택
- 기존 196시도(nat·list·rel 49가족)에서 정책을 고쳐 온 과적합을 끊는다. 새 문제군은 개발에 쓴 적이 없어야 한다.

## 2. 과제의 형태 (후보)
- **입력:** 유향 그래프 G(노드 n ≤ N, 간선 집합)와, 필요하면 포인터 노드 p.
- **출력:** 관계(간선 집합), 노드 집합, 또는 노드 하나.
- **잠재 구조 생성기 후보 (평가자가 작성·봉인):**
  - 함수 그래프(각 노드의 후속자 하나)에서 포인터 추적: k번 따라가기, 순환 진입점, 꼬리 길이.
  - 도달성 변형: k단계 이내, 정확히 k단계, 공통 조상·후손, 강연결 성분 내부 간선.
  - 거리 성질: 거리 mod m, 최단 경로의 다음 노드.
  - 구조 판정의 관계화: 이분 그래프의 같은 쪽 관계, 위상 순서의 층.
- **경쟁 법칙이 자연히 생기는 조건:**
  - 작은 그래프에서 여러 설명이 같은 값을 내도록 고른다(예: 길이 ≤ 3에서 "k단계 이내"와 "전이 폐포"가 같음).
  - 관측이 늘어야 갈린다.

## 3. 관측 체계 (제한된 관측이 기본)
- 처음 관측은 작다(예: 8–16개, 작은 n).
- 추가 관측은 노이만이 질의로만 얻는다. 질의 가격 λ와 질의 상한 Q_max는 문제의 요구사항으로 주어진다.
- 요구사항은 문제마다 함께 준다(SR17 판정): 허용 오답률 ε, 최소 해결률 ρ, 자원 한도(CPU·메모리).
  - 노이만은 그 안에서 정책을 고른다. 보장할 수 없으면 UNKNOWN이다.
- 기존 문제에서 관측을 줄인 실험(SR16 C·SR18 F)과는 분리해서 보고한다.

## 4. 기능 간 상호작용을 강제하는 장치
- **세대(커리큘럼):** 1세대 과제에서 얻은 개념(예: k단계 이웃)이 2·3세대 과제를 싸게 만들 수 있게 배치한다(성장 측정).
- **잘못된 사전 지식:** 평가자가 일반 변형으로 일부 라이브러리 항목을 오염시킨다. 노이만에는 알리지 않는다(SR15 방식).
- **표현 간 전이:** 같은 잠재 구조를 다른 표현으로 낸다. 예: 함수 그래프 ↔ 순열 리스트(list 영역), 노드 번호 ↔ 자연수(nat 영역). 전이 여부를 잰다.
- **개념 발명:** 기질 연산만으로 짧게 표현되지 않고, 발명한 개념(최소 모델 등)을 거쳐야 짧아지는 과제를 포함한다.

## 5. 독립성과 봉인
- 과제 생성기, 가족 목록, 정답 함수는 평가자(Codex)가 작성하고 봉인한다. Claude는 개발용 소수 가족만 본다.
- 개발용과 봉인용은 생성기 수준에서 분리한다(같은 생성기의 다른 시드가 아니다).
- 평가자 검증은 독립 구현으로 한다. 엔진 결과를 그대로 신뢰하지 않고, 검증 범위를 축소하지 않는다(SR17 판정).

## 6. 첫 결과 규칙
- 새 문제군의 첫 결과는 **동결한 엔진(이 시점의 개발본을 해시로 동결)을 고치지 않고** 돌린 결과다. 확장은 그다음이고 별도 이름으로 남긴다.

## 7. 측정
- 오답·인증·UNKNOWN
- 질의 수, CPU, J(λ) = CPU + λ·질의
- 요구사항(ε·ρ) 충족 여부
- 세대별 비용(성장: 강한 형태 = 같은 정답률에서 비용 감소)
- 전이(표현을 바꾼 과제에서 재사용 여부)
- 잘못된 사전 지식의 채택·반박 수

## 8. 설계 채팅이 정할 항목
1. **입력 표현:** 지금 rel 영역의 (n, 비트마스크) 관계로 둘까, 노드 목록·포인터를 가진 새 영역으로 둘까?
2. **기질 연산:** 포인터 연산(후속자 따라가기, 노드 선택)을 기질에 추가할까? 추가하면 "사람이 주는 지식" 증가로 볼지도 정해야 한다.
3. **출력 형태:** 관계 / 노드 집합 / 노드 하나 중 무엇을 허용할까?
4. **관측 체계:** 처음 관측 수, 질의 가격 λ, 질의 상한, ε·ρ 값.
5. **봉인 주체와 절차:** Codex 단독인가, 생성기 수준 분리를 어떻게 확인하는가?
6. **세대 구성과 오염 비율.**
7. **동결 시점:** SR18 결과 뒤의 개발본을 동결해 첫 결과에 쓸까?
EOF
cd .. && git add stage3/DECISIONS.md stage3/results/L3/L3_SR18_CONTRACT.md stage3/results/L3/SR18_GRAPH_FAMILY_DRAFT.md && git commit -q -m "stage3 SR18: contract (minimal verification policies N/E, no fixed V), SR17 verdict, graph family design draft (not approved for implementation)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01VSWBvhcKUe7rjTM3H8UbaM" && git push -q origin HEAD 2>&1 | grep -v "moved\|new location\|github.com"; git rev-parse --short=8 HEAD; cd stage3; sed -i 's/"l3s16_axiom", "l3s17_axiom", "l3w_worker"\]/"l3s16_axiom", "l3s17_axiom", "l3s18_axiom", "l3w_worker"]/' l3w_build.py; python3 l3w_build.py /home/claude/neumann/deploy/neumann_worker_sr18 2>&1 | tail -1; cd .. && git add stage3/l3s18_axiom.py stage3/l3w_worker.py stage3/l3w_build.py && git commit -q -m "stage3 SR18: end-point policies (l3s18_axiom), worker suffixes N/E

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01VSWBvhcKUe7rjTM3H8UbaM" && git push -q origin HEAD 2>&1 | grep -v "moved\|new location\|github.com"; git rev-parse --short=8 HEAD