# C43QL 동결 (AR43 판정 2026-12-17 21:20: 개발용 성공 후보로 동결; 공식 기준선은 C29R 유지)
- 팔 "C43QL" = C29R + bidir(down 3) + bidir_gate_fix + maintain + ripple_keep_undetermined + ripple_keep_supported
  (= C40c) + know42(적용 근거: 식별 + 대상 특정) + keep_structures + coexist(경쟁 가설 공존) + target_query(최대 2/세션,
  예상 정보량 > 0인 경합만) + lc_fair(수정 지식 후보는 LC 관문 판단에서 제외).
- 배포 /home/claude/neumann/deploy/neumann_worker_ar43a, sha256 e5ccb3bcbb70a0b17dc16990c5e9c8fce7b1a17ca0564ba7ccb63d2864c76ff1.
- 코드 커밋 4d5b13df(계약+코드), 결과 dd4145e0 · 결과 results/L3/ar43/runs/*_C43QL.json, summary_b.json.
- 개발에 쓴 집합(회귀용): old 17, S4, S5, S6B. 독립 일반화는 그 밖의 새 집합으로만 판단한다.
- 이후 이 배포와 이 팔의 옵션은 수정하지 않는다. 대조 팔(C43NL, C44S)은 하네스 옵션만 달리하거나 새 배포에서 돈다.
