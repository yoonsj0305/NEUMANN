"""판정장의 적합성: 혼자 드는 조각과 이어서 드는 조각, 사슬의 몫. python3 count.py > count.txt
조각 = 연산 하나 + 이미 센 아래 조각들. 잎(변수, 상수)은 세지 않는다. 문제 안의 되풀이는 한 번만 센다."""
import sys, os, json, gzip, random, collections, io, contextlib, re, glob
H = os.path.dirname(os.path.abspath(__file__)); S = H + '/..'; KS = (3, 5, 7, 10, 20)
SYM = {'add', 'mul', 'max', 'min', 'eq'}
class Pool:
    def __init__(s): s.id = {}; s.kids = []
    def put(s, op, kids):
        k = (op,) + tuple(kids)
        if k not in s.id: s.id[k] = len(s.kids); s.kids.append(tuple(c for c in kids if isinstance(c, int)))
        return s.id[k]
    def tree(s, t):
        if isinstance(t, (str, int, float)): return 'leaf:' + str(t)
        a = [s.tree(z) for z in t[1:]]; a = sorted(a, key=str) if t[0] in SYM else a; return s.put(t[0], a)
    def needs(s, roots, known, cap=10**9):
        """known에 없는 조각. known은 아래로 닫혀 있다"""
        q = [r for r in roots if isinstance(r, int) and r not in known]; seen = set(q)
        while q and len(seen) <= cap:
            for c in s.kids[q.pop()]:
                if c not in known and c not in seen: seen.add(c); q.append(c)
        return seen
def fix(P, items, K, seed_known=None, grow=True):
    known = set(seed_known or ()); left = dict(enumerate(items)); got = set()
    while True:
        add = [(i, n) for i, r in left.items() for n in [P.needs(r, known, K)] if len(n) <= K]
        if not add: break
        for i, n in add: got.add(i); del left[i]
        if not grow: break
        for i, n in add: known |= P.needs(items[i], known)
    return got, known
def study(P, items, name, out=None):
    N = len(items); al = [len(P.needs(r, set())) for r in items]; known = set(); nw = []
    for r in items: n = P.needs(r, known); nw.append(len(n)); known |= n
    q = sorted(al); f = lambda x: 100*sum(x)/N; row = []
    for K in KS:
        a, ka = fix(P, items, K, grow=False); kn = set()
        for i in a: kn |= P.needs(items[i], kn)
        b, _ = fix(P, items, K, kn, grow=False); b |= a; c, _ = fix(P, items, K); row.append((K, 100*len(a)/N, 100*len(b)/N, 100*len(c)/N))
    m = N//5; tail = sum(al[-m:])/max(1, sum(nw[-m:])); head = sum(al[:m])/max(1, sum(nw[:m]))
    print(f'{name}: 문제 {N} | 혼자 중앙값 {q[N//2]}, 90% {q[int(.9*N)]}, 가장 큼 {q[-1]} | 혼자 > 7인 문제 {f([x > 7 for x in al]):.0f}%, 그중 이어서 1/4 이하 {100*sum(x > 7 and 4*y <= x for x, y in zip(al, nw))/max(1, sum(x > 7 for x in al)):.0f}% | 혼자/이어서 합의 비: 전체 {sum(al)/sum(nw):.2f}, 처음 1/5 {head:.2f} → 끝 1/5 {tail:.2f}')
    print('     닿음 % (초기화 / 한 세대 / 이어짐):', '  '.join(f'K={K}: {a:.0f}/{b:.0f}/{c:.0f} 사슬 {c-b:+.0f}' for K, a, b, c in row), flush=True)
    return row
def trees(L):
    P = Pool(); return P, [[P.tree(t) for t in u] for u in L]
def pairs(P, items):
    known = set(); o = []
    for r in items: n = P.needs(r, known); o.append((len(P.needs(r, set())), len(n))); known |= n
    return o
def average(name, worlds):
    """세계마다 따로 세고 평균한다"""
    R = []; al = []; buf = io.StringIO(); X = []
    with contextlib.redirect_stdout(buf):
        for w in worlds: P, it = trees(w); R.append(study(P, it, name)); al += [len(P.needs(r, set())) for r in it]; X += pairs(P, it)
    al.sort(); n = len(R); print(f'{name}: 세계 {n}개 × 문제 {len(worlds[0])} | 혼자 중앙값 {al[len(al)//2]}, 90% {al[int(.9*len(al))]} | 혼자 > 7인 문제 {100*sum(x > 7 for x in al)/len(al):.0f}%, 그중 이어서 1/4 이하 {100*sum(a > 7 and 4*b <= a for a, b in X)/max(1, sum(a > 7 for a, b in X)):.0f}% | 혼자/이어서 합의 비 {sum(a for a, b in X)/sum(b for a, b in X):.2f}')
    print('     닿음 % (초기화 / 한 세대 / 이어짐):', '  '.join('K=%d: %.0f/%.0f/%.0f 사슬 %+.0f' % ((KS[j],) + tuple(sum(r[j][k] for r in R)/n for k in (1, 2, 3)) + (sum(r[j][3] - r[j][2] for r in R)/n,)) for j in range(len(KS))), flush=True)
def recorded():
    sys.path[:0] = [S + '/verify', S + '/recount', S + '/neural/form1', S + '/unify', S]
    import loop0
    W = []
    for s in range(10):
        W.append(loop0.make_world(s)[1])
    def full(p, hid):
        """숨은 개념의 부름을 풀어 쓴다: ('I', k, u) = k번째 본문[x := u]"""
        def sub(t, u):
            if t == 'x': return u
            if t[0] == 'I': return sub(hid[t[1]], sub(t[2], u))
            return (t[0],) + tuple(sub(z, u) for z in t[1:])
        return sub(p, 'x')
    average('LOOP-0 (쌓이도록 만든 세계, 양성 대조)', [[[full(p, hid)] for p in hid] for hid in W])
    T = json.load(gzip.open(S + '/results/L3/abs/truth.json.gz'))
    for k, nm in (('U', 'U (공유 없음, 음성 대조)'), ('W', 'W (개념을 숨긴 합성 세계)')): average(nm, [[[p['term']] for p in T[f'{k}{i}']['problems'].values()] for i in range(1, 11)])
    # W의 숨은 개념을 이름으로 부를 수 있다면: 구멍이 있는 틀이라 위의 셈이 못 보는 몫
    ops = lambda t: 0 if isinstance(t, (str, int)) else 1 + sum(map(ops, t[1:])); big = red = n = 0; dep = []
    from abs_lang import subst
    for i in range(1, 11):
        L = T[f'W{i}']['library']; sz = [ops(c['body']) for c in L]; dep += sz
        for p in T[f'W{i}']['problems'].values():
            a = ops(p['term']); b = a - sum(sz[j] - 1 for j in p['uses']); n += 1; big += a > 7; red += a > 7 and b <= 7
    print(f'     W의 숨은 개념: 크기 {min(dep)}–{max(dep)}연산, 다른 개념 위에 쌓인 개념 0개(만든 방식). 이름으로 부르면 혼자 > 7인 {100*big/n:.0f}% 중 {100*red/max(1, big):.0f}%가 7 이하가 된다')
    src = open(S + '/growth/ceiling.py').read(); body = src[src.index('def corpora():'):src.index('def ci(')]
    body = body.replace('/tmp/ns0/sealed_terms.json', '/tmp/raw/ns0/sealed_terms.json').replace('/tmp/dysts_src', '/tmp/dyw/x'); g = {'__name__': 'x', 'H': S + '/growth', '__file__': S + '/growth/ceiling.py'}
    exec(src[:src.index('def corpora():')], g); g['H'] = S + '/growth'; exec(body, g); C = g['corpora']()
    for k, nm in (('real sequences', '실제 수열 (엔진이 맞힌 것)'), ('lists', '리스트 (맞은 것)'), ('dynamics', '동역학의 식 (dysts)')):
        for sd in range(1): L = list(C[k]); random.Random(sd).shuffle(L); P, it = trees(L); study(P, it, nm)
if __name__ == '__main__': recorded()
