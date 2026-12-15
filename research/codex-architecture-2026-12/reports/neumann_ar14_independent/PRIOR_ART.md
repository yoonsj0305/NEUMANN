# 국제 비교 · 실행 범위와 근거

| 비교 시스템 | 실제 실행 | 평가에서 다룬 범위와 한계 |
| --- | --- | --- |
| DreamCoder | 공개 Python `FragmentGrammar.induceFromFrontiers` 실행. 저장소 `cb0e63f5c33cd2de360b791038b0f5272750270e`. | 같은 다섯 개 획득 프로그램으로 두 추상화 학습. 신경 인식·꿈 생성·전체 wake/sleep·기본 OCaml 경로는 이번 비교의 실행 범위 밖이다. [논문](https://people.csail.mit.edu/asolar/papers/EllisWNSMHCST21.pdf) · [공개 구현](https://github.com/ellisk42/ec) |
| Stitch | 공식 `stitch-core 0.1.28` Windows 배포에 대해 직접 호출. | 같은 말뭉치로 세 추상화 학습. λ 코드 재구성만 실행했으므로 새로운 작업을 자율 합성하는 전체 시스템 성능으로 환산하지 않는다. [POPL 논문](https://arxiv.org/abs/2211.16605) · [패키지](https://pypi.org/project/stitch-core/0.1.28/) |
| LILO | 소스 `7812c49bc2ef660cab2c57631b816658011b60bb` 및 설정 확인. | 공식 경로는 LLM 합성·문서화, Stitch, DreamCoder 계열 코드가 필요하다. 현 호스트에는 문서화된 Docker/OCaml 실행 경로가 없고 독립 평가 입력을 API에 보내지 않았다. 본 평가의 end-to-end 실행 성적은 없다. [ICLR 논문](https://proceedings.iclr.cc/paper_files/paper/2024/hash/819cebb05f993840e8a52d7564c5c282-Abstract-Conference.html) · [공개 구현](https://github.com/gabegrand/lilo/tree/7812c49bc2ef660cab2c57631b816658011b60bb) |
| Babble | POPL 소스 `09ff03fd485a3e24178c1d706a5944a230123ba1`의 Git 객체와 빌드 조건 확인. | Windows 체크아웃에서 콜론이 든 평가 파일명이 거부됐다. 호스트에 Rust/Docker 실행 환경도 없었다. 추상화 학습 성적은 미측정이다. [POPL 논문](https://arxiv.org/abs/2212.04596) · [공개 구현](https://github.com/dcao/babble/tree/09ff03fd485a3e24178c1d706a5944a230123ba1) |
| STD-INC + LC | 공개 증분 합성기에 동일한 공통 L2·C1·LC 단편을 사용한 대조. | 같은 관측 16과제, 세 쌍에서 처음부터 라이브러리 획득. C10 전체의 다른 표현과 모든 검증 정책을 복제한 대조는 아니다. [기준 대조 코드](https://github.com/yoonsj0305/NEUMANN/blob/2d651cd1/stage3/l3ar3_stdinc.py) |
| 목표 전용 구조 합성 | 동일 단어표 표현의 독립 CSP 및 목표 연산 선택 대조. | 길이 제약과 출력 위치 대응으로 AR14 목표 해를 합성했다. 원천 지식 없이 AUTO와 동일한 과제별 결과를 얻었다. [재현 명세](PROTOCOL.md) |

DreamCoder와 Stitch에는 원천 산술 관측에서 이미 합성하고 검증한 다섯 개의 프로그램만 제공했다. 허용된 산술 원시연산은 같았다. 후보 내부의 typed grammar와 압축 목적함수는 각각의 공개 구현을 따른다. 최초 프로그램 합성 비용 0.047 CPU초는 공유 전처리로 별도 기록한다. 두 구현은 같은 수학 기준에 대해 **각각 1,295/1,295**의 재작성 출력 검사를 통과했다. 전체 라이브러리 학습과 새 문제 해결의 평가가 추가되어야 직접적인 경쟁 순위를 판정할 수 있다.

| 공개 컴포넌트 실행 | 획득 추상화 | 실행 그룹 CPU | 최대 커밋 |
| --- | ---: | ---: | ---: |
| Stitch | 3 | 0.078초 | 11.86 MiB |
| DreamCoder Python | 2 | 2.281초 | 518.57 MiB |

그룹 수치는 Python 기동·import·검증을 포함한다. DreamCoder의 실제 압축 함수는 0.109 CPU초였다. Stitch의 압축 함수는 Windows CPU 계측 분해능 아래였고, 그룹 CPU는 측정됐다. 두 결과는 각 1회 실행이다. 두 컴포넌트는 원천 프로그램을 재작성했고 GPU는 사용하지 않았다. 목표 탐색·자율 수정·새 의미론 일반화에 관한 외부 컴포넌트 점수는 없다.

이번 독창성 판단에는 목록 준동형의 생성원 정리, CEGIS, 의존성 기반 진리 유지, 구조 유추를 계산 원리 수준에서 대조했다. 실제 공개 구현을 실행한 압축 단계와 문헌 대조의 범위는 분리했다. [독창성 장부](NOVELTY.md)
