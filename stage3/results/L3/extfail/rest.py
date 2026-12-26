"""What the laws outside linear recurrences ask for (rough, from the OEIS name and keywords; first rule that matches), and the ceiling of one human
template: 'a linear recurrence of any order with coefficients computed from the 16 shown terms'."""
from paths import *
import json,re,collections,gzip; from solved import *; from laws import cfinite,entry,bm,rat
X=load('laws.json'); ev=[a for a in X if X[a]['side']=='eval']; fit=json.load(gzip.open(B+'fit.json.gz'))
R=[('세포 자동자·격자 성장',r'cellular automaton|Rule \d+|neighborhood'),('소수·약수·정수론 함수',r'\bprimes?\b|semiprime|divisor|sigma\(|\bphi\(|totient|gcd|GCD|coprime|squarefree|perfect power|sum of (2|two) squares|quadratic residue|Goldbach|factor|mod(ulo)? '),
('자릿수·진법',r'\bbase[- ]|digit|binary|decimal|palindrom|ternary'),('무리수·초월수의 근사(바닥, 올림)',r'floor|ceiling|sqrt|golden|\bPi\b|\be\b\)?|Beatty|integer k (such|that)|nearest'),
('분할·부분집합·경로 세기',r'partition|compositions|subsets?|paths?|excursions|walks|words|permutations|trees|graphs?|matri(x|ces)|arrays|ways'),
('생성함수·합성곱',r'Expansion|G\.f|g\.f\.|Convolution|convolution|Product_|Sum_|transform|binomial'),
('다른 수열의 차분·부분합·위치·여집합',r'A\d{6}|Partial sums|First differences|Complement|complementary|Run lengths|Lengths|Inventory|positions?'),
('좌표열·기하',r'Coordination|tiling|triangles?|polygon|points')]
def why(n):
    for k,p in R:
        if re.search(p,n): return k
    return '그 밖'
o=[a for a in ev if not X[a]['cfin']]; c=collections.defaultdict(lambda:[0,0])
for a in o: c[why(X[a]['N'])][0]+=1; c[why(X[a]['N'])][1]+=a in RES
for k,v in sorted(c.items(),key=lambda z:-z[1][0]): print(k,v)
O={x['id']:x for g in fit if g[0]=='E' for x in fit[g]['eval']}
for m in (1,2,3,4):
    ok=bad=0; new=0
    for a in ev:
        v=O[a]['fit']; L,q=bm([z%((1<<61)-1) for z in v])
        if 2*L+m>16: continue
        q=[rat(z) for z in q]
        if any(z.denominator!=1 for z in q) or any(v[n]!=sum(ci*v[n-1-i] for i,ci in enumerate(q)) for n in range(L,16)): continue
        w=list(v)
        for _ in range(14): w.append(int(sum(ci*w[-1-i] for i,ci in enumerate(q))))
        g=X[a]['g']; r=w[16:]==tr[g]['problems'][a]['judged']; ok+=r; bad+=not r; new+=r and a not in RES
    print(f'one human template, at least {m} shown terms to check it: right {ok}, wrong {bad}, new against the engine {new}')
