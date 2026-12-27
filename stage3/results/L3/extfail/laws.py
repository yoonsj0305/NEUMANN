"""Analysis tool (evaluator side; never used by an engine). For every external problem: which known family does its law belong to?
All listed terms are used (not only the 30 of the test). Exact arithmetic mod a prime, then integer check.
C-finite: a(n) = sum c_i a(n-i), order L, with at least 6 terms beyond the 2L that determine it.
P-recursive: sum p_i(n) a(n-i) = 0, order r<=4, degree d<=4, with at least 6 terms beyond the unknowns."""
from paths import *
import re, os, json, gzip, sys
from fractions import Fraction
P=(1<<61)-1; SRC=OEIS
def entry(a):
    t=open(f'{SRC}/{a[:4]}/{a}.seq',encoding='utf-8',errors='replace').read()
    v=[int(x) for x in "".join(re.findall(r"^%[STU] \S+ (.*)$",t,re.M)).replace(" ","").strip(",").split(",") if x]
    return {'v':v,'off':int(re.findall(r"^%O \S+ (-?\d+)",t,re.M)[0]),'N':(re.findall(r"^%N \S+ (.*)$",t,re.M) or [""])[0],'K':(re.findall(r"^%K \S+ (.*)$",t,re.M) or [""])[0].split(','),
            'F':re.findall(r"^%F \S+ (.*)$",t,re.M),'sig':(re.findall(r"signature \(([-\d, ]+)\)",t) or [None])[0],'t':t}
def bm(s):
    C=[1];B=[1];L=0;m=1;b=1
    for n in range(len(s)):
        d=s[n]%P
        for i in range(1,L+1): d=(d+C[i]*s[n-i])%P if i<len(C) else d
        if d==0: m+=1; continue
        T=C[:]; k=d*pow(b,P-2,P)%P; C+= [0]*(len(B)+m-len(C))
        for i,x in enumerate(B): C[i+m]=(C[i+m]-k*x)%P
        if 2*L<=n: L=n+1-L;B=T;b=d;m=1
        else: m+=1
    return L,[(-c)%P for c in C[1:L+1]]+[0]*(L-len(C)+1)
def rat(x):                                       # small rational from its residue
    r0,r1,s0,s1=P,x,0,1
    while r1*r1*2>P: q=r0//r1; r0,r1,s0,s1=r1,r0-q*r1,s1,s0-q*s1
    if s1<0: r1,s1=-r1,-s1
    return Fraction(r1,s1)
def cfinite(v,skipmax=4):
    """(order, coefficients, terms skipped at the start) or None"""
    for sk in range(skipmax+1):
        w=v[sk:]; L,c=bm([x%P for x in w])
        if 2*L+6<=len(w):
            c=[rat(x) for x in c]
            if all(w[n]==sum(ci*w[n-1-i] for i,ci in enumerate(c)) for n in range(L,len(w))): return L,c,sk
    return None
def rank_null(M,cols):
    M=[r[:] for r in M]; piv=[]; r=0
    for c in range(cols):
        p=next((i for i in range(r,len(M)) if M[i][c]%P),None)
        if p is None: continue
        M[r],M[p]=M[p],M[r]; iv=pow(M[r][c],P-2,P); M[r]=[x*iv%P for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c]; M[i]=[(x-f*y)%P for x,y in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==len(M): break
    return piv
def precursive(v,off):
    for tot in range(1,16):
        for r in range(0,5):
            for d in range(0,5):
                u=(r+1)*(d+1)
                if u!=tot+1 or len(v)-r<u+6: continue
                for const in (0,1):
                    cols=u+const*(d+1) if const else u
                    if len(v)-r<cols+6: continue
                    M=[[pow(off+n,e,P)*(v[n-i] if i<=r else 1)%P for i in range(r+1+const) for e in range(d+1)] for n in range(r,len(v))]
                    if len(rank_null(M,cols))<cols and any(v[-10:]): return r,d,const
    return None
if __name__=='__main__':
    f=json.load(gzip.open(L3+'abs/fit.json.gz')); out={}
    for g in f:
        if g[0]!='E': continue
        for k in ('learn','eval'):
            for o in f[g][k]:
                e=entry(o['id']); c=cfinite(e['v']); p=None
                if c is None: p=precursive(e['v'],e['off'])
                out[o['id']]={'g':g,'side':k,'terms':len(e['v']),'N':e['N'],'K':e['K'],'sig':e['sig'],'cfin':[c[0],[str(x) for x in c[1]],c[2]] if c else None,'prec':p}
    json.dump(out,open(HERE+'/laws.json','w'))
