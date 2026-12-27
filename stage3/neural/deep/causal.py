"""blocking against repeating, the carried language, and the length of the explanation next to what was solved"""
import json,collections,sys; from ast import literal_eval as lit
J=lambda d:json.load(open(d+"/judged.json")); E,B,A,L,V=[J(d) for d in("run","block","again","life","given")]; P=["","R0","R2","R5","R4","R1"]; k=lambda m:json.dumps(m["beh"]); W=range(1,6)
for w in W:
    e=E[f"D_w{w}"]; b=next(v for v in B.values() if str(v["world"])==str(w)); a=A[f"D_w{w}"]; i=[m["name"] for m in e["made"]].index(P[w]); later=e["made"][i+1:]; bs={k(m) for m in b["made"]}; as_={k(m) for m in a["made"]}
    print(f"w{w} blocked {P[w]} = {e['made'][i]['human']} | right: first {len(e['right'])}, again {len(a['right'])}, blocked {len(b['right'])}; wrong {len(e['wrong'])},{len(a['wrong'])},{len(b['wrong'])} | lost {sorted((set(e['right'])&set(a['right']))-set(b['right']))} gained {sorted(set(b['right'])-set(e['right'])-set(a['right']))} | later operations {len(later)}: again {sum(k(m) in as_ for m in later)}, blocked {sum(k(m) in bs for m in later)}; vanished only when blocked",[(m["name"],m["human"]) for m in later if k(m) in as_ and k(m) not in bs],"| generations",max([m["gen"] for m in e["made"]]))
r=lambda R,a:[len(R[f"{a}_w{w}"]["right"]) for w in W]; x=lambda R,a:[len(R[f"{a}_w{w}"]["wrong"]) for w in W]
print("fresh",r(E,"D"),"again",r(A,"D"),"carried",r(L,"D"),"wrong",x(L,"D"),"new operations",[len(L[f"D_w{w}"]["made"]) for w in W],"| human language and this loop",r(V,"TD"),"wrong",x(V,"TD"),"made",[len(V[f"TD_w{w}"]["made"]) for w in W])
nodes=lambda p:0 if p=="x" else 1+(nodes(p[2]) if p[0]=="I" else sum(nodes(c) for c in p[1:]))
print("length of the explanation = size of the operations used in it + steps of the solutions, per solved problem")
for a in("D","D-r","D-b"):
    o=[]
    for w in W: d=json.load(open(f"run/{a}_w{w}.json")); S=[lit(p) if p!="'x'" else "x" for p in d["solved"].values()]; used={m for f in d["found"] for m in f["uses"]}; z={m["name"]:m["size"] for m in d["made"]}; o.append((sum(z[u] for u in used)+sum(map(nodes,S)),len(S)))
    print(" ",a,[round(l/n,1) for l,n in o],"all",round(sum(l for l,_ in o)/sum(n for _,n in o),2),"solved",sum(n for _,n in o))
