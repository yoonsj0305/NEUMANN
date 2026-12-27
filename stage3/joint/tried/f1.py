"""The five records kept aside while building: once."""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *; from eye import Plain; import pickle
H_=pickle.load(open("/tmp/h10b.pkl","rb")); lib=[(C[k].make,C[k].pre,float(np.exp(C[k].lm[0])),float(C[k].ls[0])) for r,C,_,_ in H_.values() for k,z in enumerate(r["causes"]) if z["support"]==1 and z["unseen"]>100 and z["slow"]]
ways={"untaught":by_eye(Plain()),"by hand":from_rest}
for k,l in(("L",lib),("N",lib)): T=time.process_time(); ways[k]=by_eye(Eye(k,lib=l)); print(k,"cpu",round(time.process_time()-T,1))
keep={}
for rec in("a38","a39","a50","a54","a62"):
    for w,p in ways.items():
        r,(A,B,best,S,D)=study(rec,p,1.5); keep[rec,w]=(r,best.C,[s[1]["log"] for s in S],D)
        if w=="untaught": show(r)
        else: print("  ",w,r["bits"],max(z["child_full"] for z in r["causes"]),flush=True)
pickle.dump(keep,open("/tmp/f1.pkl","wb"))
