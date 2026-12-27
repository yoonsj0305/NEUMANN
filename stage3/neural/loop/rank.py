"""on self-made worlds only: of the first groups each arm offers, how many bring together problems that truly share a law, and how many hold the law itself"""
import sys
from dev import *; import itertools
tot={}
for k in sys.argv[1].split(","):
    w,F,law,callers=selfmade(k); v=View(w); op=np.ones(64,np.uint8); print(k,v.about,"callers",[len(c) for c in callers])
    for a in sys.argv[2].split(","):
        t=time.process_time(); A=arm(a); g=[]; ok=0; n=0; q=0; laws=set()
        for m in itertools.islice(A.propose(v,op),60):
            row,o=v.harden(m); pr={int(v.own[z]) for z in o}
            if len(pr)<2: continue
            n+=1; h=[z for z,c in enumerate(callers) if len(set(c)&pr)>1]; ok+=bool(h); laws|=set(h); q+=len(pr)>2
        r=(n,ok,len(laws),q); print("   ",a,"groups %d sharing %d laws touched %d with three or more %d"%r,"CPU",round(time.process_time()-t,1),flush=True); tot[a]=np.add(tot.get(a,0),r)
print({a:x.tolist() for a,x in tot.items()},"laws with 2+ callers in all")
