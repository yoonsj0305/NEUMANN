"""관문 0: 자료 읽기. 내려받은 파일은 실행하지 않고 해석만 한다(ast). 계의 이름이나 식은 어디에도 출력하지 않는다.
계 = (출처, 열쇠, [식마다 항의 집합]). 항 = (자기 변수의 차수, 나머지 변수들의 차수...). 계수, 변수 이름, 크기는 버린다.
주의: 원점의 이동은 없애지 않는다. 그래서 겹침을 덜 잡고, 남는 계의 수는 실제보다 많게 나온다(상한)."""
import ast, glob, itertools, json, collections
class No(Exception): pass
def add(a, b, s=1):
    r = dict(a)
    for m, c in b.items(): r[m] = r.get(m, 0.) + s*c
    return r
def mul(a, b):
    r = {}
    for m, c in a.items():
        for n, d in b.items():
            k = tuple(x+y for x, y in zip(m, n)); r[k] = r.get(k, 0.) + c*d
    return r
def poly(e, env, n):
    z = (0,)*n
    if isinstance(e, ast.Constant) and isinstance(e.value, (int, float)): return {z: float(e.value)}
    if isinstance(e, ast.Name):
        if e.id not in env: raise No('이름')
        return env[e.id]
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, (ast.USub, ast.UAdd)):
        a = poly(e.operand, env, n); return a if isinstance(e.op, ast.UAdd) else {m: -c for m, c in a.items()}
    if isinstance(e, ast.BinOp):
        a, b = poly(e.left, env, n), poly(e.right, env, n); k = b.get(z, 0.) if all(m == z or c == 0 for m, c in b.items()) else None
        if isinstance(e.op, ast.Add): return add(a, b)
        if isinstance(e.op, ast.Sub): return add(a, b, -1)
        if isinstance(e.op, ast.Mult): return mul(a, b)
        if isinstance(e.op, ast.Div):
            if not k: raise No('나눗셈')
            return {m: c/k for m, c in a.items()}
        if isinstance(e.op, ast.Pow):
            if k is None: raise No('거듭제곱')
            if all(m == z for m in a): return {z: a.get(z, 0.)**k}
            if k != int(k) or k < 0 or k > 8: raise No('거듭제곱')
            r = {z: 1.}
            for _ in range(int(k)): r = mul(r, a)
            return r
    raise No('함수')
def tidy(R):
    """0인 항을 지우고, 변하지 않는 변수는 상수로 보아 없앤다"""
    while True:
        R = [{m: c for m, c in p.items() if abs(c) > 1e-12*max([abs(x) for x in p.values()] + [1e-300])} for p in R]; R = [{m: c for m, c in p.items() if c} for p in R]
        dead = [i for i, p in enumerate(R) if not p]
        if not dead: break
        keep = [i for i in range(len(R)) if i not in dead]; Q = []
        for i in keep:
            q = {}
            for m, c in R[i].items(): k = tuple(m[j] for j in keep); q[k] = q.get(k, 0.) + c
            Q.append(q)
        R = Q
        if not R: break
    n = len(R); return [frozenset((m[i],) + tuple(m[j] for j in range(n) if j != i) for m in R[i]) for i in range(n)], [frozenset(p) for p in R]
def system(src, key, V, exprs, env0):
    n = len(V); env = {v: {(0,)*n: float(c)} for v, c in env0.items()}
    env.update({v: {tuple(int(i == j) for j in range(n)): 1.} for i, v in enumerate(V)})
    L, W = tidy([poly(ast.parse(x.replace('^', '**').strip(), mode='eval').body if isinstance(x, str) else x, env, n) for x in exprs])
    return (src, key, L, W)
def dysts(root, why):
    meta = json.load(open(root + '/dysts/data/chaotic_attractors.json')); S = []
    for c in ast.parse(open(root + '/dysts/flows.py').read()).body:
        f = [x for x in getattr(c, 'body', []) if isinstance(x, ast.FunctionDef) and x.name == '_rhs'] if isinstance(c, ast.ClassDef) else []
        if not f or c.name not in meta: continue
        f = f[0]; a = [x.arg for x in f.args.args]
        if 't' not in a: continue
        k = a.index('t'); V = a[:k]; n = len(V); P = meta[c.name].get('parameters') or {}; P = json.loads(P) if isinstance(P, str) else P
        try:
            env = {p: {(0,)*n: float(P[p])} for p in a[k+1:]}; env.update({v: {tuple(int(i == j) for j in range(n)): 1.} for i, v in enumerate(V)}); out = None
            for s in f.body:
                if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name): env[s.targets[0].id] = poly(s.value, env, n)
                elif isinstance(s, ast.Return): out = [poly(e, env, n) for e in s.value.elts]
                elif not isinstance(s, ast.Expr): raise No('문장')
            if not out or len(out) != n: raise No('모양')
            L, W = tidy(out); S.append(('dysts', c.name, L, W))
        except (No, TypeError, KeyError, AttributeError) as e: why['dysts 다항식 아님/못 읽음'] += 1
    return S
def bio(root, why):
    S = []
    for f in sorted(glob.glob(root + '/SysBio-SR-KineSelect/Dataset/SysBioSR/**/equation.json', recursive=True)):
        j = json.load(open(f)); part = f.split('/')[-4] if f.split('/')[-3] not in ('main', 'challenge', 'stress') else f.split('/')[-3]
        try:
            S.append(system('bio', f.split('/')[-2], [f'x_{i}' for i in range(j['dim'])], j['substituted'][0], {}))
            why['생물 ' + part + ' 다항식'] += 1
        except (No, SyntaxError, ValueError, OverflowError) as e: why['생물 ' + part + ' 다항식 아님/못 읽음'] += 1
    return S
def record(d):
    """필요한 네 칸만 읽는다. 상수는 2/3처럼 적힌 것도 있다"""
    num = lambda v: [num(x) for x in v.elts] if isinstance(v, (ast.List, ast.Tuple)) else poly(v, {}, 0).get((), 0.)
    return {k.value: (num(v) if k.value == 'consts' else ast.literal_eval(v)) for k, v in zip(d.keys, d.values) if k.value in ('id', 'eq', 'dim', 'consts')}
def book(root, why):
    S = []
    for a in ast.parse(open(root + '/ODEBench/odebench/strogatz_equations.py').read()).body:
        if isinstance(a, ast.Assign) and getattr(a.targets[0], 'id', '') == 'equations':
            for e in map(record, a.value.elts):
                try: S.append(system('book', str(e['id']), [f'x_{i}' for i in range(e['dim'])], e['eq'].split('|'), {f'c_{i}': c for i, c in enumerate(e['consts'][0])})); why['책 다항식'] += 1
                except (No, SyntaxError, ValueError, OverflowError): why['책 다항식 아님/못 읽음'] += 1
    return S
def fit_for_use(S, why):
    o = []
    for s in S:
        n = len(s[2])
        if n < 2: why[s[0] + ' 변수가 둘보다 적음'] += 1
        elif n > 5: why[s[0] + ' 변수가 다섯보다 많음'] += 1
        else: o.append(s)
    return o
# 겹침 -------------------------------------------------------------------------------------------------
def canon(l):
    """식 한 줄: 다른 변수의 이름과 쓰지 않는 변수를 없앤 꼴"""
    l = list(l); n = len(l[0]); u = [j for j in range(1, n) if any(m[j] for m in l)]
    return min(tuple(sorted((m[0],) + tuple(m[j] for j in q) for m in l)) for q in itertools.permutations(u))
def apart(x, y):
    """두 줄이 가장 비슷하게 겹칠 때 다른 항의 수 (변수 이름은 자유)"""
    k = max(len(x[0]), len(y[0])); pad = lambda l: [m + (0,)*(k - len(m)) for m in l]; X, Y = pad(x), set(pad(y))
    return min(len({(m[0],) + tuple(m[1 + j] for j in q) for m in X} ^ Y) for q in itertools.permutations(range(k - 1)))
def apart_sys(a, b):
    A, B = a[3], b[3]
    if len(A) != len(B): return 99
    n = len(A); return min(sum(len({tuple(m[q[j]] for j in range(n)) for m in A[q[i]]} ^ B[i]) for i in range(n)) for q in itertools.permutations(range(n)))
_c = {}
def far(x, y):
    if abs(len(x) - len(y)) > 1: return True
    k = (x, y)
    if k not in _c: _c[k] = apart(x, y) > 1
    return _c[k]
def new_line(x, known): return len(x) >= 3 and all(far(x, y) for y in known)
