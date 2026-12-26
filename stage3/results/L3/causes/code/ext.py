"""External evaluation problems of ABS (used data): is there a term of the PRESENT language that generates the sequence? Evaluator side: reads all known terms.
A witness is constructive: it is checked with nsub's semantics on the 30 values of the problem and with exact integers on every further listed term."""
import sys,json,re,os,random,itertools,collections as C
from fractions import Fraction
sys.path.insert(0,'/home/claude/d4/stage3')
import abs_enum as E, abs_lang as L
import numpy as np
D='/home/claude/d3/stage3/results/L3/abs/'; F=json.load(open(D+'fit.json')); T=json.load(open(D+'truth.json')); SEQ='/home/claude/ver/oeis/seq/'
P=(1<<61)-1; ONE=('div','x','x')
def text(a):
    s=open(f'{SEQ}{a[:4]}/{a}.seq',encoding='utf-8',errors='replace').read(); g=lambda k:re.findall(rf'^%{k} {a} ?(.*)$',s,re.M)
    v=[int(x) for l in g('S')+g('T')+g('U') for x in l.replace(' ','').split(',') if x not in('','-')]; return v,(g('N') or [''])[0],(g('K') or [''])[0],' '.join(g('F'))
# ---------- constants and multiples as short chains (upper bound on operations)
CH={1:()}
def chains(limit=4000):
    fr=[1]
    for _ in range(14):
        nx=[]
        for c in fr:
            for op,d in (('dbl',2*c),('inc',c+1),('dec',c-1)):
                if 0<d<=limit and d not in CH: CH[d]=CH[c]+(op,); nx.append(d)
        fr=nx
chains()
def times(c,q):
    """c*q for a term q"""
    if c not in CH: return None
    t=q
    for o in CH[c]: t=('dbl',t) if o=='dbl' else ('add',t,q) if o=='inc' else ('sub',t,q)
    return t
def const(c):
    t=ONE
    for o in CH.get(c,(None,)):
        if o is None: return None
        t=(o,t)
    return t
MON={'1':None,'x':'x','xx':('sq','x'),'xxx':('mul','x',('sq','x')),'xxxx':('sq',('sq','x')),'r1':'r1','r2':'r2','r3':'r3','xr1':('mul','x','r1'),'xr2':('mul','x','r2'),'xr3':('mul','x','r3'),'xxr1':('mul',('sq','x'),'r1'),'xxr2':('mul',('sq','x'),'r2'),
     'r1r1':('sq','r1'),'r1r2':('mul','r1','r2'),'r2r2':('sq','r2'),'r1r3':('mul','r1','r3')}
DEN={'1':None,'x':'x','xx':('sq','x'),'r1':'r1','r2':'r2','r3':'r3'}
def mv(m,x,a,b,c): return {'1':1,'x':x,'xx':x*x,'xxx':x**3,'xxxx':x**4,'r1':a,'r2':b,'r3':c,'xr1':x*a,'xr2':x*b,'xr3':x*c,'xxr1':x*x*a,'xxr2':x*x*b,'r1r1':a*a,'r1r2':a*b,'r2r2':b*b,'r1r3':a*c}[m]
def lin(parts):
    """sum of c*monomial with positive integers"""
    out=None
    for m,c in parts:
        t=const(c) if MON.get(m,0) is None and m=='1' else times(c,MON[m])
        if t is None: return None
        out=t if out is None else ('add',out,t)
    return out
def null(M):
    M=[r[:] for r in M]; n=len(M[0]); piv=[]; r=0
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]%P),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r]; iv=pow(M[r][c],P-2,P); M[r]=[v*iv%P for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c]; M[i]=[(u-f*v)%P for u,v in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==len(M): break
    free=[c for c in range(n) if c not in piv]; B=[]
    for f in free:
        v=[0]*n; v[f]=1
        for i,c in enumerate(piv): v[c]=-M[i][f]%P
        B.append(v)
    return B
def rat(a):
    r0,r1,s0,s1=P,a%P,0,1
    while r1*r1*2>P: q=r0//r1; r0,r1,s0,s1=r1,r0-q*r1,s1,s0-q*s1
    return Fraction(r1,s1) if s1 and abs(s1)<2**30 else None
def order(v):
    """shortest linear recurrence mod P (Berlekamp-Massey), or None if not confirmed by at least 4 further terms"""
    Cc,B,Lg,m,b=[1],[1],0,1,1
    for i in range(len(v)):
        d=sum(Cc[j]*v[i-j] for j in range(min(len(Cc),i+1)))%P if True else 0
        if d==0: m+=1; continue
        t=Cc[:]; k=d*pow(b,P-2,P)%P; Cc=Cc+[0]*(len(B)+m-len(Cc))
        for j,x in enumerate(B): Cc[j+m]=(Cc[j+m]-k*x)%P
        if 2*Lg<=i: Lg,B,b,m=i+1-Lg,t,d,1
        else: m+=1
    return Lg if 2*Lg+4<=len(v) else None
def check(t,y,off,start,upto):
    try: return all(E.ev(t,{'x':off+n,'r1':y[n-1],'r2':y[n-2],'r3':y[n-3]})==y[n] for n in range(start,upto))
    except TypeError: return False
def exact(coefs,y,off,start):
    """relation holds with exact integers on every listed term"""
    return all(sum(c*(mv(m,off+n,y[n-1],y[n-2],y[n-3]) if not m.startswith('y') else y[n]*mv(m[1:],off+n,y[n-1],y[n-2],y[n-3])) for m,c in coefs)==0 for n in range(start,len(y)))
def relation(y,off,start):
    fe=list(MON)+['y'+d for d in DEN]; rows=[[ (mv(m,off+n,y[n-1],y[n-2],y[n-3]) if m[0]!='y' else y[n]*mv(m[1:],off+n,y[n-1],y[n-2],y[n-3]))%P for m in fe] for n in range(start,len(y))]
    best=[]
    # nested feature sets: small ones first, so the overdetermination is large
    for name,S in (('linear',['1','x','r1','r2','r3','y1']),('polynomial',['1','x','xx','xxx','xxxx','r1','r2','y1']),('x-coefficients',['1','x','xx','r1','r2','r3','xr1','xr2','xr3','y1','yx']),('x2-coefficients',['1','x','r1','r2','xr1','xr2','xxr1','xxr2','y1','yx','yxx']),('quadratic',['1','r1','r2','r1r1','r1r2','r2r2','r1r3','y1','yr1','yr2','yr3']),('x-quadratic',['1','x','xx','r1','r1r1','xr1','y1','yx','yr1'])):
        I=[fe.index(s) for s in S]
        if len(rows)<len(S)+6: continue
        B=null([[r[i] for i in I] for r in rows])
        if not B: continue
        if len(B)>4: continue
        cand=B[:] if len(B)==1 else []
        if len(B)>1:                                      # make as many coordinates zero as the freedom allows
            for z in itertools.combinations(range(len(S)),len(B)-1):
                N=null([[b[i] for b in B] for i in z])
                if len(N)==1: cand.append([sum(c*b[i] for c,b in zip(N[0],B))%P for i in range(len(S))])
        for v in cand:
            k=next((i for i,m in enumerate(S) if m[0]=='y' and v[i]),None)
            if k is None: continue
            iv=pow(v[k],P-2,P); q=[rat(a*iv%P) for a in v]
            if None in q: continue
            l=1
            for a in q: l=l*a.denominator//np.gcd(l,a.denominator).item() if l<2**40 else l
            co=[(m,int(a*l)) for m,a in zip(S,q) if a]
            if max(abs(c) for _,c in co)<4000 and exact(co,y,off,start): best.append((name,co))
        if best: break
    return best
def build(co,y,off,start):
    den=[(m[1:],c) for m,c in co if m[0]=='y']; num=[(m,-c) for m,c in co if m[0]!='y']; out=None
    for s in (1,-1):
        if any(sum(s*c*mv(m,off+n,y[n-1],y[n-2],y[n-3]) for m,c in den)<=0 for n in range(start,min(30,len(y)))): continue
        p,q=[(m,s*c) for m,c in num if s*c>0],[(m,-s*c) for m,c in num if s*c<0]; dp,dq=[(m,s*c) for m,c in den if s*c>0],[(m,-s*c) for m,c in den if s*c<0]
        if not p: continue
        a=lin(p); b=lin(q) if q else None; t=a if not q else (('sub',a,b) if a and b else None); d=lin(dp); e=lin(dq) if dq else None; d=d if not dq else (('sub',d,e) if d and e else None)
        if t is None or d is None: continue
        if not(len(den)==1 and den[0][0]=='1' and abs(den[0][1])==1): t=('div',t,d)
        if check(t,y,off,start,30): out=t
    return out
def floors(y,off,start):
    n=np.arange(start,len(y)); Y=np.array([y[i] for i in n],dtype=object); 
    if max(y)>10**12: return None
    Y=Y.astype(np.int64); X=(off+n).astype(np.int64); r1=np.array([y[i-1] for i in n],dtype=np.int64); best=None
    for kind,A,B in (('x2',X*X,X),('r1x',r1,X)):
        for m in range(1,25):
            for a in range(0,13):
                q=a*A
                for b in range(-12,13):
                    z=q+b*B; lo=(m*Y-z).max(); hi=(m*Y+m-1-z).min()
                    if lo<=hi:
                        c=0 if lo<=0<=hi else int(lo) if abs(lo)<abs(hi) else int(hi); p=[(u,v) for u,v in ((('xx' if kind=='x2' else 'r1'),a),('x',b),('1',c)) if v>0]; g=[(u,-v) for u,v in ((('xx' if kind=='x2' else 'r1'),a),('x',b),('1',c)) if v<0]
                        if not p: continue
                        s=lin(p); g_=lin(g) if g else None
                        if s is None or (g and g_ is None): continue
                        t=s if not g else ('sub',s,g_); k=const(m)
                        if m>1: 
                            if k is None: continue
                            t=('half',t) if m==2 else ('div',t,k)
                        if check(t,y,off,start,30) and (best is None or L.ops(t)<L.ops(best)): best=t
    if best is None and max(y)<24:
        for m in range(max(y)+1,25):
            for a in range(0,min(m,13)):
                for b in range(0,min(m,13)):
                    d=(Y-(a*X+b*r1))%m
                    if (d==d[0]).all():
                        p=[(u,v) for u,v in (('x',a),('r1',b),('1',int(d[0]))) if v]
                        if not p: continue
                        s=lin(p); t=('mod',s,const(m))
                        if check(t,y,off,start,30) and (best is None or L.ops(t)<L.ops(best)): best=t
    return best
def analyse(o,judged):
    a=o['id']; v,name,kw,form=text(a); w=o['fit']+judged; i0=next((i for i in range(4) if v[i:i+30]==w[:len(v[i:i+30])] and len(v)-i>=26),None); full=v[i0:] if i0 is not None and len(v)-i0>=30 else w
    full=[x for x in full][:60]
    if min(full)<0: full=w
    r={'id':a,'name':name,'kw':kw,'terms':len(full),'order':order([x%P for x in full]),'witness':None}
    y=full; best=None
    for j in range(3):
        if j: y=[b-c for c,b in zip(y,y[1:])]
        if min(y)<0 or len(y)<24: break
        off=o['offset']+j; st=3; Y30=30-j
        def fin(t,src):
            nonlocal best
            if t is None: return
            try: ok=all(E.ev(t,{'x':off+n,'r1':y[n-1],'r2':y[n-2],'r3':y[n-3]})==y[n] for n in range(st,Y30))
            except TypeError: ok=False
            if ok and (best is None or L.ops(t)+j<best[0]): best=(L.ops(t)+j,j,src,t)
        # `check` inside looks at n<30 of its own list: give it a list cut to the problem's values
        global check; c0=check
        check=lambda t,yy,of,s,u:c0(t,yy,of,s,Y30)
        for nm,co in relation(y,off,st):
            fin(build(co,y,off,st),nm)
        fin(floors(y,off,st),'floor or mod'); check=c0
    if best: r['witness']={'ops':best[0],'layer':best[1],'kind':best[2],'term':best[3]}
    return r
if __name__=='__main__':
    import multiprocessing as mp
    J=[(o,T[g]['problems'][o['id']]['judged']) for g in ('E1','E2','E3','E4','E5') for o in F[g]['eval']+F[g]['learn']]
    with mp.Pool(2) as p: R=p.starmap(analyse,J,chunksize=4)
    json.dump(R,open('out/ext_witness.json','w')); print(len(R),'witness',sum(r['witness'] is not None for r in R),'order known',sum(r['order'] is not None for r in R))
