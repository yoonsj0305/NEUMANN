"""Who proposes best at equal time, and does what was found before make the next finding cheaper? Two folds: structures come only from the other five records."""
import sys,warnings,pickle; warnings.filterwarnings("ignore"); sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *
from eye import Plain,known_law
F=[["a03","a05","a17","a19","a25"],["a01","a11","a14","a15","a27"]]; lim=float(sys.argv[1]); fold=int(sys.argv[2]); keep={}; lib=[]
T=time.process_time()
H_=pickle.load(open("/tmp/h10.pkl","rb"))
for rec in F[1-fold]: r,C,_,_=H_[rec]; lib+=[(C[k].make,C[k].pre,float(np.exp(C[k].lm[0])),float(C[k].ls[0])) for k,z in enumerate(r["causes"]) if z["support"]==1 and z["unseen"]>50 and z["slow"]]
print("structures brought",[(round(q[2],2),round(q[3],3),q[0].shape[1]) for q in lib],"cpu",round(time.process_time()-T,1),flush=True)
ways={"by hand":from_rest,"untaught":by_eye(Plain()),"untaught, known laws":known_law(by_eye(Plain()),lib)}
for k,l in(("L",None),("N",None),("L",lib),("N",lib)): T=time.process_time(); e=Eye(k,lib=l); ways[k+(", dreams of what was found" if l else ", blank dreams")]=by_eye(e); print(k,bool(l),"cpu",round(time.process_time()-T,1),"loss",round(e.l,2),flush=True)
for rec in F[fold]:
    for k,p in ways.items():
        r,(A,B,best,S,D)=study(rec,p,lim); r["logs"]=[s[1]["log"] for s in S]; r["tries"]=[sum(v[0] for v in s[1]["stat"].values()) for s in S]; keep[rec,k]=r; pickle.dump(keep,open(f"/tmp/n4_{fold}.pkl","wb"))
    print(rec,{k:(keep[rec,k]["bits"][0],max(z["child_full"] for z in keep[rec,k]["causes"])) for k in ways},flush=True)
