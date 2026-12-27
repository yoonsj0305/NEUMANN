"""development: recognising concepts through columns the engine computes: hidden concepts the engine lacks against random ones of the same shapes"""
import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from solve import *; import random, abs_world as AW
load(pickle.load(open(sys.argv[1],'rb'))['p']); d='/home/claude/failev/w'; r=random.Random(3); null=[]
while len(null)<200:
    c=AW.concept(r)
    if c['arity']<=2: null.append(c['body'])
G.scores.argtypes=[ctypes.c_int,P_,P_,ctypes.c_int,P_,P_]
def ev_of(P,bodies):
    out=np.zeros((len(P),len(bodies)))
    for i,o in enumerate(P):
        for k,off,f in readings(o)[:2]:
            rows=np.array([(off+j,f[j-1],f[j-2],f[j-3]) for j in range(3,len(f))],np.int64); y=np.array(f[3:],np.int64); env={q:rows[:,a].astype(float) for a,q in enumerate(LV)}; A=[env[q] for q in LV]+[L._un(u,env[q]) for q in LV for u in ('inc','dec','dbl','half')]; A=np.array([a for a in A if not np.isnan(a).any()]); m=len(A); Z=[]; own=[]
            for b,body in enumerate(bodies):
                h={l for l in L.leaves(body) if l[0]=='#'}; e={q:v[None] for q,v in env.items()}
                e.update({'#0':np.repeat(A,m,0) if len(h)==2 else A,'#1':np.tile(A,(m,1))} if h else {}); z=np.broadcast_to(L.value(body,e),(m*m if len(h)==2 else m if h else 1,len(y))); z=z[~np.isnan(z).any(1)]; Z.append(z); own+=[b]*len(z)
            Z=np.concatenate(Z).astype(np.int64).copy(); s=np.empty(len(Z),np.float32); G.scores(len(y),rows.ctypes.data,y.ctypes.data,len(Z),Z.ctypes.data,s.ctypes.data); q=np.full(len(bodies),-20.0); np.maximum.at(q,np.array(own),s); out[i]=np.maximum(out[i],1/(1+np.exp(-q)))
    return out
tot={'mean':[], 'top':[]}
for w in ('H1','H2','H3','H4','H5'):
    T=F.rd(f'{d}/{w}_truth.json'); st=F.rd(f'{d}/{w}_start.json'); kn={L.PROBE.raw(F.tt(c['body'])) for c in st['library']}; P=F.rd(f'{d}/{w}_fit.json')['learn']; H=[(l,F.tt(h['body']),L.PROBE.raw(F.tt(h['body'])) in kn) for h,l in zip(T['hidden'],T['layer'])]; E=ev_of(P,[b for _,b,_ in H]+null); line=[]
    for nm,sc in (('mean',E.mean(0)),('top',np.sort(E,0)[-12:].mean(0))):
        n=np.sort(sc[8:]); v=[(l,'known' if k else 'lacking',round(100*float(np.mean(n<x)))) for (l,b,k),x in zip(H,sc)]; tot[nm]+=[x for l,k,x in v if k=='lacking']; line.append((nm,v))
    print(w,line,flush=True)
for nm,v in tot.items(): print(nm,'lacking: average place among random',np.mean(v),'above 95%:',sum(x>=95 for x in v),'of',len(v))
