# C16 동결 기준선 (AR15 판정 ③, 2026-12-16)
- 배포: `deploy/neumann_worker_ar16a`, deployment_sha256 `61fda4ef67511bd73d027ee97ae9aa5f5f3fe19ceef21438127a0c65241cea30`.
- 옵션: C10 옵션 + `ripple_recursive` + `domain_guard` + `epistemic_labels`(표시만). 하네스 팔 이름 `C16`.
- AR15 P0-B 코드(`c2_witness`)는 포함하지 않는다(판정 ④로 삭제). 열거기는 AR14(e663edd9)와 같다.
- 회귀: 12 세트 292과제에서 F15(ar15a)와 판정 변화 0, 실행식 차이 0. 인증 235, 오답 32(`results/L3/ar16/C16/summary.json`).
  - CPU는 짝 실행이 아니라서 비교하지 않는다.
- C10(ar10a)·AR11 동결은 그대로 둔다. 이 배포는 수정하지 않는다. 바꿀 때는 새 이름으로 만든다.
