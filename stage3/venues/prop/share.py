"""python3 share.py <set.mm> > share.txt"""
import sys, os, random
H = os.path.dirname(os.path.abspath(__file__)); s = open(H + '/goals.py').read()
import io, contextlib
b = io.StringIO(); g = {'__name__': 'x', '__file__': H + '/goals.py'}
with contextlib.redirect_stdout(b): exec(compile(s, 'g', 'exec'), g)
md = lambda v: sorted(v)[len(v)//2]
def study(nm, L, G):
    al, root, needs, anc = G['al'], G['root'], G['needs'], G['anc']; R = []
    for sd in range(20):
        r = random.Random(sd); M = list(L); r.shuffle(M); A, E = M[:len(M)//2], M[len(M)//2:]; K = needs([root[x] for x in A], set()); n = [len(needs([root[e]], K)) for e in E]
        ca = set().union(*[anc[x] for x in A]); sh = [len(anc[e] & ca) for e in E]
        R.append((len(A), md([al[e] for e in E]), md(n), 100*sum(4*y <= al[e] for y, e in zip(n, E))/len(E), 100*sum(y <= 20 for y in n)/len(E), md(sh), 100*sum(al[e] <= 20 for e in E)/len(E)))
    m = [md([x[i] for x in R]) for i in range(7)]; print(f'{nm}: 학습 목표 {m[0]}, 평가 목표 {len(L) - m[0]} | 평가 하나에 혼자 {m[1]} → 학습의 조각이 있으면 {m[2]} | 1/4 이하 {m[3]:.0f}% | 20 이하 {m[4]:.0f}% (혼자서는 {m[6]:.0f}%) | 함께 쓰는 숨은 보조정리 {m[5]}개')
X, al, des = g['X'], g['al'], g['des']
g1 = g['g']; study('함의·부정 조각', g['pick']([x for x in X if not g1['des'][x] and g1['al'][x] > 20], g1['near']), g1)
g3 = g['g3']; o = {}
for x in g3['frag']:
    if not g3['des'][x] and g3['al'][x] > 20 and not g3['HYP'][x]: o.setdefault(g['name'](x), x)
study('정의까지, 전제 없는 것', list(o.values()), g3)
