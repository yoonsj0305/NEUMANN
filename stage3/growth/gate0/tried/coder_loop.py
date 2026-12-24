"""관문 0: 앞의 법칙을 알 때 다음 법칙을 적는 비트. 식은 항의 집합이다(적는 순서가 없다).
 습관 F  항의 종류가 얼마나 자주 나오는가.   원리 S  여러 법칙이 함께 쓰는 항의 묶음(2–4항). 적는 값을 치른다.
 원리의 몸통에는 앞의 원리를 쓸 수 있다(nest).
비트는 설명 길이다. **계산 시간이 아니다.**"""
import collections, itertools, math, random
from laws import canon
def kind(m): return (m[0], tuple(sorted((x for x in m[1:] if x), reverse=True)))
_inst = {}
def inst(k, n):
    """변수가 n개일 때 이 종류의 서로 다른 항의 수"""
    if (k, n) not in _inst:
        o = len(k[1]); r = 1
        for i in range(o): r *= max(1, n - 1 - i)
        for c in collections.Counter(k[1]).values(): r //= math.factorial(c)
        _inst[k, n] = max(1, r)
    return _inst[k, n]
LF = [math.log2(math.factorial(i)) for i in range(40)]
_place = {}
def places(part, line, n):
    """묶음이 식 안에 놓이는 모든 자리 (덮는 항의 집합)"""
    k = (part, line, n)
    if k not in _place:
        w = len(part[0]) - 1; L = set(line); o = set()
        if w <= n - 1 and len(part) <= len(line):
            for q in itertools.permutations(range(1, n), w):
                c = []
                for m in part:
                    t = [0]*n; t[0] = m[0]
                    for j, v in zip(q, m[1:]): t[j] = v
                    t = tuple(t)
                    if t not in L: break
                    c.append(t)
                else: o.add(frozenset(c))
        _place[k] = list(o)
    return _place[k]
_ways = {}
def ways(part, n):
    """묶음을 놓는 서로 다른 방법의 수"""
    if (part, n) not in _ways:
        w = len(part[0]) - 1; o = set()
        for q in itertools.permutations(range(1, n), w): o.add(frozenset((m[0],) + tuple(sorted(zip(q, m[1:]))) for m in part) if w else frozenset(part))
        _ways[part, n] = max(1, len(o))
    return _ways[part, n]
class Coder:
    def __init__(s, kinds): s.V = set(kinds); s.u = collections.Counter(); s.len = collections.Counter(); s.lib = []; s.lu = collections.Counter(); s.flat = True
    def tot(s): return sum(s.u.values()) + sum(s.lu.values()) + .5*(len(s.V) + 1 + len(s.lib))
    def term(s, m, n):
        k = kind(m)
        if s.flat: return math.log2(len(s.V) + 1) + math.log2(inst(k, n))
        return -math.log2((s.u[k] + .5)/s.tot()) + math.log2(inst(k, n)) + (0 if k in s.V else 4)
    def call(s, p, n): return -math.log2((s.lu[p] + .5)/s.tot()) + math.log2(ways(p, n))
    def size(s, k): return math.log2(12) if s.flat else -math.log2((s.len[min(k, 12)] + .5)/(sum(s.len.values()) + 6))
    def cost(s, line, n, lib=None):
        """가장 싼 적기: 묶음은 두 번까지 부른다"""
        t = {m: s.term(m, n) for m in line}; all_ = sum(t.values()); K = len(line)
        b = (s.size(K) + all_ - LF[min(K, 39)], ()); C = [(p, c, s.call(p, n) - sum(t[m] for m in c)) for p in (s.lib if lib is None else lib) for c in places(p, line, n)]
        def put(cs):
            nonlocal b
            i = K - sum(len(c[1]) for c in cs) + len(cs); v = s.size(i) + all_ + sum(c[2] for c in cs) - LF[min(i, 39)]
            if v < b[0]: b = (v, tuple(cs))
        C.sort(key=lambda c: c[2]); C = C[:40]
        for i, c in enumerate(C):
            put([c])
            for d in C[:i]:
                if not (c[1] & d[1]): put([c, d])
        return b
    def count(s, laws):
        u, ln, lu = collections.Counter(), collections.Counter(), collections.Counter()
        for l, n in laws:
            _, cs = s.cost(l, n) if not s.flat else (0, ()); cov = set().union(*[c[1] for c in cs]) if cs else set()
            for c in cs: lu[c[0]] += 1
            for m in l:
                if m not in cov: u[kind(m)] += 1
            ln[min(12, len(l) - len(cov) + len(cs))] += 1
        s.u, s.len, s.lu, s.flat = u, ln, lu, False
def learn(laws, kinds, parts, nest=True, cap=30):
    c = Coder(kinds); c.count(laws)
    if not parts: return c
    seen = collections.defaultdict(set)
    for i, (l, n) in enumerate(laws):
        L = sorted(l)
        for k in (2, 3, 4):
            if k <= len(L) <= 12:
                for q in itertools.combinations(L, k): seen[canon(q)].add(i)
    cand = sorted((p for p, w in seen.items() if len(w) > 1), key=lambda p: (-len(seen[p])*(len(p) - 1), p))[:120]
    for _ in range(cap):
        base = [c.cost(l, n)[0] for l, n in laws]; best = (0., None)
        for p in cand:
            if p in c.lib: continue
            w = len(p[0]); own = c.cost(tuple(p), w, None if nest else [])[0]
            c.lib.append(p); c.lu[p] = len(seen[p]); g = sum(base[i] - c.cost(*laws[i])[0] for i in seen[p]) - own; c.lib.pop(); del c.lu[p]
            if g > best[0]: best = (g, p)
        if best[1] is None: break
        c.lib.append(best[1]); c.lu[best[1]] = len(seen[best[1]]); c.count(laws)
    return c
def sample(c, K, n, r):
    """습관만으로 뽑은, 항의 수가 같은 식 (함께 쓰는 원리가 없도록 만든 것)"""
    ks = [k for k in c.V if len(k[1]) <= n - 1]; w = [c.u[k] + 1e-9 for k in ks]; o = set(); t = 0
    while len(o) < K and t < 3000:
        t += 1; k = r.choices(ks, w)[0]; q = r.sample(range(1, n), len(k[1])); m = [0]*n; m[0] = k[0]
        for j, e in zip(q, k[1]): m[j] = e
        o.add(tuple(m))
    return tuple(sorted(o))
def reach(laws, kinds, T, parts, breaks=False, rounds=8):
    """고리: T비트 안에 닿은 법칙만 재료로 쓰고, 그것으로 배운 뒤 다시 닿아 본다. 처음에는 아무것도 모른다.
    breaks: 원리 덕분에 닿은 법칙을 재료로 쓰지 않는다(습관만으로 닿은 법칙에서만 원리를 만든다). 이것이 사슬을 끊은 대조다."""
    c = Coder(kinds); got = {i for i, x in enumerate(laws) if c.cost(*x)[0] <= T}; k = 0
    for k in range(rounds):
        if len(got) < 3: return c, got, k
        c = learn([laws[i] for i in sorted(got)], kinds, parts and not breaks); w = got | {i for i, x in enumerate(laws) if c.cost(*x)[0] <= T}
        if w == got: break
        got = w
    return (learn([laws[i] for i in sorted(got)], kinds, True) if breaks else c), got, k
