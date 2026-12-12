"""LOOP-2 judge (pre-registered in results/LOOP2/LOOP2_PREREG.md). Usage: python3 loop2_judge.py"""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "LOOP2")
DOMS, K = ("list", "int"), [1, 2, 3, 4, 5]
LAT = ["F", "L", "L8", "M", "A", "B", "J", "O"]
FLAT = ["F", "B", "J"]


def load(c, dom, wt, k):
    return json.load(open(os.path.join(D, f"{c}_{dom}_{wt}_w{k}.json")))


out, ans = {"domains": {}}, {}
false_total = 0
for dom in DOMS:
    R = {(c, k): load(c, dom, "latent", k) for c in LAT for k in K}
    Fl = {(c, k): load(c, dom, "flat", k) for c in FLAT for k in K}
    n = lambda r: len(r["solved"])
    ids = lambda r: set(r["solved"])
    false_total += sum(1 for r in list(R.values()) + list(Fl.values()) for v in r["solved"].values() if not v["final_exact"])
    table = {c: [n(R[c, k]) for k in K] for c in LAT}
    flat = {c: [n(Fl[c, k]) for k in K] for c in FLAT}
    # Q (joint induction)
    disc = [sum(1 for l in R["J", k]["latents"] if not l["equals_posed"]) for k in K]
    c1 = sum(1 for x in disc if x >= 1) >= 3
    c2a = sum(table["J"]) - sum(table["B"]) >= 3
    only_j = [len(ids(R["J", k]) - set().union(*(ids(R[c, k]) for c in ("F", "L", "L8", "M", "A", "B")))) for k in K]
    c2b = sum(only_j) >= 2
    tg = sum(len(R["J", k]["ablation"]["targets"]) for k in K)
    lost = sum(len(R["J", k]["ablation"]["lost"]) for k in K)
    c3 = tg >= 2 and lost >= 0.5 * tg
    rec = sum(1 for k in K for l in R["J", k]["latents"] if l["built_on_latent"])
    c4 = rec >= 1
    loss = sum(flat["F"]) - sum(flat["J"])
    c5 = loss <= 3
    # P7 (self-tabulated relational semantics)
    d7 = [table["B"][i] - table["L8"][i] for i in range(len(K))]
    c7a = sum(d7) >= 5
    c7b = sum(1 for x in d7 if x >= 0) >= 4
    out["domains"][dom] = {"solved_latent": table, "solved_flat": flat, "J_latents_not_posed": disc,
                           "J_only_solved": only_j, "ablation_targets": tg, "ablation_lost": lost,
                           "latents_built_on_latent": rec, "flat_loss_F_minus_J": loss, "B_minus_L8": d7,
                           "cpu_latent": {c: [R[c, k]["cpu"] for k in K] for c in LAT},
                           "criteria": {"1_discovery": c1, "2a_J-B>=3": c2a, "2b_J_only>=2": c2b, "3_causal": c3,
                                        "4_recursion": c4, "5_flat_loss<=3": c5, "7a_B-L8>=5": c7a,
                                        "7b_B>=L8_in_4of5": c7b}}
    ans[dom] = {"Q": c1 and c2a and c2b and c3 and c4 and c5, "P7": c7a and c7b}
c6 = false_total == 0
out["false_accepts_total"] = false_total
f = lambda b: ("예" if b else "아니오") if c6 else "미정"
out["answers"] = {"Q_joint_induction": f(all(a["Q"] for a in ans.values())),
                  "P7_relational_semantics": f(all(a["P7"] for a in ans.values()))}
json.dump(out, open(os.path.join(D, "loop2_verdict.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
