import json,collections,re,sys
sys.path.insert(0,'../extfail')
from paths import *
B=L3; f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json')); rel=json.load(__import__('gzip').open('rel.json.gz','rt'))
bit=10**15; F={}
for s in f:
    J={o['id']:o['judged'] for o in t[s]}
    for o in f[s]: F[o['id']]=(o['offset'],o['fit']+J[o['id']],s)
U={'inc':lambda a:a+1,'dec':lambda a:max(0,a-1),'dbl':lambda a:2*a,'half':lambda a:a//2,'sq':lambda a:a*a}
Bn={'add':lambda a,b:a+b,'sub':lambda a,b:max(0,a-b),'mul':lambda a,b:a*b,'div':lambda a,b:a//b if b else None,'mod':lambda a,b:a%b if b else None,'max':max,'min':min}
def ev(s,env):
    s=s.strip()
    if '(' not in s: return env[s]
    o,r=s.split('(',1); r=r[:-1]; d=0; cut=None
    for i,c in enumerate(r):
        if c=='(':d+=1
        elif c==')':d-=1
        elif c==',' and d==0: cut=i;break
    if cut is None: a=ev(r,env); return None if a is None else U[o](a)
    a,b=ev(r[:cut],env),ev(r[cut+1:],env); return None if a is None or b is None else Bn[o](a,b)
def holds(a,b,name):                                          # on all 30 terms, and z matters
    oa,va,_=F[a]; ob,vb,_=F[b]; n=0; dep=False
    for j in range(3,30):
        x=ob+j; ja=x-oa
        if not 0<=ja<30: continue
        env={'x':x,'r1':vb[j-1],'r2':vb[j-2],'r3':vb[j-3],'z':va[ja]}
        if ev(name,env)!=vb[j]: return False
        dep|= ev(name,dict(env,z=va[ja]+1))!=vb[j]; n+=1
    return n>=20 and dep
if __name__!="__main__": rel={}
tot=collections.Counter(); chains=[]
for s in rel:
    ids=rel[s]['ids']; sol=set(rel[s]['solved']); G=collections.defaultdict(lambda:collections.defaultdict(set)); seen={}
    for a,b,k,name in [r for r in rel[s]['rel'] if len(r)==4]:
        a,b=ids[int(a)],ids[int(b)]
        if F[a][1]==F[b][1]: continue
        if not holds(a,b,name): tot['only on shown or z idle']+=1; continue
        G[name][a].add(b); tot['relation']+=1; tot['both solved']+=(a in sol and b in sol)
    n0=len(chains)
    for name in G:
        for a in G[name]:
            if a not in sol: continue
            for b in G[name][a]:
                if b not in sol: continue
                for c in G[name].get(b,()):
                    if c!=a and c in sol: chains.append((s,name,a,b,c))
    # lag shifting by one: r1, r2, r3 in consecutive relations
    shift=[]
    for name in G:
        if 'r1' in name and 'r2' not in name and 'r3' not in name:
            n2,n3=name.replace('r1','r2'),name.replace('r1','r3')
            for a in G[name]:
                for b in G[name][a]:
                    for c in G.get(n2,{}).get(b,()):
                        for d in G.get(n3,{}).get(c,()): shift.append((name,a,b,c,d))
    print(s,'chains of three solved laws with one relation',len(chains)-n0,'relations used',collections.Counter(c[1] for c in chains[n0:]).most_common(6),'| shifting lag',len(shift),shift[:3])
if __name__=="__main__": print(tot,len(chains)); json.dump(chains,open('chains.json','w'))
