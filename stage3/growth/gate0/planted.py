"""관문 0: 세는 도구의 확인용 세계. P 원리를 세 층으로 심음(뒤 층의 몸통이 앞 층을 쓴다), F 같은 원리를 층 없이 심음, U 공유 없음."""
import itertools, random
from laws import canon
T = [m for m in itertools.product(range(4), repeat=5) if 0 < sum(m) <= 3]          # 변수 다섯, 3차까지: 항 55개. 변수 셋(19개)이면 원리를 알아도 아낄 것이 거의 없어 확인용으로 쓸 수 없었다
def world(kind, seed, systems=160):
    r = random.Random(f'{kind}{seed}'); one = lambda k: frozenset(r.sample(T, k)); lib = []
    if kind != 'U':
        a = [one(2) for _ in range(4)]; lib = list(a)
        for _ in range(4): lib.append((r.choice(a) if kind == 'P' else one(2)) | one(1))
        b = lib[4:]
        for _ in range(4): lib.append((r.choice(b) if kind == 'P' else one(3)) | one(1))
    S = []
    for i in range(systems):
        L = []
        for _ in range(3):
            x = set(r.choice(lib)) if lib else set(one(r.choice((2, 3, 4)))); k = r.choice((1, 2, 2, 3)); x |= set(one(k)); L.append(frozenset(x))
        S.append((kind, i, L, None))
    return S
