"""Who is in which arm, from the stored definitions. Also the ceiling of every arm: at most how many could it open in the form there is (one hole; three steps outside; a shelf of about five words)."""
from lang import *; from count0 import R,words,calls,hides
def plan(r):
    d,M,C_,hid=WO.build(r["world"]); po=[c for c in C_ if c[1]]; got={o["hidden"] for o in r["ops"] if o["hidden"]}; U={k for k in M if k not in got}; posed=[i for i,c in enumerate(C_) if c[1]]; un=[i for i,c in enumerate(C_) if not c[1]]; K=[i for i in un if not hides(hid[i],hid,U)]
    sol=sorted(int(n) for n in r["first"]); own={posed[n] for n in sol}; left=[n for n in range(len(po)) if n not in sol]; T={}
    for n in left:
        c=[q for q in names(flat_(po[n][2],hid)) if q in U]; W=lambda g:words(po[n][2],hid,g); a=W(own|set(un)); T[n]=dict(need=n in r["need"],unknown=len(c),kinds=len(set(c)),callsK=bool(calls(po[n][2],hid,set())&set(K)),own=len(names(W(own))),K=len(names(W(own|set(K)))),all=len(names(a)),out=len([q for q in names(a) if q in U]))
    return dict(M=M,hid=hid,got=got,U=U,un=un,K=K,sol=sol,left=left,T=T,pure=[i for i in un if not hides(hid[i],hid,set(M))])
if __name__=="__main__":
    S={}
    for r in R:
        p=plan(r)
        for n,t in p["T"].items(): S[r["world"],n]=t
    N=[t for t in S.values() if t["need"]]; print("left and needing a hidden operation",len(N),"| left and all known",sum(t["unknown"]==0 for t in S.values()),"of them among the 112",sum(t["unknown"]==0 for t in N))
    print("ceiling K, among the 112: all known",sum(t["unknown"]==0 and t["K"]<=8 for t in N),"+ one unknown call, calls a K law, short enough",sum(t["unknown"]==1 and t["callsK"] and t["K"]<=4 for t in N))
    print("ceiling all laws, among the 112: nothing unknown left outside the boxes",sum(t["out"]==0 for t in N),"+ one unknown call left",sum(t["out"]==1 for t in N),"| more",sum(t["out"]>1 for t in N))
    print("ceiling hidden operations given, no laws: at most 8 words",sum(t["own"]<=8 and t["unknown"]>0 for t in N),"| arm sizes K",sum(t["callsK"] and t["unknown"]<=1 for t in S.values()),"all",len(N))
