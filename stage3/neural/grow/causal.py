"""blocking against repeating: which later operations and which right problems disappear"""
import json,glob
E=json.load(open("run/judged.json")); B=json.load(open("block/judged.json")); A=json.load(open("again/judged.json")); L=json.load(open("life/judged.json")); P=["","R2","R0","R2","R4","R7"]; k=lambda m:json.dumps(m["beh"])
for w in range(1,6):
    e=E[f"E_w{w}"]; b=next(v for v in B.values() if v["world"]==w); a=A[f"E_w{w}"]; nm=[m["name"] for m in e["made"]]; i=nm.index(P[w]); later=e["made"][i+1:]; bs={k(m) for m in b["made"]}; as_={k(m) for m in a["made"]}
    print(f"w{w} blocked {P[w]} = {e['made'][i]['human']} | right: first {len(e['right'])}, again {len(a['right'])}, blocked {len(b['right'])}; wrong {len(e['wrong'])},{len(a['wrong'])},{len(b['wrong'])} | lost {sorted((set(e['right'])&set(a['right']))-set(b['right']))} gained {sorted(set(b['right'])-set(e['right'])-set(a['right']))} | later operations {len(later)}: again {sum(k(m) in as_ for m in later)}, blocked {sum(k(m) in bs for m in later)}; vanished only when blocked",[(m["name"],m["human"],"through" if P[w] in m["via"] else "") for m in later if k(m) in as_ and k(m) not in bs],"| generations",max([m["gen"] for m in e["made"]]))
cf=sum(len(E[f"E_w{w}"]["right"]) for w in range(1,6)); c=lambda R,w:R[f"E_w{w}"]
print("carried on: right",[len(c(L,w)["right"]) for w in range(1,6)],"wrong",[len(c(L,w)["wrong"]) for w in range(1,6)],"new operations",[len(c(L,w)["made"]) for w in range(1,6)],"cpu",[c(L,w)["stat"]["cpu"] for w in range(1,6)]); print("fresh:      right",[len(c(E,w)["right"]) for w in range(1,6)],"again",[len(c(A,w)["right"]) for w in range(1,6)],"new operations",[len(c(E,w)["made"]) for w in range(1,6)],"cpu",[c(E,w)["stat"]["cpu"] for w in range(1,6)])
import collections
t=lambda F,w:sorted(z["at"] for z in json.load(open(F))["found"])
for w in range(1,6): x,y=t(f"life/E_w{w}.json",w),t(f"run/E_w{w}.json",w); print(f"  w{w} cpu when the n-th problem fell, carried",x,"fresh",y)
