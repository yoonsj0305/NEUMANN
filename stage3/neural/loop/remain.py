"""After all runs (reads hidden laws; explanation only): for every hidden law that still blocks a problem after arm P: how long is it when written with what the arm ended up knowing, and did the surviving middles hold it?"""
import sys,json; from loop import *; sys.path.insert(0,S_+"/arch/discovery"); from window import worlds,callers
arm_=sys.argv[1] if len(sys.argv)>1 else "P"; Z=[z for z in worlds() if z[0]=="LOOP-2 list"]; G.set_domain("list")
for name,w,C,hid,seed,hs,posed,sb,so in Z:
    R=json.load(open(f"run/{arm_}_w{w}.json")); inv=[TREE(p) for p in R["inv"]]; W_=five(w); v=View(W_); L.clearlaws(); L.reset()
    for p in inv: c=I32(code(p)); L.addlaw(P(c),len(c))
    for p in hid: c=I32(code(p)); c[c>=200]+=len(inv); L.addlaw(P(c),len(c))
    v.cx=Ctx(); row=lambda h:(lambda o:o)(np.array([x for x in run_ids(("I",len(inv)+h,"x"),range(W))],np.int32)); left=[i for i in posed if str(posed.index(i)) not in R["solved"]]
    HR={h:row(h) for h in range(len(C))}; n=len(inv)
    for h in hs: 
        c=callers(C,posed,h); u=[i for i in c if i in left]
        if not u: continue
        forms_=[HR[h]]+[run_ids((o,("I",n+h,"x")),range(W)) for o in UN]+[run_ids(("I",n+h,(o,"x")),range(W)) for o in UN]; hold=[]
        for i in c: T=v.T[v.own==posed.index(i)]; hold.append(int(sum(((T==f)|(T<0)|(f<0)).all(1).sum() for f in forms_)))
        kn=[j for j in range(len(C)) if j!=h and str(posed.index(j) if j in posed else -1) in R["solved"]]; a=set(); G.refs(C[h][2],a); print("world",w,"law",h,C[h][2],"built on",[(j,"known" if j in kn else "NOT known") for j in a],"| callers",len(c),"still closed",len(u),"(open when laws are given:",sum(i in so for i in u),") | middles that are the law or one step from it, by caller",hold,flush=True)
        L_=G.size(C[h][2],hid,True); print("       written out in base operations:",L_)
    print("world",w,"closed",len(left),"of which on level 1:",sum(C[i][0]==1 for i in left))
