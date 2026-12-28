"""From learned concepts to exact ones. A concept is read while all the others are held: what the data say about it is what remains when the others are undone. Read one, and the rest become clearer; so round after round, until the whole law is made of exact parts."""
from core import *
ALL="sq cube sqrt exp log sin cos tanh abs inv".split()
def mul(a,b): return b if a=="1.0" else a if b=="1.0" else f"{a} {b} *"
def rename(e,j): return " ".join(f"x{j}" if t=="x0" else t for t in e.split())
class Reading:
    def __init__(s,X,Y,Xv,Yv,G,Gv,w,b,ops=ALL,sec=12.,seed=0,log=None):
        """G[k,j]: value of concept j of term k at every row (fitting rows, unseen rows)"""
        s.X,s.Y,s.Xv,s.Yv,s.ops,s.sec,s.seed=X,Y,Xv,Yv,ops,sec,seed; s.K,s.J=G.shape[:2]; s.G,s.Gv=G.copy(),Gv.copy(); s.G[:,0]*=w[:,None]; s.Gv[:,0]*=w[:,None]; s.b=float(b); s.E={}; s.log=log or(lambda *a:None); s.fronts={}
        s.dead={(k,j) for k in range(s.K) for j in range(s.J) if np.std(G[k,j])/(np.sqrt(np.mean(G[k,j]**2))+1e-12)<.004}
        for k,j in s.dead: c=float(np.mean(s.G[k,j])); s.E[k,j]=repr(c); s.G[k,j]=c; s.Gv[k,j]=c
    def others(s,G,Y,k,j):
        P=np.prod(np.delete(G[k],j,0),0) if s.J>1 else np.ones_like(Y); R=Y-s.b-sum(np.prod(G[q],0) for q in range(s.K) if q!=k); return R,P
    def one(s,k,j,sec=None):
        (R,P),(Rv,Pv)=s.others(s.G,s.Y,k,j),s.others(s.Gv,s.Yv,k,j); m=np.abs(P)>.03*np.sqrt(np.mean(P**2)); mv=np.abs(Pv)>.03*np.sqrt(np.mean(Pv**2)); m=np.flatnonzero(m)[:400]; mv=np.flatnonzero(mv)[:400]
        F,_=search(s.X[m][:,[j]],R[m]/P[m],s.Xv[mv][:,[j]],Rv[mv]/Pv[mv],s.ops,sec or s.sec,seeds=[s.E[k,j]] if (k,j) in s.E else [f["e"] for f in s.fronts.get((k,j),[])][:6],w=np.abs(P[m]),wv=np.abs(Pv[mv]),maxl=26,seed=s.seed+97*k+j)
        s.fronts[k,j]=F; z=min(F,key=lambda r:.5*len(m)*math.log(r["f"]+r["v"]+1e-16)+1.7*r["n"]); s.E[k,j]=z["e"]; s.G[k,j]=value(s.X[:,[j]],z["e"]); s.Gv[k,j]=value(s.Xv[:,[j]],z["e"]); return z
    def split(s,e): # the refitted law back into its concepts, so that the next sweep starts from it
        t=tree(e); T=[]
        for _ in range(s.K-1 if s.K>1 else 0): pass
        return t
    def law(s):
        T=[]
        for k in range(s.K):
            e="1.0"
            for j in range(s.J): e=mul(e,rename(s.E[k,j],j))
            T.append(e)
        e=T[0]
        for t in T[1:]: e=f"{e} {t} +"
        return f"{e} {s.b!r} +"
    def run(s,sweeps=3):
        s.sw=getattr(s,"sw",0)
        best=None
        for sw in range(sweeps):
            for k,j in sorted(((k,j) for k in range(s.K) for j in range(s.J) if (k,j) not in s.dead),key=lambda a:s.fronts[a][0]["f"] if a in s.fronts else 0): z=s.one(k,j,s.sec*(1 if s.sw==0 else .6)); s.log(f"    sweep {sw+1} concept {k},{j}: {z['f']:.1e} len {z['n']}")
            s.sw+=1; f,e=fit(s.X,s.Y,s.law(),200); v=float(np.mean((value(s.Xv,e)-s.Yv)**2)); s.log(f"  sweep {sw+1}: whole law fits {f:.2e}, unseen {v:.2e}")
            if best is None or v<best[0]: best=(v,f,e)
            if v<1e-13: break
        return best
