"""The unlearned controls made as strong as the learned set: up to four steps, no table opened twice (factors commute), and three opening orders for every arm.
level: step by step, simplest table first (fast.py). greedy: always the simplest table seen so far. short: least total template size (operations + 1 per step), then simplest."""
import heapq,os
from fast import *
from multiprocessing import Pool
f=json.load(open(L3+'sep/sep_fit.json')); t=json.load(open(L3+'sep/sep_truth.json')); J={}
for s in f:
    Z={o['id']:o['judged'] for o in t[s]}
    for o in f[s]: J[o['id']]=(o['fit'],o['offset'],Z[o['id']])
U0=[(1,),(0,1),(0,0,1)]; SETS={'learned':LEARNED,'today':[(1,)],'lags':U0,'unlearned <=1':UN1,'unlearned <=2':UN2}
for i in range(1,11): SETS[f'random {i}']=rnd(LEARNED,100+i)
def go(fit,off,T,order,cap,steps=4):
    n=0; h=[(0,0,0,(),tuple(fit),off)]; seen_={(tuple(fit),off)}; k=0
    while h and n<cap:
        _,_,_,used,w,n0=heapq.heappop(h); n+=1; b=law(w,n0)
        if b: return predict(fit,off,used,b[1]),n,used
        if len(used)<steps:
            for t_ in T:
                u=residual(w,t_)
                if len(u)>=8 and min(u)>=0 and bits(u)<bits(w[len(t_):]):
                    m=n0+len(t_); key=(tuple(u),m)
                    if key in seen_: continue
                    seen_.add(key); k+=1; q=bits(u)/len(u); c=used+(t_,); z=sum(opsof(x)+1 for x in c)
                    heapq.heappush(h,((len(c),q,k) if order=='level' else (q,0,k) if order=='greedy' else (z,q,k))+(c,key[0],m))
    return None,n,None
def one(a):
    name,order=a; r={}
    for i,(v,off,z) in J.items():
        p,n,u=go(v,off,SETS[name],order,30); r[i]=(None if p is None else p==z,n,u)
    return f'{name} | {order}',r
if __name__=='__main__':
    todo=[(n,o) for n in SETS if not n.startswith('random') for o in ('level','greedy','short')]+[(n,'greedy') for n in SETS if n.startswith('random')]
    out=json.load(open(HERE+'/fast3.json')) if os.path.exists(HERE+'/fast3.json') else {}; todo=[a for a in todo if f'{a[0]} | {a[1]}' not in out]      # a finished arm is kept after an interruption
    with Pool(2,maxtasksperchild=4) as p:
        for n,r in p.imap_unordered(one,todo): out[n]=r; print(n,flush=True); json.dump(out,open(HERE+'/fast3.json','w'))
