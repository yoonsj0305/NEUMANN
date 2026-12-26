"""AR39 evaluation (contract results/L3/L3_AR39_CONTRACT.md)."""
import json, collections
R = "results/L3/ar39/runs"
ALL = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
load = lambda d, s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{d}/{s}_{a}.json"))}
AR38L = [("S1", "S1-nat-3-g4"), ("S2", "S2-nat-5-g2"), ("S2", "S2-nat-5-g3"), ("S3", "S3-0-g4")]
AR38G = [("E2", "D2-2-wrong-g2"), ("R1", "R1-7-correct-g3"), ("S3", "S3-3-g3")]
out = {}
for arm in ("C39", "C39F"):
    o = {"loss": [], "new_wrong": [], "gain": [], "gain_bidir": []}; c = collections.Counter()
    for s in ALL:
        a, b = load(R, s, "C29R"), load(R, s, arm)
        for k in a:
            va, vb = a[k]["verdict"], b[k]["verdict"]; src = (b[k].get("spec") or {}).get("src")
            if va == "VERIFIED" and vb != "VERIFIED": o["loss"].append([s, k[0], vb])
            if vb == "WRONG" and va != "WRONG": o["new_wrong"].append([s, k[0], va])
            if vb == "VERIFIED" and va != "VERIFIED":
                o["gain"].append([s, k[0], va, src]); o["gain_bidir"] += [[s, k[0]]] if src == "bidir" else []
            bd = (b[k].get("evidence") or {}).get("bidir") or {}
            c["bidir_cpu"] += bd.get("bidir_cpu", 0); c["bidir_found"] += bd.get("bidir_found", 0); c["bidir_added"] += bd.get("bidir_added", 0)
            c["cpu"] += b[k]["worker_task_cpu"] or 0; c["cpu_C29R"] += a[k]["worker_task_cpu"] or 0
            c["q"] += b[k]["queries"]; c["q_C29R"] += a[k]["queries"]
            c["V"] += vb == "VERIFIED"; c["W"] += vb == "WRONG"; c["V_C29R"] += va == "VERIFIED"; c["W_C29R"] += va == "WRONG"
            c["bidir_adopted"] += src == "bidir"
    o["agg"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in c.items()}
    vm = {(s, k[0]): load(R, s, arm)[k]["verdict"] for s in ALL for k in load(R, s, arm)}
    o["AR38_losses_now"] = {f"{s}/{n}": vm.get((s, n)) for s, n in AR38L}
    o["AR38_bidir_gains_now"] = {f"{s}/{n}": vm.get((s, n)) for s, n in AR38G}
    out[arm] = o
fixed_only_C39 = [g for g in out["C39"]["gain_bidir"] if g not in out["C39F"]["gain_bidir"]]
out["P1_corrections_lost_in_C39F"] = fixed_only_C39
out["P0_yes"] = not out["C39"]["loss"] and not out["C39"]["new_wrong"] and len(out["C39"]["gain_bidir"]) > 0
L = json.load(open("results/L3/ar38/laws.json")); out["acquisition_cpu"] = round(sum(L[d]["cpu"] for d in L), 1)
json.dump(out, open("results/L3/ar39/summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
