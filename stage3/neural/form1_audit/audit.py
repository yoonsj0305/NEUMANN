"""Audit of the FORM-1 gate D0 from the raw files, own evaluator, nothing imported from form1/. Development data v2 only; no solver and no network is run. python3 audit.py
0 recount  A is the information there, given the TRUE law  B is a new column needed, can the term number replace it  E leaks"""
import json,lzma,ast,collections,itertools
D='../form1/dev/'; P=json.load(lzma.open(D+'dev_v2.json.xz')); R=json.load(lzma.open(D+'d0_v2_E.json.xz'))
def ev(t,e):
    if isinstance(t,int): return t
    if isinstance(t,str): return e[t]
    a=[ev(c,e) for c in t[1:]]
    if None in a: return None
    x,y=a[0],a[-1]; o=t[0]
    if o in('div','mod') and y==0: return None
    return {'inc':x+1,'dec':max(x-1,0),'dbl':2*x,'half':x//2,'sq':x*x,'add':x+y,'sub':max(x-y,0),'mul':x*y,'max':max(x,y),'min':min(x,y)}.get(o,(x//y if o=='div' else x%y if o=='mod' else None))
H=[p for p in P if p['later']]; print('phenomena',[(p['id'],len(p['law']['live']),p['law']['m'],p['g']) for p in H],'and',[p['id'] for p in P if not p['later']])
def env(y,i,s,p=None): return {'x':i,'r1':y[i-1],'r2':y[i-2],'r3':y[i-3],'s':s,'p':p}
# 0 ----- the hidden law really makes the stored terms; the recorded answers without a state are what the record says
bad=0
for p in H:
    L=p['law']
    for y,S,g in [(y,S,p['g']) for y,S in zip(p['traj'],p['states'])]+[(q['y'],q['s'],q['g']) for q in p['later']]:
        for i in range(1,len(y)):
            bad+=S[i]!=L['tab'][S[i-1]][y[i-1]%L['m']]
            if i>=3: bad+=ev(g,env(y,i,S[i],S[i-1]))!=y[i]
print('0 stored terms or states that differ from the law:',bad)
def told(t,y):
    """next 14 by a law without a state, read directly or on first differences; None if it misses the shown terms"""
    for la in (0,1):
        v=list(y[:16]); d=[None]+[b-a for a,b in zip(v,v[1:])]; w=d if la else v; f=3+la; ok=all(ev(t,dict(x=i,r1=w[i-1],r2=w[i-2],r3=w[i-3]))==w[i] for i in range(f,16))
        if not ok: continue
        for i in range(16,30):
            r=ev(t,dict(x=i,r1=w[i-1],r2=w[i-2],r3=w[i-3]))
            if r is None: return v[16:]+[None]
            if la: d.append(r); v.append(v[-1]+r)
            else: v.append(r)
        return v[16:]
    return None
c=collections.Counter(); usex=0; k=0
for p in H:
    for q in p['later']:
        r=R[k]; k+=1; assert r[0]==p['id'] and r[4]==q['g']
        if r[5]=='None': c['silent or none',r[1]]+=1; continue
        a=told((ast.literal_eval(r[5]) if r[5][0]=='(' else r[5]),q['y']); got='right' if a==q['y'][16:30] else 'misses shown' if a is None else 'wrong'; c[r[1],got]+=1; c[p['kind'],r[1]]+=1
        if r[1]=='right': usex+="'x'" in r[5]
print('0 recorded / recomputed',dict(c)); print('  right without a state:',sum(r[1]=='right' for r in R),'of 160; of these laws naming the term number x:',usex)
# A ----- true law given, only the beginning unknown
def filt(p,g,y,upto):
    """states still possible after reading terms 3..upto-1 (as the state of term upto-1)"""
    L=p['law']; live=set(L['live'])
    cur={(a,L['tab'][a][y[2]%L['m']]) for a in live}
    for i in range(3,upto):
        cur={(a,b) for a,b in cur if ev(g,env(y,i,b,a))==y[i]}
        if i<upto-1: cur={(b,L['tab'][b][y[i]%L['m']]) for _,b in cur}
    return {b for _,b in cur}
def follow(p,g,y,s,n):
    L=p['law']; v=list(y); out=[]
    for i in range(len(v),n): b=L['tab'][s][v[-1]%L['m']]; r=ev(g,env(v,i,b,s)); v.append(r); out.append(r); s=b
    return out
print('A phenomenon: transitions seen in 64 learning runs | states left after 10 terms (mean) | promotion gate with the TRUE law: told / 96, wrong, passes | later: states left after 16, next 14 fixed / 20')
for p in H:
    L=p['law']; seen={(S[i-1],y[i-1]%L['m']) for y,S in zip(p['traj'][:64],p['states']) for i in range(1,16)}; tot=len(L['live'])*L['m']; told_=w=0; left=[]
    for y in p['traj'][64:80]:
        c10=filt(p,p['g'],y[:10],10); left.append(len(c10)); F=[follow(p,p['g'],y[:10],s,16) for s in c10]
        for j in range(6):
            z={tuple(f[:j+1]) for f in F}
            if len(z)==1: told_+=1; w+=F[0][j]!=y[10+j]
    lf=[];fx=0
    for q in p['later']: a=filt(p,q['g'],q['y'][:16],16); lf.append(len(a)); fx+=len({tuple(follow(p,q['g'],q['y'][:16],s,30)) for s in a})==1
    print(' ',p['id'],f"{len(seen)}/{tot} | {sum(left)/16:.1f} | {told_}/96 {w} {'pass' if w==0 and told_>=.8*96 else 'FAIL'} | {sum(lf)/20:.1f} {fx}/20")
# B ----- direct proof that the shown quantities do not fix the next term; can the term number replace the state?
print('B phenomenon: same (y mod m-free) context r1,r2 with different next term (pairs) | later problems whose state is periodic by term 3 / period divides terms | solved without a state')
for p in H:
    G=collections.defaultdict(set); 
    for y in p['traj'][:64]:
        for i in range(3,16): G[y[i-1],y[i-2],i].add(y[i])
    G2=collections.defaultdict(set)
    for y in p['traj'][:64]:
        for i in range(3,16): G2[y[i-1],y[i-2]].add(y[i])
    s=[next((c for c in range(1,10) if all(a==b for a,b in zip(q['s'][3:],q['s'][3+c:]))),0) for q in p['later']]; ok=[r[1]=='right' for r in R if r[0]==p['id']]
    print(' ',p['id'],'contexts with more than one next term: with n',sum(len(v)>1 for v in G.values()),'of',len(G),'| without n',sum(len(v)>1 for v in G2.values()),'of',len(G2),'| state exactly periodic in',sum(c>0 for c in s),'/20, solved among them',sum(a for a,c in zip(ok,s) if c),'| solved in all',sum(ok))
# E ----- leaks

import random
rr=random.Random(5); PT=[dict(x=rr.randint(3,40),r1=rr.randint(0,90),r2=rr.randint(0,90),r3=rr.randint(0,90),s=rr.randint(0,7),p=0) for _ in range(400)]
for p in H:
    f=lambda g:tuple(ev(g,e) for e in PT); G=[f(q['g']) for q in p['later']]; A={tuple(y[3:9]) for y in p['traj']}; sub=sum(any(q['y'][i:i+6]==y[j:j+6] for y in p['traj'][:80] for j in range(3,55)) for q in p['later'] for i in (3,)); print('E',p['id'],'later readings equal to the learning reading as functions',sum(g==f(p['g']) for g in G),'repeated among the later ones',20-len(set(G)),'| later problems starting inside a learning run',sub)
