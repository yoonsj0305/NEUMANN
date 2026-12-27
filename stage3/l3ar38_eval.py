"""AR38 evaluation (contract results/L3/L3_AR38_CONTRACT.md)."""
import json, collections
R = "results/L3/ar38/runs"
ALL = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
load = lambda s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{R}/{s}_{a}.json"))}
out = {"loss": [], "new_wrong": [], "gain": [], "gain_bidir": [], "bidir_adopted": []}
agg = collections.Counter()
for s in ALL:
    a, b = load(s, "C29R"), load(s, "C38")
    for k in a:
        va, vb = a[k]["verdict"], b[k]["verdict"]
        src = (b[k].get("spec") or {}).get("src")
        if va == "VERIFIED" and vb != "VERIFIED": out["loss"].append([s, k[0], vb])
        if vb == "WRONG" and va != "WRONG": out["new_wrong"].append([s, k[0], va])
        if vb == "VERIFIED" and va != "VERIFIED":
            out["gain"].append([s, k[0], va, src])
            if src == "bidir": out["gain_bidir"].append([s, k[0]])
        if src == "bidir": out["bidir_adopted"].append([s, k[0], vb])
        bd = (b[k].get("evidence") or {}).get("bidir") or {}
        agg["bidir_found"] += bd.get("bidir_found", 0); agg["bidir_added"] += bd.get("bidir_added", 0); agg["bidir_cpu"] += bd.get("bidir_cpu", 0)
        agg["cpu_C29R"] += a[k]["worker_task_cpu"] or 0; agg["cpu_C38"] += b[k]["worker_task_cpu"] or 0
        agg["q_C29R"] += a[k]["queries"]; agg["q_C38"] += b[k]["queries"]
        agg["V_C29R"] += va == "VERIFIED"; agg["V_C38"] += vb == "VERIFIED"; agg["W_C29R"] += va == "WRONG"; agg["W_C38"] += vb == "WRONG"
out["agg"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in agg.items()}
L = json.load(open("results/L3/ar38/laws.json")); acq = sum(L[d]["cpu"] for d in L)
out["lifecycle"] = {"acquisition": round(acq, 1), "C38_run": out["agg"]["cpu_C38"], "C38_total": round(acq + out["agg"]["cpu_C38"], 1), "C29R": out["agg"]["cpu_C29R"]}
out["answer_yes"] = not out["loss"] and not out["new_wrong"] and len(out["gain_bidir"]) > 0
json.dump(out, open("results/L3/ar38/summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
