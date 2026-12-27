import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *; import pickle
from scipy.stats import wilcoxon,binomtest
H_={k:v[:2] for k,v in pickle.load(open("/tmp/h10b.pkl","rb")).items()}; F_=pickle.load(open("/tmp/f1.pkl","rb")); H_.update({r:v[:2] for (r,w),v in F_.items() if w=="untaught"})
print("a54 marked beats",len(beats("a54")),"after 40 s",int((beats("a54")>=40).sum()),"spacing",np.round(np.percentile(np.diff(beats("a54")),[5,50,95]),2) if len(beats("a54"))>3 else "")
o={True:[0,0],False:[0,0]}
for rec,(r,C) in H_.items():
    for z,c in zip(r["causes"],C):
        p=.5*np.log2(max(c.n,2))*(2+12*4/2*c.make.shape[1]/LEN)+16; s=z["support"]==1 and z["unseen"]>p; ok=max(z["child"],z["child_full"],z["mother"])>=.8; o[s][0]+=1; o[s][1]+=ok
        if s and not ok: print("  sure but matches neither heart",rec,z)
print("hearts, 15 records: sure",o[True],"open",o[False])
for rec in("a01","a11","a27","a38","a50"):
    x=signal(rec); b=beats(rec); A=Beats(x[:,:CUT]); r,C=H_[rec]; t=b[(b>.4)&(b<39.4)]; best=None
    for keep in("beside what was found","alone with the mother"):
        k=int(np.argmax([z["unseen"] for z in r["causes"]])); s=State(A,[c.copy() for c in (C if keep[0]=="b" else [C[k]])]); v=s.bits()
        for off in(-.04,-.02,0,.02,.04):
            i=((t+off)*FS).astype(int); i=i[(i>PRE)&(i<A.n-LEN)]; z=s.copy(); c=Cause(1,np.median(z.rest[:,i[:,None]+np.arange(-PRE,LEN-PRE)],1).astype(np.float32),[np.log(np.median(np.diff(t)))],[.08]); ok=z.born(c)
            if ok: q=(round(z.bits()-v),max(float(match(A.t[z.C[-1].kind>=0]+d,t)) for d in(-.04,0,.04)),keep,round(z.bits())); best=max(best,q) if best else q
    print(rec,"true beats",len(t),"given the truth: (bits added, match, how, all bits)",best,"| found",max(r["bits"]))
K={**pickle.load(open("/tmp/n4_0.pkl","rb")),**pickle.load(open("/tmp/n4_1.pkl","rb"))}; R=sorted({r for r,_ in K}); W=sorted({w for _,w in K}); top={r:max(max(K[r,w]["bits"]) for w in W) for r in R}
def when(w): return np.array([next((t for t,v,_ in lg if v>=.9*top[r]),2.) for r in R for lg in K[r,w]["logs"]])
for a,b in(("untaught, known laws","untaught"),("L, dreams of what was found","L, blank dreams"),("N, dreams of what was found","N, blank dreams"),("N, dreams of what was found","L, dreams of what was found"),("N, dreams of what was found","untaught"),("L, dreams of what was found","untaught")):
    x,y=when(a),when(b); d=x!=y; print(f"time to 90% of the best bits (2 s if never): {a} {np.exp(np.mean(np.log(np.maximum(x,.01)))):.3f} | {b} {np.exp(np.mean(np.log(np.maximum(y,.01)))):.3f} | sooner {int((x<y).sum())}/{int(d.sum())} p {binomtest(int((x<y).sum()),int(d.sum())).pvalue:.3f}")
for w in("by hand","untaught","L","N"): print("kept aside",w,[max(F_[r,w][0]["bits"]) for r in("a38","a39","a50","a54","a62")],"hidden heart >=.8:",sum(max(z["child_full"] for z in F_[r,w][0]["causes"])>=.8 for r in("a38","a39","a50","a54","a62")))
