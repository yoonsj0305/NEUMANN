"""LOOP-1 judge (pre-registered in results/LOOP1/LOOP1_PREREG.md). Usage: python3 loop1_judge.py"""
import json, os, statistics as st
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "LOOP1")
PLAN = {"hier": "FLM", "mixed": "FLM", "flat": "FL", "sparse": "FLMS"}
K = [1, 2, 3]


def load(c, wt, k):
    d = json.load(open(os.path.join(D, f"{c}_{wt}_w{k}.json")))
    s = d["solved"]
    return {"n": len(s), "posed": len(d.get("posed", d["levels"])), "cpu": d["cpu"],
            "false": sum(1 for v in s.values() if not v["final_exact"]), "vocab": d["hist"][-1]["vocab"]}


R = {(c, wt, k): load(c, wt, k) for wt, cs in PLAN.items() for c in cs for k in K}
G = {wt: [R["L", wt, k]["n"] - R["F", wt, k]["n"] for k in K] for wt in PLAN}
Gn = {wt: st.mean((R["L", wt, k]["n"] - R["F", wt, k]["n"]) / R["F", wt, k]["posed"] for k in K) for wt in PLAN}
c1 = all(g >= 5 for g in G["hier"])
c2 = all(g <= 1 for g in G["flat"])
c3 = st.mean(G["hier"]) > st.mean(G["mixed"]) > st.mean(G["flat"])
P1 = c1 and c2 and c3
dM = {wt: [R["M", wt, k]["n"] - R["L", wt, k]["n"] for k in K] for wt in PLAN if "M" in PLAN[wt]}
c4 = sum(dM["sparse"]) >= 3
c5 = all(x >= -1 for v in dM.values() for x in v)
P2 = c4 and c5
c6 = Gn["sparse"] < 0.5 * Gn["hier"]
P3 = c6
c7 = sum(r["false"] for r in R.values()) == 0
out = {"runs": {f"{c}_{wt}_w{k}": v for (c, wt, k), v in R.items()},
       "G_L_minus_F": G, "G_per_posed_mean": Gn, "M_minus_L": dM,
       "criteria": {"1_hier_G>=5_each": c1, "2_flat_G<=1_each": c2, "3_monotone_hier>mixed>flat": c3,
                    "4_sparse_sum(M-L)>=3": c4, "5_M>=L-1_every_world": c5,
                    "6_sparse_Gn<0.5*hier_Gn": c6, "7_zero_false_accepts": c7},
       "answers": {"P1": ("예" if P1 else "아니오") if c7 else "미정", "P2": ("예" if P2 else "아니오") if c7 else "미정",
                   "P3": ("예" if P3 else "아니오") if c7 else "미정"}}
json.dump(out, open(os.path.join(D, "loop1_verdict.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: out[k] for k in ("G_L_minus_F", "G_per_posed_mean", "M_minus_L", "criteria", "answers")},
                 indent=1, ensure_ascii=False))
