# 재현 안내

번들을 빈 디렉터리에 푼다. 일반적인 검증과 집계는 Windows Python 3.14 및 포함된 표준 라이브러리 기반 하네스를 사용한다. `BUNDLE_CONTENTS.sha256`에 전 파일의 해시가 있으며, 평가 당시의 동결 입력은 `SEAL.json`에 있다. 직접 실행 명령은 기존 기록을 덮어쓰지 않으므로 새 출력용 복사본에서 사용한다.

```powershell
python -B work/neumann_ar14_independent/audit.py
python -B work/neumann_ar14_independent/external_check.py
```

첫 명령은 기존 `AUDIT_RESULTS.json`을 다른 이름으로 보존한 뒤 수행한다. 두 번째 명령도 보존한 원본 `RAW_RESULTS/EXTERNAL_SEMANTICS.json`이 없는 복사본에서 실행한다. 다음은 같은 독립 봉인 자료의 재실행이다. 기존 `RAW_RESULTS/AR14.json`을 다른 이름으로 먼저 보존한다.

```powershell
python -B work/neumann_ar14_independent/evaluate.py evaluate
```

`evaluate.py original`은 개발 원본의 `main()`을 시작한다. 별도 현재 디렉터리에서 실행하면 `results/L3/ar14/B/generative.json`을 그 디렉터리에 쓴다. 번들에는 공식 해시와 일치하는 AR14 배포, 오프라인 구현, 실행 결과의 원시 기록이 있다.

`paired.py`를 새로 실행하려면 이전 [C10 재현 번들](https://github.com/yoonsj0305/NEUMANN/blob/7a8c0d3/research/codex-architecture-2026-12/bundles/NEUMANN_C10_INDEPENDENT.zip)을 동일한 루트에 함께 푼다. 이미 기록된 `RAW_RESULTS/paired/` 및 `RAW_RESULTS/PAIRED.json`을 별도 보존한 복사본에서 실행한다. 이 선행 번들은 C10 배포, 회귀 과제, 이미 획득한 후속 응답 및 Windows Job 계측기를 제공한다.

외부 구현의 재실행에는 Python 3.12, `stitch-core==0.1.28` CPython 3.12 Windows x64 휠 및 공개 DreamCoder `cb0e63f5c33cd2de360b791038b0f5272750270e`와 해당 Python 환경이 필요하다. Stitch 휠 SHA-256은 `c12e429ca67464f30892fb0b9ae57773fca57b4806df0c5a8cabcfd9782b64cf`다. `external.py`의 의존 경로는 기존 작업공간 배열을 반영한다. 외부 소스 전체와 네이티브 바이너리는 번들에 포함하지 않았다. 실행 옵션은 코드와 `RAW_RESULTS/EXTERNAL*.json`에서 확인할 수 있다.

홀드아웃이 공개됐으므로 이 묶음은 회귀와 재현에 사용한다. 새로운 독립 평가에는 새 봉인 계약을 사용한다.
