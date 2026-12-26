"""AR31 evaluation (contract results/L3/L3_AR31_CONTRACT.md)."""
import json, collections
import sys
R21, R = "results/L3/ar21/runs", (sys.argv[1] if len(sys.argv) > 1 else "results/L3/ar31/runs")
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
ALL = ["X21", "X22", "R24", "L26"] + SETS
load = lambda s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{R}/{s}_{a}.json"))}
D = {a: {s: load(s, a) for s in ALL} for a in (("C29R", "C31E", "C29") if "runs_b" not in R else ("C29R", "C31E"))}
c16 = {s: {(e["name"], e["generation"]): e for e in json.load(open(f"{R21}/{s}_C16.json"))} for s in SETS}
out = {}
for a, X in D.items():
    rows = [e for s in ALL for e in X[s].values()]
    out[a] = {"loss_vs_C16": [[s, k[0]] for s in SETS for k in c16[s] if c16[s][k]["verdict"] == "VERIFIED" and X[s][k]["verdict"] != "VERIFIED"],
              "new_wrong": [[s, k[0]] for s in SETS for k in c16[s] if X[s][k]["verdict"] == "WRONG" and c16[s][k]["verdict"] != "WRONG"],
              "diff_vs_C29R": [[s, k[0], D["C29R"][s][k]["verdict"], X[s][k]["verdict"]] for s in ALL for k in X[s] if D["C29R"][s][k]["verdict"] != X[s][k]["verdict"]],
              "proved": sum(1 for e in rows if (e.get("status") or "").startswith("UNSOLVED(inexpressible")),
              "proved_tasks": sorted(e["name"] for e in rows if (e.get("status") or "").startswith("UNSOLVED(inexpressible")),
              "queries": sum(e["queries"] for e in rows), "cpu": round(sum(e["worker_task_cpu"] or 0 for e in rows), 1),
              "process_cpu": round(sum(e.get("process_cpu") or 0 for e in rows), 1),
              "reassess": {"tasks": sum(1 for e in rows if e.get("reassess")), "calls": sum((e.get("reassess") or {}).get("calls", 0) for e in rows),
                           "new_checked": sum((e.get("reassess") or {}).get("new_checked", 0) for e in rows),
                           "cpu": round(sum((e.get("reassess") or {}).get("cpu", 0) for e in rows), 3)}}
out["proved_same_set_C31E_C29"] = out["C31E"]["proved_tasks"] == out.get("C29", {}).get("proved_tasks", out["C31E"]["proved_tasks"])
out["unsolved_cpu"] = {a: round(sum(e["worker_task_cpu"] or 0 for s in ALL for e in D[a][s].values() if e["verdict"] == "UNSOLVED"), 1) for a in D}
out["cpu_by_set"] = {s: {a: round(sum(e["worker_task_cpu"] or 0 for e in D[a][s].values()), 1) for a in D} for s in ALL}
json.dump(out, open(R + "_summary.json", "w"), indent=1)
for k, v in out.items():
    print(k, {a: b for a, b in v.items() if a != "proved_tasks"} if isinstance(v, dict) and "cpu" in v else v)
