"""AR29 evaluation (contract results/L3/L3_AR29_CONTRACT.md)."""
import json, collections
R21, R = "results/L3/ar21/runs", "results/L3/ar29/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
ALL = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
load = lambda s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{R}/{s}_{a}.json"))}
out = {}
D = {a: {s: load(s, a) for s in ALL} for a in ("C28", "C29", "C29R")}
for a in ("C29", "C29R"):
    loss, neww = [], []
    for s in SETS:
        c16 = {(e["name"], e["generation"]): e for e in json.load(open(f"{R21}/{s}_C16.json"))}
        for k in c16:
            if c16[k]["verdict"] == "VERIFIED" and D[a][s][k]["verdict"] != "VERIFIED": loss.append([s, k[0], D[a][s][k]["verdict"]])
            if D[a][s][k]["verdict"] == "WRONG" and c16[k]["verdict"] != "WRONG": neww.append([s, k[0]])
    diff = [[s, k[0], D["C28"][s][k]["verdict"], D[a][s][k]["verdict"]] for s in ALL for k in D["C28"][s] if D["C28"][s][k]["verdict"] != D[a][s][k]["verdict"]]
    out[a] = {"loss_vs_C16": loss, "new_wrong": neww, "diff_vs_C28": diff}
for a in ("C28", "C29", "C29R"):
    rows = [e for s in ALL for e in D[a][s].values()]
    out[a + "_cpu"] = {"total": round(sum(e["worker_task_cpu"] or 0 for e in rows), 1),
                       "by_set": {s: round(sum(e["worker_task_cpu"] or 0 for e in D[a][s].values()), 1) for s in ALL},
                       "struct_calls_ge1s": sum(1 for e in rows for c in (e.get("struct_calls") or []) if (c.get("cpu") or 0) >= 1.0),
                       "struct_cpu": round(sum((c.get("cpu") or 0) for e in rows for c in (e.get("struct_calls") or [])), 1),
                       "unsolved_cpu": round(sum(e["worker_task_cpu"] or 0 for e in rows if e["verdict"] == "UNSOLVED"), 1),
                       "queries": sum(e["queries"] for e in rows)}
rows = [(s, e) for s in ALL for e in D["C29"][s].values()]
fe = [(s, e) for s, e in rows if e.get("struct_feasibility")]
out["C29_feasibility"] = {"checked": len(fe), "infeasible": [[s, e["name"], e["struct_feasibility"]["need_lb"], e["struct_feasibility"]["available"],
                          D["C28"][s][(e["name"], e["generation"])]["verdict"], (D["C28"][s][(e["name"], e["generation"])]["spec"] or {}).get("form")]
                          for s, e in fe if not e["struct_feasibility"]["feasible"]]}
aw = [(s, e) for s, e in rows if e.get("active_witness")]
out["C29_active_witness"] = {"queried": len(aw), "refuted": sum(1 for s, e in aw if e["active_witness"].get("refuted")),
                             "no_refutation": sum(1 for s, e in aw if e["active_witness"].get("refuted") is False),
                             "tasks": [[s, e["name"], e["active_witness"], e["verdict"]] for s, e in aw]}
out["C29_proved"] = sum(1 for s, e in rows if (e.get("status") or "").startswith("UNSOLVED(inexpressible"))
la = [(s, e) for s, e in rows if e["verdict"] in ("VERIFIED", "WRONG") and ((e.get("queries_by_phase") or {}).get("verify", 0) + (e.get("queries_by_phase") or {}).get("construct", 0)) == 0]
out["La_with_budget"] = {"La_answers": len(la), "with_query_budget": sum(1 for s, e in la if not (s in SETS[4:] and e["generation"] == 1) and e["queries"] < 16)}
json.dump(out, open("results/L3/ar29/summary.json", "w"), indent=1, default=str)
for k, v in out.items(): print(k, v)
