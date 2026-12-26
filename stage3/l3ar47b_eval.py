"""AR47b evaluation (I47b / I47bNOLIB / STD47b; C29R / I47MOFF of run 1) (contract results/L3/L3_AR47_CONTRACT.md). Reads runs only."""
import json, collections
A = "results/L3/ar47"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "S3N"]
REG = OLD + ["S4", "S5", "S6B", "S7", "S8B", "S9", "S10B", "S11", "S12B"]


def creg(s):
    if s in ("S11", "S12B"):
        return "results/L3/ar46/runs"
    if s in ("S9", "S10B"):
        return "results/L3/ar45/runs"
    if s in ("S7", "S8B"):
        return "results/L3/ar44/runs"
    return {"S4": "results/L3/ar41/runs", "S5": "results/L3/ar42/runs_new", "S6B": "results/L3/ar42/runs_new"}.get(s, "results/L3/ar40/runs")


rows = lambda p: {e["name"]: e for e in json.load(open(p))}
S = {a: rows(f"{A}/runs_b/S13_{a}.json") for a in ("I47b", "I47bNOLIB", "STD47b")}
S.update({a: rows(f"{A}/runs/S13_{a}.json") for a in ("C29R", "I47MOFF")})
kind = lambda n: n.split("-")[1].rstrip("0123456789")
gen = lambda n: int(n.rsplit("-g", 1)[1])
V = lambda e: e["verdict"] == "VERIFIED"
out = {"S13": {}}
for a, R in S.items():
    c = collections.Counter()
    for n, e in R.items():
        k = f"{kind(n)}_g1" if gen(n) == 1 else f"{kind(n)}_g2+"
        c[k + "_V"] += V(e); c[k + "_W"] += e["verdict"] == "WRONG"; c[k + "_n"] += 1
        c["cpu"] += e["worker_task_cpu"] or 0; c["q"] += e["queries"]
        c["cpu_" + kind(n)] += e["worker_task_cpu"] or 0
        iv = e.get("invention") or {}
        c["invention_calls"] += bool(iv); c["inventions"] += bool(iv.get("found")); c["invention_cpu"] += iv.get("cpu", 0) or 0
        c["trigger_" + str(iv.get("trigger"))] += bool(iv)
        c["uses_invented"] += '"REC"' in json.dumps(e.get("spec") or {}) and gen(n) > 1 and V(e)
    out["S13"][a] = {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items()}
I, C, NL, ST = S["I47b"], S["C29R"], S["I47bNOLIB"], S["STD47b"]
inv_g1 = [n for n in I if kind(n) == "INV" and gen(n) == 1]
inv_g2 = [n for n in I if kind(n) == "INV" and gen(n) > 1]
a_ = [n for n in inv_g1 if V(I[n]) and not V(C[n])]
b_ = [n for n in inv_g2 if V(I[n]) and not V(NL[n])]
both = [n for n in inv_g2 + inv_g1 if V(I[n]) and V(NL[n])]
cpuI, cpuN = sum(I[n]["worker_task_cpu"] or 0 for n in both), sum(NL[n]["worker_task_cpu"] or 0 for n in both)
lin_I = sum(I[n]["worker_task_cpu"] or 0 for n in inv_g1 + inv_g2); lin_N = sum(NL[n]["worker_task_cpu"] or 0 for n in inv_g1 + inv_g2)
solvedI = sum(V(I[n]) for n in inv_g1 + inv_g2); solvedN = sum(V(NL[n]) for n in inv_g1 + inv_g2)
loss = [n for n in C if V(C[n]) and not V(I[n])]; nw = [n for n in C if I[n]["verdict"] == "WRONG" and C[n]["verdict"] != "WRONG"]
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg_b/{s}_I47b.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if c1[n]["verdict"] == "WRONG" and c0[n]["verdict"] != "WRONG"]
g1both = [n for n in inv_g1 if V(I[n]) and V(ST[n])]
out["a_invention_causal"] = {"I47_only_vs_C29R_g1": a_, "count": len(a_), "of": len(inv_g1)}
out["b_reuse_causal"] = {"I47_only_vs_NOLIB_g2plus": b_, "count": len(b_), "of": len(inv_g2)}
out["c_lifecycle"] = {"both_solved": len(both), "cpu_I47": round(cpuI, 2), "cpu_NOLIB": round(cpuN, 2), "ratio": round(cpuN / cpuI, 2) if cpuI else None,
                      "lineage_cpu_per_solved_I47": round(lin_I / max(1, solvedI), 3), "lineage_cpu_per_solved_NOLIB": round(lin_N / max(1, solvedN), 3),
                      "queries_both_I47": sum(I[n]["queries"] for n in both), "queries_both_NOLIB": sum(NL[n]["queries"] for n in both)}
out["d_safety"] = {"S13_loss": loss, "S13_new_wrong": nw, "REG_loss": rl, "REG_new_wrong": rnw}
out["e_vs_standard"] = {"g1_both_solved": len(g1both), "invention_cpu_I47": round(sum((I[n].get("invention") or {}).get("cpu", 0) for n in g1both), 3),
                        "invention_cpu_STD47": round(sum((ST[n].get("invention") or {}).get("cpu", 0) for n in g1both), 3),
                        "task_cpu_I47": round(sum(I[n]["worker_task_cpu"] or 0 for n in g1both), 2), "task_cpu_STD47": round(sum(ST[n]["worker_task_cpu"] or 0 for n in g1both), 2),
                        "INV_V_I47": sum(V(I[n]) for n in inv_g1 + inv_g2), "INV_V_STD47": sum(V(ST[n]) for n in inv_g1 + inv_g2)}
out["answer_yes"] = len(a_) >= 6 and len(b_) >= 10 and (cpuI > 0 and cpuN / cpuI >= 2) and not loss and not nw and not rl and not rnw
json.dump(out, open(f"{A}/summary_b.json", "w"), indent=1)
for k, v in out.items():
    print(k, json.dumps(v)[:1500])
