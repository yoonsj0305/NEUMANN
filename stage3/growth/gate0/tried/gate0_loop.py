"""관문 0. python3 gate0.py check <dysts의 폴더>            확인용: 만든 세계와 이미 읽은 dysts
            python3 gate0.py seal <dysts의 폴더> <봉인 후보>   동결 뒤 한 번. 수만 출력한다"""
import collections, json, random, sys, time
from multiprocessing import Pool
from laws import *; from coder import *; import planted
NL, SPL = 80, 24                                                     # 학습 계 80개, 나누기 24번
def prep(S): return [(s[0], [(tuple(sorted(l)), len(l and next(iter(l)))) for l in s[2]]) for s in S]
def one(job):
    """앞의 계로 배우고 뒤의 계의 새 법칙에서 잰다. gain: 앞의 참인 법칙을 모두 알 때 줄어드는 비트. chain: 정한 비트 안에 닿는 새 법칙의 몫, 고리 전체 − 고리를 끊음"""
    D, seed, chance, nl = job; r = random.Random(f'split{seed}'); I = list(range(len(D))); r.shuffle(I); L, J = I[:nl], I[nl:]; r = random.Random(f'chance{seed}{chance}')
    K = {kind(m) for d in D for l, _ in d[1] for m in l}; G = lambda i: D[i][1]
    if chance:
        al = Coder(K); al.count([x for d in D for x in d[1]]); M = {i: [(sample(al, len(l), n, r), n) for l, n in D[i][1]] for i in I}; G = lambda i: M[i]
    laws = [x for i in L for x in G(i)]; known = {canon(l) for l, _ in laws}; F, S = learn(laws, K, False), learn(laws, K, True)
    z = Coder(K); W = sorted(z.cost(*x)[0] for x in laws); X = {}
    for i in J:
        x = [(l, n) for l, n in G(i) if l and new_line(canon(l), known)]
        if x: X[i] = x
    o = {i: [sum(F.cost(*x)[0] - S.cost(*x)[0] for x in v)/len(v), {}] for i, v in X.items()}; info = {}
    for t in (.5, .75, .9):                                                          # 아무것도 모를 때 학습 법칙의 50, 75, 90%에 닿는 비트
        T = W[int(t*(len(W) - 1))]; (h, gh, _), (b, gb, _), (f, gf, k) = reach(laws, K, T, False), reach(laws, K, T, True, True), reach(laws, K, T, True)
        for i, v in X.items(): o[i][1][t] = [sum(c.cost(*x)[0] <= T for x in v)/len(v) for c in (h, b, f)]
        info[t] = (len(gh)/len(laws), len(gf)/len(laws), k, len(b.lib), len(f.lib))
    return seed, chance, o, len(S.lib), info
def boot(x, B=4000):
    r = random.Random(1); k = len(x); m = sorted(sum(x[r.randrange(k)] for _ in range(k))/k for _ in range(B)); return sum(x)/k, m[int(.025*B)], m[int(.975*B)]
def ceiling(name, D, pool, nl=NL, spl=SPL):
    """계마다 먼저 평균하고, 구간은 계를 다시 뽑아 낸다. 닿는 비트의 수준은 습관 팔이 새 법칙의 절반에 가장 가깝게 닿는 것으로 고른다(사슬의 차이는 보지 않고)"""
    Z = pool.map(one, [(D, s, ch, nl) for s in range(spl) for ch in (0, 1)], 1); m = lambda x: sum(x)/max(1, len(x)); g = collections.defaultdict(list); c = []
    for z in Z:
        for i, v in z[2].items(): (c if z[1] else g[i]).append(v)
    if len(g) < 5: print(f'{name}: 새 법칙이 있는 계가 {len(g)}개뿐이라 세지 않음', flush=True); return None
    lv = {t: m([m([v[1][t][0] for v in w]) for w in g.values()]) for t in (.5, .75, .9)}; t = min(lv, key=lambda k: abs(lv[k] - .5)); q = lambda f: boot([m([f(v) for v in w]) - m([f(v) for v in c]) for w in g.values()])
    a, b, h = q(lambda v: v[0]), q(lambda v: v[1][t][2] - v[1][t][1]), q(lambda v: v[1][t][1] - v[1][t][0]); I = [z[4][t] for z in Z if not z[1]]; V = [m([m([v[1][t][k] for v in w]) for w in g.values()]) for k in range(3)]
    print(f'{name}: 계 {len(D)}, 새 법칙이 있던 계 {len(g)} | 원리의 이득 {a[0]:+.2f}비트 [{a[1]:+.2f}, {a[2]:+.2f}] | 수준 {t}에서 닿는 새 법칙: 습관 {100*V[0]:.0f}%, 고리 끊음 {100*V[1]:.0f}%, 고리 전체 {100*V[2]:.0f}% | 사슬 {100*b[0]:+.1f}%p [{100*b[1]:+.1f}, {100*b[2]:+.1f}], 첫 세대 {100*h[0]:+.1f}%p [{100*h[1]:+.1f}, {100*h[2]:+.1f}] | 닿은 학습 법칙 {100*m([x[0] for x in I]):.0f}→{100*m([x[1] for x in I]):.0f}%, 원리 {m([x[3] for x in I]):.1f}→{m([x[4] for x in I]):.1f}', flush=True)
    return a, b
if __name__ == '__main__':
    t0 = time.time(); why = collections.Counter(); dy = fit_for_use(dysts(sys.argv[2], why), why)
    with Pool(2) as p:
        if sys.argv[1] == 'check':
            print('dysts', len(dy), dict(why))
            for k in 'PFU':
                for s in range(4 if k != 'U' else 2): ceiling(f'만든 세계 {k}{s}', prep(planted.world(k, s)), p, spl=4)
            ceiling('dysts만', prep(dy), p)
        else:
            new = fit_for_use(bio(sys.argv[3], why) + book(sys.argv[3], why), why); r = random.Random('NEUMANN-GROWTH-SEAL-1'); a = {}
            for src in ('bio', 'book'):
                x = sorted((s for s in new if s[0] == src), key=lambda s: s[1]); r.shuffle(x); a[src] = (x[:(len(x)+1)//2], x[(len(x)+1)//2:])
            seal, more = a['bio'][0] + a['book'][0], a['bio'][1] + a['book'][1]; learnp = dy + more
            print('읽기', dict(sorted(why.items()))); print(f'학습용 {len(learnp)} (dysts {len(dy)}, 새 자료 {len(more)}), 봉인 {len(seal)} (생물 {len(a["bio"][0])}, 책 {len(a["book"][0])})')
            def panel(seal, learnp, name):
                keep = [s for s in seal if all(apart_sys(s, q) > 1 for q in learnp)]; uniq = []
                for s in keep:
                    if all(apart_sys(s, q) > 1 for q in uniq): uniq.append(s)
                c = []
                for w in range(5):
                    L = random.Random(f'stream{w}').sample(learnp, min(NL, len(learnp))); K = {canon(l) for s in L for l in s[2]}; c.append(sum(any(new_line(canon(l), K) for l in s[2]) for s in uniq))
                KA = {canon(l) for s in learnp for l in s[2]}; z = sum(any(new_line(canon(l), KA) for l in s[2]) for s in uniq)
                print(f'{name}: 봉인 {len(seal)} → 학습용과 겹치지 않음 {len(keep)} → 서로도 겹치지 않음 {len(uniq)} | 새 법칙이 있는 계, 흐름 다섯마다 {c}, 학습용 전체에 견주면 {z}'); return min(c)
            m = panel(seal, learnp, '계약의 나누기'); panel(new, dy, '기록만: 새 자료를 모두 봉인하고 dysts로만 배움')
            g = ceiling('학습용 전체', prep(learnp), p)
            print('조건 가 (원리의 이득 하한 > 0.5):', bool(g and g[0][1] > .5)); print('조건 나 (사슬의 하한 > 0):', bool(g and g[1][1] > 0)); print('조건 다 (새 법칙이 있는 봉인 계 ≥ 28, 흐름 다섯 모두):', m >= 28, '/ 학습용 ≥ 120:', len(learnp) >= 120)
    import resource; u = resource.getrusage(resource.RUSAGE_SELF); v = resource.getrusage(resource.RUSAGE_CHILDREN); print(f'CPU {u.ru_utime + v.ru_utime:.0f}초, 벽시계 {time.time() - t0:.0f}초')
