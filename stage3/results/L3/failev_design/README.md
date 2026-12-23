# FAILEV: 설계 채팅의 실행 기록 (재현 자료, 공식 판정 아님)
- [COMPARE.md](COMPARE.md) 공식 실행과의 대조. 원자료와 프로그램은 `compare/`.
- [RESULT.md](RESULT.md) 결과, [CONTRACT.md](CONTRACT.md) 동결한 계약(당시 경로 `results/L3/FAILEV_CONTRACT.md`), `SHA256SUMS` 실행 전 해시(당시 경로 기준, 내용은 그대로).
- `verdict.json` 동결된 채점기의 출력, `after/` 판정 뒤의 확인(공식 출력 아님), `recount.txt` 재집계, `FORMED_SHA256` 평가 전 개념집의 해시.
- `raw.tar.xz` 모든 원자료, `data/` 문제와 정답, `code/` 프로그램, `design/` 초안 v0.1과 진단.
- 다시 돌리려면 `tools_used/`의 두 파일을 `stage3/`에 놓는다. 실행 담당의 프로그램이 동결본 대신 이 파일을 부르지 않도록 여기에 따로 두었다.
