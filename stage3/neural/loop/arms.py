"""The learned arms. Both see the same middles, the same sample of agreeing pairs, the same tables; both rank groups and steps for the same loop."""
from loop import *
import steps as T_, groups as Q_, lessons as E_, pickle
D_="/home/claude/loop/models2"
class Steps:
    def __init__(s,kind,folder=D_): s.P=pickle.load(open(f"{folder}/steps_{kind}.pkl","rb"))["P"]; s.kind=kind; s.known=0; s.tr=None
    def __call__(s,states): return T_.forward(s.P,*E_.look(states),len(states))
    def learn(s,w,updates=80):
        """solved laws become new lessons: wrap one in up to three operations, show part of the table, name the steps"""
        import jax; laws=[p for p in (E_.expand(q,w.inv) for q in w.inv) if 2<=G.size(p)<=16]
        if len(laws)<=s.known: return
        s.known=len(laws); r=random.Random(f"back:{w.seed}:{len(laws)}"); mine=lambda r:sub(E_.write(r,r.randint(0,3)),sub(r.choice(laws),E_.write(r,r.randint(0,1)))); s.tr=s.tr or T_.trainer(3e-4 if s.kind!="L" else 2e-3,updates); op,up,pad=s.tr; P_=s.P; S=op.init(P_)
        for k in range(updates): P_,S,l,a=up(P_,S,*pad(E_.lesson(r,128,mine if k%2==0 else None)))
        s.P=jax.tree.map(np.asarray,P_)
class Linear(Plain):
    name="L"
    def __init__(s,steps="L",folder=D_): s.g=pickle.load(open(f"{folder}/groups_L.pkl","rb")); s.st=Steps(steps,folder)
    def propose(s,v,op):
        d=v.d; F=Q_.sums(d,np.arange(len(v.T))); f=lambda a,b:((Q_.pairfacts(d,a,b,F)-s.g["mu"])/s.g["sd"])@s.g["w"]+s.g["b"]; p,_=s.pairs(v,op); sc=np.concatenate([f(p[i:i+20000,0],p[i:i+20000,1]) for i in range(0,len(p),20000)]) if len(p) else np.zeros(0)
        return spread(v,p,sc,lambda row,c,mem:sum(f(np.full(len(c),m),c) for m in mem))
    def logits(s,states): return s.st(states)
    def learn(s,w): s.st.learn(w)
class Neural(Linear):
    name="N"
    def __init__(s,seed,folder=D_): s.g=pickle.load(open(f"{folder}/groups_N{seed}.pkl","rb"))["P"]; s.st=Steps(f"N{seed}",folder); s.name=f"N{seed}"
    def read(s,v):
        d=v.d; N=s.N=Q_.Net(np); P_=s.g; own=v.own; n=len(own); row=d["row"].astype(int); ent=d["ent"].astype(int); st=np.searchsorted(row,np.arange(n)); e=N.rl(N.li(P_["b"],N.rl(N.li(P_["a"],d["pf"].astype(np.float32)))))[ent]; cnt=np.bincount(row,minlength=n)[:,None]
        z=N.vec(P_,np.add.reduceat(e,st,0)/cnt,np.maximum.reduceat(e,st,0),d["glob"].astype(np.float32)); np_=own.max()+1; at=[np.nonzero(own==p)[0] for p in range(np_)]
        def sims(z):
            s_=np.full((n,np_),-1.,np.float32); j_=np.zeros((n,np_),int)
            for p,q in enumerate(at):
                if len(q): x=z@z[q].T; j=x.argmax(1); s_[:,p]=x[np.arange(n),j]; j_[:,p]=q[j]
            s_[np.arange(n),own]=-1.; return s_,j_
        def top(z): a,j=sims(z); b=a.argmax(1); return a[np.arange(n),b],z[j[np.arange(n),b]]
        def k(m,sim,own,use): return np.stack([m[q[np.argsort(-sim[q],kind="stable")[:8]]].mean(0) if len(q) else np.zeros(Q_.D,np.float32) for q in at])
        z,h=N.talk(P_,z,own,None,k,top); a,_=sims(z); t4=-np.sort(-a,1)[:,:4]; s.z,s.gl=z,d["glob"].astype(np.float32); s.se=N.seed(P_,z,h[own],s.gl,t4)
    def nxt(s,v,g,a_row,a_known,c,more):
        """log odds of `c` coming next against stopping. g: mean of the members' vectors"""
        sh=a_known[:,:W]&(v.T[c][:,:W]>=0); ex=np.stack([sh.sum(1)/64,(v.bits[c]*sh).sum(1)/128,np.full(len(c),float(more))],1).astype(np.float32); return s.N.nxt(s.g,g,s.z[c],s.gl[c],ex)-s.N.li(s.g["stop"],np.concatenate([g,np.full((len(g),1),float(more),np.float32)],1))[:,0]
    def propose(s,v,op):
        s.read(v); p,_=s.pairs(v,op); L_=lambda x:-np.logaddexp(0,-x); sc=np.zeros(len(p)); a,b=p[:,0],p[:,1]
        for x,y in((a,b),(b,a)): sc+=np.concatenate([s.se[x[i:i+20000]]+L_(s.nxt(v,s.z[x[i:i+20000]],None,v.T[x[i:i+20000]]>=0,y[i:i+20000],0)) for i in range(0,len(p),20000)])/2 if len(p) else 0
        return spread(v,p,sc,lambda row,c,mem:s.nxt(v,np.repeat(s.z[mem].mean(0,keepdims=True),len(c),0),None,np.repeat((v.T[mem]>=0).any(0)[None],len(c),0),c,1))
class Mixed(Neural):
    """parts swapped, to see which part does what: groups of one arm, steps of another"""
    def __init__(s,groups,steps,seed=1,folder=D_):
        s.a=dict(P=lambda:Plain(),L=lambda:Linear("L",folder),N=lambda:Neural(seed,folder)); s.G=s.a[groups](); s.S=s.a[steps](); s.name=groups+steps
    def propose(s,v,op): return s.G.propose(v,op)
    def logits(s,states): return s.S.logits(states)
    def learn(s,w): getattr(s.S,"learn",lambda w:None)(w)
def arm(name):
    if name=="P": return Plain()
    if name=="L": return Linear()
    if name[0]=="N" and name[1:].isdigit(): return Neural(int(name[1:]))
    return Mixed(name[0],name[1])
