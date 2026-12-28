"""From learned concepts to exact ones. A concept is read while all the others are held: what the data say about it is what remains when the others are undone. Read one, and the rest become clearer; so round after round, until the whole law is made of exact parts."""
from core import *
ALL="sq cube sqrt exp log sin cos tanh abs inv".split()
def mul(a,b): return b if a=="1.0" else a if b=="1.0" else f"{a} {b} *"
def rename(e,j): return " ".join(f"x{j}" if t=="x0" else t for t in e.split())
class Reading:
    def __init__(s,X,Y,Xv,Yv,G,Gv,w,b,ops=ALL,sec=12.,seed=0,log=None,parts=()):
        """G[k,j]: value of concept j of term k at every row (fitting rows, unseen rows)"""
        s.X,s.Y,s.Xv,s.Yv,s.ops,s.sec,s.seed=X,Y,Xv,Yv,ops,sec,seed; s.K,s.J=G.shape[:2]; s.G,s.Gv=G.copy(),Gv.copy(); s.G[:,0]*=w[:,None]; s.Gv[:,0]*=w[:,None]; s.b=float(b); s.E={}; s.log=log or(lambda *a:None); s.parts=parts; s.fronts={}
        s.dead={(k,j) for k in range(s.K) for j in range(s.J) if np.std(G[k,j])/(np.sqrt(np.mean(G[k,j]**2))+1e-12)<.004}
        for k,j in s.dead: c=float(np.mean(s.G[k,j])); s.E[k,j]=repr(c); s.G[k,j]=c; s.Gv[k,j]=c
    def others(s,G,Y,k,j):
        P=np.prod(np.delete(G[k],j,0),0) if s.J>1 else np.ones_like(Y); R=Y-s.b-sum(np.prod(G[q],0) for q in range(s.K) if q!=k); return R,P
    def one(s,k,j,sec=None,fresh=False):
        """what the table says about concept j of term k once the others are undone -> error before, error after"""
        (R,P),(Rv,Pv)=s.others(s.G,s.Y,k,j),s.others(s.Gv,s.Yv,k,j); m=np.abs(P)>.03*np.sqrt(np.mean(P**2)); mv=np.abs(Pv)>.03*np.sqrt(np.mean(Pv**2)); m=np.flatnonzero(m)[:240]; mv=np.flatnonzero(mv)[:240]; was=(k,j) in s.E
        old=(np.mean((s.Y-(s.Y-R+P*s.G[k,j]))**2)+np.mean((Rv-Pv*s.Gv[k,j])**2)) if was else None; s.n=getattr(s,"n",0)+1
        F,_=search(s.X[m][:,[j]],R[m]/P[m],s.Xv[mv][:,[j]],Rv[mv]/Pv[mv],s.ops,sec or s.sec,seeds=[] if fresh else ([s.E[k,j]] if was else [])+[f["e"] for f in s.fronts.get((k,j),[])][-5:],w=np.abs(P[m]),wv=np.abs(Pv[mv]),parts=s.parts,maxl=26,seed=s.seed+97*k+j+1000*s.n)
        C=F+([dict(zip(("f","e"),fit(s.X[m][:,[j]],R[m]/P[m],s.E[k,j],60,np.abs(P[m]))),n=len(s.E[k,j].split()))] if was else [])
        for z in C:
            if "v" not in z: z["v"]=float(np.mean(((value(s.Xv[mv][:,[j]],z["e"])-Rv[mv]/Pv[mv])*Pv[mv])**2))
        z=min(C,key=lambda r:.5*len(m)*math.log(r["f"]+r["v"]+1e-18)+1.7*r["n"]); s.fronts[k,j]=F if not fresh or z in F else s.fronts.get((k,j),F); s.E[k,j]=z["e"]; s.G[k,j]=value(s.X[:,[j]],z["e"]); s.Gv[k,j]=value(s.Xv[:,[j]],z["e"]); return old,z["f"]+z["v"]
    def law(s):
        T=[]
        for k in range(s.K):
            e="1.0"
            for j in range(s.J): e=mul(e,rename(s.E[k,j],j))
            T.append(e)
        e=T[0]
        for t in T[1:]: e=f"{e} {t} +"
        return f"{e} {s.b!r} +"
    def whole(s):
        """all numbers of the law fitted at once, and given back to the concepts they belong to"""
        f,e=fit(s.X,s.Y,s.law(),200); v=float(np.mean((value(s.Xv,e)-s.Yv)**2))
        if np.isfinite(v) and f<1e20:
            t=e.split(); i=0; E={}
            for k in range(s.K):
                first=True
                for j in range(s.J):
                    if s.E[k,j]=="1.0": E[k,j]="1.0"; continue
                    n=len(s.E[k,j].split()); E[k,j]=" ".join("x0" if z==f"x{j}" else z for z in t[i:i+n]); i+=n+(0 if first else 1); first=False
                if k: i+=1
            if i+2==len(t): s.E=E; s.b=float(t[-2]); [s.set(k,j) for k,j in E]
        return v,f,e
    def set(s,k,j): s.G[k,j]=value(s.X[:,[j]],s.E[k,j]); s.Gv[k,j]=value(s.Xv[:,[j]],s.E[k,j])
    def blame(s):
        """which concept is wrong: what is left over runs along its own variable"""
        o={}; r=s.Y-s.b-sum(np.prod(s.G[k],0) for k in range(s.K))
        for k in range(s.K):
            for j in range(s.J):
                if (k,j) in s.dead: continue
                P=s.others(s.G,s.Y,k,j)[1]; b=np.argsort(np.argsort(s.X[:,j]))*24//len(r); up=np.bincount(b,P*r); dn=np.bincount(b,P*P)+1e-300; o[k,j]=float(np.sum(up**2/dn)/(np.sum(r**2)+1e-300))
        return o
    def recall(s):
        """is it something already known? every concept held against what is remembered, a moment each"""
        live=[(k,j) for k in range(s.K) for j in range(s.J) if (k,j) not in s.dead]
        for a in live: s.one(*a,.8)
        best=w=s.whole()
        for _ in range(3):
            if best[0]<1e-12: break
            B=s.blame(); s.one(*max(live,key=B.get),.8); w=s.whole(); best=min(best,w,key=lambda z:z[0])
        s.known=True; s.log(f"  from memory alone: whole law, hidden part {best[0]:.1e}"); return best
    def run(s,total):
        """every concept once; then always the one the remaining error points at"""
        t0=time.process_time(); live=[(k,j) for k in range(s.K) for j in range(s.J) if (k,j) not in s.dead]; best=(np.inf,None,None); tired={a:0 for a in live}; per=max(3.,min(s.sec,total/(len(live)*3+.01)))
        w=None
        if s.parts and not getattr(s,'known',False): s.known=True; best=w=s.recall()
        elif getattr(s,'known',False): best=w=s.whole()
        for a in live:
            if best[0]>1e-5: s.one(*a,per*.7)
        w=s.whole(); best=min(best,w,key=lambda z:z[0]); s.log(f"  concepts read once each: whole law, hidden part {w[0]:.1e}")
        while live and best[0]>1e-18 and time.process_time()-t0<total-per*.5:
            B=s.blame(); a=max(live,key=lambda a:B[a]*.6**tired[a]); keep=(dict(s.E),s.b,s.G.copy(),s.Gv.copy()); was=w[0]; s.one(*a,per,fresh=tired[a]%2==1); n=s.whole()
            if n[0]<was*1.0001: w=n
            else: s.E,s.b,s.G,s.Gv=keep
            tired[a]=0 if n[0]<.5*was else tired[a]+1; best=min(best,n,key=lambda z:z[0]); s.log(f"    the rest points at concept {a[0]},{a[1]} ("+" ".join(f"{q[1]}:{x:.2f}" for q,x in B.items())+f"): whole law {was:.1e} -> {n[0]:.1e}")
        return best
