"""reads out/judged.json and answers the questions of the contract"""
import json,sys,numpy as np,os
J=json.load(open(sys.argv[1])); hs=list(J); g=lambda v:float(np.exp(np.mean(np.log(v)))); f=lambda h,k:J[h]["fore"][k]["mean"]
print("== machines: real causes / agreement / nothing"); ways=list(J[hs[0]]["mach"])
for w in ways: t=[J[h]["mach"][w]["total"] for h in hs]; print(f"{w:9}",*[f"{h}:{a}/{b:.2f}/{c}" for h,(a,b,c) in zip(hs,t)],"| sum",sum(x[0] for x in t),round(sum(x[1] for x in t),2),sum(x[2] for x in t))
for h in hs: print("  ",h,J[h]["days"],"days",[tuple(z) for z in J[h]["mach"]["S mended"]["each"]],J[h]["fail"] or "")
print("== relations"); 
for s in "0123": z=[t for h in hs for t in J[h]["ties"][s]]; print("moved by",s,"days: formed",len(z),"hold on the unseen part",sum(t[-1]>0 for t in z))
for h in hs:
    for t in J[h]["ties"]["0"]: print("  ",h,t)
print("== what comes next: mean loss, by home, ratio to `same` with the full experience"); base={h:f(h,"same|None|own") for h in hs}
for k in J[hs[0]]["fore"]: print(f"{k:16}",*[f"{f(h,k):7.2f}" for h in hs],"| ratio",round(g([f(h,k)/base[h] for h in hs]),4),"by horizon",[round(g([J[h]['fore'][k]['by'][q]/J[h]['fore']['same|None|own']['by'][q] for h in hs]),3) for q in range(4)])
def vs(a,b): r=[f(h,a)/f(h,b) for h in hs]; print(f"{a} against {b}: ratio {g(r):.4f}, better in {sum(x<1 for x in r)}/{len(hs)}",[round(x,3) for x in r])
print("== questions")
for d in("None","2"):
    for a,b in((f"E+R+N|{d}|all",f"E+R|{d}|all"),(f"E+R+N|{d}|all",f"E+R+L|{d}|all"),(f"E+R+N|{d}|all",f"E+R+R|{d}|all"),(f"E+N|{d}|all",f"E+R|{d}|all"),(f"N|{d}|all",f"R|{d}|all"),(f"N|{d}|own",f"L|{d}|own"),(f"N|{d}|all",f"N|{d}|own"),(f"R|{d}|all",f"R|{d}|own"),(f"R|{d}|all",f"R|{d}|two"),(f"N|{d}|all",f"N|{d}|two"),(f"E+R|{d}|all",f"R|{d}|all"),(f"E|{d}|own",f"same|{d}|own"),(f"R|{d}|own",f"N|{d}|own")): vs(a,b)
vs("E+R|2|all","N|None|own"); vs("E+R|None|all","F|None|own")
print("== days of experience and known kinds (cpu, machines, real, agreement, nothing)")
for k in J[hs[0]]["curve"]: z=[J[h]["curve"][k] for h in hs]; print(f"{k:14}",*[f"{h}:{a[2]}/{a[3]:.2f}" for h,a in zip(hs,z)],"| sum",sum(a[2] for a in z),round(sum(a[3] for a in z),2),"cpu",round(sum(a[0] for a in z),2))
print("== cost"); ks=sorted({k for h in hs for k in J[h]["cost"]}); print({k:round(sum(J[h]["cost"].get(k,0) for h in hs),1) for k in ks})
print("== the same kind in different homes: is the machine with the nearest laws in another home the same sort of appliance?")
Z=[(h,z[1].rsplit("_",1)[0] if h[0]!="u" else z[1],l) for h in hs for z,l in zip(J[h]["mach"]["S mended"]["each"],J[h]["mach"]["S mended"]["laws"]) if z[2]>=.5]
word=lambda q:"fridge" if "frige" in q or "fridge" in q or "refrig" in q else "washer" if "wash" in q and "dish" not in q else "dishwasher" if "dish" in q else q
hit=luck=n=0
for h,a,l in Z:
    o=[(sum(((x-y)/w)**2 for x,y,w in zip(l,m,(.35,.5,.8))),b) for k,b,m in Z if k!=h]; same=[word(b)==word(a) for _,b in o]
    if any(same): n+=1; hit+=word(min(o)[1])==word(a); luck+=sum(same)/len(same)
print("found",len(Z),"with a partner elsewhere",n,"nearest is the same sort",hit,"by luck",round(luck,1))
