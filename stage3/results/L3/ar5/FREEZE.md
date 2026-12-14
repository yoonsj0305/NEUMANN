# AR5 통합 후보 I5 동결 기록 (독립 검증 대상 후보)
- 배포: deploy/neumann_worker_ar5b, DEPLOYMENT sha256 f182044fde9629491b7b10939c0544071090332cb50024d2cb8e3d078df205c9
- 모드: 한 과제 세션은 `LQYFU`, dev196식 다과제 세션은 `LQYU`.
- 요청 옵션(필수): 요청의 public.ar3 = results/L3/ar5/I5_OPTS.json 내용
  {"reuse": true, "streams": true, "reserve": 4, "ss": true, "pool": 8, "lazy_k": true, "ss_revise": true,
   "goal": true, "probe": 4, "semantic": true, "low_first": true}
  옵션 없이 보내면 AR2 경로로 돈다(동결본 비교용 동작). 평가자는 반드시 옵션을 함께 보낸다.
- 프로토콜: EVAL1_PROTOCOL.md와 같은 줄 JSON(law-session, observe, result). 과제 CPU 24 s(public.task_cpu), 질의 상한(public.query_cap).
  - 외부 CPU·메모리 한도는 평가자가 건다(§10).
- 레코드의 evidence: state(VERIFIED(P) / HYPOTHESIS / UNKNOWN / UNSOLVED), equivalence(OBS-EQ(P) 또는 PROVEN-EQ(제한 영역)), tested, probes, non_evidence, 수정 정보(revision).
- 결과 행: results/L3/ar5/runs/*_SS6.json(공개·E1·E2·R1·R2), dev196/dev196_I5_*.json, runs_paired/, summary.json.
