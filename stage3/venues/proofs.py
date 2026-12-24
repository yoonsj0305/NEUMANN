"""Metamath set.mm의 구조. 증명기를 돌리지 않는다. python3 proofs.py <set.mm> > proofs.txt
조각 = 추론 한 번(|- 로 끝나는 걸음). 문장을 만드는 걸음은 세지 않는다. 같은 정리를 같은 전제에 쓴 것은 한 번이다(가장 일반적인 결론으로 본다).
1부: 라이브러리 전체. 정리 이름 단위.   2부: 공리까지 풀어 쓴 증명. 앞부분만(조각의 수 상한까지)."""
import sys, re, collections, random, time
t0 = time.time(); src = open(sys.argv[1], encoding='utf-8').read(); src = re.sub(r'\$\(.*?\$\)', ' ', src, flags=re.S); tok = src.split(); del src
A = {}; order = []; scope = [[]]; var = set(); typ = {}; i = 0; n = len(tok); lab = None
def active(): return [h for s in scope for h in s]
def decode(p, mand):
    if p[0] != '(': return [('L', x) for x in p]
    j = p.index(')'); L = p[1:j]; s = ''.join(p[j+1:]); o = []; v = 0
    for ch in s:
        if ch == 'Z': o.append(('Z', 0)); continue
        if ch == '?': return None
        if 'A' <= ch <= 'T':
            k = v*20 + ord(ch) - 65; v = 0
            o.append(('L', mand[k]) if k < len(mand) else ('L', L[k-len(mand)]) if k < len(mand) + len(L) else ('S', k - len(mand) - len(L)))
        else: v = v*5 + ord(ch) - 84
    return o
def local(steps, hy):
    """증명의 추론만 남긴 그래프: 마디 = ('h', 전제 번호) 또는 (이름, 자식들)"""
    st = []; sv = []; N = {}; G = []
    def put(x):
        if x not in N: N[x] = len(G); G.append(x)
        return N[x]
    for k, x in steps:
        if k == 'Z': sv.append(st[-1])
        elif k == 'S': st.append(sv[x])
        elif x in hy: st.append(put(('h', hy[x])) if hy[x] is not None else None)
        else:
            kinds, logic = A[x][0], A[x][1]; m = len(kinds); a = st[len(st)-m:] if m else []; del st[len(st)-m:]
            st.append(put((x,) + tuple(c for c, q in zip(a, kinds) if q == 'e')) if logic else None)
    return G, st[-1]
while i < n:
    t = tok[i]
    if t == '${': scope.append([]); i += 1
    elif t == '$}': scope.pop(); i += 1
    elif t in ('$c', '$v', '$d'):
        j = tok.index('$.', i)
        if t == '$v': var.update(tok[i+1:j])
        i = j + 1
    elif t in ('$f', '$e', '$a', '$p'):
        j = tok.index('$.', i) if t != '$p' else tok.index('$=', i); st = tok[i+1:j]
        if t == '$f': scope[-1].append((lab, 'f', st[1])); i = j + 1; continue
        if t == '$e': scope[-1].append((lab, 'e', st)); i = j + 1; continue
        ac = active(); es = [h for h in ac if h[1] == 'e' ]; vs = {x for x in st if x in var} | {x for h in es for x in h[2] if x in var}; mand = [h for h in ac if h[1] == 'e' or h[2] in vs]
        kinds = tuple(h[1] if h[1] == 'f' or h[2][0] == '|-' else 'f' for h in mand); logic = st[0] == '|-'; G = None
        if t == '$p':
            k = tok.index('$.', j); 
            if logic:
                e = 0; hy = {}
                for h in ac: hy[h[0]] = None
                for h, q in zip(mand, kinds):
                    if q == 'e': hy[h[0]] = e; e += 1
                s = decode(tok[j+1:k], [h[0] for h in mand]); G = local(s, hy) if s else None
            j = k
        A[lab] = (kinds, logic, G, t); 
        if logic: order.append(lab)
        i = j + 1
    else: lab = t; i += 1
TH = [x for x in order if A[x][2]]; AX = [x for x in order if A[x][3] == '$a']; md = lambda v: sorted(v)[len(v)//2]; pc = lambda v, p: sorted(v)[int(p*(len(v)-1))]
print(f'읽음: 추론 문장 {len(order)} (공리와 정의 {len(AX)}, 증명된 정리 {len(TH)}), {time.time()-t0:.0f}초', flush=True)
own = {}; use = {}; dep = {}; users = collections.Counter(); pos = {x: k for k, x in enumerate(order)}
for x in TH:
    G, r = A[x][2]; own[x] = sum(g[0] != 'h' for g in G); use[x] = {g[0] for g in G if g[0] != 'h'}
    for u in use[x]: users[u] += 1
    dep[x] = 1 + max([dep.get(u, 0) for u in use[x]] or [0])
print(f'1부. 정리 하나의 증명 걸음: 중앙값 {md(list(own.values()))}, 90% {pc(list(own.values()), .9)} | 의존의 깊이: 중앙값 {md(list(dep.values()))}, 가장 깊음 {max(dep.values())} | 두 번 이상 쓰인 정리 {100*sum(users[x] > 1 for x in TH)/len(TH):.0f}%, 한 번도 안 쓰인 것 {100*sum(users[x] == 0 for x in TH)/len(TH):.0f}%')
r = random.Random(0); C = []
for x in r.sample(TH, 400):
    s = set(); q = [x]
    while q:
        y = q.pop()
        if y in s: continue
        s.add(y); q += [u for u in use.get(y, ()) if u not in s]
    C.append((sum(own.get(y, 0) for y in s), own[x], len(s)))
print(f'     무작위 정리 400개: 그 정리에 필요한 앞의 증명을 모두 더한 걸음 중앙값 {md([c[0] for c in C])}, 필요한 문장의 수 중앙값 {md([c[2] for c in C])}, 자기 증명의 걸음 중앙값 {md([c[1] for c in C])}', flush=True)
# 2부
ID = {}; KD = []; memo = {}
def put(x):
    if x not in ID: ID[x] = len(KD); KD.append(tuple(c for c in x[1:] if isinstance(c, int)))
    return ID[x]
def expand(x, args):
    k = (x, args)
    if k in memo: return memo[k]
    if not A[x][2]: v = put((x,) + args)
    else:
        G, rt = A[x][2]; m = [None]*len(G)
        for j, g in enumerate(G): m[j] = args[g[1]] if g[0] == 'h' else expand(g[0], tuple(m[c] for c in g[1:]))
        v = m[rt]
    memo[k] = v; return v
sys.setrecursionlimit(100000); CAP = int(sys.argv[2]) if len(sys.argv) > 2 else 6_000_000; root = {}
for x in TH:
    if len(KD) + len(memo) > CAP or time.time() - t0 > 330: break
    e = sum(q == 'e' for q in A[x][0]); root[x] = expand(x, tuple(put(('전제', f'{j}')) for j in range(e)))
D = [x for x in TH if x in root]
def needs(rt, known, cap=10**9):
    q = [rt] if rt not in known else []; s = set(q)
    while q and len(s) <= cap:
        for c in KD[q.pop()]:
            if c not in known and c not in s: s.add(c); q.append(c)
    return s
print(f'2부. 공리까지 풀어 쓴 앞의 정리 {len(D)}개 (서로 다른 조각 {len(KD)}), {time.time()-t0:.0f}초', flush=True)
def stream(name, L):
    known = set(); al = []; nw = []
    for x in L: al.append(len(needs(root[x], set(), 200000))); k = needs(root[x], known); nw.append(len(k)); known |= k
    N = len(L); m = N//5; big = [(a, b) for a, b in zip(al, nw) if a > 7]
    print(f'     {name}: {N}개 | 혼자 중앙값 {md(al)}, 90% {pc(al, .9)} | 이어서 중앙값 {md(nw)}, 90% {pc(nw, .9)} | 혼자 > 7인 {100*len(big)/N:.0f}%, 그중 이어서 1/4 이하 {100*sum(4*b <= a for a, b in big)/max(1, len(big)):.0f}% | 합의 비 {sum(al)/sum(nw):.1f}, 처음 1/5 {sum(al[:m])/max(1, sum(nw[:m])):.1f} → 끝 1/5 {sum(al[-m:])/max(1, sum(nw[-m:])):.1f} | 이어서 ≤ 7, ≤ 20인 문제 {100*sum(b <= 7 for b in nw)/N:.0f}%, {100*sum(b <= 20 for b in nw)/N:.0f}%', flush=True)
print('검산 id(항등): 조각', len(needs(root['id'], set())), '| 혼자 ≤ 7, ≤ 20, ≤ 50인 정리 %', [round(100*sum(len(needs(root[x], set(), k)) <= k for x in D)/len(D), 1) for k in (7, 20, 50)]) if 'id' in root else None
stream('순서대로 모두 (사람이 짠 순서)', D)
for f in (.1, .02):
    for sd in range(3): L = [x for x in D if random.Random(f'{sd}{f}{x}').random() < f]; stream(f'{100*f:.0f}%만 무작위로 (보조정리를 주지 않음) {sd}', L)
