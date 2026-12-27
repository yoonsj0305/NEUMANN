"""공개 회로의 모듈 계층. 합성기를 돌리지 않는다. python3 circuits.py <저장소들의 폴더> > circuits.txt
조각 = 모듈 본문의 문장(세미콜론). 시험용 파일은 뺀다. 이름이 같은 모듈은 한 번만 센다. 매개변수로 펼쳐진 되풀이는 세지 않으므로 적게 잡힌다."""
import sys, re, os, collections, subprocess
R = sys.argv[1]; M = {}; KEY = {'if','for','case','begin','assign','always','always_ff','always_comb','else','module','function','task','assert','cover','assume','initial','generate','return','while','repeat','casez','casex','unique','priority','typedef','import','package','endcase','posedge','negedge','or','and','not','wire','reg','logic','input','output','parameter','localparam','property','sequence','disable','iff'}
for repo in sorted(os.listdir(R)):
    for f in [f'{R}/{repo}/{x}' for x in subprocess.run(['git', '-C', f'{R}/{repo}', 'ls-files'], capture_output=True, text=True).stdout.splitlines()]:      # 폴더 안의 순환 링크를 피한다
        if not f.endswith(('.v', '.sv')) or re.search(r'(^|/)(tb|test|tests|dv|verif|bench|sim|formal|example|fpga|vendor.*/dv)[^/]*/|_tb\.|test_', f[len(R):]) or not os.path.isfile(f) or os.path.getsize(f) > 400000: continue
        s = open(f, errors='ignore').read(); s = re.sub(r'/\*.*?\*/|//[^\n]*|"[^"\n]*"', ' ', s, flags=re.S)
        for m in re.finditer(r'\bmodule\s+(?:automatic\s+)?(\w+)(.*?)\bendmodule\b', s, re.S):
            if m[1] not in M: M[m[1]] = (repo, m[2])
P = {}
for n, (repo, b) in M.items():
    t = re.findall(r'\w+|[^\w\s]', b) + ['', '']                     # 다른 모듈의 이름 뒤에 '#' 또는 '이름 (' 이 오면 그 모듈을 부른 것
    c = {x for x, y, z in zip(t, t[1:], t[2:]) if x in M and x != n and x not in KEY and (y == '#' or (y[:1].isalpha() or y[:1] == '_') and z in ('(', '['))}
    P[n] = (repo, max(1, b.count(';')), c)
dep = {}; clo = {}
def close(n, path=()):
    if n in clo: return clo[n]
    if n in path: return set()
    s = {n}
    for c in P[n][2]: s |= close(c, path + (n,))
    clo[n] = s; return s
def depth(n, path=()):
    if n in path: return 0
    if n not in dep: dep[n] = 1 + max([depth(c, path + (n,)) for c in P[n][2]] or [0])
    return dep[n]
md = lambda v: sorted(v)[len(v)//2]; pc = lambda v, p: sorted(v)[int(p*(len(v)-1))]
users = collections.defaultdict(set); [users[c].add(n) for n in P for c in P[n][2]]
def rep(name, L):
    own = {n: P[n][1] for n in L}; al = {n: sum(P[c][1] for c in close(n)) for n in L}; d = [depth(n) for n in L]; big = [n for n in L if P[n][2]]
    print(f'{name}: 모듈 {len(L)} | 깊이 중앙값 {md(d)}, 가장 깊음 {max(d)}, 3 이상 {100*sum(x > 2 for x in d)/len(L):.0f}% | 자기 문장 중앙값 {md(list(own.values()))} | 아래 모듈까지 모두 {md(list(al.values()))}, 90% {pc(list(al.values()), .9)} | 자기 것이 전체의 1/4 이하인 모듈 {100*sum(4*own[n] <= al[n] for n in L)/len(L):.0f}% | 두 곳 이상에서 쓰임 {100*sum(len(users[n]) > 1 for n in L)/len(L):.0f}%')
rep('모두', list(P))
for r in sorted({v[0] for v in P.values()}): rep('  ' + r, [n for n in P if P[n][0] == r])
x = sum(P[n][0] != P[u][0] for n in P for u in users[n]); print('저장소를 넘는 부름 %d / 전체 %d' % (x, sum(map(len, users.values()))))
