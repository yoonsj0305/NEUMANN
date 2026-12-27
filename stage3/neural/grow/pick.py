"""which operation to block in each world, by the rule of the contract"""
import json
R=json.load(open("run/judged.json"))
for w in range(1,6):
    q=R[f"E_w{w}"]; M=q["made"]; later={m["name"]:sum(m["name"] in k["via"] for k in M) for m in M}; best=max(M,key=lambda m:(later[m["name"]],len(m["elsewhere"]) if not max(later.values()) else 0,-int(m["name"][1:]))) if M else None
    print(w,best and best["name"],"later ops through it",later.get(best["name"]),"used right elsewhere",best["elsewhere"],"human",best["human"],"| lineage",{m["name"]:m["via"] for m in M if m["via"]})
