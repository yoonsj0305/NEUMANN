# NEUMANN 0.9.0

프로토타입 1–5를 잇는 **하나의 NEUMANN**이다. 새 프로토타입을 만들지 않고 이 폴더를 판올림한다. 지난 판은 커밋으로 보존한다(P1 `01eea73c`, P2 `983bf713`, P3 `26ed17d3`, P4 `887b0f4d`, P5 `53a74988`, 0.6 `e25bbdac`, 0.6.1 `eb75da8d`, 0.6.2 `515b6e1b`, 0.6.3 `6906a76d`, 0.6.4 `83b25e0a`, 0.6.5 `67f25a7e`, 0.7 `16bc261e`, 0.7.2 `ee24b315`, 0.8.0 `54123e8d`, 0.8.1 `122db1cb`, 0.9.0 `43c82ff5`).

외부 LLM을 쓰지 않는다. 인터넷 없이 코어 하나와 메모리 350 MB 안팎으로 돈다.

## 하는 일

```
python3 neumann.py table  자료.csv 답이름 [조건이름]     표: 어떤 법칙이 답을 정하는가
python3 neumann.py record 기록.csv 시간이름 [회차이름]   시간 기록: 무엇이 각 양을 움직이는가. 찾은 법칙으로 처음부터 다시 돌려 기록과 맞춰 본다
python3 neumann.py process 흔적.csv 회차이름              정수로 가는 과정: 단계마다 무엇을 하고, 언제 다르게 하고, 언제 멈추는가
python3 neumann.py whole  water|gas|frame 번호          밖에서만 본 전체: 부품이 따르는 법칙과 도면의 잘못
python3 neumann.py rebuild 문제 초 [씨앗]               요구를 지키면서 더 싼 설계 (hanoi, newyork, ten, ten2, power33 …)
python3 neumann.py rethink 문제 초                      어느 요구가 값을 정하는가, 조금 풀면 얼마나 싸지는가 (초는 요구 하나마다)
python3 neumann.py know                                 지금 아는 것과 아직 열린 질문
python3 neumann.py sleep                                배운 것을 조합하고, 공식 없는 곡선이 지키는 규칙을 찾고, 못 푼 질문을 새 낱말로 다시 본다. 새것이 나오는 동안 되풀이한다
```

스스로 실험하게 하려면 `n.explore(실험실, 시작점, 이름들)`이다. 실험실은 시작점을 받아 `(시각, 숫자들)`을 돌려주는 함수다. 법칙이 여럿 남으면 가장 크게 갈리는 곳에서 다음 기록을 청한다.

법칙은 **본 적 없는 기록 둘을 내다봤을 때만** 믿는다(`proof=2`). 찾은 법칙에는 이렇게 더 묻는다.

- `n.what_if(답, 시작점, 시각들, {항 번호: 배수})`: 한 항을 바꾸거나 없애면 무엇이 얼마나, 어떤 차례로 움직이는가.
- `n.aim(답, 시작점, 시각들, 목표)`: 목표가 되려면 어느 항을 얼마나 바꿔야 하고, 그때 다른 것은 얼마나 흔들리는가.
- `n.beneath(시각들, 기록들, 이름들)`: 잰 것만으로 안 될 때, 재지 않은 양이 있는지.

`lived/`는 아무것도 모르는 머리가 남의 시스템 157개를 겪고 스스로 쌓은 지식이다. `Neumann("lived")`로 쓴다. 표의 법칙이 든 `knowledge/`와 합치면 어떤지는 재지 않았다.

파이썬에서는 `from neumann import Neumann; n=Neumann(); a=n.see(X,Y,names); a(새 X)`이다. `a.text`는 법칙, `a.miss`는 가린 행에서의 오차, `a.law`는 법칙인지 매끈한 눈대중인지를 말한다. 못 푼 문제는 1,200행까지 `knowledge/open.npz`에 남으므로, 남기고 싶지 않은 자료는 `see(…, keep=False)`로 본다.

처음부터 끝까지 한 번에 보려면 `python3 demo.py`(아무것도 모르는 데서 시작해 CPU 2–3분).

## 어떻게 하나로 묶였나

무엇을 주든 "양들과 하나의 답"으로 바뀌고, 그 뒤는 같은 길을 간다.

| 단계 | 하는 일 | 파일 |
|---|---|---|
| 바로 알기 | 답과 양들의 곱의 합이 늘 0이 되는 짧은 관계인가, 단순한 항 몇 개의 합인가. 보지 않고 계산 한 번으로 안다 | `relation.py` (`obeys`, `handful`) |
| 눈 | 매끈한 곡면을 한 번 배워 값과 기울기를 얻고, 기울기에서 함께 움직이는 양(단위), 상관없는 양, 합·차·곱으로만 작용하는 양을 바로 읽는다 | `eye.py` |
| 가만히 두기 | 하나만 빼고 고정해 곡선 하나를 읽고, 그 곡선의 숫자들이 다시 무엇의 법칙인지 같은 방법으로 읽는다 | `relation.py` |
| 지도 | 곡선을 단위와 무관한 지문으로 바꿔 지도에 찍어 둔다. 알아보는 것은 비교가 아니라 찾아보기다 | `bank.py` |
| 저장소 | 곡선, 공식이 없는 곡선(새 낱말 F), 법칙, 사실, 열린 질문을 이력과 함께 둔다 | `store.py`, `knowledge/` |
| 낱말 | 큰 척도를 먼저 벗기고, 관계 안에 낱말 하나를 넣어 읽고, 남은 것이 반올림뿐인지 묻고, 아니면 이어 읽는다 | `words.py` |
| 말버릇 | 이해한 법칙에서 말의 조각과 그 값을 배운다. 잡음 속의 후보를 가르고, 말이 모자라면 아는 조각에서 새 말을 만든다 | `sayings.py` |
| 짜임새 | 시스템이 대개 어떻게 지어지는지를 배우는 작은 신경망. 이 법칙에 무엇이 올지를 다른 법칙들을 보고 말한다. 잠잘 때 이해한 것과 반박된 것으로 배우고, 새로 만난 것을 더 잘 내다볼 때만 바뀐다 | `sense.py` |
| 항 고르기 | 아주 많은 항 가운데 몇 개. 제 안에 수가 든 항은 그 수가 맞춰졌을 때 될 수 있는 것으로 본다 | `terms.py` |
| 흩어짐 | 닫히는 관계가 없을 때 법칙답게 말한다. 시간 기록은 눈과 법칙이 서로를 고치며 읽고, 다시 돌려 판정한다. 모르면 까닭과 다음에 볼 곳을 말한다 | `rough.py`, `moving.py` |
| 과정 | 정수 상태의 단계 법칙과 갈림, 그리고 다른 연산으로의 전이 | `steps.py` |
| 조건 | 아무도 재지 않은 조건은 "가만히 둔 양인데 크기를 모르는 것"으로 다룬다 | `several.py` |
| 전체 | 보존 법칙이 있는 전체 안에서 신경망이 부품의 법칙을 배우고, 같은 눈과 지도가 그것을 읽고, 전체에 도로 넣어 판정한다 | `whole.py`, `inside.py` |
| 도면 의심 | 무엇이 하나 다르면 맞는가. 부품을 하나씩 없다고 해 보면서 법칙이 따라오게 하고, 갈리면 한 곳 더 잰다 | `doubt.py` |
| 변화의 법칙 | 전체 하나를 바꿨을 때 나머지가 어떻게 변하는지. 쓰기 전에 그 자리에서 시험하고, 틀리면 끄고 다시 찾는다 | `law.py`, `changes.py`, `mind.py` |
| 바꾸면 | 찾은 법칙으로 해 보지 않은 변화를 내다보고, 목표에서 거꾸로 고칠 곳을 찾는다 | `foresee.py` |
| 재설계 | 변화의 법칙으로 머릿속에서 고쳐 보고, 배운 습관이 다음 수를 고른다 | `invent.py`, `learn.py`, `kinds.py`, `fold.py` |
| 문 | 위의 것을 한 자리에서 부른다 | `neumann.py` |

식을 계산하고 숫자를 맞추는 엔진은 `exact.cpp`다(프로토타입 2의 것을 옮겨 어떤 크기에서도 정확하게 고침). 처음 실행할 때 저절로 컴파일되며 `g++`가 필요하다. 마지막 수단인 옛 탐색만 `../prototype2`를 쓴다.

## 순서 (싼 것부터)

1. 보지 않고 바로 알 수 있는 법칙인가.
2. 행이 적거나 거칠면 **아는 법칙을 먼저** 대 본다. 열려 있는 것은 크기뿐이다. 가린 행을 눈대중보다 잘 맞히고 남은 것이 흩어짐뿐이면 거기서 끝난다.
3. 아니면 눈이 구조를 읽고, 아는 법칙·아는 곡선·미리 조합한 곡선의 순서로 알아본다.
4. 아는 것으로 설명되지 않는 부분에만 탐색을 쓴다.
5. 그래도 이름이 없으면 곡선 자체를 새 낱말로 만들어 다음 문제에서 쓴다.
6. 가린 행이 판정한다. 맞은 것만 저장하고, 못 푼 것은 열린 질문으로 남긴다.

전체(망·골조)에서는 같은 이름으로 만난 법칙 → 다른 곳에서 온 법칙 → 새로 배우기 → 도면 의심의 순서다.

## 다시 해 보기

```
./run.sh 이름 python3 test/published.py dev|new|later|last ours run/x.json "" 20   # 공식 160개
./run.sh 이름 python3 test/records.py dev|later|last|final run/x.json              # 시간 기록 44개
./run.sh 이름 python3 test/wholes.py run/x.json water1,gas2,frame3 -anew           # 밖에서만 본 전체, 아무것도 모르고
python3 test/others.py make                                                        # 바깥 시스템을 한 꼴로 (BioModels, dysts, ODEBench를 받아 둔 뒤)
python3 test/life.py live none 폴더 157 .01 sleep                                   # 빈 머리로 157개를 겪고 잔다
python3 test/life.py ask 폴더 run/x.json sealed .01 20                              # 그 지식으로 새 문제를 푼다
python3 test/whatif.py 폴더 sealed run/x.json; python3 test/beneath.py 폴더 dev+sealed run/y.json
python3 test/grow.py 폴더                                                          # 지금의 지식을 아무것도 없는 데서 다시 만든다
python3 test/summary.py                                                            # run/의 원자료를 한 장으로
```

`test/` 안의 나머지: `measured.py`(실측 표), `cross.py`(표와 전체 사이의 지식 이동), `changes.py`(변화의 법칙 다시 찾기), `known.py`(아는 것이 늘 때의 비용), `wrong.py`(틀린 지식), `words.py`(공식이 없는 곡선), `bench.py`(설계 문제), `plain.py`(조건이 없는 실측 표), `feynman.py`(SRSD-Feynman, 공개 저장소를 따로 받아 `SRSD`로 가리킨다), `idle.py`(잠이 뒤의 문제를 돕는가), `repair.py`(좁은 법칙 고치기), `processes.py`(과정), `odebench.py`·`ask.py`·`grown.py`(ODEBench, 공개 저장소를 받아 `ODEBENCH`로 가리킨다), `nested.py`(식 모음, `NESTED`), `taught.py`(아는 것이 잡음 속에서 하는 일), `older.py`(안전 설계, 선 교환, 964마디 망). 모든 실행은 `run.sh`를 거치고 `ledger.txt`에 CPU초가 남는다.

수도·가스·골조 시험은 WNTR, pandapipes, OpenSees가 설치된 파이썬이 필요하다(`NETPY`). 실측 표는 Rdatasets의 공개 자료이며 저장소에 넣지 않는다(`RDATA`).

결과는 [RESULT.md](RESULT.md)에, 0.7–0.7.2는 [RESULT_0.7.2.md](RESULT_0.7.2.md)에, 0.6.5까지는 [RESULT_0.6.5.md](RESULT_0.6.5.md)에 있다.
