"""Counting only, from the raw files."""
import json,collections,math,ast
WHY=["written down","inside out of reach","operand out of reach","outside too deep","too little left"]
def text(f):
    """lane a was cut before its raw file was written; every problem's line is there"""
    out=[]
    for l in open(f):
        w,n,rest=l.split(" ",2); y=next((y for y in WHY if rest.startswith(y)),None)
        if y is None: continue
        d,g=rest[len(y):].split()[:2]; q=ast.literal_eval(rest[rest.index("{"):]); r=dict(world=w,n=int(n),written=y,given=g,arms={k:dict(kept=v[0]=="K",result={"r":"right","w":"wrong","n":"none"}[v[1]],itself=v.endswith("*"),cpu=0,making=0) for k,v in q.items()}); r["language suffices"]="suffices" in rest[:rest.index("{")]
        if d!="None": r["depth"]=int(d)
        out.append(r)
    return out
g0={(r["world"],r["problem"]):r for r in json.load(open("run/gate0_c1.json"))}; R=text("run/gate1_a.txt")+json.load(open("run/gate1_a2.json"))+json.load(open("run/gate1_b.json")); N=len(R); K=[(r["world"],r["n"]) for r in R]; C=collections.Counter
print("problems",N,"in",len({r["world"] for r in R}),"worlds"); z=[g0[k] for k in K]; print("GATE 0 | right",sum(q["result"]=="right" for q in z),"| the hidden operation itself",sum(bool(q.get("the operation itself")) for q in z),"| results",dict(C(q["result"] for q in z)),"| more time would do",sum(q.get("more_time",0)>0 for q in z))
print("written",dict(C(r["written"] for r in R)),"depths",dict(C(r.get("depth") for r in R)),"given",dict(C(r.get("given") for r in R)))
A=list(R[0]["arms"]); print(f"{'judge':24s} kept right itself wrong | right and the human language not enough | first choice refuted | cpu search, making")
for a in A:
    q=[r["arms"][a] for r in R]; print(f"{a:24s} {sum(x['kept'] for x in q):4d} {sum(x['result']=='right' for x in q):5d} {sum(bool(x.get('itself')) for x in q):5d} {sum(x['result']=='wrong' for x in q):5d} | {sum(x['result']=='right' and not r['language suffices'] for x,r in zip(q,R)):3d} | {sum(bool(x.get('first refuted')) for x in q):3d} | {sum(x['cpu'] for x in q):5.0f} {sum(x['making'] for x in q):5.0f}")
W=[r for r in R if r["written"]=="written down"]; print("kept by depth",{d:(sum(r["depth"]==d for r in W),{a:sum(r["arms"][a]["kept"] for r in W if r["depth"]==d) for a in A}) for d in(0,1,2,3)})
def pair(a,b,f): w=sum(f(r["arms"][a]) and not f(r["arms"][b]) for r in R); l=sum(f(r["arms"][b]) and not f(r["arms"][a]) for r in R); return w,l
for a,b in(("exact, partial","exact, all or nothing"),("network","linear"),("network","exact, partial"),("linear","exact, partial"),("network","short first wide"),("linear","short first wide"),("exact, partial","short first wide")): print(f"{a} against {b}: kept only by one {pair(a,b,lambda x:x['kept'])} right only by one {pair(a,b,lambda x:x['result']=='right')}")
for a in("linear","network","exact, partial"):
    c=C()
    for r,q in zip(R,z):
        x=r["arms"][a]
        if x["result"]=="right": c["solved"]+=1
        elif q["result"]!="right" and not q.get("more_time") or r["written"]=="too little left" or r.get("given")=="undecided": c["observation"]+=1
        elif r["written"]!="written down": c["form"]+=1
        elif q.get("more_time") or r.get("given")=="more time": c["computation"]+=1
        else: c["judgement"]+=1
    print("why",a,dict(c))
s=[(r,q) for r,q in zip(R,z) if q["result"]!="right"]; print("gate 0 failures: single places",sorted(q["single"] for _,q in s),"cells seen",sorted(q["cells"] for _,q in s))
