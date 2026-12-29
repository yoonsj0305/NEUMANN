"""what knowing other phenomena changes, table by table. python3 known.py   (NEW=1: the unseen tables)"""
import json,glob,os,numpy as np,data; T=list(data.NEW if os.environ.get("NEW") else data.T); L={"random":[],"edge":[]}; cp=[]; sc={"random":[],"edge":[]}; ns=[]
for t in T:
    for s in(1,2):
        f=f"run/cmp_p4k_{t.replace(' ','-')}_60_{s}.json"; g=f.replace("p4k","p4")
        if not(os.path.exists(f) and os.path.exists(g)): continue
        b,a=json.load(open(f)),json.load(open(g))
        for q in L: L[q].append(np.log(b[q]["said"]/a[q]["said"])); sc[q].append(np.log(min(b[q]["score"],99)/min(a[q]["score"],99))); cp.append((a[q]["cpu"],b[q]["cpu"])); ns.append((not b[q]["searched"],L[q][-1],a[q]["cpu"],b[q]["cpu"]))
for q in L: v=np.array(L[q]); print(q,f"with knowledge: error ratio {np.exp(v.mean()):.2f} (median {np.exp(np.median(v)):.2f}), nearer in {(v<0).sum()} of {len(v)}; interval score ratio (median) {np.exp(np.median(sc[q])):.2f}; more than twice worse {(v>np.log(2)).sum()}, more than twice better {(v<-np.log(2)).sum()}")
cp=np.array(cp); n=np.array(ns,float); i=n[:,0]>0; print("cpu",cp.sum(0).round(),"; without search",int(i.sum()),"of",len(n),"their error ratio %.2f (median %.2f), cpu"%(np.exp(n[i,1].mean()),np.exp(np.median(n[i,1]))),n[i,2:].sum(0).round())
