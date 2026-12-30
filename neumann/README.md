# NEUMANN 0.6.2

프로토타입 1–5를 잇는 **하나의 NEUMANN**이다. 앞으로는 새 프로토타입을 만들지 않고 이 폴더를 판올림한다. 지난 판은 커밋으로 보존한다(P1 `01eea73c`, P2 `983bf713`, P3 `26ed17d3`, P4 `887b0f4d`, P5 `53a74988`).

외부 LLM을 쓰지 않는다. 인터넷 없이, 코어 하나와 메모리 350 MB 안팎으로 돈다.

## 하는 일

```
python3 neumann.py table  자료.csv 답이름 [조건이름]     표: 어떤 법칙이 답을 정하는가
python3 neumann.py record 기록.csv 시간이름 [회차이름]   시간 기록: 무엇이 각 양을 움직이는가. 찾은 법칙으로 처음부터 다시 돌려 기록과 맞춰 본다
python3 neumann.py whole  water|gas|frame 번호          밖에서만 본 전체: 부품이 따르는 법칙과 도면의 잘못
python3 neumann.py rebuild 문제 초 [씨앗]               요구를 지키면서 더 싼 설계 (hanoi, newyork, ten, ten2, power33 …)
python3 neumann.py rethink 문제 초                      어느 요구가 값을 정하는가, 조금 풀면 얼마나 싸지는가
python3 neumann.py know                                 지금 아는 것
python3 neumann.py sleep                                배운 것을 아는 것과 미리 조합해 둔다
```

파이썬에서는 `from neumann import Neumann; n=Neumann(); a=n.see(X,Y,names); a(X새로운)`이다. `a.text`는 법칙, `a.miss`는 가린 행에서의 오차, `a.law`는 법칙인지 매끈한 눈대중인지를 말한다.

## 어떻게 하나로 묶였나

무엇을 주든 "양들과 하나의 답"으로 바뀌고, 그 뒤는 같은 길을 간다.

| 단계 | 하는 일 | 파일 |
|---|---|---|
| 눈 | 매끈한 곡면을 한 번 배워 값과 기울기를 얻고, 기울기에서 함께 움직이는 양(단위), 상관없는 양, 합·차·곱으로만 작용하는 양을 바로 읽는다. 탐색이 아니다 | `eye.py` |
| 가만히 두기 | 하나만 빼고 고정해 곡선 하나를 읽고, 그 곡선의 숫자들이 다시 무엇의 법칙인지 같은 방법으로 읽는다 | `relation.py` |
| 지도 | 곡선을 단위와 무관한 지문으로 바꿔 지도에 찍어 둔다. 알아보는 것은 비교가 아니라 찾아보기다 | `bank.py` |
| 저장소 | 곡선, 공식이 없는 곡선(새 낱말 F), 법칙, 사실(변화의 법칙 등)을 이력과 함께 둔다. 자는 동안 배운 것을 아는 것과 미리 조합한다 | `store.py`, `knowledge/` |
| 조건 | 아무도 재지 않은 조건은 "가만히 둔 양인데 크기를 모르는 것"으로 다룬다 | `several.py` |
| 전체 | 보존 법칙이 있는 전체 안에서 신경망이 부품의 법칙을 배우고, 같은 눈과 지도가 그것을 읽고, 전체에 도로 넣어 판정한다 | `whole.py`, `inside.py`, `doubt.py` |
| 변화의 법칙 | 전체 하나를 바꿨을 때 나머지가 어떻게 변하는지. 쓰기 전에 그 자리에서 시험하고, 틀리면 끄고 다시 찾는다 | `law.py`, `changes.py`, `mind.py` |
| 재설계 | 변화의 법칙으로 머릿속에서 고쳐 보고, 배운 습관이 다음 수를 고른다 | `invent.py`, `learn.py`, `kinds.py`, `fold.py` |
| 문 | 위의 것을 한 자리에서 부른다 | `neumann.py` |

계산 엔진은 프로토타입 2의 C++ 엔진(`../prototype2/exact.cpp`)을 그대로 쓴다.

## 순서

1. 행이 적거나 거칠면 **아는 법칙을 먼저** 대 본다. 열려 있는 것은 크기뿐이다. 가린 행을 눈대중보다 잘 맞히고 남은 것이 흩어짐뿐이면 거기서 끝난다.
2. 아니면 눈이 구조를 읽고, 아는 법칙·아는 곡선·미리 조합한 곡선의 순서로 알아본다.
3. 아는 것으로 설명되지 않는 부분에만 탐색을 쓴다(잎 하나에 1.5초 이내).
4. 그래도 이름이 없으면 곡선 자체를 새 낱말로 만들어 다음 문제에서 쓴다.
5. 가린 행이 판정한다. 맞은 것만 저장한다.

## 다시 해 보기

```
./run.sh 이름 python3 test/published.py dev ours run/x.json "" 20      # 개발에 쓴 법칙 56개
./run.sh 이름 python3 test/published.py new ours run/x.json "" 20      # 처음 본 법칙 40개
python3 test/grow.py 폴더                                             # 지금의 지식을 아무것도 없는 데서 다시 만든다
```

`test/` 안의 나머지: `measured.py`(실측 표), `wholes.py`(밖에서 본 전체), `cross.py`(표와 전체 사이의 지식 이동), `changes.py`(변화의 법칙 다시 찾기), `known.py`(아는 것이 늘 때의 비용), `wrong.py`(틀린 지식), `words.py`(공식이 없는 곡선), `bench.py`(설계 문제). 모든 실행은 `run.sh`를 거치고 `ledger.txt`에 CPU초가 남는다.

수도·가스·골조 시험은 WNTR, pandapipes, OpenSees가 설치된 파이썬이 필요하다(`NETPY`). 실측 표는 Rdatasets의 공개 자료이며 저장소에 넣지 않는다(`RDATA`).

결과는 [RESULT.md](RESULT.md)에 있다.
