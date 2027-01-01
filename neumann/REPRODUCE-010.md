# NEUMANN 0.10 연구판 재현

압축을 풀고 neumann 폴더에서 실행한다. 결과 보존을 위해 새 출력 폴더를 쓴다. Linux x86-64, Python 3.12.16, g++ 환경에서 확인했다. 단일 스레드 설정은 각 프로세스의 BLAS에 적용한다. 저사양에서는 실험을 하나씩 실행한다. 새 연산 경로는 JAX를 사용하지 않는다. 기존 3,423개 가중치 신경망을 재훈련하는 lives 실험은 CPU용 JAX와 Optax가 필요하다.

```bash
python -m pip install -r requirements-010.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:test
bash build.sh
python test/check_010.py ../restore/upstream/moving.py
python test/index_010.py ../restore/frozen/circuits.py
python test/summary_010.py
python test/compare_010.py
python test/final_010.py
python test/verify_010.py flow16 flow4 repeat new noise repeatprior stream
mkdir -p replay
for k in flow16 flow4 noise repeat new; do python test/growth_010.py "$k" 131000 >"replay/$k.jsonl"; done
python test/growth_010.py flow16 97100 >replay/repeatprior.jsonl
python test/stream_010.py >replay/stream.jsonl
python test/chain_010.py >replay/chain.jsonl
```

요약기와 별도 수치 채점기는 기본적으로 포함된 run/w10을 읽는다. 새 출력은 복사본에서 경로를 교체해 재집계할 수 있다. verified의 counts 각 행은 모드, 순서, 범위 1·2·3에서의 성공 수, 구조 일치 수다. 표 실험과 일부 제거군에서 실행하지 않은 열의 0은 측정값이 아니다. 각 집계 열의 중앙값은 독립적으로 계산한다.

## 외부 모형

외부 XML과 생성 캐시는 동봉하지 않았다. 아래 저장소를 지정한 커밋으로 받은 경로가 각각 BIO_ROOT, DYSTS, ODE_ROOT다. BioModels에서는 final 하위 XML만 필요하다. 이번 실험에서는 BioModels를 정렬 순으로 6분할해 만든 뒤 원래 순서로 합치고 나머지 두 자료를 붙였다. 파서 버전과 시간 초과가 구성에 영향을 줄 수 있다. 기존 명단과 차이가 나는 BIOMD0000000913 하나를 제외한 뒤 157개와 92개의 ID와 순서를 모두 단언한다. 외부에서 받은 pickle을 실행하지 않는다.

- https://github.com/sys-bio/temp-biomodels @ 6a09daf46af1bb89e4857436b623a7b8720863ad
- https://github.com/GilpinLab/dysts @ ade4e01e709d9c2b18c1e9a68757220dd21bcb08
- https://github.com/sdascoli/odeformer @ c9193012ad07a97186290b98d8290d1a177f4609

```bash
export DYSTS BIOMODELS="$BIO_ROOT/final" OTHERS="$PWD/replay/others.pkl"
export ODEBENCH="$ODE_ROOT/odeformer/odebench/strogatz_extended.json"
python test/others.py make
python test/cache_010.py
export OTHERS="$OTHERS.aligned"
python test/growth_010.py ode 131000 >replay/ode.jsonl
python test/recheck_010.py
python test/control_010.py >replay/control.jsonl
python test/audit_010.py >replay/audit.jsonl
for i in 0 1 2 3 4; do python test/lives_010.py "$i" "replay/home$i" >"replay/active$i.jsonl"; done
for i in 0 1; do
  python test/replay_010.py cold .12 "$i" 2 "replay/cold$i.jsonl"
  python test/replay_010.py warm .12 "$i" 2 "replay/short$i.jsonl"
done
for i in 0 1 2 3; do python test/replay_010.py warm 20 "$i" 4 "replay/warm$i.jsonl"; done
for i in 0 1 2 3 4 5 6 7; do python test/replay_010.py cold 20 "$i" 8 "replay/long$i.jsonl"; done
```

원본 저장소 yoonsj0305/NEUMANN의 bfa16d8e96c131ff513bfbd69d985538cdf3db2e가 0.9이고 be562cc7d3f26fe0aa3c4b6dc25b3f46ac03e224가 작업 직전이다. 두 버전을 별도 폴더에 체크아웃하고 각각 neumann에서 빌드한 뒤 test/replay_010.py를 복사하고 cold .12를 2분할로 실행한 것이 old와 up이다. restore에는 변경 전 파일과 적용용 패치를 포함했다. frozen은 초기 실험의 circuits.py이며 마지막 인덱스 개선만 빠져 있다. 기존 실행기에 연결하려면 n.record(t,Z,run=groups,compiled=True)를 사용한다. 네 개 이상의 독립 관측이 있고 조건을 충족하면 경량 경로를 시도하고 실패하면 기존 경로로 돌아간다. n.infer_blocks는 그 경량 경로만 따로 측정하며 학습 시 keep=True, frm에 출처를 명시한다. n.consolidate() 후 n.save()를 호출하면 갱신한 가중치와 구조가 남는다. 재현에 필요한 추가 설정과 측정 정의는 연구 보고서에 있다.

## 반복 개선 검증

```bash
python test/refine_010.py >replay/refine.jsonl
python test/adaptive_010.py >replay/adaptive.jsonl
python test/verify_extra_010.py
python test/cost_010.py ../restore/frozen/circuits.py
```

infer_blocks의 refine=True는 학습 없이도 빠른 경로가 실패했을 때 항 병합을 시도한다. 검증용 블록은 식 선택에 쓰이지 않는다. 처음 96개 학습과 192개 시간 기록의 차등 검증은 index_010에서, 원래 157개 학습과 92개 평가의 20개 점검은 recheck_010에서 수행한다. cost_010은 관련 없는 4변수 지식을 늘리고 3변수 표를 처리한다. 이 실험의 초기 색인 구축 시간은 제외했다. 사전 학습된 0.9 기억은 lived에 있다. active 실행의 집계는 test/final_010.py를 참고한다.

저장소 의존 경로는 python test/depth_010.py로 재검사한다. 출력은 순서, 저장된 식 묶음 수, 원래 깊이, 저장된 부분 전부가 맞는 묶음 수와 깊이, 모든 변수를 맞힌 묶음 수와 깊이다. 저장된 계보의 단어 공유는 독립적인 발명의 인과 증거가 아니다.

순열 2의 저장 기억을 재검사할 때는 python test/recover_010.py original, python test/recover_010.py nonet, python test/recover_010.py guard를 각각 실행한다. guard는 확신이 없으면 시뮬레이터를 같은 난수 상태에서 재시작해 기억이 없는 탐색을 다시 수행하므로 실제 실험에서의 관측 재획득 비용이 다를 수 있다. 기존 0.9 자료와 겹치지 않는 검증이 추가로 필요하다.

선택적 복구 인터페이스 n.explore_guarded(lab_factory, start, names, sec=0.12)는 최초 답변에 확신이 부족할 때 빈 상태로 시뮬레이터를 재시작한다. 반환값은 선택한 답변, 두 질의 기록, 재시작 여부다. 원래 탐색과 같은 비용 한도를 각각 적용하므로 총비용이 늘 수 있다. 자동으로 학습시키지 않는다. 실제 장비에 재시작을 요청하는 용도로 시험하지 않았다.

복구 실험 집계는 python test/recovery_summary_010.py로 확인한다. 최초 순열 2의 저장 상태에서 다시 탐색하므로 CPU 시간에 따른 소폭의 차이는 생길 수 있다. 추가 조작 이전 실행은 run/w10/active2.jsonl에 남아 있다.
