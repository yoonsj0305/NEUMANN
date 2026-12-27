"""development only (H1-H5, hidden concepts known): does the summed evidence of the net single out the hidden concepts?"""
import sys; sys.path[:0]=['/home/claude/neumann/stage3/neural','/home/claude/neumann/stage3']
from write import *; import json, abs_lang as L
tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); m=pickle.load(open(sys.argv[1],'rb')); p=m['p']; d='/home/claude/failev/w/'; set_lib([])
bg_r,_=make(999,400,3,7,0,7)
for w in ('H1','H2','H3','H4','H5'):
    P=json.load(open(d+w+'_fit.json'))['learn']; T=json.load(open(d+w+'_truth.json')); Rw=[(i,r) for i,o in enumerate(P) for r in rows_of(o)]; rows=np.array([r for _,r in Rw]); own=np.array([i for i,_ in Rw]); c=time.process_time()
    bm=beam(p,rows,7,128,[]); C={}
    for i,b in zip(own,bm):
        for s,t in b[:128]:
            q=L.PROBE.look(toterm(t,[]))
            if q and (q[0] not in C or len(t)<len(C[q[0]])): C[q[0]]=t
    keys=list(C); lp=codelen(p,rows,[C[k] for k in keys],7); lp0=codelen(p,bg_r,[C[k] for k in keys],7); pr=np.exp(lp0).mean(0); q=np.full((80,len(keys)),0.0)
    for r,i in zip(np.exp(lp),own): q[i]=np.maximum(q[i],r)
    for nm,sc in (('sum p',q.sum(0)),('sum p / prior',q.sum(0)/(pr*80+1e-3)),('sum log(1+p/10prior)',np.log1p(q/(10*pr+1e-5)).sum(0))):
        rk={keys[j]:r for r,j in enumerate(np.argsort(-sc))}; print(w,nm,'candidates',len(keys),'hidden (layer, rank)',[(l,rk.get((L.PROBE.look(tt(h['body'])) or (0,))[0])) for h,l in zip(T['hidden'],T['layer'])],flush=True)
    print(' cpu',round(time.process_time()-c,1))
