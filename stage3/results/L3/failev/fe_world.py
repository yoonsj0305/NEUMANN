"""Evaluator side of FAILEV: the ten layered worlds already used (H1-H5 and L1, L2, L4, L5, L6). Generator copied from the design chat's development tools (more.py and more320.py,
2026-12-23), unchanged; written here because the contract rests on it. Never imported by the learner side.
  python3 fe_world.py <world> <dir>    -> <dir>/<world>_fit.json (shown terms only) and <dir>/<world>_truth.json"""
import sys,os,json,random
S3=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,S3)
import abs_lang as L, abs_world as W
def layered(seed,NT=80,NV=120):
    r=random.Random(seed)
    def base():                                     # three layers: 3 basic concepts, 3 built on them, 2 built on those
        while True:
            c=W.concept(r)
            if c['arity']<=2: return c
    H=[base() for _ in range(3)]; lv=[1]*3
    for lay,m in ((2,3),(3,2)):
        low=[h for h,x in zip(H,lv) if x==lay-1]
        while sum(x==lay for x in lv)<m:
            b=r.choice(low); k=r.choice((1,2)); nb=sum(r.random()<7/12 for _ in range(k)); t=W.tree(r,k-nb,nb,lambda:r.choice(('@','@','#0','#1','x','r1')))
            if L.leaves(t).count('@')!=1: continue
            t=L.subst(t,{'@':b['body']}); h=sorted({l for l in L.leaves(t) if l[0]=='#'})
            if not h or len(h)>2: continue
            t=L.subst(t,{x:f'#{i}' for i,x in enumerate(h)}); q=L.PROBE.look(t)
            if q is None or q[1]!=len(h) or L.PROBE.raw(t) in [L.PROBE.raw(c['body']) for c in H]: continue
            H.append({'arity':len(h),'body':t}); lv.append(lay)
    part={z:[NT*w//100,NV*w//100] for z,w in W.STRATA.items()}; out,seen={z:[] for z in W.STRATA},set()
    while any(len(out[z])<sum(part[z]) for z in W.STRATA):
        try: p=W.problem(r,H)
        except ValueError: continue
        q={tuple(p['v'][:16]),L.PROBE.raw(p['term'])}
        if q&seen: continue
        z=p['shortest']=W.shortest(p)
        if z not in out or len(out[z])>=sum(part[z]): continue
        seen|=q; p['layer']=max(lv[i] for i in p['uses']); out[z].append(p)
    a=[p for z in W.STRATA for p in out[z][:part[z][0]]]; b=[p for z in W.STRATA for p in out[z][part[z][0]:]]; r.shuffle(a); r.shuffle(b)
    pk=lambda i,p:{'id':f'{i}','offset':p['offset'],'fit':p['v'][:16],'judged_idx':[p['offset']+j for j in range(16,30)]}
    return H,lv,[pk(i,p) for i,p in enumerate(a)],[pk(i,p) for i,p in enumerate(b,NT)],{f'{i}':{'judged':p['v'][16:30],'shortest':p['shortest'],'layer':p['layer'],'term':p['term'],'summed':p['summed']} for i,p in enumerate(a+b)}
WORLDS=('H1','H2','H3','H4','H5','L1','L2','L4','L5','L6')
if __name__=='__main__':
    w,d=sys.argv[1:3]; H,lv,P,V,T=layered(f'ABSVAL-DEV|{w}') if w[0]=='H' else layered(f'ABSVAL-DEV-320|H{w[1:]}',320,120)
    json.dump({'learn':P[:80],'more':P[80:],'eval':V},open(f'{d}/{w}_fit.json','w')); json.dump({'hidden':H,'layer':lv,'problems':T},open(f'{d}/{w}_truth.json','w')); print(w,len(P),len(V),flush=True)
