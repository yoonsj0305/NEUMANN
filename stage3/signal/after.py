"""After the judgement, on homes that are open now. Nothing here changes a verdict: it looks for causes.
  1 where are the missing machines lost: is the step not seen, is the thing not two-state, or is it refused?   2 is E hurt by machines that match nothing?
  3 the network's advantage: its inputs or its way of learning? (rules given the same inputs)                  4 can what the network knows be turned into rules in the words of the machines?"""
from exam import *
from score import real
def why(h):
    ev,t0,end,s0=home(h); n=ev.Y.shape[1]; r=pickle.load(open(f"{OUT}/said_{h}.pkl","rb")); nm,T=truth(h,ev.dt,t0,n); L_=r["mach"]["S mended"]; M=[m for m,_ in L_]; X=[(None,np.unpackbits(x)[:n].astype(bool)) for _,x in L_]; q=real(h,ev,t0,X,M,s0,n); got={z[1] for z in q if z[0]>=.5}; o=[]
    for name,c in zip(nm,T):
        c=np.nan_to_num(c); top=np.percentile(c[c>15],90) if (c>15).sum()>50 else 0
        if top<30: continue
        on=c>max(15,.3*top); d=np.diff(on.astype(int)); k=int(60/ev.dt); up=np.flatnonzero(d==1); up=up[(up>k)&(up<s0-k)]; up=up[[on[u+1:u+1+k//3].mean()>.8 and on[u-k//3:u].mean()<.2 for u in up]] if len(up) else up
        if len(up)<8: o.append((name,"rare",len(up))); continue
        size=np.array([np.median(c[u+3:u+3+k//3])-np.median(c[u-k//3:u]) for u in up]); mid=np.median(size); near=np.searchsorted(ev.t,up); seen=np.mean([np.any(np.abs(ev.t[max(0,j-3):j+4]-u)<=max(4,12//ev.dt)) for j,u in zip(near,up)]); same=np.mean(np.abs(size-mid)<=.2*mid+6); o.append((name,"found" if name in got else "missed",len(up),round(float(mid)),round(float(seen),2),round(float(same),2)))
    return o,[m for m,z in zip(M,q) if z[0]>=.5]
if __name__=="__main__":
    R_=["r1","r3","r2","r4","r5","r6"]; ALL=R_+["u1","u2","u5"]; tot={}
    for h in sys.argv[1:]:
        w,good=why(h); print(h,"circuits (rises, size, share of rises seen in the total, share of rises of one size):"); [print("    ",z) for z in w]
        one=h[0]!="r"; ev,t0,end,s0=home(h); b=times(ev,s0,ev.Y.shape[1],every(ev)*3); yb=change(ev,b); Pb=past(ev,b); Z0=np.zeros((ev.n,1),np.float32); M=discover(ev,end=end)[0]
        for m in M: m.end=s0; m.begin=0
        X=run(ev,Z0,M); r=pickle.load(open(f"{OUT}/said_{h}.pkl","rb")); F=r["fore"]; sc=lambda q:float(pin(q,yb).mean()); f1=[z[0]>=.5 for z in real(h,ev,t0,X,M,s0,ev.Y.shape[1])]; Mg=[m for m,k in zip(M,f1) if k]; Xg=[x for x,k in zip(X,f1) if k]
        res={"same":sc(F["same",None,"own"]),"E":sc(F["E",None,"own"]),"E, only machines that are real":sc(quant(ahead(ev,Mg,Xg,b))) if Mg else sc(np.zeros_like(F["E",None,"own"])),"R all":sc(F["R",None,"all"]),"N all":sc(F["N",None,"all"])}
        x,wo,y=pool([z for z in (ALL if one else R_) if z!=h],one); a=times(ev,0,s0,every(ev)); ya=change(ev,a); Pa=past(ev,a); XX=np.r_[x,Pa]; YY=np.r_[y,ya]; RB=Rules(XX,squash(YY),YY,least=100); RB.keep=min(RB.keep,30); res["R, the network's inputs"]=sc(RB(Pb))
        net=learner(x,y,Pb[:2],"N",steps=4500,give=True)[1]; na=learner(Pa,ya,np.r_[Pa,Pb],"N",start=net,rate=1e-3); nb=na[len(a):]; na=na[:len(a)]; res["N again"]=sc(nb); Wa,nm=words(ev,M,X,a); Wb,_=words(ev,M,X,b)
        for keep in(12,40):
            RT=Rules(Wa,squash(na[:,:,[1,4,7]].transpose(0,2,1)).reshape(len(a),-1),ya,leaves=keep,least=60); L_=RT.leaf(Wa); G=np.zeros((len(RT.nodes),4,9))
            for k in np.unique(L_): G[k]=na[L_==k].mean(0)
            res[f"rules taught by N, {keep}"]=sc(G[RT.leaf(Wb)])
        raw_=[q for q,z in enumerate(nm) if z[0]!="m"]; RT=Rules(Wa[:,raw_],squash(na[:,:,[1,4,7]].transpose(0,2,1)).reshape(len(a),-1),ya,leaves=40,least=60); L_=RT.leaf(Wa[:,raw_]); G=np.zeros((len(RT.nodes),4,9))
        for k in np.unique(L_): G[k]=na[L_==k].mean(0)
        res["the same without machine words"]=sc(G[RT.leaf(Wb[:,raw_])])
        print("   ",{k:round(v,2) for k,v in res.items()},flush=True)
        for k,v in res.items(): tot.setdefault(k,[]).append(v/res["same"])
    print("ratio to same",{k:round(float(np.exp(np.mean(np.log(v)))),4) for k,v in tot.items()}); print("better than R all",{k:sum(a<b for a,b in zip(v,tot["R all"])) for k,v in tot.items()})
