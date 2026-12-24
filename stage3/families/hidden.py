"""공개된 카오스 계 목록(dysts 1.0)의 방정식 구조만 센다. 적분, 탐색, 학습 없음.
물음: 변수 하나(또는 하나만 남기고 모두)를 숨기면, 관측의 도함수가 숨은 변수를 대신할 수 있는가?
분류는 세기 전에 정했다. 계 하나하나의 식은 출력하지 않는다(합계만).
 A 상수 계수로 드러남  : 관측의 도함수가 그대로 숨은 열이 된다. 새 좌표에서 법칙이 다항식으로 남는다
 B 관측에 곱해져 드러남: 되짚을 수 있으나 나눗셈이 생기고 0에서 끊긴다
 C 비선형으로만 드러남  : 하나로 정해지지 않는다
 D 관측의 식에 없음    : 한 번의 도함수로는 보이지 않는다
"""
import ast, json, sys, itertools, collections, textwrap
import sympy as sp
root = sys.argv[1]
src = open(root + '/dysts/flows.py').read(); tree = ast.parse(src)
meta = json.load(open(root + '/dysts/data/chaotic_attractors.json'))
class NP:
    def __getattr__(s, k):
        m = {'abs': sp.Abs, 'arctan': sp.atan, 'arcsin': sp.asin, 'pi': sp.pi, 'mod': sp.Mod}
        return m.get(k) or getattr(sp, k)
out = collections.Counter(); S = []
for c in tree.body:
    if not isinstance(c, ast.ClassDef): continue
    f = next((n for n in c.body if isinstance(n, ast.FunctionDef) and n.name == '_rhs'), None)
    if f is None or c.name not in meta: out['식 없음(물려받음 등)'] += 1; continue
    args = [a.arg for a in f.args.args]
    if 't' not in args: out['식 없음(물려받음 등)'] += 1; continue
    k = args.index('t'); v, par = args[:k], args[k+1:]
    P = meta[c.name].get('parameters', {})
    f.decorator_list = []; ns = {'np': NP(), 'abs': sp.Abs}
    try:
        exec(compile(ast.Module([f], []), 'f', 'exec'), ns)
        X = sp.symbols(v, real=True)
        r = ns['_rhs'](*X, sp.Symbol('t'), *[sp.nsimplify(P[q]) if not isinstance(P[q], list) else P[q] for q in par])
        r = [sp.expand(sp.sympify(e)) for e in r]
        if len(r) != len(X) or len(X) < 3: out['차원이 맞지 않음'] += 1; continue
        if not all(e.is_polynomial(*X) for e in r): out['다항식이 아님'] += 1; continue
        if any(sp.Symbol('t') in e.free_symbols for e in r): out['시간에 의존'] += 1; continue
    except Exception as e: out['읽지 못함'] += 1; continue
    S.append((c.name, X, r))
print('클래스 처리:', dict(out)); print('쓰는 다항식 계', len(S), collections.Counter(len(x[1]) for x in S))
dg = [max(sp.Poly(e, *X).total_degree() for e in r) for _, X, r in S]; print('차수', sorted(collections.Counter(dg).items()))
# 1. 하나를 숨김
cl = collections.Counter(); grow = []; best = collections.Counter()
for n, X, r in S:
    got = []
    for h, xh in enumerate(X):
        ob = [i for i in range(len(X)) if i != h]
        d = [sp.expand(sp.diff(r[i], xh)) for i in ob]
        if all(e == 0 for e in d): c = 'D'
        elif any(e != 0 and e.is_number for e in d): c = 'A'
        elif any(e != 0 and xh not in e.free_symbols for e in d): c = 'B'
        else: c = 'C'
        cl[c] += 1; got.append(c)
        if c == 'A':
            p = sp.Symbol('p_'); bb = None
            for i, e in zip(ob, d):
                if e != 0 and e.is_number:
                    inv = sp.expand((p - (r[i] - e*xh))/e)
                    new = [sp.expand(r[j].subs(xh, inv)) for j in ob if j != i]
                    pd = sp.expand(sum(sp.diff(r[i], X[j])*r[j] for j in range(len(X))).subs(xh, inv))
                    V = [X[j] for j in ob] + [p]; new = [sp.expand(q) for q in new] + [pd]
                    t = sum(len(sp.Poly(q, *V).terms()) for q in new) + 1; g = max(sp.Poly(q, *V).total_degree() for q in new)
                    if bb is None or t < bb[0]: bb = (t, g)
            t0 = sum(len(sp.Poly(q, *X).terms()) for q in r); g0 = max(sp.Poly(q, *X).total_degree() for q in r)
            grow.append((bb[0]/t0, bb[1]-g0, bb[0], t0))
    best[''.join(sorted(got))[0]] += 1
N = sum(cl.values()); print('\n하나를 숨김 (계 × 변수)', N, {k: f'{cl[k]} ({100*cl[k]/N:.0f}%)' for k in 'ABCD'})
gs = sorted(g[0] for g in grow); print('A에서 항의 수가 늘어난 배수: 중앙값 %.2f, 4분위 %.2f–%.2f' % (gs[len(gs)//2], gs[len(gs)//4], gs[3*len(gs)//4]), ' 차수 증가', sorted(collections.Counter(g[1] for g in grow).items()))
print('A에서 항이 늘지 않음', sum(g[2] <= g[3] for g in grow), '/', len(grow))
# 2. 하나만 보임 (3차원 계)
c2 = collections.Counter(); any_const = 0; m = 0
for n, X, r in S:
    if len(X) != 3: continue
    m += 1; ok = 0
    for o in range(3):
        H = [X[i] for i in range(3) if i != o]; p = r[o]; q = sp.expand(sum(sp.diff(p, X[j])*r[j] for j in range(3)))
        det = sp.expand(sp.diff(p, H[0])*sp.diff(q, H[1]) - sp.diff(p, H[1])*sp.diff(q, H[0]))
        k = '0 (안 보임)' if det == 0 else '상수 (어디서나 보임)' if det.is_number else '변함 (끊기는 곳이 있음)'
        c2[k] += 1; ok |= det != 0 and det.is_number
    any_const += ok
print('\n하나만 보임 (3차원', m, '계 × 3):', dict(c2), ' 어디서나 보이는 변수가 하나라도 있는 계', any_const)
# 3. 같은 꼴이 다시 나오는가 (상수와 이름을 지운 항의 집합)
def eqs(X, r, i):
    o = [j for j in range(len(X)) if j != i]; T = [m for m in sp.Poly(r[i], *X).monoms()]
    return min(tuple(sorted((m[i],)+tuple(m[j] for j in q) for m in T)) for q in itertools.permutations(o))
def whole(X, r):
    n = len(X); T = [sp.Poly(e, *X).monoms() for e in r]
    return min(tuple(tuple(sorted(tuple(m[j] for j in q) for m in T[i])) for i in q) for q in itertools.permutations(range(n)))
sh = collections.defaultdict(set); wh = collections.defaultdict(set); ne = 0
for n, X, r in S:
    wh[whole(X, r)].add(n)
    for i in range(len(X)): sh[(len(X), eqs(X, r, i))].add(n); ne += 1
rep = sum(1 for n, X, r in S for i in range(len(X)) if len(sh[(len(X), eqs(X, r, i))]) > 1)
print('\n식 하나의 꼴이 다른 계에도 있음 %d / %d (%.0f%%), 서로 다른 꼴 %d' % (rep, ne, 100*rep/ne, len(sh)))
print('계 전체의 꼴이 다른 계와 같음 %d / %d 계 (묶음 %d)' % (sum(len(a) for a in wh.values() if len(a) > 1), len(S), sum(len(a) > 1 for a in wh.values())))
