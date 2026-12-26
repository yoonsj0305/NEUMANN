"""the numbers of the contract, from the judged files.  cost of a cell: for each problem the cpu second at which its right solution was found, or the limit; averaged over the problems"""
import json,sys; LIM=80.
J={d:json.load(open(d+"/judged.json")) for d in("run","life")}; W=[f"e{n}" for n in range(1,7)]; H_=[f"h{n}" for n in range(3,8)]
q=lambda d,a,w:J[d][f"{a}_w{w}"]; right=lambda d,a,w:len(q(d,a,w)["right"]); cost=lambda d,a,w:sum(min(q(d,a,w)["times"].get(str(i),LIM),LIM) if i in q(d,a,w)["right"] else LIM for i in range(17))/17
life=lambda a,w:("run",a,w) if w=="e1" else ("life",a,w)
def line(nm,k,ws): r=[right(*k(w)) for w in ws]; c=[cost(*k(w)) for w in ws]; x=sum(len(q(*k(w))["wrong"]) for w in ws); print(f"{nm:22s} right {r} = {sum(r)}  wrong {x}  cost {[round(z) for z in c]} mean {sum(c)/len(c):.1f}"); return r,c
def pair(n1,a,n2,b): w=lambda i,s:sum(s*(x-y)>0 for x,y in zip(a[i],b[i])); print(f"   {n1} against {n2}: right {sum(a[0])-sum(b[0]):+d} (worlds more {w(0,1)}, fewer {w(0,-1)}); cost {(sum(a[1])/sum(b[1])-1)*100:+.0f}% (worlds cheaper {w(1,-1)}, dearer {w(1,1)})")
print("each world from nothing"); F={a:line(a,lambda w,a=a:("run",a,w),W) for a in("D","P","P-e","P-z","P-i","T")}
for b in("D","P-e","P-z","P-i"): pair("P",F["P"],b,F[b])
print("the language carried from world to world"); C={a:line(a+" carried",lambda w,a=a:life(a,w),W) for a in("D","P","P-e")}
S={k:([v[0][i] for i in range(1,6)],[v[1][i] for i in range(1,6)]) for k,v in list(F.items())+[("c"+a,z) for a,z in C.items()]}
print("worlds 2-6 only"); pair("P carried",S["cP"],"P fresh",S["P"]); pair("D carried",S["cD"],"D fresh",S["D"]); pair("P carried",S["cP"],"D carried",S["cD"]); pair("P carried",S["cP"],"P-e carried",S["cP-e"]); pair("P carried",S["cP"],"T",S["T"])
print("hidden operations, human language given"); h=line("P",lambda w:("run","P",w),H_); print("   needing a new form",sum(len(q("run","P",w)["need"]) for w in H_),"of",sum(q("run","P",w)["of_need"] for w in H_)); print("human language and this loop"); line("TP",lambda w:("run","TP",w),range(1,6))
ax={}
for d in J:
    for k,v in J[d].items():
        for s,n in v["axioms"]["count"].items(): z=ax.setdefault(s,[0,0]); z[0]+=n; z[1]+=v["axioms"]["false"].get(s,0)
print("statements (all cells): status -> number, found false on the judge's lists",ax,"withdrawn by the system itself",sum(v["axioms"]["withdrawn"] for d in J for v in J[d].values()))
st=lambda d,a,w,k:q(d,a,w)["stat"].get(k,0)
for nm,k in(("P",lambda w:("run","P",w)),("P-e",lambda w:("run","P-e",w)),("P carried",lambda w:life("P",w)),("P-e carried",lambda w:life("P-e",w))): print(f"{nm:12s}",{z:round(sum(st(*k(w),z) for w in W),1) for z in("visits","new states","alive","met","met_again","idle_proven","idle_seen","idle_shelf","done after all","new after all","grow_cpu","axioms_cpu","forming_cpu","cpu")})
print("operations held at the end of each world",{a:[len(json.load(open(("run" if w=="e1" else "life")+f"/{a}_w{w}.json"))["rules"]) for w in W] for a in("D","P","P-e")})
