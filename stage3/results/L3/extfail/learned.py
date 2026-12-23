"""The same offline question with templates the learner really has: the lag part (c1,c2,c3) of the linear laws among its own answers.
Only the 16 shown terms are used to accept an inner law (smallest first); the 14 judged terms then decide right or wrong."""
from paths import *
import json,gzip,collections,sys,random,ast
from cascade import *; from solved import *; from concepts import parse,tup,L as AL
os.chdir(HERE)
X=load('laws.json'); Wt=load('witness.json'); fit=json.load(gzip.open(B+'fit.json.gz')); S,seen=W.levels()
O={o['id']:(g,k,o) for g in fit if g[0]=='E' for k in fit[g] for o in fit[g][k]}; Jd=lambda a: tr[O[a][0]]['problems'][a]['judged']
def lin(t):
    """vector of a term if it is linear in the language of inc dec dbl add sub, else None"""
    if isinstance(t,str): v=[0]*5; i={'r1':0,'r2':1,'r3':2,'x':3}.get(t); 
    if isinstance(t,str): v[i]=1; return tuple(v)
    a=[lin(x) for x in t[1:]]
    if None in a: return None
    if t[0]=='inc': return a[0][:4]+(a[0][4]+1,)
    if t[0]=='dec': return a[0][:4]+(a[0][4]-1,)
    if t[0]=='dbl': return tuple(2*x for x in a[0])
    if t[0]=='add': return tuple(x+y for x,y in zip(*a))
    if t[0]=='sub': return tuple(x-y for x,y in zip(*a))
    return None
def templates(rows,snaps=None):
    T=collections.Counter()
    for i,t in enumerate(rows):
        if not t['s']: continue
        m=max(x for x in (0,10,20,40,80) if x<=i); lang=AL.Lang([tup(c) for c in snaps[str(m)]['concepts']]) if m and snaps else None
        d,term,_=parse(t['s'],lang); v=lin(term)
        if v and any(v[:3]):
            c=list(v[:3])
            while c and c[-1]==0: c.pop()
            T[tuple(c)]+=1
    return T
MEM={}
def innershown(w,n0,sh,kmax):
    key=(tuple(w[:sh]),n0,kmax)
    if key not in MEM: MEM[key]=None; CACHE.clear(); MEM[key]=inner(w[:sh],n0,S,seen,kmax)
    return MEM[key]
def run(a,T,kmax=3,steps=2):
    """smallest (inner size, steps) law found on the shown terms; returns right / wrong / None and what was used"""
    g,k,o=O[a]; best=None; todo=[((),list(o['fit']),o['offset'])]; opened=0
    for depth in range(steps+1):
        nxt=[]
        for used,w,n0 in todo:
            if len(w)<8: continue
            opened+=1; b=innershown(w,n0,len(w),kmax)
            if b and (best is None or b[0]+len(used)<best[0]): best=(b[0]+len(used),used,b)
            if depth<steps:
                for t in T:
                    u=residual(w,t)
                    if len(u)>=8 and min(u)>=0 and sum(len(bin(z)) for z in u)<sum(len(bin(z)) for z in w[len(t):]): nxt.append((used+(t,),u,n0+len(t)))
        todo=nxt
    if best is None: return None,opened,None
    # predict
    _,used,(z,term)=best; lv=[list(o['fit'])]
    for t in used: lv.append(residual(lv[-1],t))
    n0=o['offset']+sum(len(t) for t in used); w=lv[-1]; out=[]
    for j in range(14):
        q=0 if term=='0' else W.val(term,{'x':n0+len(w),'r1':w[-1],'r2':w[-2],'r3':w[-3]})
        if q is None: return False,opened,used
        w.append(q)
        for i in range(len(used)-1,-1,-1):
            q=q+sum(c*lv[i][-1-m] for m,c in enumerate(used[i])); lv[i].append(q)
        out.append(q)
    return out==Jd(a),opened,used
if __name__=='__main__':
    ev=[a for a in X if X[a]['side']=='eval']; TL={}
    for g in E: LR=json.load(open(RR+f'learn_{g}.json')); TL[g]=templates(LR['RESET']['tasks']); print(g,dict(TL[g]))
    allE=sum(TL.values(),collections.Counter())
    for name,Tf in (("today's template only",lambda g:[(1,)]),('own 80 problems',lambda g:sorted({(1,)}|set(TL[g]))),('own answers of the other four groups (320 problems)',lambda g:sorted({(1,)}|set().union(*[set(TL[h]) for h in TL if h!=g])))):
        for kmax in (3,4):
            r={a:run(a,Tf(X[a]['g']),kmax) for a in ev}; ok={a for a in ev if r[a][0]}; bad={a for a in ev if r[a][0] is False}
            print(f"{name}, inner law up to {kmax} operations: linear laws right {len(ok)}, wrong {len(bad)}; right and not solved by the engine at 20 s: {len(ok-RES)} (by any arm: {len(ok-ANY)}); wrong where the engine was right {len(bad&RES)}; residuals opened per problem {sum(x[1] for x in r.values())/len(r):.0f}",flush=True)
            if len(ok-RES): print('    ',collections.Counter(t for a in ok-RES for t in (r[a][2] or ())).most_common(8))
