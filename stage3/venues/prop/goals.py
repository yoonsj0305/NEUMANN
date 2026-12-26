"""python3 goals.py <set.mm> > goals.txt   서로의 보조정리가 되지 않는 평가 목표의 수"""
import sys, os, io, contextlib
H = os.path.dirname(os.path.abspath(__file__)); s = open(H + '/prop.py').read(); head = s.split("print('\\n평가 1/3")[0]
def run(code):
    g = {'__name__': 'x', '__file__': H + '/prop.py'}; b = io.StringIO()
    with contextlib.redirect_stdout(b): exec(compile(code, 'p', 'exec'), g)
    return g
g = run(head); X, al, des, near = g['X'], g['al'], g['des'], g['near']
def pick(L, near):
    o = []
    for x in sorted(L, key=lambda x: al[x]):
        if not (near.get(x, set()) & set(o)): o.append(x)
    return o
for th in (7, 20, 50, 100): L = [x for x in X if not des[x] and al[x] > th]; print(f'함의·부정 조각, 혼자 > {th}: 잎 {len(L)}, 겹침을 없앤 목표 {len(pick(L, near))}')
g2 = run(head.split('# 문장을 나무로')[0]); A, order = g2['A'], g2['order']; stop = order.index('ax-gen'); base = [x for x in order[:stop] if not A[x][2]]
h = head.replace("BASE = {'ax-mp', 'ax-1', 'ax-2', 'ax-3'}", 'BASE = set(%r)' % base).split('# 문장을 나무로')[0] + '\nmd = 0\n' + 'anc = {}' + head.split('anc = {}')[1].split('md = lambda')[0] + 'ID = {}' + head.split('ID = {}')[1].split("for nm, L in")[0]
g3 = run(h); fr, al, des, STM, HYP, var = g3['frag'], g3['al'], g3['des'], g3['STM'], g3['HYP'], g3['var']
def name(x):
    m = {}; return tuple(m.setdefault(t, f'v{len(m)}') if t in var else t for y in sorted(HYP[x], key=len) + [STM[x]] for t in y)
print(f'정의까지 넣은 명제 논리 (공리와 정의 {len(base)}개): 정리 {len(fr)}, 문장이 다른 것 {len({name(x) for x in fr})}')
for th in (7, 20, 50, 100, 200):
    L = [x for x in fr if not des[x] and al[x] > th]; print(f'  혼자 > {th}: 잎 {len(L)}, 문장이 같은 것을 하나로 {len({name(x) for x in L})}, 그중 전제 없는 것 {len({name(x) for x in L if not HYP[x]})}')
