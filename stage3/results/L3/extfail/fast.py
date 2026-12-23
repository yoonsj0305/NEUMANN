"""Templates as a change of the observed table, on the 4,506 problems of the separation test (used data, first look at this question).
Breadth first; each opened residual is one unit of cost; the first table whose shown terms have a linear law of at most 3 operations answers.
Solved counts are given for equal numbers of opened residuals."""
import json,sys,random,collections,time
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from paths import *
import witness as W
from cascade import inner,CACHE,residual
P=(1<<61)-1; S,seen=W.levels(); IN={}
def consistent(w,n0):
    M=[[w[j-1]%P,w[j-2]%P,w[j-3]%P,(n0+j)%P,1,w[j]%P] for j in range(3,len(w))]; r=0
    for c in range(6):
        p=next((i for i in range(r,len(M)) if M[i][c]),None)
        if p is None: continue
        if c==5: return False
        M[r],M[p]=M[p],M[r]; iv=pow(M[r][c],P-2,P); a=[x*iv%P for x in M[r]]; M[r]=a
        for i in range(r+1,len(M)):
            f=M[i][c]
            if f: M[i]=[(x-f*y)%P for x,y in zip(M[i],a)]
        r+=1
        if r==len(M): return True
    return True
def law(w,n0,kmax=3):
    k=(tuple(w),n0)
    if k not in IN:
        if not consistent(w,n0): IN[k]=None
        else: CACHE.clear(); IN[k]=inner(w,n0,S,seen,kmax)
    return IN[k]
bits=lambda u: sum(z.bit_length() for z in u)
def attempt(fit,off,T,cap,steps):
    """(prediction, opened, used) with at most cap opened tables"""
    level=[((),list(fit),off)]; opened=0
    for depth in range(steps+1):
        nxt=[]
        for used,w,n0 in level:
            if opened>=cap: return None,opened,None
            opened+=1; b=law(w,n0)
            if b: return predict(fit,off,used,b[1]),opened,used
            if depth<steps:
                for t in T:
                    u=residual(w,t)
                    if len(u)>=8 and min(u)>=0 and bits(u)<bits(w[len(t):]): nxt.append((used+(t,),u,n0+len(t)))
        nxt.sort(key=lambda z:bits(z[1])/len(z[1])); level=nxt        # simplest table first, as the engine orders its residuals
    return None,opened,None
def predict(fit,off,used,term):
    lv=[list(fit)]
    for t in used: lv.append(residual(lv[-1],t))
    n0=off+sum(len(t) for t in used); w=lv[-1]; out=[]
    for _ in range(14):
        q=0 if term=='0' else W.val(term,{'x':n0+len(w),'r1':w[-1],'r2':w[-2],'r3':w[-3]})
        if q is None: return out
        w.append(q)
        for i in range(len(used)-1,-1,-1): q+=sum(c*lv[i][-1-m] for m,c in enumerate(used[i])); lv[i].append(q)
        out.append(q)
    return out
def strip(c):
    c=list(c)
    while c and c[-1]==0: c.pop()
    return tuple(c)
def lag(k): return {strip(v[:3]) for v in S[k] if v[3]==0 and v[4]==0 and any(v[:3])}
LEARNED=[(1,),(0,1),(0,0,1),(2,),(2,-1),(1,1,-1),(1,-1,1),(2,-1,-1),(0,4,2),(1,4,-2)]      # answers of the 400 external learning problems of ABS
def opsof(t): v=tuple(t)+(0,)*(5-len(t)); return seen.get(v,9)
def rnd(T,seed):
    r=random.Random(seed); out=[(1,)]
    for t in T[1:]: out.append(r.choice(sorted(lag(min(opsof(t),4))-set(out))))
    return out
UN1=sorted(lag(0)|lag(1),key=lambda t:(opsof(t),t)); UN2=UN1+sorted(lag(2)-lag(0)-lag(1))
if __name__=='__main__':
    B=L3; f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json')); J={}
    for s in f:
        Z={o['id']:o['judged'] for o in t[s]}
        for o in f[s]: J[o['id']]=(o['fit'],o['offset'],Z[o['id']],s)
    R20=set(); ANY=set()
    for s in f:
        for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
            for x in r['tasks']:
                if x['p']==J[x['id']][2]:
                    ANY.add(x['id'])
                    if r['arm']=='RESET-5' and r['factor']==1: R20.add(x['id'])
    print('engine at 20 s',len(R20),'any arm',len(ANY),'| templates: learned',len(LEARNED),[opsof(t) for t in LEARNED],'unlearned up to 1 operation',len(UN1),'up to 2',len(UN2),flush=True); keep={}
    arms=[("today's template, 2 steps",[(1,)],2),("today's template, 4 steps",[(1,)],4),('learned',LEARNED,2)]+[(f'random {i}',rnd(LEARNED,i),2) for i in (1,2,3,4,5)]+[('unlearned <=1 operation',UN1,2),('unlearned <=2 operations',UN2,2)]
    for name,T,steps in arms:
        row=[]
        for cap in (3,10,30,100):
            ok=set(); bad=set(); c=0
            for a,(v,off,z,s) in J.items():
                p,n,u=attempt(v,off,T,cap,steps); c+=n
                if p is not None: (ok if p==z else bad).add(a)
            keep[name,cap]=ok; row.append(f"cap {cap}: right {len(ok)} wrong {len(bad)} new {len(ok-R20)} (new to every arm {len(ok-ANY)}) opened/problem {c/len(J):.1f}")
        print(name,'|',' | '.join(row),flush=True)
    for cap in (3,10,30,100):
        L=keep['learned',cap]-R20
        for o in ('unlearned <=1 operation','unlearned <=2 operations',"today's template, 4 steps"):
            U=keep[o,cap]-R20; print(f'cap {cap}: learned only {len(L-U)}, {o} only {len(U-L)}, both {len(L&U)}')
    json.dump({f'{a}|{c}':sorted(v-R20) for (a,c),v in keep.items()},open('fast.json','w'))
