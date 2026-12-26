"""hidden.py의 두 가지 확인: 다항식이 아니라고 뺀 계가 정말 그런가, B의 나누는 수가 얼마나 단순한가."""
import sys, io, contextlib, collections, sympy as sp
src = open("hidden.py").read().replace("out['다항식이 아님'] += 1; continue", "out['다항식이 아님'] += 1; NPOLY.append((X, r)); continue")
NPOLY = []; g = {'NPOLY': NPOLY, '__name__': 'x'}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, 'h', 'exec'), g)
k = collections.Counter()
for X, r in NPOLY:
    fs = set()
    for e in r:
        for a in sp.preorder_traversal(e):
            if a.is_Function: fs.add(type(a).__name__)
            elif a.is_Pow and a.free_symbols & set(X) and not (a.exp.is_Integer and a.exp > 0): fs.add('나눗셈' if a.exp.is_Integer else '분수 거듭제곱')
    k['함수(삼각, 지수, 절댓값 등)' if any(f.isascii() for f in fs) else ('/'.join(sorted(fs)) or '까닭 모름')] += 1
print('다항식이 아닌 계', len(NPOLY), dict(k)); print('이름이 LogNormal류로 시작 숫자만 다른 계 없음 확인용: 다항식 계 이름 앞 6자의 종류', len({n[:6] for n, _, _ in g['S']}), '/', len(g['S']))
b = collections.Counter()
for n, X, r in g['S']:
    for h, xh in enumerate(X):
        d = [sp.expand(sp.diff(r[i], xh)) for i in range(len(X)) if i != h]
        if any(e != 0 and e.is_number for e in d): continue
        q = [e for e in d if e != 0 and xh not in e.free_symbols]
        if q: b['관측 변수 하나의 배수' if any(len(sp.Add.make_args(e)) == 1 and sp.Poly(e, *X).total_degree() == 1 for e in q) else '그보다 복잡'] += 1
print('B의 나누는 수', dict(b))
