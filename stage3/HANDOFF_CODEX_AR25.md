# Codex 독립 평가 요청 — AR25 (코드 수정 금지, 숫자만 보고)
1. `python3 l3ar25_rescore.py results/L3/ar24/runs_b C24B` → C24B 오답 3이 채점 결함(빈 값 템플릿 무시)인지 독립 확인.
2. results/L3/ar25/diag(D25K·D25H)와 probe C22/C24 비교로 g2a·g3a 원인이 지식 형태(g1a FACT 저장)인지 확인.
3. `python3 l3ar25_eval.py` 재현. C25 = C22와 판정이 같은지(과제 단위), C25S 새 WRONG 17의 원인이 큰 크기 검증 부재인지 표본 5개로 확인.
4. l3ar25_domain.py의 "정당화된 정의역 = 적합 크기" 정의가 판정 원칙의 합리적 구현인지 의견.
