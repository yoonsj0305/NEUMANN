"""Was the lower principle ever NEEDED? Counts from stored runs only.  python3 needed.py"""
import json,glob,os,collections,statistics as st
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../results/"); C=S+"L3/causes/"; J=lambda f:json.load(open(f))
n=e=0
for f in sorted(glob.glob(C+"raw/[HL][0-9].json")):
    w=J(f)
    for i,h in enumerate(w["funnel"]):
        if h["layer"]>1: n+=1; e+=sum(r["reset"]=="V" for r in w["rows"] if i in r["use"])>=2
print(f"layered worlds (ABS): principles of layer 2-3 that appear in at least 2 problems solved with NOTHING learned: {e} of {n}")
t=collections.Counter()
for f in sorted(glob.glob(C+"levels_raw/L*.json")):
    w=J(f)
    for i,(s,l) in enumerate(w["meta"]):
        g=lambda a:w["arms"][a]["v"][i][0]=="V"; t[l,"problems"]+=1; t[l,"nothing learned"]+=g("RESET|0"); t[l,"lower layers given"]+=l>1 and not g("RESET|0") and (g("ORACLE1|0") or (l==3 and g("ORACLE12|0")))
print("  layer 2-3 problems solved with nothing learned",{l:f'{t[l,"nothing learned"]}/{t[l,"problems"]}' for l in(2,3)},"| opened by giving the layers below",{l:t[l,"lower layers given"] for l in(2,3)})
F,L=([J(f"{S}LOOP0/{c}_w{i}.json") for i in range(1,6)] for c in("F3M","L"))
print("LOOP-0 (every principle is itself posed), 25 tasks a layer: layer, solved with knowledge, of those not solved by 3M nodes without; median operations written / written out in full")
for l in range(1,7):
    a=[(i,k,v) for i,d in enumerate(L) for k,v in d["solved"].items() if v["level"]==l]; print("  ",l,len(a),sum(k not in F[i]["solved"] for i,k,_ in a),st.median(v["size"] for *_,v in a),st.median(v["expanded"] for *_,v in a))
m=lambda D,z:st.median(v["nodes"] for d in D for v in d["solved"].values() if v["size"]==z); print("  nodes to reach a 4-operation law: without knowledge",round(m(F,4)),"| with the growing vocabulary",round(m(L,4)),"| largest law written",max(v["size"] for d in L for v in d["solved"].values()),"written out",max(v["expanded"] for d in L for v in d["solved"].values()))
print("LOOP-1 hier (other worlds), solved of 15 a layer:",{c:[sum(v["level"]==l for w in(1,2,3) for v in J(f"{S}LOOP1/{c}_hier_w{w}.json")["solved"].values()) for l in range(1,7)] for c in "FL"})
for d in("list","int"): print(f"LOOP-2 {d} (middle principles hidden), of 85:",{c:sum(len(J(f"{S}LOOP2/{c}_{d}_latent_w{w}.json")["solved"]) for w in range(1,6)) for c in("F","L","M","A","B","J","O")},"CPU s",{c:round(sum(J(f"{S}LOOP2/{c}_{d}_latent_w{w}.json")["cpu"] for w in range(1,6))) for c in("F","L","L8","B","J","O")})
