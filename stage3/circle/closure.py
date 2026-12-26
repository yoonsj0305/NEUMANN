"""A recount; nothing is solved. If one unknown at a time could always be learned perfectly from a problem in which it is the only unknown, how far would that go?"""
import sys,json,os; H=os.path.dirname(os.path.abspath(__file__)); D=H+"/../neural/deep"; sys.path[:0]=[D]; os.chdir(D)
from worlds import build
def ops(p,hid,M,a):
    if p=="x": return a
    if p[0]=="I": ops(hid[p[1]],hid,M,a); return ops(p[2],hid,M,a)
    if p[0] in M: a.append(p[0])
    for c in p[1:]: ops(c,hid,M,a)
    return a
T=[0]*8; print("world | needing | solved by D | distinct unknowns per problem | reach with single calls only | reach when one operation may be called more than once | operations reached")
for w in("h3","h4","h5","h6","h7"):
    d,M,C,hid=build(w); po=[c for c in C if c[1]]; N={n:u for n,c in enumerate(po) if (u:=ops(c[2],hid,M,[]))}
    S={int(k) for k in json.load(open(f"run/D_w{w}.json"))["solved"]}&set(N)
    def reach(one):
        K=set()
        while True:
            new={u[0] for u in (([q for q in N[n] if q not in K]) for n in N) if u and len(set(u))==1 and (len(u)==1 or not one)}
            if not new: return K,sum(set(u)<=K for u in N.values())
            K|=new
    a,b=reach(True),reach(False); h=[sum(len(set(u))==k for u in N.values()) for k in(1,2,3,4)]
    used={q for u in N.values() for q in u}; print(w,len(N),len(S),h,a[1],b[1],f"{len(a[0])}/{len(b[0])} of {len(used)}")
    for i,v in enumerate([len(N),len(S),a[1],b[1],len(a[0]),len(b[0]),len(used),h[0]]): T[i]+=v
print("all: needing",T[0],"solved",T[1],"| one distinct unknown",T[7],"| reach single calls",T[2],"| reach repeated calls",T[3],"| operations",T[4],T[5],"of",T[6])
