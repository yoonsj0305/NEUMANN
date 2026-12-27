"""AR28 evaluation (contract results/L3/L3_AR28_CONTRACT.md)."""
import json, collections
R21, R = "results/L3/ar21/runs", "results/L3/ar28/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
ALL = SETS + ["X21", "X22", "R24", "L26"]
load = lambda d, s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{d}/{s}_{a}.json"))}
out = {}
A = {s: load(R, s, "C27A") for s in ALL}; B = {s: load(R, s, "C28") for s in ALL}
proved = [(s, k) for s in ALL for k, e in B[s].items() if (e.get("status") or "").startswith("UNSOLVED(inexpressible")
          or ((e.get("inexpressible") or {}).get("witness") and (e.get("inexpressible") or {}).get("language_equivariant"))]
out["proved"] = [[s, k[0], A[s][k]["verdict"], B[s][k]["verdict"], round(A[s][k]["worker_task_cpu"] or 0, 2), round(B[s][k]["worker_task_cpu"] or 0, 2),
                  B[s][k]["inexpressible"].get("observed_symmetry")] for s, k in proved]
out["soundness_proved_but_C27A_verified"] = [p for p in out["proved"] if p[2] == "VERIFIED"]
out["proved_cpu"] = {"C27A": round(sum(p[4] for p in out["proved"]), 1), "C28": round(sum(p[5] for p in out["proved"]), 1)}
out["witness_without_language_cert"] = sum(1 for s in ALL for e in B[s].values() if (e.get("inexpressible") or {}).get("witness") and not e["inexpressible"].get("language_equivariant"))
loss, neww = [], []
for s in SETS:
    c16 = load(R21, s, "C16")
    for k in c16:
        if c16[k]["verdict"] == "VERIFIED" and B[s][k]["verdict"] != "VERIFIED": loss.append([s, k[0], B[s][k]["verdict"]])
        if B[s][k]["verdict"] == "WRONG" and c16[k]["verdict"] != "WRONG": neww.append([s, k[0]])
out["preservation"] = {"loss": loss, "new_wrong": neww}
out["diff_C27A_C28"] = [[s, k[0], A[s][k]["verdict"], B[s][k]["verdict"]] for s in ALL for k in A[s] if A[s][k]["verdict"] != B[s][k]["verdict"]]
out["cpu_total"] = {"C27A": round(sum(e["worker_task_cpu"] or 0 for s in ALL for e in A[s].values()), 1),
                    "C28": round(sum(e["worker_task_cpu"] or 0 for s in ALL for e in B[s].values()), 1)}
out["unsolved_cpu"] = {a: round(sum(e["worker_task_cpu"] or 0 for s in ALL for e in D[s].values() if e["verdict"] == "UNSOLVED"), 1) for a, D in (("C27A", A), ("C28", B))}
# certification levels (C28)
lv = collections.Counter()
for s in ALL:
    for e in B[s].values():
        v = e["verdict"]
        if v in ("VERIFIED", "WRONG"):
            q = e.get("queries_by_phase") or {}
            level = "L-b" if (q.get("verify", 0) + q.get("construct", 0)) > 0 else "L-a"
            lv[level, v] += 1
        elif (e.get("status") or "").startswith("UNSOLVED(inexpressible"):
            lv["L-c(neg)", v] += 1
        else:
            lv["abstain", v] += 1
n = sum(lv.values())
out["certification"] = {f"{a}|{b}": c for (a, b), c in sorted(lv.items())}
out["certification_summary"] = {l: {"answered": lv[l, "VERIFIED"] + lv[l, "WRONG"], "accuracy": round(lv[l, "VERIFIED"] / max(1, lv[l, "VERIFIED"] + lv[l, "WRONG"]), 3)} for l in ("L-a", "L-b")}
out["certification_summary"]["abstention_rate"] = round(sum(c for (a, b), c in lv.items() if a in ("abstain", "L-c(neg)")) / n, 3)
json.dump(out, open("results/L3/ar28/summary.json", "w"), indent=1, default=str)
for k, v in out.items(): print(k, v)
