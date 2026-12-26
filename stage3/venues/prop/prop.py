"""python3 prop.py <set.mm> > prop.txt   명제 논리 조각의 구조 (PLAN.md)"""
import sys, io, contextlib, random, collections, os
H = os.path.dirname(os.path.abspath(__file__)); src = open(H + '/../proofs.py').read().split("TH = [x for x in order")[0]
g = {'__name__': 'x'}; exec(compile(src.replace("i = j + 1; continue\n        ac = active()", "i = j + 1; continue\n        STM[lab] = st; ac = active(); HYP[lab] = [h[2] for h in ac if h[1] == 'e']"), 'p', 'exec'), dict(g, STM={}, HYP={}) if False else (g.update(STM={}, HYP={}) or g))
A, order, STM, HYP, var = g['A'], g['order'], g['STM'], g['HYP'], g['var']
BASE = {'ax-mp', 'ax-1', 'ax-2', 'ax-3'}; ok = set(BASE); use = {}; frag = []
for x in order:
    G = A[x][2]
    if not G: continue
    u = {n[0] for n in G[0] if n[0] != 'h'}
    if u <= ok: ok.add(x); use[x] = u; frag.append(x)
# 문장을 나무로: -> 와 -. 만 있는 것
def parse(t):
    def f(i):
        if t[i] == '-.': a, i = f(i+1); return ('n', a), i
        if t[i] == '(':
            a, i = f(i+1)
            if t[i] != '->': raise ValueError
            b, i = f(i+1)
            if t[i] != ')': raise ValueError
            return ('i', a, b), i+1
        if t[i] in var: return t[i], i+1
        raise ValueError
    a, i = f(0)
    if i != len(t): raise ValueError
    return a
T = {}
for x in frag:
    try: T[x] = (parse(STM[x][1:]), [parse(h[1:]) for h in HYP[x] if h[0] == '|-'])
    except (ValueError, IndexError): pass
print(f'공리 넷만으로 증명되는 정리 {len(frag)}, 그중 함의와 부정만으로 적힌 것 {len(T)}')
closed = [x for x in frag if x in T and not T[x][1]]; print(f'전제 없는 정리 {len(closed)}, 전제 있는 규칙 {len(T) - len(closed)}')
def inst(a, b):
    """b가 a의 특수한 경우인가"""
    s = {}
    def m(p, q):
        if isinstance(p, str): return s.setdefault(p, q) == q
        return not isinstance(q, str) and p[0] == q[0] and all(m(c, d) for c, d in zip(p[1:], q[1:]))
    return m(a, b)
# 전제 있는 규칙은 연역 정리로 (전제 -> 결론)으로 묶어 문장으로 견준다
def whole(x):
    c, h = T[x]
    for q in reversed(h): c = ('i', q, c)
    return c
W = {x: whole(x) for x in T}; X = [x for x in frag if x in T]; near = collections.defaultdict(set); same = 0
for i, a in enumerate(X):
    for b in X[:i]:
        p, q = inst(W[a], W[b]), inst(W[b], W[a])
        if p or q: near[a].add(b); near[b].add(a); same += p and q
print(f'같은 문장(변수 이름만 다름) {same}쌍, 한쪽이 다른 쪽의 특수한 경우 {sum(map(len, near.values()))//2 - same}쌍')
anc = {}
for x in frag:
    s = set()
    for u in use[x]:
        if u in anc: s |= anc[u] | {u}
    anc[x] = s
des = collections.defaultdict(set)
for x in frag:
    for a in anc[x]: des[a].add(x)
md = lambda v: sorted(v)[len(v)//2] if v else 0; pc = lambda v, p: sorted(v)[int(p*(len(v)-1))] if v else 0
print(f'조상의 수: 중앙값 {md([len(anc[x]) for x in frag])}, 가장 많음 {max(len(anc[x]) for x in frag)} | 후손 중앙값 {md([len(des[x]) for x in frag])} | 아무 데도 안 쓰인 정리 {sum(not des[x] for x in frag)}')
ID = {}; KD = []; memo = {}
def put(x):
    if x not in ID: ID[x] = len(KD); KD.append(tuple(c for c in x[1:] if isinstance(c, int)))
    return ID[x]
def expand(x, args):
    k = (x, args)
    if k not in memo:
        if not A[x][2]: memo[k] = put((x,) + args)
        else:
            G, rt = A[x][2]; m = []
            for n in G: m.append(args[n[1]] if n[0] == 'h' else expand(n[0], tuple(m[c] for c in n[1:])))
            memo[k] = m[rt]
    return memo[k]
sys.setrecursionlimit(100000); root = {x: expand(x, tuple(put(('전제', str(j))) for j in range(sum(q == 'e' for q in A[x][0])))) for x in frag}
def needs(rs, known):
    q = [r for r in rs if r not in known]; s = set(q)
    while q:
        for c in KD[q.pop()]:
            if c not in known and c not in s: s.add(c); q.append(c)
    return s
al = {x: len(needs([root[x]], set())) for x in frag}
for nm, L in (('전체', frag), ('전제 없는 것', closed)): print(f'혼자 드는 조각, {nm}: 중앙값 {md([al[x] for x in L])}, 90% {pc([al[x] for x in L], .9)}, 가장 큼 {max(al[x] for x in L)} | ≤ 7 {sum(al[x] <= 7 for x in L)}개, ≤ 20 {sum(al[x] <= 20 for x in L)}개, ≤ 50 {sum(al[x] <= 50 for x in L)}개, > 200 {sum(al[x] > 200 for x in L)}개')
print('\n평가 1/3 (씨앗 20개의 중앙값). "크다" = 혼자 > 20'); R = collections.defaultdict(list)
for sd in range(20):
    r = random.Random(sd); E = set(r.sample(X, len(X)//3)); L0 = [x for x in X if x not in E]
    dup = {x for e in E for x in near[e]}; A_ = {a for e in E for a in anc[e]}; D_ = {d for e in E for d in des[e]}
    fl = {'가 같은 문장과 특수·일반만 뺌': [x for x in L0 if x not in dup], '나 거기에 후손도 뺌': [x for x in L0 if x not in dup | D_], '다 거기에 조상도 뺌': [x for x in L0 if x not in dup | D_ | A_]}
    big = [e for e in E if al[e] > 20]
    for k, L in fl.items():
        K = needs([root[x] for x in L], set()); n = [len(needs([root[e]], K)) for e in big]
        R[k].append((len(L), len(big), md([al[e] for e in big]), md(n), 100*sum(y <= 7 for y in n)/max(1, len(big)), 100*sum(4*y <= al[e] for y, e in zip(n, big))/max(1, len(big))))
for k, v in R.items(): m = [md([x[i] for x in v]) for i in range(6)]; print(f'{k}: 학습 {m[0]}, 큰 평가 정리 {m[1]} | 혼자 {m[2]} → 이어서 {m[3]} | 이어서 ≤ 7 {m[4]:.0f}%, 1/4 이하 {m[5]:.0f}%')
# 잎(아무 데도 안 쓰인 정리)만 평가로: 후손 문제가 없다
E = [x for x in X if not des[x]]; dup = {x for e in E for x in near[e]}
for th in (20, 50, 100):
    big = [e for e in E if al[e] > th]; A_ = {a for e in big for a in anc[e]}; L = [x for x in X if x not in E and x not in dup]; print(f'잎만 평가 (혼자 > {th}): 평가 {len(big)}, 학습 {len(L)}, 그중 평가의 조상이 아닌 것 {len([x for x in L if x not in A_])}')
