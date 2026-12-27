# SR6 무결성 감사 (2026-12-11, 봉인 평가 전)
기계적 검사다. 재실행 명령은 `python3 l3s6_audit.py static`와 `python3 l3s6_audit.py dynamic {nat,list,rel}`이다. SR6 기록의 G8 결과(자동 검사에 걸림)는 바꾸지 않는다.

## 정적 검사 (`static.json`)
- 엔진이 불러오는 저장소 모듈은 11개다: l3_learn, l3_m0, l3_search, l3s4_axiom, l3s5_axiom, l3s6_axiom, loop2, loop3, loop3_dev, loop3_suite, splits.
- 가족 이름 등장 64곳의 내역:
  - loop3_suite 54곳: 과제 정의, 데이터 원천.
  - splits 3곳: 자격 박탈 목록.
  - l3s4_axiom 6곳: 모듈 수준 `FAMS`, SR4 `__main__` 드라이버만 읽는다.
  - loop3.set_dom 1곳: 주석.

## 동적 검사 (`dynamic_{nat,list,rel}.json`, E2를 dev 104시도에 다시 실행)
| 영역 | 법칙 동일 | FAMS 접근 | 조회한 가족 | dev 밖 조회 | 실행 중 연 파일 |
|---|---|---|---|---|---|
| nat | 32/32 | 없음 (접근 시 예외인 객체로 바꿈) | 8 | 0 | 출력 파일 1개 |
| list | 32/32 | 없음 | 8 | 0 | 출력 파일 1개 |
| rel | 40/40 | 없음 | 10 | 0 | 출력 파일 1개 |

- l3s4_axiom에서 호출된 함수: axiomatize, dedup, determines, discover, ev, full, greatest_model, least_model, minimize, model_fn, polarity, sub, terms. `__main__` 블록은 실행되지 않았다.
- 법칙이 동일하다는 것은 두 가지를 함께 확인한다:
  - run()을 run_pairs()로 감싼 변경(계약 전)이 동작을 바꾸지 않았다.
  - FAMS 목록은 SR6의 결정에 영향을 주지 않는다.
- 매니페스트와 스위트 커밋 파일은 import 때 읽힌다. 파일 훅은 그 뒤에 설치했으므로 표에 없다.
- 방법 변경 1회: 첫 동적 실행은 sys.setprofile로 약 10배 느려서 결과가 나오기 전에 중단했다. sys.monitoring(PY_START)으로 바꿨다.
- 한계: 같은 실행 담당(Claude Code)이 만든 검사다. Codex나 사람이 같은 명령으로 재현하는 것을 권장한다.
