import sys,json,collections,math,gzip,statistics as st
sys.path.insert(0,"."); import b8; X=b8.X; Q=b8.Q; P=(1<<61)-1
S=json.load(open("strata.json")); D=json.load(open("replace.json")); f=json.load(open(Q.B+"sep/sep_fit.json")); W={o["id"]:s for s in f for o in f[s]}; Z={a:o for a,o,g in []}
c=collections.Counter((W[a][:3],k[:2]) for k in S for a in S[k]); print("strata by stream type",dict(c))
def bm(s):
    C=[1];B=[1];L=0;m=1;b=1
    for n in range(len(s)):
        d=s[n]%P
        for i in range(1,L+1): d=(d+(C[i] if i<len(C) else 0)*s[n-i])%P
        if d==0: m+=1; continue
        T=C[:]; k=d*pow(b,P-2,P)%P; C+=[0]*(len(B)+m-len(C))
        for i,x in enumerate(B): C[i+m]=(C[i+m]-k*x)%P
        if 2*L<=n: L=n+1-L;B=T;b=d;m=1
        else: m+=1
    return L,[(-x)%P for x in C[1:L+1]]+[0]*(L+1-len(C))
def known(a):
    v=b8.IT[a][2]; sh=v[:16]; best=None
    for sk in range(0,5):
        L,c=bm(sh[sk:])
        if 2*L<=len(sh)-sk-1 and (best is None or L<best[0]): best=(L,c,sk)
    if best is None: return None
    L,c,sk=best; y=[x%P for x in sh]
    for _ in range(14): y.append(sum(ci*y[-1-i] for i,ci in enumerate(c))%P)
    return y[16:]==[x%P for x in v[16:30]]
for k in S:
    r=[known(a) for a in S[k]]; print(k,len(r),"known linear method: right",sum(x is True for x in r),"wrong",sum(x is False for x in r))
A=[a for k in S if k.startswith("S1") for a in S[k]]; fk="engine 3 s, then formed"
fo={a for a in A if D[a][fk][0]}; kn={a for a in A if known(a)}; print("S1: formed",len(fo),"known method",len(kn),"formed only",len(fo-kn))
R=json.load(open("flat_s1.json")); rk=collections.Counter(next((x[0]+1 for x in g if x[2]>5 and x[1]),None) for a,o,g in R); print("S1: which table gave the answer",sorted((k,v) for k,v in rk.items() if k))
n=300
for p10,p01 in ((30/252,13/252),(24/252,13/252)):
    d=p10-p01; print("power of formed vs flat with",n,":",round(0.5*(1+math.erf((d*math.sqrt(n)-1.96*math.sqrt(p10+p01))/math.sqrt(p10+p01-d*d)/math.sqrt(2))),2))
