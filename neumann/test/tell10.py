"""The tables of 0.10's last test, from its raw files: python3 test/tell10.py <folder with r/ and the lives>"""
import sys,os,json,re,glob,numpy as np; F=sys.argv[1]; J=lambda f:json.load(open(f)) if os.path.exists(f) else None
def T(R):
    R=list(R); K=[(k,z) for r in R for k,z in zip(r.get("known",[]),r.get("offs",[]))]
    return dict(n=len(R),right=sum(r["off"]<.03 for r in R),near=sum(r["off"]<.1 for r in R),sure_right=sum(r["law"] and r["off"]<.03 for r in R),sure_wrong=sum(r["law"] and r["off"]>=.03 for r in R),gross=sum(r["law"] and r["off"]>=.1 for r in R),laws_right=sum(z<.03 for r in R for z in r.get("offs",[])),known=sum(k for k,_ in K),known_wrong=sum(k and z>=.03 for k,z in K),known_gross=sum(k and z>=.1 for k,z in K),cpu=round(sum(r["cpu"] for r in R)),records=sum(r.get("asked",4) for r in R))
def both(A,B): I=[i for i in A if i in B and A[i]["off"]<.03 and B[i]["off"]<.03]; a,b=(sum(X[i]["cpu"] for i in I) for X in(A,B)); return len(I),round(a),round(b),round(b/max(a,1e-9),2)
def flips(A,B): return sum(B[i]["off"]<.03<=A[i]["off"] for i in A if i in B),sum(A[i]["off"]<.03<=B[i]["off"] for i in A if i in B)
def rd(f):
    o=[]
    for l in open(f):
        m=re.match(r"\d+ (\{.*\})",l)
        if m: o.append(eval(m[1],{"inf":float("inf"),"nan":float("nan")}))
    return o
out={}
base=J(f"{F}/r/main_none.json"); base={r["id"]:r for r in base["R"]} if base else {}
for f in sorted(glob.glob(f"{F}/r/main_*.json")+glob.glob(f"{F}/r/fac_*.json")+glob.glob(f"{F}/r/ord_*.json")):
    R={r["id"]:r for r in J(f)["R"]}; B={i:base[i] for i in R if i in base}; k=os.path.basename(f)[:-5]; out[k]=dict(T(R.values()),empty=T(B.values())["right"],empty_cpu=T(B.values())["cpu"],flips=flips(B,R),both=both(B,R)); print(k,out[k])
e=J(f"{F}/r/life_none.json"); e={r["id"]:r for r in e["R"]} if e else {}
if e: print("life, always empty",T(e.values()))
L={k:rd(f"{F}/{k}.txt") for k in("S0","S1","S2","S3","S4","W0","W1","W2","C0","C1") if os.path.exists(f"{F}/{k}.txt")}
for k,q in L.items():
    s=sum(float(x) for x in re.findall(r"slept \{'cpu': ([\d.]+)",open(f"{F}/{k}.txt").read())); ch=sum(r.get("chosen",0) for r in q); print(k,T(q),"sleep",round(s),"choosing",round(ch))
if e:
    print("\nin life against always empty, the same systems, by place in the life")
    for name,ks in(("asleep",["S0","S1","S2","S3","S4"]),("awake",["W0","W1","W2"])):
        ks=[k for k in ks if k in L and len(L[k])==157]
        for a,b in((0,16),(16,32),(32,64),(64,96),(96,128),(128,157),(0,157)):
            v=[(T(L[k][a:b]),T([e[r["id"]] for r in L[k][a:b]])) for k in ks]
            if v: print(name,f"{a+1}-{b}",{z:(round(np.mean([x[z] for x,_ in v]),1),round(np.mean([y[z] for _,y in v]),1)) for z in("right","sure_right","sure_wrong","laws_right","known_wrong","cpu")},"both solved cpu",[both({r['id']:e[r['id']] for r in L[k][a:b]},{r['id']:r for r in L[k][a:b]})[3] for k in ks])
json.dump(out,open(f"{F}/r/told.json","w"),indent=0)
