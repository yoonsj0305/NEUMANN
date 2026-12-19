"""AR30 evaluation (contract results/L3/L3_AR30_CONTRACT.md)."""
import json, collections, os, subprocess
R21 = "results/L3/ar21/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
ALL = ["X21", "X22", "R24", "L26"] + SETS
RUNS = {("cold", "C28"): "runs_cold", ("cold", "C29R"): "runs_cold", ("cold", "C29"): "runs_cold", ("cold", "C30"): "runs_cold",
        ("warm", "C29R"): "runs_warm", ("warm", "C29"): "runs_warm", ("warm", "C30"): "runs_warm", ("warm-pyc", "C30"): "runs_warm_pyc"}
load = lambda d, s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"results/L3/ar30/{d}/{s}_{a}.json"))}
D = {k: {s: load(d, s, k[1]) for s in ALL} for k, d in RUNS.items()}
c16 = {s: {(e["name"], e["generation"]): e for e in json.load(open(f"{R21}/{s}_C16.json"))} for s in SETS}
out = {}
ref = D[("cold", "C28")]
for k, X in D.items():
    rows = [e for s in ALL for e in X[s].values()]
    loss = [[s, kk[0]] for s in SETS for kk in c16[s] if c16[s][kk]["verdict"] == "VERIFIED" and X[s][kk]["verdict"] != "VERIFIED"]
    neww = [[s, kk[0]] for s in SETS for kk in c16[s] if X[s][kk]["verdict"] == "WRONG" and c16[s][kk]["verdict"] != "WRONG"]
    diff = [[s, kk[0], ref[s][kk]["verdict"], X[s][kk]["verdict"]] for s in ALL for kk in ref[s] if ref[s][kk]["verdict"] != X[s][kk]["verdict"]]
    ev = lambda e, f: (e.get("evidence") or {}).get(f) or 0
    dec = collections.Counter()
    for e in rows:
        dec["task"] += e["worker_task_cpu"] or 0
        dec["exact"] += ev(e, "cpu_exact"); dec["search"] += ev(e, "cpu_search")
        dec["verify"] += max(0, ev(e, "cpu_solve") - ev(e, "cpu_exact") - ev(e, "cpu_search") - ev(e, "cpu_vals"))
        dec["construct"] += sum((c.get("cpu") or 0) for c in e.get("struct_calls") or []) + ((e.get("fact") or {}).get("cpu") or 0)
        dec["consts"] += ev(e, "cpu_consts_total")
        dec["process"] += e.get("process_cpu") or 0
    dec["rest(incl. boot)"] = dec["task"] - dec["exact"] - dec["search"] - dec["verify"] - dec["construct"]
    out["|".join(k)] = {"loss_vs_C16": loss, "new_wrong": neww, "diff_vs_C28cold": diff,
                        "verdicts": dict(collections.Counter(e["verdict"] for e in rows)),
                        "cpu": {a: round(b, 1) for a, b in dec.items()}, "queries": sum(e["queries"] for e in rows)}
def tot(k): return out[k]["cpu"]["task"]
out["ratios"] = {"warm C30/C29R": round(tot("warm|C30") / tot("warm|C29R"), 3), "warm C29R/C29": round(tot("warm|C29R") / tot("warm|C29"), 3),
                 "cold C29R/C28": round(tot("cold|C29R") / tot("cold|C28"), 3), "cold C30/C28": round(tot("cold|C30") / tot("cold|C28"), 3),
                 "warm C30/cold C28": round(tot("warm|C30") / tot("cold|C28"), 3), "warm-pyc C30/cold C28": round(tot("warm-pyc|C30") / tot("cold|C28"), 3),
                 "warm-pyc C30/warm C30": round(tot("warm-pyc|C30") / tot("warm|C30"), 3)}
json.dump(out, open("results/L3/ar30/summary.json", "w"), indent=1)
for k, v in out.items():
    print(k, {a: b for a, b in v.items() if a not in ("diff_vs_C28cold",)} if isinstance(v, dict) and "cpu" in v else v, "diffs", len(v.get("diff_vs_C28cold", [])) if isinstance(v, dict) and "cpu" in v else "")
