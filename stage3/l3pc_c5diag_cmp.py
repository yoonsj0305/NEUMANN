"""Compare the diagnosis runs of the C-4 setting (C2c) and C5 (verdicts from the separate judge). Usage: python3 l3pc_c5diag_cmp.py"""
import json, os
import l3pc_judge as J
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "l3pc_c5eval.py")).read()
ns = {}
exec(src[:src.index("def load(name):")], ns)
ss = ns["ss"]
D = "results/L3/phaseC/diag"
LOST = {"REL": ["A008488", "A008499"], "REV": ["A008354", "A007729"]}
out = {}
for d in ("D2", "D1"):
    for s in ("REL", "REV"):
        p = [f"{D}/{d}_{c}_{s}.json" for c in ("C2c", "C5")]
        if not all(map(os.path.exists, p)):
            continue
        A, B = (json.load(open(x)) for x in p)
        va, vb = J.verdicts(A), J.verdicts(B)
        ta, tb = {t["id"]: t for t in A["tasks"]}, {t["id"]: t for t in B["tasks"]}
        order = [t["id"] for t in A["tasks"]]
        both = [i for i in va if va[i] == "VERIFIED" and vb[i] == "VERIFIED"]
        r = {"solved": [sum(x == "VERIFIED" for x in v.values()) for v in (va, vb)], "wrong": [sum(x == "WRONG" for x in v.values()) for v in (va, vb)],
             "lost": [i for i in order if va[i] == "VERIFIED" and vb[i] != "VERIFIED"], "gained": [i for i in order if vb[i] == "VERIFIED" and va[i] != "VERIFIED"],
             "new_wrong": [i for i in order if vb[i] == "WRONG" and va[i] != "WRONG"],
             "size": [(order.index(i), i, ss(ta[i]["struct"]), ss(tb[i]["struct"])) for i in both if ss(ta[i]["struct"]) != ss(tb[i]["struct"])],
             "struct_diff": [(order.index(i), i) for i in order if ta[i]["struct"] != tb[i]["struct"]],
             "contract_losses": {i: [va[i], vb[i], ta[i]["cpu"], tb[i]["cpu"]] for i in LOST[s]},
             "process_cpu": [A["totals"]["process_cpu"], B["totals"]["process_cpu"]]}
        if d == "D2":
            r["apps_both_verified"] = [sum(t[i]["apps"] for i in both) for t in (ta, tb)]; r["apps_all"] = [sum(x["apps"] for x in t.values()) for t in (ta, tb)]
            r["ratios"] = [round(r["apps_both_verified"][1] / r["apps_both_verified"][0], 4), round(r["apps_all"][1] / r["apps_all"][0], 4)]
        out[f"{d}_{s}"] = r
        print(d, s, json.dumps(r))
json.dump(out, open("results/L3/phaseC/c5_diag_streams.json", "w"), indent=1)
