"""SR10 report: census E, conditions A/B/C/A1/D on the 92 consumed attempts, reading rules R1-R4 (contract)."""
import json, time
from collections import Counter, defaultdict
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s7_axiom as S7, l3s10_diag as DG

SPEC = DG.SPEC
CACHE = {}


def judge(dom, fam, seed, spec):
    if spec is None:
        return "UNSOLVED"
    key = (dom, fam, seed, json.dumps(spec, sort_keys=True))
    if key in CACHE:
        return CACHE[key]
    loop3.set_dom(dom)
    D, desc = VK.domain(dom, SPEC[dom]); stress = E1.stress_inputs(dom)
    ref = S.FAMILIES[dom][fam]; pred = S7.predictor(spec)
    k = VK.certify_core(D, desc, pred, ref)
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
    aw = sum(pred(u) != ref(u) for u in R3.audit_inputs(dom, seed) if u not in obs)
    st = VK.certify_core(stress, "stress", pred, ref)
    CACHE[key] = "VERIFIED" if k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN" else "WRONG"
    return CACHE[key]


rep = {"census": {}, "attempts": []}
for dom in ("nat", "list", "rel"):
    cen = json.load(open(f"{DG.OUT}/census_{dom}.json"))
    fams = [f for d, f in S7.PAIRS if d == dom]
    anyrel = {c["F"] for c in cen}
    devrel_cons = {c["F"] for c in cen if c["F_set"] == "consumed" and c["G_set"] == "dev"}
    rep["census"][dom] = {"families": len(fams), "relevant_pairs": len(cen), "families_with_any_relevant": len(anyrel),
                          "consumed_with_relevant_dev_concept": sorted(devrel_cons),
                          "pairs": [(c["F"], c["G"], c["t"]) for c in cen]}
    A = json.load(open(f"results/L3/sr9/runs/LIBwithout_{dom}.json"))["results"]
    B = json.load(open(f"results/L3/sr9/runs/LIBwith_{dom}.json"))["results"]
    lib = DG.learned_library(dom)
    try:
        C = json.load(open(f"{DG.OUT}/crun_{dom}.json"))
    except FileNotFoundError:
        C = {}
    for key in sorted(A):
        fam, seed = key.split("|")
        a, b = A[key], B[key]
        row = {"domain": dom, "family": fam, "seed": seed,
               "A": judge(dom, fam, seed, a["spec"]), "A_form": a["spec"] and a["spec"]["form"], "A_L_T": a["L_T"], "A_cpu": a["cpu"],
               "B": judge(dom, fam, seed, b["spec"]), "B_form": b["spec"] and b["spec"]["form"], "B_cpu": b["cpu"],
               "B_from_library": bool(b["spec"] and str(b["spec"].get("concept_family", "")).startswith("lib:")),
               "relevant_any": sorted({c["G"] for c in cen if c["F"] == fam}),
               "relevant_dev": sorted({c["G"] for c in cen if c["F"] == fam and c["G_set"] == "dev"})}
        best = None
        for c in cen:
            if c["F"] == fam and c["G_set"] == "dev" and c["G"] in lib[seed]:
                spec = {"form": "C1", "concept_family": c["G"], "concept": lib[seed][c["G"]]["spec"], "t": c["t"], "size": c["size"]}
                o = judge(dom, fam, seed, spec)
                lt = S7.LT(spec, len(lib[seed]))
                if best is None or (o == "VERIFIED", -lt) > (best[1] == "VERIFIED", -best[2]):
                    best = (c["G"], o, lt)
        row["D"] = best[1] if best else "NO_RELEVANT_DEV_CONCEPT"
        row["D_concept"], row["D_L_T"] = (best[0], round(best[2], 1)) if best else (None, None)
        for cond in ("C", "A1"):
            r = C.get(f"{cond}|{fam}|{seed}")
            row[cond] = judge(dom, fam, seed, r["spec"]) if r else None
            row[cond + "_form"] = r["spec"]["form"] if r and r["spec"] else None
            row[cond + "_cpu"] = r["cpu"] if r else None
        rep["attempts"].append(row)

rows = rep["attempts"]
unsolvedA = [r for r in rows if r["A"] != "VERIFIED"]
R1 = sum(1 for r in unsolvedA if r["relevant_dev"])
R2 = [r for r in rows if r["A"] == "VERIFIED" and r["D"] == "VERIFIED" and r["D_L_T"] is not None and r["A_L_T"] is not None
      and r["D_L_T"] < r["A_L_T"] and not r["B_from_library"]]
R3_comb = [r for r in rows if r["D"] == "VERIFIED" and r["C"] not in (None, "VERIFIED")]
R3_sel = [r for r in rows if r["C"] == "VERIFIED" and r["B"] != "VERIFIED"]
R4 = [r for r in unsolvedA if not r["relevant_any"]]
rep["readings"] = {
    "A_unsolved": len(unsolvedA),
    "R1 unsolved-in-A with a relevant learned (dev) concept": R1,
    "R2 solved-in-A where the library C1 law is shorter (MDL) but B kept the direct law": len(R2),
    "R2 detail": [(r["domain"], r["family"], r["seed"], r["A_form"], r["A_L_T"], r["D_concept"], r["D_L_T"]) for r in R2],
    "R3 combination not found (D yes, C no)": len(R3_comb),
    "R3 selection failure (C yes, B no)": len(R3_sel),
    "R4 unsolved-in-A with no relevant concept even among all references": len(R4),
    "R4 detail": sorted({(r["domain"], r["family"]) for r in R4}),
    "counts": {k: dict(Counter(r[k] for r in rows)) for k in ("A", "B", "C", "A1", "D")},
    "B_from_library": sum(r["B_from_library"] for r in rows),
}
json.dump(rep, open(f"{DG.OUT}/report.json", "w"), indent=1, default=str)
print(json.dumps({"census": {d: {k: v for k, v in c.items() if k != "pairs"} for d, c in rep["census"].items()},
                  "readings": rep["readings"]}, indent=1, default=str, ensure_ascii=False))
