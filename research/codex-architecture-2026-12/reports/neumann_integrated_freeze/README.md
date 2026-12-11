# 노이만 통합 연구 후보 동결

**Frontier-level problem solving with minimum necessary computation.**

이 패키지는 Claude SR5의 보관 법칙을 Codex Common Knowledge와 Live Warrant의 검증 경로에 연결한 연구 후보를 고정한다. 동결 대상은 실제 사용한 소스, 법칙과 기존 검증 출처, 15개 실행의 기록, 부정 결과, 원래 표준 BFS, 검증 코드와 재현용 데이터다. 기존 로컬 파일은 원본 형태로 포함했다.

Python 3.14.8을 사용하는 Windows 환경에서 ZIP을 새 폴더에 풀고 다음을 실행한다.

```powershell
python -I -B verify_frozen.py
```

이 검사들은 파일 무결성, 기존 결과의 재집계, 평가 호스트 로딩, 법칙 증거의 로딩과 대상 문제를 전달하기 전의 자식 실행기 기동·종료를 확인한다. 환경 관측이나 학습은 실행하지 않는다. 보관된 15개 배치의 내용을 다시 비교하되 기존 18개 과제의 실험은 반복하지 않는다.

기존 실험까지 다시 실행하려면 별도의 쓰기 가능한 복사본에서 다음 명령을 사용한다. 이 명령은 복사본의 `RESULTS.json`을 새 로컬 계측값으로 갱신한다.

```powershell
python -B work/neumann_scoped_law_integration/replay.py work/neumann_scoped_law_integration/runs-recheck
```

## 경계

- `outputs/neumann_common_knowledge/core.py`는 범위가 지정된 근거 요청 실행기다. 발명이나 학습 알고리즘은 그 안에 들어 있지 않다.
- `work/neumann_scoped_law_integration/experiment.py`가 원본 C2 법칙의 정확한 형태를 받아 기존 도달 폐쇄 실행기에 연결한다. 이 의미 연결은 사람이 작성했다. 독립 확인에는 별도의 원본 정책·게임 검증 경로를 쓴다.
- 대상 실행기는 시작 시 기존 법칙을 한 번 받는다. 이후 대상 문제, 응답, 검증 결과를 교환한다. 새 법칙을 기록해 다음 세대 입력으로 자동 전송하는 경로는 확인되지 않았다.
- 데이터는 이미 공개하거나 검토한 기존 개발 자료다. [독립 평가 조건](EVALUATION.md)의 미지 문제군은 패키지에 포함되어 있지 않다.

두 출처의 권한과 비교 결과는 [이전 통합 연구 보고서](outputs/neumann_scoped_law_integration/REPORT.md)에 있다. 이 패키지는 내부 재현과 후속 평가용 동결이며 독립 연구팀의 재현이나 공식 후보 채택을 뜻하지 않는다. 아티팩트의 사용 가능성과 실제 결과의 독립 재현을 구분하는 평가 관례를 따른다. [ACM SIGOPS의 아티팩트 평가 설명](https://www.sigops.org/2023/artifact-evaluation-theory-and-practice/)
